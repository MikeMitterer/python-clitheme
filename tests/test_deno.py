"""Deno-Paket @mmit/clitheme (src/cli_theme/deno): seine Tests und der Weg eines Projekts zu
mod.ts über clitheme export --deno. Ohne deno übersprungen."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "cli_theme" / "deno"
DENO = shutil.which("deno")
pytestmark = pytest.mark.skipif(DENO is None, reason="deno fehlt")

APP = """\
import { Theme } from "@mmit/clitheme";

const theme = Theme.load();
console.log(theme.help({
  usage: "app [-h]",
  sections: [{ title: "Options", items: [{ names: ["-h", "--help"], help: "Show this help." }] }],
}));
"""


def deno(sandbox, *args: str, cwd: Path) -> subprocess.CompletedProcess:
    """deno mit clitheme der Test-venv vorn im PATH und eigenem DENO_DIR in der Sandbox."""
    env = dict(
        sandbox.env,
        DENO_DIR=str(sandbox.root / "deno"),
        PATH=f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
    )
    return subprocess.run(
        [DENO, *args], cwd=cwd, env=env, capture_output=True, text=True, check=False, timeout=120
    )


def test_package_tests_pass(sandbox):
    """Die übernommenen und neuen Tests des Pakets laufen grün, mit dem clitheme der Tests."""
    result = deno(sandbox, "task", "test", cwd=PACKAGE)
    assert result.returncode == 0, result.stdout + result.stderr


def test_export_deno_names_mod_ts_that_an_app_imports_offline(sandbox):
    """clitheme export --deno nennt mod.ts dieser Installation; eine App bindet es über eine
    Import-Map ein und läuft ohne Netz (--no-remote) mit der Hilfe im Theme, in der Pipe ohne
    Escape-Folgen."""
    path = Path(sandbox.run("export", "--deno").stdout.strip())
    assert path == PACKAGE / "mod.ts"
    app = sandbox.root / "app"
    app.mkdir()
    (app / "app.ts").write_text(APP, encoding="utf-8")
    (app / "imports.json").write_text(f'{{"imports": {{"@mmit/clitheme": "{path}"}}}}')
    result = deno(
        sandbox,
        "run",
        "--no-remote",
        "--allow-run=clitheme",
        "--import-map=imports.json",
        "app.ts",
        cwd=app,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "\nusage: app [-h]\n\n  Options:\n       -h | --help            Show this help.\n\n"
    )
