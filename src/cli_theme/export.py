"""Aufgelöste Theme-Werte für Bash, Make und als JSON: THEME_*-Werte aus dem gewählten Theme.
Dazu der Pfad des Deno-Pakets @mmit/clitheme, das mit clitheme kommt (deno_module).

Gelesen wird über load_theme, mit denselben Regeln wie in Python; Bash und Make lesen die
Theme-Datei so nicht mehr selbst. Fehlt die Datei oder ist sie ungültig, gibt es keine Farben,
die Abstände der classic-Vorlage und THEME_NOTICE mit Befund und nächstem Schritt.

Das Ergebnis liegt im Cache unter ${XDG_CACHE_HOME:-~/.cache}/clitheme/. Der Dateiname ist
ein Hash über alles, was das Ergebnis ändert (Version, CLI_THEME, Stand der mit clitheme use
gespeicherten Wahl, Ort und Stand der Theme-Datei, Sprache); eine fertige Datei ändert sich nie
mehr.
"""

import hashlib
import json
import os
import shlex
import stat
import time
from importlib.metadata import version
from pathlib import Path

from cli_theme.i18n import N_, _
from cli_theme.theme import (
    PACKAGE,
    THEME_DIR,
    ThemeError,
    _refuse_link,
    config_dir,
    fallback_theme,
    load_theme,
    selection_error,
    selection_path,
    source_path,
    theme_name,
    theme_origin,
    write_file,
)

# Variable je Farbrolle (Escape-Folge), wie BashLib und MakeLib sie nennen.
COLORS = (
    ("THEME_COLOR_GROUP", "head"),
    ("THEME_COLOR_TARGET", "key"),
    ("THEME_COLOR_DESC", "text"),
    ("THEME_COLOR_VALUE", "val"),
    ("THEME_COLOR_HINT", "hint"),
    ("THEME_COLOR_ACCENT", "acc"),
    ("THEME_COLOR_SUCCESS", "ok"),
    ("THEME_COLOR_WARNING", "warn"),
    ("THEME_COLOR_DANGER", "err"),
    ("THEME_COLOR_SERVER", "mark"),
)
# Einrückungen als Leerzeichen, die übrigen Abstände als Zahl.
INDENTS = (
    ("THEME_INDENT_GROUP", "i_head"),
    ("THEME_INDENT_TARGET", "i_row"),
    ("THEME_INDENT_HINT", "i_hint"),
)
NUMBERS = (
    ("THEME_WIDTH_TARGET", "w_key"),
    ("THEME_WIDTH_COLUMN", "w_col"),
    ("THEME_COLUMN_GAP", "gap"),
    ("THEME_WIDTH_HELP", "width"),
    ("THEME_GROUP_SPACING", "space"),
)
FORMATS = {"bash": ".sh", "make": ".mk", "json": ".json"}
# Was Sprache und Katalog der Texte in THEME_NOTICE und THEME_ORIGIN bestimmt.
LOCALE_VARIABLES = ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG", "CLI_THEME_LOCALE_DIR")
# Ältere Cache-Dateien eines Formats räumt das Anlegen einer neuen weg.
CACHE_LIFETIME = 24 * 60 * 60
# Für Make: # beginnt sonst einen Kommentar, ein Zeilenumbruch beendet die Zuweisung.
MAKE_HELPERS = "cli_theme_hash := \\#\ndefine cli_theme_newline\n\n\nendef\n"


def sgr(value: str) -> str:
    """Farbangabe des Themes als Escape-Folge: bold+11 → ESC[1;38;5;11m, dim → ESC[2m."""
    effect, _, number = value.rpartition("+") if "+" in value else ("", "", value)
    if number in ("bold", "dim"):
        effect, number = number, ""
    codes = [{"bold": "1", "dim": "2"}[effect]] if effect else []
    if number:
        codes.append(f"38;5;{int(number)}")
    return f"\x1b[{';'.join(codes)}m" if codes else ""


def theme_values() -> dict[str, str]:
    """THEME_*-Werte des gewählten Themes; scheitert nie an der Konfiguration."""
    # Ohne CLI_THEME scheitert theme_name nie; ein ungültiger CLI_THEME erscheint wörtlich.
    selected = os.environ.get("CLI_THEME", "")
    values = {
        "THEME_NAME": selected or theme_name(),
        "THEME_SOURCE": "",
        "THEME_ORIGIN": _(theme_origin()),
        "THEME_NOTICE": "",
    }
    try:
        values["THEME_SOURCE"] = str(source_path())
        theme = load_theme()
        if not theme.found:
            finding = _(N_("Theme file missing: {path}")).format(path=theme.path)
            values["THEME_NOTICE"] = f"{finding}\nclitheme install"
        elif theme.legacy:
            finding = _(N_("Theme file still in the old folder {folder}"))
            values["THEME_NOTICE"] = f"{finding.format(folder=theme.path.parent)}\nclitheme install"
    except (ThemeError, OSError) as error:
        theme = fallback_theme()
        values["THEME_NOTICE"] = f"{error}\nclitheme show"
    # Eine unbrauchbare gespeicherte Wahl ist die Ursache für alles Weitere; ihr Befund geht vor.
    if (damaged := selection_error()) is not None:
        values["THEME_NOTICE"] = f"{damaged}\nclitheme list"
    for name, role in COLORS:
        values[name] = sgr(theme.colors[role])
    for name, key in INDENTS:
        values[name] = " " * theme.spacing[key]
    for name, key in NUMBERS:
        values[name] = str(theme.spacing[key])
    return values


def bash_text(values: dict[str, str]) -> str:
    """Zuweisungen für eval in Bash; shlex quotet jeden Wert, eval führt so nichts aus."""
    lines = [f"{name}={shlex.quote(value)}" for name, value in values.items()]
    return "# clitheme export --bash\n" + "\n".join(lines) + "\n"


def make_value(value: str) -> str:
    """Wert für eine :=-Zuweisung: $ verdoppelt, # und Zeilenumbruch über Hilfsvariablen;
    $() vorn und hinten hält Leerzeichen am Rand und einen Backslash am Ende."""
    value = value.replace("$", "$$").replace("#", "$(cli_theme_hash)")
    return f"$(){value.replace(chr(10), '$(cli_theme_newline)')}$()"


def make_text(values: dict[str, str]) -> str:
    """.mk-Datei mit den THEME_*-Variablen, zum Einbinden mit -include."""
    lines = [f"{name} := {make_value(value)}" for name, value in values.items()]
    return "# clitheme export --make\n" + MAKE_HELPERS + "\n".join(lines) + "\n"


def json_text(values: dict[str, str]) -> str:
    """Ein JSON-Objekt für andere Sprachen (etwa Deno): Breiten und Abstände als Zahl, alles
    andere als String; json quotet Steuerzeichen, Anführungszeichen und Backslash."""
    numbers = {name for name, _ in NUMBERS}
    data = {name: int(value) if name in numbers else value for name, value in values.items()}
    return json.dumps(data, indent=2) + "\n"


# Deno-Paket @mmit/clitheme (Ordner deno/ im Paket, übernommen aus ProjectTools).
DENO_MODULE = Path(__file__).parent / "deno" / "mod.ts"


def deno_module() -> Path:
    """Pfad von mod.ts des Deno-Pakets in dieser Installation; ThemeError, wenn es fehlt."""
    if not DENO_MODULE.is_file():
        raise ThemeError("deno_missing", N_("Deno package missing: {path}"), path=DENO_MODULE)
    return DENO_MODULE


# Text je Format für die Cache-Datei.
RENDER = {"bash": bash_text, "make": make_text, "json": json_text}


def cache_dir() -> Path:
    """$XDG_CACHE_HOME/clitheme, sonst ~/.cache/clitheme; ein relativer Ort gilt nicht."""
    base = os.environ.get("XDG_CACHE_HOME", "")
    root = Path(base) if os.path.isabs(base) else Path.home() / ".cache"
    return root / THEME_DIR


def _state(path: Path) -> str:
    """Stand von path ohne Link-Folge: Art, Größe, Zeiten und Inode, oder dass es fehlt."""
    try:
        info = os.lstat(path)
    except OSError as error:
        return f"{path}: {error.errno}"
    fields = (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino)
    return f"{path}: {fields}"


def cache_key(form: str) -> str:
    """Hash über alles, was das Ergebnis ändert; die Theme-Datei zählt mit ihrem Stand, der
    neue Ordner auch, damit sein Anlegen den Umzug aus dem alten sichtbar macht, und die
    gespeicherte Wahl, damit clitheme use den nächsten Aufruf neu rechnen lässt."""
    files = f"{_state(config_dir())}\n{_state(selection_path())}"
    try:
        path = source_path()
        files += f"\n{_state(path.parent)}\n{_state(path)}"
    except ThemeError:
        pass
    locale = [f"{name}={os.environ.get(name, '')}" for name in LOCALE_VARIABLES]
    parts = [form, version(PACKAGE), f"CLI_THEME={os.environ.get('CLI_THEME', '')}", files, *locale]
    return hashlib.sha256("\n".join(parts).encode("utf-8", "surrogateescape")).hexdigest()[:24]


def _cached(path: Path) -> bool:
    """Liegt unter path eine fertige Cache-Datei (regulär, kein Link)?"""
    try:
        return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError:
        return False


def _write(path: Path, content: str) -> None:
    """Schreibt content über write_file, nie halb; danach fallen alte Dateien desselben
    Formats weg."""
    directory = path.parent
    _refuse_link(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    write_file(path, content)
    limit = time.time() - CACHE_LIFETIME
    for old in directory.glob(f"*{path.suffix}"):
        if old != path and _cached(old) and old.stat().st_mtime < limit:
            old.unlink(missing_ok=True)


def export(form: str) -> Path:
    """Cache-Datei für form (bash, make oder json); legt sie nur an, wenn sie fehlt."""
    path = cache_dir() / f"{cache_key(form)}{FORMATS[form]}"
    if not _cached(path):
        values = theme_values()
        _write(path, RENDER[form](values))
    return path
