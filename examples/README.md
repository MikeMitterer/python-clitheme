# Examples

Each example prints the same short build report in the colors and spacing
of the chosen [clitheme](../README.md) theme:

```text
  Build
       Project                demo
       Version                1.0.0
       Finished in 2 seconds.
```

All examples need the command `clitheme` (`pipx install mmit-clitheme`),
the Python example the package `mmit-clitheme` itself. Pick a theme with
`clitheme use ocean` or for one run with `CLI_THEME=ocean`. Without
`clitheme` the report still appears, without colors and with the spacing of
the theme classic. With `NO_COLOR` set the same text appears without
colors.

| Example | Needs | Run in this folder |
| --- | --- | --- |
| [Bash](report.sh) | Bash | `bash report.sh` |
| [Makefile](Makefile) | GNU Make | `make report` |
| [TypeScript](report.node.ts) | Node.js 22.18 or newer | `node report.node.ts` |
| [Deno](report.deno.ts) | Deno 2 | `deno run --allow-run=clitheme report.deno.ts` |
| [Python](report.py) | Python 3.11 or newer | `python3 report.py` |

## How they read the theme

- **Python** uses `Output` from the package; it reads the theme by itself.
- **Bash** runs `eval "$(clitheme export --bash)"` and gets the theme as
  `THEME_*` variables.
- **Make** includes the file that `clitheme export --make` names. Make
  cannot tell whether its output goes to a terminal, so set `NO_COLOR` for
  plain output in a pipe or log.
- **TypeScript and Deno** start `clitheme export --json` once and read the
  JSON object. There is no separate package for them.

Bash, TypeScript and Deno write colors only to a terminal; in a pipe the
text stays plain.
