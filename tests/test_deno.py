"""Deno-Paket @mmit/clitheme (src/cli_theme/deno): seine Tests und der Weg eines Projekts zu
mod.ts über clitheme export --deno. Ohne deno übersprungen."""

import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "cli_theme" / "deno"
DENO = shutil.which("deno")
pytestmark = pytest.mark.skipif(DENO is None, reason="deno fehlt")


def environment(sandbox, path: Path) -> dict[str, str]:
    """Umgebung der Sandbox mit path vorn im PATH und eigenem DENO_DIR."""
    return dict(
        sandbox.env,
        DENO_DIR=str(sandbox.root / "deno"),
        PATH=f"{path}{os.pathsep}{os.environ['PATH']}",
    )


def test_package_tests_pass(sandbox):
    """Die übernommenen und neuen Tests des Pakets laufen grün, mit dem clitheme der Tests."""
    result = subprocess.run(
        [DENO, "task", "test"],
        cwd=PACKAGE,
        env=environment(sandbox, sandbox.command.parent),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def readme_example(name: str) -> tuple[str, str]:
    """Shell-Befehle und App aus dem Abschnitt zum Deno-Paket eines README."""
    text = (ROOT / name).read_text(encoding="utf-8")
    part = re.split(r"^### .*`@mmit/clitheme`$", text, flags=re.M)[1]
    shell = re.search(r"```sh\n(.*?)```", part, re.S)[1]
    return shell, re.search(r"```typescript\n(.*?)```", part, re.S)[1]


@pytest.mark.parametrize("readme", ["README.md", "README.de.md"])
def test_readme_example_imports_mod_ts_named_by_export_deno(sandbox, readme):
    """clitheme export --deno nennt mod.ts dieser Installation. Das README-Beispiel bindet es
    über eine Import-Map ein, auch aus einem Installationsordner mit #, Leerzeichen,
    Anführungszeichen und %; die App gibt die Hilfe im Theme aus, in der Pipe ohne
    Escape-Folgen."""
    assert Path(sandbox.run("export", "--deno").stdout.strip()) == PACKAGE / "mod.ts"
    install = sandbox.root / 'install #1 "q" %20'
    install.mkdir()
    for name in ("mod.ts", "help.ts"):
        shutil.copy2(PACKAGE / name, install / name)
    # clitheme der Tests; nur --deno nennt die Kopie im Ordner mit Sonderzeichen.
    wrapper = sandbox.root / "bin" / "clitheme"
    wrapper.parent.mkdir()
    module = shlex.quote(str(install / "mod.ts"))
    wrapper.write_text(
        f'#!/bin/sh\n[ "$2" = --deno ] && {{ printf "%s\\n" {module}; exit 0; }}\n'
        f'exec {shlex.quote(str(sandbox.command))} "$@"\n'
    )
    wrapper.chmod(0o755)
    shell, app = readme_example(readme)
    folder = sandbox.root / "app"
    folder.mkdir()
    (folder / "app.ts").write_text(app, encoding="utf-8")
    result = subprocess.run(
        ["bash", "-euc", shell],
        cwd=folder,
        env=environment(sandbox, wrapper.parent),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "\nusage: app [-o OUTPUT] [-h]\n\n  Options:\n"
        "       -o | --output OUTPUT   Output file.\n"
        "       -h | --help            Show this help and exit.\n\n"
    )
