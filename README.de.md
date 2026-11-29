<div align="center">

<img src="https://raw.githubusercontent.com/MikeMitterer/python-clitheme/master/docs/images/logo.svg" alt="CLITheme" width="492">

# CLITheme

**Eine Theme-Datei für Farben und Abstände der Ausgabe von Python, Bash und Make**

[Beispiel](#beispiel) · [Schnellstart](#schnellstart) · [Theme-Datei](#theme-datei) · [Einbinden](#einbinden) · [Entwicklung](https://github.com/MikeMitterer/python-clitheme/blob/master/docs/development.md)

[English](README.md) · Deutsch

</div>

CLITheme hält Farben und Abstände der Kommandozeilen-Ausgabe in einer
kleinen Datei je Theme. Python-Werkzeuge lesen sie über das Paket
`mmit-clitheme`; Bash-Skripte und Makefiles bekommen die aufgelösten Werte
von `clitheme export`, geprüft nach denselben Regeln. Der Befehl
`clitheme` legt die mitgelieferten Themes an, nennt den Ort des gewählten,
zeigt dessen Rollen und Abstände und exportiert sie für Bash und Make.

## Inhalt

- [Beispiel](#beispiel)
- [Funktionen](#funktionen)
- [Schnellstart](#schnellstart)
- [Theme-Datei](#theme-datei)
- [Einbinden](#einbinden)
- [Entwicklung](#entwicklung)
- [Lizenz](#lizenz)

## Beispiel

```python
from cli_theme import Output

with Output() as out:
    out.head("Repository")
    out.row("Branch", "master")
    out.row("Status", "clean")
    out.hint("Nothing to commit.")
```

Im Terminal erscheinen Überschrift, Bezeichnungen und Werte in den Farben
des gewählten Themes, in zwei Spalten ausgerichtet. In Pipes, mit `NO_COLOR`
oder mit `TERM=dumb` erscheint derselbe Text ohne Farben und mit denselben
Abständen. Am Ende des `with`-Blocks schließt eine Leerzeile die Ausgabe ab,
damit der nächste Prompt nicht daran klebt.

[↑ Inhalt](#inhalt)

## Funktionen

- **Theme-Datei:** Farben für zehn Rollen und sieben Abstände als
  `NAME=value`-Zeilen, lesbar für Python, Bash und Make.
- **Neun Themes:** classic, ocean, earth, night, mono, sunset, forest, neon
  und shell; `clitheme use` schaltet zwischen ihnen um, `CLI_THEME`
  übersteuert die Wahl.
- **Geprüftes Lesen:** ungültige oder fehlende Einträge werden mit Datei und
  Zeile gemeldet; ohne Datei gibt es keine Farben und die Abstände von
  classic.
- **rich-Stile:** die Farbe jeder Rolle als [rich](https://github.com/Textualize/rich)-Stil,
  fertig für die eigene Ausgabe.
- **Ausgabehelfer:** `head()`, `row()` und `hint()` brechen lange Zeilen bei
  `WIDTH` oder der Terminalbreite um; `write(..., wrap=False)` hält eine Zeile
  ganz.
- **Hilfe in Theme-Farben:** `ArgumentParser` gestaltet seine Hilfe wie
  `Output`: Überschriften, Optionen und Beschreibungen in Farben und Spalten
  des Themes, dazu eigene Abschnitte wie eine Befehlsliste.
- **Abschließende Leerzeile:** `Output` und `ArgumentParser` beenden Ausgabe,
  Hilfe und Fehlermeldungen mit einer Leerzeile.
- **Export für Bash, Make und andere Sprachen:** `clitheme export` löst das
  Theme in `THEME_*`-Variablen auf (Escape-Folgen, Einrückungen, Breiten), als
  Shell-Zuweisungen, `.mk`-Datei oder JSON, und legt sie im Cache ab.
- **Deno-Paket:** `@mmit/clitheme` kommt mit clitheme und gibt
  Überschriften, Zeilen, Statuszeilen und eine `--help` wie `changelog` aus
  ProjectTools aus; `clitheme export --deno` nennt seine `mod.ts`.
- **Bash-Bibliothek:** `cli.lib.sh` gibt Überschriften, Zeilen, Werte,
  Hinweise und Statuszeilen im Theme aus, mit denselben Funktionen wie in
  BashLib, aber ohne BashLib; `clilib-path` nennt ihren Ordner.
- **Befehl `clitheme`:** `install`, `list`, `use`, `path`, `show` und
  `export`, je nach Locale auf Englisch oder Deutsch.
- **Beschreibung für KI-Agenten:** `clitheme --skill` gibt die Befehle samt
  Wirkung und Anlass als Markdown aus, ohne Farben.

[↑ Inhalt](#inhalt)

## Schnellstart

Voraussetzungen: Python 3.11 oder neuer und [pipx](https://pipx.pypa.io/).

**Installieren** aus PyPI, dann die Theme-Dateien anlegen:

```bash
pipx install mmit-clitheme
clitheme install
clitheme show
```

`install` legt jede fehlende Theme-Datei an und lässt vorhandene unverändert;
eigene Änderungen bleiben also erhalten. **Aktualisieren:** `pipx upgrade
mmit-clitheme`. Wer an CLITheme selbst arbeitet, installiert die Arbeitskopie
wie in der [Entwicklerdoku](https://github.com/MikeMitterer/python-clitheme/blob/master/docs/development.md#einrichten) beschrieben;
Änderungen wirken dann ohne Neuinstallation.

**Ein bestimmtes Release aus Git:** Tags folgen dem Schema
`vX.Y.Z+YYMMDD.HHMM.hash`, und pipx braucht den vollen Tag. Dieser Befehl
zeigt den neuesten; `<release-tag>` durch ihn ersetzen:

```bash
git ls-remote --tags --refs --sort=-v:refname https://github.com/MikeMitterer/python-clitheme.git | head -1
pipx install 'git+https://github.com/MikeMitterer/python-clitheme.git@<release-tag>'
```

Aktualisieren: dasselbe `pipx install` mit `--force` und dem neuen vollen Tag.

**Von 0.5 und früher (`cli-theme`):** Das Paket hieß `mmit-cli-theme`, der
Befehl `cli-theme` und der Ordner `~/.config/cli-theme/`. Das alte Paket
einmal entfernen, dann wie oben installieren:

```bash
pipx uninstall mmit-cli-theme
```

`cli-theme` bleibt als zweiter Name für `clitheme`, bestehende Skripte und
Makefiles laufen also weiter. Solange es `~/.config/clitheme/` nicht gibt,
liest clitheme das Theme aus dem alten Ordner und sagt das in `show` und in
`THEME_NOTICE`; `clitheme install` kopiert die eigenen Dateien in den neuen
Ordner und lässt den alten, wie er ist.

Ein Python-Projekt nimmt das Paket aus PyPI in seine Abhängigkeiten auf.
Ein Paket, das selbst auf PyPI erscheinen soll, darf nur Abhängigkeiten aus
PyPI nennen, keine Git-Adresse:

```toml
dependencies = [
    "mmit-clitheme>=0.9",
]
```

[↑ Inhalt](#inhalt)

## Theme-Datei

**Ort:** `${XDG_CONFIG_HOME:-~/.config}/clitheme/<name>.theme`.
`clitheme path` gibt den Ort des gewählten Themes aus.

**Theme wählen:** `clitheme list` zeigt die Vorlagen und eigenen
Theme-Dateien und markiert das wirksame; `clitheme use NAME` schaltet für
jeden neuen Prozess darauf um, ohne die Shell anzufassen:

```bash
clitheme list
clitheme use ocean
```

`use` speichert den Namen in `${XDG_CONFIG_HOME:-~/.config}/clitheme/selected`
und legt die Datei einer noch fehlenden Vorlage an. Der Name kommt zuerst
aus der Umgebungsvariable `CLI_THEME`, dann aus dieser gespeicherten Wahl,
sonst gilt `classic`. Ist `CLI_THEME` gesetzt, speichert `use` die Wahl
trotzdem und weist darauf hin, dass sie erst nach `unset CLI_THEME` wirkt.
Ein Name darf Buchstaben, Ziffern, `-` und `_` enthalten; ein unbekannter
oder ungültiger Name endet mit einem Fehler, die bisherige Wahl bleibt. Ist
die gespeicherte Wahl beschädigt, melden `show`, `list` und `THEME_NOTICE`
das, und es gilt `classic`.

**Format:** ein `NAME=value` je Zeile, ohne Anführungszeichen und ohne
Leerzeichen um das `=`, damit Make und Bash die Datei direkt einbinden.
Zeilen mit `#` sind Kommentare. Eine Farbe ist eine Nummer von 0 bis 255,
davor optional `bold+` oder `dim+`; `bold` oder `dim` allein sind erlaubt,
leer heißt Terminalfarbe. Die Datei muss alle Einträge außer `W_COL`
enthalten; ohne ihn gilt 12, ältere Theme-Dateien laden also weiter.

| Rolle | Wofür | classic |
|---|---|---|
| `C_HEAD` | Überschriften und Gruppen | `bold+11` |
| `C_KEY` | Bezeichnungen in der linken Spalte: Targets, Optionen, Schlüssel | `33` |
| `C_TEXT` | Beschreibungen in der Hilfe | `10` |
| `C_VAL` | Werte, Befehle, Pfade | `10` |
| `C_HINT` | Hinweise und Nebensächliches | `dim` |
| `C_ACC` | Hervorhebung im Text: Platzhalter, zulässige Werte, Antworten | `14` |
| `C_OK` | Erfolg (✓), angenommen, freigegeben | `10` |
| `C_WARN` | Warnung, Stillstand, veraltet | `208` |
| `C_ERR` | Fehler (✗), abgelehnt, Konflikt | `bold+196` |
| `C_MARK` | Sonderstellung: Server, Herkunft eines Werts | `13` |

| Abstand | Bedeutung | classic |
|---|---|---|
| `I_HEAD` | Einrückung der Gruppenüberschrift | `2` |
| `I_ROW` | Einrückung einer Zeile oder eines Parameters | `7` |
| `I_HINT` | Einrückung von Hinweistext | `7` |
| `W_KEY` | Breite der Bezeichnung; eine längere steht in eigener Zeile | `21` |
| `W_COL` | Rasterschritt: Listen (`rows`) machen die erste Spalte ein Vielfaches davon breit, wenn eine Bezeichnung länger als `W_KEY` ist | `12` |
| `GAP` | Mindestabstand zwischen Bezeichnung und Text | `2` |
| `WIDTH` | Höchste Zeilenbreite im Terminal; `0` = ganze Breite | `120` |
| `SPACE` | Leerzeilen vor einer Gruppe | `1` |

**Ohne gültige Datei:** Fehlt die Datei, hat die Ausgabe keine Farben und
die Abstände von classic. Eine ungültige Datei ist ein Fehler mit Datei,
Zeile und Eintrag; `clitheme show` meldet ihn, die Ausgabehelfer zeigen dann
keine Farben. Theme-Ordner und Datei dürfen keine symbolischen Links sein;
CLITheme liest und schreibt nicht über sie.

[↑ Inhalt](#inhalt)

## Einbinden

**Python:** `Output` schreibt Überschriften, Zeilen und Hinweise wie im
[Beispiel](#beispiel). Für eigene Ausgaben liefert `load_theme()` das Theme
mit Farben und Abständen, `styles()` den rich-Stil je Rolle, und
`rich_style()` wandelt einen einzelnen Wert wie `bold+11` in
`bold color(11)`. Fehler sind `ThemeError` mit stabiler Kennung `code` und
deren `params`; eine Anwendung kann sie so im eigenen Katalog übersetzen.

**Regel für alle Apps: Ausgabe endet mit einer Leerzeile.** `Output.finish()`
oder das Ende eines `with Output() as out:`-Blocks schreibt genau eine
Leerzeile auf jeden Strom, der Ausgabe bekam (stdout, stderr), und nichts,
wenn es keine gab. `ArgumentParser` ersetzt `argparse.ArgumentParser`; seine
Hilfe (`-h`, `--help`, `print_help()`) und Fehlermeldungen enden ebenso,
Unterparser erben ihn. Maschinenausgaben wie ein Pfad oder ein Befehl zum
Kopieren gehen mit `print()` statt über `Output` und bleiben ohne Leerzeile,
so wie `clitheme path`.

**Zeilen zum Kopieren:** Ein Befehl oder Pfad, der Teil der Ausgabe ist und
in den Farben des Themes erscheint, geht über
`out.write(Text(...), wrap=False)`. Die Zeile wird nie umbrochen, auch wenn
sie breiter ist als das Terminal, und lässt sich so in einem Stück kopieren;
mit `NO_COLOR` ist sie reiner Text. Sie zählt als Ausgabe, `finish()` schließt
also wie gewohnt mit der Leerzeile ab. `out.row(label, value, wrap=False)` tut
dasselbe für den Wert einer Zeile.

**Listen:** `out.rows(entries)` schreibt mehrere Zeilen aus Bezeichnung und
Wert, alle Werte in einer Spalte. Es kennt alle Bezeichnungen vorher: Ist
eine länger als `W_KEY`, wird die erste Spalte samt `GAP` das kleinste
Vielfache von `W_COL`, in das sie passt. So bleibt jeder Wert in seiner
Zeile, und Listen fluchten untereinander. Beispiel: `W_KEY` 21, `W_COL` 12
und eine längste Bezeichnung von 31 Zeichen ergeben die Spalte 36. Bleiben
dann innerhalb von `WIDTH` bzw. der Terminalbreite weniger als 20 Zeichen
für den Wert, setzt `rows` wie `row` mit `W_KEY`. Ein einzelnes `row` nutzt
immer `W_KEY`.

```python
from cli_theme import ArgumentParser, Output

parser = ArgumentParser(prog="app")
arguments = parser.parse_args()
with Output() as out:
    out.head("Result")
```

**Hilfe in Theme-Farben:** Die Hilfe von `ArgumentParser` folgt demselben
Aufbau wie `Output`. Gruppenüberschriften wie `options:` erscheinen wie
`head()`, Optionen wie die Bezeichnung von `row()`, und Beschreibungen
beginnen in derselben Spalte wie ein Wert von `row()`. Eine Option zeigt
Kurz- und Langform als `-i | --info`; ohne Kurzform bleibt deren Platz frei,
sodass alle Langformen bündig stehen (`     --restore FILE`). Optionsnamen
stehen in `C_KEY`, eine Metavariable wie `FILE` in `C_ACC`, im selben Aufbau
wie die Hilfe von Bash-Skripten mit BashLib. Eine Bezeichnung länger als
`W_KEY` steht in eigener Zeile. In
Pipes, mit `NO_COLOR` oder `TERM=dumb` bleiben die Spalten, die Farben
entfallen; die argparse-eigenen Farben (Python 3.14) sind aus. `add_rows()`
fügt einen eigenen Abschnitt an, etwa eine Befehlsliste, nach den
Argumentgruppen und vor dem Epilog. Er setzt `HelpFormatter` oder eine
Unterklasse als `formatter_class` voraus; mit jedem anderen Formatter bricht
`add_rows()` mit `TypeError` ab, statt den Abschnitt wegzulassen. Die App
liest das Theme nie selbst; mit
dem einfachen `argparse.ArgumentParser` gibt man
`formatter_class=HelpFormatter` an.

```python
from cli_theme import ArgumentParser

parser = ArgumentParser(prog="app", description="Build and publish.")
parser.add_argument("-o", "--output", metavar="FILE", help="write to FILE")
parser.add_rows("Commands", [("build", "build the package"), ("publish", "upload it")])
arguments = parser.parse_args()
```

```python
from cli_theme import load_theme, styles

theme = load_theme()
indent = " " * theme.spacing["i_row"]
style = styles(theme)["warn"]
```

**Bash und Make:** `clitheme export` liest das gewählte Theme nach denselben
Regeln wie Python und setzt `THEME_COLOR_*` (GROUP, TARGET, DESC, VALUE,
HINT, ACCENT, SUCCESS, WARNING, DANGER, SERVER) als Escape-Folgen,
`THEME_INDENT_*` (GROUP, TARGET, HINT) als Leerzeichen,
`THEME_WIDTH_TARGET`, `THEME_WIDTH_COLUMN` (`W_COL`), `THEME_COLUMN_GAP`,
`THEME_WIDTH_HELP` und
`THEME_GROUP_SPACING` als Zahlen sowie `THEME_NAME`, `THEME_SOURCE`,
`THEME_ORIGIN` und `THEME_NOTICE`. Ohne gültige Datei bleiben die Farben
leer, die Abstände sind die von classic, und `THEME_NOTICE` nennt in zwei
Zeilen Befund und nächsten Schritt; der Exit-Code bleibt 0. Das Ergebnis
liegt im Cache unter `${XDG_CACHE_HOME:-~/.cache}/clitheme/` und entsteht
neu, wenn sich Theme-Datei, `CLI_THEME`, die Wahl von `clitheme use`,
Sprache oder die Version von clitheme ändern; das nächste `eval` oder
`make` zeigt ein neues Theme also sofort. `THEME_ORIGIN` ist `CLI_THEME`,
`clitheme use` oder `default`, auf Deutsch „Standard“.

Bash: `--bash` gibt gequotete Zuweisungen aus; `eval` führt nichts aus der
Theme-Datei aus, auch nicht `$(…)` oder einen Backtick darin.

```bash
eval "$(clitheme export --bash)"
printf '%s%sBuild%s\n' "$THEME_INDENT_GROUP" "$THEME_COLOR_GROUP" $'\e[0m'
```

Make: `--make` gibt nur den Pfad einer `.mk`-Datei im Cache aus. Optional
einbinden, damit das Makefile auch ohne clitheme läuft.

```makefile
-include $(shell clitheme export --make 2>/dev/null)
```

Andere Sprachen: `--json` gibt ein JSON-Objekt mit denselben Namen aus;
Breiten und Abstände sind Zahlen, alles andere Strings. Ein Programm startet
clitheme einmal und behält einen eigenen Ersatz, keine Farben und die
Abstände von classic, für den Fall, dass clitheme fehlt, für `--json` zu
alt ist oder nicht starten darf. In Deno mit `deno run --allow-run=clitheme`:

```typescript
const fallback = { THEME_INDENT_GROUP: "  ", THEME_COLOR_GROUP: "", THEME_WIDTH_TARGET: 21 };
let theme: Record<string, string | number> = fallback;
try {
  const result = await new Deno.Command("clitheme", { args: ["export", "--json"] }).output();
  if (result.success) theme = JSON.parse(new TextDecoder().decode(result.stdout));
} catch {
  // clitheme is missing or may not run (--allow-run=clitheme)
}
console.log(`${theme.THEME_INDENT_GROUP}${theme.THEME_COLOR_GROUP}Build\x1b[0m`);
```

**Deno-Paket `@mmit/clitheme`:** clitheme bringt ein Deno-Paket mit
derselben Ausgabe mit: `Theme.load()` liest das Theme über
`clitheme export --json` und hat `heading`, `row`, `value`, `status`,
`hint` und `help` für eine `--help` im Aufbau von `changelog` aus
ProjectTools. Ohne Terminal, mit `NO_COLOR` oder ohne Theme-Datei kommen
die Zeilen ohne Escape-Folgen und mit denselben Abständen.
`clitheme export --deno` gibt den Pfad von `mod.ts` der installierten
Version aus; eine Import-Map lenkt den Namen als Datei-URL darauf, damit
Zeichen wie `#` oder Leerzeichen im Pfad dazugehören, ohne Netz und ohne
Release:

```sh
deno eval 'import { pathToFileURL } from "node:url";
  const url = pathToFileURL(Deno.args[0]).href;
  console.log(JSON.stringify({ imports: { "@mmit/clitheme": url } }));' \
  "$(clitheme export --deno)" > imports.json
deno run --allow-run=clitheme --import-map=imports.json app.ts
```

```typescript
import { Theme } from "@mmit/clitheme";

const theme = Theme.load();
console.log(theme.help({
  usage: "app [-o OUTPUT] [-h]",
  sections: [{
    title: "Options",
    items: [
      { names: ["-o", "--output"], metavar: "OUTPUT", help: "Output file." },
      { names: ["-h", "--help"], help: "Show this help and exit." },
    ],
  }],
}));
```

**Bash-Bibliothek `cli.lib.sh`:** clitheme bringt die Ausgabe im Theme für
Bash-Skripte mit, mit den Funktionen, die `cli.lib.sh` aus BashLib bekannt
gemacht hat, aber ohne BashLib: `printThemeHeading`,
`printThemeRow`, `printThemeValue`, `printThemeOption`, `printThemeExample`,
`printThemeHint`, `printThemeStatus`, `usageLine` und die Bausteine
`themeStyle`, `themeAccent` und `themeMark`. Text erscheint wörtlich: Pfade
mit Backslashes, `$(…)` und Steuerfolgen in einem Wert stehen so da, wie
sie sind, ohne sie vorher zu schützen. Nur Farbfolgen als Text (`\x1B[…m`,
`\033[…m`, `\e[…m`) wirken, etwa aus `themeAccent` oder einer Palette wie
`${YELLOW}…${NC}`. Echte Steuerzeichen in einem Wert, etwa die Folgen
für Fenstertitel setzen oder Bildschirm löschen, werden durch `�` ersetzt;
Zeilenumbruch und Tabulator bleiben. Python-Bibliothek und Deno-Paket tun
dasselbe. `themeEscape` ist veraltet und gibt seinen Text
unverändert zurück; `showMenu` aus BashLib ist nicht enthalten. Sie braucht
Bash 5. Ohne Terminal, mit `NO_COLOR` oder `TERM=dumb` kommen die
Zeilen ohne Escape-Folgen, ohne clitheme ohne Farben und mit den Abständen
von classic. `clilib-path` gibt den Ordner von `cli.lib.sh` aus, im Klon,
bei installiertem und bei editierbar installiertem clitheme, als reines Bash
ohne Python. Ist `cli.lib.sh` aus BashLib schon geladen, tritt diese zurück;
ein danach geladenes `tools.lib.sh` aus BashLib bringt weiter seine Palette.

```bash
CLI_LIBS="${CLI_LIBS:-$(clilib-path)}"
if [[ "${__CLITHEME_CLI_LIB__:=""}" == "" ]]; then . "${CLI_LIBS}/cli.lib.sh"; fi

printThemeHeading "Options"
printThemeOption -o --output FILE "Output file"
printThemeStatus ✓ "Report written" OK
```

**Hilfe im Makefile:** `make.lib.sh`, neben `cli.lib.sh`, bringt
`showMakeTargets PROJECT FILE…` für `make help` mit, ohne BashLib. Es gibt
einen Kopf mit der Aufrufzeile und dem Projekt aus (etwa Name und
Version), danach die Gruppen (`##@ Group`) und Targets (`target: ## description`, `##R` und
`##D` für Server-Targets) aus den Makefiles; Beschreibungen stehen da, wie
sie sind. Der Kopf ist englisch, bei deutscher Sprache deutsch (`LANGUAGE`,
`LC_ALL`, `LC_MESSAGES`, `LANG`, sonst die Systemsprache); seine Texte
stehen im Array `MAKE_TEXTS`, eine weitere Sprache sind zwei Einträge mehr.
`make info` und `make hints` nutzen
`printThemeHeading` und `printThemeValue`. `BASH_ENV` lädt die Bibliothek in
jede Rezeptzeile:

```makefile
SHELL := bash
export PROJECT_NAME := $(notdir $(CURDIR))
export CLI_LIBS := $(shell clilib-path)
export HELP_FILES = $(value MAKEFILE_LIST)
help info hints: export BASH_ENV := $${CLI_LIBS}/make.lib.sh

help: ## Show this help
	@showMakeTargets "$${PROJECT_NAME}" $${HELP_FILES}
```

**Beispiele:** In [examples](https://github.com/MikeMitterer/python-clitheme/blob/master/examples/README.md) liegt je ein kleiner,
lauffähiger Bericht für Bash, Make, TypeScript (Node.js), Deno und Python
(englisch).

[↑ Inhalt](#inhalt)

## Entwicklung

Einrichten aus dem Checkout, Tests und Übersetzungen beschreibt die
[Entwicklerdoku](https://github.com/MikeMitterer/python-clitheme/blob/master/docs/development.md).

[↑ Inhalt](#inhalt)

## Lizenz

Copyright © 2026 Michael Mitterer. **MangoLila GmbH** ist Anbieterin und
Lizenzgeberin.

CLITheme steht unter der **[EUPL 1.2](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSE)**, nur Version 1.2. Sie
erlaubt private und gewerbliche Nutzung, Änderungen, Weitergabe, Verkauf und
Hosting ohne kostenpflichtige Lizenz.

Wer CLITheme oder eine geänderte Fassung weitergibt oder als Netzwerkdienst
anbietet, muss die Urheber- und Lizenzhinweise erhalten, Änderungen
kennzeichnen und den zugehörigen Quelltext nach den Copyleft-Regeln der
Lizenz bereitstellen.

Die Gewährleistungs- und Haftungsausschlüsse der EUPL-Artikel 7 und 8 gelten
auch gegenüber Verbrauchern, soweit das Gesetz es zulässt. Zwingende Rechte
bleiben unberührt, darunter die Haftung für Vorsatz, grobe Fahrlässigkeit,
Personenschäden und nach dem Produkthaftungsgesetz. Eine zusätzliche Garantie
wird nicht übernommen.

Kontakt: **office@MangoLila.at**.

Details: [LICENSE](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSE) · [Deutscher Lizenztext](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSE.de.txt) ·
[Anbieter- und Verbrauchererklärung](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSING.md)

[↑ Inhalt](#inhalt)
