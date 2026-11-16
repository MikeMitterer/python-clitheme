"""clitheme export: aufgelöste THEME_*-Werte für Bash (eval), Make (-include) und als JSON,
mit Cache."""

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from cli_theme import export as exporting
from cli_theme import template_text

# Wörtlich aus AK1 von T-26, nicht aus export.py abgeleitet: fehlt dort ein Name, wird der
# Test rot.
NAMES = (
    "THEME_COLOR_GROUP",
    "THEME_COLOR_TARGET",
    "THEME_COLOR_DESC",
    "THEME_COLOR_VALUE",
    "THEME_COLOR_HINT",
    "THEME_COLOR_ACCENT",
    "THEME_COLOR_SUCCESS",
    "THEME_COLOR_WARNING",
    "THEME_COLOR_DANGER",
    "THEME_COLOR_SERVER",
    "THEME_INDENT_GROUP",
    "THEME_INDENT_TARGET",
    "THEME_INDENT_HINT",
    "THEME_WIDTH_TARGET",
    "THEME_WIDTH_COLUMN",
    "THEME_COLUMN_GAP",
    "THEME_WIDTH_HELP",
    "THEME_GROUP_SPACING",
    "THEME_NAME",
    "THEME_SOURCE",
    "THEME_ORIGIN",
    "THEME_NOTICE",
)
CLASSIC = {
    "THEME_COLOR_GROUP": "\x1b[1;38;5;11m",
    "THEME_COLOR_TARGET": "\x1b[38;5;33m",
    "THEME_COLOR_DESC": "\x1b[38;5;10m",
    "THEME_COLOR_VALUE": "\x1b[38;5;10m",
    "THEME_COLOR_HINT": "\x1b[2m",
    "THEME_COLOR_ACCENT": "\x1b[38;5;14m",
    "THEME_COLOR_SUCCESS": "\x1b[38;5;10m",
    "THEME_COLOR_WARNING": "\x1b[38;5;208m",
    "THEME_COLOR_DANGER": "\x1b[1;38;5;196m",
    "THEME_COLOR_SERVER": "\x1b[38;5;13m",
    "THEME_INDENT_GROUP": "  ",
    "THEME_INDENT_TARGET": " " * 7,
    "THEME_INDENT_HINT": " " * 7,
    "THEME_WIDTH_TARGET": "21",
    "THEME_WIDTH_COLUMN": "12",
    "THEME_COLUMN_GAP": "2",
    "THEME_WIDTH_HELP": "120",
    "THEME_GROUP_SPACING": "1",
}
# Gelänge eine Einschleusung, legte sie diese Datei im Arbeitsordner an.
MARKER = "pwned"
# Ende eines Werts in der Make-Ausgabe; Werte dürfen Zeilenumbrüche enthalten.
END = "<end>"
HOSTILE = f"$(touch {MARKER}) `touch {MARKER}` it's #x\\"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="bash fehlt")


@pytest.fixture
def cache(sandbox, monkeypatch):
    """Eigener XDG_CACHE_HOME der Sandbox, für Prozess und Bibliothek."""
    folder = sandbox.root / "cache"
    sandbox.env["XDG_CACHE_HOME"] = str(folder)
    monkeypatch.setenv("XDG_CACHE_HOME", str(folder))
    return folder / "clitheme"


def bash_values(sandbox) -> dict[str, str]:
    """eval "$(clitheme export --bash)" in Bash, im Sandbox-Ordner; je Name der Wert."""
    listing = " ".join(NAMES)
    script = (
        f'eval "$("$0" export --bash)" || exit 9\n'
        f'for name in {listing}; do printf \'%s=%s\\0\' "$name" "${{!name}}"; done'
    )
    result = subprocess.run(
        ["bash", "-c", script, str(sandbox.command)],
        cwd=sandbox.root,
        env=sandbox.env,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert result.stderr == ""
    return dict(entry.split("=", 1) for entry in result.stdout.split("\0") if entry)


def make_values(sandbox) -> dict[str, str]:
    """-include $(shell clitheme export --make) in einem Makefile; je Name der Wert."""
    lines = [f"-include $(shell {sandbox.command} export --make)"]
    lines += [f"$(info {name}=[$({name})]{END})" for name in NAMES]
    lines += ["all: ;"]
    makefile = sandbox.root / "Makefile"
    makefile.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = subprocess.run(
        ["make", "-s", "-f", str(makefile)],
        cwd=sandbox.root,
        env=sandbox.env,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    entries = (entry.lstrip("\n") for entry in result.stdout.split(f"]{END}") if entry.strip())
    return dict(entry.split("=[", 1) for entry in entries)


def json_values(sandbox) -> dict[str, object]:
    """clitheme export --json, mit json.loads gelesen."""
    return json.loads(sandbox.run("export", "--json").stdout)


def both(sandbox) -> list[dict[str, str]]:
    """Werte aus Bash, Make und JSON (Zahlen als Text); alle drei müssen übereinstimmen."""
    bash = bash_values(sandbox)
    make = make_values(sandbox) if shutil.which("make") else bash
    data = {name: str(value) for name, value in json_values(sandbox).items()}
    assert bash == make == data
    return [bash, make, data]


def test_bash_and_make_export_resolved_classic_values(sandbox, cache):
    """Mit der classic-Datei: Escape-Folgen, Einrückung als Leerzeichen, Zahlen, Herkunft."""
    sandbox.run("install")
    for values in both(sandbox):
        assert set(values) == set(NAMES)
        assert {name: values[name] for name in CLASSIC} == CLASSIC
        assert values["THEME_NAME"] == "classic"
        assert values["THEME_SOURCE"] == str(sandbox.theme())
        assert values["THEME_ORIGIN"] == "default"
        assert values["THEME_NOTICE"] == ""


def test_exports_assign_exactly_the_names_of_ak1(sandbox, cache):
    """--bash und die .mk-Datei weisen genau die Namen aus AK1 zu, keinen mehr, keinen weniger;
    die Hilfsvariablen der .mk-Datei sind klein geschrieben."""
    sandbox.run("install")
    bash = sandbox.run("export", "--bash").stdout
    assigned = {line.split("=", 1)[0] for line in bash.splitlines() if line[:1].isupper()}
    assert assigned == set(NAMES)
    make = open(sandbox.run("export", "--make").stdout.strip(), encoding="utf-8").read()
    assigned = {line.split(" := ", 1)[0] for line in make.splitlines() if line[:1].isupper()}
    assert assigned == set(NAMES)


def test_make_export_prints_only_the_cache_path(sandbox, cache):
    """--make schreibt die .mk-Datei in den Cache und gibt nur deren Pfad aus."""
    path = sandbox.run("export", "--make").stdout
    assert path.endswith(".mk\n") and path.count("\n") == 1
    assert os.path.dirname(path.strip()) == str(cache)
    assert "THEME_COLOR_GROUP := " in open(path.strip(), encoding="utf-8").read()


def test_missing_file_gives_classic_spacing_and_notice(sandbox, cache):
    """Ohne Datei: leere Farben, classic-Abstände, Befund mit Pfad und nächster Schritt."""
    sandbox.run("export", "--bash")
    for values in both(sandbox):
        assert values["THEME_COLOR_GROUP"] == values["THEME_COLOR_DANGER"] == ""
        assert values["THEME_INDENT_TARGET"] == " " * 7 and values["THEME_WIDTH_TARGET"] == "21"
        assert values["THEME_NOTICE"] == (
            f"Theme file missing: {sandbox.theme()}\nclitheme install"
        )


@pytest.mark.parametrize("problem", ["invalid", "link", "name"])
def test_broken_theme_falls_back_with_python_finding(sandbox, cache, problem):
    """Ungültige Datei, Link oder ungültiger CLI_THEME: Exit 0, keine Farben, classic-Abstände
    und als Befund der Fehlertext von load_theme, danach clitheme show."""
    sandbox.run("install")
    if problem == "invalid":
        sandbox.theme().write_text(template_text().replace("C_KEY=33", "C_KEY=256"))
        number = template_text().splitlines().index("C_KEY=33") + 1
        finding = f"{sandbox.theme()}:{number}: invalid theme entry 'C_KEY=256'"
    elif problem == "link":
        sandbox.theme("mine").symlink_to(sandbox.theme())
        sandbox.env["CLI_THEME"] = "mine"
        finding = f"{sandbox.theme('mine')} is a link; refused for safety"
    else:
        sandbox.env["CLI_THEME"] = "../evil"
        finding = "Invalid CLI_THEME '../evil'"
    sandbox.run("export", "--bash")
    sandbox.run("export", "--make")
    for values in both(sandbox):
        assert values["THEME_COLOR_GROUP"] == "" and values["THEME_INDENT_TARGET"] == " " * 7
        assert values["THEME_NOTICE"] == f"{finding}\nclitheme show", values["THEME_NOTICE"]


@pytest.mark.parametrize("place", ["file", "folder", "name"])
def test_hostile_values_run_no_code(sandbox, cache, place):
    """$(…), Backtick, Apostroph, # und ein Backslash am Ende in Theme-Datei, Ordnername oder
    CLI_THEME: eval und include übernehmen sie wörtlich und führen nichts aus."""
    if place == "folder":
        config = sandbox.root / HOSTILE
        sandbox.env["XDG_CONFIG_HOME"] = str(config)
    sandbox.run("install")
    if place == "file":
        sandbox.theme().write_text(f"C_HEAD={HOSTILE}\n")
    elif place == "name":
        sandbox.env["CLI_THEME"] = HOSTILE
    for values in both(sandbox):
        assert HOSTILE in values["THEME_NOTICE" if place != "folder" else "THEME_SOURCE"]
        if place == "name":
            assert values["THEME_NAME"] == HOSTILE
    assert not (sandbox.root / MARKER).exists()


def test_second_call_reads_only_the_cache(sandbox, cache, monkeypatch):
    """Ohne Änderung liefert ein zweiter Aufruf dieselbe Datei, ohne das Theme zu lesen; Theme-
    Datei, CLI_THEME, clitheme-Version und Sprache erzeugen eine neue."""
    sandbox.run("install")
    first = exporting.export("make")
    content = first.read_text(encoding="utf-8")

    def unread():
        raise AssertionError("Theme gelesen")

    with monkeypatch.context() as patched:
        patched.setattr(exporting, "theme_values", unread)
        patched.setattr(exporting, "load_theme", unread)
        assert exporting.export("make") == first
    assert first.read_text(encoding="utf-8") == content

    sandbox.theme().write_text(template_text().replace("C_HEAD=bold+11", "C_HEAD=bold"))
    changed = exporting.export("make")
    assert changed != first and "THEME_COLOR_GROUP := $()\x1b[1m$()" in changed.read_text()

    monkeypatch.setenv("CLI_THEME", "ocean")
    ocean = exporting.export("make")
    assert ocean not in (first, changed) and "THEME_NAME := $()ocean$()" in ocean.read_text()

    monkeypatch.setattr(exporting, "version", lambda package: "99.0.0")
    assert exporting.export("make") not in (first, changed, ocean)

    monkeypatch.setenv("LANGUAGE", "de")
    assert exporting.export("make") != exporting.cache_dir() / ocean.name


def test_german_texts_with_german_catalog(sandbox, cache):
    """Befund und Herkunft folgen der Sprache; ein Wechsel erzeugt eine neue Cache-Datei."""
    english = bash_values(sandbox)
    sandbox.use_german_catalog()
    german = bash_values(sandbox)
    assert english["THEME_ORIGIN"] == "default" and german["THEME_ORIGIN"] == "Standard"
    assert german["THEME_NOTICE"].startswith("Theme-Datei fehlt: ")


def test_unwritable_cache(sandbox, cache):
    """Lässt sich der Cache nicht anlegen: --bash rechnet ohne ihn, --make endet mit Exit 1."""
    sandbox.run("install")
    cache.parent.write_text("kein Ordner")
    assert "THEME_COLOR_GROUP=" in sandbox.run("export", "--bash").stdout
    result = sandbox.run("export", "--make", code=1)
    assert result.stdout == "" and "✗" in result.stderr


def test_linked_cache_folder_is_refused(sandbox, cache, tmp_path):
    """Ein Link als Ordner clitheme im Cache wird nicht beschrieben."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    cache.parent.mkdir()
    cache.symlink_to(elsewhere)
    result = sandbox.run("export", "--make", code=1)
    assert "is a link; refused for safety" in result.stderr
    assert not list(elsewhere.iterdir())


def test_new_cache_file_removes_old_ones_of_the_same_format(sandbox, cache):
    """Alte Dateien desselben Formats (älter als einen Tag) fallen beim Anlegen weg."""
    cache.mkdir(parents=True)
    old, recent, other = cache / "old.mk", cache / "recent.mk", cache / "old.sh"
    for path in (old, recent, other):
        path.write_text("")
    past = time.time() - exporting.CACHE_LIFETIME - 60
    for path in (old, other):
        os.utime(path, (past, past))
    exporting.export("make")
    assert not old.exists() and recent.exists() and other.exists()


def test_json_has_the_names_of_ak1_numbers_and_strings(sandbox, cache):
    """--json: genau die Namen aus AK1 von T-26; Breiten und Abstände als JSON-Zahl, alles
    andere als String."""
    sandbox.run("install")
    data = json_values(sandbox)
    assert set(data) == set(NAMES)
    numbers = {
        "THEME_WIDTH_TARGET",
        "THEME_WIDTH_COLUMN",
        "THEME_COLUMN_GAP",
        "THEME_WIDTH_HELP",
        "THEME_GROUP_SPACING",
    }
    assert {name for name, value in data.items() if type(value) is int} == numbers
    assert all(isinstance(data[name], str) for name in set(NAMES) - numbers)
    assert data["THEME_WIDTH_TARGET"] == 21 and data["THEME_COLOR_GROUP"] == "\x1b[1;38;5;11m"


@pytest.mark.parametrize("place", ["file", "folder", "name"])
def test_json_stays_valid_with_quotes_backslashes_and_newlines(sandbox, cache, place):
    """Anführungszeichen, Backslash und Zeilenumbruch zusätzlich zu $(…), Backtick und
    Apostroph: --json bleibt gültig und gibt die Werte wörtlich zurück."""
    hostile = f'{HOSTILE} "quoted" back\\slash\nnext line'
    if place == "folder":
        sandbox.env["XDG_CONFIG_HOME"] = str(sandbox.root / hostile)
    sandbox.run("install")
    if place == "file":
        sandbox.theme().write_text(f"C_HEAD={hostile.splitlines()[0]}\n")
    elif place == "name":
        sandbox.env["CLI_THEME"] = hostile
    data = json_values(sandbox)
    if place == "folder":
        assert data["THEME_SOURCE"] == f"{sandbox.root / hostile}/clitheme/classic.theme"
    elif place == "file":
        # Der Befund nennt die Zeile wie load_theme mit repr.
        assert repr(f"C_HEAD={hostile.splitlines()[0]}") in data["THEME_NOTICE"]
    else:
        assert data["THEME_NAME"] == hostile
    assert not (sandbox.root / MARKER).exists()


def test_json_second_call_reads_only_the_cache(sandbox, cache, monkeypatch):
    """--json liegt im selben Cache (eigene Endung .json); ohne Änderung liest ein zweiter
    Aufruf nur die Datei."""
    sandbox.run("install")
    first = exporting.export("json")
    assert first.parent == cache and first.suffix == ".json"

    def unread():
        raise AssertionError("Theme gelesen")

    monkeypatch.setattr(exporting, "theme_values", unread)
    monkeypatch.setattr(exporting, "load_theme", unread)
    assert exporting.export("json") == first
    assert json.loads(first.read_text(encoding="utf-8"))["THEME_NAME"] == "classic"


@pytest.mark.skipif(shutil.which("deno") is None, reason="deno fehlt")
def test_readme_deno_example_uses_json_and_falls_back(sandbox, cache):
    """Das Deno-Beispiel aus dem README: mit clitheme die Farbe des Themes, mit einem
    clitheme ohne --json (Exit 2) der eigene Ersatz ohne Farbe; beide mit Exit 0."""
    text = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    script = sandbox.root / "app.ts"
    script.write_text(re.search(r"```typescript\n(.*?)```", text, re.S)[1], encoding="utf-8")
    sandbox.run("install")
    sandbox.env["DENO_DIR"] = str(sandbox.root / "deno")

    def deno(path: str) -> str:
        sandbox.env["PATH"] = path
        return subprocess.run(
            [shutil.which("deno"), "run", "--allow-run=clitheme", str(script)],
            env=sandbox.env,
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout

    system = "/usr/bin:/bin"
    assert deno(f"{sandbox.command.parent}:{system}") == "  \x1b[1;38;5;11mBuild\x1b[0m\n"
    old = sandbox.root / "old-bin"
    old.mkdir()
    fake = old / "clitheme"
    fake.write_text('#!/bin/sh\necho "clitheme: error: invalid option $2" >&2\nexit 2\n')
    fake.chmod(0o755)
    assert deno(f"{old}:{system}") == "  Build\x1b[0m\n"
