#!/usr/bin/env bash
# Das Wheel aus dist/ wie ein externer User oder CI installieren (make build-check, Konzept
# DevTools T-20): frische venv, ohne rechnerlokale Zuordnung; danach clitheme --version. Nach dem
# Vorbild von scripts/build-check.sh in DevTools.
set -euo pipefail

# Temporäre venv; global, weil der EXIT-Trap erst nach main läuft.
venv=""

main() {
    local python="${PYTHON_BOOTSTRAP:-python3.14}"
    local built=(dist/mmit_clitheme-*.whl)
    if [[ ! -f "${built[0]}" ]]; then
        echo "  ✗ Kein Wheel unter dist/: make build" >&2
        exit 1
    fi
    venv="$(mktemp -d)"
    trap 'rm -rf "${venv}"' EXIT
    "$python" -m venv "$venv"
    # Ohne GIT_CONFIG_COUNT liest git keine Einstellungen aus der Umgebung, also auch keine
    # Zuordnung; DEVTOOLS_LOCAL_SOURCES=off gilt für alles, was DevTools dabei startet.
    if ! env -u GIT_CONFIG_COUNT DEVTOOLS_LOCAL_SOURCES=off GIT_TERMINAL_PROMPT=0 \
        "$venv/bin/python" -m pip install -q --disable-pip-version-check \
        "mmit-clitheme @ file://$PWD/${built[0]}"; then
        echo "  ✗ ${built[0]} lässt sich ohne lokale Repos nicht installieren" >&2
        exit 1
    fi
    echo "  ✓ $("$venv/bin/clitheme" --version | head -1) aus ${built[0]}, ohne lokale Repos"
}

main "$@"
