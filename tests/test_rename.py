"""Umbenennung zu clitheme: zweiter Befehlsname, alter Ordner cli-theme als Übergang."""

import json
import re
import subprocess
from importlib.metadata import version
from pathlib import Path

from cli_theme import template_text

ROOT = Path(__file__).resolve().parents[1]
# Wo der alte Name cli-theme bewusst noch steht, je Datei die Zahl der Zeilen: der zweite
# Befehlsname, der alte Ordner als Übergang und der Absatz „Von 0.5 und früher“.
OLD_NAME_ALLOWED = {
    "pyproject.toml": 1,
    "src/cli_theme/cli.py": 4,
    "src/cli_theme/theme.py": 5,
    "src/cli_theme/locales/de/LC_MESSAGES/cli_theme.po": 2,
    "README.md": 5,
    "README.de.md": 4,
    "docs/development.md": 2,
    "docs/security-profile.md": 1,
}
CUSTOM = template_text().replace("C_HEAD=bold+11", "C_HEAD=bold")


def legacy(sandbox):
    """Alter Ordner cli-theme neben dem neuen clitheme der Sandbox."""
    return sandbox.themes.with_name("cli-theme")


def test_both_command_names_behave_alike(sandbox):
    """clitheme und der alte Name cli-theme sind derselbe Befehl; Hilfe und --version nennen
    clitheme und das Paket mmit-clitheme."""
    old = sandbox.command.with_name("cli-theme")
    assert sandbox.command.name == "clitheme"
    for command in (sandbox.command, old):
        result = subprocess.run(
            [str(command), "--version"],
            env=sandbox.env,
            capture_output=True,
            text=True,
            check=True,
        )
        assert result.stdout == f"clitheme {version('mmit-clitheme')}\n\n"
        help_text = subprocess.run(
            [str(command), "--help"],
            env=sandbox.env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        assert help_text.startswith("usage: clitheme ")


def test_new_folders_for_themes_and_cache(sandbox):
    """path und install nutzen ~/.config/clitheme, export den Cache ~/.cache/clitheme."""
    assert sandbox.themes.name == "clitheme"
    assert sandbox.run("path").stdout.strip() == str(sandbox.themes / "classic.theme")
    sandbox.run("install")
    assert (sandbox.themes / "classic.theme").read_text() == template_text()
    cache = sandbox.root / "home" / ".cache" / "clitheme"
    assert sandbox.run("export", "--make").stdout.startswith(f"{cache}/")


def test_old_folder_is_read_while_the_new_one_is_missing(sandbox):
    """Ohne neuen Ordner liest clitheme die Datei aus cli-theme, mit Hinweis auf den Umzug in
    show und THEME_NOTICE; die Farben kommen aus der alten Datei."""
    old = legacy(sandbox)
    old.mkdir(parents=True)
    (old / "classic.theme").write_text(CUSTOM)
    show = sandbox.run("show").stdout
    assert str(old / "classic.theme") in show
    assert "File in the old folder cli-theme; move it with: clitheme install" in show
    data = json.loads(sandbox.run("export", "--json").stdout)
    assert data["THEME_SOURCE"] == str(old / "classic.theme")
    assert data["THEME_COLOR_GROUP"] == "\x1b[1m"
    assert data["THEME_NOTICE"] == f"Theme file still in the old folder {old}\nclitheme install"


def test_old_folder_as_link_is_refused(sandbox, tmp_path):
    """Auch der alte Ordner darf kein Link sein: export fällt zurück und nennt den Befund."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "classic.theme").write_text(CUSTOM)
    sandbox.themes.parent.mkdir(parents=True)
    legacy(sandbox).symlink_to(elsewhere)
    data = json.loads(sandbox.run("export", "--json").stdout)
    assert data["THEME_COLOR_GROUP"] == ""
    assert "is a link; refused for safety" in data["THEME_NOTICE"]


def test_install_adopts_old_files_without_overwriting_or_deleting(sandbox):
    """install kopiert eigene Dateien aus cli-theme in den neuen Ordner; eine schon vorhandene
    Datei dort bleibt, Links und andere Dateien bleiben liegen, der alte Ordner unverändert.
    Danach gilt der neue Ordner, ohne Hinweis auf den alten."""
    old = legacy(sandbox)
    old.mkdir(parents=True)
    (old / "classic.theme").write_text(CUSTOM)
    (old / "mine.theme").write_text(CUSTOM)
    (old / "ocean.theme").write_text("C_HEAD=1\n")
    (old / "notes.txt").write_text("keine Theme-Datei")
    (old / "linked.theme").symlink_to(old / "mine.theme")
    sandbox.themes.mkdir(parents=True)
    (sandbox.themes / "ocean.theme").write_text("schon da\n")
    before = {path.name: path.read_text() for path in old.iterdir()}

    output = sandbox.run("install").stdout
    assert re.search(rf"adopted +{re.escape(str(sandbox.themes / 'classic.theme'))}", output)
    assert (sandbox.themes / "classic.theme").read_text() == CUSTOM
    assert (sandbox.themes / "mine.theme").read_text() == CUSTOM
    assert (sandbox.themes / "ocean.theme").read_text() == "schon da\n"
    assert not (sandbox.themes / "linked.theme").exists()
    assert not (sandbox.themes / "notes.txt").exists()
    assert {path.name: path.read_text() for path in old.iterdir()} == before

    data = json.loads(sandbox.run("export", "--json").stdout)
    assert data["THEME_SOURCE"] == str(sandbox.themes / "classic.theme")
    assert data["THEME_NOTICE"] == "" and data["THEME_COLOR_GROUP"] == "\x1b[1m"


def test_install_skips_an_unreadable_old_file_and_adopts_the_rest(sandbox):
    """Eine unlesbare Datei im alten Ordner, alphabetisch vor der gewählten: install meldet
    sie als übersprungen samt Grund, übernimmt die übrigen und endet mit Exit 0; das gewählte
    Theme gilt danach aus dem neuen Ordner mit seinen Farben, der alte bleibt unverändert."""
    old = legacy(sandbox)
    old.mkdir(parents=True)
    (old / "broken.theme").write_bytes(b"C_HEAD=\xff\n")
    (old / "classic.theme").write_text(CUSTOM)
    (old / "zeta.theme").write_text(CUSTOM)
    sandbox.env["CLI_THEME"] = "zeta"
    assert json.loads(sandbox.run("export", "--json").stdout)["THEME_COLOR_GROUP"] == "\x1b[1m"

    output = sandbox.run("install").stdout
    assert re.search(rf"skipped +{re.escape(str(old / 'broken.theme'))}", output), output
    assert f"{old / 'broken.theme'}:1: not valid UTF-8" in output
    assert (sandbox.themes / "zeta.theme").read_text() == CUSTOM
    assert (sandbox.themes / "classic.theme").read_text() == CUSTOM
    assert not (sandbox.themes / "broken.theme").exists()
    assert (old / "broken.theme").read_bytes() == b"C_HEAD=\xff\n"

    data = json.loads(sandbox.run("export", "--json").stdout)
    assert data["THEME_SOURCE"] == str(sandbox.themes / "zeta.theme")
    assert data["THEME_COLOR_GROUP"] == "\x1b[1m" and data["THEME_NOTICE"] == ""


def test_old_name_only_where_it_explains_the_transition():
    """cli-theme steht nur noch an den bewusst erklärten Übergangsstellen (OLD_NAME_ALLOWED);
    CHANGELOG.md und die Tests zählen nicht."""
    files = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True
    ).stdout.split()
    found = {}
    for name in files:
        if name == "CHANGELOG.md" or name.startswith("tests/"):
            continue
        path = ROOT / name
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        count = sum("cli-theme" in line for line in lines)
        if count:
            found[name] = count
    assert found == OLD_NAME_ALLOWED
