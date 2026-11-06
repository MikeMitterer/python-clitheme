# Changelog

Generated from release tags and Conventional Commits.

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
