#!/usr/bin/env bash
# Gebaute Paketdateien mit twine nach TestPyPI oder PyPI hochladen (make publish-test, make
# publish; T-57). Die Zugangsdaten liest nur twine aus ~/.pypirc; dieses Skript öffnet die Datei
# nie. --non-interactive: Fehlt ein Token, bricht twine mit Meldung ab, statt nach einem Passwort
# zu fragen. Nach PyPI nur von einem sauberen Stand, auf dem der Release-Tag der Version liegt:
# Eine Version nimmt PyPI nur einmal an, auch nach dem Löschen nicht wieder.
set -euo pipefail

usage() {
    echo "Aufruf: scripts/publish.sh testpypi|pypi <dist-datei>…" >&2
    echo "Beispiel: scripts/publish.sh testpypi dist/*" >&2
    exit 2
}

# Version aus dem Namen des Wheels (name-version-…whl); leer ohne Wheel.
wheel_version() {
    local file
    for file in "$@"; do
        if [[ "$file" == *.whl ]]; then
            basename -- "$file" | cut -d- -f2
            return
        fi
    done
}

# Nach PyPI: kein geänderter oder unversionierter Stand, und HEAD trägt v<version>+….
require_release() {
    local version
    version=$(wheel_version "$@")
    if [[ -z "$version" ]]; then
        echo "  ✗ Kein Wheel unter den Dateien: make build" >&2
        exit 1
    fi
    if [[ -n "$(git status --porcelain)" ]]; then
        echo "  ✗ Arbeitskopie nicht sauber; nach PyPI nur vom committeten Release-Tag" >&2
        exit 1
    fi
    if [[ -z "$(git tag --points-at HEAD --list "v${version}+*")" ]]; then
        echo "  ✗ Auf HEAD liegt kein Release-Tag v${version}+…; nach PyPI nur vom Release-Tag" >&2
        # make tag-* committet CHANGELOG.md nach dem Tag; die Spitze des Branches trägt ihn nie.
        local release
        release=$(git tag --list "v${version}+*" | tail -1)
        if [[ -n "$release" ]]; then
            echo "    Erst auf den Tag wechseln: git switch --detach '${release}'" >&2
        fi
        exit 1
    fi
}

main() {
    local repository="${1:-}"
    # Positivliste: der Name geht als Abschnitt von ~/.pypirc an twine.
    case "$repository" in
        testpypi | pypi) ;;
        *) usage ;;
    esac
    shift
    (($# > 0)) || usage

    local twine
    twine="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)/.venv/bin/twine"
    if [[ ! -x "$twine" ]]; then
        echo "  ✗ twine fehlt in der .venv: make setup" >&2
        exit 1
    fi

    [[ "$repository" != pypi ]] || require_release "$@"

    "$twine" check --strict "$@"
    if ! "$twine" upload --non-interactive --repository "$repository" "$@"; then
        echo "  ✗ Hochladen nach ${repository} gescheitert: Abschnitt [${repository}] mit" \
            "username = __token__ und Token in ~/.pypirc prüfen; eine schon hochgeladene" \
            "Version nimmt der Index nicht noch einmal an" >&2
        exit 1
    fi
    echo "  ✓ $# Dateien nach ${repository} hochgeladen: $(basename -- "$1") …"
}

main "$@"
