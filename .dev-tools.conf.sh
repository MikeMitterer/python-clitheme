#!/usr/bin/env bash
# Entwicklungswerkzeuge, die dieses Projekt über pipx braucht, im Format von devtools
# (README, Abschnitt Config file): je Werkzeug NAME_PACKAGE, NAME_TAG, NAME_SOURCE und
# optional NAME_LABEL und NAME_EDITABLE. Das Makefile bindet die Datei mit include ein; Bash
# kann sie sourcen. Deshalb NAME=wert ohne Anführungszeichen und ohne Leerzeichen um das =.
# shellcheck disable=SC2034  # vom Makefile gelesen

# DevTools selbst (devtools status|check|command), im Makefile aufgerufen mit pipx run.
DEVTOOLS_TAG=v0.3.0+261102.1831.3723d

# ProjectTools (docs-check, repo-status, changelog, repo-info; tag-version ab v0.7.0). pipx braucht
# den vollen Release-Tag; die Mindestversion ist dessen SemVer-Teil (make info, make hints).
PROJECTTOOLS_PACKAGE=mmit-projecttools
PROJECTTOOLS_LABEL=ProjectTools
PROJECTTOOLS_TAG=v0.7.0+261107.2039.6c4f8
PROJECTTOOLS_SOURCE=git+https://github.com/MikeMitterer/bash-ProjectTools.git

# BashLib (make.lib.sh für help, info, hints, version und tags ab v0.8.0; tag-version verlangt
# ab v0.3.0). Wer BashLib selbst ändert, installiert die Arbeitskopie mit pipx install -e; dann
# gilt die Version dort.
BASHLIB_PACKAGE=mmit-bashlib
BASHLIB_LABEL=BashLib
BASHLIB_TAG=v0.8.0+261107.1105.c9a53
BASHLIB_SOURCE=git+https://github.com/MikeMitterer/bash-lib.git
