# A short build report in the colors and spacing of the chosen clitheme theme.
#
# Run:  make report
# Needs the command clitheme (pipx install mmit-clitheme). Without it the
# report still appears, without colors and with the default spacing.

# clitheme export --make prints the path of a file with THEME_* variables.
# The minus makes the include optional, so this Makefile works without clitheme.
-include $(shell clitheme export --make 2>/dev/null)

# Defaults for a missing clitheme: no colors, the spacing of the theme classic.
# ?= keeps the values from clitheme; $(space) keeps spaces that make would drop.
space := $() $()
THEME_INDENT_GROUP  ?= $(space)$(space)
THEME_INDENT_TARGET ?= $(space)$(space)$(space)$(space)$(space)$(space)$(space)
THEME_INDENT_HINT   ?= $(THEME_INDENT_TARGET)
THEME_WIDTH_TARGET  ?= 21
THEME_COLUMN_GAP    ?= 2

# Colors only without NO_COLOR (https://no-color.org), even if it is empty.
ifeq ($(origin NO_COLOR),undefined)
RESET := $(if $(THEME_COLOR_GROUP),$(shell printf '\033[0m'))
else
THEME_COLOR_GROUP  :=
THEME_COLOR_TARGET :=
THEME_COLOR_VALUE  :=
THEME_COLOR_HINT   :=
RESET :=
endif

# $(call row,Label,Value): label in the first column, THEME_WIDTH_TARGET wide.
row = printf '%s%s%-*s%s%*s%s%s%s\n' '$(THEME_INDENT_TARGET)' \
	'$(THEME_COLOR_TARGET)' $(THEME_WIDTH_TARGET) '$(1)' '$(RESET)' \
	$(THEME_COLUMN_GAP) '' '$(THEME_COLOR_VALUE)' '$(2)' '$(RESET)'

.PHONY: report
report:
	@printf '%s%s%s%s\n' '$(THEME_INDENT_GROUP)' '$(THEME_COLOR_GROUP)' 'Build' '$(RESET)'
	@$(call row,Project,demo)
	@$(call row,Version,1.0.0)
	@printf '%s%s%s%s\n' '$(THEME_INDENT_HINT)' '$(THEME_COLOR_HINT)' 'Finished in 2 seconds.' '$(RESET)'
	@# Output ends with one blank line, so the next prompt does not stick to it.
	@echo
