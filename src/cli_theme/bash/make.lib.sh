#!/usr/bin/env bash
# Schon geladen; eigener Name, damit make.lib.sh aus BashLib daneben laden kann.
[[ -z "${__CLITHEME_MAKE_LIB__:-}" ]] || return 0
__CLITHEME_MAKE_LIB__="make.lib.sh"

#------------------------------------------------------------------------------
# Hilfe für Makefiles im CLI-Theme: showMakeTargets gibt einen Kopf (etwa Projektname
# und Version) und die Gruppen und Targets aus den Makefiles aus. Am Terminal mit Farben, in einer Pipe
# und mit NO_COLOR ohne.
#
# Übernommen aus BashLib src/make.lib.sh (v0.19.0), ohne BashLib (Konzept
# docs/konzepte/ausgabefunktionen.md): Die Lib liest keine Version und ersetzt keine
# Platzhalter; den Kopf übergibt der Aufrufer fertig. Für make info und make hints
# dienen printThemeHeading und printThemeValue aus cli.lib.sh.
#
# Texte aus Argumenten und Dateien werden nur ausgegeben, nie ausgewertet.
#
# Usage (im Makefile): BASH_ENV lädt make.lib.sh in jede Rezeptzeile der
# Anzeige-Targets; clilib-path nennt den Ordner (CLI_LIBS).
#     export HELP_FILES = $(value MAKEFILE_LIST)
#     help info hints: export BASH_ENV := $${CLI_LIBS}/make.lib.sh
#
#     help:
#         @showMakeTargets "$${PROJECT_NAME}" $${HELP_FILES}
#------------------------------------------------------------------------------

# shellcheck source=SCRIPTDIR/cli.lib.sh
. "${BASH_SOURCE[0]%/*}/cli.lib.sh"

# Kopf, dann Gruppen (`##@ Gruppe`) als Überschrift und Targets mit `## Beschreibung`
# als Zeile, aus den Makefiles in der angegebenen Reihenfolge. Server-Targets mit `##R`
# (schreibend) und `##D` (destruktiv) stehen ebenso da, der Name in der Server- bzw.
# Danger-Farbe des Themes. Zuweisungen (NAME := …) und Targets ohne `##` zählen nicht.
# Die Beschreibung erscheint als Text, wie sie dasteht. Nach dem Kopf steht eine
# Leerzeile, außer es folgt eine Gruppe, die ihren Abstand selbst mitbringt. Die
# Ausgabe endet mit einer Leerzeile.
#
# Usage:
#     showMakeTargets "$${PROJECT_NAME}" Makefile
#     showMakeTargets "demo 1.4.9" Makefile extra.mk
#
# Params:
#     $1   Kopf, in der Gruppenfarbe, etwa Projektname und Version; leer: kein Kopf
#     $2…  Makefiles in der Reihenfolge der Ausgabe (etwa MAKEFILE_LIST)
#
# Exit:
#     0  ausgegeben
#     1  eine Datei ist nicht lesbar (dann ohne Ausgabe)
#     2  Aufruf falsch: weniger als zwei Argumente
#
showMakeTargets() {
    if (( $# < 2 )); then
        printf 'showMakeTargets: KOPF DATEI… erwartet\n' >&2
        return 2
    fi
    local -r _head="${1}"
    shift
    local _file _line _target _color _gap=no
    # Leerzeichen am Rand des Namens bzw. der Beschreibung fangen die Muster nicht ein
    local -r _GROUP='^##@[[:space:]]*(.*[^[:space:]])?[[:space:]]*$'
    local -r _TARGET='^([A-Za-z0-9_-]+):(.*)$'
    # Erster Marker nach dem Doppelpunkt: ## lokal, ##R Server schreibend, ##D destruktiv
    local -r _MARKER='##([RD]?) [[:space:]]*(.*[^[:space:]])?[[:space:]]*$'

    for _file in "$@"; do
        if [[ ! -f ${_file} || ! -r ${_file} ]]; then
            printf 'showMakeTargets: %s ist nicht lesbar\n' "${_file}" >&2
            return 1
        fi
    done
    if [[ -n ${_head} ]]; then
        printf '\n'
        themeStyle "${_head}" "${THEME_COLOR_GROUP}"
        printf '\n'
        _gap=yes
    fi
    for _file in "$@"; do
        while IFS= read -r _line || [[ -n ${_line} ]]; do
            _line="${_line%$'\r'}"
            if [[ ${_line} =~ ${_GROUP} ]]; then
                _gap=no
                printThemeHeading "${BASH_REMATCH[1]}"
            elif [[ ${_line} =~ ${_TARGET} && ${BASH_REMATCH[2]} != =* ]] \
                    && _target="${BASH_REMATCH[1]}" && [[ ${BASH_REMATCH[2]} =~ ${_MARKER} ]]; then
                case "${BASH_REMATCH[1]}" in
                    R) _color="${THEME_COLOR_SERVER}" ;;
                    D) _color="${THEME_COLOR_DANGER}" ;;
                    *) _color="" ;;
                esac
                [[ -z ${_color} ]] || _target="$(themeInline "${_color}" "${_target}" "")"
                [[ ${_gap} == no ]] || printf '\n'
                _gap=no
                printThemeRow "${_target}" "${BASH_REMATCH[2]}"
            fi
        done < "${_file}"
    done
    echo
}
