"""Befehl clitheme (bis 0.5 cli-theme, als zweiter Name erhalten): Vorlagen anlegen, Themes
auflisten und wählen, Ort nennen, Rollen und Abstände zeigen, für Bash und Make exportieren,
Hilfe und Hinweiszeilen für Makefiles ausgeben."""

import argparse
import os
import sys
from importlib.metadata import version
from pathlib import Path

from rich.text import Text

from cli_theme.arguments import ArgumentParser
from cli_theme.export import RENDER, export, theme_values
from cli_theme.i18n import N_, _
from cli_theme.makefile import PLACEHOLDER, write_help, write_rows
from cli_theme.output import Output, styles
from cli_theme.theme import (
    PACKAGE,
    ROLES,
    SPACING,
    ThemeError,
    adopt_legacy_themes,
    install_themes,
    load_theme,
    read_theme_file,
    select_theme,
    selection_error,
    source_path,
    theme_name,
    theme_names,
    theme_origin,
    theme_path,
)

SAMPLE = N_("Sample")
EXPORT_HELP = N_(
    "Resolved THEME_* values of the chosen theme (CLI_THEME or clitheme use, file under"
    " XDG_CONFIG_HOME)."
    " Without a valid file: no colors, classic spacing and THEME_NOTICE with the finding;"
    " exit 0. The result is cached under ${XDG_CACHE_HOME:-~/.cache}/clitheme/."
    ' Bash: eval "$(clitheme export --bash)".'
    " Make: -include $(shell clitheme export --make 2>/dev/null)."
    " Other languages: --json, one JSON object with the same names."
)


def install(out: Output) -> int:
    """Übernimmt Dateien aus dem alten Ordner cli-theme und legt fehlende Vorlagen an;
    vorhandene Dateien bleiben unverändert."""
    out.head(_("Theme files"))
    adopted, skipped = adopt_legacy_themes()
    for path in adopted:
        label = Text(f"{_('adopted'):<10}", style=out.styles["ok"])
        out.row(label, Text(str(path), style=out.styles["val"]))
    for path, error in skipped:
        label = Text(f"{_('skipped'):<10}", style=out.styles["warn"])
        out.row(label, Text(str(path), style=out.styles["val"]))
        out.hint(str(error))
    for path, created in install_themes():
        state = _("created") if created else _("unchanged")
        style = out.styles["ok"] if created else out.styles["hint"]
        out.row(Text(f"{state:<10}", style=style), Text(str(path), style=out.styles["val"]))
    return 0


def show(out: Output) -> int:
    """Zeigt Ort, Farbrollen mit Muster und Abstände des gewählten Themes."""
    theme = load_theme()
    out.head(_("Theme"))
    out.row(_("Name"), theme_name())
    out.row(_("Chosen by"), _(theme_origin()))
    out.row(_("File"), str(theme.path))
    damaged_selection(out)
    if not theme.found:
        out.hint(_("File missing: no colors, spacing from the classic template."))
        out.hint(_("Create it with: clitheme install"))
    elif theme.legacy:
        out.hint(_("File in the old folder cli-theme; move it with: clitheme install"))
    rich = styles(theme)
    out.head(_("Colors"))
    for role in ROLES:
        value = theme.colors[role]
        sample = Text(f"{value or '-':<10}", style=out.styles["val"]) + Text(
            _(SAMPLE), style=rich[role]
        )
        out.row(f"C_{role.upper()}", sample)
    out.head(_("Spacing"))
    for name in SPACING:
        out.row(name.upper(), theme.spacing[name])
    return 0


def damaged_selection(out: Output) -> None:
    """Hinweis, wenn die gespeicherte Wahl gelten soll, aber unbrauchbar ist; es gilt classic."""
    error = selection_error()
    if error is not None:
        out.hint(str(error))
        out.hint(_("Using {name}; choose again with: clitheme use NAME").format(name=theme_name()))


def list_themes(out: Output) -> int:
    """Listet die Vorlagen und eigenen Theme-Dateien mit Ort und markiert das wirksame, auch wenn
    CLI_THEME ein Theme ohne Datei nennt."""
    chosen = theme_name()
    names = theme_names()
    out.head(_("Themes"))
    for name in names if chosen in names else (*names, chosen):
        path = source_path(name)
        place = str(path) if path.exists() else _("not installed")
        value = Text(place, style=out.styles["val"])
        if name == chosen:
            mark = _("active, {origin}").format(origin=_(theme_origin()))
            value += Text(f"  ({mark})", style=out.styles["mark"])
        out.row(name, value)
    damaged_selection(out)
    out.hint(_("Switch with: clitheme use NAME"))
    return 0


def use(out: Output, name: str) -> int:
    """Speichert name als Wahl für neue Prozesse; weist darauf hin, wenn CLI_THEME sie
    überdeckt. Der Hinweis nennt CLI_THEME wörtlich: auch ein ungültiger Wert überdeckt die
    gespeicherte Wahl, und die ist dann schon geschrieben."""
    created = select_theme(name)
    out.head(_("Theme"))
    out.row(_("Chosen"), name)
    if created:
        out.row(_("created"), str(theme_path(name)))
    if theme_origin() == "CLI_THEME":
        out.hint(
            _("CLI_THEME={name} is set and wins over this choice; it takes effect after:").format(
                name=os.environ["CLI_THEME"]
            )
        )
        out.write(Text(out.indent("i_hint")) + Text("unset CLI_THEME", style=out.styles["val"]))
    return 0


def export_theme(form: str) -> int:
    """Gibt für bash die Zuweisungen aus, für json das JSON-Objekt, für make den Pfad der
    .mk-Datei im Cache. Lässt sich der Cache nicht schreiben, rechnen bash und json die Werte
    ohne ihn; make braucht die Datei."""
    try:
        path = export(form)
        text = read_theme_file(path) if form != "make" else None
    except (ThemeError, OSError):
        if form == "make":
            raise
        text = None
    if form == "make":
        print(path)
    else:
        print(text or RENDER[form](theme_values()), end="")
    return 0


def setting(text: str) -> tuple[str, str]:
    """--set NAME=WERT als (NAME, WERT); NAME wie ein Platzhalter {NAME}."""
    name, sign, value = text.partition("=")
    if not sign or not PLACEHOLDER.fullmatch(f"{{{name}}}"):
        raise argparse.ArgumentTypeError(_("expected NAME=VALUE, got {text}").format(text=text))
    return name, value


def parser() -> ArgumentParser:
    """Argumente: install, list, use, path, show, export, make-help, rows und --version."""
    result = ArgumentParser(
        prog="clitheme",
        description=_("Shared CLI theme for Python, Bash and Make: colors and spacing."),
    )
    result.add_argument("--version", action="version", version=f"%(prog)s {version(PACKAGE)}")
    commands = result.add_subparsers(dest="command", metavar="COMMAND")
    commands.add_parser("install", help=_("create missing theme files, keep existing ones"))
    commands.add_parser(
        "list",
        help=_("list the available themes and mark the active one"),
        description=_(
            "Lists the templates and own theme files with their location. The active theme"
            " comes from CLI_THEME, else from clitheme use, else classic."
        ),
    )
    choosing = commands.add_parser(
        "use",
        help=_("choose the theme for new processes"),
        description=_(
            "Saves NAME as the theme for new processes in"
            " ${XDG_CONFIG_HOME:-~/.config}/clitheme/selected; a missing template file is"
            " created. CLI_THEME wins over this choice."
        ),
    )
    choosing.add_argument("name", metavar="NAME", help=_("name from clitheme list"))
    commands.add_parser("path", help=_("print the path of the chosen theme file"))
    commands.add_parser("show", help=_("show roles and spacing of the chosen theme"))
    exporting = commands.add_parser(
        "export",
        help=_("print THEME_* values for Bash, a .mk file for Make, or JSON"),
        description=_(EXPORT_HELP),
    )
    form = exporting.add_mutually_exclusive_group(required=True)
    form.add_argument(
        "--bash",
        dest="form",
        action="store_const",
        const="bash",
        help=_("print assignments for eval, each value quoted"),
    )
    form.add_argument(
        "--make",
        dest="form",
        action="store_const",
        const="make",
        help=_("print the path of a .mk file in the cache, for -include"),
    )
    form.add_argument(
        "--json",
        dest="form",
        action="store_const",
        const="json",
        help=_("print one JSON object, numbers for widths and spacing, else strings"),
    )
    make_help = commands.add_parser(
        "make-help",
        help=_("print the help of Makefiles in the theme"),
        description=_(
            "Reads '##@ Group' and 'target: ... ## Description' from FILE. In a Makefile pass"
            " the files through the environment: export HELP_FILES = $(value MAKEFILE_LIST),"
            " then $${HELP_FILES} in the recipe. A description ending in ' — Maintainer'"
            " gets the mark [Maintainer]; {NAME} is replaced by the value from --set, unknown"
            " placeholders stay."
        ),
    )
    make_help.add_argument(
        "--set",
        dest="values",
        action="append",
        default=[],
        type=setting,
        metavar="NAME=VALUE",
        help=_("replace {NAME} in the descriptions with VALUE; repeatable"),
    )
    make_help.add_argument("files", nargs="+", type=Path, metavar="FILE", help=_("Makefile"))
    commands.add_parser(
        "rows",
        help=_("print heading and row lines from stdin in the theme"),
        description=_(
            "Reads lines from stdin: '## Title' becomes a heading, 'Label<TAB>Value' a row with"
            " the value never wrapped, for commands to copy."
        ),
    )
    return result


def main(argv: list[str] | None = None) -> int:
    """Einstieg des Befehls clitheme, auch unter dem alten Namen cli-theme; Fehler im Theme
    enden mit Exit 1, außer bei export. Jede Ausgabe außer path und export endet mit einer
    Leerzeile."""
    arguments = parser().parse_args(argv)
    if arguments.command is None:
        parser().print_help()
        return 0
    with Output() as out:
        try:
            if arguments.command == "path":
                # Zum Kopieren: print statt Output, daher ohne Leerzeile am Ende.
                print(theme_path())
                return 0
            if arguments.command == "export":
                # Zum Einlesen mit eval oder include: print, ohne Leerzeile am Ende.
                return export_theme(arguments.form)
            if arguments.command == "make-help":
                write_help(out, arguments.files, dict(arguments.values))
                return 0
            if arguments.command == "rows":
                write_rows(out, sys.stdin)
                return 0
            if arguments.command == "list":
                return list_themes(out)
            if arguments.command == "use":
                return use(out, arguments.name)
            return install(out) if arguments.command == "install" else show(out)
        except (ThemeError, OSError) as error:
            out.error(f"✗ {error}")
            return 1


if __name__ == "__main__":
    sys.exit(main())
