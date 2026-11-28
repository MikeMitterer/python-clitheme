# Entwicklung

[← README](../README.de.md)

Diese Seite beschreibt die Arbeit **an** CLITheme: Einrichten aus dem
Checkout, Tests, Übersetzungen, Aufbau und Release. Alle Befehle zeigt
`make help`, Installationsbefehle und Links zum Kopieren `make hints`.

Das Makefile kennt keine Farben, MakeLib braucht es nicht: Die eigenen
Libs in `src/cli_theme/bash` schreiben `help` (`make.lib.sh`), `info`,
`hints` und die Statuszeilen (`cli.lib.sh`); sie liegen im Checkout, auch
vor `make setup`. Der Kopf von `make help` nennt den Aufruf und
„Projekt: Name Version“, englisch oder bei deutscher Sprache deutsch; die
Version liest `readProjectVersion` aus BashLib. BashLib braucht das Makefile
dafür, für `make version` und `make tags` (`make.lib.sh` von BashLib) und für
die `tag-*`-Targets (`tag-version` aus ProjectTools). Farben und Abstände
kommen von `clitheme export`, einmal je make-Lauf: nach `make setup` vom
eigenen Code aus der `.venv`, sonst von einem installierten clitheme. Fehlt
es, bleibt die Ausgabe farblos.

## Übersicht

- [Voraussetzungen](#voraussetzungen)
- [Einrichten](#einrichten)
- [Tests](#tests)
- [Übersetzungen](#übersetzungen)
- [Aufbau](#aufbau)
- [Version und Release](#version-und-release)

## Voraussetzungen

Python 3.11 oder neuer (`requires-python` in `pyproject.toml`); `make setup`
nimmt `python3` aus dem `PATH`, ein anderer Interpreter geht mit
`PYTHON_BOOTSTRAP=…`. Ist er zu alt oder fehlt er, bricht `make setup` ab,
bevor eine `.venv` entsteht, und nennt Mindestversion, gefundene Version und
Pfad. Unter macOS steht `/usr/bin/python3` oft vor dem Python von Homebrew;
`eval "$(brew shellenv)"` stellt `/opt/homebrew/bin` davor.
Einzige Laufzeitabhängigkeit ist rich. Für das Deno-Paket braucht es Deno 2;
ohne `deno` überspringen Tests und Lint es.

Einmal je Rechner braucht es DevTools (`devtools`), den Starter:
`pipx install git+https://github.com/MikeMitterer/python-devtools.git@<tag>`
oder `make install` im DevTools-Repo. Alles Weitere bringt `make setup` in
den Checkout: ProjectTools (`docs-check`, `repo-status`, `changelog`,
`tag-version`) und BashLib (Version in `make help`, `make version`,
`make tags`). Die
Release-Tags dieser Werkzeuge und von DevTools selbst (`DEVTOOLS_TAG`,
`DEVTOOLS_SOURCE`) stehen nur in `.dev-tools.conf.sh`; weicht der Starter
von `DEVTOOLS_TAG` ab, gibt er an diesen Tag weiter. Ist ein Werkzeug zu alt
oder fehlt es, richten die Prüfungen und die Release-Targets zuerst mit
`make setup` ein, `make help`, `make version` und `make tags`, wenn BashLib
fehlt; reicht
das nicht, etwa bei einem Tag, den es nicht gibt, brechen sie mit dem Grund
von devtools ab. Ein von außen gesetztes `BASH_LIBS` geht vor der
BashLib in `.tools/` vor; ein global installiertes BashLib zählt nicht.
`make hints` nennt die Installationsbefehle von clitheme, für die Werkzeuge
`make setup`; Repo-Adresse und letzten Release-Tag (`v…`) holt es über
`repo-info` aus ProjectTools; `make info`
zeigt den Stand der Werkzeuge; `devtools --project upgrade --write` trägt die
neuesten Tags ein und installiert sie in `.tools/`.
Wer ProjectTools oder BashLib selbst entwickelt, installiert deren Arbeitskopie
im jeweiligen Repo; `make hints` nennt dort den Befehl.

[↑ Übersicht](#übersicht)

## Einrichten

```bash
make setup
```

`setup` legt die `.venv` an, installiert das Paket editierbar samt den
Werkzeugen für Tests, Lint, Kataloge und Paketbau (Extra `dev` in
`pyproject.toml`), übersetzt die Kataloge (`.po` nach `.mo`), bringt
ProjectTools und BashLib in ihrer Version aus `.dev-tools.conf.sh` nach
`.tools/` und aktiviert den pre-commit-Hook unter `.githooks/`, der vor jedem
Commit die Doku prüft. Außerhalb des Checkouts ändert `setup` nichts, auch
nicht in parallelen Worktrees; nur die Caches von pip und pipx füllen sich.
Das Paket installiert es über `devtools exec`, damit die rechnerlokale
Zuordnung von DevTools greift. Vor `make setup` gibt es kein BashLib:
`make info` und `make hints` laufen trotzdem, `make help`, `make version`
und `make tags` rufen `make setup` selbst auf. Ein zweiter Aufruf
ist schnell; neu installiert wird nur, wenn sich in `pyproject.toml`
Abhängigkeiten oder Befehle geändert haben (`devtools tstamp` schreibt sie
ohne Version nach `.venv/.dependencies`), nicht nach einem reinen
Versionssprung; neu übersetzt wird nur eine geänderte `.po`. Zeigt
`.venv/bin/python` ins Leere, etwa weil Homebrew eine Python-Version entfernt
hat, gilt die Einrichtung als veraltet: `make setup` und die Prüfungen (über
`require-setup`) bauen die `.venv` neu, auch wenn ihre Stempel aktuell sind.
Danach steht `.venv/bin/clitheme` bereit. Die eigenen Theme-Dateien unter
`~/.config/clitheme/` bleiben dabei unberührt. `make clean` setzt den
Checkout zurück: Es entfernt `.venv`, `.tools/`, `dist/` und `build/`, nichts
außerhalb; danach richtet `make setup` alles neu ein.

Soll der Befehl `clitheme` auch außerhalb der `.venv` aus der Arbeitskopie
kommen, etwa für andere Projekte auf dem Rechner:

```bash
make install
```

`install` installiert den Checkout über pipx editierbar (`devtools exec --
pipx install --force --quiet --editable`); Änderungen wirken ohne
Neuinstallation, und eine vorhandene Release-Installation wird ersetzt.
Meldungen von pipx erscheinen nur, wenn es scheitert. Über `devtools exec` kommen
Git-Abhängigkeiten mit rechnerlokaler Zuordnung aus den lokalen Repos, sonst
von GitHub. Fehlt `devtools`, installiert `install` zuerst den Starter aus
`.dev-tools.conf.sh`. Nur im Hauptcheckout: In einem verknüpften Worktree
bricht `install` ab und nennt den Befehl für den Hauptcheckout. `make
uninstall` entfernt die Installation wieder. Eine Installation von 0.5 und
früher heißt noch `mmit-cli-theme` und bringt den Befehl `cli-theme` mit,
den auch `mmit-clitheme` liefert; sie einmal mit `pipx uninstall
mmit-cli-theme` entfernen. Zurück zum Release geht es mit dem
Installationsbefehl aus dem README. Weil die editierbare Installation die
deutschen Texte aus dem Quellbaum liest, übersetzt `install` vorher die
Kataloge wie `setup`. Dafür braucht es Babel aus der `.venv`; auf einem
frischen Checkout ohne `make setup` richtet `install` deshalb zuerst die
`.venv` samt Prüfwerkzeugen ein, mit Netzzugriff und entsprechender Dauer.

Ein Paket für externe User baut `make build`: Wheel und sdist unter `dist/`,
auf einem frischen Checkout richtet es vorher selbst ein; `devtools
check-dist` bricht ab, wenn eine Abhängigkeit einen lokalen Pfad nennt, und
weist auf Tags hin, die es auf GitHub noch nicht gibt. `make build-check`
prüft das Wheel aus `dist/` mit `devtools build-check` so, wie PyPI und ein
externer User es sehen: Es bricht bei einer direkten URL-Abhängigkeit
(`name @ git+…`) ab, die PyPI ablehnt, installiert das Wheel in eine frische
venv ohne rechnerlokale Zuordnung und ruft dann `clitheme --version` auf. Das
Python ist dasselbe wie für die `.venv`; `PYTHON_BOOTSTRAP` wählt ein anderes,
etwa `PYTHON_BOOTSTRAP=python3.11` für die Mindestfassung.
Hochladen auf PyPI gehört nicht dazu; wie es geht, steht unter
[Auf PyPI veröffentlichen](#auf-pypi-veröffentlichen).

```bash
make build
make build-check
```

[↑ Übersicht](#übersicht)

## Tests

```bash
make check
```

`check` ist der volle Prüflauf: Ruff (Lint und Format), Shellcheck, die
Doku-Prüfung und alle Tests. `make test ARGS="-k name"` lässt nur passende
Tests laufen, `make format` formatiert den Python-Code. Fehlt die
Einrichtung oder ist sie veraltet, rufen die Prüfungen zuerst `make setup`
auf, auch im frischen Klon.

Die Doku-Prüfung (`make docs-check`, auch im pre-commit-Hook) prüft neben
den Dokumenten die Ausgabe von `clitheme --skill` aus dem geprüften Stand
(`SKILLS` in `.docs-check.conf.sh`, T-56): Links, Make-Targets und Variablen
darin wie in einem Dokument, Optionen gegen `clitheme --help`. Optionen eines
Unterbefehls wie `export --make` und die Namen der Python-Bibliothek
`cli_theme` prüft docs-check noch nicht (ProjectTools T-97); sie stehen mit
Grund in `KNOWN_SKILL_NAMES`, und `tests/test_skill.py` prüft sie gegen
`clitheme export --help` und `cli_theme.__all__`.

Die Tests rufen den installierten Befehl `clitheme` auf, auch in einem
Pseudo-Terminal für die farbige Ausgabe, und arbeiten mit echten Dateien unter
einem temporären `HOME` mit eigenem `XDG_CONFIG_HOME`. Die XDG-Orte aus der
Umgebung des Laufs löst die Sandbox ab, auch `XDG_CACHE_HOME`: Die Tests lesen
und schreiben nie die Konfiguration und den Cache des Rechners.
`CLI_THEME_LOCALE_DIR` zeigt Bibliothek und Befehl in den Tests auf einen
eigenen Katalogordner; die deutschen Texte prüfen sie mit einer `.mo`, die sie
selbst aus der `.po` übersetzen, nie mit der aus `make setup`.

Das Deno-Paket in `src/cli_theme/deno/` hat eigene Tests (Task `test` in
seiner `deno.json`); `tests/test_deno.py` startet sie mit dem `clitheme` der `.venv` und
prüft den Weg einer App über `clitheme export --deno`, `make lint` prüft
Format und Lint. Ohne `deno` fallen beide Prüfungen weg, `make lint` meldet
das. Die erwarteten Hilfen in `mod_test.ts` stammen aus `changelog --help`
und dem `HelpFormatter` von ProjectTools; wie sie entstanden sind, steht
dort über den Texten.

`tests/test_cli_lib.py` prüft die Bash-Lib `src/cli_theme/bash/cli.lib.sh` mit
den Fällen der Tests von BashLib (`_testTheme.sh`, `_testHelpFormat.sh`,
cli-Teil von `_testBashVersion.sh`), dazu `clilib-path` im Checkout und das
Zusammenspiel mit BashLib in beiden Reihenfolgen, dazu `make.lib.sh` mit
den Fällen für `showMakeTargets` aus `_testMake.sh`; die Fälle mit Bash < 5
überspringt er ohne eine solche Bash. Installiert und editierbar prüft
`tests/test_catalog.py` `clilib-path`, mit dem Wheel, das es ohnehin baut.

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
`make setup`; nach einer Änderung an der `.po` übersetzen die Prüfungen sie
über `make setup` neu. Beim Paketbau übersetzt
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
| `src/cli_theme/bash/cli.lib.sh` | Bash-Lib für die Ausgabe im Theme, übernommen aus `cli.lib.sh` von BashLib (v0.19.0), ohne BashLib; Text wörtlich, nur Farbfolgen wirken ([Konzept](konzepte/ausgabefunktionen.md)); kommt ins Wheel |
| `src/cli_theme/bash/make.lib.sh` | `showMakeTargets PROJEKT DATEI…` für `make help`, Texte des Kopfes je Sprache in `MAKE_TEXTS`, übernommen aus `make.lib.sh` von BashLib (v0.19.0), ohne BashLib, ohne Versionsabfrage und ohne Platzhalter; kommt ins Wheel |
| `bin/clilib-path` | Befehl, der den Ordner von `cli.lib.sh` nennt (nach `bashlib-path` von BashLib), reines Bash; `script-files` in `pyproject.toml` |
| `src/cli_theme/deno/` | Deno-Paket `@mmit/clitheme` (aus ProjectTools übernommen): `mod.ts` mit `Theme`, `help.ts` mit der `--help` wie bei changelog, Tests in `mod_test.ts`; ins Wheel kommen `mod.ts`, `help.ts` und `deno.json` |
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
`Patch-Release 0.2.0 → 0.2.1`.
`make changelog` zeigt vorher eine Vorschau.

### Auf PyPI veröffentlichen

Das Paket heißt auf PyPI `mmit-clitheme`. Hochgeladen wird mit twine aus
der `.venv`; die Zugangsdaten liest nur twine selbst aus `~/.pypirc`, je
Index ein Abschnitt mit `username = __token__` und dem API-Token als
`password`. Für den Probelauf braucht es einen eigenen Abschnitt
`[testpypi]` mit einem Token von test.pypi.org, denn TestPyPI hat eigene
Konten. Fehlt ein Token, fragen die Targets nicht nach einem Passwort,
sondern brechen ab und nennen den Abschnitt.

Veröffentlicht wird vom Release-Branch direkt nach `make tag-*`, nachdem
Commits und Tag gepusht sind:

```bash
git push --follow-tags
make publish-test
pipx install --index-url https://test.pypi.org/simple/ \
  --pip-args="--extra-index-url https://pypi.org/simple/" mmit-clitheme
make publish
```

Beide Targets bauen `dist/` neu, prüfen es wie `make build-check` und laden
es mit `publish` aus ProjectTools hoch, das vorher `twine check --strict`
ausführt. `make publish` hält sich an die Release-Regel von `publish`: ein
sauberer Stand, der Release-Tag der Version auf HEAD oder direkt darunter
unter dem Changelog-Commit von `make tag-*`, und derselbe Tag in `origin`.
Sonst bricht es vor dem Hochladen ab und nennt den nächsten Schritt. Einen
Wechsel auf den Tag braucht es nicht. Eine Version nimmt PyPI nur einmal an,
auch nach dem Löschen nicht wieder
([PyPI-Hilfe](https://pypi.org/help/#file-name-reuse)); ein Fehler im Paket
braucht deshalb ein neues Patch-Release. `publish pypi -n dist/*` prüft nur,
ohne hochzuladen. Mehr zur Regel: `publish --help`.

Das README ist auf PyPI die Projektseite. Links auf Dateien im Repository
stehen darum als absolute GitHub-Adresse, Sprünge innerhalb der Seite
(`#…`) bleiben relativ, die setzt PyPI selbst um. Ausgenommen ist der
Sprachwechsel oben im README: `docs-check` erkennt ihn nur relativ als Link
auf die andere Sprachfassung, auf PyPI führt er deshalb ins Leere.

[↑ Übersicht](#übersicht)
