#!/usr/bin/env bash
# Entwicklungswerkzeuge, die dieses Projekt über pipx braucht, im Format von devtools
# (README, Abschnitt Config file): je Werkzeug NAME_PACKAGE, NAME_TAG, NAME_SOURCE und
# optional NAME_LABEL und NAME_EDITABLE. Das Makefile bindet die Datei mit include ein; Bash
# kann sie sourcen. Deshalb NAME=wert ohne Anführungszeichen und ohne Leerzeichen um das =.
# shellcheck disable=SC2034  # vom Makefile gelesen

# DevTools selbst (build-check ab v0.8.0; kaputte Venvs in .tools/ nach einem Python-Wechsel
# baut install ab v0.13.0 neu, T-65): Das Makefile ruft das einmal je Rechner installierte
# devtools auf (Starter); weicht dessen Version von DEVTOOLS_TAG ab, gibt es an diesen Tag aus
# DEVTOOLS_SOURCE weiter.
DEVTOOLS_TAG=v0.13.0+261126.2007.62d3a
DEVTOOLS_SOURCE=git+https://github.com/MikeMitterer/python-devtools.git

# ProjectTools (docs-check, repo-status, changelog, repo-info; tag-version ab v0.7.0, SKILLS in
# docs-check ab v0.13.0). pipx braucht den vollen Release-Tag; die Mindestversion ist dessen
# SemVer-Teil (make info).
PROJECTTOOLS_PACKAGE=mmit-projecttools
PROJECTTOOLS_LABEL=ProjectTools
PROJECTTOOLS_TAG=v0.15.1+261124.2015.acbac
PROJECTTOOLS_SOURCE=git+https://github.com/MikeMitterer/bash-ProjectTools.git

# BashLib (make.lib.sh für help, info, hints, version und tags ab v0.8.0; tag-version verlangt
# ab v0.3.0; bashlib-path ohne Python-Starter ab v0.17.0, übersteht so einen Python-Wechsel,
# T-65). Wer BashLib selbst ändert, installiert die Arbeitskopie mit pipx install -e; dann gilt
# die Version dort.
BASHLIB_PACKAGE=mmit-bashlib
BASHLIB_LABEL=BashLib
BASHLIB_TAG=v0.18.0+261126.1918.612e2
BASHLIB_SOURCE=git+https://github.com/MikeMitterer/bash-lib.git
