"""Gemeinsame Hilfen: temporärer XDG-Ort und Aufruf des echten Befehls clitheme."""

import fcntl
import os
import pty
import struct
import subprocess
import sys
import sysconfig
import termios
from dataclasses import dataclass
from pathlib import Path

import pytest
from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po

# Der installierte Befehl aus der venv der Tests, nicht ein Modulaufruf.
COMMAND = Path(sys.executable).parent / "clitheme"
# Orte, die ein Lauf von außen auf echte Ordner des Users lenken würde; clitheme liest
# XDG_CONFIG_HOME und XDG_CACHE_HOME.
XDG_LOCATIONS = ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")
# Umgebungsvariablen, die Sprache, Farben oder Theme-Wahl verändern würden; CLITHEME_EXPORT
# reicht das Makefile an jedes Rezept weiter, auch an make check.
NEUTRAL = (
    "CLI_THEME",
    "CLITHEME_EXPORT",
    "NO_COLOR",
    "TERM",
    "LANGUAGE",
    "LC_ALL",
    "LC_MESSAGES",
    "LANG",
    "COLUMNS",
)
# Katalogordner ohne Kataloge, gesetzt vor dem ersten Import von cli_theme: Bibliothek und
# Befehl lesen nie eine .mo des Quellbaums, die make setup erzeugt hat.
os.environ["CLI_THEME_LOCALE_DIR"] = str(Path(__file__).parent / "no-locale")
PO = Path(__file__).parents[1] / "src/cli_theme/locales/de/LC_MESSAGES/cli_theme.po"


@dataclass
class Sandbox:
    """Temporäre Heimat mit eigenem XDG_CONFIG_HOME; run startet clitheme darin."""

    root: Path
    env: dict[str, str]

    @property
    def command(self) -> Path:
        """Der Befehl clitheme, etwa für Aufrufe aus einem Bash-Skript oder Makefile."""
        return COMMAND

    @property
    def themes(self) -> Path:
        return self.root / "config" / "clitheme"

    def theme(self, name: str = "classic") -> Path:
        return self.themes / f"{name}.theme"

    def use_german_catalog(self) -> None:
        """Übersetzt die deutsche .po in einen Katalogordner der Sandbox und schaltet die
        Aufrufe darauf und auf Deutsch um; der Quellbaum bleibt unberührt."""
        folder = self.root / "locale"
        target = folder / "de" / "LC_MESSAGES" / "cli_theme.mo"
        target.parent.mkdir(parents=True)
        with PO.open("rb") as source, target.open("wb") as stream:
            write_mo(stream, read_po(source, locale="de"))
        self.env["CLI_THEME_LOCALE_DIR"] = str(folder)
        self.env["LANGUAGE"] = "de"

    def run(self, *args: str, code: int = 0) -> subprocess.CompletedProcess:
        """clitheme mit args in einer Pipe; prüft den Exit-Code. Hängt der Aufruf, scheitert
        der Test nach 30 Sekunden statt die ganze Suite zu blockieren."""
        result = subprocess.run(
            [str(COMMAND), *args],
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == code, (result.returncode, result.stdout, result.stderr)
        return result

    def run_in_terminal(self, *args: str, columns: int = 200) -> tuple[int, str]:
        """clitheme in einem Pseudo-Terminal mit columns Spalten; Exit-Code und Ausgabe."""
        return self.terminal([str(COMMAND), *args], columns)

    def script(self, source: str) -> Path:
        """Legt ein Python-Skript in der Sandbox an, etwa eine App mit ArgumentParser."""
        path = self.root / "app.py"
        path.write_text(source, encoding="utf-8")
        return path

    def run_script(
        self, script: Path, *args: str, python: str = sys.executable
    ) -> subprocess.CompletedProcess:
        """Skript in einer Pipe, ohne Angabe mit dem Python der Tests; Exit-Code nicht geprüft."""
        return subprocess.run(
            [python, str(script), *args],
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )

    def run_script_in_terminal(
        self, script: Path, *args: str, columns: int = 200, python: str = sys.executable
    ) -> tuple[int, str]:
        """Skript in einem Pseudo-Terminal, ohne Angabe mit dem Python der Tests; Exit-Code und
        Ausgabe."""
        return self.terminal([python, str(script), *args], columns)

    def use_package_from_source(self) -> None:
        """Ein anderer Interpreter findet cli_theme im Quellbaum und rich in der .venv der Tests
        (rein Python); so läuft dieselbe App unter jeder vorhandenen Python-Version."""
        paths = [Path(__file__).parents[1] / "src", Path(sysconfig.get_paths()["purelib"])]
        self.env["PYTHONPATH"] = os.pathsep.join(str(path) for path in paths)

    def terminal(self, command: list[str], columns: int) -> tuple[int, str]:
        """command in einem Pseudo-Terminal mit columns Spalten; Exit-Code und Ausgabe."""
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, columns, 0, 0))
        process = subprocess.Popen(command, env=self.env, stdin=slave, stdout=slave, stderr=slave)
        os.close(slave)
        chunks = []
        while True:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            chunks.append(chunk)
        process.wait()
        os.close(master)
        return process.returncode, b"".join(chunks).decode("utf-8", "replace")


def isolate(root: Path, monkeypatch) -> dict[str, str]:
    """Löst HOME und die XDG-Orte des Prozesses auf root ab und gibt die Umgebung darunter
    zurück; von test_sandbox.py auch ohne die Fixture aufgerufen.

    Die XDG-Orte von außen fallen weg, auch die von clitheme ungenutzten: Danach gilt der
    XDG-Standard unter dem HOME der Sandbox, und die Prüfungen auf ~/.cache und ~/.config
    treffen den Ordner der Sandbox statt den echten des Users. XDG_CONFIG_HOME setzt die
    Funktion gleich danach selbst, denn die Themes liegen in der Sandbox daneben, nicht
    unter home.
    """
    home = root / "home"
    home.mkdir()
    for name in (*NEUTRAL, *XDG_LOCATIONS):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(root / "config"))
    monkeypatch.setenv("TERM", "xterm-256color")
    return dict(os.environ)


@pytest.fixture
def sandbox(tmp_path, monkeypatch) -> Sandbox:
    """Leere Heimat und XDG-Orte für Prozess und Bibliothek; nie die echte Konfiguration."""
    return Sandbox(tmp_path, isolate(tmp_path, monkeypatch))
