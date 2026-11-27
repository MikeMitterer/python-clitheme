"""ArgumentParser, dessen Hilfe in Theme-Farben und -Spalten steht und dessen Hilfe, Version
und Fehlermeldungen wie jede Ausgabe mit einer Leerzeile enden."""

import argparse
import io
import sys
from collections.abc import Callable, Iterable
from typing import Any, NoReturn, TextIO

from rich.text import Text

from cli_theme.output import FALLBACK_COLUMNS, Output, current_theme, guard, output_width
from cli_theme.theme import Theme

# Platz der Kurzform „-x | “; ohne Kurzform bleibt er frei, damit die Langformen bündig stehen.
SHORT_WIDTH = len("-x | ")


class _Capture(io.StringIO):
    """Sammelt Ausgabe als Text und gibt sich als Terminal aus, wenn das Ziel eines ist; so
    entscheidet Output Farben und Umbruch wie beim direkten Schreiben auf das Ziel."""

    def __init__(self, target: TextIO) -> None:
        super().__init__()
        self.target = target

    def isatty(self) -> bool:
        return bool(getattr(self.target, "isatty", lambda: False)())


class HelpFormatter(argparse.HelpFormatter):
    """argparse-Hilfe nach dem Theme: Überschriften wie Output.head, Optionen und ihre
    Beschreibungen in den Spalten von Output.row (Rollen key und text).

    Die argparse-eigene Farbe (Python 3.14) bleibt aus. stream ist das Ziel der Hilfe; danach
    richten sich Farben und Umbruch, in Pipes, mit NO_COLOR und TERM=dumb ohne Farbcodes.
    """

    def __init__(
        self,
        prog: str,
        indent_increment: int = 2,
        max_help_position: int = 24,
        width: int | None = None,
        stream: TextIO | None = None,
        theme: Theme | None = None,
        **kwargs: Any,
    ) -> None:
        self.stream = sys.stdout if stream is None else stream
        # Nicht _theme: so heißt in Python 3.14 das Farbschema von argparse.
        self.cli_theme = theme or current_theme()
        if width is None:
            limit = self.cli_theme.spacing["width"] or FALLBACK_COLUMNS
            width = output_width(self.stream, self.cli_theme) or limit
        super().__init__(prog, indent_increment, max_help_position, width, **kwargs)

    def _set_color(self, color: bool, **kwargs: Any) -> None:
        """Python 3.14: argparse färbt nie selbst, die Farben kommen aus dem Theme. Ältere
        Versionen kennen keine Farbe und rufen das nie auf."""
        super()._set_color(False, **kwargs)  # type: ignore[misc]

    def _render(self, draw: Callable[[Output], None]) -> str:
        """Text, den draw über Output schreibt, mit Farben und Umbruch für stream."""
        capture = _Capture(self.stream)
        draw(Output(capture, theme=self.cli_theme))
        return capture.getvalue()

    class _Section(argparse.HelpFormatter._Section):  # type: ignore[name-defined]
        """Abschnitt mit Überschrift wie Output.head (Rolle head, Einzug I_HEAD)."""

        def format_help(self) -> str:
            formatter = self.formatter
            if self.parent is not None:
                formatter._indent()
            items = formatter._join_parts([func(*args) for func, args in self.items])
            if self.parent is not None:
                formatter._dedent()
            if not items:
                return ""
            if self.heading is argparse.SUPPRESS or self.heading is None:
                return items
            title = f"{self.heading}:"
            return formatter._render(lambda out: out.head(title)) + items

    def _format_text(self, text: str) -> str:
        """Freier Text (Beschreibung, Epilog) wie in argparse, Steuerzeichen entschärft: Er
        läuft nicht über Output."""
        return guard(super()._format_text(text))

    def _format_usage(self, *args: Any, **kwargs: Any) -> str:
        """Aufrufzeile wie in argparse, Steuerzeichen entschärft."""
        return guard(super()._format_usage(*args, **kwargs))

    def add_rows(self, title: str | None, rows: Iterable[tuple[str, str]]) -> None:
        """Eigener Abschnitt, etwa eine Befehlsliste: Überschrift und Zeilen wie die Optionen."""
        self.start_section(title)
        for label, text in rows:
            self._add_item(self._format_row, [label, text, 0])
        self.end_section()

    def _format_row(self, label: str | tuple[str, str, str], text: str, level: int) -> str:
        """Zeile wie Output.row: Bezeichnung in key, Beschreibung in text; level rückt eine
        Unteraktion (etwa einen Unterbefehl) innerhalb der Bezeichnungsspalte ein. Eine Option
        kommt als (freier Platz, Namen, Metavariable); die Metavariable steht in acc."""

        def draw(out: Output) -> None:
            pad, names, metavar = label if isinstance(label, tuple) else ("", label, "")
            key = Text(" " * (self._indent_increment * level) + pad)
            key += Text(names, style=out.styles["key"])
            if metavar:
                key += Text(" ") + Text(metavar, style=out.styles["acc"])
            if text:
                out.row(key, Text(text, style=out.styles["text"]))
            else:
                indent = out.indent("i_row")
                out.write(Text(indent) + key, hang=len(indent))

        return self._render(draw)

    def _option_parts(self, action: argparse.Action) -> tuple[str, str, str]:
        """Freier Platz, Namen und Metavariable einer Option: ("", "-o | --output", "FILE");
        ohne Kurzform ("     ", "--restore", "FILE"), damit die Langformen bündig stehen."""
        shorts = [name for name in action.option_strings if not name.startswith("--")]
        longs = [name for name in action.option_strings if name.startswith("--")]
        pad = " " * SHORT_WIDTH if longs and not shorts else ""
        metavar = ""
        if action.nargs != 0:
            default = self._get_default_metavar_for_optional(action)
            metavar = self._format_args(action, default)
        return pad, " | ".join(shorts + longs), metavar

    def _format_action_invocation(self, action: argparse.Action) -> str:
        """Optionen als „-h | --help“, mit Metavar „-o | --output FILE“; ohne Kurzform mit
        freiem Platz davor („     --restore FILE“)."""
        if not action.option_strings:
            return super()._format_action_invocation(action)
        pad, names, metavar = self._option_parts(action)
        return f"{pad}{names} {metavar}" if metavar else f"{pad}{names}"

    def _format_action(self, action: argparse.Action, level: int = 0) -> str:
        text = " ".join(self._expand_help(action).split()) if action.help else ""
        label: str | tuple[str, str, str] = (
            self._option_parts(action)
            if action.option_strings
            else self._format_action_invocation(action)
        )
        parts = [self._format_row(label, text, level)]
        for subaction in self._iter_indented_subactions(action):
            parts.append(self._format_action(subaction, level + 1))
        return self._join_parts(parts)

    def format_help(self) -> str:
        """Blöcke mit einer Leerzeile dazwischen, vor einem Abschnitt SPACE Leerzeilen."""
        space = self.cli_theme.spacing["space"]
        result = ""
        for func, args in self._root_section.items:
            block = func(*args).strip("\n")
            if not block:
                continue
            if result:
                is_section = isinstance(getattr(func, "__self__", None), self._Section)
                result += "\n" * ((space if is_section else 1) + 1)
            result += block
        return result + "\n" if result else ""


class VersionAction(argparse._VersionAction):
    """action="version" wie in argparse; die Ausgabe endet zusätzlich mit einer Leerzeile.

    $(app --version) in der Shell, head -1 und grep sehen die Leerzeile nicht."""

    def __call__(self, parser: argparse.ArgumentParser, *args: Any, **kwargs: Any) -> None:
        try:
            super().__call__(parser, *args, **kwargs)
        finally:
            sys.stdout.write("\n")


class ArgumentParser(argparse.ArgumentParser):
    """argparse.ArgumentParser mit Hilfe nach dem Theme (HelpFormatter als Standard) und
    Abschluss: Hilfe (-h, --help, print_help), Version (action="version") und Fehlermeldung
    enden mit einer Leerzeile. add_subparsers legt Unterparser derselben Klasse an."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("formatter_class", HelpFormatter)
        if sys.version_info >= (3, 14):
            kwargs.setdefault("color", False)
        # Vor argparse: Python 3.14 legt schon im Konstruktor einen Formatter an.
        self._help_stream: TextIO | None = None
        self._row_sections: list[tuple[str | None, list[tuple[str, str]]]] = []
        super().__init__(*args, **kwargs)
        self.register("action", "version", VersionAction)

    def add_rows(self, title: str | None, rows: Iterable[tuple[str, str]]) -> None:
        """Eigener Abschnitt der Hilfe nach den Argumentgruppen, vor dem Epilog, etwa eine
        Befehlsliste; Überschrift und Zeilen wie bei den Optionen.

        Setzt formatter_class HelpFormatter oder eine Unterklasse voraus, sonst TypeError.
        """
        self._require_theme_formatter()
        self._row_sections.append((title, list(rows)))

    def _theme_formatter(self) -> bool:
        """Ist formatter_class HelpFormatter oder eine Unterklasse? Eine Fabrikfunktion wie
        lambda prog: argparse.HelpFormatter(prog) ist keine Klasse und zählt nicht."""
        formatter_class = self.formatter_class
        return isinstance(formatter_class, type) and issubclass(formatter_class, HelpFormatter)

    def _require_theme_formatter(self) -> None:
        """TypeError, wenn add_rows-Abschnitte keinen HelpFormatter haben; ein anderer
        Formatter kennt sie nicht, und die Hilfe ließe sie sonst unbemerkt weg."""
        if not self._theme_formatter():
            name = getattr(self.formatter_class, "__qualname__", repr(self.formatter_class))
            raise TypeError(
                f"add_rows needs formatter_class cli_theme.HelpFormatter or a subclass, not {name}"
            )

    def _get_formatter(self, file: TextIO | None = None) -> argparse.HelpFormatter:
        """Formatter für file; Python 3.15 übergibt das Ziel, ältere Versionen nicht, dann gilt
        der Strom aus print_help bzw. print_usage."""
        if not self._theme_formatter():
            return super()._get_formatter() if file is None else super()._get_formatter(file=file)
        stream = self._help_stream if file is None else file
        return self.formatter_class(prog=self.prog, stream=stream)

    def _print_to(self, method: Callable[[TextIO | None], None], file: TextIO | None) -> None:
        """Ruft method mit file auf; der Formatter richtet Farben und Umbruch nach file."""
        self._help_stream = sys.stdout if file is None else file
        try:
            method(file)
        finally:
            self._help_stream = None

    def print_help(self, file: TextIO | None = None) -> None:
        self._print_to(super().print_help, file)

    def print_usage(self, file: TextIO | None = None) -> None:
        self._print_to(super().print_usage, file)

    def format_help(self, formatter: argparse.HelpFormatter | None = None) -> str:
        """Wie argparse, dazu die Abschnitte aus add_rows vor dem Epilog und eine Leerzeile
        am Ende. Wurde formatter_class nach add_rows ersetzt, TypeError wie bei add_rows.

        formatter: von Python 3.15 aus print_help für den Zielstrom angelegt; sonst ein neuer.
        """
        if self._row_sections:
            self._require_theme_formatter()
        if formatter is None:
            formatter = self._get_formatter()
        formatter.add_usage(self.usage, self._actions, self._mutually_exclusive_groups)
        formatter.add_text(self.description)
        for group in self._action_groups:
            formatter.start_section(group.title)
            formatter.add_text(group.description)
            formatter.add_arguments(group._group_actions)
            formatter.end_section()
        for title, rows in self._row_sections:
            formatter.add_rows(title, rows)  # type: ignore[attr-defined]  # geprüft oben
        formatter.add_text(self.epilog)
        return formatter.format_help() + "\n"

    def exit(self, status: int = 0, message: str | None = None) -> NoReturn:
        """Wie argparse; eine Meldung (etwa von error) endet zusätzlich mit einer Leerzeile,
        Steuerzeichen darin (etwa aus einem falschen Argument) sind entschärft."""
        super().exit(status, f"{guard(message)}\n" if message else message)
