"""examples/: jedes Beispiel läuft mit dem Befehl aus examples/README.md und gibt mit NO_COLOR
den Bericht ohne Farbcodes aus. Fehlt eine Laufzeit, wird ihr Beispiel übersprungen. Bash und
Makefile laufen über cli.lib.sh und make.lib.sh; ihr Bericht ist vollständig festgehalten."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import Sandbox

ROOT = Path(__file__).resolve().parents[1]
# Laufzeit und Befehl je Beispiel, wie in examples/README.md. Python läuft hier mit der
# Test-venv; den dokumentierten Aufruf über pipx prüft test_python_example_as_documented.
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


def test_python_example_as_documented(tmp_path):
    """Der Python-Aufruf aus der Tabelle in examples/README.md läuft wörtlich, wenn clitheme
    nur über pipx installiert ist. Ein Ersatz für pipx nennt den Ordner der pipx-Umgebungen;
    dessen mmit-clitheme/bin/python startet das Python der Test-venv (mit rich und cli_theme)."""
    readme = (ROOT / "examples" / "README.md").read_text()
    command = re.search(r"^\| \[Python\]\(report\.py\) \|[^|]*\| `([^`]+)` \|$", readme, re.M)
    assert command, "Python-Zeile der Tabelle nicht gefunden"
    assert command.group(1) in (ROOT / "examples" / "report.py").read_text()
    venvs = tmp_path / "venvs"
    python = venvs / "mmit-clitheme" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    python.chmod(0o755)
    tools = tmp_path / "bin"
    tools.mkdir()
    pipx = tools / "pipx"
    question = "environment --value PIPX_LOCAL_VENVS"
    pipx.write_text(f'#!/bin/sh\n[ "$*" = "{question}" ] && echo "{venvs}"\n')
    pipx.chmod(0o755)
    env = dict(example_env(tmp_path), NO_COLOR="1")
    # Ohne die Test-venv im PATH: ein python3 dort sähe das Paket, wie in einer Projekt-venv.
    venv_bin = str(Path(sys.executable).parent)
    path = [part for part in os.environ["PATH"].split(os.pathsep) if part != venv_bin]
    env["PATH"] = os.pathsep.join([str(tools), *path])
    result = subprocess.run(
        ["bash", "-c", command.group(1)],
        cwd=ROOT / "examples",
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    lines = [line.split() for line in result.stdout.splitlines() if line.strip()]
    assert lines[:2] == [["Build"], ["Project", "demo"]]


def test_lib_examples_in_a_terminal(tmp_path):
    """Am Terminal färben Bash- und Makefile-Beispiel über die Libs; make help zeigt Projekt
    und Version im Kopf, die Gruppen und die Server-Targets in Server- und Danger-Farbe."""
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
    code, output = terminal(["make", "--no-print-directory", "-C", str(folder), "help"], 200)
    assert code == 0, output
    assert "\x1b[38;5;13mdeploy" in output and "\x1b[1;38;5;196mserver-DANGER-reset" in output
    result = subprocess.run(
        ["make", "--no-print-directory", "help"],
        cwd=folder,
        capture_output=True,
        text=True,
        env=env,
    )
    lines = result.stdout.splitlines()
    assert lines[3:6] == ["Project: examples 1.0.0", "", "  Help"], result.stdout
    # Gruppen stehen zwei Zeichen eingerückt, Targets weiter.
    groups = [line.strip() for line in lines if re.match(r"  \S", line)]
    assert groups == [
        "Help",
        "Report",
        "Server — SSH → build-01, writes",
        "Server DANGER — SSH → build-01, destructive",
    ]
    for target in ("help", "info", "hints", "report", "deploy", "server-DANGER-reset"):
        assert re.search(rf"^ {{7}}{target} +\S", result.stdout, re.M), target
    assert max(len(line) for line in lines) <= 100


def test_make_example_info_and_hints(tmp_path):
    """make info zeigt die Werte des Makefiles, make hints die Tipps; beide über
    printThemeValue, ohne Farben in der Pipe."""
    env = dict(example_env(tmp_path), NO_COLOR="1")

    def make(target: str) -> list[list[str]]:
        result = subprocess.run(
            ["make", "--no-print-directory", target],
            cwd=ROOT / "examples",
            capture_output=True,
            text=True,
            env=env,
        )
        assert result.returncode == 0, result.stderr
        assert "\x1b" not in result.stdout
        return [line.split() for line in result.stdout.splitlines() if line.strip()]

    info = make("info")
    assert info[:3] == [
        ["PROJECT_NAME", "examples"],
        ["PROJECT_VERSION", "1.0.0"],
        ["DEPLOY_HOST", "build-01.example.com"],
    ]
    assert info[-1] == ["THEME_NAME", "classic"]
    hints = make("hints")
    assert hints[0] == ["Theme"] and ["Output"] in hints
    assert ["Without", "colors", "NO_COLOR=1", "make", "report"] in hints
