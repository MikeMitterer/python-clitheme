"""scripts/publish.sh (make publish-test, make publish): Hochladen mit twine nur mit Token aus
~/.pypirc und nach PyPI nur vom sauberen Release-Tag. Kein Test lädt etwas hoch: HOME zeigt auf
einen leeren Ordner, und ohne Zugangsdaten bricht twine vor dem Hochladen ab."""

import os
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "publish.sh"
TWINE = ROOT / ".venv" / "bin" / "twine"
VERSION = "0.0.1"

pytestmark = pytest.mark.skipif(not TWINE.exists(), reason="twine fehlt: make setup")


def wheel(folder: Path) -> Path:
    """Kleinstes Wheel, das twine check --strict besteht."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"publish_probe-{VERSION}-py3-none-any.whl"
    info = f"publish_probe-{VERSION}.dist-info"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            f"{info}/METADATA",
            "Metadata-Version: 2.1\nName: publish-probe\nVersion: "
            f"{VERSION}\nDescription-Content-Type: text/markdown\n\n# Probe\n",
        )
        archive.writestr(
            f"{info}/WHEEL",
            "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        )
        archive.writestr(f"{info}/RECORD", "")
    return path


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def release_repo(folder: Path, *, tag: bool) -> Path:
    """Git-Projekt mit einem Commit, auf Wunsch mit Release-Tag der Probeversion."""
    folder.mkdir()
    git(folder, "init", "-q")
    git(
        folder,
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.invalid",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "release",
    )
    if tag:
        git(folder, "tag", f"v{VERSION}+261124.1200.abcde")
    return folder


def publish(repo: Path, home: Path, repository: str, dist: Path) -> subprocess.CompletedProcess:
    """Das Skript ohne Zugangsdaten: leeres HOME (kein ~/.pypirc), kein TWINE_* und kein
    Schlüsselbund. Der Timeout fängt eine Passwortabfrage ab, die auf /dev/tty warten würde."""
    home.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("TWINE_")}
    env.update(HOME=str(home), PYTHON_KEYRING_BACKEND="keyring.backends.null.Keyring")
    return subprocess.run(
        [str(SCRIPT), repository, str(dist)],
        cwd=repo,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@pytest.mark.parametrize(
    ("tag", "dirty", "message"),
    [(False, False, "kein Release-Tag"), (True, True, "nicht sauber")],
)
def test_publish_to_pypi_only_from_clean_release_tag(tmp_path, tag, dirty, message):
    """Nach PyPI bricht das Skript ohne Release-Tag auf HEAD oder mit geändertem Stand ab, bevor
    twine läuft: Eine Version nimmt PyPI nur einmal an."""
    repo = release_repo(tmp_path / "repo", tag=tag)
    if dirty:
        (repo / "changed.txt").write_text("x")
    result = publish(repo, tmp_path / "home", "pypi", wheel(tmp_path / "dist"))
    assert result.returncode == 1
    assert message in result.stderr
    assert "Checking" not in result.stdout


@pytest.mark.parametrize("repository", ["testpypi", "pypi"])
def test_publish_without_token_stops_with_hint_instead_of_prompt(tmp_path, repository):
    """Ohne Token in ~/.pypirc fragt twine nicht nach einem Passwort; das Skript nennt den
    Abschnitt, der fehlt. Nach PyPI vom sauberen Release-Tag kommt es bis dorthin."""
    repo = release_repo(tmp_path / "repo", tag=True)
    result = publish(repo, tmp_path / "home", repository, wheel(tmp_path / "dist"))
    assert result.returncode == 1
    assert "PASSED" in result.stdout
    # Ohne --non-interactive riefe twine getpass auf und wartete im Terminal auf ein Passwort.
    assert "getpass" not in result.stderr.lower()
    assert f"[{repository}]" in result.stderr
    assert "~/.pypirc" in result.stderr
