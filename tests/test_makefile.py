"""Makefile: help, hints, install und Werkzeugprüfung; Theme und Ausgabe über clitheme."""

import functools
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ANSI = re.compile(r"\x1b\[[0-9;]*m|\x1b\(B")
# Der Befehl clitheme der Test-venv; ein Wegwerf-Checkout bekommt ihn als eigene .venv.
THEME_COMMAND = Path(sys.executable).parent / "clitheme"


@functools.cache
def pipx_venv_cache() -> str | None:
    """Venv-Cache von pipx in der echten Umgebung; pipx leitet ihn aus XDG_CACHE_HOME ab und
    lässt ihn nicht eigens setzen."""
    if shutil.which("pipx") is None:
        return None
    result = subprocess.run(
        ["pipx", "environment", "--value", "PIPX_VENV_CACHEDIR"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or None


# Ein Theme, das es nicht gibt: classic-Abstände, keine Farben, egal welches Theme der Mensch
# eingerichtet hat.
NO_THEME = "makefile-test-without-theme"


def isolated_env(folder: Path) -> dict[str, str]:
    """Umgebung für make im Test: CLI_THEME auf ein Theme ohne Datei, Export-Cache unter folder.
    So hängt kein Test am Theme des Menschen, und nichts landet in seinem Cache.
    XDG_CONFIG_HOME bleibt: auch git liest dort seine Einstellungen. pipx sieht über den Link
    cache/pipx seinen echten Venv-Cache, sonst baute pipx run devtools in jedem Test neu."""
    env = dict(os.environ, CLI_THEME=NO_THEME, XDG_CACHE_HOME=str(folder / "cache"))
    pipx_cache = folder / "cache" / "pipx"
    if pipx_venv_cache() and not os.path.lexists(pipx_cache):
        pipx_cache.parent.mkdir(parents=True, exist_ok=True)
        pipx_cache.symlink_to(pipx_venv_cache())
    return env


pytestmark = pytest.mark.skipif(shutil.which("make") is None, reason="make fehlt")


def help_lines(bash_libs: Path) -> dict[str, str]:
    """Hilfe ohne Farben, je Target die Beschreibung; BASH_LIBS zeigt auf bash_libs."""
    env = isolated_env(bash_libs.parent)
    env["BASH_LIBS"] = str(bash_libs)
    result = subprocess.run(
        ["make", "--no-print-directory", "-C", str(ROOT), "help"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    lines = {}
    for line in ANSI.sub("", result.stdout).splitlines():
        target, _, desc = line.strip().partition(" ")
        lines[target] = desc.strip()
    return lines


def test_release_targets_show_next_version(tmp_path):
    """Bei 1.4.9 zeigen tag-major, tag-minor und tag-patch, was BashLib (semVerNext) als
    nächste Version nennt."""
    (tmp_path / "version.lib.sh").write_text(
        "readProjectVersion() { echo 1.4.9; }\n"
        "semVerNext() { case $1 in major) echo 2.0.0;; minor) echo 1.5.0;; "
        "*) echo 1.4.10;; esac; }\n"
    )
    lines = help_lines(tmp_path)
    assert "1.4.9 → 2.0.0" in lines["tag-major"]
    assert "1.4.9 → 1.5.0" in lines["tag-minor"]
    assert "1.4.9 → 1.4.10" in lines["tag-patch"]


def test_release_targets_without_bashlib(tmp_path):
    """Ohne BashLib steht ein Hinweis statt der Versionen, und die Hilfe läuft durch."""
    lines = help_lines(tmp_path / "missing")
    for target in ("tag-major", "tag-minor", "tag-patch"):
        assert "Version unbekannt" in lines[target], lines[target]
        assert "→" not in lines[target]


def fake_pipx(folder: Path) -> Path:
    """pipx-Ersatz in folder/bin, der seine Argumente zeilenweise nach folder/args schreibt."""
    bin_dir = folder / "bin"
    bin_dir.mkdir()
    script = bin_dir / "pipx"
    script.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{folder / 'args'}'\n")
    script.chmod(0o755)
    return bin_dir


def test_install_target_in_help_next_to_setup(tmp_path):
    """install steht in der Gruppe Setup direkt nach setup; die Zeile bleibt unter 100 Zeichen."""
    env = isolated_env(tmp_path)
    result = subprocess.run(
        ["make", "--no-print-directory", "-C", str(ROOT), "help"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    lines = ANSI.sub("", result.stdout).splitlines()
    setup = next(i for i, line in enumerate(lines) if line.split()[:1] == ["setup"])
    assert lines[setup + 1].split()[0] == "install", lines[setup : setup + 2]
    assert "Arbeitskopie" in lines[setup + 1]
    assert all(len(line) <= 100 for line in lines), max(lines, key=len)


def test_install_uses_pipx_force_editable_with_absolute_path(tmp_path):
    """make install ruft pipx install --force -e mit dem absoluten Checkout-Pfad, auch wenn er
    Leerzeichen, Apostroph und $(…) enthält."""
    checkout = tmp_path / "it's $(uname) dir"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh"):
        shutil.copy(ROOT / name, checkout / name)
    env = isolated_env(tmp_path)
    env["PATH"] = f"{fake_pipx(tmp_path)}{os.pathsep}{env['PATH']}"
    subprocess.run(
        ["make", "--no-print-directory", "-C", str(checkout), "install"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    args = (tmp_path / "args").read_text().splitlines()
    assert args == ["install", "--force", "-e", str(checkout)], args


def test_install_without_pipx_names_installation(tmp_path):
    """Ohne pipx bricht make install ab und nennt den Installationsweg."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "bash").symlink_to(shutil.which("bash"))
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh"):
        shutil.copy(ROOT / name, checkout / name)
    env = isolated_env(tmp_path)
    env["PATH"] = str(bin_dir)
    result = subprocess.run(
        [shutil.which("make"), "--no-print-directory", "-C", str(checkout), "install"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode != 0
    assert "pipx fehlt" in result.stderr and "https://pipx.pypa.io/" in result.stderr, result.stderr


def checkout_with_tags(folder: Path, tag: str) -> Path:
    """Kopie von Makefile und .dev-tools.conf.sh, in der ProjectTools und BashLib tag verlangen."""
    checkout = folder / "checkout"
    checkout.mkdir()
    shutil.copy(ROOT / "Makefile", checkout / "Makefile")
    config = (ROOT / ".dev-tools.conf.sh").read_text()
    config = re.sub(r"(?m)^(PROJECTTOOLS|BASHLIB)_TAG=.*$", rf"\1_TAG={tag}", config)
    (checkout / ".dev-tools.conf.sh").write_text(config)
    return checkout


@pytest.mark.skipif(shutil.which("pipx") is None, reason="pipx fehlt")
@pytest.mark.parametrize(
    ("target", "tool"), [("require-tools", "bash-ProjectTools"), ("precheck", "bash-lib")]
)
def test_too_old_tool_names_install_command(tmp_path, target, tool):
    """require-tools und precheck (BashLib aus pipx) prüfen über devtools check: ist das
    Werkzeug älter als der Tag verlangt, Abbruch mit dem Installationsbefehl samt Tag."""
    tag = "v99.0.0+991231.0000.aaaaa"
    checkout = checkout_with_tags(tmp_path, tag)
    env = {key: value for key, value in isolated_env(tmp_path).items() if key != "BASH_LIBS"}
    env["NO_COLOR"] = "1"
    result = subprocess.run(
        ["make", "--no-print-directory", "-C", str(checkout), target],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert f"pipx install --force git+https://github.com/MikeMitterer/{tool}.git@{tag}" in output
    assert "99.0.0" in output


@pytest.mark.skipif(shutil.which("pipx") is None, reason="pipx fehlt")
def test_current_tools_pass_require_tools(tmp_path):
    """Mit den Tags aus .dev-tools.conf.sh läuft require-tools ohne Ausgabe durch."""
    env = isolated_env(tmp_path)
    result = subprocess.run(
        ["make", "--no-print-directory", "-C", str(ROOT), "require-tools"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, "", ""), result.stderr


def git(checkout: Path, *args: str) -> None:
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    subprocess.run(["git", "-C", str(checkout), *identity, *args], capture_output=True, check=True)


def scratch_repo(folder: Path, own_theme: bool = True) -> Path:
    """Wegwerf-Repo mit Makefile und .dev-tools.conf.sh, ein Commit mit Release-Tag v1.2.3 und
    darauf ein näherer Tag deploy-2026-11. own_theme: eine .venv/bin/clitheme wie nach make
    setup, hier der Befehl der Test-venv."""
    checkout = folder / "checkout"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh"):
        shutil.copy(ROOT / name, checkout / name)
    if own_theme:
        (checkout / ".venv" / "bin").mkdir(parents=True)
        (checkout / ".venv" / "bin" / "clitheme").symlink_to(THEME_COMMAND)
    git(checkout, "init", "-q")
    git(checkout, "add", ".")
    git(checkout, "commit", "-qm", "release")
    git(checkout, "tag", "v1.2.3")
    git(checkout, "commit", "-q", "--allow-empty", "-m", "deploy")
    git(checkout, "tag", "deploy-2026-11")
    return checkout


def hint_rows(checkout: Path, path: str) -> dict[str, str]:
    """make hints ohne Farben, je Beschriftung der Wert; PATH ist path mit einem pipx-Ersatz
    ohne Netz davor."""
    env = isolated_env(checkout.parent)
    env["PATH"] = f"{fake_pipx(checkout.parent)}{os.pathsep}{path}"
    result = subprocess.run(
        [shutil.which("make"), "--no-print-directory", "-C", str(checkout), "hints"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    rows = {}
    for line in ANSI.sub("", result.stdout).splitlines():
        label, _, value = line.strip().partition("  ")
        rows[label] = value.strip()
    return rows


def test_hints_install_from_git_uses_release_tag_not_deploy_tag(tmp_path):
    """make hints holt Adresse und Tag über repo-info: aus einem SSH-Remote wird https, und ein
    näherer deploy-Tag zählt nicht, der Installationsbefehl nennt den v-Tag."""
    checkout = scratch_repo(tmp_path)
    git(checkout, "remote", "add", "origin", "git@github.com:Example/scratch.git")
    rows = hint_rows(checkout, os.environ["PATH"])
    assert rows["Aus Git"] == "pipx install 'git+https://github.com/Example/scratch.git@v1.2.3'"
    assert rows["Repository"] == "https://github.com/Example/scratch"


def test_hints_without_remote_show_repo_info_replacement(tmp_path):
    """Ohne Remote stehen in make hints der Ersatz von repo-info, kein Installationsbefehl."""
    checkout = scratch_repo(tmp_path)
    replacement = subprocess.run(
        ["repo-info", "--url"], cwd=checkout, capture_output=True, text=True, check=False
    ).stdout.strip()
    assert replacement and not replacement.startswith("http"), replacement
    rows = hint_rows(checkout, os.environ["PATH"])
    assert rows["Aus Git"] == rows["Repository"] == replacement


def test_hints_without_repo_info_point_to_require_tools(tmp_path):
    """Fehlt repo-info, verweist make hints auf require-tools, statt leere Zeilen zu zeigen."""
    checkout = scratch_repo(tmp_path)
    git(checkout, "remote", "add", "origin", "https://github.com/Example/scratch.git")
    bin_dir = tmp_path / "tools"
    bin_dir.mkdir()
    for tool in ("bash", "git", "sed", "tr", "wc", "grep", "basename"):
        (bin_dir / tool).symlink_to(shutil.which(tool))
    rows = hint_rows(checkout, str(bin_dir))
    assert rows["Aus Git"] == rows["Repository"] == "nicht abrufbar: make require-tools"


def test_makefile_without_makelib_and_own_layout():
    """Kein DEV_MAKE, kein MakeLib-Include, keine THEME_*-Ersatzwerte, kein awk in help und kein
    hint_row; Theme, help und hints laufen über clitheme export, make-help und rows."""
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    for old in ("DEV_MAKE", "colours.mk", "hint_row", "MAINTAINER_MARK"):
        assert old not in text, old
    assert not re.search(r"^THEME_\w+ *\?=", text, re.M)
    help_recipe = text.split("\nhelp:", 1)[1].split("\n\n", 1)[0]
    assert "awk" not in help_recipe and "make-help" in text
    assert "export --make" in text and "rows" in text


def plain_tools(folder: Path) -> str:
    """PATH ohne clitheme: nur die Werkzeuge, die Makefile und Ersatz brauchen."""
    bin_dir = folder / "plain-bin"
    bin_dir.mkdir()
    for tool in ("bash", "git", "sed", "tr", "wc", "grep", "expand", "basename", "printf"):
        if shutil.which(tool):
            (bin_dir / tool).symlink_to(shutil.which(tool))
    return str(bin_dir)


def test_help_and_hints_without_cli_theme_stay_plain(tmp_path):
    """Ohne clitheme (weder .venv noch PATH) enden help und hints mit Exit 0; help zeigt die
    Targets als schlichte Liste, hints die Zeilen ohne Theme."""
    checkout = scratch_repo(tmp_path, own_theme=False)
    env = isolated_env(tmp_path)
    env["PATH"] = f"{fake_pipx(tmp_path)}{os.pathsep}{plain_tools(tmp_path)}"
    results = {
        target: subprocess.run(
            [shutil.which("make"), "--no-print-directory", "-C", str(checkout), target],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        for target in ("help", "hints")
    }
    assert results["help"].returncode == 0, results["help"].stderr
    lines = results["help"].stdout.splitlines()
    assert any(re.fullmatch(r"  help +Alle verfügbaren Befehle anzeigen", line) for line in lines)
    assert "Setup" in lines and "##" not in results["help"].stdout
    assert ANSI.search(results["help"].stdout) is None
    assert results["hints"].returncode == 0, results["hints"].stderr
    assert "Aus Git" in results["hints"].stdout and "Repository" in results["hints"].stdout


def test_help_uses_make_help_of_the_own_venv(tmp_path):
    """Mit clitheme in der .venv des Checkouts zeigt help Gruppen als Überschrift und die
    Targets in Spalten, mit [Maintainer]-Markierung, ohne Rohzeilen ##@."""
    checkout = scratch_repo(tmp_path)
    env = isolated_env(tmp_path)
    env["PATH"] = plain_tools(tmp_path)
    output = subprocess.run(
        [shutil.which("make"), "--no-print-directory", "-C", str(checkout), "help"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    ).stdout
    lines = output.splitlines()
    assert "  Setup" in lines and "##@" not in output
    setup = next(line for line in lines if line.split()[:1] == ["setup"])
    # Ohne Theme-Datei (NO_THEME) gelten die classic-Abstände I_ROW=7, W_KEY=21, GAP=2.
    assert setup.startswith(" " * 7 + "setup") and setup.index("Bereit") == 7 + 21 + 2
    assert any(line.endswith("[Maintainer]") for line in lines if "tag-major" in line)


@pytest.mark.skipif(shutil.which("bashlib-path") is None, reason="BashLib fehlt")
def test_help_header_follows_language_through_bashlib(tmp_path):
    """Der Kopf von help kommt aus showMakeHeader von BashLib: deutsch bei deutscher Sprache,
    sonst englisch; ohne BashLib englisch als schlichter Text."""
    checkout = scratch_repo(tmp_path)
    bash_libs = subprocess.run(["bashlib-path"], capture_output=True, text=True).stdout.strip()

    def header(lang: str, libs: str) -> list[str]:
        env = isolated_env(tmp_path)
        for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
            env.pop(name, None)
        env.update(LANG=lang, BASH_LIBS=libs)
        output = subprocess.run(
            [shutil.which("make"), "--no-print-directory", "-C", str(checkout), "help"],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        ).stdout
        return output.splitlines()[:4]

    german = ["", "Verwende `make <target>', wobei <target> eines der folgenden ist", ""]
    assert header("de_AT.UTF-8", bash_libs) == [*german, "Projekt: checkout"]
    english = ["", "Please use `make <target>' where <target> is one of", ""]
    assert header("en_US.UTF-8", bash_libs) == [*english, "Project: checkout"]
    assert header("de_AT.UTF-8", str(tmp_path / "no-bashlib")) == [*english, "Project: checkout"]


# Nachricht mit allem, was Make oder die Shell auswerten würden; sie muss wörtlich ankommen.
HOSTILE_MSG = 'Ein "Zitat" & $HOME $$ $(shell touch PWNED)'


@pytest.mark.skipif(shutil.which("bashlib-path") is None, reason="BashLib fehlt")
def test_msg_reaches_tag_unevaluated(tmp_path):
    """MSG von der Kommandozeile wertet Make nie aus: make -n help führt nichts darin aus, und
    make tag-patch übernimmt die Nachricht wörtlich in den Tag (tag-version). Danach ist
    CHANGELOG.md committet, englisch auch unter deutscher Sprache."""
    checkout = scratch_repo(tmp_path)
    (checkout / "VERSION").write_text("1.2.3\n")
    git(checkout, "add", "VERSION")
    git(checkout, "commit", "-qm", "version")
    env = isolated_env(tmp_path)
    env["BASH_LIBS"] = subprocess.run(
        ["bashlib-path"], capture_output=True, text=True
    ).stdout.strip()
    for name in ("AUTHOR", "COMMITTER"):
        env.update({f"GIT_{name}_NAME": "Test", f"GIT_{name}_EMAIL": "test@example.invalid"})
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        env.pop(name, None)
    env["LANG"] = "de_AT.UTF-8"

    def make(*args: str) -> None:
        subprocess.run(
            [shutil.which("make"), "--no-print-directory", "-C", str(checkout), *args],
            capture_output=True,
            env=env,
            check=True,
            timeout=120,
        )

    make("-n", "help", f"MSG={HOSTILE_MSG}")
    assert not (checkout / "PWNED").exists()
    make("tag-patch", f"MSG={HOSTILE_MSG}")
    assert not (checkout / "PWNED").exists()
    message = subprocess.run(
        ["git", "-C", str(checkout), "tag", "-l", "v1.2.4*", "--format=%(contents:subject)"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert message == HOSTILE_MSG
    changelog = (checkout / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Generated from release tags" in changelog and HOSTILE_MSG in changelog
    status = ["git", "-C", str(checkout), "status", "--porcelain", "--", "CHANGELOG.md"]
    assert subprocess.run(status, capture_output=True, text=True, check=True).stdout == ""
