# A short build report and a help in the colors and spacing of the chosen
# clitheme theme, through make.lib.sh and cli.lib.sh, the Bash libraries that
# come with clitheme. One recipe line prints one line.
#
# Run:  make report   or   make help
# Needs GNU Make, Bash 5 and clitheme (pipx install mmit-clitheme), which
# brings the libraries and clilib-path, the command that names their folder.

SHELL := bash
.DEFAULT_GOAL := help

export PROJECT_NAME := $(notdir $(CURDIR))
export CLI_LIBS := $(shell clilib-path)
export HELP_FILES = $(value MAKEFILE_LIST)
# The theme once per make run instead of once per recipe line
export CLITHEME_EXPORT := $(shell clitheme export --bash 2>/dev/null)
# Loads make.lib.sh (with cli.lib.sh) into every recipe line of these targets
help report: export BASH_ENV := $${CLI_LIBS}/make.lib.sh

##@ Example

.PHONY: help
help: ## Show this help
	@showMakeTargets "$${PROJECT_NAME}" $${HELP_FILES}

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
