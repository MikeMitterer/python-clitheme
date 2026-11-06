"""Hilfe und Hinweiszeilen für Makefiles: Einträge lesen, Platzhalter füllen, ausgeben.

make-help liest aus den Makefiles `##@ Gruppe` und `target: … ## Beschreibung`, wie es die
grep/awk-Zeile der Makefiles bisher tat; rows liest `## Titel` und `Beschriftung<TAB>Wert`
von stdin. Ausgegeben wird über Output, also in denselben Spalten wie jede Hilfe im Theme.
"""

import re
from collections.abc import Iterable
from pathlib import Path

from rich.text import Text

from cli_theme.output import Output

GROUP = re.compile(r"##@\s*(.*?)\s*")
# Wie bisher grep '^[a-zA-Z0-9_-]+:.*?## '; eine Zuweisung NAME:= zählt nicht.
TARGET = re.compile(r"([A-Za-z0-9_-]+):(?!=).*?## (.*?)\s*")
PLACEHOLDER = re.compile(r"\{([A-Za-z0-9_]+)\}")
# Endet eine Beschreibung so, steht dafür die Markierung MAINTAINER in der Rolle mark.
MAINTAINER_SUFFIX = " — Maintainer"
MAINTAINER = "[Maintainer]"
TITLE = "## "
SEPARATOR = "\t"


def help_entries(text: str) -> list[tuple[str, str]]:
    """Gruppen und Targets in der Reihenfolge der Datei: ("", Gruppe) oder (Target,
    Beschreibung)."""
    entries = []
    for line in text.splitlines():
        if group := GROUP.fullmatch(line):
            entries.append(("", group[1]))
        elif target := TARGET.fullmatch(line):
            entries.append((target[1], target[2]))
    return entries


def fill(text: str, values: dict[str, str]) -> str:
    """Ersetzt {name} durch values[name]; unbekannte Platzhalter bleiben, wie sie sind."""
    return PLACEHOLDER.sub(lambda match: values.get(match[1], match[0]), text)


def write_help(out: Output, files: Iterable[Path], values: dict[str, str]) -> None:
    """Hilfe aus den Makefiles files: Gruppen als Überschrift, Targets in der Rolle key, die
    Beschreibung in der Rolle text."""
    for path in files:
        for target, description in help_entries(path.read_text(encoding="utf-8", errors="replace")):
            if not target:
                out.head(description)
                continue
            maintainer = description.endswith(MAINTAINER_SUFFIX)
            description = description.removesuffix(MAINTAINER_SUFFIX)
            text = Text(fill(description, values), style=out.styles["text"])
            if maintainer:
                text += Text(" ") + Text(MAINTAINER, style=out.styles["mark"])
            out.row(Text(target, style=out.styles["key"]), text)


def write_rows(out: Output, lines: Iterable[str]) -> None:
    """`## Titel` als Überschrift, `Beschriftung<TAB>Wert` als Zeile mit dem Wert in der Rolle
    val, nie umbrochen; eine Zeile ohne TAB ist eine Beschriftung ohne Wert, leere zählen
    nicht."""
    for line in lines:
        line = line.rstrip("\r\n")
        if line.startswith(TITLE):
            out.head(line.removeprefix(TITLE).strip())
        elif line.strip():
            label, _, value = line.partition(SEPARATOR)
            out.row(label.strip(), Text(value.strip(), style=out.styles["val"]), wrap=False)
