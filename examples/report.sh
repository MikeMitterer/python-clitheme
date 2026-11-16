#!/usr/bin/env bash
# A short build report in the colors and spacing of the chosen clitheme theme.
#
# Run:  bash report.sh
# Needs the command clitheme (pipx install mmit-clitheme). Without it the
# report still appears, without colors and with the default spacing.
set -euo pipefail

# Defaults for a missing clitheme: no colors, the spacing of the theme classic.
THEME_INDENT_GROUP="  "
THEME_INDENT_TARGET="       "
THEME_INDENT_HINT="       "
THEME_WIDTH_TARGET=21
THEME_COLUMN_GAP=2
THEME_COLOR_GROUP="" THEME_COLOR_TARGET="" THEME_COLOR_VALUE="" THEME_COLOR_HINT=""

# clitheme export --bash prints quoted assignments such as
# THEME_COLOR_GROUP=$'\e[1;38;5;11m'; eval sets them in this script.
if command -v clitheme >/dev/null; then
    eval "$(clitheme export --bash)"
fi

# Colors only in a terminal and without NO_COLOR (https://no-color.org).
RESET=$'\e[0m'
if [[ -n "${NO_COLOR+set}" || ! -t 1 ]]; then
    THEME_COLOR_GROUP="" THEME_COLOR_TARGET="" THEME_COLOR_VALUE="" THEME_COLOR_HINT=""
    RESET=""
fi

GAP=$(printf '%*s' "$THEME_COLUMN_GAP" "")

heading() {
    printf '%s%s%s%s\n' "$THEME_INDENT_GROUP" "$THEME_COLOR_GROUP" "$1" "$RESET"
}

# Label in the first column, THEME_WIDTH_TARGET wide, then the value.
row() {
    printf '%s%s%-*s%s%s%s%s%s\n' "$THEME_INDENT_TARGET" \
        "$THEME_COLOR_TARGET" "$THEME_WIDTH_TARGET" "$1" "$RESET" \
        "$GAP" "$THEME_COLOR_VALUE" "$2" "$RESET"
}

hint() {
    printf '%s%s%s%s\n' "$THEME_INDENT_HINT" "$THEME_COLOR_HINT" "$1" "$RESET"
}

heading "Build"
row "Project" "demo"
row "Version" "1.0.0"
hint "Finished in 2 seconds."
# Output ends with one blank line, so the next prompt does not stick to it.
echo
