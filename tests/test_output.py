"""Ausgabehelfer: rich-Stile, Abstände, Umbruch auf WIDTH bzw. Terminalbreite, ohne Farben."""

import io
import re
from pathlib import Path

from rich.text import Text

from cli_theme import (
    Output,
    current_theme,
    guard,
    guarded,
    parse_theme,
    rich_style,
    styles,
    template_text,
)

ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


class Terminal(io.StringIO):
    """Ausgabe, die sich als Terminal ausgibt."""

    def isatty(self) -> bool:
        return True


def theme(**values: str):
    """classic-Theme mit ersetzten Einträgen, etwa WIDTH="40"."""
    text = template_text()
    for name, value in values.items():
        text = re.sub(rf"(?m)^{name}=.*$", f"{name}={value}", text)
    return parse_theme(text, Path("test.theme"))


def test_rich_style_translates_theme_values():
    """bold+11 → bold color(11), 33 → color(33); dim und leer bleiben."""
    assert rich_style("bold+11") == "bold color(11)"
    assert rich_style("dim+245") == "dim color(245)"
    assert rich_style("33") == "color(33)"
    assert rich_style("dim") == "dim"
    assert rich_style("") == ""
    assert styles(theme())["err"] == "bold color(196)"


def test_layout_in_pipe_follows_spacing_without_colors():
    """head, row und hint setzen I_HEAD, I_ROW, W_KEY, GAP, I_HINT und SPACE; keine Farben."""
    stream = io.StringIO()
    out = Output(stream, theme=theme(I_HEAD="1", I_ROW="3", I_HINT="5", W_KEY="6", GAP="2"))
    out.head("Group")
    out.row("key", "value")
    out.row("long-label", "value")
    out.hint("note")
    out.head("Next")
    assert stream.getvalue() == (
        " Group\n   key     value\n   long-label\n           value\n     note\n\n Next\n"
    )


def test_rows_widen_first_column_to_multiple_of_w_col():
    """rows: Ist eine Bezeichnung länger als W_KEY, wird die erste Spalte das kleinste Vielfache
    von W_COL, in das sie samt GAP passt (W_KEY 21, W_COL 12, 31 Zeichen → 36); jeder Wert steht
    in seiner Zeile. Ohne lange Bezeichnung bleibt die Spalte wie bei row."""
    stream = io.StringIO()
    out = Output(stream, theme=theme())
    out.rows([("x" * 31, "a"), ("short", "b")])
    out.rows([("key", "c")])
    assert stream.getvalue().splitlines() == [
        " " * 7 + "x" * 31 + " " * 5 + "a",
        " " * 7 + "short" + " " * 31 + "b",
        " " * 7 + "key" + " " * 20 + "c",
    ]


def test_rows_fall_back_to_w_key_without_room_for_the_value(monkeypatch):
    """Bleibt neben der Rasterspalte zu wenig Platz für den Wert, setzt rows wie row: W_KEY,
    die lange Bezeichnung in eigener Zeile."""
    monkeypatch.setenv("COLUMNS", "60")
    monkeypatch.setenv("NO_COLOR", "")
    stream = Terminal()
    Output(stream, theme=theme()).rows([("x" * 31, "a"), ("short", "b")])
    assert stream.getvalue().splitlines() == [
        " " * 7 + "x" * 31,
        " " * 30 + "a",
        " " * 7 + "short" + " " * 18 + "b",
    ]


def test_pipe_never_wraps():
    """In Pipes bleibt jede Zeile ganz, egal wie lang."""
    stream = io.StringIO()
    Output(stream, theme=theme(WIDTH="20")).hint("word " * 30)
    assert len(stream.getvalue().splitlines()) == 1


def test_terminal_wraps_at_width_below_terminal(monkeypatch):
    """Im Terminal bricht der Wert bei WIDTH um und beginnt in jeder Zeile in seiner Spalte."""
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setenv("NO_COLOR", "")
    stream = Terminal()
    Output(stream, theme=theme(WIDTH="60")).row("key", "word " * 30)
    lines = stream.getvalue().splitlines()
    assert len(lines) > 1
    assert all(len(line) <= 60 for line in lines), lines
    assert all(line.startswith(" " * 30) and line[30] != " " for line in lines[1:]), lines


def test_terminal_wraps_at_terminal_width_below_width(monkeypatch):
    """Ist das Terminal schmaler als WIDTH, gilt seine Breite; WIDTH=0 heißt ganze Breite."""
    monkeypatch.setenv("COLUMNS", "50")
    monkeypatch.setenv("NO_COLOR", "")
    for width in ("120", "0"):
        stream = Terminal()
        Output(stream, theme=theme(WIDTH=width)).hint("word " * 30)
        lines = stream.getvalue().splitlines()
        assert len(lines) > 1 and all(len(line) <= 50 for line in lines), lines


def test_terminal_colors_and_no_color(monkeypatch):
    """Im Terminal Farben je Rolle; mit NO_COLOR dieselbe Ausgabe ohne Escape-Codes."""
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    colored = Terminal()
    Output(colored, theme=theme()).head("Group")
    # Farbe 11 gibt rich als helles Gelb (93) aus.
    assert "\x1b[1;93mGroup" in colored.getvalue(), repr(colored.getvalue())
    monkeypatch.setenv("NO_COLOR", "")
    plain = Terminal()
    Output(plain, theme=theme()).head("Group")
    assert plain.getvalue() == ESCAPE.sub("", colored.getvalue())


def test_current_theme_never_fails(sandbox):
    """Eine ungültige Datei bricht die Ausgabe nicht: keine Farben, Abstände der Vorlage."""
    sandbox.themes.mkdir(parents=True)
    sandbox.theme().write_text("C_HEAD=kein\n")
    fallback = current_theme()
    assert not fallback.found and set(fallback.colors.values()) == {""}
    stream = io.StringIO()
    Output(stream).head("Group")
    assert stream.getvalue() == "  Group\n"


def test_current_theme_survives_invalid_utf8(sandbox):
    """Auch ungültiges UTF-8 bricht die Ausgabe nicht: keine Farben, Abstände der Vorlage."""
    sandbox.themes.mkdir(parents=True)
    sandbox.theme().write_bytes(b"C_HEAD=\xff\n")
    assert not current_theme().found
    stream = io.StringIO()
    Output(stream).head("Group")
    assert stream.getvalue() == "  Group\n"


def test_finish_closes_each_written_stream_once():
    """finish schreibt genau eine Leerzeile auf jeden Strom, der Ausgabe bekam; ein zweites
    finish ohne neue Ausgabe schreibt nichts."""
    stream, errors = io.StringIO(), io.StringIO()
    out = Output(stream, errors, theme=theme())
    out.head("Group")
    out.finish()
    out.finish()
    assert stream.getvalue() == "  Group\n\n"
    assert errors.getvalue() == ""

    stream, errors = io.StringIO(), io.StringIO()
    out = Output(stream, errors, theme=theme())
    out.error("✗ broken")
    out.finish()
    assert stream.getvalue() == ""
    assert errors.getvalue() == "✗ broken\n\n"

    stream, errors = io.StringIO(), io.StringIO()
    out = Output(stream, errors, theme=theme())
    out.row("key", "value")
    out.error("✗ broken")
    out.finish()
    assert stream.getvalue().endswith("value\n\n")
    assert errors.getvalue() == "✗ broken\n\n"


def test_finish_without_output_writes_nothing():
    """Ohne Ausgabe kein Abschluss; was nicht über Output geht (Maschinenausgabe), zählt nicht."""
    stream, errors = io.StringIO(), io.StringIO()
    out = Output(stream, errors, theme=theme())
    stream.write("/path/to/copy\n")
    out.finish()
    assert stream.getvalue() == "/path/to/copy\n"
    assert errors.getvalue() == ""


def test_output_as_context_manager_finishes_on_exit():
    """with Output(...) as out: schließt am Ende ab, auch wenn ein Fehler herausfliegt."""
    stream = io.StringIO()
    with Output(stream, theme=theme()) as out:
        out.hint("note")
    assert stream.getvalue() == "       note\n\n"
    stream = io.StringIO()
    try:
        with Output(stream, theme=theme()) as out:
            out.hint("note")
            raise RuntimeError
    except RuntimeError:
        pass
    assert stream.getvalue() == "       note\n\n"


def test_write_without_wrap_keeps_line_whole_in_terminal(monkeypatch):
    """wrap=False: auch im schmalen Terminal eine Zeile ohne eingefügten Umbruch, mit NO_COLOR
    als reiner Text, sonst in der Farbe der Rolle."""
    monkeypatch.setenv("COLUMNS", "40")
    monkeypatch.setenv("TERM", "xterm-256color")
    command = "pipx install 'git+https://example.org/some/long/repository.git@v1.2.3+261102'"
    monkeypatch.setenv("NO_COLOR", "")
    plain = Terminal()
    out = Output(plain, theme=theme(WIDTH="40"))
    out.write(Text(command, style=out.styles["val"]), wrap=False)
    assert plain.getvalue() == command + "\n"

    monkeypatch.delenv("NO_COLOR")
    colored = Terminal()
    out = Output(colored, theme=theme(WIDTH="40"))
    out.write(Text(command, style="bold color(11)"), wrap=False)
    assert ESCAPE.search(colored.getvalue()), repr(colored.getvalue())
    assert ESCAPE.sub("", colored.getvalue()) == command + "\n"

    wrapped = Terminal()
    Output(wrapped, theme=theme(WIDTH="40")).write(Text(command))
    assert len(wrapped.getvalue().splitlines()) > 1


def test_write_without_wrap_counts_for_finish():
    """Eine Zeile mit wrap=False schließt finish ab wie jede andere Ausgabe."""
    stream = io.StringIO()
    out = Output(stream, theme=theme())
    out.write(Text("make setup"), wrap=False)
    out.finish()
    assert stream.getvalue() == "make setup\n\n"


def test_control_characters_in_values_are_replaced():
    """Echte Steuerzeichen in Überschrift, Bezeichnung, Wert, Hinweis und Fehlermeldung
    (Fenstertitel, Bildschirm löschen, DEL, C1, fremde Farbfolge) erscheinen als „�“, auch in
    einem übergebenen Text-Objekt; der Zeilenumbruch bleibt."""
    evil = "x\x1b]0;titel \x1b[2J \x7f \x9b2J \x1b[31mrot ende"
    safe = "x�]0;titel �[2J � �2J �[31mrot ende"
    stream, errors = io.StringIO(), io.StringIO()
    out = Output(stream, errors, theme=theme())
    out.head(evil)
    out.row(evil, evil)
    out.row(Text(evil), Text(evil))
    out.hint(evil)
    out.error(evil)
    assert stream.getvalue().count(safe) == 6 and errors.getvalue().count(safe) == 1
    for text in (stream.getvalue(), errors.getvalue()):
        assert not re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", text), repr(text)
    stream = io.StringIO()
    Output(stream, theme=theme()).hint("a b\nc")
    assert stream.getvalue() == "       a b\n       c\n"


def test_subclass_replacing_write_still_gets_guarded_text():
    """Ersetzt eine Unterklasse write ganz (wie agent-lessons), bekommen head, row, rows, hint
    und error trotzdem Text ohne Steuerzeichen; für eigene Ausgaben stehen guard und guarded
    öffentlich bereit."""
    evil = "x\x1b]0;titel \x1b[2J \x9b2J ende"
    seen: list[str] = []

    class Raw(Output):
        def write(self, text, stream=None, hang=0, wrap=True):
            seen.append(text.plain)

    out = Raw(io.StringIO(), io.StringIO(), theme=theme())
    out.head(evil)
    out.row(evil, evil)
    out.rows([(evil, Text(evil)), (Text(evil), evil)])
    out.hint(evil)
    out.error(evil)
    assert len(seen) >= 6 and sum(line.count("x�]0;titel �[2J �2J ende") for line in seen) == 9
    assert not any(re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", line) for line in seen), seen
    assert guard(evil) == "x�]0;titel �[2J �2J ende" == guarded(Text(evil)).plain
