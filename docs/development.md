# Entwicklung

[← README](../README.de.md)

Diese Seite beschreibt die Arbeit **an** CLITheme: Einrichten aus dem
Checkout, Tests, Übersetzungen, Aufbau und Release. Alle Befehle zeigt
`make help`, Installationsbefehle und Links zum Kopieren `make hints`.

Das Makefile nutzt CLITheme selbst, MakeLib braucht es nicht: Farben kommen
von `clitheme export --make`, die Hilfe von `clitheme make-help`, die
Hinweise von `clitheme rows`. Nach `make setup` gilt der eigene Code aus der
`.venv`, sonst ein installiertes clitheme. Fehlt es oder kennt es diese
Befehle noch nicht, bleiben Farben weg und `help` und `hints` zeigen
schlichten Text; die übrigen Targets laufen unverändert. Den Kopf von
`make help` („Verwende `make <target>' …“, „Projekt: …“) gibt
`showMakeHeader` aus BashLib aus, bei deutscher Sprache deutsch, sonst
englisch; ohne BashLib steht er englisch als schlichter Text da.

## Übersicht

- [Voraussetzungen](#voraussetzungen)
- [Einrichten](#einrichten)
- [Tests](#tests)
- [Übersetzungen](#übersetzungen)
- [Aufbau](#aufbau)
- [Version und Release](#version-und-release)

## Voraussetzungen

Python 3.11 oder neuer; `make setup` nimmt `python3.14`, ein anderer
Interpreter geht mit `PYTHON_BOOTSTRAP=…`. Einzige Laufzeitabhängigkeit ist
rich.

Die Prüfungen brauchen ProjectTools (`docs-check`, `repo-status`,
`changelog`), Releases zusätzlich `tag-version` aus ProjectTools und
BashLib, beide über pipx. Die verlangten
Release-Tags stehen in `.dev-tools.conf.sh` im Format von devtools.
Geprüft wird über devtools selbst: Das Makefile startet es mit `pipx run` am
Tag aus `DEVTOOLS_TAG`, eine eigene Installation ist nicht nötig. Ist ein
Werkzeug zu alt oder fehlt es, brechen die Prüfungen und die Release-Targets
mit dem Installationsbefehl ab; ein von außen gesetztes `BASH_LIBS` gilt als
Arbeitskopie und wird nur auf Lesbarkeit geprüft. `make hints` nennt die
Installationsbefehle, Repo-Adresse und letzten Release-Tag (`v…`) holt es
über `repo-info` aus ProjectTools; `make info` zeigt den Stand der Werkzeuge;
`devtools upgrade --write` trägt die neuesten Tags ein.

[↑ Übersicht](#übersicht)

## Einrichten

```bash
make setup
```

`setup` legt die `.venv` an, installiert das Paket editierbar samt den
Werkzeugen für Tests, Lint und Kataloge (Extra `dev` in `pyproject.toml`),
übersetzt die Kataloge (`.po` nach `.mo`) und aktiviert den pre-commit-Hook
unter `.githooks/`, der vor jedem Commit die Doku prüft. Ein zweiter Aufruf
ist schnell; neu installiert wird nur, wenn `pyproject.toml` sich geändert
hat, neu übersetzt nur eine geänderte `.po`. Danach steht `.venv/bin/clitheme` bereit. Die eigenen Theme-Dateien unter
`~/.config/clitheme/` bleiben dabei unberührt.

Soll der Befehl `clitheme` auch außerhalb der `.venv` aus der Arbeitskopie
kommen, etwa für andere Projekte auf dem Rechner:

```bash
make install
```

`install` installiert den Checkout über pipx editierbar
(`pipx install --force -e`); Änderungen wirken ohne Neuinstallation, und eine
vorhandene Release-Installation wird ersetzt. Eine Installation von 0.5 und
früher heißt noch `mmit-cli-theme` und bringt den Befehl `cli-theme` mit, den
auch `mmit-clitheme` liefert; sie einmal mit `pipx uninstall mmit-cli-theme`
entfernen. Zurück zum Release geht es mit
dem Installationsbefehl aus dem README. Weil die editierbare Installation die
deutschen Texte aus dem Quellbaum liest, übersetzt `install` vorher die
Kataloge wie `setup`. Dafür braucht es Babel aus der `.venv`; auf einem
frischen Checkout ohne `make setup` richtet `install` deshalb zuerst die
`.venv` samt Prüfwerkzeugen ein, mit Netzzugriff und entsprechender Dauer.

[↑ Übersicht](#übersicht)

## Tests

```bash
make check
```

`check` ist der volle Prüflauf: Ruff (Lint und Format), Shellcheck, die
Doku-Prüfung und alle Tests. `make test ARGS="-k name"` lässt nur passende
Tests laufen, `make format` formatiert den Python-Code. Ohne `make setup`
brechen die Prüfungen mit einem Hinweis darauf ab.

Die Tests rufen den installierten Befehl `clitheme` auf, auch in einem
Pseudo-Terminal für die farbige Ausgabe, und arbeiten mit echten Dateien in
einem temporären `XDG_CONFIG_HOME`. Sie lesen und schreiben nie die
Konfiguration des Rechners. `CLI_THEME_LOCALE_DIR` zeigt Bibliothek und
Befehl in den Tests auf einen eigenen Katalogordner; die deutschen Texte
prüfen sie mit einer `.mo`, die sie selbst aus der `.po` übersetzen, nie mit
der aus `make setup`.

Die Hilfe von `ArgumentParser` greift in argparse ein, und argparse ändert
sich von Version zu Version. Ein Test startet deshalb eine Beispiel-App mit
jedem vorhandenen `python3.11` bis `python3.15` und vergleicht die Ausgabe mit
der unter der `.venv`; fehlende Interpreter überspringt er und nennt sie mit
`pytest -rs`.

[↑ Übersicht](#übersicht)

## Übersetzungen

Basissprache der sichtbaren Texte ist Englisch; der Code markiert sie mit
`_()` oder `N_()`. Die deutsche Übersetzung steht in
`src/cli_theme/locales/de/LC_MESSAGES/cli_theme.po` und wird von Hand
gepflegt: Ein neuer Text kommt als Eintrag ans Ende der Datei. Weil
`.gitattributes` die `.po` mit `merge=union` zusammenführt, behält ein Merge
die Einträge zweier Tickets, die beide ans Ende angehängt haben.

Die übersetzte `.mo` liegt nicht im Git. Für die Entwicklung erzeugt sie
`make setup`; nach einer Änderung an der `.po` melden die Prüfungen sie als
veraltet, bis `make setup` sie neu übersetzt. Beim Paketbau übersetzt
`setup.py` die `.po` in den Build-Ordner (Babel steht dafür in
`build-system.requires`), sodass auch ein Wheel aus
`pipx install git+…` die deutschen Texte enthält.

Welche Texte der Code markiert, sammelt zum Vergleich mit der `.po`:

```bash
make messages
```

Das schreibt `build/cli_theme.pot`; die Datei ist nur zum Ansehen da und
nicht im Git. Ein Test prüft, dass jeder markierte Text genau einen
übersetzten, nicht unscharfen Eintrag hat und kein Eintrag verwaist ist, ein
weiterer baut ein Wheel und vergleicht dessen `.mo` mit der `.po`.

[↑ Übersicht](#übersicht)

## Aufbau

| Ort | Inhalt |
|---|---|
| `src/cli_theme/theme.py` | Ort, Lesen und Prüfen der Theme-Datei, Anlegen aus den Vorlagen |
| `src/cli_theme/output.py` | rich-Stile, Ausgabebreite, Ausgabehelfer `Output` mit Abschluss |
| `src/cli_theme/arguments.py` | `ArgumentParser` und `HelpFormatter`: Hilfe in Theme-Farben und den Spalten von `Output`; Hilfe, Version und Fehlermeldungen enden mit einer Leerzeile |
| `src/cli_theme/cli.py` | Befehl `clitheme` |
| `src/cli_theme/locales/` | Übersetzungen (`.po`), dazu die `.mo` aus `make setup` |
| `setup.py` | Paketbau: übersetzt die Kataloge in den Build-Ordner |
| `src/cli_theme/templates/` | Vorlagen der neun Themes |
| `tests/` | Tests über die echte CLI und die Bibliothek |

Alle Vorlagen haben denselben Aufbau wie `classic.theme` und unterscheiden
sich nur in den Farben und der Titelzeile; ein Test hält das fest. Eine
Änderung an Kommentaren oder Abständen gilt deshalb für alle neun Dateien.

[↑ Übersicht](#übersicht)

## Version und Release

Die Version steht nur in `pyproject.toml`; `clitheme --version` liest sie
aus den Paketdaten, `make version` zeigt sie zusammen mit dem letzten Tag.

Ein Release läuft über `tag-version` aus ProjectTools: Es erhöht die
Version, committet und setzt den annotierten Tag
`v<version>+YYMMDD.HHMM.hash` mit `MSG` als Nachricht. Danach schreibt und
committet `changelog --commit` die `CHANGELOG.md`, und
`tag-version --fast-forward` spult die Stufe vor dem Release-Branch nach;
ohne Stufe tut es nichts. Gestartet wird auf dem Release-Branch:

```bash
make tag-patch MSG="Kurze Beschreibung des Releases"
```

Gepusht wird nichts; `tag-version` nennt am Ende den Befehl dafür, etwa
`git push --follow-tags origin master`. `MSG` kommt wörtlich in den Tag:
Make und Shell werten darin nichts aus, auch kein `$HOME` oder `$(shell …)`.
`CHANGELOG.md` entsteht auf Englisch, unabhängig von `LANG`;
`CHANGELOG_LANGUAGE=de` ändert das.
`tag-minor` und `tag-major` erhöhen die jeweilige Stelle. `make help` zeigt
bei jedem der drei Targets, welche Version danach gilt, etwa
`Patch-Release 0.2.0 → 0.2.1`; ohne BashLib steht dort „Version unbekannt“.
`make changelog` zeigt vorher eine Vorschau.

[↑ Übersicht](#übersicht)
