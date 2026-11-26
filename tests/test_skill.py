"""clitheme --skill über den echten Aufruf: Markdown für Agenten nach dem Format des Skills
tools, Befehle aus derselben Quelle wie --help."""

import re
from pathlib import Path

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


def test_skill_names_only_existing_options_and_library_names(sandbox):
    """Was docs-check an --skill nicht prüfen kann, prüft dieser Test (T-56): Optionen hinter
    einem Unterbefehl (`clitheme export --make`) gegen dessen --help, und die Namen hinter
    „Important:“ unter „Libraries“ gegen cli_theme.__all__. docs-check kennt nur Befehle aus
    einem Wort und lädt nur Bash-Bibliotheken (ProjectTools T-97); die Ausnahmen stehen in
    .docs-check.conf.sh."""
    import cli_theme

    text = sandbox.run("--skill").stdout
    names = "|".join(help_commands(sandbox))
    uses = re.findall(rf"clitheme ({names}) ((?:--?[\w-]+ ?)+)", text)
    assert uses, text
    for command, options in uses:
        help_text = sandbox.run(command, "--help").stdout
        for option in options.split():
            assert re.search(rf"(?<![\w-]){option}(?![\w-])", help_text), (command, option)
    important = re.findall(r"`(\w+)`", text.split("Important:")[1].splitlines()[0])
    assert important and set(important) <= set(cli_theme.__all__), important
    # Das Deno-Paket: Funktionen und Methoden von Theme, die mod.ts wirklich hat.
    module = (Path(cli_theme.__file__).parent / "deno" / "mod.ts").read_text(encoding="utf-8")
    deno = re.findall(r"`([\w.]+)`", text.split("Important:")[2].splitlines()[0])
    assert deno, text
    for name in deno:
        member = name.removeprefix("Theme.")
        assert re.search(rf"^(export function |  (static )?){member}\(", module, re.M), name
