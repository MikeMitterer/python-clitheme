"""examples/: jedes Beispiel läuft mit dem Befehl aus examples/README.md und gibt mit NO_COLOR
den Bericht ohne Farbcodes aus. Fehlt eine Laufzeit, wird ihr Beispiel übersprungen. Bash und
Makefile laufen über cli.lib.sh und make.lib.sh; ihr Bericht ist vollständig festgehalten."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import Sandbox

ROOT = Path(__file__).resolve().parents[1]
# Laufzeit und Befehl je Beispiel, wie in examples/README.md; python ist die Test-venv.
EXAMPLES = {
    "bash": ["bash", "report.sh"],
    "make": ["make", "--no-print-directory", "report"],
    "node": ["node", "report.node.ts"],
    "deno": ["deno", "run", "--allow-run=clitheme", "report.deno.ts"],
    "python": [sys.executable, "report.py"],
}


# Bericht von Bash und Makefile über die Libs, mit dem Theme classic.
LIB_REPORT = """
  Build
       Project                demo
       Theme                  classic
       Server                 build-01
       Finished in 2 seconds.

  Checks
  ✓ Tests passed
  ! 2 options are deprecated
  ✗ Upload failed: no network

  Files
"""
BASH_FILES = """       dist/demo-1.0.0.tar.gz            Source archive
       dist/demo-1.0.0-py3-none-any.whl  Wheel for every platform

"""
MAKE_FILES = """       dist/demo-1.0.0.tar.gz
                              Source archive
       dist/demo-1.0.0-py3-none-any.whl
                              Wheel for every platform

"""


def example_env(tmp_path: Path) -> dict[str, str]:
    """clitheme und clilib-path der Test-venv vorn im PATH; Theme classic, der Export-Cache und
    die Theme-Dateien nur im Test; kein geerbter Theme-Export."""
    env = dict(
        os.environ,
        XDG_CACHE_HOME=str(tmp_path / "cache"),
        XDG_CONFIG_HOME=str(tmp_path / "config"),
        CLI_THEME="classic",
        LANG="en_US.UTF-8",
        PATH=f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
    )
    for name in ("CLITHEME_EXPORT", "CLI_LIBS", "NO_COLOR", "LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        env.pop(name, None)
    subprocess.run(["clitheme", "install"], env=env, capture_output=True, check=True)
    return env


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_prints_report_without_colors(name, tmp_path):
    command = EXAMPLES[name]
    if shutil.which(command[0]) is None:
        pytest.skip(f"{command[0]} fehlt")
    env = dict(example_env(tmp_path), NO_COLOR="1")
    result = subprocess.run(command, cwd=ROOT / "examples", capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    assert "\x1b" not in result.stdout
    lines = [line.split() for line in result.stdout.splitlines() if line.strip()]
    assert lines[:2] == [["Build"], ["Project", "demo"]]
    if name in ("bash", "make"):
        assert result.stdout == LIB_REPORT + (BASH_FILES if name == "bash" else MAKE_FILES)


def test_lib_examples_in_a_terminal(tmp_path):
    """Am Terminal färben Bash- und Makefile-Beispiel über die Libs; make help zeigt den
    Projektnamen als Kopf und die beiden Targets."""
    env = example_env(tmp_path)
    folder = ROOT / "examples"
    terminal = Sandbox(tmp_path, env).terminal
    for command in (
        ["bash", str(folder / "report.sh")],
        ["make", "--no-print-directory", "-C", str(folder), "report"],
    ):
        code, output = terminal(command, 200)
        assert code == 0, output
        assert "\x1b[1;38;5;11mBuild\x1b[0m" in output and "\x1b[38;5;10m✓ Tests passed" in output
    result = subprocess.run(
        ["make", "--no-print-directory", "help"],
        cwd=folder,
        capture_output=True,
        text=True,
        env=env,
    )
    lines = result.stdout.splitlines()
    assert lines[3:6] == ["Project: examples", "", "  Example"], result.stdout
    assert "report                 Print a short build report" in result.stdout
