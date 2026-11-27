/**
 * --help-Ausgabe im Theme von clitheme, wie die Hilfe von changelog aus ProjectTools.
 *
 * Vorlage ist HelpFormatter in ProjectTools src/python/projecttools/ui/colors.py (argparse mit
 * RawDescriptionHelpFormatter) samt ScriptArgumentParser in changelog.py: Aufrufzeile,
 * Beschreibung, Abschnitte mit Option · Beschreibung in den Spalten von Theme.row und ein
 * Schlusstext, dessen Zeilen mit „:“ als Überschrift und eingerückte Zeilen als Beispiel
 * erscheinen. Die Beschreibung einer Option bricht wie textwrap in Python um.
 */

import { guard, plain, type Theme } from "./mod.ts";

/** Ein Eintrag der Hilfe: Option („-o“, „--output“) samt Metavariable, oder ein Argument. */
export interface HelpItem {
  /** Namen der Option oder des Arguments; mehrere stehen als „-o | --output“. */
  names: string[];
  /** Platzhalter für den Wert, etwa OUTPUT; ohne Angabe nimmt die Option keinen Wert. */
  metavar?: string;
  /** Beschreibung; lange Texte brechen in der Beschreibungsspalte um. */
  help?: string;
}

/** Abschnitt der Hilfe, etwa „Options“; ohne Einträge entfällt er wie bei argparse. */
export interface HelpSection {
  title: string;
  items: HelpItem[];
}

export interface HelpSpec {
  /**
   * Aufruf ohne „usage: “, etwa `changelog (-g | -n | -c) [-o OUTPUT] [-h]`. Steht wörtlich da,
   * ohne Umbruch: argparse bricht seine selbst erzeugte Aufrufzeile um, hier kommt sie fertig,
   * mehrzeilig mit eingerückten Folgezeilen.
   */
  usage?: string;
  /** Text unter der Aufrufzeile; mehrzeilig wie der Schlusstext. */
  description?: string;
  sections?: HelpSection[];
  /** Schlusstext: Zeilen mit „:“ am Ende als Überschrift, eingerückte als Beispiel. */
  epilog?: string;
}

/** Platz der Kurzform „-x | “; eine Option nur mit Langform steht damit bündig. */
const SHORT_PAD = "     ";

/** Bezeichnung wie _format_action_invocation in colors.py. */
function label(item: HelpItem): string {
  let text = item.names.join(" | ");
  if (item.names.length === 1 && text.startsWith("--")) text = SHORT_PAD + text;
  return item.metavar ? `${text} ${item.metavar}` : text;
}

/**
 * Teilt Text in Stücke wie textwrap in Python: Wörter, Leerraum dazwischen und Teile eines
 * Worts nach einem Bindestrich zwischen Buchstaben („Release-“ „Tags“).
 */
function chunks(text: string): string[] {
  const result: string[] = [];
  for (const part of text.split(/(\s+)/)) {
    if (!part) continue;
    if (/^\s/.test(part)) result.push(part);
    else result.push(...part.split(/(?<=\p{L}{2}-)(?=\p{L}-?\p{L})/u));
  }
  return result;
}

/**
 * Zeilen von höchstens `width` Zeichen wie textwrap.wrap: Leerraum wird zu einem Leerzeichen,
 * gebrochen wird an Leerzeichen und nach Bindestrichen; ein Wort länger als die Zeile wird
 * geteilt, bevorzugt nach einem Bindestrich.
 */
export function wrapText(text: string, width: number): string[] {
  const pending = chunks(text.replace(/\s+/g, " ").trim()).reverse();
  const lines: string[] = [];
  const length = (chunk: string) => [...chunk].length;
  while (pending.length) {
    const line: string[] = [];
    let used = 0;
    if (lines.length && pending[pending.length - 1].trim() === "") pending.pop();
    while (pending.length && used + length(pending[pending.length - 1]) <= width) {
      const chunk = pending.pop()!;
      line.push(chunk);
      used += length(chunk);
    }
    if (pending.length && length(pending[pending.length - 1]) > width) {
      const chars = [...pending.pop()!];
      const room = Math.max(1, width - used);
      let end = room;
      const hyphen = chars.slice(0, room).lastIndexOf("-");
      if (hyphen > 0 && chars.slice(0, hyphen).some((char) => char !== "-")) end = hyphen + 1;
      line.push(chars.slice(0, end).join(""));
      pending.push(chars.slice(end).join(""));
    }
    if (line.length && line[line.length - 1].trim() === "") line.pop();
    if (line.length) lines.push(line.join(""));
  }
  return lines;
}

/** Text ohne Rolle: Steuerzeichen entschärft, fremde Farbfolgen nur mit Farben. */
function raw(theme: Theme, value: string): string {
  return theme.color ? guard(value) : plain(guard(value));
}

/** Freier Text wie _format_text in colors.py: mehrzeilig mit Überschriften und Beispielen. */
function text(theme: Theme, value: string): string {
  if (!value.includes("\n")) return raw(theme, value);
  const { THEME_INDENT_GROUP, THEME_INDENT_TARGET } = theme.values;
  return value.split("\n").map((line) => {
    if (line.endsWith(":") && !line.startsWith(" ")) {
      return THEME_INDENT_GROUP + theme.style(line, "GROUP");
    }
    if (line.startsWith("  ")) return THEME_INDENT_TARGET + theme.style(line.trim(), "SUCCESS");
    return raw(theme, line);
  }).join("\n");
}

/** Zeile einer Option oder eines Arguments, die Beschreibung umbrochen unter ihrer Spalte. */
function item(theme: Theme, entry: HelpItem): string {
  const values = theme.values;
  const gap = Math.max(1, Number(values.THEME_COLUMN_GAP) || 0);
  const column = values.THEME_INDENT_TARGET.length + Number(values.THEME_WIDTH_TARGET) + gap;
  // Wie der HelpFormatter von changelog: nach THEME_WIDTH_HELP, nicht nach dem Terminal, auch
  // in Pipes; mindestens 20 Zeichen, so auch bei WIDTH=0.
  const width = Math.max(20, (Number(values.THEME_WIDTH_HELP) || 0) - column);
  const [first = "", ...rest] = wrapText(entry.help ?? "", width);
  return [
    theme.row(label(entry), first),
    ...rest.map((line) => " ".repeat(column) + theme.style(line, "DESC")),
  ].join("\n");
}

/**
 * Die ganze Hilfe zum Ausgeben mit console.log: davor eine Leerzeile, danach eine, wie bei
 * changelog. Zwischen den Blöcken stehen THEME_GROUP_SPACING Leerzeilen.
 */
export function formatHelp(theme: Theme, spec: HelpSpec): string {
  const blocks: string[] = [];
  if (spec.usage) blocks.push(`usage: ${raw(theme, spec.usage)}`);
  if (spec.description) blocks.push(text(theme, spec.description));
  for (const section of spec.sections ?? []) {
    if (!section.items.length) continue;
    const heading = theme.values.THEME_INDENT_GROUP + theme.style(section.title, "GROUP") + ":";
    blocks.push([heading, ...section.items.map((entry) => item(theme, entry))].join("\n"));
  }
  if (spec.epilog) blocks.push(text(theme, spec.epilog));
  const spacing = Math.max(0, Number(theme.values.THEME_GROUP_SPACING) || 0);
  const body = blocks.map((block) => block.replace(/^\n+|\n+$/g, "")).join("\n\n");
  return `\n${body.replace(/\n{2,}/g, "\n".repeat(spacing + 1))}\n`;
}
