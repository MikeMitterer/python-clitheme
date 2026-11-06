"""cli-theme make-help und rows: Hilfe und Hinweiszeilen für Makefiles im Theme."""

import io
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from cli_theme import Output
from cli_theme.makefile import write_help, write_rows

ROOT = Path(__file__).resolve().parents[1]
ESCAPE = "\x1b["
EXAMPLE = """\
##@ Setup
setup: .venv ## Bereit zum Entwickeln
install-from-working-copy: ## Länger als W_KEY
VERSION := 1.0 ## kein Target
.PHONY: setup

##@ Release
tag-major: precheck ## Major-Release {major} — Maintainer
tag-minor: ## Minor-Release {minor}, {unknown} bleibt
"""
EXPECTED = [
    "  Setup",
    "       setup                  Bereit zum Entwickeln",
    "       install-from-working-copy",
    "                              Länger als W_KEY",
    "",
    "  Release",
    "       tag-major              Major-Release 1.4.9 → 2.0.0 [Maintainer]",
    "       tag-minor              Minor-Release {minor}, {unknown} bleibt",
    "",
]


def readme_makefile() -> str:
    """Das Minimal-Makefile aus dem README."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return re.search(r"```makefile\n(# Help and hints.*?)```", text, re.S)[1]


def test_make_help_groups_columns_marks_and_placeholders(sandbox):
    """Gruppen, Spalten nach W_KEY und GAP, lange Targets auf eigener Zeile, [Maintainer],
    {name} aus --set; Zuweisungen und .PHONY zählen nicht, unbekannte Platzhalter bleiben."""
    sandbox.run("install")
    makefile = sandbox.root / "Makefile"
    makefile.write_text(EXAMPLE, encoding="utf-8")
    result = sandbox.run("make-help", "--set", "major=1.4.9 → 2.0.0", str(makefile))
    assert result.stdout.split("\n") == [*EXPECTED, ""], result.stdout


def test_make_help_reads_several_files_in_order(sandbox):
    """Mehrere Dateien wie aus MAKEFILE_LIST: Einträge in der Reihenfolge der Dateien."""
    first, second = sandbox.root / "Makefile", sandbox.root / "extra.mk"
    first.write_text("one: ## erstes\n", encoding="utf-8")
    second.write_text("##@ Extra\ntwo: ## zweites\n", encoding="utf-8")
    lines = sandbox.run("make-help", str(first), str(second)).stdout.splitlines()
    assert [line.split()[0] for line in lines if line.strip()] == ["one", "Extra", "two"]


def test_make_help_rejects_bad_setting_and_missing_file(sandbox):
    """--set ohne = ist ein Aufruffehler (Exit 2), eine fehlende Datei ein Fehler (Exit 1)."""
    result = sandbox.run("make-help", "--set", "major", "Makefile", code=2)
    assert "expected NAME=VALUE, got major" in result.stderr
    result = sandbox.run("make-help", str(sandbox.root / "missing.mk"), code=1)
    assert "missing.mk" in result.stderr


def run_rows(sandbox, text: str) -> str:
    result = subprocess.run(
        [str(sandbox.command), "rows"],
        input=text,
        env=sandbox.env,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    return result.stdout


def test_rows_headings_and_umlaut_labels_in_one_column(sandbox):
    """`## Titel` wird Überschrift, Beschriftung<TAB>Wert eine Zeile; Umlaute zählen als ein
    Zeichen, die Werte stehen in derselben Spalte; ein langer Wert bricht nicht um."""
    long_value = "pipx install " + "x" * 200
    text = (
        f"## Werkzeuge\nGrößenänderung\tumlaut\nGroessenaenderung\tascii\n\nAus Git\t{long_value}\n"
    )
    lines = run_rows(sandbox, text).splitlines()
    assert lines[0] == "  Werkzeuge"
    assert lines[1].index("umlaut") == lines[2].index("ascii") == 7 + 21 + 2
    assert lines[3].endswith(long_value) and lines[4:] == [""]


class Terminal(io.StringIO):
    """Strom, der sich als Terminal ausgibt; dort bricht Output auf die Breite um."""

    def isatty(self) -> bool:
        return True


def test_rows_never_wrap_values_in_a_terminal(sandbox, monkeypatch):
    """Im schmalen Terminal bricht make-help eine lange Beschreibung um, rows einen Wert nie."""
    monkeypatch.setenv("COLUMNS", "60")
    monkeypatch.setenv("NO_COLOR", "1")
    long_value = "pipx install " + "x" * 100
    stream = Terminal()
    with Output(stream=stream) as out:
        write_rows(out, [f"Aus Git\t{long_value}\n"])
    assert stream.getvalue().splitlines() == [f"{' ' * 7}Aus Git{' ' * 16}{long_value}", ""]

    makefile = sandbox.root / "Makefile"
    makefile.write_text(f"x: ## {' '.join(['Wort'] * 30)}\n", encoding="utf-8")
    stream = Terminal()
    with Output(stream=stream) as out:
        write_help(out, [makefile], {})
    assert len(stream.getvalue().splitlines()) > 2


def test_no_escape_sequences_without_terminal_or_with_no_color(sandbox):
    """In einer Pipe und mit NO_COLOR keine Escape-Folgen, im Terminal die Farben des Themes."""
    sandbox.run("install")
    makefile = sandbox.root / "Makefile"
    makefile.write_text(EXAMPLE, encoding="utf-8")
    assert ESCAPE not in sandbox.run("make-help", str(makefile)).stdout
    assert ESCAPE not in run_rows(sandbox, "## Titel\nA\tB\n")
    _, colored = sandbox.run_in_terminal("make-help", str(makefile))
    assert ESCAPE in colored
    sandbox.env["NO_COLOR"] = "1"
    _, plain = sandbox.run_in_terminal("make-help", str(makefile))
    assert ESCAPE not in plain and "Bereit zum Entwickeln" in plain


@pytest.mark.skipif(shutil.which("make") is None, reason="make fehlt")
def test_readme_makefile_in_hostile_folder(sandbox):
    """Das Minimal-Makefile aus dem README in einem Ordner `it's $(uname)`: help und hints laufen
    über cli-theme, nichts aus Pfad oder Werten wird ausgewertet; ohne cli-theme schlicht."""
    folder = sandbox.root / "it's $(uname)"
    folder.mkdir()
    (folder / "Makefile").write_text(readme_makefile(), encoding="utf-8")
    sandbox.env["PATH"] = f"{sandbox.command.parent}:/usr/bin:/bin"

    def make(target: str) -> str:
        return subprocess.run(
            ["make", "-s", "-C", str(folder), target],
            env=sandbox.env,
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        ).stdout

    assert make("help").splitlines()[:3] == [
        "  Help",
        "       help                   Show this help",
        "       hints                  Commands and links to copy",
    ]
    hints = make("hints").splitlines()
    assert "       From Git               pipx install git+https://example.org/app.git" in hints
    sandbox.env["PATH"] = "/usr/bin:/bin"
    assert "help: ## Show this help" in make("help")
    assert "From Git" in make("hints") and "pipx install" in make("hints")


def test_values_are_printed_literally(sandbox):
    """Werte aus --set und von stdin erscheinen wörtlich, auch mit $(…), Backtick, Apostroph."""
    hostile = "$(uname) `uname` it's"
    makefile = sandbox.root / "Makefile"
    makefile.write_text("x: ## Wert {v}\n", encoding="utf-8")
    assert hostile in sandbox.run("make-help", "--set", f"v={hostile}", str(makefile)).stdout
    assert hostile in run_rows(sandbox, f"Wert\t{hostile}\n")


@pytest.mark.skipif(shutil.which("bashlib-path") is None, reason="BashLib fehlt")
def test_make_help_matches_bash_print_theme_row(sandbox):
    """Im selben Theme gleicht make-help spaltengenau der Hilfe eines Bash-Skripts mit
    printThemeHeading und printThemeRow aus BashLib (ab der ersten Gruppe, ohne Leerzeilen
    davor, die BashLib auch vor die erste Gruppe setzt)."""
    sandbox.run("install")
    makefile = sandbox.root / "Makefile"
    makefile.write_text(EXAMPLE, encoding="utf-8")
    python = sandbox.run("make-help", "--set", "major=1.4.9 → 2.0.0", str(makefile)).stdout
    libs = subprocess.run(["bashlib-path"], capture_output=True, text=True, check=True)
    script = """
source "$1/colors.lib.sh"; source "$1/tools.lib.sh"
printThemeHeading "Setup"
printThemeRow "setup" "Bereit zum Entwickeln"
printThemeRow "install-from-working-copy" "Länger als W_KEY"
printThemeHeading "Release"
printThemeRow "tag-major" "Major-Release 1.4.9 → 2.0.0 [Maintainer]"
printThemeRow "tag-minor" "Minor-Release {minor}, {unknown} bleibt"
echo
"""
    sandbox.env["LC_ALL"] = "en_US.UTF-8"
    bash = subprocess.run(
        ["bash", "-c", script, "bash", libs.stdout.strip()],
        env=sandbox.env,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout
    assert bash.lstrip("\n") == python


@pytest.mark.skipif(shutil.which("make") is None, reason="make fehlt")
def test_readme_makefile_falls_back_with_old_cli_theme(sandbox):
    """Liegt ein cli-theme ohne make-help und rows auf dem PATH (etwa 0.4.0), fällt das
    README-Makefile auf grep und expand zurück, statt mit Exit 2 abzubrechen."""
    folder = sandbox.root / "project"
    folder.mkdir()
    (folder / "Makefile").write_text(readme_makefile(), encoding="utf-8")
    old = sandbox.root / "old-bin"
    old.mkdir()
    fake = old / "cli-theme"
    fake.write_text("#!/bin/sh\necho \"cli-theme: error: invalid choice: '$1'\" >&2\nexit 2\n")
    fake.chmod(0o755)
    sandbox.env["PATH"] = f"{old}:/usr/bin:/bin"
    results = {
        target: subprocess.run(
            ["make", "-s", "-C", str(folder), target],
            env=sandbox.env,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        for target in ("help", "hints")
    }
    assert results["help"].returncode == 0, results["help"].stderr
    assert "help: ## Show this help" in results["help"].stdout
    assert results["hints"].returncode == 0, results["hints"].stderr
    assert "pipx install" in results["hints"].stdout
