# Examples

Each example prints the same short build report in the colors and spacing
of the chosen [clitheme](../README.md) theme:

```text
  Build
       Project                demo
       Theme                  ocean
       Server                 build-01
       Finished in 2 seconds.

  Checks
       ✓ Tests passed
       ! 2 options are deprecated
       ✗ Upload failed: no network

  Files
       dist/demo-1.0.0.tar.gz              Source archive
       dist/demo-1.0.0-py3-none-any.whl    Wheel for every platform
```

It uses every part of a theme:

- **Colors:** headings, labels and values, the theme name as an accent,
  the server in its own color, a hint, status lines for success, warning
  and error, and descriptions in the list.
- **Spacing:** the indents of headings, rows and hints, the label width,
  the gap and the blank lines between groups.
- **Lists:** a label longer than the label width makes the first column of
  the list a multiple of the column width (`W_COL`), so lists line up with
  each other.
- **End:** the output ends with one blank line, so the next prompt does
  not stick to it.

All examples need clitheme (`pipx install mmit-clitheme`). Bash, Make,
TypeScript and Deno only need its commands `clitheme` and `clilib-path`.

The Python example needs the package `mmit-clitheme` in the Python that
runs it. pipx installs it into a Python of its own, so a plain `python3`
does not see it and stops with `No module named 'rich'`. The command in the
table runs the report with the Python of pipx; in a venv that has the
package, `python report.py` is enough.

Pick a theme with
`clitheme use ocean` or for one run with `CLI_THEME=ocean`. Without
`clitheme` the TypeScript, Deno and Python reports still appear, without
colors and with the spacing of the theme classic; Bash and Make need it,
because their libraries come with clitheme. With `NO_COLOR` set the same
text appears without colors.

| Example | Needs | Run in this folder |
| --- | --- | --- |
| [Bash](report.sh) | Bash 5 | `bash report.sh` |
| [Makefile](Makefile) | GNU Make, Bash 5 | `make report`, `make help`, `make info`, `make hints` |
| [TypeScript](report.node.ts) | Node.js 22.18 or newer | `node report.node.ts` |
| [Deno](report.deno.ts) | Deno 2 | `deno run --allow-run=clitheme report.deno.ts` |
| [Python](report.py) | clitheme installed with pipx | `"$(pipx environment --value PIPX_LOCAL_VENVS)/mmit-clitheme/bin/python" report.py` |

## How they read the theme

- **Python** uses `Output` from the package; it reads the theme by itself.
- **Bash** sources `cli.lib.sh`, the Bash library of clitheme, from the
  folder that `clilib-path` names, and prints with `printThemeHeading`,
  `printThemeValue`, `printThemeRow`, `printThemeStatus` and
  `printThemeHint`. The third argument of `printThemeRow` widens the first
  column for the list.
- **Make** loads `make.lib.sh` (with `cli.lib.sh`) into every recipe line
  through `BASH_ENV`, so one recipe line prints one line. `make help` lists
  the targets with `showMakeTargets`, with the project and its version in
  the head and the server targets (`##R`, `##D`) in the server and danger
  colors; they only print a note. `make info` shows the settings and
  `make hints` tips, both with `printThemeHeading` and `printThemeValue`.
  The theme is read once per make run (`CLITHEME_EXPORT`).
- **TypeScript and Deno** start `clitheme export --json` once and read the
  JSON object. There is no separate package for them.

Bash and Make lay out the report like the libraries do: status lines at the
indent of the headings, and a label longer than the label width on its own
line unless the first column is widened (Bash does that for the list).

All examples write colors only to a terminal; in a pipe the text stays
plain.
