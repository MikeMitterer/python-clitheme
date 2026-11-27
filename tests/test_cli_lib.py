"""cli.lib.sh, die Bash-Ausgabe im CLI-Theme, und clilib-path.

Übernommen aus den Tests von BashLib (test/_testTheme.sh, test/_testHelpFormat.sh und der
cli-Teil von test/_testBashVersion.sh), mit denselben Fällen und Erwartungen; statt BashLib
tools.lib.sh bindet jeder Lauf nur cli.lib.sh dieses Checkouts ein. Theme-Werte kommen vom echten
clitheme der Test-venv in einer Sandbox (eigenes HOME und XDG_CONFIG_HOME).
"""

import errno
import os
import pty
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import COMMAND

ROOT = Path(__file__).resolve().parents[1]
LIBS = ROOT / "src" / "cli_theme" / "bash"
CLILIB_PATH = ROOT / "bin" / "clilib-path"
ESC = "\x1b"
INSTALL = "pipx install git+https://github.com/MikeMitterer/python-clitheme.git"


class Lib:
    """Bash mit cli.lib.sh in der Sandbox; PATH nur mit clitheme der Test-venv und Bash."""

    def __init__(self, sandbox):
        self.base = sandbox.root
        tool_bin = self.base / "bin"
        tool_bin.mkdir()
        (tool_bin / "clitheme").symlink_to(COMMAND)
        bash_dir = os.path.dirname(shutil.which("bash"))
        self.with_clitheme = f"{tool_bin}:{bash_dir}:/usr/bin:/bin"
        self.without = f"{bash_dir}:/usr/bin:/bin"
        self.env = dict(
            sandbox.env,
            PATH=self.with_clitheme,
            XDG_CACHE_HOME=str(self.base / "cache"),
            CLI_LIBS=str(LIBS),
            TERM="xterm-256color",
            # Sprache des Kopfes von showMakeTargets fest, sonst gälte die Systemsprache
            LANG="en_US.UTF-8",
        )
        self.env.pop("BASH_LIBS", None)
        subprocess.run(
            ["clitheme", "install"], env=self.env, capture_output=True, check=True, timeout=30
        )
        self.theme = Path(self.env["XDG_CONFIG_HOME"]) / "clitheme" / "classic.theme"

    def run(self, code, *, terminal=False, extra=None, setup="", stderr_ok=False):
        """code nach dem Einbinden von cli.lib.sh; stdout als Text (Pipe) oder die ganze
        Ausgabe eines Pseudoterminals."""
        command = [
            "bash",
            "-euo",
            "pipefail",
            "-c",
            setup + '\nsource "$CLI_LIBS/cli.lib.sh"\n' + code,
        ]
        settings = dict(self.env, **(extra or {}))
        if not terminal:
            result = subprocess.run(
                command, env=settings, capture_output=True, text=True, timeout=10
            )
            assert result.returncode == 0, (code, result.stderr)
            assert stderr_ok or not result.stderr, result.stderr
            return result.stdout
        master, slave = pty.openpty()
        child = subprocess.Popen(
            command, env=settings, stdin=subprocess.DEVNULL, stdout=slave, stderr=slave
        )
        os.close(slave)
        chunks = []
        try:
            while True:
                try:
                    chunk = os.read(master, 65536)
                except OSError as error:
                    if error.errno != errno.EIO:
                        raise
                    break
                if not chunk:
                    break
                chunks.append(chunk)
        finally:
            os.close(master)
        assert child.wait(timeout=10) == 0
        return b"".join(chunks).decode().replace("\r\n", "\n")


@pytest.fixture
def lib(sandbox) -> Lib:
    return Lib(sandbox)


def test_theme_values_and_output(lib):
    """Werte aus clitheme export, Farben als Escape-Text, Ausgabe in Pipe und am Terminal
    (BashLib _testTheme.sh)."""
    run = lib.run
    assert (
        run(
            'printf "%s|%s|%s|%s" "$THEME_NAME" "$THEME_ORIGIN" "$THEME_WIDTH_TARGET" '
            '"${#THEME_INDENT_TARGET}"'
        )
        == "classic|default|21|7"
    )
    assert (
        run('printf "%s|%s|%s" "$THEME_COLOR_GROUP" "$THEME_COLOR_SERVER" "$C_OFF"')
        == r"\x1B[1;38;5;11m|\x1B[38;5;13m|\x1B[0m"
    )
    assert run('printf "%s" "$THEME_SOURCE"') == str(lib.theme)
    mono = run("printThemeHeading Titel", terminal=True, extra={"CLI_THEME": "mono"})
    assert "\x1b[1;38;5;15mTitel" in mono
    assert run('printf "%s|%s" "$THEME_NAME" "$THEME_ORIGIN"', extra={"CLI_THEME": "mono"}) == (
        "mono|CLI_THEME"
    )
    assert run("printThemeRow opt Text") == "       opt                    Text\n"
    assert run("printThemeHeading Titel") == "\n  Titel\n"
    colored = run(
        "printThemeHeading Titel; printThemeRow opt Text; printThemeStatus + Gut OK; "
        "printThemeStatus ! Warn WARN; printThemeStatus x Fehler ERR",
        terminal=True,
    )
    assert "\x1b[1;38;5;11mTitel\x1b[0m" in colored
    for value in ("38;5;33", "38;5;10", "38;5;208", "1;38;5;196"):
        assert f"\x1b[{value}m" in colored, value

    # themeAccent liefert Escape-Text: über themeStyle umgesetzt bzw. entfernt, mit echo roh.
    accent = 'themeStyle "x $(themeAccent N) y" "$THEME_COLOR_DESC"'
    assert run(accent) == "x N y"
    expected = "\x1b[38;5;10mx \x1b[38;5;14mN\x1b[0m\x1b[38;5;10m y\x1b[0m"
    assert expected in run(accent, terminal=True)
    assert run('echo "$(themeAccent N)"') == "\\x1B[38;5;14mN\\x1B[0m\\x1B[38;5;10m\n"
    # Farbfragmente in usageLine-Texten, wie ${RED}…${NC} aus der Palette von BashLib
    red, off = r"\x1B[38;5;196m", r"\x1B[0m"
    for extra in ({"NO_COLOR": ""}, {"TERM": "dumb"}):
        line = f'usageLine "{red}opt{off}" "{red}Text{off}"'
        assert ESC not in run(line, terminal=True, extra=extra)
    assert run(f'usageLine "{red}opt{off}" Text yes') == "       opt                        Text\n"
    assert run("usageLine opt Text intend") == run("usageLine opt Text 4")


def test_own_values_win_over_inherited(lib):
    """Eigene THEME_*-Werte des Skripts gewinnen; geerbte, exportierte zählen nicht."""
    run = lib.run
    own = 'THEME_INDENT_TARGET=""; THEME_WIDTH_TARGET=5; THEME_COLUMN_GAP=3'
    assert run("printThemeRow opt Text", setup=own) == "opt     Text\n"
    for color in ("'\\033[35m'", "'\\x1B[35m'"):
        heading = run("printThemeHeading Titel", terminal=True, setup=f"THEME_COLOR_GROUP={color}")
        assert "\x1b[35mTitel" in heading
    inherited = {
        "THEME_WIDTH_TARGET": "5",
        "THEME_COLUMN_GAP": "3",
        "THEME_INDENT_TARGET": "",
        "THEME_COLOR_GROUP": "\\033[35m",
        "THEME_GROUP_SPACING": "3",
    }
    assert run("printThemeRow opt Text", extra=inherited) == "       opt                    Text\n"
    assert "\x1b[1;38;5;11mTitel" in run("printThemeHeading Titel", terminal=True, extra=inherited)
    assert run("printThemeHeading Titel", extra=inherited) == "\n  Titel\n"


def test_notices_and_values_are_never_executed(lib):
    """Befund von clitheme einmal am Terminal, nicht in der Pipe; Werte von clitheme und ein
    geerbter Export laufen nie als Befehl; ohne clitheme oder mit gescheitertem Export keine
    Farben, die Ersatzabstände und je ein Hinweis mit dem nächsten Schritt."""
    run, base = lib.run, lib.base
    classic = lib.theme.read_text()
    lib.theme.unlink()
    missing = run("printThemeHeading Titel; printThemeRow opt Text", terminal=True)
    assert missing.count("clitheme install") == 1 and ESC not in missing, missing
    assert run("printThemeRow opt Text") == "       opt                    Text\n"
    lib.theme.write_text(classic)

    hostile = base / "$(touch executed) `touch executed`"
    hostile.mkdir()
    places = {"XDG_CONFIG_HOME": str(hostile), "XDG_CACHE_HOME": str(hostile / "cache")}
    result = run("printThemeRow opt Text", terminal=True, extra=places)
    assert "$(touch executed)" in result, result
    assert not (base / "executed").exists() and not Path("executed").exists()

    # Geerbter Export (CLITHEME_EXPORT, aus Make mit Leerzeichen statt Zeilenumbrüchen):
    # übernommen ohne clitheme-Aufruf; mit fremdem Namen, einer Farbe, die keine SGR-Folge
    # ist, oder einem Hinweis gilt er nicht, dann fragt themeLoad clitheme selbst.
    exported = subprocess.run(
        ["clitheme", "export", "--bash"],
        env=dict(lib.env, CLI_THEME="mono"),
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout
    collapsed = exported.replace("\n", " ").strip()
    show = 'printf "%s|%s" "$THEME_NAME" "$THEME_COLOR_GROUP"'
    without = {"PATH": lib.without, "CLITHEME_EXPORT": collapsed}
    assert run(show, extra=without) == r"mono|\x1B[1;38;5;15m"
    assert run(show, extra={"CLITHEME_EXPORT": exported}) == r"mono|\x1B[1;38;5;15m"
    extended = collapsed + " PATH=/nowhere THEME_COLOR_X='\x1b[1m' THEME_EVIL=x"
    assert (
        run(
            'printf "%s|%s|%s|%s" "$THEME_NAME" "${THEME_COLOR_X-unset}" "${THEME_EVIL-unset}" '
            '"$PATH"',
            extra={"CLITHEME_EXPORT": extended},
        )
        == f"mono|unset|unset|{lib.with_clitheme}"
    )
    group = "THEME_COLOR_GROUP='\x1b[1;38;5;15m'"
    for refused in (
        collapsed.replace(group, "THEME_COLOR_GROUP='\x1b]0;x\x07'"),
        collapsed.replace(group, ""),
        collapsed.replace("THEME_ORIGIN=CLI_THEME", "THEME_ORIGIN='\x1b]0;x\x07'"),
    ):
        assert refused != collapsed
        assert run(show, extra={"CLITHEME_EXPORT": refused}) == r"classic|\x1B[1;38;5;11m", refused
    # Ein geerbter Export gilt je Rezeptzeile ohne Hinweis (T-78): mit Befund im Export die Werte
    # daraus; leer (clitheme fehlte beim Aufrufer) ohne Farben, mit Ersatzabständen, ohne eigenen
    # Aufruf von clitheme. Am Terminal erscheint in beiden Fällen kein Hinweis.
    noticed = collapsed.replace("THEME_NOTICE=''", "THEME_NOTICE='Befund clitheme install'")
    assert noticed != collapsed
    assert run(show, extra={"CLITHEME_EXPORT": noticed}) == r"mono|\x1B[1;38;5;15m"
    for inherited in (noticed, ""):
        extra = {"CLITHEME_EXPORT": inherited, "PATH": lib.without}
        shown = run("printThemeHeading Titel; printThemeRow opt Text", terminal=True, extra=extra)
        assert "Befund" not in shown and "clitheme fehlt" not in shown, shown
    empty = {"CLITHEME_EXPORT": "", "PATH": lib.without}
    assert run('printf "%s|%s" "$THEME_COLOR_GROUP" "$THEME_WIDTH_TARGET"', extra=empty) == "|21"
    origin = collapsed.replace(
        "THEME_ORIGIN=CLI_THEME", "THEME_ORIGIN='$(touch executed) `touch executed`'"
    )
    assert origin != collapsed
    shown = run('printf "%s" "$THEME_ORIGIN"', extra={"CLITHEME_EXPORT": origin})
    assert shown == "$(touch executed) `touch executed`"
    assert not (base / "executed").exists() and not Path("executed").exists()

    # Ohne clitheme im PATH
    extra = {"PATH": lib.without}
    values = 'printf "%s|%s|%s" "$THEME_COLOR_GROUP" "$THEME_WIDTH_TARGET" "$THEME_COLUMN_GAP"'
    assert run(values, extra=extra) == "|21|2"
    assert run("printThemeRow opt Text", extra=extra) == "       opt                    Text\n"
    plain = run("printThemeHeading Titel; printThemeRow opt Text", terminal=True, extra=extra)
    assert ESC not in plain and plain.count(INSTALL) == 1, plain

    # Installiert, aber export scheitert: `false` unter dem Namen clitheme.
    broken_bin = base / "broken-bin"
    broken_bin.mkdir()
    (broken_bin / "clitheme").symlink_to(shutil.which("false"))
    extra = {"PATH": f"{broken_bin}:{lib.without}"}
    assert run('printf "%s|%s" "$THEME_COLOR_GROUP" "$THEME_WIDTH_TARGET"', extra=extra) == "|21"
    broken = run("printThemeHeading Titel; printThemeRow opt Text", terminal=True, extra=extra)
    assert ESC not in broken and broken.count("clitheme export gescheitert") == 1, broken
    assert "\n       clitheme export --bash\n" in broken and "pipx install" not in broken, broken


HELP = """printThemeHeading "Optionen"
printThemeOption -i --info "" "Einstellungen anzeigen"
printThemeOption "" --restore DATEI "Sicherung zurückspielen"
printThemeOption -h --help "Diese Hilfe anzeigen"
printThemeOption -v "" "" "Nur die Kurzform"
printThemeOption "" --output-directory ORDNER "Lange Option, Beschreibung darunter"
printThemeHeading "Beispiele"
printThemeExample "demo --info" "Einstellungen anzeigen"
printThemeExample "demo --restore backup-2026-11-06.tar" "Sicherung vom 6. November zurückspielen"
usageLine "-x | --extra" "Alte Form bleibt gültig"
usageLine "" "eingerückt" yes"""


def test_help_options_and_examples(lib):
    """printThemeOption und printThemeExample: reservierte Kurzform-Spalte, Metavariablen,
    Beispiele; usageLine bleibt (BashLib _testHelpFormat.sh)."""
    out = lib.run(HELP)
    expected = """
  Optionen
       -i | --info            Einstellungen anzeigen
            --restore DATEI   Sicherung zurückspielen
       -h | --help            Diese Hilfe anzeigen
       -v                     Nur die Kurzform
            --output-directory ORDNER
                              Lange Option, Beschreibung darunter

  Beispiele
       demo --info            Einstellungen anzeigen
       demo --restore backup-2026-11-06.tar
                              Sicherung vom 6. November zurückspielen
       -x | --extra           Alte Form bleibt gültig
                                  eingerückt"""
    assert "\n".join(line.rstrip() for line in out.splitlines()) == expected
    assert ESC not in out
    lines = out.splitlines()
    info = next(line for line in lines if "--info" in line)
    restore = next(line for line in lines if "--restore DATEI" in line)
    assert info.index("Einstellungen") == 30
    assert info.index("--info") == restore.index("--restore")

    colored = lib.run(HELP, terminal=True)
    assert "\x1b[1;38;5;11mOptionen" in colored
    assert "\x1b[38;5;33m-i | --info" in colored
    assert "--restore \x1b[38;5;14mDATEI\x1b[0m\x1b[38;5;33m" in colored
    assert "\x1b[38;5;10mSicherung zurückspielen" in colored
    assert "\x1b[38;5;33mdemo --info" in colored
    plain = lib.run(HELP, terminal=True, extra={"NO_COLOR": "1"})
    assert ESC not in plain
    assert "            --restore DATEI   Sicherung zurückspielen" in plain

    out = lib.run('printThemeOption "" --name "\\$(touch executed)" "Wert \\`touch executed\\`"')
    assert "$(touch executed)" in out
    assert not (lib.base / "executed").exists() and not Path("executed").exists()


def old_bash() -> str | None:
    """Eine Bash unter 5, etwa /bin/bash 3.2 unter macOS."""
    for candidate in ("/bin/bash", "/usr/bin/bash"):
        if os.access(candidate, os.X_OK):
            major = subprocess.run(
                [candidate, "-c", 'echo "${BASH_VERSINFO[0]}"'], capture_output=True, text=True
            ).stdout
            if int(major) < 5:
                return candidate
    return None


def source_lib(bash: str, env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [bash, "-c", '. "$CLI_LIBS/cli.lib.sh"; echo weiter'],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_bash_5_required(lib):
    """Unter Bash 5 bleibt das Einbinden still; unter einer älteren Bash endet das Skript mit
    Meldung und Installationshinweis auf stderr (BashLib _testBashVersion.sh)."""
    result = source_lib("bash", lib.env)
    assert (result.returncode, result.stdout, result.stderr) == (0, "weiter\n", "")
    old = old_bash()
    if old is None:
        pytest.skip("keine Bash < 5")
    version = subprocess.run(
        [old, "-c", 'echo "${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}.${BASH_VERSINFO[2]}"'],
        capture_output=True,
        text=True,
    ).stdout.strip()
    result = source_lib(old, lib.env)
    assert (result.returncode, result.stdout) == (1, "")
    assert (
        result.stderr == f"  ✗ Bash 5 nötig, läuft mit Bash {version}\n       brew install bash\n"
    )


def test_works_alongside_bashlib(lib):
    """Ohne BashLib keine Palette; mit BashLib in beiden Reihenfolgen ohne Fehler, und
    BashLib tools.lib.sh hat danach seine Palette."""
    from test_makefile import bash_libs

    assert lib.run('printf "%s" "${RED-unset}|${NC-unset}|${__CLI_LIB__-unset}"') == (
        "unset|unset|unset"
    )
    env = dict(lib.env, BASH_LIBS=bash_libs())
    probe = 'printThemeRow opt Text; printf "%s|%s" "$NC" "$GREEN"'
    for order in (
        '. "$CLI_LIBS/cli.lib.sh"; . "$BASH_LIBS/tools.lib.sh"',
        '. "$BASH_LIBS/tools.lib.sh"; . "$CLI_LIBS/cli.lib.sh"',
        '. "$CLI_LIBS/cli.lib.sh"; . "$BASH_LIBS/colors.lib.sh"',
    ):
        result = subprocess.run(
            ["bash", "-euo", "pipefail", "-c", f"{order}; {probe}"],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0 and not result.stderr, (order, result.stderr)
        assert result.stdout == ("       opt                    Text\n" r"\x1B[0m|\x1B[38;5;10m"), (
            order
        )


def test_clilib_path_in_checkout(tmp_path):
    """clilib-path nennt im Checkout src/cli_theme/bash, auch unter Bash 3.2 und über einen
    Link (wie pipx ihn anlegt); mit Argument nur die Aufrufzeile."""
    link = tmp_path / "clilib-path"
    link.symlink_to(CLILIB_PATH)
    for command in (["bash", str(link)], [old_bash() or "bash", str(CLILIB_PATH)]):
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        assert result.stdout == f"{LIBS}\n"
    result = subprocess.run([str(CLILIB_PATH), "x"], capture_output=True, text=True)
    assert result.returncode == 2 and "Aufruf: clilib-path" in result.stderr


def test_values_are_literal_and_only_color_sequences_count(lib):
    """Werte erscheinen wörtlich, ohne themeEscape: Backslashes, $(…) und fremde Steuerfolgen
    (Fenstertitel, Bildschirm löschen) stehen als Text da, in der Pipe und am Terminal. Nur
    Farbfolgen als Escape-Text (\\x1B[…m, \\033[…m, \\e[…m) wirken am Terminal und fehlen in der
    Pipe. themeEscape gibt seinen Text unverändert zurück; showMenu gibt es nicht mehr."""
    run = lib.run
    value = r"C:\new\table $(touch executed) \x07 \x1B]0;titel\x07 \x1B[2J"
    script = lib.base / "value.sh"
    script.write_text(f"printThemeValue Pfad '{value}'\nprintThemeStatus x '{value}' ERR\n")
    call = f'source "{script}"'
    piped = run(call)
    assert piped == f"       Pfad                   {value}\n  x {value}\n"
    shown = run(call, terminal=True)
    assert shown.count(value) == 2, shown
    assert "\x1b]" not in shown and "\x1b[2J" not in shown and "\x07" not in shown, shown
    assert not (lib.base / "executed").exists() and not Path("executed").exists()

    for code in (r"\x1B[35m", r"\x1b[35m", r"\033[35m", r"\e[35m"):
        text = f"a {code}b\\x1B[0m c"
        assert run(f"printThemeHint '{text}'") == "       a b c\n", code
        assert "a \x1b[35mb\x1b[0m c" in run(f"printThemeHint '{text}'", terminal=True), code

    assert run(r"themeEscape 'a\b\\c'") == r"a\b\\c"
    assert run("declare -F showMenu || true") == ""


MAKEFILE = """##@ Setup
setup: .venv ## Bereit zum Entwickeln
install-from-working-copy: ## Länger als W_KEY
VERSION := 1.0 ## kein Target
NAME:= 1 ## auch kein Target
.PHONY: setup

##@ Release
tag-major: precheck ## Major-Release, inkompatibel — Maintainer
tag-minor: ## Minor-Release {minor}, {version} bleibt
"""
SERVER = """##@ Server
server-update: ##R Stack aktualisieren
server-DANGER-restore: ##D Backup einspielen
local: ## Lokal $(touch executed) `touch executed` it's & \\n %s
"""


def make_lib(lib, code, **options):
    """code nach dem Einbinden von make.lib.sh (die cli.lib.sh selbst lädt)."""
    return lib.run(f'source "$CLI_LIBS/make.lib.sh"\n{code}', **options)


def test_make_targets_without_bashlib(lib):
    """showMakeTargets PROJEKT DATEI… (aus BashLib _testMake.sh, ohne BashLib): Kopf mit
    Aufruf und Projekt, Gruppen und Targets in Spalten, Beschreibungen wörtlich, auch
    Platzhalter wie {version}; ##R und ##D in Server- und Danger-Farbe; nichts wird
    ausgewertet."""
    (lib.base / "Makefile").write_text(MAKEFILE)
    (lib.base / "server.mk").write_text(SERVER)
    files = f"'{lib.base}/Makefile'"
    out = make_lib(lib, f"showMakeTargets 'demo 1.4.9' {files}")
    assert (
        out
        == """
Please use `make <target>' where <target> is one of

Project: demo 1.4.9

  Setup
       setup                  Bereit zum Entwickeln
       install-from-working-copy
                              Länger als W_KEY

  Release
       tag-major              Major-Release, inkompatibel — Maintainer
       tag-minor              Minor-Release {minor}, {version} bleibt

"""
    )
    assert make_lib(lib, f"showMakeTargets '' {files}").startswith("\n  Setup\n")
    # Targets ohne Gruppe direkt nach dem Kopf: eine Leerzeile dazwischen
    (lib.base / "plain.mk").write_text("help: ## Hilfe\n##@ Setup\nsetup: ## Einrichten\n")
    out = make_lib(lib, f"showMakeTargets demo '{lib.base}/plain.mk'")
    assert out.endswith(
        "\nProject: demo\n\n       help                   Hilfe\n"
        "\n  Setup\n       setup                  Einrichten\n\n"
    )
    loaded = make_lib(lib, "declare -F readProjectVersion makeFill showMakeHeader || true")
    assert loaded == ""

    # Mehrere Dateien in ihrer Reihenfolge; Kopf und Beschreibung wörtlich
    hostile = "$(touch executed) `touch executed` it's & \\n %s"
    (lib.base / "name").write_text(hostile)
    both = f"{files} '{lib.base}/server.mk'"
    out = make_lib(lib, f'showMakeTargets "$(< "{lib.base}/name")" {both}')
    assert f"\nProject: {hostile}\n" in out
    assert f"       local                  Lokal {hostile}\n" in out
    assert out.index("tag-minor") < out.index("  Server\n")
    assert not (lib.base / "executed").exists() and not Path("executed").exists()

    names = ("GROUP", "TARGET", "SERVER", "DANGER")
    colors = make_lib(lib, "".join(f'printf "%s|" "$THEME_COLOR_{name}";' for name in names))
    group, target, server, danger = (c.replace("\\x1B", "\x1b") for c in colors.split("|")[:4])
    assert len({group, target, server, danger}) == 4 and server.startswith("\x1b[")
    shown = make_lib(lib, f"showMakeTargets demo '{lib.base}/server.mk'", terminal=True)
    # Kopf wie showMakeHeader aus BashLib: target und Projekt in der Gruppenfarbe
    assert f"Please use `make <{group}target\x1b[0m>' where <target> is one of" in shown
    assert f"Project: {group}demo\x1b[0m" in shown
    for color, name in ((server, "server-update"), (danger, "server-DANGER-restore")):
        assert f"{color}{name}" in shown, name
    assert f"{target}local" in shown
    plain = make_lib(lib, f"showMakeTargets demo {files}", terminal=True, extra={"NO_COLOR": "1"})
    assert ESC not in plain and "Bereit zum Entwickeln" in plain


def test_make_head_language(lib):
    """Kopf englisch als Standard, deutsch bei deutscher Sprache; LANGUAGE geht vor, außer die
    Locale ist C; ohne Locale die Systemsprache (defaults); eine Sprache ohne Texte wird
    englisch; eine weitere Sprache sind zwei Einträge in MAKE_TEXTS."""
    (lib.base / "plain.mk").write_text("help: ## Hilfe\n")
    call = f"showMakeTargets demo '{lib.base}/plain.mk'"
    english = "Please use `make <target>' where <target> is one of"
    german = "Verwende `make <target>', wobei <target> eines der folgenden ist"

    def head(**extra: str) -> list[str]:
        return make_lib(lib, call, extra=extra).splitlines()[1:4]

    assert head() == [english, "", "Project: demo"]
    assert head(LANG="de_AT.UTF-8") == [german, "", "Projekt: demo"]
    assert head(LANG="fr_FR.UTF-8")[2] == "Project: demo"
    assert head(LANG="en_US.UTF-8", LANGUAGE="de:en")[2] == "Projekt: demo"
    assert head(LANG="C", LANGUAGE="de")[2] == "Project: demo"
    # Ohne Locale: erste Systemsprache aus defaults (hier ein Ersatz, der de-AT nennt)
    fake = lib.base / "fake-defaults"
    fake.mkdir()
    (fake / "defaults").write_text("#!/bin/sh\nprintf '(\\n    \"de-AT\",\\n    en\\n)\\n'\n")
    (fake / "defaults").chmod(0o755)
    system = {"LANG": "", "PATH": f"{fake}:{lib.with_clitheme}"}
    assert head(**system)[2] == "Projekt: demo"
    french = (
        "MAKE_TEXTS[fr.usage]=\"Utilisez \\`make <{target}>'\"; MAKE_TEXTS[fr.project]='Projet :'; "
    )
    out = make_lib(lib, french + call, extra={"LANG": "fr_FR.UTF-8"}).splitlines()
    assert out[1:4] == ["Utilisez `make <target>'", "", "Projet : demo"]


def test_make_targets_refuses_wrong_calls(lib):
    """Weniger als zwei Argumente: Exit 2; eine fehlende Datei: Exit 1 ohne halbe Hilfe."""
    (lib.base / "Makefile").write_text(MAKEFILE)
    missing = f"showMakeTargets demo '{lib.base}/Makefile' '{lib.base}/missing.mk'"
    for call, code, message in (
        ("showMakeTargets demo", 2, "PROJEKT DATEI… erwartet"),
        (missing, 1, "missing.mk"),
    ):
        result = subprocess.run(
            ["bash", "-c", f'source "$CLI_LIBS/make.lib.sh"; {call}'],
            env=lib.env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert (result.returncode, result.stdout) == (code, ""), call
        assert message in result.stderr, result.stderr


# Alles außer Farbfolgen, Zeilenumbruch und Tabulator: darf nie in der Ausgabe stehen.
FOREIGN_CONTROL = re.compile(r"\x1b(?!\[[0-9;]*m)|[\x00-\x08\x0b-\x1a\x1c-\x1f\x7f-\x9f]")


def test_control_characters_in_values_are_replaced(lib):
    """Echte Steuerzeichen in einem Wert (Fenstertitel, Bildschirm löschen, Klingel, DEL, C1)
    erscheinen als „�“, in der Pipe und am Terminal, über jede Ausgabefunktion und über
    showMakeTargets; Zeilenumbruch, Tabulator und Umlaute bleiben. Eine fremde Farbfolge wirkt
    nur am Terminal."""
    safe = "x�]0;titel� �[2J � �2J ende"
    evil = "x\x1b]0;titel\x07 \x1b[2J \x7f \x9b2J ende"
    (lib.base / "evil.mk").write_text(f"##@ G\nziel: ## {evil}\n")
    script = lib.base / "evil.sh"
    script.write_text(
        'source "$CLI_LIBS/make.lib.sh"\n'
        r"evil=$'x\033]0;titel\a \033[2J \177 \302\2332J ende'"
        "\n"
        'printThemeHeading "$evil"; printThemeValue "$evil" "$evil"; printThemeHint "$evil"\n'
        'printThemeStatus x "$evil" ERR; usageLine "$evil" "$evil"\n'
        'printThemeOption -o --out "$evil" "$evil"\n'
        f'showMakeTargets "$evil" "{lib.base}/evil.mk"\n'
    )
    for terminal in (False, True):
        out = lib.run(f'source "{script}"', terminal=terminal)
        assert out.count(safe) == 11, out
        assert not FOREIGN_CONTROL.search(out), repr(out)
    kept = lib.run(r"printThemeHint $'ä §\tb\nc \033[31mrot\033[0m'")
    assert kept == "       ä §\tb\nc rot\n"
    shown = lib.run(r"printThemeHint $'\033[31mrot\033[0m'", terminal=True)
    assert "\x1b[31mrot\x1b[0m" in shown
