/**
 * Tests des Packages; laufen ohne ProjectTools (deno test in diesem Ordner).
 */
import { type HelpSpec, loadValues, plain, Theme, type ThemeValues, wrapText } from "./mod.ts";

/** Werte wie aus `clitheme export --json` für das Theme classic. */
const CLASSIC: ThemeValues = {
  THEME_NAME: "classic",
  THEME_NOTICE: "",
  THEME_COLOR_GROUP: "\x1b[1;38;5;11m",
  THEME_COLOR_TARGET: "\x1b[38;5;33m",
  THEME_COLOR_DESC: "\x1b[38;5;10m",
  THEME_COLOR_VALUE: "\x1b[38;5;10m",
  THEME_COLOR_HINT: "\x1b[2m",
  THEME_COLOR_ACCENT: "\x1b[38;5;14m",
  THEME_COLOR_SUCCESS: "\x1b[38;5;10m",
  THEME_COLOR_WARNING: "\x1b[38;5;208m",
  THEME_COLOR_DANGER: "\x1b[1;38;5;196m",
  THEME_COLOR_SERVER: "\x1b[38;5;13m",
  THEME_INDENT_GROUP: "  ",
  THEME_INDENT_TARGET: "       ",
  THEME_INDENT_HINT: "       ",
  THEME_WIDTH_TARGET: 21,
  THEME_COLUMN_GAP: 2,
  THEME_WIDTH_HELP: 120,
  THEME_GROUP_SPACING: 1,
};

function assertEquals(actual: unknown, expected: unknown, message = ""): void {
  if (actual !== expected) {
    throw new Error(
      `${message}\nerwartet: ${JSON.stringify(expected)}\nwar:      ${JSON.stringify(actual)}`,
    );
  }
}

Deno.test("Überschrift: Leerzeile davor, Einrückung der Gruppe, Rolle GROUP", () => {
  const theme = new Theme(CLASSIC, true);
  assertEquals(theme.heading("Links"), "\n  \x1b[1;38;5;11mLinks\x1b[0m");
  assertEquals(new Theme(CLASSIC, false).heading("Links"), "\n  Links");
});

Deno.test("Bezeichnung · Wert: Spalte aus WIDTH_TARGET und COLUMN_GAP, Umlaute zählen als ein Zeichen", () => {
  const theme = new Theme(CLASSIC, false);
  assertEquals(
    theme.value("Prüfen", "make check"),
    `       Prüfen${" ".repeat(17)}make check`,
  );
  assertEquals(
    theme.value("eine sehr lange Beschriftung", "x"),
    `       eine sehr lange Beschriftung\n       ${" ".repeat(23)}x`,
  );
});

Deno.test("Statuszeile: Kurzformen OK, WARN, ERR wählen SUCCESS, WARNING, DANGER", () => {
  const theme = new Theme(CLASSIC, true);
  assertEquals(theme.status("✓", "frei", "OK"), "  \x1b[38;5;10m✓ frei\x1b[0m");
  assertEquals(
    theme.status("✗", "belegt", "ERR"),
    "  \x1b[1;38;5;196m✗ belegt\x1b[0m",
  );
  assertEquals(new Theme(CLASSIC, false).status("⚠", "alt", "WARN"), "  ⚠ alt");
});

Deno.test("Prüfzeile: Zeichen in der Statusrolle, Name in TARGET, Detail in seiner Rolle, Zusatz in HINT", () => {
  const theme = new Theme(CLASSIC, true);
  assertEquals(
    theme.check("✓", "OK", "README.md", 12, "in Ordnung", "DESC", "Vorlage"),
    "  \x1b[38;5;10m✓\x1b[0m \x1b[38;5;33mREADME.md\x1b[0m      " +
      "\x1b[38;5;10min Ordnung\x1b[0m · \x1b[2mVorlage\x1b[0m",
  );
  assertEquals(
    new Theme(CLASSIC, false).check("✗", "ERR", "a.md", 6, "fehlt", "DANGER"),
    "  ✗ a.md     fehlt",
  );
});

Deno.test("Prüfzeile: zu breit, dann Zusatz in eigener Zeile und Wörter umbrochen unter der Detailspalte, keine Zeile breiter als THEME_WIDTH_HELP", () => {
  const theme = new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 40 }, false);
  const text = theme.check(
    "?",
    "WARN",
    "a.md → b.md",
    11,
    "Basis geändert 2026-11-12",
    "WARNING",
    "Beschreibung der Abhängigkeit",
  );
  const lines = text.split("\n");
  assertEquals(lines[0], "  ? a.md → b.md   Basis geändert", text);
  assertEquals(lines[2], `${" ".repeat(18)}Beschreibung der`, text);
  for (const line of lines.slice(1)) {
    assertEquals(line.startsWith(" ".repeat(18)), true, text);
  }
  for (const line of lines) assertEquals([...line].length <= 40, true, text);
  assertEquals(
    lines.join(" ").replace(/\s+/g, " ").trim(),
    "? a.md → b.md Basis geändert 2026-11-12 Beschreibung der Abhängigkeit",
  );
});

Deno.test("Handlungshinweis: Pfeil unter der Zeile in HINT, Befehl ungebrochen in eigener Zeile in ACCENT", () => {
  const theme = new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 30 }, true);
  assertEquals(
    theme.advice(
      "Nichts zu tun:",
      "docs-check.sh --ack docs/ein-langer-pfad.md",
    ),
    "       \x1b[2m→ Nichts zu tun:\x1b[0m\n" +
      "         \x1b[38;5;14mdocs-check.sh --ack docs/ein-langer-pfad.md\x1b[0m",
  );
  assertEquals(
    new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 30 }, false).advice(
      "Datei anlegen und committen oder Eintrag korrigieren.",
    ),
    "       → Datei anlegen und\n         committen oder\n         Eintrag korrigieren.",
  );
});

Deno.test("Prüfzeile: neben dem Namen keine 20 Spalten, dann Detail eingerückt in der Zeile darunter", () => {
  const theme = new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 30 }, false);
  assertEquals(
    theme.check("✓", "OK", "ein/sehr/langer/pfad.md", 23, "in Ordnung"),
    "  ✓ ein/sehr/langer/pfad.md\n      in Ordnung",
  );
});

Deno.test("Fließtext: ein Pfad länger als die Zeile bricht nach „/“, keine Zeile breiter als THEME_WIDTH_HELP", () => {
  const theme = new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 40 }, false);
  const path = "docs/handbuch/kapitel-zwei/abschnitte/einrichtung/ueberblick.md";
  const text = theme.check("✓", "OK", path, 0, "in Ordnung");
  const lines = text.split("\n");
  for (const line of lines) assertEquals([...line].length <= 40, true, text);
  assertEquals(lines[0], "  ✓ docs/handbuch/kapitel-zwei/", text);
  assertEquals(lines.slice(0, -1).map((line) => line.trim()).join("").slice(2), path, text);
  assertEquals(lines[lines.length - 1], "      in Ordnung", text);
});

Deno.test("Fließtext: ein Wort ohne „/“ und „,“ wird mitten im Wort geteilt", () => {
  const theme = new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 20 }, false);
  assertEquals(
    theme.flow([{ text: "a".repeat(50) }], 0, 0),
    `${"a".repeat(20)}\n${"a".repeat(20)}\n${"a".repeat(10)}`,
  );
});

Deno.test("Überschrift: zu breit, dann umbrochen unter der Einrückung der Gruppe", () => {
  const theme = new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 30 }, false);
  assertEquals(
    theme.heading("Abhängige Dokumente: 16 laut .docs-check.conf.sh"),
    "\n  Abhängige Dokumente: 16 laut\n  .docs-check.conf.sh",
  );
});

Deno.test("Ohne wrap bleibt jede Prüfzeile eine Zeile, auch über THEME_WIDTH_HELP", () => {
  const theme = new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 20 }, false, false);
  assertEquals(
    theme.check("✓", "OK", "a.md", 4, "eine lange Beschreibung ohne Umbruch"),
    "  ✓ a.md   eine lange Beschreibung ohne Umbruch",
  );
});

Deno.test("Ohne Farben keine Escape-Folgen, auch nicht aus dem Text selbst", () => {
  const theme = new Theme(CLASSIC, false);
  assertEquals(theme.hint("\x1b[31mmake setup\x1b[0m"), "       make setup");
  assertEquals(plain(theme.row("a", "b")), theme.row("a", "b"));
});

Deno.test("Hinweis von clitheme nur einmal", () => {
  const theme = new Theme({
    ...CLASSIC,
    THEME_NOTICE: "Theme fehlt\nclitheme install",
  }, false);
  assertEquals(theme.notice(), "  ⚠ Theme fehlt\n       clitheme install");
  assertEquals(theme.notice(), "");
});

Deno.test("loadValues liest das JSON des Exports", () => {
  const values = loadValues([
    "deno",
    "eval",
    `console.log(JSON.stringify(${JSON.stringify({ ...CLASSIC, THEME_NAME: "stub" })}))`,
  ]);
  assertEquals(values.THEME_NAME, "stub");
  assertEquals(values.THEME_WIDTH_TARGET, 21);
});

Deno.test("loadValues meldet ein scheiterndes clitheme", () => {
  let message = "";
  try {
    loadValues(["deno", "eval", "Deno.exit(3)"]);
  } catch (error) {
    message = (error as Error).message;
  }
  assertEquals(message.startsWith("clitheme export --json scheiterte"), true, message);
});

// ─── Hilfe wie changelog ──────────────────────────────────────────────────────
//
// Die erwarteten Texte stammen aus ProjectTools (mmit-projecttools 0.16.0, 2026-11-26):
// CHANGELOG_NARROW ist `changelog --help`, die SAMPLE-Texte gibt eine Beispiel-App mit
// HelpFormatter aus projecttools/ui/colors.py und dem format_help von changelog aus, dieselben
// Optionen wie SAMPLE_SPEC (argparse mit usage="sample [options] FILE"). Jeweils mit LANGUAGE=en
// und NO_COLOR, ohne Theme-Datei (Abstände von classic) oder mit THEME_NARROW; die farbige
// Fassung im Pseudo-Terminal.

/** Theme classic mit schmaler Hilfe, breiterem Abstand und zwei Leerzeilen vor Gruppen. */
const THEME_NARROW: ThemeValues = {
  ...CLASSIC,
  THEME_WIDTH_HELP: 60,
  THEME_COLUMN_GAP: 3,
  THEME_GROUP_SPACING: 2,
};

const SAMPLE_SPEC: HelpSpec = {
  usage: "sample [options] FILE",
  description: "Copy release notes into a file.",
  sections: [{
    title: "Options",
    items: [
      { names: ["FILE"], help: "Target file." },
      {
        names: ["-o", "--output"],
        metavar: "OUTPUT",
        help: "Output file inside the current repository, created if it is missing.",
      },
      {
        names: ["--restore"],
        metavar: "FILE",
        help: "Restore the previous state from a backup written by an earlier run.",
      },
      {
        names: ["-x", "--exclude-pattern"],
        metavar: "PATTERN",
        help: "Skip files that match the exclude-pattern, also in sub-folders.",
      },
      { names: ["-q", "--quiet"], help: "Only errors." },
      { names: ["-h", "--help"], help: "Show this help and exit." },
    ],
  }, { title: "Leer", items: [] }],
  epilog: "Examples:\n  sample notes.md\n  sample --restore notes.md.bak\n\n" +
    "Notes:\n  NO_COLOR switches colors off",
};

const CHANGELOG_SPEC: HelpSpec = {
  usage: "changelog (-g | -n | -c) [-o OUTPUT] [-h]",
  description: "Generate a changelog from release tags.",
  sections: [{
    title: "Options",
    items: [
      { names: ["-g", "--generate"], help: "Write the changelog without committing." },
      { names: ["-n", "--dry-run"], help: "Print a preview without writing a file." },
      { names: ["-c", "--commit"], help: "Write and commit the changelog without pushing." },
      {
        names: ["-o", "--output"],
        metavar: "OUTPUT",
        help: "Output file inside the current repository.",
      },
      { names: ["-h", "--help"], help: "Show this help and exit." },
    ],
  }],
  epilog: "Examples:\n  python3 changelog.py --dry-run\n  python3 changelog.py --generate",
};

const SAMPLE = `
usage: sample [options] FILE

Copy release notes into a file.

  Options:
       FILE                   Target file.
       -o | --output OUTPUT   Output file inside the current repository, created if it is missing.
            --restore FILE    Restore the previous state from a backup written by an earlier run.
       -x | --exclude-pattern PATTERN
                              Skip files that match the exclude-pattern, also in sub-folders.
       -q | --quiet           Only errors.
       -h | --help            Show this help and exit.

  Examples:
       sample notes.md
       sample --restore notes.md.bak

  Notes:
       NO_COLOR switches colors off

`;

const SAMPLE_NARROW = `
usage: sample [options] FILE


Copy release notes into a file.


  Options:
       FILE                    Target file.
       -o | --output OUTPUT    Output file inside the
                               current repository, created
                               if it is missing.
            --restore FILE     Restore the previous state
                               from a backup written by an
                               earlier run.
       -x | --exclude-pattern PATTERN
                               Skip files that match the
                               exclude-pattern, also in sub-
                               folders.
       -q | --quiet            Only errors.
       -h | --help             Show this help and exit.


  Examples:
       sample notes.md
       sample --restore notes.md.bak


  Notes:
       NO_COLOR switches colors off

`;

const SAMPLE_NARROW_COLOR = `
usage: sample [options] FILE


Copy release notes into a file.


  \x1b[1;38;5;11mOptions\x1b[0m:
       \x1b[38;5;33mFILE\x1b[0m                    \x1b[38;5;10mTarget file.\x1b[0m
       \x1b[38;5;33m-o | --output OUTPUT\x1b[0m    \x1b[38;5;10mOutput file inside the\x1b[0m
                               \x1b[38;5;10mcurrent repository, created\x1b[0m
                               \x1b[38;5;10mif it is missing.\x1b[0m
       \x1b[38;5;33m     --restore FILE\x1b[0m     \x1b[38;5;10mRestore the previous state\x1b[0m
                               \x1b[38;5;10mfrom a backup written by an\x1b[0m
                               \x1b[38;5;10mearlier run.\x1b[0m
       \x1b[38;5;33m-x | --exclude-pattern PATTERN\x1b[0m
                               \x1b[38;5;10mSkip files that match the\x1b[0m
                               \x1b[38;5;10mexclude-pattern, also in sub-\x1b[0m
                               \x1b[38;5;10mfolders.\x1b[0m
       \x1b[38;5;33m-q | --quiet\x1b[0m            \x1b[38;5;10mOnly errors.\x1b[0m
       \x1b[38;5;33m-h | --help\x1b[0m             \x1b[38;5;10mShow this help and exit.\x1b[0m


  \x1b[1;38;5;11mExamples:\x1b[0m
       \x1b[38;5;10msample notes.md\x1b[0m
       \x1b[38;5;10msample --restore notes.md.bak\x1b[0m


  \x1b[1;38;5;11mNotes:\x1b[0m
       \x1b[38;5;10mNO_COLOR switches colors off\x1b[0m

`;

const CHANGELOG_NARROW = `
usage: changelog (-g | -n | -c) [-o OUTPUT] [-h]


Generate a changelog from release tags.


  Options:
       -g | --generate         Write the changelog without
                               committing.
       -n | --dry-run          Print a preview without
                               writing a file.
       -c | --commit           Write and commit the
                               changelog without pushing.
       -o | --output OUTPUT    Output file inside the
                               current repository.
       -h | --help             Show this help and exit.


  Examples:
       python3 changelog.py --dry-run
       python3 changelog.py --generate

`;

// changelog --help mit WIDTH=0 im Theme: Beschreibungen in 20 Zeichen, die von argparse
// umbrochene Aufrufzeile kommt fertig über usage.
const CHANGELOG_ZERO = `
usage: changelog
       (-g |
       -n |
       -c)
       [-o OUTPUT]
       [-h]

Generate a changelog from release tags.

  Options:
       -g | --generate        Write the changelog
                              without committing.
       -n | --dry-run         Print a preview
                              without writing a
                              file.
       -c | --commit          Write and commit the
                              changelog without
                              pushing.
       -o | --output OUTPUT   Output file inside
                              the current
                              repository.
       -h | --help            Show this help and
                              exit.

  Examples:
       python3 changelog.py --dry-run
       python3 changelog.py --generate

`;

/** Was console.log(theme.help(spec)) ausgibt. */
function printed(theme: Theme, spec: HelpSpec): string {
  return `${theme.help(spec)}\n`;
}

Deno.test("Hilfe ohne Farben wie changelog --help, umbrochen nach THEME_WIDTH_HELP", () => {
  const theme = new Theme(THEME_NARROW, false);
  assertEquals(printed(theme, CHANGELOG_SPEC), CHANGELOG_NARROW);
  assertEquals(printed(theme, SAMPLE_SPEC), SAMPLE_NARROW);
  const usage = "changelog\n       (-g |\n       -n |\n       -c)\n       [-o OUTPUT]\n       [-h]";
  assertEquals(
    printed(new Theme({ ...CLASSIC, THEME_WIDTH_HELP: 0 }, false), { ...CHANGELOG_SPEC, usage }),
    CHANGELOG_ZERO,
  );
});

Deno.test("Hilfe in Farben wie der HelpFormatter von changelog", () => {
  assertEquals(printed(new Theme(THEME_NARROW, true), SAMPLE_SPEC), SAMPLE_NARROW_COLOR);
});

Deno.test("Ohne Theme-Datei liefert clitheme keine Farben: auch erzwungen keine Escape-Folgen, Abstände von classic", () => {
  // Echtes clitheme ohne Theme-Datei; der Cache-Ort ist nicht beschreibbar, export rechnet ohne.
  const missing = "/nonexistent/clitheme-deno-test";
  const theme = Theme.load({
    command: [
      "env",
      "-u",
      "CLI_THEME",
      `XDG_CONFIG_HOME=${missing}`,
      `XDG_CACHE_HOME=${missing}`,
      "clitheme",
      "export",
      "--json",
    ],
    color: true,
  });
  assertEquals(printed(theme, SAMPLE_SPEC), SAMPLE);
  assertEquals(theme.notice().includes("clitheme install"), true, theme.values.THEME_NOTICE);
});

Deno.test("Umbruch wie textwrap: nach Bindestrich, überlanges Wort geteilt", () => {
  assertEquals(
    wrapText("Skip files that match the exclude-pattern, also in sub-folders.", 29).join("|"),
    "Skip files that match the|exclude-pattern, also in sub-|folders.",
  );
  assertEquals(wrapText("ab " + "c".repeat(12), 5).join("|"), "ab cc|ccccc|ccccc");
});

Deno.test("Steuerzeichen in Werten werden ersetzt, ohne Farben auch fremde Farbfolgen", () => {
  const evil = "x\x1b]0;titel\x07 \x1b[2J \x7f \x9b2J \x1b[31mrot\x1b[0m ende";
  // deno-lint-ignore no-control-regex -- gesucht werden genau die Steuerzeichen
  const foreign = /\x1b(?!\[[0-9;]*m)|[\x00-\x08\x0b-\x1a\x1c-\x1f\x7f-\x9f]/;
  const spec: HelpSpec = {
    usage: `app ${evil}`,
    description: evil,
    sections: [{ title: evil, items: [{ names: ["-o"], metavar: evil, help: evil }] }],
  };
  for (const color of [false, true]) {
    const theme = new Theme(CLASSIC, color, false);
    const lines = [
      theme.heading(evil),
      theme.row(evil, evil),
      theme.value(evil, evil),
      theme.status("x", evil, "ERR"),
      theme.hint(evil),
      theme.help(spec),
    ];
    // Bausteine für Texte: ihr Ergebnis geht an style, das fremde Farben ohne Farbe entfernt.
    for (const piece of [theme.inline(evil, "ACCENT"), theme.mark(evil)]) {
      assertEquals(foreign.test(piece), false, JSON.stringify(piece));
    }
    for (const line of lines) {
      assertEquals(foreign.test(line), false, JSON.stringify(line));
      assertEquals(
        plain(line).includes("x�]0;titel� �[2J � �2J rot ende"),
        true,
        JSON.stringify(line),
      );
      if (!color) assertEquals(line.includes("\x1b[31m"), false, JSON.stringify(line));
    }
  }
  assertEquals(new Theme(CLASSIC, false).hint("a\tb\nc"), "       a\tb\nc");
});

Deno.test("Werte aus dem Export: Farbe nur als Farbfolge, Einrückung nur Leerzeichen, Texte ohne Steuerzeichen", () => {
  const theme = new Theme({
    ...CLASSIC,
    THEME_COLOR_GROUP: "\x1b]0;titel\x07",
    THEME_COLOR_HINT: "\x1b[2J",
    THEME_INDENT_GROUP: "\x1b[2J",
    THEME_NOTICE: "Befund \x1b]0;x\x07\nclitheme install",
  }, true);
  assertEquals(theme.heading("Titel"), "\n  Titel");
  assertEquals(theme.hint("Hinweis"), "       Hinweis");
  assertEquals(theme.notice(), "  ⚠ Befund �]0;x�\n       clitheme install");
  assertEquals(theme.code("TARGET"), CLASSIC.THEME_COLOR_TARGET);
  // Breiten: nur ganze Zahlen von 0 bis 999, sonst die Werte von classic
  const expected = new Theme(CLASSIC, false, false);
  for (const bad of [-5, 1e9, 2.5, "abc", null]) {
    const odd = new Theme(
      {
        ...CLASSIC,
        THEME_WIDTH_TARGET: bad,
        THEME_COLUMN_GAP: bad,
        THEME_WIDTH_HELP: bad,
        THEME_GROUP_SPACING: bad,
      } as unknown as ThemeValues,
      false,
      false,
    );
    assertEquals(odd.heading("Titel"), expected.heading("Titel"), String(bad));
    assertEquals(odd.row("opt", "Text"), expected.row("opt", "Text"), String(bad));
  }
});
