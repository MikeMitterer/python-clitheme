"""ArgumentParser: Hilfe nach dem Theme; Hilfe und Fehlermeldung enden mit einer Leerzeile,
auch in Unterparsern."""

import argparse
import io
import re
import shutil

import pytest

from cli_theme import ArgumentParser, HelpFormatter, Output, load_theme, template_text

ESCAPE = "\x1b["
# App mit Optionen, langer Bezeichnung, eigenem Abschnitt und Epilog; für Pipe und Terminal.
APP = """
from cli_theme import ArgumentParser

parser = ArgumentParser(prog="app", description="Sample app.", epilog="See the README.")
parser.add_argument("-o", "--output", metavar="FILE", help="write the result to FILE")
parser.add_argument("--a-very-long-option-name", action="store_true", help="own line")
parser.add_rows("Commands", [("build", "build it"), ("app list -o x.txt", "list it")])
parser.parse_args()
"""
ROWS = [
    ("-h | --help", "show this help message and exit"),
    ("-o | --output FILE", "write the result to FILE"),
    # Ohne Kurzform bleibt deren Platz („-x | “) frei, die Langformen stehen bündig.
    ("     --a-very-long-option-name", "own line"),
]
COMMANDS = [("build", "build it"), ("app list -o x.txt", "list it")]
# Eigenes Theme mit anderen Farben und Abständen als classic.
MINE = {
    "C_HEAD": "bold+208",
    "C_KEY": "75",
    "I_HEAD": "4",
    "I_ROW": "2",
    "W_KEY": "14",
    "GAP": "4",
    "SPACE": "2",
}


def build() -> ArgumentParser:
    """Parser mit einem Unterbefehl run, wie ihn eine App anlegt."""
    parser = ArgumentParser(prog="app", description="Sample app.")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("run", help="run it")
    return parser


def ends_with_one_blank_line(text: str) -> bool:
    return text.endswith("\n\n") and not text.endswith("\n\n\n")


def own_theme(sandbox, name: str = "mine", **values: str) -> None:
    """Legt das Theme name aus classic mit ersetzten Einträgen an."""
    text = template_text()
    for key, value in values.items():
        text = re.sub(rf"(?m)^{key}=.*$", f"{key}={value}", text)
    sandbox.themes.mkdir(parents=True, exist_ok=True)
    sandbox.theme(name).write_text(text)


def expected_section(title: str, rows: list[tuple[str, str]]) -> str:
    """Abschnitt, wie ihn Output.head und Output.row mit dem gewählten Theme schreiben."""
    stream = io.StringIO()
    out = Output(stream, theme=load_theme())
    out.head(f"{title}:")
    for label, text in rows:
        out.row(label, text)
    return stream.getvalue()


def terminal_text(output: str) -> str:
    """Ausgabe aus dem Pseudo-Terminal mit \\n statt \\r\\n."""
    return output.replace("\r\n", "\n")


def test_print_help_ends_with_blank_line():
    """print_help, wie ihn eine App ohne Argumente aufruft, endet mit einer Leerzeile."""
    stream = io.StringIO()
    build().print_help(stream)
    assert ends_with_one_blank_line(stream.getvalue()), repr(stream.getvalue())


@pytest.mark.parametrize("args", [["-h"], ["--help"], ["run", "-h"]])
def test_help_option_ends_with_blank_line(args, capsys):
    """-h und --help enden mit Exit 0 und einer Leerzeile, auch im Unterparser."""
    with pytest.raises(SystemExit) as stop:
        build().parse_args(args)
    assert stop.value.code == 0
    output = capsys.readouterr().out
    assert ends_with_one_blank_line(output), repr(output)


@pytest.mark.parametrize("args", [["--unknown"], ["nope"], ["run", "--unknown"]])
def test_error_ends_with_blank_line(args, capsys):
    """Eine Fehlermeldung endet mit Exit 2 und einer Leerzeile auf stderr."""
    with pytest.raises(SystemExit) as stop:
        build().parse_args(args)
    assert stop.value.code == 2
    errors = capsys.readouterr().err
    assert "error:" in errors and ends_with_one_blank_line(errors), repr(errors)


def test_subparsers_inherit_class():
    """add_subparsers legt Unterparser derselben Klasse an."""
    parser = ArgumentParser(prog="app")
    child = parser.add_subparsers().add_parser("run")
    assert isinstance(child, ArgumentParser)


@pytest.mark.parametrize("args", [["--version"], ["run", "--version"]])
def test_version_ends_with_blank_line(args, capsys):
    """action="version" endet mit Exit 0 und einer Leerzeile, auch im Unterparser."""
    parser = ArgumentParser(prog="app")
    parser.add_argument("--version", action="version", version="%(prog)s 1.2.3")
    run = parser.add_subparsers(dest="command").add_parser("run")
    run.add_argument("--version", action="version", version="%(prog)s 1.2.3")
    with pytest.raises(SystemExit) as stop:
        parser.parse_args(args)
    assert stop.value.code == 0
    expected = "app 1.2.3\n\n" if args == ["--version"] else "app run 1.2.3\n\n"
    assert capsys.readouterr().out == expected


def test_help_uses_columns_of_output_row(sandbox, monkeypatch):
    """Überschrift wie Output.head, Optionen und Beschreibungen in den Spalten von Output.row;
    eine Bezeichnung länger als W_KEY steht allein, die Beschreibung darunter."""
    own_theme(sandbox, **MINE)
    monkeypatch.setenv("CLI_THEME", "mine")
    parser = ArgumentParser(prog="app")
    parser.add_argument("-o", "--output", metavar="FILE", help="write the result to FILE")
    parser.add_argument("--a-very-long-option-name", action="store_true", help="own line")
    text = parser.format_help()
    assert expected_section("options", ROWS) in text, text
    assert "\n       --a-very-long-option-name\n" + " " * 20 + "own line\n" in text, text
    # SPACE=2: zwei Leerzeilen vor dem Abschnitt.
    assert "\n\n\n    options:\n" in text, text


def test_add_rows_writes_section_like_options(sandbox, monkeypatch):
    """add_rows: eigener Abschnitt mit Überschrift und Zeilen wie Output.row, nach den
    Optionen und vor dem Epilog; der Aufrufer liest das Theme nicht."""
    own_theme(sandbox, **MINE)
    sandbox.env["CLI_THEME"] = "mine"
    monkeypatch.setenv("CLI_THEME", "mine")
    result = sandbox.run_script(sandbox.script(APP), "--help")
    assert result.returncode == 0, result.stderr
    assert expected_section("Commands", COMMANDS) in result.stdout, result.stdout
    assert result.stdout.index("options:") < result.stdout.index("Commands:")
    assert result.stdout.index("Commands:") < result.stdout.index("See the README.")


def test_help_in_terminal_has_only_theme_colors(sandbox):
    """Im Pseudo-Terminal: usage ohne argparse-Farbcodes (Python 3.14), Überschriften in
    C_HEAD, Optionen in C_KEY, Beschreibungen in C_TEXT."""
    sandbox.run("install")
    code, output = sandbox.run_script_in_terminal(sandbox.script(APP), "--help")
    text = terminal_text(output)
    assert code == 0, text
    usage = text.split("\n\n", 1)[0]
    assert usage.startswith("usage: app") and ESCAPE not in usage, repr(usage)
    # classic: C_HEAD=bold+11 (rich: 1;93), C_KEY=33, C_ACC=14 (rich: 96), C_TEXT=10 (rich: 92).
    assert "\n  \x1b[1;93moptions:\x1b[0m\n" in text, repr(text)
    assert "\n  \x1b[1;93mCommands:\x1b[0m\n" in text, repr(text)
    row = "\x1b[38;5;33m-o | --output\x1b[0m \x1b[96mFILE\x1b[0m     \x1b[92mwrite the result"
    assert row in text, repr(text)
    headings = [line for line in text.splitlines() if line.endswith(":\x1b[0m")]
    assert len(headings) == 2 and all(line.startswith("  \x1b[1;93m") for line in headings)


@pytest.mark.parametrize("variable", ["NO_COLOR", "TERM"])
def test_help_without_colors_keeps_columns(sandbox, variable):
    """In Pipes, mit NO_COLOR und TERM=dumb dieselben Spalten ohne Farbcodes."""
    sandbox.run("install")
    script = sandbox.script(APP)
    piped = sandbox.run_script(script, "--help").stdout
    assert ESCAPE not in piped and expected_section("options", ROWS) in piped, piped
    sandbox.env[variable] = "" if variable == "NO_COLOR" else "dumb"
    code, output = sandbox.run_script_in_terminal(script, "--help")
    assert code == 0 and terminal_text(output) == piped, repr(output)


def test_cli_theme_changes_colors_and_spacing_of_help(sandbox):
    """Ein anderes Theme über CLI_THEME ändert Farben und Abstände der Hilfe."""
    sandbox.run("install")
    own_theme(sandbox, **MINE)
    script = sandbox.script(APP)
    _, classic = sandbox.run_script_in_terminal(script, "--help")
    sandbox.env["CLI_THEME"] = "mine"
    _, mine = sandbox.run_script_in_terminal(script, "--help")
    mine = terminal_text(mine)
    assert terminal_text(classic) != mine
    assert "\n    \x1b[1;38;5;208moptions:\x1b[0m\n" in mine, repr(mine)
    label = "\x1b[38;5;75m-o | --output\x1b[0m \x1b[96mFILE\x1b[0m"
    assert f"\n  {label}\n" + " " * 20 + "\x1b[92mwrite the result" in mine, repr(mine)


def width_80(prog: str) -> argparse.HelpFormatter:
    """Fabrik statt Klasse, wie argparse sie für formatter_class erlaubt."""
    return argparse.HelpFormatter(prog, width=80)


@pytest.mark.parametrize("formatter", [argparse.RawTextHelpFormatter, width_80])
def test_add_rows_refuses_foreign_formatter(formatter):
    """add_rows mit einem Formatter, der kein HelpFormatter ist: sofort TypeError mit
    add_rows, der Klasse und dem Ausweg, statt die Abschnitte in der Hilfe wegzulassen."""
    parser = ArgumentParser(prog="app", formatter_class=formatter)
    message = r"add_rows needs formatter_class cli_theme\.HelpFormatter or a subclass, not "
    with pytest.raises(TypeError, match=message + formatter.__qualname__):
        parser.add_rows("Commands", COMMANDS)


def test_help_refuses_formatter_replaced_after_add_rows(capsys):
    """formatter_class nach add_rows ersetzt: format_help, print_help und --help scheitern mit
    TypeError, statt die Abschnitte wegzulassen."""
    parser = ArgumentParser(prog="app")
    parser.add_rows("Commands", COMMANDS)
    parser.formatter_class = argparse.RawTextHelpFormatter
    for show in (parser.format_help, parser.print_help, lambda: parser.parse_args(["--help"])):
        with pytest.raises(TypeError, match="RawTextHelpFormatter"):
            show()
    assert "Commands" not in capsys.readouterr().out


class OwnFormatter(HelpFormatter):
    """Unterklasse, wie eine App sie für eigene Anpassungen anlegt."""


@pytest.mark.parametrize("formatter", [argparse.RawTextHelpFormatter, width_80, OwnFormatter])
def test_other_formatter_without_add_rows_works(formatter):
    """Ohne add_rows hilft ein anderer Formatter wie in argparse, auch als Fabrik; die Hilfe
    endet mit einer Leerzeile. Eine Unterklasse von HelpFormatter nimmt add_rows an."""
    parser = ArgumentParser(prog="app", formatter_class=formatter)
    parser.add_argument("-o", "--output", metavar="FILE", help="write the result to FILE")
    if formatter is OwnFormatter:
        parser.add_rows("Commands", COMMANDS)
    text = parser.format_help()
    assert text.startswith("usage: app") and ends_with_one_blank_line(text), text
    assert ("Commands:" in text) is (formatter is OwnFormatter), text


# Python-Versionen, die requires-python zulässt; Python 3.15 ruft _get_formatter(file=…) und
# format_help(formatter=…) auf.
PYTHONS = ("3.11", "3.12", "3.13", "3.14", "3.15")
# App, die nach add_rows einen fremden Formatter setzt; --help muss mit TypeError scheitern.
REPLACED = """
import argparse
from cli_theme import ArgumentParser

parser = ArgumentParser(prog="app")
parser.add_rows("Commands", [("build", "build it")])
parser.formatter_class = argparse.RawTextHelpFormatter
parser.parse_args()
"""


@pytest.mark.parametrize("version", PYTHONS)
def test_help_same_under_each_python(sandbox, version):
    """Hilfe in Pipe und Terminal, Fehlermeldung mit usage und der TypeError aus add_rows sind
    unter jeder vorhandenen Python-Version gleich wie unter der .venv der Tests."""
    python = shutil.which(f"python{version}")
    if python is None:
        pytest.skip(f"python{version} nicht vorhanden")
    sandbox.run("install")
    sandbox.use_package_from_source()
    app = sandbox.script(APP)
    for args in (["--help"], ["--unknown"]):
        expected, actual = (
            sandbox.run_script(app, *args),
            sandbox.run_script(app, *args, python=python),
        )
        assert (actual.returncode, actual.stdout, actual.stderr) == (
            expected.returncode,
            expected.stdout,
            expected.stderr,
        ), actual.stderr
    assert sandbox.run_script_in_terminal(app, "--help", python=python) == (
        sandbox.run_script_in_terminal(app, "--help")
    )
    replaced = sandbox.run_script(sandbox.script(REPLACED), "--help", python=python)
    assert replaced.returncode == 1 and "add_rows needs formatter_class" in replaced.stderr
    assert "Commands" not in replaced.stdout


def test_long_forms_line_up_with_and_without_short_form(sandbox, capsys):
    """Kurz- und Langform als „-i | --info“; ohne Kurzform bleibt deren Platz frei, die
    Langform steht unter den anderen; die Beschreibung bleibt in Spalte I_ROW + W_KEY + GAP."""
    parser = ArgumentParser(prog="app")
    parser.add_argument("-i", "--info", action="store_true", help="show info")
    parser.add_argument("--restore", metavar="FILE", help="restore from FILE")
    parser.add_argument("-v", action="store_true", help="short only")
    parser.print_help()
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith(" ")]
    info = next(line for line in lines if "--info" in line)
    restore = next(line for line in lines if "--restore" in line)
    short = next(line for line in lines if line.strip().startswith("-v"))
    assert info.startswith(" " * 7 + "-i | --info")
    assert restore.startswith(" " * 7 + "     --restore FILE")
    assert info.index("--info") == restore.index("--restore")
    assert short.startswith(" " * 7 + "-v ")
    column = 7 + 21 + 2
    assert info.index("show") == restore.index("restore from") == short.index("short") == column


def test_help_replaces_control_characters(sandbox):
    """Steuerzeichen in Beschreibung und Hilfetext einer Option erscheinen in der Hilfe als
    „�“."""
    script = sandbox.script(
        "from cli_theme import ArgumentParser\n"
        "evil = 'x\\x1b]0;titel \\x1b[2J \\x9b2J ende'\n"
        "parser = ArgumentParser(prog='app', usage='app \\x1b]0;x', description=evil)\n"
        "parser.add_argument('--out', help=evil)\n"
        "parser.parse_args()\n"
    )
    for output in (
        sandbox.run_script(script, "--help").stdout,
        sandbox.run_script_in_terminal(script, "--help")[1],
    ):
        assert output.count("x�]0;titel �[2J �2J ende") == 2, repr(output)
        assert "app �]0;x" in output, repr(output)
        assert "\x1b]" not in output and "\x1b[2J" not in output and "\x9b" not in output
