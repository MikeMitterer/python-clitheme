"""examples/: jedes Beispiel läuft mit dem Befehl aus examples/README.md und gibt mit NO_COLOR
den Bericht ohne Farbcodes aus. Fehlt eine Laufzeit, wird ihr Beispiel übersprungen."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Laufzeit und Befehl je Beispiel, wie in examples/README.md; python ist die Test-venv.
EXAMPLES = {
    "bash": ["bash", "report.sh"],
    "make": ["make", "--no-print-directory", "report"],
    "node": ["node", "report.node.ts"],
    "deno": ["deno", "run", "--allow-run=clitheme", "report.deno.ts"],
    "python": [sys.executable, "report.py"],
}


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_prints_report_without_colors(name, tmp_path):
    command = EXAMPLES[name]
    if shutil.which(command[0]) is None:
        pytest.skip(f"{command[0]} fehlt")
    # clitheme der Test-venv vorn im PATH; der Export-Cache nur im Test.
    env = dict(
        os.environ,
        NO_COLOR="1",
        XDG_CACHE_HOME=str(tmp_path / "cache"),
        PATH=f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
    )
    result = subprocess.run(command, cwd=ROOT / "examples", capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    assert "\x1b" not in result.stdout
    assert [line.split() for line in result.stdout.splitlines()[:2]] == [
        ["Build"],
        ["Project", "demo"],
    ]
