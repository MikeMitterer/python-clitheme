# A short build report, a help, settings and hints in the colors and spacing of
# the chosen clitheme theme, through make.lib.sh and cli.lib.sh, the Bash
# libraries that come with clitheme. One recipe line prints one line.
#
# Run:  make help, make report, make info or make hints
# Needs GNU Make, Bash 5 and clitheme (pipx install mmit-clitheme), which
# brings the libraries and clilib-path, the command that names their folder.

SHELL := bash
.DEFAULT_GOAL := help

export PROJECT_NAME := $(notdir $(CURDIR))
# The example has no version file; a real project reads the version from it.
export PROJECT_VERSION := 1.0.0
export DEPLOY_HOST := build-01.example.com
export CLI_LIBS := $(shell clilib-path)
export HELP_FILES = $(value MAKEFILE_LIST)
# The theme once per make run instead of once per recipe line; an inherited
# export counts, so a calling make reads the theme only once.
ifndef CLITHEME_EXPORT
CLITHEME_EXPORT := $(shell clitheme export --bash 2>/dev/null)
endif
export CLITHEME_EXPORT
# Loads make.lib.sh (with cli.lib.sh) into every recipe line of these targets
help info hints report deploy server-DANGER-reset: export BASH_ENV := $${CLI_LIBS}/make.lib.sh

##@ Help

.PHONY: help
help: ## Show this help
	@showMakeTargets "$${PROJECT_NAME} $${PROJECT_VERSION}" $${HELP_FILES}

.PHONY: info
info: ## Show the settings of this Makefile
	@echo
	@printThemeValue PROJECT_NAME    "$${PROJECT_NAME}"
	@printThemeValue PROJECT_VERSION "$${PROJECT_VERSION}"
	@printThemeValue DEPLOY_HOST     "$${DEPLOY_HOST}"
	@printThemeValue CLI_LIBS        "$${CLI_LIBS}"
	@printThemeValue THEME_NAME      "$${THEME_NAME}"
	@echo

.PHONY: hints
hints: ## Show tips for the theme of this output
	@printThemeHeading "Theme"
	@printThemeValue "Pick a theme"    "clitheme use ocean"
	@printThemeValue "Only this run"   "CLI_THEME=ocean make report"
	@printThemeValue "All themes"      "clitheme list"
	@printThemeHeading "Output"
	@printThemeValue "Without colors"  "NO_COLOR=1 make report"
	@printThemeValue "In German"       "LANG=de_AT.UTF-8 make help"
	@echo

##@ Report

.PHONY: report
report: ## Print a short build report
	@printThemeHeading "Build"
	@printThemeValue "Project" "demo"
	@printThemeRow "Theme" "$$(themeAccent "$${THEME_NAME}")"
	@printThemeRow "Server" "$$(themeMark build-01)"
	@printThemeHint "Finished in 2 seconds."
	@printThemeHeading "Checks"
	@printThemeStatus "✓" "Tests passed" OK
	@printThemeStatus "!" "2 options are deprecated" WARN
	@printThemeStatus "✗" "Upload failed: no network" ERR
	@printThemeHeading "Files"
	@printThemeRow "dist/demo-1.0.0.tar.gz" "Source archive"
	@printThemeRow "dist/demo-1.0.0-py3-none-any.whl" "Wheel for every platform"
	@# Output ends with one blank line, so the next prompt does not stick to it.
	@echo

# ##R and ##D show server targets in the server and danger colors of the theme.
# In this example they only print what a real target would do.
##@ Server — SSH → build-01, writes

.PHONY: deploy
deploy: ##R Copy the build to the server (example: does nothing)
	@printThemeStatus "!" "Example only: nothing was copied to $${DEPLOY_HOST}" WARN
	@echo

##@ Server DANGER — SSH → build-01, destructive

.PHONY: server-DANGER-reset
server-DANGER-reset: ##D Delete the build on the server (example: does nothing)
	@printThemeStatus "!" "Example only: nothing was deleted on $${DEPLOY_HOST}" WARN
	@echo
