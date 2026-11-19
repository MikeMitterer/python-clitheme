"""clitheme --skill über den echten Aufruf: Markdown für Agenten nach dem Format des Skills
tools, Befehle aus derselben Quelle wie --help."""

import re

ESCAPE = "\x1b["
HEADINGS = ["## Commands", "## Examples", "## Libraries", "## Requirements"]


def help_commands(sandbox) -> list[str]:
    """Unterbefehle, wie --help sie listet."""
    return re.findall(r"(?m)^ {9}(\S+) ", sandbox.run("--help").stdout)


def test_skill_covers_every_command(sandbox):
    """--skill gibt Markdown auf stdout aus: feste Gliederung, je Unterbefehl aus --help genau
    eine Zeile mit Wirkung und Aufgabe, unter 60 Zeilen; schreibt keine Datei, auch nicht im
    Terminal mit Farben."""
    before = sorted(sandbox.root.rglob("*"))
    result = sandbox.run("--skill")
    text = result.stdout
    assert result.stderr == "" and ESCAPE not in text, result
    assert text.startswith("# clitheme\n") and text.endswith("\n") and not text.endswith("\n\n")
    assert [line for line in text.splitlines() if line.startswith("## ")] == HEADINGS
    assert len(text.splitlines()) < 60
    described = re.findall(r"(?m)^- `clitheme (\S+)` \((?:reads|writes)\): .+\. When: .+\.$", text)
    assert described == help_commands(sandbox), text
    code, output = sandbox.run_in_terminal("--skill")
    assert code == 0 and ESCAPE not in output, output
    assert sorted(sandbox.root.rglob("*")) == before


def test_help_names_skill_option(sandbox):
    """--help nennt --skill unter den Optionen, damit Mensch und Agent die Option finden."""
    options = sandbox.run("--help").stdout.split("options:")[1]
    assert re.search(r"(?m)^ +--skill +describe the commands for AI agents \(Markdown\)$", options)
