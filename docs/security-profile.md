# Sicherheitsprofil

Was in diesem Projekt schutzwürdig ist und welche Grundsatzentscheidungen
gelten. Ein Konzeptticket, das den Aufbau der App berührt, prüft und ergänzt
es. Bei jedem Code-Ticket prüfen Implementer und Reviewer den Diff dagegen
(Guard `security`, Bericht ist Pflicht).
Leere Abschnitte heißen „noch nicht entschieden“; „keine“ ist eine Entscheidung.

## Sensible Daten

Keine. Die Theme-Dateien enthalten nur Farbangaben und Abstände.

## Speicherorte

CLITheme liest und schreibt nur unter
`${XDG_CONFIG_HOME:-~/.config}/clitheme/`. Ein relativer `XDG_CONFIG_HOME`
gilt nicht. Der Ordner `clitheme` und die Theme-Dateien dürfen keine Links
sein: Lesen öffnet mit `O_NOFOLLOW`, Anlegen setzt eine fertige Hilfsdatei
per `os.link` ein und ersetzt nie eine vorhandene Datei oder einen Link.
Vorhandene Dateien des Nutzers werden nie überschrieben. Gelesen werden nur
reguläre Dateien; ein Ordner oder eine benannte Pipe am Ort der Datei ist ein
Fehler, und `O_NONBLOCK` verhindert, dass das Öffnen einer Pipe hängt.
Jeder Lesefehler, auch ungültiges UTF-8, ist ein `ThemeError` mit Pfad; die
Ausgabehelfer fallen dann auf „keine Farben“ zurück.

`clitheme use` schreibt die Wahl in die Datei `selected` im Ordner
`clitheme`: als Hilfsdatei daneben, per `os.replace` eingesetzt; ein Link an
diesem Ort wird ersetzt, nicht verfolgt, und ein Link als Ordner bricht ab.
Fehlt die Datei der gewählten Vorlage, entsteht sie wie bei `install`.
Gelesen wird `selected` wie eine Theme-Datei. Solange die Dateien noch im
alten Ordner liegen, schreibt `use` nichts und verweist auf `install`.

Bis 0.5 hieß der Ordner `cli-theme`. Solange es `clitheme` nicht gibt, liest
CLITheme aus dem alten Ordner, mit denselben Regeln: kein Link als Ordner
oder Datei, nur reguläre Dateien. `clitheme install` liest die Dateien dort
genauso, kopiert sie über dieselbe Hilfsdatei in den neuen Ordner, ohne eine
vorhandene zu überschreiben, und übergeht Links. Der alte Ordner wird nie
geändert oder gelöscht.

`clitheme export` schreibt zusätzlich in den Cache
`${XDG_CACHE_HOME:-~/.cache}/clitheme/` (Ordner mit Modus 0700, ein relativer
`XDG_CACHE_HOME` gilt nicht). Der Ordner `clitheme` darf kein Link sein. Jede
Datei entsteht als Hilfsdatei daneben und wird per `os.replace` eingesetzt;
ihr Name ist ein Hash über alles, was den Inhalt bestimmt, sie ändert sich
danach nicht mehr. Gelesen wird eine Cache-Datei wie eine Theme-Datei, ohne
Link-Folge und nur als reguläre Datei. Dateien desselben Formats, die älter
als einen Tag sind, löscht das Anlegen einer neuen.

## Geheimnisse

In der App keine.

Für die Veröffentlichung (`make publish-test`, `make publish`) liegen die
API-Tokens für PyPI und TestPyPI in `~/.pypirc` des Maintainers. Nur twine
liest die Datei; `publish` aus ProjectTools, Makefile und Agenten öffnen,
zeigen oder kopieren sie nicht, und kein Token steht im Repository oder in
einer Variable des Makefiles. `publish` startet twine mit
`--non-interactive`: Fehlt ein Token, bricht es ab, statt nach einem
Passwort zu fragen. Den Index wählt das Makefile fest (`testpypi`, `pypi`).
Hochladen löst nur der Mensch aus; nach PyPI nur vom Release-Tag, denn eine
Version nimmt PyPI nur einmal an.

## Anmeldung

Keine; CLITheme ist eine lokale Bibliothek mit Befehl, ohne Benutzer oder
Sitzungen.

## Zugriffe von außen

Eingaben sind die Umgebungsvariablen `CLI_THEME`, `XDG_CONFIG_HOME` und
`CLI_THEME_LOCALE_DIR`, der Inhalt der Theme-Datei, der Name für
`clitheme use` und der Inhalt von `selected`. `CLI_THEME`, der Name für
`use` und der gespeicherte Name dürfen nur Buchstaben, Ziffern, `-` und `_`
enthalten und können so keinen Pfad bilden; ein ungültiger gespeicherter
Name gilt als nicht gesetzt und wird gemeldet. Jede Zeile der Theme-Datei wird
gegen das Format geprüft; Unbekanntes ist ein Fehler. Kein Netzzugriff.

`CLI_THEME_LOCALE_DIR` nennt einen anderen Katalogordner und ist für die
Tests gedacht. Gelesen wird daraus nur die `.mo` der Sprache über gettext;
fehlt sie oder der Ordner, bleiben die Texte englisch. Wer die Variable
setzen kann, steuert ohnehin die Umgebung des Prozesses; mehr als die
angezeigten Texte ändert ein fremder Katalog nicht.

Bash und Make binden die Theme-Datei mit `source` bzw. `include` ein und
führen damit ihren Inhalt aus. Sie liegt im Konfigurationsordner des Nutzers
und gilt wie dessen übrige Shell-Konfiguration als vertrauenswürdig.

`clitheme export` gibt Bash und Make stattdessen geprüfte Werte. Alles, was
von außen in einen Wert gelangt (Pfade aus `XDG_CONFIG_HOME`, `CLI_THEME`,
eine ungültige Zeile der Theme-Datei im Befund), ist bei `--bash` mit
`shlex.quote` gequotet; `eval` führt daraus nichts aus. In der `.mk`-Datei
ist `$` verdoppelt, `#` und Zeilenumbrüche stehen über Hilfsvariablen, `$()`
am Rand hält Leerzeichen und einen Backslash am Ende. `include` setzt die
Werte so wörtlich. Setzt ein Makefile einen Wert ungequotet in ein Rezept,
gelten dort die Regeln des Rezepts. `--json` schreibt mit `json.dumps`;
Anführungszeichen, Backslash und Steuerzeichen sind darin escaped, und
`JSON.parse` liefert die Werte wörtlich zurück.

## Ausführung

Der Befehl `clitheme` und die Python-Bibliothek starten keine fremden Befehle.

**Steuerzeichen in Werten (T-73):** Kein Wert, den eine App über die
Ausgabefunktionen ausgibt, bringt eine Steuerfolge ans Terminal, etwa
Fenstertitel setzen oder Bildschirm löschen. In allen drei Fassungen werden
die C0-Zeichen außer Zeilenumbruch und Tabulator, DEL und die C1-Zeichen
U+0080 bis U+009F durch `�` ersetzt:

- Python: `guard` in `output.py`, angewandt in `head`, `row`, `rows`, `hint`
  und `error` und noch einmal in `Output.write`, dazu Aufrufzeile, freier
  Text und Fehlermeldung des `ArgumentParser`. Auch ESC wird ersetzt; Farben
  kommen nur aus den Stilen von rich. Eine Unterklasse, die `write` ersetzt,
  bekommt von den fünf Methoden geschützten Text; für eigene Ausgaben ruft
  sie `guard` bzw. `guarded` auf, beide sind öffentlich (`cli_theme.guard`).
- Bash: `themeGuard` in `cli.lib.sh`, angewandt in `themeDecode`, durch das
  die Ausgabefunktionen der Lib und von `make.lib.sh` laufen, und auf den
  Hinweis von clitheme (`themeNotice`).
- Deno: `guard` in `mod.ts`, angewandt in `style` und `inline` und auf den
  freien Text der Hilfe.

Bash und Deno lassen Farbfolgen der Form ESC `[`, Ziffern und `;`, `m` durch,
weil ihre Bausteine (`themeAccent`, `inline`) sie in Texte einbauen; ohne
Farben (Pipe, `NO_COLOR`) entfernen sie auch diese. Eine solche Folge in
einem fremden Wert färbt also am Terminal, mehr nicht. Grenze in Bash: Ein
einzelnes Byte 0x80 bis 0x9F außerhalb einer gültigen UTF-8-Kodierung bleibt
stehen; ersetzt wird dort nur die UTF-8-Form der C1-Zeichen.

Das Deno-Paket übernimmt aus `clitheme export --json` Farben nur leer oder
als Farbfolge, Einrückungen nur aus Leerzeichen und Breiten nur als ganze
Zahlen von 0 bis 999; sonst gilt keine Farbe bzw. der Wert von classic. Die Bash-Lib prüft den Export ebenso
(`themeImport`), die Python-Bibliothek die Theme-Datei beim Lesen.

Das mitgelieferte Deno-Paket (`src/cli_theme/deno/`, Pfad über
`clitheme export --deno`) ist Code, den Deno im Prozess des Verbrauchers
ausführt; es gilt dasselbe Vertrauen wie für die installierte clitheme-Version,
aus der es kommt. `Theme.load()` startet `clitheme export --json` (die App
braucht dafür `--allow-run=clitheme`) und liest dessen Ausgabe mit
`JSON.parse`; einen anderen Befehl startet es nur, wenn der Aufrufer ihn
selbst übergibt (`LoadOptions.command`). Es liest und schreibt keine Dateien.

Die mitgelieferten Bash-Libs (`src/cli_theme/bash/cli.lib.sh` und
`make.lib.sh` daneben, Ordner über
`clilib-path`) laufen im Prozess des Skripts, das sie einbindet, mit demselben
Vertrauen wie die installierte clitheme-Version. `make.lib.sh` liest dazu
die Makefiles, die der Aufrufer nennt, und gibt deren Kommentare als Text
aus. Beim Einbinden startet `cli.lib.sh`
`clitheme export --bash` aus dem `PATH` und übernimmt dessen Ausgabe ohne
`eval`: nur bekannte `THEME_*`-Namen, Farben nur als SGR-Folge, sonst gilt
nichts davon; ein geerbtes `CLITHEME_EXPORT` prüft sie ebenso. Ausgegebene
Texte wertet sie nicht aus: Werte von außen erscheinen wörtlich, auch
Backslash-Folgen und Steuerfolgen als Text (Fenstertitel, Bildschirm
löschen). Umgesetzt werden am Terminal nur Farbfolgen der Form `[0-9;]*m`;
steht eine solche als Text in einem fremden Wert, färbt sie, mehr nicht. `clilib-path` sucht nur unter seinem eigenen
Installationsort und gibt einen Ordner aus; bei editierbarer Installation ist
das der Klon, den pip in `direct_url.json` dieser Installation vermerkt hat.

In der Entwicklung führt `make docs-check` die Aufrufe aus `SKILLS` in der
versionierten `.docs-check.conf.sh` aus, heute `clitheme --skill` aus der
`.venv` des Checkouts, samt `--help` der genannten Befehle. Der
pre-commit-Hook tut dasselbe in seiner Kopie des vorgemerkten Stands, mit
der verlinkten `.venv` und dem Code aus `src` dieser Kopie. Ausgelöst wird
das vom Entwickler bzw. von jedem Commit. Es gilt dasselbe Vertrauen wie für
das Makefile und `.docs-check.conf.sh`, die make bzw. docs-check ohnehin
ausführen.

`make setup`, `make install` und die Prüfungen (über `require-setup`)
entfernen die `.venv` des Checkouts mit `rm -rf` und legen sie neu an, wenn
ihr Interpreter nicht mehr startet oder `.venv` ein Link ist (T-65). Gelöscht
wird nur der feste Ordner `.venv` im Checkout; `VENV` lässt sich beim Aufruf
nicht auf einen anderen Ordner lenken. Ist `.venv` ein Link, entfernt `rm -rf`
nur den Link, nie sein Ziel. Bewusst hingenommen: Beim Einlesen schreibt
`devtools tstamp` den kleinen Stempel `.venv/.dependencies` auch durch einen
solchen Link, so wie im pre-commit-Hook in die verlinkte `.venv` des
Checkouts. Den Interpreter für den Neubau nimmt make aus `PYTHON_BOOTSTRAP`
oder als `python3` aus dem `PATH`; beides gilt wie der übrige `PATH` des
Entwicklers als vertrauenswürdig.
