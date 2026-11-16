// A short build report in the colors and spacing of the chosen clitheme theme.
// It shows headings, rows, status lines in all colors, a list and a hint.
//
// Run:  node report.node.ts
// Needs Node.js 22.18 or newer (runs TypeScript directly) and the command
// clitheme (pipx install mmit-clitheme). Without clitheme the report still
// appears, without colors and with the default spacing.

import { execFileSync } from "node:child_process";

type Theme = Record<string, string | number>;

// Defaults for a missing clitheme: no colors, the spacing of the theme classic.
const fallback: Theme = {
  THEME_NAME: "none",
  THEME_INDENT_GROUP: "  ",
  THEME_INDENT_TARGET: "       ",
  THEME_INDENT_HINT: "       ",
  THEME_WIDTH_TARGET: 21,
  THEME_WIDTH_COLUMN: 12,
  THEME_COLUMN_GAP: 2,
  THEME_GROUP_SPACING: 1,
};

// clitheme export --json prints all THEME_* values as one JSON object.
function loadTheme(): Theme {
  try {
    const json = execFileSync("clitheme", ["export", "--json"], {
      encoding: "utf8",
    });
    return { ...fallback, ...JSON.parse(json) };
  } catch {
    return fallback; // clitheme is missing or failed
  }
}

const theme = loadTheme();

// Colors only in a terminal and without NO_COLOR (https://no-color.org).
const useColor = process.stdout.isTTY && process.env.NO_COLOR === undefined;

// paint(color, text): text in the color THEME_COLOR_<color>, then back to the
// terminal color. Without a color the text stays plain.
function paint(color: string, text: string): string {
  const code = useColor ? theme[`THEME_COLOR_${color}`] : "";
  return code ? `${code}${text}\x1b[0m` : text;
}

// Heading of a group; before every heading but the first THEME_GROUP_SPACING blank lines.
let groups = 0;
function heading(text: string): void {
  if (groups++ > 0) {
    for (let i = 0; i < Number(theme.THEME_GROUP_SPACING); i++) console.log();
  }
  console.log(`${theme.THEME_INDENT_GROUP}${paint("GROUP", text)}`);
}

// Label in the first column, width wide (default THEME_WIDTH_TARGET), then
// the value after THEME_COLUMN_GAP spaces in the color valueColor.
function row(
  label: string,
  value: string,
  valueColor = "VALUE",
  width = Number(theme.THEME_WIDTH_TARGET),
): void {
  const gap = " ".repeat(Number(theme.THEME_COLUMN_GAP));
  console.log(
    `${theme.THEME_INDENT_TARGET}${paint("TARGET", label.padEnd(width))}${gap}${
      paint(valueColor, value)
    }`,
  );
}

// Width of the first column for a list: THEME_WIDTH_TARGET, or for a longer
// label the smallest multiple of THEME_WIDTH_COLUMN that fits label and gap,
// so lists line up with each other.
function listWidth(labels: string[]): number {
  const longest = Math.max(...labels.map((label) => label.length));
  const [width, step, gap] = [
    theme.THEME_WIDTH_TARGET,
    theme.THEME_WIDTH_COLUMN,
    theme.THEME_COLUMN_GAP,
  ].map(Number);
  return longest <= width
    ? width
    : Math.ceil((longest + gap) / step) * step - gap;
}

// One line such as "✓ Tests passed" in the given color.
function status(color: string, text: string): void {
  console.log(`${theme.THEME_INDENT_TARGET}${paint(color, text)}`);
}

function hint(text: string): void {
  console.log(`${theme.THEME_INDENT_HINT}${paint("HINT", text)}`);
}

heading("Build");
row("Project", "demo");
row("Theme", String(theme.THEME_NAME), "ACCENT");
row("Server", "build-01", "SERVER");
hint("Finished in 2 seconds.");

heading("Checks");
status("SUCCESS", "✓ Tests passed");
status("WARNING", "! 2 options are deprecated");
status("DANGER", "✗ Upload failed: no network");

heading("Files");
const steps: [string, string][] = [
  ["dist/demo-1.0.0.tar.gz", "Source archive"],
  ["dist/demo-1.0.0-py3-none-any.whl", "Wheel for every platform"],
];
const width = listWidth(steps.map(([label]) => label));
for (const [label, text] of steps) row(label, text, "DESC", width);

// Output ends with one blank line, so the next prompt does not stick to it.
console.log();
