// A short build report in the colors and spacing of the chosen clitheme theme.
//
// Run:  deno run --allow-run=clitheme report.deno.ts
// Needs Deno 2 and the command clitheme (pipx install mmit-clitheme).
// --allow-run=clitheme lets the script start clitheme and nothing else.
// Without clitheme the report still appears, without colors and with the
// default spacing.

type Theme = Record<string, string | number>;

// Defaults for a missing clitheme: no colors, the spacing of the theme classic.
const fallback: Theme = {
  THEME_INDENT_GROUP: "  ",
  THEME_INDENT_TARGET: "       ",
  THEME_INDENT_HINT: "       ",
  THEME_WIDTH_TARGET: 21,
  THEME_COLUMN_GAP: 2,
  THEME_COLOR_GROUP: "",
  THEME_COLOR_TARGET: "",
  THEME_COLOR_VALUE: "",
  THEME_COLOR_HINT: "",
};

// clitheme export --json prints all THEME_* values as one JSON object.
async function loadTheme(): Promise<Theme> {
  try {
    const result = await new Deno.Command("clitheme", {
      args: ["export", "--json"],
    }).output();
    if (result.success) {
      return {
        ...fallback,
        ...JSON.parse(new TextDecoder().decode(result.stdout)),
      };
    }
  } catch {
    // clitheme is missing or may not run (--allow-run=clitheme)
  }
  return fallback;
}

const theme = await loadTheme();

// Colors only in a terminal and without NO_COLOR (https://no-color.org).
// Deno.noColor reads NO_COLOR without asking for --allow-env.
const useColor = Deno.stdout.isTerminal() && !Deno.noColor;
const color = (name: string, text: string): string =>
  useColor && theme[name] ? `${theme[name]}${text}\x1b[0m` : text;

function heading(text: string): void {
  console.log(`${theme.THEME_INDENT_GROUP}${color("THEME_COLOR_GROUP", text)}`);
}

// Label in the first column, THEME_WIDTH_TARGET wide, then the value.
function row(label: string, value: string): void {
  const padded = label.padEnd(Number(theme.THEME_WIDTH_TARGET));
  const gap = " ".repeat(Number(theme.THEME_COLUMN_GAP));
  console.log(
    `${theme.THEME_INDENT_TARGET}${color("THEME_COLOR_TARGET", padded)}${gap}` +
      color("THEME_COLOR_VALUE", value),
  );
}

function hint(text: string): void {
  console.log(`${theme.THEME_INDENT_HINT}${color("THEME_COLOR_HINT", text)}`);
}

heading("Build");
row("Project", "demo");
row("Version", "1.0.0");
hint("Finished in 2 seconds.");
// Output ends with one blank line, so the next prompt does not stick to it.
console.log();
