"""make help: die Release-Targets nennen die Version vorher und nachher."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ANSI = re.compile(r"\x1b\[[0-9;]*m|\x1b\(B")

pytestmark = pytest.mark.skipif(shutil.which("make") is None, reason="make fehlt")


def help_lines(bash_libs: Path) -> dict[str, str]:
    """Hilfe ohne Farben, je Target die Beschreibung; BASH_LIBS zeigt auf bash_libs."""
    env = {key: value for key, value in os.environ.items() if key != "DEV_MAKE"}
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
    """Bei 1.4.9 zeigen tag-major, tag-minor und tag-patch 2.0.0, 1.5.0 und 1.4.10."""
    (tmp_path / "version.lib.sh").write_text("readProjectVersion() { echo 1.4.9; }\n")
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
    env = {key: value for key, value in os.environ.items() if key != "DEV_MAKE"}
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
    env = {key: value for key, value in os.environ.items() if key != "DEV_MAKE"}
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
    env = {key: value for key, value in os.environ.items() if key != "DEV_MAKE"}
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
    env = {key: value for key, value in os.environ.items() if key not in ("DEV_MAKE", "BASH_LIBS")}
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
def test_current_tools_pass_require_tools():
    """Mit den Tags aus .dev-tools.conf.sh läuft require-tools ohne Ausgabe durch."""
    env = {key: value for key, value in os.environ.items() if key != "DEV_MAKE"}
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


def scratch_repo(folder: Path) -> Path:
    """Wegwerf-Repo mit Makefile und .dev-tools.conf.sh, ein Commit mit Release-Tag v1.2.3 und
    darauf ein näherer Tag deploy-2026-11."""
    checkout = folder / "checkout"
    checkout.mkdir()
    for name in ("Makefile", ".dev-tools.conf.sh"):
        shutil.copy(ROOT / name, checkout / name)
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
    env = {key: value for key, value in os.environ.items() if key != "DEV_MAKE"}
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
