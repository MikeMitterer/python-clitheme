# A short build report in the colors and spacing of the chosen clitheme theme.
# It shows headings, rows, status lines in all colors, a list and a hint.
#
# Run:  make report
# Needs GNU Make, Bash and the command clitheme (pipx install mmit-clitheme).
# Without clitheme the report still appears, without colors and with the
# default spacing.

SHELL := bash

# clitheme export --make prints the path of a file with THEME_* variables.
# The minus makes the include optional, so this Makefile works without clitheme.
-include $(shell clitheme export --make 2>/dev/null)

# Defaults for a missing clitheme: no colors, the spacing of the theme classic.
# ?= keeps the values from clitheme; $(space) keeps spaces that make would drop.
space := $() $()
THEME_NAME          ?= none
THEME_INDENT_GROUP  ?= $(space)$(space)
THEME_INDENT_TARGET ?= $(space)$(space)$(space)$(space)$(space)$(space)$(space)
THEME_INDENT_HINT   ?= $(THEME_INDENT_TARGET)
THEME_WIDTH_TARGET  ?= 21
THEME_WIDTH_COLUMN  ?= 12
THEME_COLUMN_GAP    ?= 2
THEME_GROUP_SPACING ?= 1

# Colors only without NO_COLOR (https://no-color.org), even if it is empty.
# Make cannot tell whether its output goes to a terminal; set NO_COLOR for a pipe.
USE_COLOR := $(if $(filter undefined,$(origin NO_COLOR)),$(THEME_COLOR_GROUP))
color      = $(if $(USE_COLOR),$(1))
RESET     := $(if $(USE_COLOR),$(shell printf '\033[0m'))

# $(call line,INDENT,COLOR,TEXT): one line of TEXT in COLOR.
line = printf '%s%s%s%s\n' '$(1)' '$(call color,$(2))' '$(3)' '$(RESET)'

# $(call heading,TEXT[,first]): THEME_GROUP_SPACING blank lines, then the
# heading; with first (the first heading) no blank lines.
heading = $(if $(2),,for (( i = 0; i < $(THEME_GROUP_SPACING); i++ )); do echo; done;) \
	$(call line,$(THEME_INDENT_GROUP),$(THEME_COLOR_GROUP),$(1))

# $(call row,LABEL,VALUE[,VALUE_COLOR[,WIDTH]]): label in the first column,
# WIDTH wide (default THEME_WIDTH_TARGET), then the value after the gap.
row = printf '%s%s%-*s%s%*s%s%s%s\n' '$(THEME_INDENT_TARGET)' \
	'$(call color,$(THEME_COLOR_TARGET))' $(or $(4),$(THEME_WIDTH_TARGET)) '$(1)' '$(RESET)' \
	$(THEME_COLUMN_GAP) '' '$(call color,$(or $(3),$(THEME_COLOR_VALUE)))' '$(2)' '$(RESET)'

# Width of the first column for the list below: THEME_WIDTH_TARGET, or for a
# longer label the smallest multiple of THEME_WIDTH_COLUMN that fits label and
# gap, so lists line up with each other.
LONGEST    := dist/demo-1.0.0-py3-none-any.whl
LIST_WIDTH := $(shell n=$$(printf '%s' '$(LONGEST)' | wc -m); w=$(THEME_WIDTH_TARGET); \
	s=$(THEME_WIDTH_COLUMN); g=$(THEME_COLUMN_GAP); \
	(( n > w )) && w=$$(( (n + g + s - 1) / s * s - g )); echo $$w)

.PHONY: report
report:
	@$(call heading,Build,first)
	@$(call row,Project,demo)
	@$(call row,Theme,$(THEME_NAME),$(THEME_COLOR_ACCENT))
	@$(call row,Server,build-01,$(THEME_COLOR_SERVER))
	@$(call line,$(THEME_INDENT_HINT),$(THEME_COLOR_HINT),Finished in 2 seconds.)
	@$(call heading,Checks)
	@$(call line,$(THEME_INDENT_TARGET),$(THEME_COLOR_SUCCESS),✓ Tests passed)
	@$(call line,$(THEME_INDENT_TARGET),$(THEME_COLOR_WARNING),! 2 options are deprecated)
	@$(call line,$(THEME_INDENT_TARGET),$(THEME_COLOR_DANGER),✗ Upload failed: no network)
	@$(call heading,Files)
	@$(call row,dist/demo-1.0.0.tar.gz,Source archive,$(THEME_COLOR_DESC),$(LIST_WIDTH))
	@$(call row,$(LONGEST),Wheel for every platform,$(THEME_COLOR_DESC),$(LIST_WIDTH))
	@# Output ends with one blank line, so the next prompt does not stick to it.
	@echo
