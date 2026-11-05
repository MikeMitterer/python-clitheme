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
