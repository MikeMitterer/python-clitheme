#!/usr/bin/env bash
# A short build report in the colors and spacing of the chosen clitheme theme.
# It shows headings, rows, status lines in all colors, a list and a hint.
#
# Run:  bash report.sh
# Needs the command clitheme (pipx install mmit-clitheme). Without it the
# report still appears, without colors and with the default spacing.
set -euo pipefail

# Defaults for a missing clitheme: no colors, the spacing of the theme classic.
THEME_NAME="none"
THEME_INDENT_GROUP="  "
THEME_INDENT_TARGET="       "
THEME_INDENT_HINT="       "
THEME_WIDTH_TARGET=21
THEME_WIDTH_COLUMN=12
THEME_COLUMN_GAP=2
THEME_GROUP_SPACING=1
THEME_COLOR_GROUP="" THEME_COLOR_TARGET="" THEME_COLOR_DESC="" THEME_COLOR_VALUE=""
THEME_COLOR_HINT="" THEME_COLOR_ACCENT="" THEME_COLOR_SUCCESS="" THEME_COLOR_WARNING=""
THEME_COLOR_DANGER="" THEME_COLOR_SERVER=""

# clitheme export --bash prints quoted assignments such as
# THEME_COLOR_GROUP=$'\e[1;38;5;11m'; eval sets them in this script.
if command -v clitheme >/dev/null; then
    eval "$(clitheme export --bash)"
fi

# Colors only in a terminal and without NO_COLOR (https://no-color.org).
RESET=$'\e[0m'
if [[ -n "${NO_COLOR+set}" || ! -t 1 ]]; then
    for name in GROUP TARGET DESC VALUE HINT ACCENT SUCCESS WARNING DANGER SERVER; do
        printf -v "THEME_COLOR_$name" '%s' ""
    done
    RESET=""
fi

# paint COLOR TEXT: TEXT in COLOR, then back to the terminal color.
paint() {
    if [[ -n "$1" ]]; then printf '%s%s%s' "$1" "$2" "$RESET"; else printf '%s' "$2"; fi
}

# Heading of a group; before every heading but the first THEME_GROUP_SPACING blank lines.
groups=0
heading() {
    if (( groups++ > 0 )); then
        for (( i = 0; i < THEME_GROUP_SPACING; i++ )); do echo; done
    fi
    printf '%s%s\n' "$THEME_INDENT_GROUP" "$(paint "$THEME_COLOR_GROUP" "$1")"
}

# row LABEL VALUE [VALUE_COLOR [WIDTH]]: label in the first column, WIDTH wide
# (default THEME_WIDTH_TARGET), then the value after THEME_COLUMN_GAP spaces.
row() {
    local width=${4:-$THEME_WIDTH_TARGET}
    printf '%s%s%*s%s\n' "$THEME_INDENT_TARGET" \
        "$(paint "$THEME_COLOR_TARGET" "$(printf '%-*s' "$width" "$1")")" \
        "$THEME_COLUMN_GAP" "" "$(paint "${3-$THEME_COLOR_VALUE}" "$2")"
}

# Width of the first column for a list: THEME_WIDTH_TARGET, or for a longer
# label the smallest multiple of THEME_WIDTH_COLUMN that fits label and gap,
# so lists line up with each other.
list_width() {
    local longest=0 label
    for label in "$@"; do (( ${#label} > longest )) && longest=${#label}; done
    if (( longest <= THEME_WIDTH_TARGET )); then
        echo "$THEME_WIDTH_TARGET"
    else
        local step=$THEME_WIDTH_COLUMN gap=$THEME_COLUMN_GAP
        echo $(( (longest + gap + step - 1) / step * step - gap ))
    fi
}

# status COLOR SYMBOL TEXT: one line such as "✓ Tests passed".
status() {
    printf '%s%s\n' "$THEME_INDENT_TARGET" "$(paint "$1" "$2 $3")"
}

hint() {
    printf '%s%s\n' "$THEME_INDENT_HINT" "$(paint "$THEME_COLOR_HINT" "$1")"
}

heading "Build"
row "Project" "demo"
row "Theme" "$THEME_NAME" "$THEME_COLOR_ACCENT"
row "Server" "build-01" "$THEME_COLOR_SERVER"
hint "Finished in 2 seconds."

heading "Checks"
status "$THEME_COLOR_SUCCESS" "✓" "Tests passed"
status "$THEME_COLOR_WARNING" "!" "2 options are deprecated"
status "$THEME_COLOR_DANGER" "✗" "Upload failed: no network"

heading "Files"
width=$(list_width "dist/demo-1.0.0.tar.gz" "dist/demo-1.0.0-py3-none-any.whl")
row "dist/demo-1.0.0.tar.gz" "Source archive" "$THEME_COLOR_DESC" "$width"
row "dist/demo-1.0.0-py3-none-any.whl" "Wheel for every platform" "$THEME_COLOR_DESC" "$width"

# Output ends with one blank line, so the next prompt does not stick to it.
echo
