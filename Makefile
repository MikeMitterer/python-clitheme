SHELL := bash

.DEFAULT_GOAL := help

# MSG (Nachricht für tag-*) unausgewertet übernehmen, vor dem ersten $(shell …): Make exportiert
# eine Variable von der Kommandozeile und wertet sie dabei aus; aus „$HOME“ würde „OME“, und ein
# $(shell …) in der Nachricht liefe. Im Rezept steht MSG nur als "$${MSG:-}".
override MSG := $(value MSG)
# Ebenso PYTHON_BOOTSTRAP (Interpreter für die .venv, unten), vor jedem $(shell …).
ifdef PYTHON_BOOTSTRAP
override PYTHON_BOOTSTRAP := $(value PYTHON_BOOTSTRAP)
endif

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

# Bricht ab, wenn pipx fehlt; install-starter und uninstall brauchen es. Bewusst nicht
# requireCommand aus BashLib: Die Meldung muss auch vor make setup lesbar sein, wenn es
# BashLib im Checkout noch nicht gibt. Im Rezept: @$(REQUIRE_PIPX)
REQUIRE_PIPX = $(STATUS); command -v pipx >/dev/null || { \
	status ✗ "pipx fehlt: https://pipx.pypa.io/" ERR >&2; exit 1; }

# Werkzeuge aus .tools/ im Checkout (make setup): ProjectTools-Befehle vorn im PATH. BashLib ist
# Voraussetzung (help, info, hints, version, Statuszeilen): ein von außen gesetztes BASH_LIBS geht
# vor, sonst die aus .tools/; ein global installiertes zählt nicht (DevTools T-20, q-12). Mit =
# statt :=, damit ein Target nach require-bash-libs (make setup) BashLib aus .tools/ sieht.
export PATH := $(WORKSPACE)/.tools/bin:$(PATH)
ifndef BASH_LIBS
BASH_LIBS = $(shell $(WORKSPACE_SQ)/.tools/bin/bashlib-path 2>/dev/null)
endif
export BASH_LIBS

# Interpreter für die .venv (makefile-conventions „Python für die .venv“, T-65): python3 aus dem
# PATH, ein gesetztes PYTHON_BOOTSTRAP geht vor. Python ist Voraussetzung; das Makefile sucht kein
# passendes und holt dafür vor setup nichts, auch keine BashLib. Interpreter und Mindestversion
# (requires-python in pyproject.toml) setzt make selbst ein, PYTHON_BOOTSTRAP gequotet.
PYTHON_BOOTSTRAP_SQ := '$(subst ',$(SQ_APOS),$(or $(PYTHON_BOOTSTRAP),python3))'
PYTHON_MINIMUM := $(shell sed -nE 's/^requires-python *= *">= *([0-9]+\.[0-9]+)".*/\1/p' pyproject.toml 2>/dev/null)
# Setzt $$py, in derselben Rezeptzeile zu nutzen; zu alt oder fehlend: Abbruch mit Grund.
REQUIRE_PYTHON = py=$(PYTHON_BOOTSTRAP_SQ); \
	found=$$("$$py" -c 'import sys; v = sys.version_info[:2]; print("%d.%d" % v); \
	sys.exit(v < tuple(map(int, sys.argv[1].split("."))))' $(PYTHON_MINIMUM) 2>/dev/null) || { \
	echo "  ✗ Python $(PYTHON_MINIMUM) oder neuer nötig, $$py ist $${found:-nicht installiert}$${found:+ ($$(command -v "$$py"))}: neueres Python installieren oder seinen Ordner im PATH vor /usr/bin stellen" >&2; \
	exit 1; }
# Fester Name, auch beim Aufruf nicht überschreibbar: Der Neubau einer toten .venv löscht sie.
override VENV   := .venv
override PYTHON := $(VENV)/bin/python
RUFF   := $(VENV)/bin/ruff
# Was setup herstellt und require-setup prüft: die .venv und die übersetzten Kataloge (.mo).
CATALOGS := $(patsubst %.po,%.mo,$(wildcard src/cli_theme/locales/*/LC_MESSAGES/*.po))
SETUP_STAMPS := $(VENV)/.installed $(CATALOGS)
# Paketname aus pyproject.toml, für pipx (uninstall). Bewusst nicht readPackageName aus
# BashLib: uninstall muss auch in einem Checkout ohne make setup laufen, in dem es BashLib
# noch nicht gibt.
PACKAGE := $(shell sed -n 's/^name = "\(.*\)"$$/\1/p' pyproject.toml 2>/dev/null)
SHELL_FILES := .githooks/pre-commit .dev-tools.conf.sh .docs-check.conf.sh .repo-status.conf.sh \
	examples/report.sh src/cli_theme/bash/cli.lib.sh src/cli_theme/bash/make.lib.sh bin/clilib-path

# ─── Ausgabe ─────────────────────────────────────────────────────────────────

# Ausgabe im CLI-Theme: make.lib.sh aus BashLib für help, info, hints, version und tags, die
# eigene cli.lib.sh (src/cli_theme/bash) für Statuszeilen. Das Makefile kennt keine Farben. Die THEME_*-Werte gibt es
# einmal je make-Lauf als CLITHEME_EXPORT weiter, aus dem clitheme dieses Checkouts (.venv),
# sonst dem installierten.
THEME_CMD := $(firstword $(wildcard $(VENV)/bin/clitheme) clitheme)
clitheme_export = $(eval clitheme_export := $$(shell $(THEME_CMD) export --bash 2>/dev/null))$(clitheme_export)

# Statuszeile „✓ Text“ über printThemeStatus aus der eigenen cli.lib.sh, nicht aus BashLib
# (T-68); sie liegt in jedem Checkout, auch vor make setup. Ohne clitheme (und ohne geerbten
# CLITHEME_EXPORT) schlicht: Die Lib gäbe sonst in jeder Rezeptzeile ihren Hinweis aus.
# Im Rezept: @$(STATUS); status ✓ "Text" OK   (Rolle OK, WARN oder ERR; Werte über die Umgebung)
STATUS = status() { \
	if { [[ -n $${CLITHEME_EXPORT:-} ]] || command -v clitheme >/dev/null; } && \
		source "$${WORKSPACE}/src/cli_theme/bash/cli.lib.sh"; \
	then printThemeStatus "$$@"; else printf '  %s %s\n' "$$1" "$$2"; fi; }

# Bricht ab, wenn make.lib.sh fehlt; vor make setup gibt es BashLib noch nicht. Wie im Makefile
# von ProjectTools. Im Rezept als erste Zeile: @$(REQUIRE_MAKE_LIB)
REQUIRE_MAKE_LIB = $(STATUS); [[ -r "$${BASH_LIBS}/make.lib.sh" ]] || { \
	status ✗ "BashLib fehlt, erst einrichten: make setup" ERR >&2; exit 1; }

# Liste der Makefiles unausgewertet über die Umgebung.
export HELP_FILES = $(value MAKEFILE_LIST)

# help, info und hints laden make.lib.sh über BASH_ENV in jede Rezeptzeile; so ergibt eine
# Rezeptzeile eine Ausgabezeile. Bash wertet BASH_ENV aus, darum der Verweis auf BASH_LIBS statt
# des Pfads. version und tags laden es im Rezept: Ein BASH_ENV dort gälte auch für ihre
# Vorbedingung require-bash-libs und das make setup darin.
help info hints: export BASH_ENV := $${BASH_LIBS}/make.lib.sh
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
	@printMakeValue PYTHON_BOOTSTRAP $(PYTHON_BOOTSTRAP_SQ)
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

.PHONY: hints
hints: ## Installationsbefehle, Werkzeuge und Links zum Kopieren anzeigen
	@$(REQUIRE_MAKE_LIB)
	@printMakeHeading "Installieren"
	@printMakeValue   "Aus Git" "$(if $(filter http://% https://%,$(firstword $(REPO_URL))),pipx install 'git+$(REPO_URL).git@$(RELEASE_TAG)',$(or $(REPO_URL),$(NO_REPO_INFO)))"
	@printMakeValue   "Arbeitskopie" "make -C $${WORKSPACE_SQ} install"
	@printMakeHeading "Werkzeuge"
	@# Die Werkzeuge kommen mit den Tags aus .dev-tools.conf.sh über make setup nach .tools/.
	@printMakeValue   "$(PROJECTTOOLS_LABEL), $(BASHLIB_LABEL)" "make setup"
	@# Wer ProjectTools oder BashLib selbst entwickelt, installiert deren Arbeitskopie im
	@# jeweiligen Repo; make hints nennt dort den Befehl. Kein Erkennen fremder Checkouts hier.
	@printMakeValue   "Selbst entwickeln" "make hints im Repo des Werkzeugs"
	@printMakeHeading "Links"
	@printMakeValue   "Repository" "$(or $(REPO_URL),$(NO_REPO_INFO))"
	@echo

# ─── Precheck ────────────────────────────────────────────────────────────────

# Ohne Hilfeeintrag: Fehlt BashLib, läuft make setup; fehlt es danach weiter, bricht es mit
# Grund ab. Als Vorbedingung, damit das Target danach BASH_LIBS neu ermittelt (makefile-
# conventions, „Frischer Klon“). Die Prüfung nach setup fragt bashlib-path direkt: BASH_LIBS
# dieses Targets steht schon fest.
.PHONY: require-bash-libs
require-bash-libs:
	@$(STATUS); test -r "$${BASH_LIBS}/version.lib.sh" || { $(MAKE) --no-print-directory setup && \
		test -r "$$("$${WORKSPACE}/.tools/bin/bashlib-path")/version.lib.sh"; } || { \
		status ✗ "BashLib fehlt auch nach make setup (.tools/bin/bashlib-path)" ERR >&2; exit 1; }

# Verlangt das Werkzeug $(1) in der Version aus .dev-tools.conf.sh. Fehlt es oder ist es zu alt,
# läuft einmal make setup; reicht das nicht (etwa ein Tag in .dev-tools.conf.sh, den es nicht
# gibt), nennt devtools den Grund (makefile-conventions, references/werkzeuge.md).
# Im Rezept: @$(call REQUIRE_TOOL,projecttools)
REQUIRE_TOOL = $(REQUIRE_STARTER); $(DEV_TOOLS) check $(1) >/dev/null 2>&1 || \
	{ $(MAKE) --no-print-directory setup && $(DEV_TOOLS) check $(1); }

# Ohne Hilfeeintrag: läuft vor tag-*. Verlangt BashLib (require-bash-libs) in der Version aus
# .dev-tools.conf.sh, auch bei BASH_LIBS von außen.
.PHONY: precheck
precheck: require-bash-libs
	@$(call REQUIRE_TOOL,bashlib)

# Ohne Hilfeeintrag: verlangt ProjectTools, wie precheck BashLib.
.PHONY: require-tools
require-tools:
	@$(call REQUIRE_TOOL,projecttools)

# ─── Setup ───────────────────────────────────────────────────────────────────

##@ Setup

# Nach Konzept DevTools T-43: editierbar, Änderungen im Checkout wirken ohne Neuinstallation;
# --force ersetzt eine Release-Installation. Über devtools exec kommen Git-Abhängigkeiten mit
# rechnerlokaler Zuordnung aus den lokalen Repos, sonst von GitHub. Die deutschen Texte liest
# die Installation aus dem Quellbaum, deshalb vorher die .mo. Die Stempel erst nach Hauptcheckout
# und Starter als eigener, stiller make-Lauf: Als Vorbedingung richteten sie in einem Worktree
# (oder mit -j) vor dem Abbruch ein; die .mo verlangen die .venv und die wiederum devtools.
.PHONY: install
install: require-main-checkout install-starter ## clitheme für den User aus dieser Arbeitskopie installieren
	@$(MAKE) --no-print-directory --silent $(SETUP_STAMPS)
	@# Bewusst nicht installEditablePackage aus BashLib: Es ruft pipx selbst auf und käme so
	@# nicht unter devtools exec. Dieselbe Zeile steht im Makefile von ProjectTools, das die
	@# Zuordnung ebenso braucht; BashLib braucht sie nicht und nutzt darum die Funktion.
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
	@$(REQUIRE_PIPX)
	@command -v devtools >/dev/null || pipx install '$(DEVTOOLS_SOURCE)@$(DEVTOOLS_TAG)'

# Der einzige Einrichtungsweg, auch für agent-lessons (worktree_setup). Wiederholbar: die .venv
# gleicht er nur ab, wenn sich die Abhängigkeiten geändert haben oder ihr Python nicht mehr
# startet ($(VENV)/.installed). Die Werkzeuge kommen
# nach .tools/ im Checkout; außerhalb ändert setup nichts, auch nicht in parallelen Worktrees.
.PHONY: setup
setup: $(SETUP_STAMPS) ## Bereit zum Entwickeln: .venv, .tools/, Kataloge, Git-Hooks
	@git config core.hooksPath .githooks   # pre-commit: make docs-check
	@$(REQUIRE_STARTER); $(DEV_TOOLS) install

.PHONY: uninstall
uninstall: ## clitheme für den User entfernen (Gegenstück zu install)
	@$(REQUIRE_PIPX)
	@$(STATUS); if pipx list --short 2>/dev/null | grep -q '^$(PACKAGE) '; then pipx uninstall '$(PACKAGE)'; \
		else status ✓ "$(PACKAGE) ist nicht installiert" OK; fi

# Nach Konzept DevTools T-43: setzt den Checkout zurück; make setup richtet ihn wieder ein. Die
# Installation beim User (uninstall) und die Git-Konfiguration bleiben.
.PHONY: clean
clean: ## Checkout zurücksetzen: .venv, .tools/, dist/ und build/ entfernen
	@rm -rf -- "$${WORKSPACE}/$(VENV)" "$${WORKSPACE}/.tools" "$${WORKSPACE}/dist" "$${WORKSPACE}/build"
	@$(STATUS); status ✓ "Checkout zurückgesetzt, neu einrichten: make setup" OK

# Stempeldatei: nur setup legt sie an. Hängt auch an .venv/bin/python (makefile-conventions
# „Tote .venv“, T-65): Fehlt der Link oder zeigt er ins Leere, etwa nachdem Homebrew eine
# Python-Version entfernt hat, ist die Einrichtung veraltet, auch für require-setup. Sein
# Zeitstempel ist der des Pythons dahinter; nach einem Update installiert setup die Pakete einmal neu.
#
# Bewusst nicht ensurePythonVenv aus BashLib python.lib.sh: Diese Regel läuft vor make setup und
# bei toter .venv, BashLib kommt erst mit setup nach .tools/. Außerdem ruft ensurePythonVenv pip
# selbst auf und käme nicht unter devtools exec.
#
# Der Stempel der Abhängigkeiten hängt an ihnen ohne Version (devtools tstamp ab DevTools v0.10.0,
# makefile-conventions „Einrichtungsstempel“), nicht an der ganzen pyproject.toml: Sonst gälte die
# Einrichtung nach jedem Versionssprung als veraltet. tstamp schreibt .venv/.dependencies nur, wenn
# sich Abhängigkeiten oder Befehle ändern; beim Einlesen, damit make -q (require-setup) den neuen
# Stand sieht. Fehlt devtools dabei, legt die Regel darunter den Stempel an und meldet den
# fehlenden Starter. Über $(DEV_TOOLS), damit der Starter auch im pre-commit-Hook keine
# Git-Variablen weitergibt.
DEPENDENCIES := $(VENV)/.dependencies
TSTAMP = $(REQUIRE_STARTER); $(DEV_TOOLS) tstamp $(DEPENDENCIES) pyproject.toml
$(shell $(DEV_TOOLS) tstamp $(DEPENDENCIES) pyproject.toml 2>/dev/null)

$(DEPENDENCIES):
	@$(TSTAMP)

$(VENV)/.installed: $(DEPENDENCIES) $(PYTHON)
	@$(REQUIRE_STARTER)
	@# Ist die venv ein Link oder startet ihr Python nicht, neu anlegen: pip schriebe sonst ins
	@# Ziel des Links. rm -rf entfernt bei einem Link nur den Link, nie sein Ziel. Mit der venv geht
	@# auch der Stempel der Abhängigkeiten; im selben Rezept neu schreiben. Scheitert ein Schritt,
	@# scheitert das Rezept.
	@[[ ! -L $(VENV) ]] && $(PYTHON) -c '' 2>/dev/null || { $(REQUIRE_PYTHON); rm -rf $(VENV) && \
		"$$py" -m venv $(VENV) && { $(TSTAMP); }; }
	@# Über devtools exec: Mit rechnerlokaler Zuordnung kämen Git-Abhängigkeiten aus den lokalen
	@# Repos, auch ungepusht.
	@$(STATUS); devtools exec -- $(PYTHON) -m pip install -q --disable-pip-version-check -e '.[dev]' || { \
		status ✗ "Pakete nicht installiert: Netz und Paketindex prüfen" ERR >&2; exit 1; }
	@touch "$@"
	@$(STATUS); status ✓ ".venv eingerichtet" OK

# Leere Regel: Fehlt .venv/bin/python, ist die Einrichtung veraltet, statt dass make mit „keine
# Regel“ abbricht. Mit Rezept installierte setup die Pakete erst beim zweiten Aufruf.
$(PYTHON): ;

# Die .mo sind nicht im Git, damit parallele Tickets nicht an Binärdateien kollidieren; der
# Paketbau übersetzt sie selbst (setup.py).
%.mo: %.po $(VENV)/.installed
	@$(VENV)/bin/pybabel -q compile -i "$<" -o "$@"
	@$(STATUS); status ✓ "$@" OK

# Ohne Hilfeeintrag: Fehlt die Einrichtung oder ist sie veraltet, läuft make setup; sonst
# nichts. Braucht kein BashLib, das im frischen Klon erst mit setup kommt (makefile-conventions,
# „Einrichtungsvertrag für setup“).
.PHONY: require-setup
require-setup:
	@$(MAKE) --no-print-directory --question $(SETUP_STAMPS) 2>/dev/null || \
		$(MAKE) --no-print-directory setup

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
test: require-setup docs-check ## Doku-Prüfung und Tests  [ARGS="-k name"]
	@$(PYTHON) -m pytest -q $(ARGS)

.PHONY: docs-check
docs-check: require-tools ## Nutzerdoku gegen das Projekt prüfen (Links, Befehle, Variablen)
	@docs-check --run

.PHONY: lint
lint: require-setup ## Ruff (Lint und Format), Shellcheck und das Deno-Paket
	@$(RUFF) check -q src tests
	@$(RUFF) format -q --check src tests
	@shellcheck $(SHELL_FILES)
	@# Deno-Paket (src/cli_theme/deno): Format und Lint nach dessen deno.json; ohne deno
	@# übersprungen wie dessen Tests (tests/test_deno.py).
	@$(STATUS); if command -v deno >/dev/null; then cd src/cli_theme/deno && deno fmt -q --check && deno lint -q; \
		else status ⚠ "deno fehlt: Deno-Paket nicht geprüft" WARN; fi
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

# Wie ein externer User oder CI (DevTools T-50): devtools build-check installiert das Wheel aus
# dist/ in eine frische venv ohne rechnerlokale Zuordnung und startet clitheme; --pypi bricht bei
# einer direkten URL-Abhängigkeit ab, die PyPI ablehnt. Python wie für die .venv (REQUIRE_PYTHON).
# Im Rezept: @$(BUILD_CHECK)
BUILD_CHECK = $(REQUIRE_STARTER); $(REQUIRE_PYTHON); $(DEV_TOOLS) build-check --pypi --python "$$py" \
	-- clitheme --version

.PHONY: build-check
build-check: ## Gebautes Paket wie von PyPI prüfen, ohne lokale Repos
	@$(BUILD_CHECK)

# Hochladen mit publish aus ProjectTools (ab v0.14.0, T-60): twine aus der .venv, die Zugangsdaten
# liest nur twine aus ~/.pypirc. Nach PyPI nur vom Release-Tag (Release-Regel von publish, auch
# direkt nach make tag-*). Vorher frisch bauen und wie build-check prüfen, als Rezeptzeile statt
# Voraussetzung, damit es auch unter make -j nach build läuft. Hochladen löst nur der Mensch aus.
.PHONY: publish-test publish
publish-test: build require-tools ## Paket auf TestPyPI veröffentlichen, Probelauf vor publish
	@$(BUILD_CHECK)
	@publish testpypi dist/*

publish: build require-tools ## Paket {version} auf PyPI veröffentlichen, nur vom Release-Tag
	@$(BUILD_CHECK)
	@publish pypi dist/*

# ─── Versionierung ───────────────────────────────────────────────────────────

# Nach versioning-conventions: Die Version steht nur in pyproject.toml; anzeigen über BashLib
# (showProjectVersion, showReleaseTags), erhöhen über tag-version (ProjectTools).

##@ Versionierung

.PHONY: version
version: require-bash-libs ## Version in pyproject.toml und letzter Release-Tag
	@echo
	@source "$${BASH_LIBS}/make.lib.sh" && showProjectVersion
	@echo

.PHONY: tags
tags: require-bash-libs ## Die letzten 10 Release-Tags mit Nachricht
	@echo
	@source "$${BASH_LIBS}/make.lib.sh" && showReleaseTags 10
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
