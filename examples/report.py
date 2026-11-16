"""A short build report in the colors and spacing of the chosen clitheme theme.

Run:  python3 report.py
Needs the package mmit-clitheme (pipx install mmit-clitheme, or pip install it
into your venv).
"""

from cli_theme import Output

# Output reads the theme by itself. In a pipe, with NO_COLOR or TERM=dumb
# the same text appears without colors. The end of the with block writes
# one blank line, so the next prompt does not stick to the output.
with Output() as out:
    out.head("Build")
    out.row("Project", "demo")
    out.row("Version", "1.0.0")
    out.hint("Finished in 2 seconds.")
