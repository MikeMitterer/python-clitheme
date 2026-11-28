"""Makefile: help, hints, install und Werkzeugprüfung; Ausgabe über make.lib.sh und cli.lib.sh
von CLITheme, Theme über clitheme."""

import functools
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import Sandbox

ROOT = Path(__file__).resolve().parents[1]
ANSI = re.compile(r"\x1b\[[0-9;]*m|\x1b\(B")
# Der Befehl clitheme der Test-venv; ein Wegwerf-Checkout bekommt ihn als eigene .venv.
THEME_COMMAND = Path(sys.executable).parent / "clitheme"


@functools.cache
def bash_libs() -> str:
    """BashLib-Ordner wie im Makefile: aus .tools/ dieses Checkouts (make setup), sonst von einem
    bashlib-path im PATH; BashLib ist Voraussetzung des Makefiles."""
    local = ROOT / ".tools" / "bin" / "bashlib-path"
    command = str(local) if local.exists() else shutil.which("bashlib-path")
    if command is None:
        pytest.skip("BashLib fehlt: make setup")
    return subprocess.run([command], capture_output=True, text=True, check=True).stdout.strip()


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
    env.pop("CLITHEME_EXPORT", None)
    env.setdefault("BASH_LIBS", bash_libs())
    pipx_cache = folder / "cache" / "pipx"
    if pipx_venv_cache() and not os.path.lexists(pipx_cache):
        pipx_cache.parent.mkdir(parents=True, exist_ok=True)
        pipx_cache.symlink_to(pipx_venv_cache())
    return env


pytestmark = pytest.mark.skipif(shutil.which("make") is None, reason="make fehlt")


def test_help_head_shows_name_and_version(tmp_path):
    """Der Kopf von help nennt den Aufruf und „Projekt: Name Version“ (Version aus
    pyproject.toml), deutsch bei deutscher Sprache; die Beschreibungen enthalten keine
    Platzhalter, und keine Zeile ist länger als 100 Zeichen."""
    env = dict(isolated_env(tmp_path), LANG="de_AT.UTF-8")
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        env.pop(name, None)
    result = subprocess.run(
        ["make", "--no-print-directory", "-C", str(ROOT), "help"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    output = ANSI.sub("", result.stdout)
    version = re.search(r'(?m)^version = "(.+)"$', (ROOT / "pyproject.toml").read_text())[1]
    assert output.splitlines()[:4] == [
        "",
        "Verwende `make <target>', wobei <target> eines der folgenden ist",
        "",
        f"Projekt: {ROOT.name} {version}",
    ]
    assert "{" not in output and "Maintainer" not in output
    assert all(len(line) <= 100 for line in output.splitlines())
    # version und tags entfallen: die Version steht im Kopf, der Release-Tag in make hints.
    assert not re.search(r"(?m)^ +(version|tags) ", output), output


def fake_pipx(folder: Path) -> Path:
    """pipx-Ersatz in folder/bin, der seine Argumente zeilenweise nach folder/args schreibt."""
    bin_dir = folder / "bin"
    bin_dir.mkdir()
    script = bin_dir / "pipx"
    script.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{folder / 'args'}'\n")
    script.chmod(0o755)
    return bin_dir


def test_install_target_in_help_before_setup(tmp_path):
    """install steht in der Gruppe Setup direkt vor setup; die Zeile bleibt unter 100 Zeichen."""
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
    assert lines[setup - 1].split()[0] == "install", lines[setup - 1 : setup + 1]
    assert "Arbeitskopie" in lines[setup - 1]
    assert all(len(line) <= 100 for line in lines), max(lines, key=len)


def fake_commands(folder: Path, devtools: bool = True, installed: str = "") -> Path:
    """pipx- und devtools-Ersatz in folder/fake-bin; jeder Aufruf hängt seine Argumente an
    folder/<name>-calls an. devtools exec -- … führt den Befehl aus, pipx list --short gibt
    installed aus, und pipx install git+…python-devtools… legt devtools an. devtools --project
    tstamp ZIEL legt nur einen fehlenden Stempel an, ohne Eintrag: Das Makefile ruft es bei jedem
    Einlesen, und wie beim echten tstamp bleibt ein vorhandener unberührt."""
    bin_dir = folder / "fake-bin"
    bin_dir.mkdir()
    devtools_script = folder / "devtools-script"
    devtools_script.write_text(
        '#!/bin/sh\nif [ "$1 $2" = "--project tstamp" ]; then\n'
        '  [ -e "$3" ] || { /bin/mkdir -p "${3%/*}" && : > "$3"; }; exit\nfi\n'
        f"printf '%s\\n' \"$@\" ::end >> '{folder / 'devtools-calls'}'\n"
        'shift 2\nexec "$@"\n'
    )
    devtools_script.chmod(0o755)
    # Wie das echte pipx: ohne --quiet eine Meldung bei Erfolg; mit FAKE_PIPX_FAIL scheitern
    # install und uninstall mit dieser Meldung auf stderr.
    (bin_dir / "pipx").write_text(
        f"#!/bin/sh\nprintf '%s\\n' \"$@\" ::end >> '{folder / 'pipx-calls'}'\n"
        f"[ \"$1 $2\" = \"list --short\" ] && {{ printf '%s' '{installed}'; exit 0; }}\n"
        '[ -n "$FAKE_PIPX_FAIL" ] && { echo "$FAKE_PIPX_FAIL" >&2; exit 1; }\n'
        f"case \"$*\" in *python-devtools*) cp '{devtools_script}' '{bin_dir}/devtools';; esac\n"
        'case " $* " in *" --quiet "*) ;; *) echo "done! ✨ 🌟 ✨";; esac\n'
    )
    (bin_dir / "pipx").chmod(0o755)
    if devtools:
        shutil.copy(devtools_script, bin_dir / "devtools")
    return bin_dir


def calls(path: Path) -> list[list[str]]:
    """Aufrufe eines Ersatzbefehls aus fake_commands, je Aufruf die Argumente."""
    if not path.exists():
        return []
    result, current = [], []
    for line in path.read_text().splitlines():
        if line == "::end":
            result.append(current)
            current = []
        else:
            current.append(line)
    return result


def run_make(checkout: Path, target: str, env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [shutil.which("make"), "--no-print-directory", "-C", str(checkout), target],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def set_up_venv(checkout: Path) -> None:
    """Eine eingerichtete .venv wie nach make setup: bin/python ist der Interpreter der Tests,
    die Stempel sind aktuell. So richtet make install nichts ein."""
    (checkout / ".venv" / "bin").mkdir(parents=True)
    (checkout / ".venv" / "bin" / "python").symlink_to(sys.executable)
    (checkout / ".venv" / ".dependencies").touch()
    (checkout / ".venv" / ".installed").touch()


EDITABLE = ["install", "--force", "--quiet", "--editable"]


def test_install_runs_pipx_through_devtools_exec_with_absolute_path(tmp_path):
    """make install ruft über devtools exec (Zuordnung der lokalen Repos) pipx install --quiet
    --editable mit dem absoluten Checkout-Pfad, auch wenn er Leerzeichen, Apostroph und $(…)
    enthält. Bei Erfolg steht keine Meldung von pipx da."""
    checkout = tmp_path / "it's $(uname) dir"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh"):
        shutil.copy(ROOT / name, checkout / name)
    set_up_venv(checkout)
    env = isolated_env(tmp_path)
    env["PATH"] = f"{fake_commands(tmp_path)}{os.pathsep}{env['PATH']}"
    result = run_make(checkout, "install", env)
    assert result.returncode == 0, result.stderr
    assert calls(tmp_path / "devtools-calls") == [["exec", "--", "pipx", *EDITABLE, str(checkout)]]
    assert calls(tmp_path / "pipx-calls") == [[*EDITABLE, str(checkout)]]
    assert "done!" not in result.stdout + result.stderr


def test_install_shows_pipx_error_and_fails(tmp_path):
    """Scheitert pipx, steht dessen Fehlermeldung da und make install endet mit Exit ungleich 0;
    ebenso make uninstall."""
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh", "pyproject.toml"):
        shutil.copy(ROOT / name, checkout / name)
    set_up_venv(checkout)
    env = isolated_env(tmp_path)
    bin_dir = fake_commands(tmp_path, installed="mmit-clitheme 0.14.0\n")
    env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    env["FAKE_PIPX_FAIL"] = "Cannot determine package name from spec"
    for target in ("install", "uninstall"):
        result = run_make(checkout, target, env)
        assert result.returncode != 0, target
        assert "Cannot determine package name from spec" in result.stderr, target


def test_install_without_devtools_installs_starter_first(tmp_path):
    """Fehlt devtools im PATH, installiert make install zuerst den Starter mit Quelle und Tag aus
    .dev-tools.conf.sh und danach die Arbeitskopie."""
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh"):
        shutil.copy(ROOT / name, checkout / name)
    set_up_venv(checkout)
    config = (ROOT / ".dev-tools.conf.sh").read_text()
    source = re.search(r"(?m)^DEVTOOLS_SOURCE=(.*)$", config).group(1)
    tag = re.search(r"(?m)^DEVTOOLS_TAG=(.*)$", config).group(1)
    env = isolated_env(tmp_path)
    path = minimal_path(tmp_path, "cp", "dirname")
    env["PATH"] = f"{fake_commands(tmp_path, devtools=False)}{os.pathsep}{path}"
    result = run_make(checkout, "install", env)
    assert result.returncode == 0, result.stderr
    assert calls(tmp_path / "pipx-calls") == [
        ["install", "--quiet", f"{source}@{tag}"],
        [*EDITABLE, str(checkout)],
    ]
    assert "done!" not in result.stdout + result.stderr


def test_install_in_linked_worktree_names_main_checkout(tmp_path):
    """Im verknüpften Worktree bricht make install vor jeder Installation ab und nennt den
    Hauptcheckout; ein Worktree verschwindet beim Aufräumen. Der genannte Befehl bleibt bei
    Apostroph und Leerzeichen im Pfad kopierbar, ohne Backslash: BashLib gibt mit printf %b aus."""
    main = tmp_path / "it's main"
    main.mkdir()
    checkout = scratch_repo(main)
    worktree = tmp_path / "worktree"
    git(checkout, "worktree", "add", "-q", "--detach", str(worktree))
    env = isolated_env(tmp_path)
    env["PATH"] = f"{fake_commands(tmp_path)}{os.pathsep}{env['PATH']}"
    result = run_make(worktree, "install", env)
    assert result.returncode != 0
    command = re.search(r"make -C .* install", ANSI.sub("", result.stderr))
    assert command, result.stderr
    assert "\\" not in command.group(0)
    syntax = subprocess.run(["bash", "-n", "-c", command.group(0)], capture_output=True, text=True)
    assert syntax.returncode == 0, syntax.stderr
    words = subprocess.run(
        ["bash", "-c", 'eval "set -- $1"; printf %s "$3"', "-", command.group(0)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert words.stdout == str(checkout)
    assert calls(tmp_path / "pipx-calls") == []


def test_uninstall_removes_package_or_says_not_installed(tmp_path):
    """make uninstall entfernt mmit-clitheme über pipx; ist es nicht installiert, sagt es das und
    endet mit Exit 0."""
    for name, installed in (("installed", "mmit-clitheme 0.8.1\n"), ("missing", "other 1.0\n")):
        folder = tmp_path / name
        folder.mkdir()
        checkout = folder / "checkout"
        checkout.mkdir()
        for file in ("Makefile", ".dev-tools.conf.sh", "pyproject.toml"):
            shutil.copy(ROOT / file, checkout / file)
        env = isolated_env(folder)
        env["PATH"] = f"{fake_commands(folder, installed=installed)}{os.pathsep}{env['PATH']}"
        result = run_make(checkout, "uninstall", env)
        assert result.returncode == 0, result.stderr
        removed = ["uninstall", "--quiet", "mmit-clitheme"] in calls(folder / "pipx-calls")
        assert removed == (name == "installed"), calls(folder / "pipx-calls")
        if name == "missing":
            assert "nicht installiert" in result.stdout + result.stderr
        assert "done!" not in result.stdout + result.stderr


def test_clean_resets_checkout_only(tmp_path):
    """make clean entfernt .venv, .tools, dist und build im Checkout; Quellen, die
    Git-Konfiguration und alles außerhalb bleiben."""
    checkout = scratch_repo(tmp_path, own_theme=False)
    git(checkout, "config", "core.hooksPath", ".githooks")
    for folder in (".venv/bin", ".tools/bin", "dist", "build"):
        (checkout / folder).mkdir(parents=True)
        (checkout / folder / "file").write_text("x\n")
    outside = tmp_path / "outside.txt"
    outside.write_text("x\n")
    result = run_make(checkout, "clean", isolated_env(tmp_path))
    assert result.returncode == 0, result.stderr
    assert [
        name for name in (".venv", ".tools", "dist", "build") if (checkout / name).exists()
    ] == []
    assert (checkout / "Makefile").exists() and outside.exists()
    hooks = subprocess.run(
        ["git", "-C", str(checkout), "config", "core.hooksPath"], capture_output=True, text=True
    )
    assert hooks.stdout.strip() == ".githooks"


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


def python_minimum() -> str:
    """Mindestversion des Projekts aus requires-python in pyproject.toml, etwa 3.11."""
    found = re.search(
        r'requires-python *= *">= *([0-9]+\.[0-9]+)"', (ROOT / "pyproject.toml").read_text()
    )
    assert found, "requires-python nicht lesbar"
    return found.group(1)


def older_python() -> str | None:
    """Ein vorhandener Interpreter unter der Mindestversion, sonst None."""
    major, minor = (int(part) for part in python_minimum().split("."))
    for lower in range(minor - 1, 5, -1):
        name = f"python{major}.{lower}"
        if shutil.which(name):
            return name
    return None


@pytest.mark.skipif(older_python() is None, reason="kein Python unter der Mindestversion")
def test_setup_with_too_old_python_names_the_minimum(tmp_path):
    """Ein Interpreter unter requires-python bricht die Einrichtung ab und nennt die verlangte
    Version; eine venv entsteht dabei nicht (in .venv/ liegt nur der Abhängigkeitsstempel). Wie
    im frischen Checkout: ohne BashLib und mit
    knappem PATH, denn die Regel läuft vor make setup und hat BashLib dann noch nicht."""
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh", "pyproject.toml"):
        shutil.copy(ROOT / name, checkout / name)
    old = older_python()
    env = isolated_env(tmp_path)
    env["BASH_LIBS"] = ""
    # env: Das Makefile startet devtools über env -u GIT_… ($(DEV_TOOLS)).
    env["PATH"] = f"{fake_commands(tmp_path)}{os.pathsep}{minimal_path(tmp_path, old, 'env')}"
    env["PYTHON_BOOTSTRAP"] = old
    result = run_make(checkout, ".venv/.installed", env)
    output = ANSI.sub("", result.stdout + result.stderr)
    assert result.returncode != 0, output
    assert old in output and python_minimum() in output, output
    assert not (checkout / ".venv" / "bin").exists()
    assert calls(tmp_path / "pipx-calls") == []


def setup_env(folder: Path, installs: Path) -> dict[str, str]:
    """Umgebung ohne BASH_LIBS mit einem devtools-Ersatz für setup: install hängt eine Zeile an
    installs und legt ein bashlib-path an, das auf die BashLib dieses Checkouts zeigt, sonst
    nichts; check meldet ein Werkzeug als fehlend ohne .tools/ oder mit TOO_OLD; tstamp legt den
    Abhängigkeitsstempel nur an, wenn er fehlt; exec (pip in der .venv) tut nichts."""
    bin_dir = folder / "fake-bin"
    bin_dir.mkdir()
    (bin_dir / "devtools").write_text(
        "#!/bin/sh\n"
        'case "$1 $2" in\n'
        '"--project tstamp") [ -e "$3" ] || { mkdir -p "${3%/*}" && : > "$3"; } ;;\n'
        f"\"--project install\") echo install >> '{installs}'; mkdir -p .tools/bin\n"
        f"  printf '#!/bin/sh\\necho %s\\n' '{bash_libs()}' > .tools/bin/bashlib-path\n"
        "  chmod +x .tools/bin/bashlib-path ;;\n"
        '"--project check") [ -x .tools/bin/bashlib-path ] && [ -z "$TOO_OLD" ] || {\n'
        '  echo "  ✗ $3 zu alt: pipx install $3@$TOO_OLD" >&2; exit 1; } ;;\n'
        "esac\n"
    )
    (bin_dir / "devtools").chmod(0o755)
    env = isolated_env(folder)
    env.pop("BASH_LIBS")
    env["NO_COLOR"] = "1"
    env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    return env


def test_fresh_checkout_sets_up_instead_of_aborting(tmp_path):
    """Im frischen Checkout ohne .tools/ und ohne BASH_LIBS richten require-setup (vor check,
    test, lint), help (Version im Kopf über BashLib) und require-tools (wie precheck vor tag-*)
    über make setup ein, statt abzubrechen; genau einmal, solange die Einrichtung aktuell ist.
    Reicht setup nicht, bricht require-tools mit dem Grund von devtools ab (devtools-Ersatz:
    setup_env)."""
    checkout = scratch_repo(tmp_path, own_theme=False)
    (checkout / "VERSION").write_text("1.2.3\n")
    (checkout / ".venv" / "bin").mkdir(parents=True)
    (checkout / ".venv" / "bin" / "python").symlink_to(sys.executable)
    installs = tmp_path / "installs"
    env = setup_env(tmp_path, installs)

    def make(target: str, expected_installs: int, returncode: int = 0) -> str:
        result = run_make(checkout, target, env)
        output = result.stdout + result.stderr
        assert (result.returncode != 0) == (returncode != 0), (target, output)
        count = len(installs.read_text().splitlines()) if installs.exists() else 0
        assert count == expected_installs, (target, output)
        return output

    make("require-setup", 1)
    assert (checkout / ".venv" / ".installed").exists()
    make("require-setup", 1)
    shutil.rmtree(checkout / ".tools")
    assert "1.2.3" in make("help", 2)
    make("help", 2)
    shutil.rmtree(checkout / ".tools")
    make("require-tools", 3)
    make("require-tools", 3)
    env["TOO_OLD"] = "v99.0.0"
    assert "projecttools zu alt: pipx install projecttools@v99.0.0" in make("require-tools", 4, 2)


@pytest.mark.parametrize("damage", ["toter Link", "fehlender Interpreter"])
def test_dead_venv_is_rebuilt_although_stamps_are_current(tmp_path, damage):
    """Startet .venv/bin/python nicht mehr (toter Link nach einem Python-Wechsel durch Homebrew
    oder fehlender Interpreter), während .installed jünger ist als die Abhängigkeiten, bauen
    setup (worktree_setup von agent-lessons) und require-setup (vor check, test, lint) die .venv
    in einem Aufruf neu; danach gilt die Einrichtung als aktuell."""
    checkout = scratch_repo(tmp_path, own_theme=False)
    shutil.copy(ROOT / "pyproject.toml", checkout / "pyproject.toml")
    env = setup_env(tmp_path, tmp_path / "installs")
    python = checkout / ".venv" / "bin" / "python"
    current = [shutil.which("make"), "-q", "-C", str(checkout), ".venv/.installed"]

    assert run_make(checkout, "setup", env).returncode == 0
    for target in ("setup", "require-setup"):
        assert subprocess.run(current, env=env, check=False).returncode == 0, target
        python.unlink()
        if damage == "toter Link":
            python.symlink_to(tmp_path / "python@3.99" / "bin" / "python3.99")
        result = run_make(checkout, target, env)
        assert result.returncode == 0, (target, result.stdout + result.stderr)
        assert subprocess.run([python, "-c", ""], check=False).returncode == 0, target
        assert subprocess.run(current, env=env, check=False).returncode == 0, target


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
    """Wegwerf-Repo mit Makefile, .dev-tools.conf.sh und den Bash-Libs (src/cli_theme/bash), ein
    Commit mit Release-Tag v1.2.3 und darauf ein näherer Tag deploy-2026-11. own_theme: eine
    .venv/bin/clitheme wie nach make setup, hier der Befehl der Test-venv."""
    checkout = folder / "checkout"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh"):
        shutil.copy(ROOT / name, checkout / name)
    shutil.copytree(ROOT / "src" / "cli_theme" / "bash", checkout / "src" / "cli_theme" / "bash")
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
    näherer deploy-Tag zählt nicht; der Installationsbefehl und „Letzter Release“ nennen den
    v-Tag."""
    checkout = scratch_repo(tmp_path)
    git(checkout, "remote", "add", "origin", "git@github.com:Example/scratch.git")
    rows = hint_rows(checkout, os.environ["PATH"])
    assert rows["Aus Git"] == "pipx install 'git+https://github.com/Example/scratch.git@v1.2.3'"
    assert rows["Repository"] == "https://github.com/Example/scratch"
    assert rows["Letzter Release"] == "v1.2.3"


def test_hints_without_remote_show_repo_info_replacement(tmp_path):
    """Ohne Remote stehen in make hints der Ersatz von repo-info, kein Installationsbefehl."""
    checkout = scratch_repo(tmp_path)
    replacement = subprocess.run(
        ["repo-info", "--url"],
        cwd=checkout,
        capture_output=True,
        text=True,
        check=False,
        env=isolated_env(tmp_path),
    ).stdout.strip()
    assert replacement and not replacement.startswith("http"), replacement
    rows = hint_rows(checkout, os.environ["PATH"])
    assert rows["Aus Git"] == rows["Repository"] == replacement


def test_hints_commands_stay_copyable_with_apostrophe_in_path(tmp_path):
    """Der Befehl für die Arbeitskopie bleibt bei Apostroph und Leerzeichen im Pfad kopierbar,
    ohne Backslash: BashLib gibt mit printf %b aus."""
    main = tmp_path / "it's main"
    main.mkdir()
    checkout = scratch_repo(main)
    command = hint_rows(checkout, os.environ["PATH"])["Arbeitskopie"]
    assert "\\" not in command, command
    syntax = subprocess.run(["bash", "-n", "-c", command], capture_output=True, text=True)
    assert syntax.returncode == 0, syntax.stderr
    words = subprocess.run(
        ["bash", "-c", 'eval "set -- $1"; printf %s "${3}"', "-", command],
        capture_output=True,
        text=True,
        check=True,
    )
    assert words.stdout == str(checkout)


def minimal_path(folder: Path, *extra: str) -> str:
    """PATH mit den Grundbefehlen für make hints und den Befehlen extra, ohne devtools."""
    bin_dir = folder / "tools"
    bin_dir.mkdir()
    for tool in ("bash", "git", "sed", "tr", "wc", "grep", "basename", *extra):
        (bin_dir / tool).symlink_to(shutil.which(tool))
    return str(bin_dir)


def test_hints_without_repo_info_point_to_require_tools(tmp_path):
    """Fehlt repo-info, verweist make hints auf require-tools, statt leere Zeilen zu zeigen."""
    checkout = scratch_repo(tmp_path)
    git(checkout, "remote", "add", "origin", "https://github.com/Example/scratch.git")
    rows = hint_rows(checkout, minimal_path(tmp_path))
    assert rows["Aus Git"] == rows["Repository"] == "nicht abrufbar: make require-tools"


def test_hints_point_tools_to_setup(tmp_path):
    """Die Werkzeuge richtet make setup ein; make hints nennt dafür keinen Installationsbefehl
    und keinen Ersatz „nicht abrufbar“, auch nicht ohne devtools im PATH."""
    for name in ("own", "without-devtools"):
        folder = tmp_path / name
        folder.mkdir()
        checkout = scratch_repo(folder)
        git(checkout, "remote", "add", "origin", "https://github.com/Example/scratch.git")
        path = os.environ["PATH"] if name == "own" else minimal_path(folder, "repo-info")
        rows = hint_rows(checkout, path)
        tools = [label for label in rows if "ProjectTools" in label and "BashLib" in label]
        assert len(tools) == 1 and rows[tools[0]] == "make setup", rows
        assert not any(value.startswith("nicht abrufbar") for value in rows.values()), rows


def test_status_lines_come_from_own_cli_lib_without_bashlib(tmp_path):
    """Statuszeilen ($(STATUS)) kommen aus src/cli_theme/bash/cli.lib.sh des Checkouts, auch ohne
    BashLib; erkennbar an der Einrückung aus einem geerbten Theme-Export. Ohne clitheme und ohne
    Export bleibt die Zeile schlicht und ohne Hinweis auf stderr."""
    checkout = scratch_repo(tmp_path, own_theme=False)
    exported = subprocess.run(
        [str(THEME_COMMAND), "export", "--bash"],
        env=dict(os.environ, CLI_THEME="mono"),
        capture_output=True,
        text=True,
        check=True,
    ).stdout.replace("\n", " ")
    wide = exported.replace("THEME_INDENT_GROUP='  '", "THEME_INDENT_GROUP='    '")
    assert wide != exported
    env = isolated_env(tmp_path)
    env["BASH_LIBS"] = ""
    env["PATH"] = minimal_path(tmp_path, "env", "rm")
    message = "✓ Checkout zurückgesetzt, neu einrichten: make setup"
    result = run_make(checkout, "clean", dict(env, CLITHEME_EXPORT=wide))
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"    {message}\n", result.stdout
    result = run_make(checkout, "clean", env)
    assert (result.returncode, result.stdout, result.stderr) == (0, f"  {message}\n", "")


def test_makefile_prints_only_through_own_libs():
    """Nach der Makefile-Konvention: kein MakeLib, keine Farben oder THEME_*-Werte im Makefile,
    kein eigenes Rezept für help und hints; help, info und hints laden make.lib.sh dieses
    Checkouts über BASH_ENV, nichts davon kommt aus BashLib, und kein Makro holt das Theme."""
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    for old in ("DEV_MAKE", "colours.mk", "hint_row", "THEME_COLOR", "RESET", "\\033", "awk"):
        assert old not in text, old
    for old in ("make-help", "rows", "— Maintainer", "export --make", "$(eval"):
        assert old not in text, old
    for old in ("printMakeValue", "printMakeHeading", "showMakeHeader", "clitheme_export"):
        assert old not in text, old
    assert "export CLI_LIBS := $(WORKSPACE)/src/cli_theme/bash" in text
    assert "help info hints: export BASH_ENV := $${CLI_LIBS}/make.lib.sh" in text
    assert "\t@showMakeTargets " in text


def plain_tools(folder: Path) -> str:
    """PATH ohne clitheme: nur die Werkzeuge, die Makefile und Ersatz brauchen."""
    bin_dir = folder / "plain-bin"
    bin_dir.mkdir()
    for tool in ("bash", "git", "sed", "tr", "wc", "grep", "expand", "basename", "printf"):
        if shutil.which(tool):
            (bin_dir / tool).symlink_to(shutil.which(tool))
    return str(bin_dir)


def test_missing_clitheme_notice_not_before_every_line(tmp_path):
    """Ohne clitheme und ohne geerbten Export zeigen help, info und hints am Terminal den Hinweis
    „clitheme fehlt“ höchstens einmal (T-78): Jede Rezeptzeile ist eine eigene Shell und lädt
    die Lib neu; die Werte stehen farblos in den Spalten des Themes."""
    checkout = scratch_repo(tmp_path, own_theme=False)
    env = isolated_env(tmp_path)
    env["PATH"] = f"{fake_pipx(tmp_path)}{os.pathsep}{plain_tools(tmp_path)}"
    terminal = Sandbox(tmp_path, env).terminal
    outputs = {}
    for target in ("help", "info", "hints"):
        command = [shutil.which("make"), "--no-print-directory", "-C", str(checkout), target]
        code, outputs[target] = terminal(command, 200)
        assert code == 0, outputs[target]
        assert outputs[target].count("clitheme fehlt") <= 1, outputs[target]
        assert ANSI.search(outputs[target]) is None, outputs[target]
    info = outputs["info"].replace("\r\n", "\n")
    assert re.search(r"\n {7}WORKSPACE {14}\S", info), info


def test_help_and_hints_without_cli_theme_stay_plain(tmp_path):
    """Ohne clitheme (weder .venv noch PATH) enden help und hints mit Exit 0, ohne Farben, mit
    den Abständen von classic."""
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
    assert any(re.fullmatch(r" {7}help +Alle verfügbaren Befehle anzeigen", line) for line in lines)
    assert "  Setup" in lines and "##" not in results["help"].stdout
    assert ANSI.search(results["help"].stdout) is None
    assert results["hints"].returncode == 0, results["hints"].stderr
    assert "Aus Git" in results["hints"].stdout and "Repository" in results["hints"].stdout


def test_help_uses_theme_of_the_own_venv(tmp_path):
    """Mit clitheme in der .venv des Checkouts zeigt help Gruppen als Überschrift und die
    Targets in den Spalten des Themes, ohne Rohzeilen ##@."""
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


# Nachricht mit allem, was Make oder die Shell auswerten würden; sie muss wörtlich ankommen.
HOSTILE_MSG = 'Ein "Zitat" & $HOME $$ $(shell touch PWNED)'


def test_msg_reaches_tag_unevaluated(tmp_path):
    """MSG von der Kommandozeile wertet Make nie aus: make -n help führt nichts darin aus, und
    make tag-patch übernimmt die Nachricht wörtlich in den Tag (tag-version). Danach ist
    CHANGELOG.md committet, englisch auch unter deutscher Sprache."""
    checkout = scratch_repo(tmp_path)
    # Die Werkzeuge dieses Checkouts (make setup), wie in einem eingerichteten Wegwerf-Repo.
    (checkout / ".tools").symlink_to(ROOT / ".tools")
    (checkout / "VERSION").write_text("1.2.3\n")
    git(checkout, "add", "VERSION")
    git(checkout, "commit", "-qm", "version")
    env = isolated_env(tmp_path)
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


def commit_with_hook(folder: Path, fakes: dict[str, str]) -> subprocess.CompletedProcess:
    """Commit in einem Wegwerf-Repo mit dem pre-commit-Hook dieses Checkouts; fakes sind
    Ersatzbefehle (Name → Shell-Skript) vorn im PATH."""
    checkout = scratch_repo(folder)
    hooks = checkout / ".githooks"
    hooks.mkdir()
    shutil.copy(ROOT / ".githooks" / "pre-commit", hooks / "pre-commit")
    git(checkout, "config", "core.hooksPath", ".githooks")
    bin_dir = folder / "fakes"
    bin_dir.mkdir()
    for name, script in fakes.items():
        (bin_dir / name).write_text(f"#!/bin/sh\n{script}\n")
        (bin_dir / name).chmod(0o755)
    env = isolated_env(folder)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    (checkout / "note.txt").write_text("x\n")
    git(checkout, "add", "note.txt")
    identity = ["-c", "user.name=Test", "-c", "user.email=t@example.invalid"]
    return subprocess.run(
        ["git", "-C", str(checkout), *identity, "commit", "-qm", "note"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_pre_commit_hook_without_tools_warns_and_commits(tmp_path):
    """Fehlt ProjectTools (make require-tools scheitert), warnt der pre-commit-Hook mit dem
    Grund von devtools und make setup in eigener Zeile und lässt den Commit durch; make check
    bleibt die harte Grenze. Ein make-Ersatz im PATH scheitert wie require-tools."""
    reason = "✗ ProjectTools fehlt (verlangt ab 0.8.0)"
    failure = "make: *** [Makefile:1: require-tools] Error 1"
    result = commit_with_hook(
        tmp_path, {"make": f"echo '  {reason}' >&2; echo '{failure}' >&2; exit 2"}
    )
    assert result.returncode == 0, result.stderr
    lines = [line.strip() for line in (result.stdout + result.stderr).splitlines()]
    assert "ProjectTools fehlt oder ist zu alt" in lines[0], lines
    assert reason in lines and "make setup" in lines, lines
    assert not any(line.startswith("make: ***") for line in lines), lines
    assert not any("make hints" in line for line in lines), lines


def test_pre_commit_hook_starts_devtools_without_git_variables(tmp_path):
    """Im pre-commit-Hook bekommt devtools weder GIT_INDEX_FILE noch GIT_DIR oder
    GIT_WORK_TREE, auch nicht im Snapshot von make docs-check: Ein Starter vor DevTools v0.5.1
    gäbe sie an pipx weiter, und pip klonte in den Index des Repos (T-37, T-41). docs-check
    selbst behält sie, es prüft damit den vorgemerkten Stand."""
    record = tmp_path / "env"
    line = "printf '%s %s GIT_INDEX_FILE=%s GIT_DIR=%s GIT_WORK_TREE=%s\\n' "
    values = '"$GIT_INDEX_FILE" "$GIT_DIR" "$GIT_WORK_TREE"'
    result = commit_with_hook(
        tmp_path,
        {
            "devtools": f"{line}devtools \"$1\" {values} >> '{record}'",
            "docs-check": f"{line}docs-check \"$1\" {values} >> '{record}'; echo Ergebnis",
        },
    )
    assert result.returncode == 0, result.stdout + result.stderr
    calls = record.read_text().splitlines()
    # Je make-Lauf mehrere devtools-Aufrufe (tstamp beim Einlesen, docs-check über den Starter),
    # zuletzt docs-check selbst.
    names = [call.split()[0] for call in calls]
    assert names[-1] == "docs-check" and set(names[:-1]) == {"devtools"}, calls
    assert len(names) >= 3, calls
    assert all(call.endswith("GIT_INDEX_FILE= GIT_DIR= GIT_WORK_TREE=") for call in calls[:-1])
    assert "GIT_DIR= " not in calls[-1], calls


def test_missing_starter_names_install_command(tmp_path):
    """Ohne den Starter devtools im PATH nennen require-tools und setup ihn samt
    Installationsbefehl mit Quelle und Tag aus .dev-tools.conf.sh, statt auf Netz oder
    Paketindex zu verweisen."""
    checkout = scratch_repo(tmp_path, own_theme=False)
    shutil.copy(ROOT / "pyproject.toml", checkout / "pyproject.toml")
    env = isolated_env(tmp_path)
    env["PATH"] = plain_tools(tmp_path)
    config = (ROOT / ".dev-tools.conf.sh").read_text()
    source = re.search(r"(?m)^DEVTOOLS_SOURCE=(.*)$", config)[1]
    tag = re.search(r"(?m)^DEVTOOLS_TAG=(.*)$", config)[1]
    for target in ("require-tools", "setup"):
        result = subprocess.run(
            [shutil.which("make"), "--no-print-directory", "-C", str(checkout), target],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert result.returncode != 0, (target, result.stdout)
        assert f"devtools fehlt: pipx install '{source}@{tag}'" in result.stderr, result.stderr
        assert "Paketindex" not in result.stderr, result.stderr
