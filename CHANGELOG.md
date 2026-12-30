# Changelog

Generated from release tags and Conventional Commits.

## v0.15.2+261230.1053.acb26 — 2026-12-30

Lizenz ab dieser Version Apache 2.0 statt EUPL 1.2, LICENSING.md nach der gemeinsamen Vorlage

### Documentation

- Lizenzwechsel von EUPL 1.2 auf Apache 2.0 (T-87) (`d503425`)
- LICENSING.md nach der gemeinsamen Vorlage für Apache-Projekte (T-88) (`6c8ccc6`)

## v0.15.1+261129.1206.23f40 — 2026-11-29

README: Logo im Kopf, Abschnitt zu 0.5 und früher entfernt, ein Gedanke je Absatz mit Zwischenüberschriften unter Einbinden

### Documentation

- Abschnitt zum Umstieg von 0.5 und früher entfernt (T-84) (`c2f80ec`)
- Logo für CLITheme im Kopf beider READMEs (T-85) (`b40d18f`)
- ein Gedanke je Absatz, Zwischenüberschriften unter Einbinden (T-86) (`d066388`)

## v0.15.0+261128.1402.bf757 — 2026-11-28

Beispiele nach pipx install lauffähig, Make-Beispiel mit info, hints und Server-Targets, make install ohne pipx-Meldungen, Targets version und tags entfernt

### Fixes

- report.py über das Python von pipx, Makefile mit info, hints und Server-Targets (T-80) (`1aca5f6`)
- install und uninstall zeigen Meldungen von pipx nur im Fehlerfall (T-82) (`8e02a4d`)

### Other changes

- Targets version und tags entfernt, keine make.lib.sh aus BashLib mehr (T-81) (`7638661`)

## v0.14.0+261127.2030.9d8f4 — 2026-11-27

Bash-Libs cli.lib.sh und make.lib.sh mit clilib-path, Deno-Paket, Steuerzeichen in Ausgaben entschärft

### Breaking changes

- cli.lib.sh gibt Werte wörtlich aus, nur Farbfolgen wirken (T-70) (`a2242d8`)
- showMakeTargets KOPF DATEI…, ohne Platzhalter (T-77) (`036d726`)

### Features

- Paket @mmit/clitheme aus ProjectTools übernommen (T-66) (`790f1e3`)
- Hilfe wie changelog im Deno-Paket, clitheme export --deno (T-66) (`b7d11f1`)
- cli.lib.sh aus BashLib übernehmen, ohne BashLib, mit clilib-path (T-67) (`d529a75`)
- make.lib.sh mit showMakeTargets ohne BashLib (T-72) (`bee473f`)
- make.lib.sh ausliefern, prüfen und beschreiben (T-72) (`adf86e4`)
- make help mit Aufruf und „Project: Name Version“, englisch und deutsch (T-79) (`de6a8f1`)

### Fixes

- Hilfe bei WIDTH=0 wie changelog, Import-Map mit Datei-URL (T-66, R1-F1, R1-F2) (`2a4c863`)
- tote .venv erkennen und neu bauen, Interpreter über findPythonFor (T-65) (`d2f084f`)
- Steuerzeichen in ausgegebenen Werten ersetzen, in Bash, Python und Deno (T-73) (`847d17c`)
- Schutz auch für Unterklassen von Output, Breiten im Deno-Paket geprüft (T-73, R1-F1, R1-F2) (`c0203f4`)
- Leerzeile nach dem Kopf von showMakeTargets, wenn Targets ohne Gruppe folgen (T-77) (`bd52122`)
- Hinweis zu clitheme nicht vor jeder Rezeptzeile (T-78) (`b024e88`)

### Other changes

- tote .venv nach makefile-conventions statt BashLib vor setup (T-65) (`e14ed33`)
- Statuszeilen über die eigene cli.lib.sh statt BashLib (T-68) (`478c964`)
- help, info und hints über die eigenen Libs, Kopf mit Name und Version (T-74) (`086eb87`)

### Documentation

- @mmit/clitheme als bekannter Name der Skill-Ausgabe (T-66) (`e4c9375`)
- Deno-Paket unter Ausführung im Sicherheitsprofil (T-66) (`f1f8c01`)
- Entfernen einer toten .venv im Sicherheitsprofil (T-65) (`660e175`)
- ein Satz Ausgabefunktionen für Bash-Skripte und Makefiles (C-69) (`7f00054`)
- Suchumfang für showMenu richtig benennen (C-69, R1-F2) (`b7c949d`)
- Make-Hilfe nach CLITheme ohne BashLib, showMakeHeader geht in showMakeTargets auf (C-69) (`59197b1`)
- Makefile-Zeilen nach makefile-conventions, Export ohne Makro (C-69) (`91e2c4f`)
- Kopfsatz und Spracherkennung der Make-Hilfe entfallen (C-69) (`0c0eee8`)
- showMakeTargets mit Positionsparametern, Kopf nur der Name (C-69) (`7adf110`)
- Ablöse-Tickets ergänzt vermerkt (C-69, R1-F1) (`1e8fcb3`)
- make.lib.sh von BashLib entfällt ganz, Tickets der Migration (T-76) (`a1e1666`)
- Makefile-Beispiel im README läuft wörtlich (SHELL, PROJECT\_NAME) (T-77, R1-F1) (`e13d5a4`)
- Bash- und Makefile-Beispiel über cli.lib.sh und make.lib.sh (T-75) (`9d16d75`)
- doppelten Absatz zu TypeScript und Deno entfernt (T-75, R1-F1) (`2c70745`)

## v0.13.1+261125.1339.6853c — 2026-11-25

Makefile: frischer Klon richtet selbst mit make setup ein, publish und build-check über ProjectTools und DevTools, Einrichtungsstempel ohne Version

### Features

- make publish über publish aus ProjectTools, scripts/publish.sh entfällt (T-60) (`30eae60`)
- make build-check über devtools build-check, scripts/build-check.sh entfällt (T-62) (`8cafdd6`)

### Fixes

- Einrichtungsstempel hängt an den Abhängigkeiten über devtools tstamp statt an pyproject.toml (T-63) (`c374d0d`)
- tstamp über $(DEV\_TOOLS) ohne Git-Variablen; Tests kennen den Stempel beim Einlesen (T-63) (`11c102b`)
- frischer Klon richtet mit make setup ein statt abzubrechen (T-64) (`361d86d`)
- require-tools und precheck richten fehlende Werkzeuge mit make setup ein (T-64) (`7748092`)

### Documentation

- Ausführung der SKILLS-Aufrufe in docs-check und pre-commit-Hook (T-56, R1-F1) (`3d939a5`)
- Beispiel „Maintainer“ bei C\_MARK entfernen, in README und Theme-Vorlagen (T-61) (`1b97a34`)

## v0.13.0+261124.1051.a8560 — 2026-11-24

make publish: Veröffentlichung auf PyPI

### Features

- make publish-test und publish laden mit twine nach TestPyPI und PyPI (T-57) (`e3c194d`)

### Fixes

- publish nennt den Wechsel auf den Release-Tag (T-57, R1-F1) (`6b5192a`)

## v0.12.0+261119.1304.0816b — 2026-11-19

clitheme --skill beschreibt die Befehle für KI-Agenten; Hilfe von -h, --version und Abschnittstiteln übersetzt

### Features

- clitheme --skill beschreibt die Befehle für KI-Agenten (T-55) (`cb96a6f`)

## v0.11.0+261118.1325.650e9 — 2026-11-18

make setup prüft die Python-Mindestversion; Makefile ohne eigene Kopien aus BashLib; Tests isolieren alle XDG-Orte

No user-facing changes recorded.

## v0.10.0+261116.1212.3d5da — 2026-11-16

Listen im Raster W\_COL (Output.rows), PyPI-fähig, Beispiele in examples/; Befehle bei Apostroph im Pfad kopierbar

### Features

- CLITheme für PyPI veröffentlichungsfähig machen (T-46) (`3a5e45b`)
- Rasterbreite W\_COL und Output.rows für Listen (T-47) (`e190b73`)

### Fixes

- Hinweis auf den Hauptcheckout bei Apostroph im Pfad kopierbar (T-45) (`85f74c8`)
- Befehle in make hints bei Apostroph im Pfad kopierbar (T-48) (`f73a83c`)

### Documentation

- Beispiele für Bash, Make, TypeScript, Deno und Python (T-49) (`d8f9ec6`)
- Beispiele zeigen alle Rollen, Gruppen und eine Liste (T-49) (`3e072e0`)

## v0.9.0+261112.1907.4ea6d — 2026-11-12

install, uninstall, clean und build nach Konzept DevTools T-43; setup bringt die Werkzeuge nach .tools/

### Features

- make setup nach Konzept Herkunft der Abhängigkeiten, make build und build-check (T-37) (`a2751bc`)
- install über devtools exec, uninstall, build ohne setup (T-43) (`3a7eddf`)
- make clean setzt den Checkout zurück (T-44) (`840bdba`)

### Fixes

- DevTools auf den Starter-Stand v0.4.1, Tests und Doku zu setup, install und build (T-37) (`ca35345`)
- Hook startet Werkzeuge ohne Git-Variablen, fehlender Starter mit Installationsbefehl (T-37, R1-F1, R1-F2) (`b65968f`)
- make hints verweist für die Werkzeuge auf make setup statt devtools command (T-40) (`dafb546`)
- pre-commit-Hook ruft make docs-check auf wie die Vorlage (T-41) (`aa0a830`)
- devtools ohne die Git-Variablen eines Hooks aufrufen (T-41, R1-F1) (`fd1d104`)
- Behebung im DevTools-Starter erst ab v0.5.1 (T-41, R2-F1) (`ba7926a`)
- Hook-Warnung nennt den Grund von devtools und make setup (T-42) (`a5b1961`)

### Documentation

- install, uninstall und build nach Konzept DevTools T-43 beschreiben (T-43) (`08fa109`)

## v0.8.1+261112.1206.8b165 — 2026-11-12

make help: install steht vor setup in der Gruppe Setup

### Other changes

- install vor setup in der Gruppe Setup (T-39) (`1a04555`)

## v0.8.0+261112.1159.513d5 — 2026-11-12

make-help und rows entfernt, Makefile-Hilfe kommt aus BashLib (make.lib.sh); Makefile nach Konvention ohne eigene Farben und ohne Maintainer-Marke

### Fixes

- make info zeigt den Werkzeugstand in den Spalten des Themes (T-32, R1-F1) (`ba02dc9`)

### Other changes

- Ausgabe nur über BashLib, make-help und rows aus clitheme entfernt (T-32) (`134d18a`)

## v0.7.0+261112.1120.d0772 — 2026-11-12

make help mit deutschem Kopf über BashLib, Release über tag-version mit englischem Changelog, MSG wird nicht mehr ausgewertet

### Features

- Kopf von make help über showMakeHeader aus BashLib, bei deutscher Sprache deutsch (T-35) (`4ed6746`)

### Fixes

- MSG unausgewertet übernehmen, $(shell …) in MSG läuft nicht mehr (T-36) (`4a52569`)

### Other changes

- tag-\* über tag-version und changelog --commit, Changelog englisch (T-38) (`64aa6dd`)

## v0.6.0+261112.1030.f339d — 2026-11-12

clitheme statt cli-theme, Themes wählen mit clitheme use und list, export --json, make-help und rows für Makefiles, Hilfe mit bündigen Langformen

### Breaking changes

- clitheme statt cli-theme – Befehl, Paket mmit-clitheme und Ordner (T-30) (`3b0fd17`)

### Features

- make-help und rows – Hilfe und Hinweiszeilen für Makefiles im Theme (T-27) (`4d0182a`)
- cli-theme export --json für Deno und andere Sprachen (T-29) (`22cd793`)
- Kurzform-Spalte reservieren, Langformen bündig, Metavariablen in C\_ACC (T-33) (`ada2c3d`)
- Theme auf der Kommandozeile wählen – clitheme use und clitheme list (T-34) (`08c14ee`)

### Fixes

- README-Makefile prüft, ob cli-theme make-help kann (T-27, R1-F1) (`05aa517`)
- install liest den alten Ordner erst ganz, überspringt unlesbare Dateien (T-30, R1-F1) (`42ebcd5`)
- schlichte Hilfe ohne make-help als Liste „Target Beschreibung“ (T-28) (`b86b182`)
- Makefile und Tests auf clitheme umstellen (T-28 nach T-30) (`0adc03a`)
- use endet bei ungültigem CLI\_THEME mit Exit 0 statt nach dem Speichern abzubrechen (T-34) (`c6ebff3`)

### Other changes

- Theme, help und hints über cli-theme statt MakeLib (T-28) (`946a714`)

## v0.5.0+261106.1232.efc7c — 2026-11-06

cli-theme export für Bash und Make, argparse-Hilfe in Theme-Farben (HelpFormatter), make install aus der Arbeitskopie, Hilfe unter Python 3.15

### Features

- HelpFormatter – argparse-Hilfe in Theme-Farben und den Spalten von Output (T-19) (`e446e09`)
- install – CLITheme als Arbeitskopie über pipx install --force -e (T-22) (`f3016ca`)
- cli-theme export – aufgelöste THEME\_\*-Werte für Bash und Make (T-26) (`cc83cf4`)

### Fixes

- add\_rows ohne HelpFormatter bricht mit TypeError ab statt still wegzulassen (T-21) (`09d17f6`)
- Hilfe unter Python 3.15 – \_get\_formatter(file=…) und format\_help(formatter=…) (T-23) (`80421f2`)

### Other changes

- require-tools, precheck, info und hints über devtools statt eigener Versionsprüfung (T-24) (`bce27f0`)
- hints holt REPO\_URL und RELEASE\_TAG über repo-info (T-25) (`0adbc9b`)

### Documentation

- make install richtet auf frischem Checkout zuerst die .venv ein (T-22) (`7ccbd9b`)

## v0.4.0+261102.1800.5c1a8 — 2026-11-02

Output.write mit wrap=False: Zeilen zum Kopieren nie umbrechen

### Features

- Output.write mit wrap=False – Zeilen zum Kopieren nie umbrechen (T-18) (`390d974`)

## v0.3.0+261102.1724.ca51d — 2026-11-02

Leerzeile am Ende jeder Ausgabe: Output.finish und ArgumentParser

### Features

- help zeigt bei tag-major/-minor/-patch die Version danach (T-9) (`0948f0b`)
- Leerzeile am Ende jeder Ausgabe – Output.finish und ArgumentParser (T-11) (`c50be1e`)
- --version endet wie Hilfe und Fehler mit einer Leerzeile (T-14) (`27b4ab6`)

### Fixes

- hints zeigt Werkzeug-Arbeitskopie nur, wenn das Paket an der Git-Wurzel liegt (T-7) (`4871f72`)

### Other changes

- Sprachkataloge wie bei agent-lessons – .mo nicht im Git, Paketbau übersetzt (T-8) (`b42aeb2`)
- .dev-tools.conf.sh im devtools-Format, BashLib-Tag aktualisiert (T-10) (`f2941dc`)
- Version an einer Stelle lesen – READ\_VERSION für help und version (T-12) (`179bb43`)
- make hints liest Paketnamen und Labels aus .dev-tools.conf.sh (T-13) (`eeeba17`)

### Documentation

- --version nicht in der Regel für alle Apps erwähnen (T-17) (`947467f`)

## v0.2.0+261031.1844.14a24 — 2026-10-31

Initial release

### Features

- Theme-Datei in Python lesen, Vorlagen und cli-theme (T-2) (`d8f3fa5`)

### Fixes

- Kaputte Theme-Datei melden statt abstürzen (T-2 R1) (`af909d0`)

### Documentation

- Installation mit pipx aus python-clitheme (T-4) (`7ce85f0`)
