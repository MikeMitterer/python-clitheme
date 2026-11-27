# Konzept: ein Satz Ausgabefunktionen für Bash-Skripte und Makefiles

Stand: 2026-11-27, CLITheme C-69.

**Bash-Skripte und Makefiles nutzen künftig denselben Satz: `printTheme*`,
`usageLine` und die `theme*`-Bausteine aus `cli.lib.sh` von CLITheme.**
`printMakeHeading` und `printMakeValue` aus BashLib gehen darin auf.

Möglich wird das durch eine kleine Änderung in `cli.lib.sh`: Die Helfer
werten nur noch **Farbfolgen** aus und geben jeden anderen Text wörtlich
aus. Damit entfällt das Escapen von Werten bei den Aufrufern, und alte
Aufrufe mit der BashLib-Palette laufen unverändert weiter. Ein Prototyp
belegt das (siehe [Belege](#belege)).

`showMakeHeader` und `showMakeTargets` bleiben in `make.lib.sh` von BashLib,
weil sie Versionen lesen; diese Entscheidung steht unter Vorbehalt
(siehe [Make-Hilfe](#make-hilfe-bleibt-in-bashlib-unter-vorbehalt)).

## Übersicht

- [Warum es heute zwei Sätze gibt](#warum-es-heute-zwei-sätze-gibt)
- [Entscheidung: nur Farbfolgen auswerten](#entscheidung-nur-farbfolgen-auswerten)
- [Der eine Satz](#der-eine-satz)
- [Alte Aufrufe mit Palette](#alte-aufrufe-mit-palette)
- [Make-Hilfe bleibt in BashLib, unter Vorbehalt](#make-hilfe-bleibt-in-bashlib-unter-vorbehalt)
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
| `showMenu` | Menü mit `echo -e` | entfällt: in keinem der sechs Production-Ordner aufgerufen |
| `printMakeHeading`, `printMakeValue` (BashLib) | wie oben mit `themeEscape` | gehen auf; in BashLib für den Übergang als Weiterleitung |
| `showMakeHeader`, `showMakeTargets` (BashLib) | Kopf und Target-Liste von `make help` | bleiben in BashLib |
| `showProjectVersion`, `showReleaseTags` (BashLib) | Version und Tags | bleiben in BashLib, geben über `printTheme*` aus |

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

## Make-Hilfe bleibt in BashLib, unter Vorbehalt

`showMakeHeader` und `showMakeTargets` sind die einzigen Funktionen, die
wirklich nur Makefiles brauchen. Zwei Wege:

| Weg | Vorteil | Nachteil |
|---|---|---|
| **A** bleiben in `make.lib.sh` von BashLib, das `cli.lib.sh` aus CLITheme einbindet | keine Verschiebung; `{version}`, `{minor}` … kommen weiter aus `version.lib.sh` nebenan; Makefiles ändern nur zwei Funktionsnamen | BashLib bleibt Voraussetzung jedes Makefiles und braucht selbst CLITheme |
| **B** wandern nach CLITheme | Makefiles bräuchten BashLib für `help`, `info`, `hints` nicht mehr | die Versions-Platzhalter brauchen `readProjectVersion` und `semVerNext` aus BashLib; CLITheme müsste Versionslogik nachbauen oder die Werte über einen neuen Befehl holen. Solange `tag-version` BashLib braucht, bleibt BashLib ohnehin |

**Empfehlung: A.** Die Make-Hilfe liest Versionen, und die gehören zu
`version.lib.sh`. B lohnt erst, wenn die Versionierung selbst BashLib
verlässt.

Unter Vorbehalt, weil die Frage, ob Makefiles BashLib überhaupt brauchen
sollen, beim Menschen liegt. Es fehlt die Entscheidung, ob die
Versionsfunktionen in BashLib bleiben.

## Wofür BashLib danach noch gebraucht wird

**CLITheme selbst:** `make.lib.sh` für `help`, `version` und `tags`
(`showMakeHeader`, `showMakeTargets`, `showProjectVersion`,
`showReleaseTags`) und die `tag-*`-Targets über `tag-version` aus
ProjectTools. Für `info`, `hints` und Statuszeilen nicht mehr.

**Nutzerprojekte:** die feste Palette (`colors.lib.sh`) und alles, was nicht
Ausgabe im Theme ist: `tools.lib.sh`, `apps.lib.sh`, `logging.lib.sh`,
`docker.lib.sh`, `build.lib.sh`, `version.lib.sh`, `python.lib.sh`,
`make.lib.sh`.

**Umgekehrt braucht BashLib CLITheme:** `tools.lib.sh`, `apps.lib.sh` und
`make.lib.sh` binden `cli.lib.sh` ein, damit die rund 230 `usageLine`-Aufrufe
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

1. **CLITheme:** `cli.lib.sh` wertet nur Farbfolgen aus, `themeEscape` ohne
   Wirkung, `showMenu` entfällt; Tests für wörtliche Werte und fremde
   Steuerfolgen; README und Sicherheitsprofil. Danach ein Release, weil die
   Verbraucher es brauchen.
2. **BashLib (T-96):** eigene `cli.lib.sh` entfernen und die aus CLITheme
   einbinden; `colors.lib.sh` in `tools.lib.sh` und `apps.lib.sh` selbst
   laden; `printMakeHeading` und `printMakeValue` als Weiterleitung; die
   Meldung ohne CLITheme; Mindestversion von CLITheme. Die im Ticket offene
   Frage ist hier beantwortet: CLITheme wird Voraussetzung, ohne
   Rückfallebene.
3. **makefile-conventions (Skills-Repo, ohne Board):** `info` und `hints` mit
   `printThemeHeading` und `printThemeValue`; `CLITHEME_TAG` als Pflicht in
   `.dev-tools.conf.sh` samt Mindestversion; `clilib-path` neben
   `bashlib-path`. Ebenso die Vorlagen `docker-build-script` und
   `versioning.mk`.
4. **Nutzerprojekte**, in beliebiger Reihenfolge nach 2: ProjectTools T-108,
   agent-lessons T-778, StockPortfolio T-154, StockInfo T-157, BashTools T-3,
   TSTools T-7, DevTools T-73, Darwin+Finanzen T-110. Die Tickets gelten
   weiter. Dazu kommt je Projekt: `printMake*` durch `printTheme*` ersetzen,
   eigene `themeEscape`-Aufrufe streichen, `CLITHEME_TAG` eintragen. Eine
   eigene `$(STATUS)`-Zeile bindet `cli.lib.sh` über `clilib-path` ein.

Schritt 4 braucht keine zweite Umstellung: Nach Schritt 1 und 2 laufen alle
Projekte unverändert weiter, weil Namen und Ausgabe gleich bleiben.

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
| Theme-Export einmal je make-Lauf gegen clitheme je Zeile | `make help` 482 gegen 690 ms, `make info` 1533 gegen 2160 ms; der Export über `CLITHEME_EXPORT` und seine Prüfung bleiben |

[↑ Übersicht](#übersicht)
