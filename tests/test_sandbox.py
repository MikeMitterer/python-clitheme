"""Die Sandbox der Tests: Themes und Cache entstehen nur unter ihr, nie in den echten Ordnern."""

from pathlib import Path

from conftest import XDG_LOCATIONS, isolate


def test_sandbox_keeps_the_xdg_locations_of_the_user_out(tmp_path, monkeypatch):
    """Zeigt ein XDG-Ort von außen auf einen echten Ordner des Users, nimmt die Sandbox ihn
    nicht mit; sonst legten die Tests Themes und Cache dort an, und Prüfungen auf die
    Standardorte unter HOME scheiterten."""
    outside = tmp_path / "echter-ordner"
    for name in XDG_LOCATIONS:
        monkeypatch.setenv(name, str(outside))
    root = tmp_path / "sandbox"
    root.mkdir()

    env = isolate(root, monkeypatch)

    inside = [name for name in ("HOME", *XDG_LOCATIONS) if name in env]
    assert "HOME" in inside and "XDG_CONFIG_HOME" in inside, env
    for name in inside:
        assert Path(env[name]).is_relative_to(root), (name, env[name])
