<div align="center">

<img src="https://raw.githubusercontent.com/MikeMitterer/python-clitheme/master/docs/images/logo.svg" alt="CLITheme" width="492">

# CLITheme

**One theme file for the colors and spacing of Python, Bash and Make output**

[Example](#example) · [Quick start](#quick-start) · [Theme file](#theme-file) · [Use](#use) · [Development](https://github.com/MikeMitterer/python-clitheme/blob/master/docs/development.md)

English · [Deutsch](README.de.md)

</div>

CLITheme keeps the colors and spacing of command line output in one small
file per theme. Python tools read it through the package `mmit-clitheme`;
Bash scripts and Makefiles get the resolved values from `clitheme export`,
checked by the same rules. The command `clitheme` installs the bundled
themes, prints the path of the chosen one, shows its roles and spacing and
exports them for Bash and Make.

## Contents

- [Example](#example)
- [Features](#features)
- [Quick start](#quick-start)
- [Theme file](#theme-file)
- [Use](#use)
- [Development](#development)
- [License](#license)

## Example

```python
from cli_theme import Output

with Output() as out:
    out.head("Repository")
    out.row("Branch", "master")
    out.row("Status", "clean")
    out.hint("Nothing to commit.")
```

In a terminal the heading, labels and values appear in the colors of the
chosen theme, aligned in two columns. In pipes, with `NO_COLOR` or with
`TERM=dumb` the same text appears without colors and with the same spacing.
At the end of the `with` block a blank line closes the output, so the next
prompt does not stick to it.

[↑ Contents](#contents)

## Features

- **Theme file:** colors for ten roles and seven spacing values as
  `NAME=value` lines, readable by Python, Bash and Make.
- **Nine themes:** classic, ocean, earth, night, mono, sunset, forest, neon
  and shell; `clitheme use` switches between them, `CLI_THEME` overrides
  the choice.
- **Checked reading:** invalid or missing entries are reported with file and
  line; a missing file means no colors and the spacing of classic.
- **rich styles:** the color of each role as a [rich](https://github.com/Textualize/rich)
  style, ready for your own output.
- **Output helpers:** `head()`, `row()` and `hint()` wrap long lines at
  `WIDTH` or the terminal width; `write(..., wrap=False)` keeps a line whole.
- **Help in theme colors:** `ArgumentParser` lays out its help like
  `Output`: headings, options and descriptions in the theme's colors and
  columns, plus sections of your own such as a command list.
- **Closing blank line:** `Output` and `ArgumentParser` end output, help and
  error messages with one blank line.
- **Export for Bash, Make and other languages:** `clitheme export` resolves
  the theme into `THEME_*` variables (escape sequences, indents, widths), as
  shell assignments, a `.mk` file or JSON, and caches them.
- **Deno package:** `@mmit/clitheme` comes with clitheme and prints
  headings, rows, status lines and a `--help` like `changelog` from
  ProjectTools; `clitheme export --deno` names its `mod.ts`.
- **Bash library:** `cli.lib.sh` prints headings, rows, values, hints and
  status lines in the theme, the same functions as in BashLib, without
  BashLib; `clilib-path` names its folder.
- **`clitheme` command:** `install`, `list`, `use`, `path`, `show` and
  `export`, in English or German depending on the locale.
- **Description for AI agents:** `clitheme --skill` prints the commands with
  what they change and when to use them as Markdown, without colors.

[↑ Contents](#contents)

## Quick start

Requirements: Python 3.11 or later and [pipx](https://pipx.pypa.io/).

**Install** from PyPI, then create the theme files:

```bash
pipx install mmit-clitheme
clitheme install
clitheme show
```

`install` creates every missing theme file and leaves existing ones
unchanged, so your own changes stay. **Update:** `pipx upgrade
mmit-clitheme`. If you work on CLITheme itself, install the working copy as
described in the [developer documentation](https://github.com/MikeMitterer/python-clitheme/blob/master/docs/development.md#einrichten);
changes then take effect without reinstalling.

**A specific release from Git:** tags follow the scheme
`vX.Y.Z+YYMMDD.HHMM.hash`, and pipx needs the full tag. This command shows
the latest one; replace `<release-tag>` with it:

```bash
git ls-remote --tags --refs --sort=-v:refname https://github.com/MikeMitterer/python-clitheme.git | head -1
pipx install 'git+https://github.com/MikeMitterer/python-clitheme.git@<release-tag>'
```

To update, run the same `pipx install` with `--force` and the new full tag.

**From 0.5 and earlier (`cli-theme`):** the package was called
`mmit-cli-theme`, the command `cli-theme` and the folder
`~/.config/cli-theme/`. Remove the old package once, then install as above:

```bash
pipx uninstall mmit-cli-theme
```

`cli-theme` stays as a second name for `clitheme`, so existing scripts and
Makefiles keep working. As long as `~/.config/clitheme/` does not exist,
clitheme reads the theme from the old folder and says so in `show` and in
`THEME_NOTICE`; `clitheme install` copies your files into the new folder and
leaves the old one as it is.

A Python project adds the package from PyPI to its dependencies. A package
that is to be published on PyPI itself may only name dependencies from PyPI,
not a Git address:

```toml
dependencies = [
    "mmit-clitheme>=0.9",
]
```

[↑ Contents](#contents)

## Theme file

**Location:** `${XDG_CONFIG_HOME:-~/.config}/clitheme/<name>.theme`.
`clitheme path` prints the location of the chosen theme.

**Choosing a theme:** `clitheme list` shows the templates and your own theme
files and marks the active one; `clitheme use NAME` switches to it for every
new process, without touching your shell:

```bash
clitheme list
clitheme use ocean
```

`use` saves the name in `${XDG_CONFIG_HOME:-~/.config}/clitheme/selected`
and creates the file of a template that is still missing. The name comes
from the environment variable `CLI_THEME` first, then from this saved
choice, else it is `classic`. While `CLI_THEME` is set, `use` still saves
the choice and says that it takes effect only after `unset CLI_THEME`. A
name may contain letters, digits, `-` and `_`; an unknown or invalid name
ends with an error and keeps the previous choice. If the saved choice is
damaged, `show`, `list` and `THEME_NOTICE` report it and `classic`
applies.

**Format:** one `NAME=value` per line, without quotes and without spaces
around `=`, so that Make and Bash can include the file directly. Lines
starting with `#` are comments. A color is a number from 0 to 255, optionally
prefixed with `bold+` or `dim+`; `bold` or `dim` alone are allowed, and an
empty value means the terminal color. The file must contain all entries
except `W_COL`; without it, 12 applies, so older theme files keep working.

| Role | Used for | classic |
|---|---|---|
| `C_HEAD` | Headings and groups | `bold+11` |
| `C_KEY` | Labels in the left column: targets, options, keys | `33` |
| `C_TEXT` | Descriptions in help output | `10` |
| `C_VAL` | Values, commands, paths | `10` |
| `C_HINT` | Hints and secondary text | `dim` |
| `C_ACC` | Emphasis in text: placeholders, allowed values, answers | `14` |
| `C_OK` | Success (✓), accepted, approved | `10` |
| `C_WARN` | Warning, stalled, outdated | `208` |
| `C_ERR` | Error (✗), rejected, conflict | `bold+196` |
| `C_MARK` | Special status: server, origin of a value | `13` |

| Spacing | Meaning | classic |
|---|---|---|
| `I_HEAD` | Indent of a group heading | `2` |
| `I_ROW` | Indent of a row or parameter | `7` |
| `I_HINT` | Indent of hint text | `7` |
| `W_KEY` | Width of the label; a longer label gets its own line | `21` |
| `W_COL` | Grid step: lists (`rows`) widen their first column to a multiple of it when a label is longer than `W_KEY` | `12` |
| `GAP` | Minimum space between label and text | `2` |
| `WIDTH` | Maximum line width in a terminal; `0` = full width | `120` |
| `SPACE` | Blank lines before a group | `1` |

**Without a valid file:** if the file is missing, output has no colors and
uses the spacing of classic. An invalid file is an error that names file,
line and entry; `clitheme show` reports it, while the output helpers fall
back to no colors. The theme folder and the file must not be symbolic links;
CLITheme refuses to read or write through them.

[↑ Contents](#contents)

## Use

**Python:** `Output` writes headings, rows and hints as in the
[example](#example). For your own output, `load_theme()` returns the theme
with its colors and spacing, `styles()` the rich style of each role, and
`rich_style()` converts a single value such as `bold+11` to
`bold color(11)`. Errors are `ThemeError` with a stable `code` and its
`params`, so an application can translate them in its own catalog.

**Rule for all apps: output ends with one blank line.** `Output.finish()`,
or the end of a `with Output() as out:` block, writes exactly one blank line
to each stream that received output (stdout, stderr) and nothing if there
was none. `ArgumentParser` is a drop-in for `argparse.ArgumentParser` whose
help (`-h`, `--help`, `print_help()`) and error messages end the same way;
subparsers inherit it. Machine output such as a path or a command to copy
goes through `print()` instead of `Output` and stays without the blank line,
like `clitheme path`.

**Lines to copy:** a command or path that is part of the output, in the
theme's colors, goes through `out.write(Text(...), wrap=False)`. The line is
never broken, not even when it is wider than the terminal, so it can be
copied in one piece; with `NO_COLOR` it is plain text. It counts as output,
so `finish()` closes with the blank line as usual. `out.row(label, value,
wrap=False)` does the same for the value of a row.

**Lists:** `out.rows(entries)` writes several rows of label and value, all
values in one column. It knows every label beforehand: if one is longer
than `W_KEY`, the first column including `GAP` becomes the smallest multiple
of `W_COL` that fits it, so each value stays on its row and lists line up
with each other. Example: `W_KEY` 21, `W_COL` 12 and a longest label of 31
characters give a column of 36. If that leaves fewer than 20 characters for
the value within `WIDTH` or the terminal width, `rows` uses `W_KEY` like
`row`. A single `row` always uses `W_KEY`.

```python
from cli_theme import ArgumentParser, Output

parser = ArgumentParser(prog="app")
arguments = parser.parse_args()
with Output() as out:
    out.head("Result")
```

**Help in theme colors:** the help of `ArgumentParser` uses the same layout
as `Output`. Group headings such as `options:` appear like `head()`, options
like the label of `row()`, and descriptions start in the same column as a
value of `row()`. An option shows short and long form as `-i | --info`;
without a short form its place stays free, so all long forms line up
(`     --restore FILE`). Option names use `C_KEY`, a metavar such as `FILE`
`C_ACC`, the same layout as BashLib's help for Bash scripts. A label longer
than `W_KEY` gets its own line. In pipes, with `NO_COLOR` or `TERM=dumb` the
columns stay and the colors go; argparse's own colors (Python 3.14) are off.
`add_rows()` adds a section of your own, for example a command list, after
the argument groups and before the epilog. It needs `HelpFormatter` or a
subclass as `formatter_class`; with any other formatter `add_rows()` raises
`TypeError` instead of leaving the section out. The app never reads the
theme itself; with plain `argparse.ArgumentParser`, pass
`formatter_class=HelpFormatter`.

```python
from cli_theme import ArgumentParser

parser = ArgumentParser(prog="app", description="Build and publish.")
parser.add_argument("-o", "--output", metavar="FILE", help="write to FILE")
parser.add_rows("Commands", [("build", "build the package"), ("publish", "upload it")])
arguments = parser.parse_args()
```

```python
from cli_theme import load_theme, styles

theme = load_theme()
indent = " " * theme.spacing["i_row"]
style = styles(theme)["warn"]
```

**Bash and Make:** `clitheme export` reads the chosen theme with the same
rules as Python and sets `THEME_COLOR_*` (GROUP, TARGET, DESC, VALUE, HINT,
ACCENT, SUCCESS, WARNING, DANGER, SERVER) as escape sequences,
`THEME_INDENT_*` (GROUP, TARGET, HINT) as spaces, `THEME_WIDTH_TARGET`,
`THEME_WIDTH_COLUMN` (`W_COL`), `THEME_COLUMN_GAP`, `THEME_WIDTH_HELP` and `THEME_GROUP_SPACING` as numbers,
and `THEME_NAME`, `THEME_SOURCE`, `THEME_ORIGIN` and `THEME_NOTICE`. Without
a valid file the colors stay empty, the spacing is that of classic, and
`THEME_NOTICE` holds the finding and the next step in two lines; the exit
code stays 0. The result is cached under `${XDG_CACHE_HOME:-~/.cache}/clitheme/`
and rebuilt when the theme file, `CLI_THEME`, the choice of `clitheme use`,
the language or the version of clitheme changes, so the next `eval` or
`make` shows a new theme at once. `THEME_ORIGIN` is `CLI_THEME`,
`clitheme use` or `default`.

Bash: `--bash` prints quoted assignments; `eval` runs no code from the
theme file, even with `$(…)` or a backtick in it.

```bash
eval "$(clitheme export --bash)"
printf '%s%sBuild%s\n' "$THEME_INDENT_GROUP" "$THEME_COLOR_GROUP" $'\e[0m'
```

Make: `--make` prints only the path of a `.mk` file in the cache. Include it
optionally, so the Makefile still works without clitheme.

```makefile
-include $(shell clitheme export --make 2>/dev/null)
```

Other languages: `--json` prints one JSON object with the same names;
widths and spacing are numbers, everything else strings. A program starts
clitheme once and keeps its own fallback, no colors and the spacing of
classic, for when clitheme is missing, too old for `--json` or not allowed
to run. In Deno with `deno run --allow-run=clitheme`:

```typescript
const fallback = { THEME_INDENT_GROUP: "  ", THEME_COLOR_GROUP: "", THEME_WIDTH_TARGET: 21 };
let theme: Record<string, string | number> = fallback;
try {
  const result = await new Deno.Command("clitheme", { args: ["export", "--json"] }).output();
  if (result.success) theme = JSON.parse(new TextDecoder().decode(result.stdout));
} catch {
  // clitheme is missing or may not run (--allow-run=clitheme)
}
console.log(`${theme.THEME_INDENT_GROUP}${theme.THEME_COLOR_GROUP}Build\x1b[0m`);
```

**Deno package `@mmit/clitheme`:** clitheme ships a Deno package with the
same output: `Theme.load()` reads the theme through `clitheme export --json`
and has `heading`, `row`, `value`, `status`, `hint` and `help` for a
`--help` laid out like the one of `changelog` from ProjectTools. Without a
terminal, with `NO_COLOR` or without a theme file the lines come without
escape sequences and with the same spacing. `clitheme export --deno` prints
the path of `mod.ts` in the installed version; an import map points the
name at it as a file URL, so characters such as `#` or spaces in the path
stay part of it, without network and without a release:

```sh
deno eval 'import { pathToFileURL } from "node:url";
  const url = pathToFileURL(Deno.args[0]).href;
  console.log(JSON.stringify({ imports: { "@mmit/clitheme": url } }));' \
  "$(clitheme export --deno)" > imports.json
deno run --allow-run=clitheme --import-map=imports.json app.ts
```

```typescript
import { Theme } from "@mmit/clitheme";

const theme = Theme.load();
console.log(theme.help({
  usage: "app [-o OUTPUT] [-h]",
  sections: [{
    title: "Options",
    items: [
      { names: ["-o", "--output"], metavar: "OUTPUT", help: "Output file." },
      { names: ["-h", "--help"], help: "Show this help and exit." },
    ],
  }],
}));
```

**Bash library `cli.lib.sh`:** clitheme ships the theme output for Bash
scripts, the functions known from `cli.lib.sh` in BashLib, but without
BashLib: `printThemeHeading`, `printThemeRow`, `printThemeValue`,
`printThemeOption`, `printThemeExample`, `printThemeHint`, `printThemeStatus`,
`usageLine` and the building blocks `themeStyle`, `themeAccent` and
`themeMark`. Text is printed literally: paths with backslashes, `$(…)` and
control sequences in a value appear as they are, without escaping them
first. Only color sequences written as text (`\x1B[…m`, `\033[…m`,
`\e[…m`) take effect, such as those from `themeAccent` or a palette like
`${YELLOW}…${NC}`. Real control characters in a value, such as the
sequences that set the window title or clear the screen, are replaced by
`�`; line break and tab stay. The Python library and the Deno package do
the same. `themeEscape` is deprecated and returns its text
unchanged; BashLib's `showMenu` is not included. It needs Bash 5. Without a terminal, with
`NO_COLOR` or `TERM=dumb` the lines come without escape sequences; without
clitheme without colors and with the spacing of classic. `clilib-path`
prints the folder of `cli.lib.sh`, in a clone, an installed and an editable
clitheme alike, as plain Bash without Python. If BashLib's `cli.lib.sh` is
already loaded, this one steps back; BashLib's `tools.lib.sh` loaded later
still brings its own palette.

```bash
CLI_LIBS="${CLI_LIBS:-$(clilib-path)}"
if [[ "${__CLITHEME_CLI_LIB__:=""}" == "" ]]; then . "${CLI_LIBS}/cli.lib.sh"; fi

printThemeHeading "Options"
printThemeOption -o --output FILE "Output file"
printThemeStatus ✓ "Report written" OK
```

**Makefile help:** `make.lib.sh`, next to `cli.lib.sh`, has
`showMakeTargets PROJECT FILE…` for `make help`, without BashLib. It prints
a head with the usage line and the project (such as name and version),
then the groups
(`##@ Group`) and targets (`target: ## description`, `##R` and `##D` for
server targets) from the Makefiles; descriptions appear as they are. The
head is English by default and German with a German locale (`LANGUAGE`,
`LC_ALL`, `LC_MESSAGES`, `LANG`, else the system language); its texts sit in
the array `MAKE_TEXTS`, so another language is two more entries. `make info` and
`make hints` use
`printThemeHeading` and `printThemeValue`. `BASH_ENV` loads the library
into every recipe line:

```makefile
SHELL := bash
export PROJECT_NAME := $(notdir $(CURDIR))
export CLI_LIBS := $(shell clilib-path)
export HELP_FILES = $(value MAKEFILE_LIST)
help info hints: export BASH_ENV := $${CLI_LIBS}/make.lib.sh

help: ## Show this help
	@showMakeTargets "$${PROJECT_NAME}" $${HELP_FILES}
```

**Examples:** [examples](https://github.com/MikeMitterer/python-clitheme/blob/master/examples/README.md) holds a small, runnable report
for Bash, Make, TypeScript (Node.js), Deno and Python.

[↑ Contents](#contents)

## Development

Setting up from the checkout, tests and translations are described in the
[developer documentation](https://github.com/MikeMitterer/python-clitheme/blob/master/docs/development.md) (German).

[↑ Contents](#contents)

## License

Copyright © 2026 Michael Mitterer. **MangoLila GmbH** is the provider and
licensor.

CLITheme is licensed under the **[EUPL 1.2](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSE)**, version 1.2 only.
It permits personal and commercial use, changes, redistribution, sale and
hosting without a paid license.

If you redistribute CLITheme or a changed version, or offer it as a network
service, keep the copyright and license notices, mark your changes and
provide the corresponding source under the license's copyleft rules.

The warranty and liability exclusions in EUPL Articles 7 and 8 also apply to
consumers, as far as the law permits. Mandatory rights remain unaffected,
including liability for intent, gross negligence, personal injury and product
liability. No additional guarantee is given.

Contact: **office@MangoLila.at**.

Details: [LICENSE](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSE) · [German license text](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSE.de.txt) ·
[Provider and consumer declaration](https://github.com/MikeMitterer/python-clitheme/blob/master/LICENSING.md)

[↑ Contents](#contents)
