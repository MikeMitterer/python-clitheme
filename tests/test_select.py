"""clitheme use und list: Theme auf der Kommandozeile wählen, gespeichert unter XDG_CONFIG_HOME;
CLI_THEME geht vor."""

import re
import shutil
import subprocess

import pytest

from cli_theme import template_names, template_text

# C_HEAD als Escape-Folge in classic (bold+11) und ocean (bold+208).
CLASSIC_HEAD = "\x1b[1;38;5;11m"
OCEAN_HEAD = "\x1b[1;38;5;208m"


@pytest.fixture
def cache(sandbox):
    """Eigener XDG_CACHE_HOME der Sandbox, nie der Cache des Menschen."""
    sandbox.env["XDG_CACHE_HOME"] = str(sandbox.root / "cache")


def active(listing: str) -> list[str]:
    """Namen der als wirksam markierten Zeilen in der Ausgabe von list."""
    return re.findall(r"(?m)^ +(\S+) .*\(active", listing)


def test_use_saves_choice_for_new_processes(sandbox, cache):
    """list nennt alle Vorlagen und markiert classic; nach use ocean nutzen path, show und
    export in neuen Prozessen ohne CLI_THEME ocean, und list markiert ocean."""
    listing = sandbox.run("list").stdout
    for name in template_names():
        assert re.search(rf"(?m)^ +{name} ", listing), (name, listing)
    assert active(listing) == ["classic"], listing

    result = sandbox.run("use", "ocean")
    assert "ocean" in result.stdout and result.stderr == "", result
    assert (sandbox.themes / "selected").read_text() == "ocean\n"
    assert sandbox.theme("ocean").read_text() == template_text("ocean")

    assert sandbox.run("path").stdout == f"{sandbox.theme('ocean')}\n"
    show = sandbox.run("show").stdout
    assert re.search(r"(?m)^ +C_HEAD +bold\+208 ", show), show
    assert re.search(r"(?m)^ +Chosen by +clitheme use$", show), show
    exported = sandbox.run("export", "--json").stdout
    assert '"THEME_NAME": "ocean"' in exported and '"THEME_ORIGIN": "clitheme use"' in exported
    assert active(sandbox.run("list").stdout) == ["ocean"]


def test_cli_theme_wins_over_saved_choice(sandbox, cache):
    """CLI_THEME geht vor; use speichert trotzdem und weist darauf hin, dass die Wahl so nicht
    wirkt, auch bei ungültigem CLI_THEME mit Exit 0. Ohne CLI_THEME gilt sie."""
    sandbox.env["CLI_THEME"] = "../evil"
    result = sandbox.run("use", "night")
    assert "CLI_THEME=../evil" in result.stdout and "unset CLI_THEME" in result.stdout, result
    sandbox.env["CLI_THEME"] = "night"
    result = sandbox.run("use", "ocean")
    assert "CLI_THEME=night" in result.stdout and "unset CLI_THEME" in result.stdout, result
    assert sandbox.run("path").stdout == f"{sandbox.theme('night')}\n"
    assert active(sandbox.run("list").stdout) == ["night"]
    del sandbox.env["CLI_THEME"]
    assert "CLI_THEME" not in sandbox.run("use", "ocean").stdout
    assert sandbox.run("path").stdout == f"{sandbox.theme('ocean')}\n"


def test_use_refuses_unknown_and_invalid_names(sandbox):
    """Ein unbekannter Name oder einer mit Pfadteilen endet mit Exit 1 und Meldung; die bisherige
    Wahl bleibt, und außerhalb des Ordners entsteht nichts."""
    sandbox.run("use", "ocean")
    selected = sandbox.themes / "selected"
    result = sandbox.run("use", "nope", code=1)
    assert "Unknown theme 'nope'" in result.stderr and "classic" in result.stderr, result.stderr
    result = sandbox.run("use", "../evil", code=1)
    assert "Invalid theme name '../evil'" in result.stderr, result.stderr
    assert selected.read_text() == "ocean\n"
    assert not (sandbox.root / "config" / "evil.theme").exists()
    assert sorted(path.name for path in sandbox.themes.iterdir()) == ["ocean.theme", "selected"]


def test_own_theme_file_is_available(sandbox):
    """Eine eigene Theme-Datei im Ordner erscheint in list und lässt sich wählen."""
    sandbox.themes.mkdir(parents=True)
    sandbox.theme("mine").write_text(template_text())
    assert re.search(r"(?m)^ +mine ", sandbox.run("list").stdout)
    sandbox.run("use", "mine")
    assert sandbox.run("path").stdout == f"{sandbox.theme('mine')}\n"


def test_damaged_choice_falls_back_to_classic_with_notice(sandbox, cache):
    """Eine beschädigte gespeicherte Wahl: show, list und export laufen mit classic und nennen
    den Befund; nichts stürzt ab."""
    sandbox.run("install")
    (sandbox.themes / "selected").write_text("../evil\n")
    assert sandbox.run("path").stdout == f"{sandbox.theme()}\n"
    show = sandbox.run("show").stdout
    assert "invalid theme name '../evil'" in show and "clitheme use" in show, show
    listing = sandbox.run("list")
    assert active(listing.stdout) == ["classic"] and "invalid theme name" in listing.stdout
    exported = sandbox.run("export", "--json").stdout
    assert '"THEME_NAME": "classic"' in exported and "invalid theme name" in exported


@pytest.mark.skipif(not (shutil.which("bash") and shutil.which("make")), reason="bash/make fehlt")
def test_switch_reaches_bash_and_make_without_further_steps(sandbox, cache):
    """Ein Bash-Skript mit eval "$(clitheme export --bash)" und ein Makefile mit -include
    $(shell clitheme export --make) zeigen nach use sofort die neuen Farben; der Cache von
    vorher liefert sie nicht mehr."""
    sandbox.run("install")
    script = sandbox.root / "consumer.sh"
    script.write_text(
        f'eval "$({sandbox.command} export --bash)"\nprintf %s "$THEME_COLOR_GROUP"\n'
    )
    makefile = sandbox.root / "Makefile"
    makefile.write_text(
        f"-include $(shell {sandbox.command} export --make)\n"
        "all: ; @printf %s '$(THEME_COLOR_GROUP)'\n"
    )

    def consumers() -> tuple[str, str]:
        bash = subprocess.run(
            ["bash", str(script)], env=sandbox.env, capture_output=True, text=True, check=True
        )
        make = subprocess.run(
            ["make", "-s", "-f", str(makefile)],
            cwd=sandbox.root,
            env=sandbox.env,
            capture_output=True,
            text=True,
            check=True,
        )
        return bash.stdout, make.stdout

    assert consumers() == (CLASSIC_HEAD, CLASSIC_HEAD)
    sandbox.run("use", "ocean")
    assert consumers() == (OCEAN_HEAD, OCEAN_HEAD)
    sandbox.run("use", "classic")
    assert consumers() == (CLASSIC_HEAD, CLASSIC_HEAD)
