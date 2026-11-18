SHELL := bash

.DEFAULT_GOAL := help

# MSG (Nachricht für tag-*) unausgewertet übernehmen, vor dem ersten $(shell …): Make exportiert
# eine Variable von der Kommandozeile und wertet sie dabei aus; aus „$HOME“ würde „OME“, und ein
# $(shell …) in der Nachricht liefe. Im Rezept steht MSG nur als "$${MSG:-}".
override MSG := $(value MSG)

# CURDIR statt $(realpath $(shell pwd)): Make-Funktionen wie realpath und notdir zerlegen einen
# Pfad mit Leerzeichen in Wörter.
WORKSPACE    := $(CURDIR)
# Ein Apostroph innerhalb eines Pfads in '…', für alle gequoteten Pfade: '"'"' statt '\'', denn
# BashLib bis v0.10 gibt mit printf %b aus, und ein \ ginge dabei verloren (T-45, T-48). In der
# Shell über die Umgebung: sed "s/'/$${SQ_APOS}/g".
SQ_APOS      := '"'"'
# Der Checkout-Pfad gequotet, zum Kopieren in einen angezeigten Befehl und für $(shell …).
WORKSPACE_SQ := '$(subst ',$(SQ_APOS),$(WORKSPACE))'
PROJECT_NAME := $(shell basename -- $(WORKSPACE_SQ))
# Werte von außen nur über die Umgebung in Rezepte geben ("$${WORKSPACE}"): ein $(…), Backtick
# oder Apostroph im Checkout-Pfad wertete die Shell sonst aus.
export WORKSPACE WORKSPACE_SQ PROJECT_NAME MSG SQ_APOS

# Release-Tags der Werkzeuge und von DevTools selbst stehen in .dev-tools.conf.sh; selbst
# entwickelt: make hints. Aufgerufen wird das einmal je Rechner installierte devtools (Starter);
# es gibt an DEVTOOLS_TAG weiter, wenn dieser abweicht (Konzept DevTools T-20). Mit --project
# installiert und prüft es die Werkzeuge in .tools/ dieses Checkouts.
include .dev-tools.conf.sh
# Ohne die Git-Variablen eines Hooks (make docs-check im pre-commit): Ein Starter vor DevTools
# v0.5.1 gäbe sie an pipx weiter, und pip klonte in den Index dieses Repositorys (T-37, T-41).
DEV_TOOLS := env -u GIT_INDEX_FILE -u GIT_DIR -u GIT_WORK_TREE devtools --project
# Bricht ab, wenn der Starter fehlt, und nennt seinen Installationsbefehl mit Quelle und Tag aus
# .dev-tools.conf.sh. Im Rezept vor jedem Aufruf von devtools: @$(REQUIRE_STARTER); …
REQUIRE_STARTER = $(STATUS); command -v devtools >/dev/null || { \
	status ✗ "devtools fehlt: pipx install '$(DEVTOOLS_SOURCE)@$(DEVTOOLS_TAG)'" ERR >&2; exit 1; }

# Werkzeuge aus .tools/ im Checkout (make setup): ProjectTools-Befehle vorn im PATH. BashLib ist
# Voraussetzung (help, info, hints, version, Statuszeilen): ein von außen gesetztes BASH_LIBS geht
# vor, sonst die aus .tools/; ein global installiertes zählt nicht (DevTools T-20, q-12).
export PATH := $(WORKSPACE)/.tools/bin:$(PATH)
ifndef BASH_LIBS
BASH_LIBS := $(shell $(WORKSPACE_SQ)/.tools/bin/bashlib-path 2>/dev/null)
endif
export BASH_LIBS

# Entwicklungs-venv mit der neuesten stabilen Python-Version; PYTHON_BOOTSTRAP=… überschreibt.
# Als Wert von außen nur über die Umgebung in Rezepte ("$${PYTHON_BOOTSTRAP}").
PYTHON_BOOTSTRAP ?= python3.14
export PYTHON_BOOTSTRAP
# Mindestversion aus requires-python in pyproject.toml, der einzigen Quelle dafür: Der
# Interpreter der .venv darf neuer sein, aber nicht älter, sonst scheitert pip erst an den
# Metadaten des Pakets. Ohne lesbaren Wert entfällt die Prüfung.
PYTHON_MINIMUM := $(shell sed -nE 's/^requires-python *= *">= *([0-9]+\.[0-9]+)".*/\1/p' pyproject.toml 2>/dev/null)
# Wahr, wenn der Interpreter $(1) mindestens PYTHON_MINIMUM ist; wie isPythonAtLeast aus
# BashLib, das in dieser Regel noch fehlt (siehe $(VENV)/.installed).
python_at_least = $(if $(PYTHON_MINIMUM),$(1) -c 'import sys; sys.exit(sys.version_info[:2] < tuple(int(p) for p in sys.argv[1].split(".")))' '$(PYTHON_MINIMUM)',true)
VENV   := .venv
PYTHON := $(VENV)/bin/python
RUFF   := $(VENV)/bin/ruff
# Was setup herstellt und require-setup prüft: die .venv und die übersetzten Kataloge (.mo).
CATALOGS := $(patsubst %.po,%.mo,$(wildcard src/cli_theme/locales/*/LC_MESSAGES/*.po))
SETUP_STAMPS := $(VENV)/.installed $(CATALOGS)
# Paketname aus pyproject.toml, für pipx (uninstall).
PACKAGE := $(shell sed -n 's/^name = "\(.*\)"$$/\1/p' pyproject.toml 2>/dev/null)
SHELL_FILES := .githooks/pre-commit scripts/build-check.sh .dev-tools.conf.sh .docs-check.conf.sh \
	.repo-status.conf.sh examples/report.sh

# ─── Ausgabe ─────────────────────────────────────────────────────────────────

# Ausgabe im CLI-Theme nur über BashLib: make.lib.sh für help, info, hints, version und tags,
# cli.lib.sh für Statuszeilen. Das Makefile kennt keine Farben. Die THEME_*-Werte gibt es
# einmal je make-Lauf als CLITHEME_EXPORT weiter, aus dem clitheme dieses Checkouts (.venv),
# sonst dem installierten.
THEME_CMD := $(firstword $(wildcard $(VENV)/bin/clitheme) clitheme)
clitheme_export = $(eval clitheme_export := $$(shell $(THEME_CMD) export --bash 2>/dev/null))$(clitheme_export)

# Statuszeile „✓ Text“ über printThemeStatus, ohne BashLib schlicht; so bleiben die Meldungen
# vor make setup und das Fehlen von BashLib selbst lesbar. Wie im Makefile von ProjectTools.
# Im Rezept: @$(STATUS); status ✓ "Text" OK   (Rolle OK, WARN oder ERR; Werte über die Umgebung)
STATUS = status() { \
	if [[ -r "$${BASH_LIBS}/cli.lib.sh" ]] && source "$${BASH_LIBS}/cli.lib.sh" 2>/dev/null; \
	then printThemeStatus "$$@"; else printf '  %s %s\n' "$$1" "$$2"; fi; }

# Bricht ab, wenn make.lib.sh fehlt; vor make setup gibt es BashLib noch nicht. Wie im Makefile
# von ProjectTools. Im Rezept als erste Zeile: @$(REQUIRE_MAKE_LIB)
REQUIRE_MAKE_LIB = $(STATUS); [[ -r "$${BASH_LIBS}/make.lib.sh" ]] || { \
	status ✗ "BashLib fehlt, erst einrichten: make setup" ERR >&2; exit 1; }

# Liste der Makefiles unausgewertet über die Umgebung.
export HELP_FILES = $(value MAKEFILE_LIST)

# help, info, hints, version und tags laden make.lib.sh über BASH_ENV in jede Rezeptzeile; so
# ergibt eine Rezeptzeile eine Ausgabezeile. Bash wertet BASH_ENV aus, darum der Verweis auf
# BASH_LIBS statt des Pfads.
help info hints version tags: export BASH_ENV := $${BASH_LIBS}/make.lib.sh
help info hints version tags: export CLITHEME_EXPORT = $(clitheme_export)

# ─── Hilfe ───────────────────────────────────────────────────────────────────

# Kopf (bei deutscher Sprache deutsch) und Targets; {major}, {minor} und {patch} füllt
# showMakeTargets mit „<jetzt> → <danach>“.
.PHONY: help
help: ## Alle verfügbaren Befehle anzeigen
	@$(REQUIRE_MAKE_LIB)
	@showMakeHeader "$${PROJECT_NAME}"
	@echo
	@showMakeTargets $${HELP_FILES}

.PHONY: info
info: ## Umgebung, Pfade und Werkzeugversionen anzeigen
	@$(REQUIRE_MAKE_LIB)
	@echo
	@printMakeValue PROJECT_NAME     "$${PROJECT_NAME}"
	@printMakeValue WORKSPACE        "$${WORKSPACE}"
	@printMakeValue PYTHON_BOOTSTRAP '$(PYTHON_BOOTSTRAP)'
	@printMakeValue VENV             '$(VENV)'
	@printMakeValue BASH_LIBS        "$${BASH_LIBS}"
	@printMakeValue THEME_CMD        '$(THEME_CMD)'
	@printMakeHeading "Werkzeuge"
	@# devtools status gibt je Werkzeug „  Name  Stand“ aus, ohne Format für Maschinen; Name und
	@# Stand gehen einzeln an printMakeValue, so stehen sie in den Spalten des Themes.
	@set -o pipefail; $(DEV_TOOLS) status | while read -r name value; do \
		[[ -z "$$name" ]] || printMakeValue "$$name" "$$value"; done || \
		printMakeValue "Stand" "nicht abrufbar: devtools starter"
	@echo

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
		checkout="pipx install -e '$$(printf '%s' "$$top" | sed "s/'/$${SQ_APOS}/g")'"; \
	else checkout="keine Arbeitskopie über $(1)"; fi

.PHONY: hints
hints: ## Installationsbefehle, Werkzeuge und Links zum Kopieren anzeigen
	@$(REQUIRE_MAKE_LIB)
	@printMakeHeading "Installieren"
	@printMakeValue   "Aus Git" "$(if $(filter http://% https://%,$(firstword $(REPO_URL))),pipx install 'git+$(REPO_URL).git@$(RELEASE_TAG)',$(or $(REPO_URL),$(NO_REPO_INFO)))"
	@printMakeValue   "Arbeitskopie" "make -C $${WORKSPACE_SQ} install"
	@printMakeHeading "Werkzeuge"
	@# Die Werkzeuge kommen mit den Tags aus .dev-tools.conf.sh über make setup nach .tools/.
	@printMakeValue   "$(PROJECTTOOLS_LABEL), $(BASHLIB_LABEL)" "make setup"
	@printMakeHeading "Werkzeuge selbst entwickeln"
	@$(call tool_checkout,PROJECT_TOOLS,$(PROJECTTOOLS_PACKAGE)); printMakeValue "$(PROJECTTOOLS_LABEL)" "$$checkout"
	@$(call tool_checkout,BASH_LIBS,$(BASHLIB_PACKAGE)); printMakeValue "$(BASHLIB_LABEL)" "$$checkout"
	@printMakeHeading "Links"
	@printMakeValue   "Repository" "$(or $(REPO_URL),$(NO_REPO_INFO))"
	@echo

# ─── Precheck ────────────────────────────────────────────────────────────────

# Ohne Hilfeeintrag: läuft vor tag-*. Verlangt eine lesbare BashLib und die Version aus
# .dev-tools.conf.sh, auch bei BASH_LIBS von außen; nennt sonst den nächsten Schritt.
.PHONY: precheck
precheck:
	@$(STATUS); [[ -r "$${BASH_LIBS}/version.lib.sh" ]] || { \
		status ✗ "BASH_LIBS enthält keine lesbare version.lib.sh: make setup" ERR >&2; exit 1; }
	@$(REQUIRE_STARTER); $(DEV_TOOLS) check bashlib

# Ohne Hilfeeintrag: verlangt ProjectTools in der Version aus .dev-tools.conf.sh; devtools nennt
# sonst den Installationsbefehl.
.PHONY: require-tools
require-tools:
	@$(REQUIRE_STARTER); $(DEV_TOOLS) check projecttools

# ─── Setup ───────────────────────────────────────────────────────────────────

##@ Setup

# Nach Konzept DevTools T-43: editierbar, Änderungen im Checkout wirken ohne Neuinstallation;
# --force ersetzt eine Release-Installation. Über devtools exec kommen Git-Abhängigkeiten mit
# rechnerlokaler Zuordnung aus den lokalen Repos, sonst von GitHub. Die deutschen Texte liest
# die Installation aus dem Quellbaum, deshalb vorher die .mo. Vor den Katalogen: Hauptcheckout
# und Starter, denn die .mo verlangen die .venv und die wiederum devtools.
.PHONY: install
install: require-main-checkout install-starter $(CATALOGS) ## clitheme für den User aus dieser Arbeitskopie installieren
	@devtools exec -- pipx install --force -e "$${WORKSPACE}"

# Ohne Hilfeeintrag: install nur im Hauptcheckout; ein Worktree verschwindet beim Aufräumen und
# hinterließe eine kaputte Installation. Ohne Git (Kopie des Makefiles) gibt es nichts zu prüfen.
# Den Apostroph im Pfad quotet SQ_APOS.
.PHONY: require-main-checkout
require-main-checkout:
	@$(STATUS); common=$$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || exit 0; \
		[[ "$$(git rev-parse --path-format=absolute --git-dir)" == "$$common" ]] || { \
		main=$$(dirname "$$common" | sed "s/'/$${SQ_APOS}/g"); \
		status ✗ "make install nur im Hauptcheckout: make -C '$$main' install" ERR >&2; exit 1; }

# Ohne Hilfeeintrag: Fehlt der Starter, installiert install ihn einmal je Rechner mit Quelle und
# Tag aus .dev-tools.conf.sh (Konzept DevTools T-43); die übrigen Targets nennen nur den Befehl.
.PHONY: install-starter
install-starter:
	@$(STATUS); command -v pipx >/dev/null || { \
		status ✗ "pipx fehlt: https://pipx.pypa.io/" ERR >&2; exit 1; }
	@command -v devtools >/dev/null || pipx install '$(DEVTOOLS_SOURCE)@$(DEVTOOLS_TAG)'

# Der einzige Einrichtungsweg, auch für agent-lessons (worktree_setup). Wiederholbar: die .venv
# gleicht er nur ab, wenn pyproject.toml neuer ist als die Stempeldatei. Die Werkzeuge kommen
# nach .tools/ im Checkout; außerhalb ändert setup nichts, auch nicht in parallelen Worktrees.
.PHONY: setup
setup: $(SETUP_STAMPS) ## Bereit zum Entwickeln: .venv, .tools/, Kataloge, Git-Hooks
	@git config core.hooksPath .githooks   # pre-commit: make docs-check
	@$(REQUIRE_STARTER); $(DEV_TOOLS) install

.PHONY: uninstall
uninstall: ## clitheme für den User entfernen (Gegenstück zu install)
	@$(STATUS); command -v pipx >/dev/null || { \
		status ✗ "pipx fehlt: https://pipx.pypa.io/" ERR >&2; exit 1; }
	@$(STATUS); if pipx list --short 2>/dev/null | grep -q '^$(PACKAGE) '; then pipx uninstall '$(PACKAGE)'; \
		else status ✓ "$(PACKAGE) ist nicht installiert" OK; fi

# Nach Konzept DevTools T-43: setzt den Checkout zurück; make setup richtet ihn wieder ein. Die
# Installation beim User (uninstall) und die Git-Konfiguration bleiben.
.PHONY: clean
clean: ## Checkout zurücksetzen: .venv, .tools/, dist/ und build/ entfernen
	@rm -rf -- "$${WORKSPACE}/$(VENV)" "$${WORKSPACE}/.tools" "$${WORKSPACE}/dist" "$${WORKSPACE}/build"
	@$(STATUS); status ✓ "Checkout zurückgesetzt, neu einrichten: make setup" OK

# Stempeldatei: nur setup legt sie an. Nicht .venv/bin/python als Ziel nehmen; es ist ein Link
# aufs System-Python und hätte dessen Zeitstempel.
#
# Bewusst nicht ensurePythonVenv aus BashLib python.lib.sh, das Interpreter, venv und pip in
# einem Aufruf abdeckt: Diese Regel läuft vor make setup, und BashLib kommt erst mit dessen
# Rezept nach .tools/ (setup hängt an $(SETUP_STAMPS), erst danach läuft devtools install).
# Außerdem ruft ensurePythonVenv pip selbst auf und käme nicht unter devtools exec. Das
# Makefile von ProjectTools hat dieselbe eigene Fassung aus demselben Grund.
$(VENV)/.installed: pyproject.toml
	@$(REQUIRE_STARTER)
	@$(STATUS); command -v "$${PYTHON_BOOTSTRAP}" >/dev/null || { \
		status ✗ "$${PYTHON_BOOTSTRAP} fehlt (PYTHON_BOOTSTRAP=… überschreibt)" ERR >&2; exit 1; }
	@$(STATUS); $(call python_at_least,"$${PYTHON_BOOTSTRAP}") || { \
		status ✗ "$${PYTHON_BOOTSTRAP} ist zu alt, clitheme verlangt ab $(PYTHON_MINIMUM)" ERR >&2; exit 1; }
	@test -x $(PYTHON) || "$${PYTHON_BOOTSTRAP}" -m venv $(VENV)
	@$(STATUS); $(call python_at_least,$(PYTHON)) || { \
		status ✗ "$(VENV) hat ein zu altes Python, verlangt ab $(PYTHON_MINIMUM): rm -rf $(VENV)" ERR >&2; exit 1; }
	@# Über devtools exec: Mit rechnerlokaler Zuordnung kämen Git-Abhängigkeiten aus den lokalen
	@# Repos, auch ungepusht.
	@$(STATUS); devtools exec -- $(PYTHON) -m pip install -q --disable-pip-version-check -e '.[dev]' || { \
		status ✗ "Pakete nicht installiert: Netz und Paketindex prüfen" ERR >&2; exit 1; }
	@touch "$@"
	@$(STATUS); status ✓ ".venv eingerichtet" OK

# Die .mo sind nicht im Git, damit parallele Tickets nicht an Binärdateien kollidieren; der
# Paketbau übersetzt sie selbst (setup.py).
%.mo: %.po $(VENV)/.installed
	@$(VENV)/bin/pybabel -q compile -i "$<" -o "$@"
	@$(STATUS); status ✓ "$@" OK

# Ohne Hilfeeintrag: Prüf-Targets richten nichts ein, sie melden eine fehlende oder veraltete
# Einrichtung.
.PHONY: require-setup
require-setup:
	@$(STATUS); $(MAKE) --no-print-directory -q $(SETUP_STAMPS) 2>/dev/null || { \
		status ✗ "Nicht eingerichtet oder veraltet: make setup" ERR >&2; exit 1; }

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
	@$(STATUS); status ✓ "Lint sauber" OK

.PHONY: format
format: require-setup ## Python-Dateien mit Ruff formatieren
	@$(RUFF) format src tests

.PHONY: messages
messages: require-setup ## Markierte Texte (_ und N_) zum Vergleich in build/cli_theme.pot
	@mkdir -p build
	@$(VENV)/bin/pybabel -q extract -k N_ --no-location -o build/cli_theme.pot src/cli_theme
	@$(STATUS); status ✓ "build/cli_theme.pot" OK

# ─── Paket ───────────────────────────────────────────────────────────────────

##@ Paket

# Paket für externe User: Wheel und sdist unter dist/; devtools prüft danach die Metadaten auf
# lokale Pfade (Fehler) und ungepushte Git-Tags (Hinweis), Konzept DevTools T-20.
.PHONY: build
build: $(SETUP_STAMPS) ## Wheel und sdist für externe User unter dist/ bauen und prüfen
	@rm -rf dist
	@out=$$($(PYTHON) -m build --outdir dist . 2>&1) || { printf '%s\n' "$$out" >&2; \
		$(STATUS); status ✗ "Paket nicht gebaut: Netz und Paketindex prüfen" ERR >&2; exit 1; }
	@$(REQUIRE_STARTER); $(DEV_TOOLS) check-dist dist/*

# Wie ein externer User oder CI: pipx in leerem PIPX_HOME, ohne rechnerlokale Zuordnung und GitHub;
# bricht bei einer direkten URL-Abhängigkeit ab, die PyPI ablehnt.
.PHONY: build-check
build-check: ## Gebautes Paket wie von PyPI prüfen: pipx, ohne lokale Repos und GitHub
	@scripts/build-check.sh

# ─── Versionierung ───────────────────────────────────────────────────────────

# Nach versioning-conventions: Die Version steht nur in pyproject.toml; anzeigen über BashLib
# (showProjectVersion, showReleaseTags), erhöhen über tag-version (ProjectTools).

##@ Versionierung

.PHONY: version
version: ## Version in pyproject.toml und letzter Release-Tag
	@$(REQUIRE_MAKE_LIB)
	@echo
	@showProjectVersion
	@echo

.PHONY: tags
tags: ## Die letzten 10 Release-Tags mit Nachricht
	@$(REQUIRE_MAKE_LIB)
	@echo
	@showReleaseTags 10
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
tag-major: require-tools precheck ## Major-Release {major}, inkompatibel  [MSG="..."]
tag-minor: require-tools precheck ## Minor-Release {minor}, neue Funktion  [MSG="..."]
tag-patch: require-tools precheck ## Patch-Release {patch}, Fehlerbehebung  [MSG="..."]
tag-major tag-minor tag-patch:
	@tag-version "$(patsubst tag-%,%,$@)" --message "$${MSG:-}"
	@LANGUAGE="$${CHANGELOG_LANGUAGE}" changelog --commit
	@tag-version --fast-forward
