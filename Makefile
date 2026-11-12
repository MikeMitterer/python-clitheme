SHELL := bash

.DEFAULT_GOAL := help

# MSG (Nachricht für tag-*) unausgewertet übernehmen, vor dem ersten $(shell …): Make exportiert
# eine Variable von der Kommandozeile und wertet sie dabei aus; aus „$HOME“ würde „OME“, und ein
# $(shell …) in der Nachricht liefe. Im Rezept steht MSG nur als "$${MSG:-}".
override MSG := $(value MSG)

# CURDIR statt $(realpath $(shell pwd)): Make-Funktionen wie realpath und notdir zerlegen einen
# Pfad mit Leerzeichen in Wörter.
WORKSPACE    := $(CURDIR)
# Der Checkout-Pfad gequotet, zum Kopieren in einen angezeigten Befehl und für $(shell …).
WORKSPACE_SQ := '$(subst ','\'',$(WORKSPACE))'
PROJECT_NAME := $(shell basename -- $(WORKSPACE_SQ))
# Werte von außen nur über die Umgebung in Rezepte geben ("$${WORKSPACE}"): ein $(…), Backtick
# oder Apostroph im Checkout-Pfad wertete die Shell sonst aus.
export WORKSPACE WORKSPACE_SQ PROJECT_NAME MSG

# Release-Tags der pipx-Werkzeuge stehen in .dev-tools.conf.sh; selbst entwickelt: make hints.
# devtools (Paket mmit-devtools) liest sie, prüft die Mindestversion und nennt den
# Installationsbefehl. pipx run holt devtools am Tag aus DEVTOOLS_TAG und hält die Umgebung
# zwischen den Aufrufen; der Tag geht über die Umgebung in die Befehle, nicht als Text.
# --quiet: ohne die Warnung, wenn devtools zusätzlich installiert ist; Fehler bleiben.
include .dev-tools.conf.sh
export DEVTOOLS_SPEC := git+https://github.com/MikeMitterer/python-devtools.git@$(DEVTOOLS_TAG)
DEV_TOOLS = pipx run --quiet --spec "$$DEVTOOLS_SPEC" devtools
PROJECTTOOLS_MIN := $(patsubst v%,%,$(firstword $(subst +, ,$(PROJECTTOOLS_TAG))))

# BashLib für version und tag-* (Maintainer): ein von außen gesetztes BASH_LIBS geht vor,
# sonst bashlib-path aus der pipx-Installation; nur deren Version prüft devtools.
ifndef BASH_LIBS
BASH_LIBS := $(shell bashlib-path 2>/dev/null)
BASHLIB_FROM_PIPX := yes
endif
export BASH_LIBS

# Entwicklungs-venv mit der neuesten stabilen Python-Version; PYTHON_BOOTSTRAP=… überschreibt.
PYTHON_BOOTSTRAP ?= python3.14
VENV   := .venv
PYTHON := $(VENV)/bin/python
RUFF   := $(VENV)/bin/ruff
# Was setup herstellt und require-setup prüft: die .venv und die übersetzten Kataloge (.mo).
CATALOGS := $(patsubst %.po,%.mo,$(wildcard src/cli_theme/locales/*/LC_MESSAGES/*.po))
SETUP_STAMPS := $(VENV)/.installed $(CATALOGS)
SHELL_FILES := .githooks/pre-commit .dev-tools.conf.sh .docs-check.conf.sh .repo-status.conf.sh

# ─── Theme ───────────────────────────────────────────────────────────────────

# Farben und Abstände kommen von clitheme export (THEME_*), die Hilfe von make-help und die
# Hinweise von rows. In diesem Checkout gilt der eigene Code aus der .venv, sonst das
# installierte clitheme. Fehlt es oder kennt es export und make-help noch nicht, bleiben die
# Farben leer und help und hints schlicht. Mit = läuft die Probe nur, wenn help oder hints sie
# brauchen.
THEME_CMD := $(firstword $(wildcard $(VENV)/bin/clitheme) clitheme)
-include $(shell $(THEME_CMD) export --make 2>/dev/null)
HAS_MAKE_HELP = $(shell $(THEME_CMD) make-help /dev/null >/dev/null 2>&1 && echo yes)
# Ersatz ohne make-help: Gruppen und „Target  Beschreibung“ als schlichter Text.
PLAIN_HELP = sed -n -e '/^\#\#@/{s/^\#\#@ *//;x;p;x;p;}' -e 's/^\([a-zA-Z0-9_-]*\):.*\#\# \(.*\)/  \1$(TAB)\2/p' $${HELP_FILES} | expand -t 26
ROWS = $(if $(HAS_MAKE_HELP),$(THEME_CMD) rows,{ expand -t 24; echo; })
# Ende einer Farbe, nur wenn das Theme Farben liefert; ohne Theme bleibt die Ausgabe ohne
# Escape-Folgen.
RESET := $(if $(strip $(foreach role,$(filter THEME_COLOR_%,$(.VARIABLES)),$($(role)))),$(shell printf '\033[0m'))
EMPTY :=
TAB := $(EMPTY)	$(EMPTY)

# Liste der Makefiles unausgewertet über die Umgebung.
export HELP_FILES = $(value MAKEFILE_LIST)

# Version des Projekts über BashLib für help und version; leer ohne BashLib oder Version.
READ_VERSION = source "$${BASH_LIBS}/version.lib.sh" 2>/dev/null && readProjectVersion 2>/dev/null

# Setzt in der Shell die Argumente "$$@" auf --set major=…, minor=… und patch=… für make-help:
# „<jetzt> → <danach>“, gerechnet von BashLib (semVerNext), sonst ein Hinweis.
HELP_BUMPS = set --; VER=$$($(READ_VERSION)); \
	for part in major minor patch; do \
	  next=$$(source "$${BASH_LIBS}/version.lib.sh" 2>/dev/null && semVerNext $$part 2>/dev/null); \
	  if [[ -n "$$VER" && -n "$$next" ]]; then set -- "$$@" --set "$$part=$$VER → $$next"; \
	  else set -- "$$@" --set "$$part=(Version unbekannt: make version)"; fi; \
	done

# ─── Hilfe ───────────────────────────────────────────────────────────────────

# Kopf der Hilfe von BashLib (showMakeHeader, bei deutscher Sprache deutsch), Farben aus
# THEME_CMD über CLITHEME_EXPORT. Ohne BashLib oder ohne showMakeHeader der englische Kopf als
# schlichter Text, wie ohne make-help.
help: export CLITHEME_EXPORT = $(shell $(THEME_CMD) export --bash 2>/dev/null)

.PHONY: help
help: ## Alle verfügbaren Befehle anzeigen
	@if source "$${BASH_LIBS}/make.lib.sh" 2>/dev/null && declare -F showMakeHeader >/dev/null; then \
	   showMakeHeader "$${PROJECT_NAME}"; \
	 else printf "\nPlease use \`make <target>' where <target> is one of\n\nProject: %s\n" "$${PROJECT_NAME}"; fi
	@echo
	@$(HELP_BUMPS); \
	 $(if $(HAS_MAKE_HELP),$(THEME_CMD) make-help "$$@" $${HELP_FILES},$(PLAIN_HELP); echo)

.PHONY: info
info: ## Umgebung, Pfade und Werkzeugversionen anzeigen
	@echo
	@printf "    $(THEME_COLOR_TARGET)%-16s$(RESET) = $(THEME_COLOR_VALUE)%s$(RESET)\n" \
		PROJECT_NAME "$${PROJECT_NAME}" \
		WORKSPACE "$${WORKSPACE}" \
		PYTHON_BOOTSTRAP '$(PYTHON_BOOTSTRAP)' \
		VENV '$(VENV)' \
		BASH_LIBS "$${BASH_LIBS:-nicht gesetzt}" \
		THEME_CMD '$(THEME_CMD)'
	@echo
	@# devtools rückt um zwei Zeichen ein und schließt mit einer Leerzeile; zwei mehr stellen
	@# die Zeilen unter die Variablen.
	@set -o pipefail; $(DEV_TOOLS) status | sed 's/^./  &/' || \
		printf '    Werkzeugstand nicht abrufbar (pipx run devtools)\n\n'

# Repo-Adresse (https) und letzter Release-Tag (v[0-9]*) über repo-info aus ProjectTools; es
# lässt nur erlaubte Zeichen durch (die Werte landen im Rezept) und gibt sonst einen lesbaren
# Ersatz aus. Mit = statt := läuft es nur, wenn hints die Werte braucht. Ohne repo-info bleiben
# sie leer; require-tools nennt dann den Installationsbefehl.
REPO_URL     = $(shell repo-info --url 2>/dev/null)
RELEASE_TAG  = $(shell repo-info --release-tag 2>/dev/null)
NO_REPO_INFO := nicht abrufbar: make require-tools

# Setzt in der Shell checkout auf den pipx-Befehl für die Arbeitskopie eines Werkzeugs, dessen
# Ordner in der Umgebungsvariable $(1) steht (etwa PROJECT_TOOLS), gequotet zum Kopieren; sonst
# ein Hinweis. Arbeitskopie heißt: An der Git-Wurzel liegt das Paket $(2). Die Git-Wurzel allein
# genügt nicht, eine pipx-Installation in einem Home unter Git hätte sonst das Home als Wurzel.
# Leer gelassen fiele git -C auf den aktuellen Ordner zurück.
tool_checkout = top=""; [[ -n "$${$(1):-}" ]] && top=$$(git -C "$${$(1)}" rev-parse --show-toplevel 2>/dev/null); \
	if [[ -n "$$top" ]] && grep -qx 'name = "$(2)"' "$$top/pyproject.toml" 2>/dev/null; then \
		checkout="pipx install -e '$$(printf '%s' "$$top" | sed "s/'/'\\\\''/g")'"; \
	else checkout="keine Arbeitskopie über $(1)"; fi

.PHONY: hints
hints: ## Installationsbefehle, Werkzeuge und Links zum Kopieren anzeigen
	@echo
	@{ echo "## Installieren"; \
	  echo "Aus Git$(TAB)$(if $(filter http://% https://%,$(firstword $(REPO_URL))),pipx install 'git+$(REPO_URL).git@$(RELEASE_TAG)',$(or $(REPO_URL),$(NO_REPO_INFO)))"; \
	  echo "Arbeitskopie$(TAB)make -C $${WORKSPACE_SQ} install"; \
	  echo "## Werkzeuge"; \
	  cmd=$$($(DEV_TOOLS) command projecttools 2>/dev/null) || cmd="nicht abrufbar: make info"; \
	  echo "$(PROJECTTOOLS_LABEL) ab $(PROJECTTOOLS_MIN)$(TAB)$$cmd"; \
	  cmd=$$($(DEV_TOOLS) command bashlib 2>/dev/null) || cmd="nicht abrufbar: make info"; \
	  echo "$(BASHLIB_LABEL) (Maintainer)$(TAB)$$cmd"; \
	  echo "## Werkzeuge selbst entwickeln"; \
	  $(call tool_checkout,PROJECT_TOOLS,$(PROJECTTOOLS_PACKAGE)); echo "$(PROJECTTOOLS_LABEL)$(TAB)$$checkout"; \
	  $(call tool_checkout,BASH_LIBS,$(BASHLIB_PACKAGE)); echo "$(BASHLIB_LABEL)$(TAB)$$checkout"; \
	  echo "## Links"; \
	  echo "Repository$(TAB)$(or $(REPO_URL),$(NO_REPO_INFO))"; } | $(ROWS)

# ─── Precheck ────────────────────────────────────────────────────────────────

# Ohne Hilfeeintrag: läuft vor version und tag-*. Verlangt BashLib in Mindestversion; devtools
# nennt sonst den Installationsbefehl. Ein von außen gesetztes BASH_LIBS (etwa eine
# Arbeitskopie) prüft es nur auf Lesbarkeit.
.PHONY: precheck
precheck:
ifdef BASHLIB_FROM_PIPX
	@$(DEV_TOOLS) check bashlib
else
	@test -r "$${BASH_LIBS}/version.lib.sh" || { \
		echo -e "  $(THEME_COLOR_DANGER)✗$(RESET) BASH_LIBS enthält keine lesbare version.lib.sh: $(THEME_COLOR_VALUE)$${BASH_LIBS}$(RESET)" >&2; \
		exit 1; }
endif

# Ohne Hilfeeintrag: verlangt ProjectTools in Mindestversion; devtools nennt sonst den
# Installationsbefehl.
.PHONY: require-tools
require-tools:
	@$(DEV_TOOLS) check projecttools

# ─── Setup ───────────────────────────────────────────────────────────────────

##@ Setup

# Der einzige Einrichtungsweg, auch für agent-lessons (worktree_setup). Wiederholbar: die .venv
# gleicht er nur ab, wenn pyproject.toml neuer ist als die Stempeldatei.
.PHONY: setup
setup: $(SETUP_STAMPS) ## Bereit zum Entwickeln: .venv, Prüfwerkzeuge, Kataloge, Git-Hooks
	@git config core.hooksPath .githooks   # pre-commit: make docs-check

# Stempeldatei: nur setup legt sie an. Nicht .venv/bin/python als Ziel nehmen; es ist ein Link
# aufs System-Python und hätte dessen Zeitstempel.
$(VENV)/.installed: pyproject.toml
	@command -v $(PYTHON_BOOTSTRAP) >/dev/null || { \
		echo -e "  $(THEME_COLOR_DANGER)✗$(RESET) $(PYTHON_BOOTSTRAP) fehlt (PYTHON_BOOTSTRAP=… überschreibt)" >&2; exit 1; }
	@test -x $(PYTHON) || $(PYTHON_BOOTSTRAP) -m venv $(VENV)
	@$(PYTHON) -m pip install -q --disable-pip-version-check -e '.[dev]' || { \
		echo -e "  $(THEME_COLOR_DANGER)✗$(RESET) Pakete nicht installiert: Netz und Paketindex prüfen" >&2; exit 1; }
	@touch "$@"
	@echo -e "  $(THEME_COLOR_SUCCESS)✓$(RESET) .venv eingerichtet"

# Die .mo sind nicht im Git, damit parallele Tickets nicht an Binärdateien kollidieren; der
# Paketbau übersetzt sie selbst (setup.py).
%.mo: %.po $(VENV)/.installed
	@$(VENV)/bin/pybabel -q compile -i "$<" -o "$@"
	@echo -e "  $(THEME_COLOR_SUCCESS)✓$(RESET) $@"

# Editierbar: Änderungen im Checkout wirken ohne Neuinstallation; --force ersetzt eine
# Release-Installation. Die deutschen Texte liest sie aus dem Quellbaum, deshalb vorher die .mo.
.PHONY: install
install: $(CATALOGS) ## clitheme systemweit aus dieser Arbeitskopie statt aus dem Release
	@command -v pipx >/dev/null || { \
		echo -e "  $(THEME_COLOR_DANGER)✗$(RESET) pipx fehlt: $(THEME_COLOR_VALUE)https://pipx.pypa.io/$(RESET)" >&2; exit 1; }
	@pipx install --force -e "$${WORKSPACE}"

# Ohne Hilfeeintrag: Prüf-Targets richten nichts ein, sie melden eine fehlende oder veraltete
# Einrichtung.
.PHONY: require-setup
require-setup:
	@$(MAKE) --no-print-directory -q $(SETUP_STAMPS) 2>/dev/null || { \
		echo -e "  $(THEME_COLOR_DANGER)✗$(RESET) Nicht eingerichtet oder veraltet: $(THEME_COLOR_VALUE)make setup$(RESET)" >&2; \
		exit 1; }

# ─── Status ──────────────────────────────────────────────────────────────────

##@ Status

.PHONY: status
status: require-tools ## Git-Status des Repos (repo-status)
	@repo-status --show

# ─── Entwicklung ─────────────────────────────────────────────────────────────

##@ Entwicklung

# Voller Prüflauf, auch für agent-lessons (integration_check: make check).
.PHONY: check
check: require-setup lint test ## Voller Prüflauf: Lint, Formatprüfung, Doku-Prüfung und Tests

.PHONY: test
test: docs-check require-setup ## Doku-Prüfung und Tests  [ARGS="-k name"]
	@$(PYTHON) -m pytest -q $(ARGS)

.PHONY: docs-check
docs-check: require-tools ## Nutzerdoku gegen das Projekt prüfen (Links, Befehle, Variablen)
	@docs-check --run

.PHONY: lint
lint: require-setup ## Ruff (Lint und Format) und Shellcheck
	@$(RUFF) check -q src tests
	@$(RUFF) format -q --check src tests
	@shellcheck $(SHELL_FILES)
	@echo -e "  $(THEME_COLOR_SUCCESS)✓$(RESET) Lint sauber"

.PHONY: format
format: require-setup ## Python-Dateien mit Ruff formatieren
	@$(RUFF) format src tests

.PHONY: messages
messages: require-setup ## Markierte Texte (_ und N_) zum Vergleich in build/cli_theme.pot
	@mkdir -p build
	@$(VENV)/bin/pybabel -q extract -k N_ --no-location -o build/cli_theme.pot src/cli_theme
	@echo -e "  $(THEME_COLOR_SUCCESS)✓$(RESET) build/cli_theme.pot"

# ─── Versionierung ───────────────────────────────────────────────────────────

# Nach versioning-conventions: Die Version steht nur in pyproject.toml; lesen und erhöhen über
# BashLib (readProjectVersion, semVerBump).

##@ Versionierung

.PHONY: version
version: precheck ## Aktuelle Version anzeigen (Versionsdatei + git tag) — Maintainer
	@echo
	@VER=$$($(READ_VERSION)); \
	 [[ -z "$$VER" ]] && VER='nicht gesetzt'; \
	 TAG=$$(git describe --tags --abbrev=0 2>/dev/null || echo 'kein Tag'); \
	 echo "    $(THEME_COLOR_TARGET)version$(RESET)      = $(THEME_COLOR_VALUE)$$VER$(RESET)"; \
	 echo "    $(THEME_COLOR_TARGET)git tag$(RESET)      = $(THEME_COLOR_VALUE)$$TAG$(RESET)"
	@echo

.PHONY: tags
tags: ## Letzte 10 Tags mit Message anzeigen
	@echo
	@git tag --sort=-version:refname -n1 | head -10 | \
	  awk '{printf "    $(THEME_COLOR_TARGET)%-28s$(RESET) $(THEME_COLOR_DESC)%s$(RESET)\n", $$1, substr($$0, index($$0,$$2))}'
	@echo

# Sprache von CHANGELOG.md, unabhängig von LANG; sonst schriebe jeder Release den ganzen Changelog
# in der Sprache dessen, der ihn auslöst. CHANGELOG_LANGUAGE=de überschreibt.
CHANGELOG_LANGUAGE ?= en
export CHANGELOG_LANGUAGE

.PHONY: changelog
changelog: require-tools ## Vorschau des Changelogs aus Tags und Commits
	@LANGUAGE="$${CHANGELOG_LANGUAGE}" changelog --dry-run

# Release mit ProjectTools: tag-version erhöht die Version, committet und setzt den annotierten
# Tag mit MSG, changelog --commit schreibt CHANGELOG.md, tag-version --fast-forward spult die
# Stufe vor dem Release-Branch nach (ohne Stufe nichts). Gepusht wird nie; tag-version nennt
# den Befehl dafür. require-tools vor precheck: ohne ProjectTools bricht ein Release vor dem Bump
# ab.
.PHONY: tag-major tag-minor tag-patch
tag-major: require-tools precheck ## Major-Release {major}, inkompatibel  [MSG="..."] — Maintainer
tag-minor: require-tools precheck ## Minor-Release {minor}, neue Funktion  [MSG="..."] — Maintainer
tag-patch: require-tools precheck ## Patch-Release {patch}, Fehlerbehebung  [MSG="..."] — Maintainer
tag-major tag-minor tag-patch:
	@tag-version "$(patsubst tag-%,%,$@)" --message "$${MSG:-}"
	@LANGUAGE="$${CHANGELOG_LANGUAGE}" changelog --commit
	@tag-version --fast-forward
