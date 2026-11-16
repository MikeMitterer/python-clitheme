// A short build report in the colors and spacing of the chosen clitheme theme.
//
// Run:  node report.node.ts
// Needs Node.js 22.18 or newer (runs TypeScript directly) and the command
// clitheme (pipx install mmit-clitheme). Without clitheme the report still
// appears, without colors and with the default spacing.

import { execFileSync } from "node:child_process";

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
