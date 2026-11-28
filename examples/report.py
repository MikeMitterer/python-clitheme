"""A short build report in the colors and spacing of the chosen clitheme theme.
It shows headings, rows, status lines in all colors, a list and a hint.

Needs the package mmit-clitheme in the Python that runs this file. pipx installs
it into a Python of its own, which also brings rich; run the report with it:

    "$(pipx environment --value PIPX_LOCAL_VENVS)/mmit-clitheme/bin/python" report.py

A plain python3 sees the package only when it is installed there, for example
in a venv of your project.
"""

from rich.text import Text

from cli_theme import Output

# Output reads the theme by itself. In a pipe, with NO_COLOR or TERM=dumb
# the same text appears without colors. The end of the with block writes
# one blank line, so the next prompt does not stick to the output.
with Output() as out:
    # out.styles holds the rich style of each role: head, key, text, val,
    # hint, acc, ok, warn, err and mark.
    style = out.styles

    def status(role: str, line: str) -> None:
        """One line such as "✓ Tests passed" in the color of role."""
        out.write(Text(out.indent("i_row")) + Text(line, style=style[role]))

    # head() puts the blank lines of SPACE before every heading but the first.
    out.head("Build")
    out.row("Project", "demo")
    theme = out.theme.path.stem if out.theme.found else "none"
    out.row("Theme", Text(theme, style=style["acc"]))
    out.row("Server", Text("build-01", style=style["mark"]))
    out.hint("Finished in 2 seconds.")

    out.head("Checks")
    status("ok", "✓ Tests passed")
    status("warn", "! 2 options are deprecated")
    status("err", "✗ Upload failed: no network")

    # rows() makes the first column wider for a long label, as a multiple of
    # W_COL, so lists line up with each other.
    out.head("Files")
    out.rows(
        [
            ("dist/demo-1.0.0.tar.gz", Text("Source archive", style=style["text"])),
            (
                "dist/demo-1.0.0-py3-none-any.whl",
                Text("Wheel for every platform", style=style["text"]),
            ),
        ]
    )
