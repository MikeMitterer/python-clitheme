#!/usr/bin/env bash
# Das Wheel aus dist/ wie ein externer User oder CI installieren (make build-check, Konzept
# DevTools T-20; PyPI nach Konzept AgentLessons T-610): pipx in ein leeres PIPX_HOME, ohne
# rechnerlokale Zuordnung und ohne Zugriff auf GitHub; danach import cli_theme und
# clitheme --version. Nach dem Vorbild von scripts/build-check.sh in DevTools.
set -euo pipefail

# Temporärer Ordner für pipx; global, weil der EXIT-Trap erst nach main läuft.
home=""

main() {
    local python="${PYTHON_BOOTSTRAP:-python3.14}"
    local built=(dist/mmit_clitheme-*.whl)
    if [[ ! -f "${built[0]}" ]]; then
        echo "  ✗ Kein Wheel unter dist/: make build" >&2
        exit 1
    fi
    # PyPI nimmt kein Paket mit direkter URL-Abhängigkeit (name @ url) an.
    local direct
    direct=$("$python" - "${built[0]}" <<'EOF'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as wheel:
    name = next(n for n in wheel.namelist() if n.endswith(".dist-info/METADATA"))
    for line in wheel.read(name).decode().splitlines():
        if line.startswith("Requires-Dist:") and " @ " in line:
            print(line)
EOF
)
    if [[ -n "$direct" ]]; then
        echo "  ✗ ${built[0]} hat eine direkte URL-Abhängigkeit, PyPI lehnt sie ab: ${direct}" >&2
        exit 1
    fi
    home="$(mktemp -d)"
    trap 'rm -rf "${home}"' EXIT
    # Die eine Git-Einstellung über die Umgebung ersetzt die Zuordnung von devtools und leitet
    # jeden Abruf von GitHub ins Leere; DEVTOOLS_LOCAL_SOURCES=off gilt für alles, was DevTools
    # dabei startet.
    if ! env PIPX_HOME="$home/pipx" PIPX_BIN_DIR="$home/bin" PIPX_MAN_DIR="$home/man" \
        GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.https://github.invalid/.insteadOf \
        GIT_CONFIG_VALUE_0=https://github.com/ DEVTOOLS_LOCAL_SOURCES=off GIT_TERMINAL_PROMPT=0 \
        pipx install --quiet --python "$python" "$PWD/${built[0]}" >/dev/null; then
        echo "  ✗ ${built[0]} lässt sich mit pipx ohne lokale Repos und GitHub nicht installieren" >&2
        exit 1
    fi
    if ! "$home/pipx/venvs/mmit-clitheme/bin/python" -c "import cli_theme"; then
        echo "  ✗ cli_theme lässt sich nach der Installation von ${built[0]} nicht importieren" >&2
        exit 1
    fi
    echo "  ✓ $("$home/bin/clitheme" --version | head -1) aus ${built[0]}, mit pipx ohne lokale Repos und GitHub"
}

main "$@"
