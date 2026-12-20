import os
import zipfile
from pathlib import Path

import pytest

from emucore import cemu_packs, mods
from emucore.catalog import EMULATORS, SYSTEMS, system_for_extension
from emucore.config import Config
from emucore.launch import LaunchError, build_command
from emucore.library import scan


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setenv("EMUCORE_HOME", str(tmp_path / "home"))
    return Config(tmp_path / "cfg.json")


def fake_exe(tmp_path, name="dolphin-emu"):
    p = tmp_path / "bin" / name
    p.parent.mkdir(exist_ok=True)
    p.write_text("")
    return p


def test_every_system_points_to_known_emulator():
    for s in SYSTEMS.values():
        assert all(e in EMULATORS for e in s.emulators)


def test_extension_lookup():
    assert system_for_extension(".NES").id == "nes"
    assert system_for_extension(".wua").id == "wiiu"
    assert system_for_extension(".txt") is None


def test_missing_exe(cfg):
    with pytest.raises(LaunchError):
        build_command(cfg, "cemu", "x.wua")


def test_dolphin_command(cfg, tmp_path):
    cfg.set_exe("dolphin", str(fake_exe(tmp_path)))
    cfg.set("dolphin", "fullscreen", True)
    cfg.set("dolphin", "backend", "Vulkan")
    cfg.set("dolphin", "extra_args", "-C Foo.Bar=1")
    cmd = build_command(cfg, "dolphin", "/g/a.rvz")
    assert cmd[1] == "-u"
    assert "Dolphin.Display.Fullscreen=True" in cmd
    assert cmd[cmd.index("-v") + 1] == "Vulkan"
    assert "Graphics.Settings.HiresTextures=True" in cmd  # texturas activadas por defecto
    assert cmd[-3:] == ["-b", "-e", "/g/a.rvz"] or cmd[-2:] == ["-e", "/g/a.rvz"]
    assert "Foo.Bar=1" in cmd


def test_cemu_portable_dir(cfg, tmp_path):
    exe = fake_exe(tmp_path, "Cemu")
    cfg.set_exe("cemu", str(exe))
    build_command(cfg, "cemu", "g.wua")
    assert (exe.parent / "portable").is_dir()


def test_library_scan(tmp_path):
    (tmp_path / "a.nes").write_text("")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.nsp").write_text("")
    (tmp_path / "c.txt").write_text("")
    games = scan([str(tmp_path)])
    assert {(g.title, g.system_id) for g in games} == {("a", "nes"), ("b", "switch")}


def test_graphic_packs_roundtrip(tmp_path):
    d = tmp_path / "portable"
    rules = d / "graphicPacks/downloadedGraphicPacks/BotW/Resolution/rules.txt"
    rules.parent.mkdir(parents=True)
    rules.write_text(encoding="utf-8", data='[Definition]\ntitleIds = 00050000101c9300\nname = "Resolución"\npath = "BotW/Resolution"\n')
    (p,) = cemu_packs.scan(d)
    assert p.name == "Resolución" and not p.enabled
    cemu_packs.set_enabled(d, p.rel, True)
    assert cemu_packs.scan(d)[0].enabled
    cemu_packs.set_enabled(d, p.rel, False)
    assert not cemu_packs.scan(d)[0].enabled
    assert 'disabled="true"' in (d / "settings.xml").read_text(encoding="utf-8")


def test_settings_xml_preserved(tmp_path):
    d = tmp_path
    (d / "settings.xml").write_text("<content><language>0</language></content>", encoding="utf-8")
    cemu_packs.set_enabled(d, "graphicPacks/x/rules.txt", True)
    assert "<language>0</language>" in (d / "settings.xml").read_text(encoding="utf-8")


def test_mods_paths_and_safety(tmp_path):
    kind = EMULATORS["dolphin"].mods[0]
    f = mods.kind_dir(tmp_path, kind, "GALE01")
    assert f == tmp_path / "Load/Textures/GALE01"
    with pytest.raises(ValueError):
        mods.kind_dir(tmp_path, kind, "../evil")
    src = tmp_path / "pack.zip"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("tex1.png", "x")
    dest = mods.add_item(f, src)
    assert (dest / "tex1.png").exists()
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("../x", "x")
    with pytest.raises(ValueError):
        mods.add_item(f, bad)
    mods.remove_item(f, dest)
    assert not dest.exists()


def test_english_translations_complete(cfg):
    """Todo texto visible del catálogo y de la interfaz debe tener traducción al inglés."""
    from emucore import i18n
    texts = set()
    for e in EMULATORS.values():
        texts.update(s.label for s in e.settings)
        texts.update(k.label for k in e.mods)
        texts.update(k.help for k in e.mods if k.help)
        texts.update(k.needs_id for k in e.mods if k.needs_id)
        if e.notes:
            texts.add(e.notes)
    missing = sorted(t for t in texts if t not in i18n.EN)
    assert not missing, missing


def test_language_switch():
    from emucore import i18n
    i18n.set_language("en")
    assert i18n.tr("Jugar") == "Play"
    assert i18n.tr("{n} de {total} juegos", n=1, total=2) == "1 of 2 games"
    i18n.set_language("es")
    assert i18n.tr("Jugar") == "Jugar"
    assert i18n.resolve("auto") in ("es", "en")


def test_settings_roundtrip(tmp_path):
    from emucore import settingsdb as sdb
    sdb.save("eden", tmp_path, {"config/qt-config.ini": {("Renderer", "backend"): "0"}})
    rows = sdb.load("eden", tmp_path)
    assert any(o.key == "backend" and v == "0" for _f, o, v in rows)
    assert len(sdb.dolphin_schema()) > 200


def test_controls_roundtrip(tmp_path):
    from emucore import controls as c
    v = c.load("eden", tmp_path); v["a"] = 88; v["lstick_axis.up"] = 87
    c.save("eden", tmp_path, v)
    r = c.load("eden", tmp_path)
    assert r["a"] == 88 and r["lstick_axis.up"] == 87 and r["lstick_axis.down"] == 83
    v = c.load("azahar", tmp_path); v["b"] = 66; c.save("azahar", tmp_path, v)
    assert c.load("azahar", tmp_path)["b"] == 66


def test_controls_all_emulators(tmp_path):
    pytest = __import__("pytest")
    pytest.importorskip("PySide6")
    from emucore import controls as c
    for emu, key, val in [("cemu", "1", 0x58), ("melonds", "A", 0x58), ("snes9x", "A", 0x58),
                          ("project64", "ButtonA", 0x58), ("dolphin", "GC:Buttons/A", "X"), ("nes", "A", 0x58)]:
        d = tmp_path / emu
        v = c.load(emu, d); v[key] = val; c.save(emu, d, v)
        assert c.load(emu, d)[key] == val


def test_switch_setup(tmp_path):
    import zipfile
    from emucore import switch_setup as ss
    k = tmp_path / "prod.keys"; k.write_text("master_key_00 = 00")
    assert ss.install_keys(tmp_path / "d", k) == ["prod.keys"]
    z = tmp_path / "fw.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("a.nca", b"1"); f.writestr("sub/b.cnmt.nca", b"2"); f.writestr("x.txt", b"3")
    assert ss.install_firmware(tmp_path / "d", z) == 2 and ss.firmware_status(tmp_path / "d") == 2
