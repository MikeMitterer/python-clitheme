# Konzept: ein Satz Ausgabefunktionen für Bash-Skripte und Makefiles

Stand: 2026-11-27, CLITheme C-69; nachgezogen mit T-76.

**Bash-Skripte und Makefiles nutzen künftig denselben Satz: `printTheme*`,
`usageLine` und die `theme*`-Bausteine aus `cli.lib.sh` von CLITheme.**
`printMakeHeading` und `printMakeValue` aus BashLib gehen darin auf, und
`make.lib.sh` von BashLib entfällt ganz.

Möglich wird das durch eine kleine Änderung in `cli.lib.sh`: Die Helfer
werten nur noch **Farbfolgen** aus und geben jeden anderen Text wörtlich
aus. Damit entfällt das Escapen von Werten bei den Aufrufern, und alte
Aufrufe mit der BashLib-Palette laufen unverändert weiter. Ein Prototyp
belegt das (siehe [Belege](#belege)).

`showMakeTargets` wandert ebenfalls nach CLITheme und braucht dort keine
BashLib; `showMakeHeader` geht darin auf. Die Hilfe zeigt im Kopf Projektname
und aktuelle Version, Platzhalter in Beschreibungen gibt es nicht mehr
(siehe [Make-Hilfe](#make-hilfe-wandert-nach-clitheme-ohne-bashlib)).

## Übersicht

- [Warum es heute zwei Sätze gibt](#warum-es-heute-zwei-sätze-gibt)
- [Entscheidung: nur Farbfolgen auswerten](#entscheidung-nur-farbfolgen-auswerten)
- [Der eine Satz](#der-eine-satz)
- [Alte Aufrufe mit Palette](#alte-aufrufe-mit-palette)
- [Make-Hilfe wandert nach CLITheme, ohne BashLib](#make-hilfe-wandert-nach-clitheme-ohne-bashlib)
- [Was im Makefile steht](#was-im-makefile-steht)
- [Wofür BashLib danach noch gebraucht wird](#wofür-bashlib-danach-noch-gebraucht-wird)
- [Folgetickets und Reihenfolge](#folgetickets-und-reihenfolge)
- [Belege](#belege)

## Warum es heute zwei Sätze gibt

`printMakeHeading` und `printMakeValue` sind keine eigene Ausgabe. Sie rufen
`printThemeHeading` und `printThemeValue` auf und schicken ihre Argumente
vorher durch `themeEscape`.

Der Grund liegt in `themeStyle`: Es gibt den ganzen Text mit `printf %b`
aus, damit Farben wirken, die als Escape-Text (`\x1B[…m`) im Text stehen,
etwa aus `themeAccent` oder aus der Palette von BashLib. `%b` wertet aber
**jeden** Backslash aus. Ein Pfad wie `C:\new\table` erscheint dann mit
Zeilenumbruch und Tabulator.

Wer einen Wert von außen ausgibt, muss ihn deshalb vorher mit `themeEscape`
schützen. Für Makefiles steckt das in `printMake*`; in Bash-Skripten macht
es jeder Aufrufer von Hand (ProjectTools 65-mal). Ein vergessenes
`themeEscape` fällt erst auf, wenn ein Wert einen Backslash enthält.

## Entscheidung: nur Farbfolgen auswerten

**Die Helfer setzen nur Farbfolgen um, die als Escape-Text dastehen
(`\x1B[…m`, `\033[…m`, `\e[…m`); alles andere erscheint wörtlich.**

| Punkt | Festlegung |
|---|---|
| Werte von außen | erscheinen wörtlich, ohne `themeEscape`; auch `$(…)`, Backticks und Backslashes |
| Farbe im Text | bleibt Escape-Text wie heute: `themeAccent`, `themeMark`, `themeInline`, `THEME_COLOR_*` und die Palette von BashLib ändern sich nicht |
| `themeEscape` | bleibt als Funktion, gibt den Text aber unverändert zurück; bestehende Aufrufe laufen weiter und können nach und nach entfallen |
| Ohne Terminal, mit `NO_COLOR`, mit `TERM=dumb` | wie heute: Farbfolgen werden entfernt, als Escape-Text wie als Bytes; Abstände bleiben |
| Andere Steuerfolgen im Text (Fenstertitel, Bildschirm löschen) | werden nicht mehr umgesetzt, sie stehen wörtlich da |

Verworfen ist der Weg „Farbe als echte Escape-Bytes“: `themeAccent` und die
`THEME_COLOR_*`-Werte müssten ihre Form ändern, und jedes Skript, das sie
mit `echo -e` oder in `usageLine` mit der Palette mischt, wäre betroffen.
Der gewählte Weg erreicht dasselbe ohne Änderung bei den Aufrufern.

Bekannte Grenze: Enthält ein Wert von außen selbst eine Farbfolge als Text,
wird sie am Terminal umgesetzt. Das färbt nur; mehr als eine Farbfolge
(`[0-9;]*m`) lässt die Auswertung nicht durch. Heute lässt `%b` jede
Steuerfolge durch.

Echte Steuerzeichen in einem Wert (Bytes statt Escape-Text) ersetzt seit
T-73 `themeGuard` durch `�`, mit derselben Regel in Python und Deno; siehe
Sicherheitsprofil, Abschnitt „Ausführung“.

## Der eine Satz

Alle Funktionen kommen aus `src/cli_theme/bash/cli.lib.sh`. Namen, Argumente
und Ausgabe bleiben, wie sie sind.

| Funktion | Zweck | Künftig |
|---|---|---|
| `printThemeHeading TEXT` | Überschrift mit Abstand davor | bleibt; ersetzt `printMakeHeading` |
| `printThemeValue NAME WERT` | Zeile Bezeichnung · Wert | bleibt; ersetzt `printMakeValue` |
| `printThemeRow LABEL TEXT [EXTRA]` | Zeile Beschriftung · Beschreibung | bleibt |
| `printThemeOption`, `printThemeExample` | Optionen und Beispiele der Hilfe | bleiben |
| `printThemeHint TEXT` | Hinweiszeile | bleibt |
| `printThemeStatus SYMBOL TEXT ROLLE` | Statuszeile | bleibt |
| `usageLine` | zweispaltige Hilfezeile der alten Skripte | bleibt, auch mit Palette im Text |
| `themeStyle`, `themeAccent`, `themeMark`, `themeInline` | Bausteine für Farbe im Text | bleiben |
| `themeEscape` | Backslashes schützen | bleibt ohne Wirkung, gilt als veraltet |
| `showMenu` | Menü mit `echo -e` | entfällt: in keinem Production-Ordner aufgerufen |
| `printMakeHeading`, `printMakeValue` (BashLib) | wie oben mit `themeEscape` | gehen auf; entfallen in BashLib mit `make.lib.sh` (bashlib:T-97) |
| `showMakeTargets` (BashLib) | Target-Liste von `make help` | wandert nach CLITheme in eine eigene `make.lib.sh`, ohne BashLib; Aufruf `showMakeTargets PROJEKT DATEI…`, ohne Platzhalter, Kopf je Sprache aus `MAKE_TEXTS` |
| `showMakeHeader` (BashLib) | Kopf von `make help` | geht auf im ersten Parameter von `showMakeTargets`; entfällt in BashLib mit `make.lib.sh` (bashlib:T-97) |
| `showProjectVersion`, `showReleaseTags` (BashLib) | Version und Tags | bleiben in BashLib, aber nicht in `make.lib.sh`: den Ort entscheidet bashlib:T-97; Ausgabe über `printTheme*` |
| `requireMakeSetup`, `installEditablePackage`, `uninstallPackage`, `installCliThemes` (BashLib) | Make-Werkzeuge ohne Ausgabe im Theme | neuer Ort oder Wegfall je Funktion: entscheidet bashlib:T-97 |

Mit `printMake*` entfällt deren Prüfung der Argumente (Exit 2 ohne Text).
Die `printTheme*`-Helfer geben eine leere Zeile aus; das ist hingenommen.

Ein Makefile schreibt dann in `info` und `hints` dieselben Namen wie ein
Skript:

```makefile
info: require-bash-libs
	@printThemeHeading "Umgebung"
	@printThemeValue   WORKSPACE "$${WORKSPACE}"
```

## Alte Aufrufe mit Palette

**Aufrufe wie `usageLine "-p" "Push zu ${YELLOW}${IMAGE}${NC}"` laufen ohne
Änderung weiter.** Die Palette liefert Farbfolgen als Escape-Text, und genau
die wertet die neue Fassung aus.

Geprüft an echten Zeilen aus `docker/build.sh` von StockInfo (Zeilen 579–585)
und `genCerts.sh` von BashTools (Zeile 984): Ausgabe in der Pipe und am
Terminal Byte für Byte wie heute.

Auf andere Backslash-Folgen (`\n`, `\t`) in den Texten verlässt sich kein
Aufrufer: Die Suche über alle `usageLine`-, `printTheme*`-, `themeStyle`-
und `printMake*`-Aufrufe der Production-Ordner fand keinen.

Eine Umstellung der alten Skripte von der Palette auf `themeAccent` ist
damit keine Voraussetzung. Sie bleibt Sache der Projekte.

## Make-Hilfe wandert nach CLITheme, ohne BashLib

Entscheidung des Menschen vom 2026-11-27: `showMakeHeader` und
`showMakeTargets` kommen nach CLITheme, und das ausgelieferte clitheme
braucht dafür keine BashLib, auch nicht mittelbar über die Versionsabfrage.
Dass das Entwickler-Makefile eines Projekts BashLib braucht, ist in Ordnung.

**Nötig bleibt nur `showMakeTargets`.** Etwas muss die `##`-Kommentare der
Makefiles lesen und als Zeilen ausgeben.

`showMakeHeader` ist keine eigene Aufgabe und geht in `showMakeTargets`
auf.

**Der Kopf zeigt den Aufruf und das Projekt mit Version, wie bisher bei
agent-lessons** (Mike, 2026-11-27, T-79: „Die "Usage" sollt doch bei help
angezeigt werden. … Farblich wie aktuell unter AgentLesson "make" +
Versionsanzeige“). Das nimmt die frühere Entscheidung vom selben Tag zurück,
Satz und Spracherkennung zu streichen:

```text

Please use `make <target>' where <target> is one of

Project: AgentLessons 1.2.3
```

`target` und das Projekt stehen in der Gruppenfarbe, der übrige Text ohne
Farbe.

**Sprache: Englisch als Standard, Deutsch als zweite Sprache, weitere
leicht einzufügen** (Mike, 2026-11-27: „Default-Sprache Englisch aber dann
auch die deutsche Variante. Bei die Sprachabhängigen Teile so dass einfach
weitere Sprachen eingefügt werden können“). Die Texte stehen im Array
`MAKE_TEXTS` mit Schlüsseln wie `de.usage` und `de.project`; eine weitere
Sprache sind zwei Einträge. `makeLanguage` erkennt die Sprache wie gettext
(`LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG`, sonst die Systemsprache unter
macOS) und nimmt Englisch, wenn es für die Sprache keine Texte gibt.

**Die Version steht im Projekt, Platzhalter entfallen**
(Mike, 2026-11-27: „Die Hilfe kann auf {major}, {minor} und {patch}
verzichten. Hilfe soll die aktuelle Version anzeigen und fertig“). Die Lib
liest keine Version und ersetzt nichts; den Kopf setzt das Makefile mit
`readProjectVersion` aus BashLib zusammen, das es schon gibt.

**Der Aufruf hat nur Positionsparameter** (Entscheidung des Menschen vom
2026-11-27), wie die übrigen Ausgabefunktionen:

| Parameter | Bedeutung |
|---|---|
| `$1` PROJEKT | Projekt im Kopf, etwa Name und Version; leer: kein Kopf |
| `$2…` DATEI | Makefiles in der Reihenfolge der Ausgabe |

| Punkt | Festlegung |
|---|---|
| Ort | eigene `make.lib.sh` neben `cli.lib.sh` in CLITheme; sie bindet nur `cli.lib.sh` ein |
| Beschreibungen | erscheinen wörtlich, auch `{version}` oder `{name}`; nichts wird ersetzt |
| Ohne Versionsdatei | `readProjectVersion` liefert nichts, im Kopf steht dann nur der Name |
| `showProjectVersion`, `showReleaseTags` | bleiben in BashLib, weil sie Version und Git-Tags lesen; ihr Ort außerhalb von `make.lib.sh` ist Sache von bashlib:T-97 |

Ein Projekt, das im Kopf keine Version zeigt, braucht für `help`, `info`
und `hints` gar keine BashLib.

## Was im Makefile steht

**Die Makefiles bleiben bei der Makefile-Konvention: je Aufgabe eine
einfache Zeile, keine mehrzeiligen Konstrukte, keine Makrofunktionen**
(Vorgabe des Menschen vom 2026-11-27). Was mehr braucht, gehört in die Lib
oder in einen Befehl.

Für die Ausgabe braucht ein Makefile danach diese Zeilen; der Block für
`CLI_LIBS` hat dieselbe Form wie der für `BASH_LIBS` im Standard-Header:

```makefile
ifndef CLI_LIBS
CLI_LIBS = $(shell $(WORKSPACE_SQ)/.tools/bin/clilib-path 2>/dev/null)
endif
export CLI_LIBS

export CLITHEME_EXPORT := $(shell clitheme export --bash 2>/dev/null)
help info hints: export BASH_ENV := $${CLI_LIBS}/make.lib.sh

help: require-bash-libs
	@showMakeTargets "$${PROJECT_NAME} $$(source "$${BASH_LIBS}/version.lib.sh" && readProjectVersion)" $${HELP_FILES}

info: require-bash-libs
	@printThemeValue WORKSPACE "$${WORKSPACE}"
```

Die Zeile mit `CLITHEME_EXPORT` ersetzt das heutige Makro
`clitheme_export = $(eval …)` (in vier Makefiles: BashLib, CLITheme,
DevTools, StockInfo). Sie holt das Theme einmal je make-Lauf, auch für
Targets ohne Ausgabe im Theme. Gemessen an diesem Makefile: `make help` und
`make info` gleich schnell oder schneller (433 gegen 498 ms, 1431 gegen
1516 ms), andere Targets rund 65 ms langsamer (305 gegen 240 ms).

Das Makro `STATUS` für Statuszeilen (heute vier Zeilen mit Rückfallebene)
wird zu einer Zeile, sobald `CLI_LIBS` gesetzt ist; die Rückfallebene ohne
clitheme übernimmt die Lib. Das gehört in das Ticket des jeweiligen
Makefiles.

## Wofür BashLib danach noch gebraucht wird

**Das ausgelieferte clitheme:** gar nicht. Python-Bibliothek, Befehl,
Deno-Paket, `cli.lib.sh` und die neue `make.lib.sh` laufen ohne BashLib.

**Das Entwickler-Makefile von CLITheme:** für die Version im Kopf von
`make help`, für `version` und `tags` (`showProjectVersion`,
`showReleaseTags`) und für die `tag-*`-Targets über `tag-version` aus
ProjectTools. Für `info`, `hints` und Statuszeilen nicht mehr.

**Nutzerprojekte:** die feste Palette (`colors.lib.sh`) und alles, was nicht
Ausgabe im Theme ist: `tools.lib.sh`, `apps.lib.sh`, `logging.lib.sh`,
`docker.lib.sh`, `build.lib.sh`, `version.lib.sh`, `python.lib.sh`.
`make.lib.sh` gehört nicht mehr dazu.

**Umgekehrt braucht BashLib CLITheme:** `tools.lib.sh` und `apps.lib.sh`
binden `cli.lib.sh` ein, damit die rund 230 `usageLine`-Aufrufe
über `tools.lib.sh` weiterlaufen. Gefunden wird sie über ein gesetztes
`CLI_LIBS`, sonst über `clilib-path` (zehn Aufrufe: 0,1 s). Fehlt beides,
bricht das Einbinden mit einer einzigen, gemeinsamen Meldung samt
Installationsbefehl ab. Eine farblose Rückfallebene in BashLib wäre wieder
eine zweite Fassung der Funktionen.

Folge für die Projekte: CLITheme muss in `.tools/` liegen. Heute nennen nur
BashLib, TSTools und StockInfo einen `CLITHEME_TAG` in ihrer
`.dev-tools.conf.sh`; die übrigen brauchen ihn mit der Umstellung. Skripte
außerhalb eines Projekts (BashTools) brauchen ein installiertes clitheme im
`PATH`.

## Folgetickets und Reihenfolge

**`make.lib.sh` von BashLib entfällt ganz** (Entscheidung des Menschen vom
2026-11-27, Ziel: vollständige Migration aller Projekte). Es gibt deshalb
keine dauerhaften Weiterleitungen in BashLib.

1. **CLITheme, erledigt bis auf das Release:** `cli.lib.sh` wörtlich und nur
   mit Farbfolgen (T-70), `make.lib.sh` mit `showMakeTargets` (T-72),
   Steuerzeichen in Werten ersetzt (T-73). Danach ein Release, weil die
   Verbraucher es brauchen.
2. **BashLib T-96:** eigene `cli.lib.sh` entfernen und die aus CLITheme
   einbinden; `colors.lib.sh` in `tools.lib.sh` und `apps.lib.sh` selbst
   laden; die Meldung ohne CLITheme; Mindestversion von CLITheme. CLITheme
   wird Voraussetzung, ohne Rückfallebene. `make.lib.sh` bleibt bis T-97
   lauffähig.
3. **BashLib T-97:** `make.lib.sh` auflösen: neuer Ort für
   `showProjectVersion`, `showReleaseTags` und die vier Make-Werkzeuge, das
   eigene Makefile auf die Libs von CLITheme. Ein eigener Befehl für
   Versionswerte entfällt: Die Hilfe zeigt nur die aktuelle Version
   (`readProjectVersion`).
4. **makefile-conventions (Skills-Repo, ohne Board):** Zielbild und neue
   Aufrufe stehen seit dem 2026-11-27 dort unter „Umstellung auf CLITheme“;
   Rezepte und die Vorlage `versioning.mk` werden nach dem Release und
   bashlib:T-97 umgeschrieben.
5. **Projekte**, in beliebiger Reihenfolge nach 3, je Projekt zwei Tickets,
   die sich in einer Runde liefern lassen:

   | Projekt | `cli.lib.sh` ablösen | `make.lib.sh` aus dem Makefile |
   |---|---|---|
   | ProjectTools | T-108 | T-109 |
   | agent-lessons | T-778 | T-779 |
   | StockPortfolio | T-154 | T-155 |
   | StockInfo | T-157 | T-158 |
   | TSTools | T-7 | T-8 |
   | DevTools | T-73 | T-74 |
   | Darwin+Finanzen | T-110 | T-111 |
   | BashTools | T-3 | – (nutzt `make.lib.sh` nicht) |
   | CLITheme | – (T-68 erledigt) | T-74 |

   Je Projekt: `BASH_ENV` für `help`, `info` und `hints` auf die
   `make.lib.sh` von CLITheme, in `help` eine Zeile
   `showMakeTargets PROJEKT DATEI…` mit Name und Version; Platzhalter
   `{version}`, `{major}`, `{minor}`, `{patch}` aus den Beschreibungen
   streichen; `printMake*` durch `printTheme*`
   ersetzen, eigene `themeEscape`-Aufrufe streichen, `CLITHEME_TAG`
   eintragen.
6. **Daneben in CLITheme:** Beispiele für Bash und Makefile mit den eigenen
   Libs (T-75); in agent-lessons der Schutz vor Steuerzeichen in der eigenen
   Ausgabe (T-780).

Die Tickets für `cli.lib.sh` sind am 2026-11-27 im Auftrag des Menschen um
Startbedingung, Verweis auf dieses Konzept und Zusatzschritte ergänzt. Ein
Projekt stellt nur einmal um: Nach Schritt 1 und 2 laufen alle Projekte
unverändert weiter, weil Namen und Ausgabe der Funktionen gleich bleiben.

## Belege

Gemessen am 2026-11-27 mit einem Prototyp von `cli.lib.sh` außerhalb des
Repositorys (nur Farbfolgen auswerten, `themeEscape` ohne Wirkung).

| Prüfung | Ergebnis |
|---|---|
| `tests/test_cli_lib.py` gegen den Prototyp | 7 bestanden, ohne Änderung an den Tests |
| Sechs echte Hilfezeilen (StockInfo, BashTools, ProjectTools) mit Palette und `themeAccent`, Pipe und Terminal | Byte für Byte wie heute |
| `make help`, `make info`, `make hints` dieses Projekts über `make.lib.sh` mit dem Prototyp, am Terminal | wie heute; in `make info` weicht nur der angezeigte Pfad von `BASH_LIBS` ab |
| `printThemeValue Pfad 'C:\new\table $(touch x) \x07'` ohne `themeEscape` | heute: Zeilenumbruch, Tabulator und Klingelzeichen in der Ausgabe; Prototyp: der Text wörtlich; nichts ausgeführt |
| Text mit Fenstertitel- und Bildschirm-löschen-Folge am Terminal | heute als Steuerfolge umgesetzt; Prototyp: wörtlich |
| Suche nach `\n`, `\t` und anderen Backslash-Folgen in Aufrufen der Helfer | kein Aufrufer |
| Prototyp der `make.lib.sh` ohne BashLib mit übergebenen Versionswerten: Kopf (noch in der heutigen Form) und Targets dieses Makefiles, Pipe und Terminal | Byte für Byte wie heute über BashLib; ohne Versionsdatei dieselben Ersatztexte; keine BashLib-Funktion geladen; die Versionswerte zu holen kostet 0,04 s |
| Eine Zeile `export CLITHEME_EXPORT := $(shell …)` statt des Makros mit `$(eval …)` | Ausgabe von `make help` und `make info` gleich; Laufzeiten siehe [Was im Makefile steht](#was-im-makefile-steht) |
| Theme-Export einmal je make-Lauf gegen clitheme je Zeile | `make help` 482 gegen 690 ms, `make info` 1533 gegen 2160 ms; der Export über `CLITHEME_EXPORT` und seine Prüfung bleiben |

[↑ Übersicht](#übersicht)
