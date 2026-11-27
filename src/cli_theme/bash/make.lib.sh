#!/usr/bin/env bash
# Schon geladen; eigener Name, damit make.lib.sh aus BashLib daneben laden kann.
[[ -z "${__CLITHEME_MAKE_LIB__:-}" ]] || return 0
__CLITHEME_MAKE_LIB__="make.lib.sh"

#------------------------------------------------------------------------------
# Hilfe für Makefiles im CLI-Theme: showMakeTargets gibt den Projektnamen und die
# Gruppen und Targets aus den Makefiles aus. Am Terminal mit Farben, in einer Pipe
# und mit NO_COLOR ohne.
#
# Übernommen aus BashLib src/make.lib.sh (v0.19.0), ohne BashLib (Konzept
# docs/konzepte/ausgabefunktionen.md): Die Werte für Platzhalter wie {version}
# übergibt der Aufrufer, die Lib liest keine Version. showMakeHeader gibt es nicht
# mehr; der Kopf ist der Projektname. Für make info und make hints dienen
# printThemeHeading und printThemeValue aus cli.lib.sh.
#
# Texte aus Argumenten und Dateien werden nur ausgegeben, nie ausgewertet.
#
# Usage (im Makefile): BASH_ENV lädt make.lib.sh in jede Rezeptzeile der
# Anzeige-Targets; clilib-path nennt den Ordner (CLI_LIBS).
#     export HELP_FILES = $(value MAKEFILE_LIST)
#     help info hints: export BASH_ENV := $${CLI_LIBS}/make.lib.sh
#
#     help:
#         @showMakeTargets "$${PROJECT_NAME}" "" $${HELP_FILES}
#------------------------------------------------------------------------------

# shellcheck source=SCRIPTDIR/cli.lib.sh
. "${BASH_SOURCE[0]%/*}/cli.lib.sh"

# Projektname als Kopf, dann Gruppen (`##@ Gruppe`) als Überschrift und Targets mit
# `## Beschreibung` als Zeile, aus den Makefiles in der angegebenen Reihenfolge.
# Server-Targets mit `##R` (schreibend) und `##D` (destruktiv) stehen ebenso da, der
# Name in der Server- bzw. Danger-Farbe des Themes. Zuweisungen (NAME := …) und
# Targets ohne `##` zählen nicht. Die Beschreibung erscheint als Text, wie sie dasteht.
#
# Platzhalter {NAME} in der Beschreibung ersetzt der Wert aus WERTE; unbekannte bleiben
# stehen. Für {version}, {major}, {minor} und {patch} gibt es ohne Wert einen Ersatz
# wie „x.y.z → x.Y+1.0“. Die Ausgabe endet mit einer Leerzeile.
#
# Usage:
#     showMakeTargets "$${PROJECT_NAME}" "" Makefile
#     showMakeTargets demo $'version=1.4.9\nminor=1.4.9 → 1.5.0\nhost=example.org' Makefile extra.mk
#
# Params:
#     $1   Projektname für den Kopf; leer: kein Kopf
#     $2   Werte für Platzhalter, je Zeile ein NAME=WERT (NAME aus A-Z, a-z, 0-9, _);
#          leer: keine. Andere Zeilen zählen nicht
#     $3…  Makefiles in der Reihenfolge der Ausgabe (etwa MAKEFILE_LIST)
#
# Exit:
#     0  ausgegeben
#     1  eine Datei ist nicht lesbar (dann ohne Ausgabe)
#     2  Aufruf falsch: weniger als drei Argumente
#
showMakeTargets() {
    if (( $# < 3 )); then
        printf 'showMakeTargets: NAME WERTE DATEI… erwartet\n' >&2
        return 2
    fi
    local -r _project="${1}" _given="${2}"
    shift 2
    local _file _line _setting _target _description _color
    # Ersatz ohne Version; in makeFill gilt der letzte, übergebene Werte gehen also vor.
    local -a _settings=("version=x.y.z" "major=x.y.z → X+1.0.0" "minor=x.y.z → x.Y+1.0" "patch=x.y.z → x.y.Z+1")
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
    while IFS= read -r _setting; do
        [[ ! ${_setting} =~ ^[A-Za-z0-9_]+= ]] || _settings+=("${_setting}")
    done <<< "${_given}"

    if [[ -n ${_project} ]]; then
        printf '\n'
        themeStyle "${_project}" "${THEME_COLOR_GROUP}"
        printf '\n'
    fi
    for _file in "$@"; do
        while IFS= read -r _line || [[ -n ${_line} ]]; do
            _line="${_line%$'\r'}"
            if [[ ${_line} =~ ${_GROUP} ]]; then
                printThemeHeading "${BASH_REMATCH[1]}"
            elif [[ ${_line} =~ ${_TARGET} && ${BASH_REMATCH[2]} != =* ]] \
                    && _target="${BASH_REMATCH[1]}" && [[ ${BASH_REMATCH[2]} =~ ${_MARKER} ]]; then
                case "${BASH_REMATCH[1]}" in
                    R) _color="${THEME_COLOR_SERVER}" ;;
                    D) _color="${THEME_COLOR_DANGER}" ;;
                    *) _color="" ;;
                esac
                [[ -z ${_color} ]] || _target="$(themeInline "${_color}" "${_target}" "")"
                _description="${BASH_REMATCH[2]}"
                printThemeRow "${_target}" "$(makeFill "${_description}" "${_settings[@]}")"
            fi
        done < "${_file}"
    done
    echo
}

# Ersetzt {NAME} durch den Wert aus NAME=WERT; unbekannte Platzhalter bleiben,
# wie sie sind. Werte werden nicht erneut durchsucht. Gilt ein NAME mehrfach,
# zählt der letzte.
#
# Params:
#     $1 - Text mit Platzhaltern
#     $2… - Werte als NAME=WERT
makeFill() {
    local _rest="${1}" _result="" _after _name _value _setting _found
    local -r _NAME='^([A-Za-z0-9_]+)\}(.*)$'
    shift
    while [[ ${_rest} == *"{"* ]]; do
        _result+="${_rest%%"{"*}"
        _after="${_rest#*"{"}"
        if [[ ${_after} =~ ${_NAME} ]]; then
            _name="${BASH_REMATCH[1]}"
            _rest="${BASH_REMATCH[2]}"
            _found=no
            for _setting in "$@"; do
                if [[ ${_setting%%=*} == "${_name}" ]]; then
                    _value="${_setting#*=}"
                    _found=yes
                fi
            done
            if [[ ${_found} == yes ]]; then
                _result+="${_value}"
            else
                _result+="{${_name}}"
            fi
        else
            _result+="{"
            _rest="${_after}"
        fi
    done
    printf '%s' "${_result}${_rest}"
}
