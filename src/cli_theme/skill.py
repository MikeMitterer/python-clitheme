"""clitheme --skill: die Befehle für KI-Agenten als Markdown, nach dem Format des Skills tools.

Befehlsnamen und Kurzbeschreibungen liest skill_text aus den Unterbefehlen des Parsers, also
aus derselben Quelle wie --help; hier stehen nur Wirkung und Aufgabe je Befehl. Ein neuer
Unterbefehl ohne Eintrag in COMMANDS lässt test_skill_covers_every_command scheitern.
"""

import argparse
import sys
from importlib.metadata import version

from cli_theme.i18n import N_, _
from cli_theme.theme import PACKAGE

# Feste Wörter für die Wirkung: liest (nur lesen), schreibt (Dateien). clitheme beendet keine
# Prozesse, ändert kein Git und veröffentlicht nichts. export legt nur einen Cache an.
READS = N_("reads")
WRITES = N_("writes")

# Wirkung und Aufgabe („Wann“) je Unterbefehl, in der Reihenfolge von --help.
COMMANDS = {
    "install": (
        WRITES,
        N_("set up clitheme after installing it or restore a deleted template"),
    ),
    "list": (READS, N_("find out which themes exist and which one is active")),
    "use": (WRITES, N_("switch the theme of all tools that use clitheme")),
    "path": (READS, N_("open or edit the theme file")),
    "show": (READS, N_("check the colors and spacing of the active theme")),
    "export": (
        READS,
        N_("use the theme colors and spacing in a Bash script, a Makefile or another language"),
    ),
}

INTRO = N_(
    "Shared CLI theme for Python, Bash and Make: colors and spacing. Installed version"
    " {version}. The commands run in any folder; the theme files live in `{folder}`."
    " All options of a command: `clitheme <command> --help`."
)
FOLDER = "${XDG_CONFIG_HOME:-~/.config}/clitheme/"
WHEN = N_("When")
HEADINGS = (N_("Commands"), N_("Examples"), N_("Libraries"), N_("Requirements"))
EXAMPLES = (
    ("clitheme list", N_("available themes, the active one marked")),
    ("clitheme use ocean", N_("choose ocean for new processes")),
    ("clitheme show", N_("colors and spacing of the active theme")),
    ('eval "$(clitheme export --bash)"', N_("THEME_* values in a Bash script")),
    ("clitheme export --make", N_("path of the .mk file for -include in a Makefile")),
    ("clitheme export --json", N_("the same values for other languages")),
    ("clitheme export --deno", N_("path of mod.ts of the Deno package @mmit/clitheme")),
)
LIBRARY = N_(
    "`cli_theme` (Python): output and argparse help in the colors and columns of the theme."
    " When: a Python CLI prints headings, rows, hints or its help without own colors."
    " Important: `Output`, `ArgumentParser`, `HelpFormatter`, `load_theme`"
)
DENO_LIBRARY = N_(
    "`@mmit/clitheme` (Deno): the same output and a --help like changelog for TypeScript"
    " tools, shipped with clitheme; import the path from `clitheme export --deno`, run with"
    " `--allow-run=clitheme`. When: a Deno CLI prints headings, rows, status lines or its"
    " help in the theme. Important: `Theme.load`, `Theme.help`, `plain`"
)
REQUIREMENTS = (
    N_(
        "Without a theme file there are no colors and the classic spacing applies; create the"
        " files with `clitheme install`."
    ),
    N_("`CLI_THEME=NAME` wins over `clitheme use`; `NO_COLOR` switches colors off."),
)


def commands(parser: argparse.ArgumentParser) -> list[tuple[str, str]]:
    """Name und Kurzbeschreibung der Unterbefehle, wie --help sie zeigt."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return [(choice.dest, choice.help or "") for choice in action._choices_actions]
    return []


def skill_text(parser: argparse.ArgumentParser) -> str:
    """Die Beschreibung als Markdown in der Sprache von --help, ohne Farben."""
    commands_head, examples_head, library_head, requirements_head = (_(h) for h in HEADINGS)
    lines = ["# clitheme", "", _(INTRO).format(version=version(PACKAGE), folder=FOLDER), ""]
    lines += [f"## {commands_head}", ""]
    for name, summary in commands(parser):
        effect, when = COMMANDS[name]
        lines.append(f"- `clitheme {name}` ({_(effect)}): {summary}. {_(WHEN)}: {_(when)}.")
    width = max(len(call) for call, _comment in EXAMPLES)
    lines += ["", f"## {examples_head}", "", "```sh"]
    lines += [f"{call:<{width}}  # {_(comment)}" for call, comment in EXAMPLES]
    lines += ["```", "", f"## {library_head}", "", f"- {_(LIBRARY)}", f"- {_(DENO_LIBRARY)}"]
    lines += ["", f"## {requirements_head}", ""]
    lines += [f"- {_(text)}" for text in REQUIREMENTS]
    return "\n".join(lines) + "\n"


class SkillAction(argparse.Action):
    """--skill: gibt die Beschreibung aus und beendet wie --version, ohne Leerzeile am Ende,
    damit ein Agent das Markdown unverändert weiterreicht."""

    def __init__(self, option_strings: list[str], dest: str, help: str | None = None) -> None:
        super().__init__(option_strings, dest, nargs=0, default=argparse.SUPPRESS, help=help)

    def __call__(self, parser: argparse.ArgumentParser, *args: object, **kwargs: object) -> None:
        sys.stdout.write(skill_text(parser))
        parser.exit()
