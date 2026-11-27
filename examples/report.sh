#!/usr/bin/env bash
# A short build report in the colors and spacing of the chosen clitheme theme.
# It shows headings, rows, status lines in all colors, a list and a hint,
# all through cli.lib.sh, the Bash library that comes with clitheme.
#
# Run:  bash report.sh
# Needs Bash 5 and clitheme (pipx install mmit-clitheme), which brings the
# library and clilib-path, the command that names its folder.
set -euo pipefail

if ! CLI_LIBS="${CLI_LIBS:-$(clilib-path)}"; then
    echo "clilib-path is missing: pipx install mmit-clitheme" >&2
    exit 1
fi
# shellcheck source=/dev/null  # the folder comes from clilib-path
. "${CLI_LIBS}/cli.lib.sh"

printThemeHeading "Build"
printThemeValue "Project" "demo"
printThemeRow "Theme" "$(themeAccent "${THEME_NAME}")"
printThemeRow "Server" "$(themeMark "build-01")"
printThemeHint "Finished in 2 seconds."

printThemeHeading "Checks"
printThemeStatus "✓" "Tests passed" OK
printThemeStatus "!" "2 options are deprecated" WARN
printThemeStatus "✗" "Upload failed: no network" ERR

# A list: the third argument widens the first column so the longest label fits.
printThemeHeading "Files"
longest="dist/demo-1.0.0-py3-none-any.whl"
extra=$(( ${#longest} > THEME_WIDTH_TARGET ? ${#longest} - THEME_WIDTH_TARGET : 0 ))
printThemeRow "dist/demo-1.0.0.tar.gz" "Source archive" "${extra}"
printThemeRow "${longest}" "Wheel for every platform" "${extra}"

# Output ends with one blank line, so the next prompt does not stick to it.
echo
