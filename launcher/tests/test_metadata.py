import struct
from pathlib import Path

import pytest

from emucore import library, metadata, online
from emucore.catalog import system_for_extension


def w(p: Path, data: bytes) -> Path:
    p.write_bytes(data)
    return p


def test_snes_header(tmp_path):
    rom = bytearray(0x10000)
    title = b"SUPER MARIO WORLD".ljust(21)
    rom[0x7FC0:0x7FC0 + 21] = title
    struct.pack_into("<HH", rom, 0x7FC0 + 0x1C, 0x1234, 0x1234 ^ 0xFFFF)
    assert metadata.read_snes(w(tmp_path / "a.sfc", bytes(rom))).title == "SUPER MARIO WORLD"
    assert metadata.read_snes(w(tmp_path / "b.sfc", bytes(0x10000))).title is None


def test_n64_byte_orders(tmp_path):
    z64 = bytearray(0x1000)
    z64[:4] = b"\x80\x37\x12\x40"
    z64[0x20:0x34] = b"SUPER MARIO 64".ljust(20)
    z64[0x3B:0x3F] = b"NSME"
    assert metadata.read_n64(w(tmp_path / "a.z64", bytes(z64))).title == "SUPER MARIO 64"
    v64 = bytearray(z64)
    for i in range(0, 0x40, 2):
        v64[i], v64[i + 1] = z64[i + 1], z64[i]
    m = metadata.read_n64(w(tmp_path / "a.v64", bytes(v64)))
    assert (m.title, m.game_id) == ("SUPER MARIO 64", "NSME")
    n64 = bytearray(z64)
    for i in range(0, 0x40, 4):
        n64[i:i + 4] = z64[i:i + 4][::-1]
    assert metadata.read_n64(w(tmp_path / "a.n64", bytes(n64))).title == "SUPER MARIO 64"


def disc_header(gid=b"GALE01", title=b"Super Smash Bros. Melee", gc=True):
    h = bytearray(0x100)
    h[:6] = gid
    if gc:
        h[0x1C:0x20] = b"\xc2\x33\x9f\x3d"
    else:
        h[0x18:0x1C] = b"\x5d\x1c\x9e\xa3"
    h[0x20:0x20 + len(title)] = title
    return bytes(h)


def test_dolphin_formats(tmp_path):
    m = metadata.read_dolphin_disc(w(tmp_path / "a.iso", disc_header()))
    assert (m.game_id, m.title) == ("GALE01", "Super Smash Bros. Melee")
    wbfs = bytearray(0x400); wbfs[:4] = b"WBFS"; wbfs[0x200:0x300] = disc_header(b"RSPE01", b"Wii Sports", gc=False)
    m = metadata.read_dolphin_disc(w(tmp_path / "a.wbfs", bytes(wbfs)))
    assert (m.game_id, m.title) == ("RSPE01", "Wii Sports")
    rvz = bytearray(0x200); rvz[:4] = b"RVZ\x01"; rvz[0x58:0x58 + 0x100] = disc_header(b"SMNE01", b"New Super Mario Bros. Wii", gc=False)
    assert metadata.read_dolphin_disc(w(tmp_path / "a.rvz", bytes(rvz))).game_id == "SMNE01"
    assert metadata.read_dolphin_disc(w(tmp_path / "x.iso", b"\0" * 0x200)).game_id is None


def test_nds_title_icon(tmp_path):
    rom = bytearray(0x1000)
    rom[:12] = b"POKEMON D".ljust(12, b"\0")
    rom[0x0C:0x10] = b"ADAE"
    struct.pack_into("<I", rom, 0x68, 0x200)
    banner = bytearray(0xA40)
    banner[0x220:0x222] = struct.pack("<H", 0)            # color 0 transparente
    banner[0x222:0x224] = struct.pack("<H", 0x001F)       # color 1 rojo
    banner[0x20:0x20 + 32] = bytes([0x11]) * 32            # primera tesela: color 1
    banner[0x240 + 0x100:0x240 + 0x100 + 32] = "Pokémon Diamond\nNintendo".encode("utf-16-le")
    rom[0x200:0x200 + 0xA40] = banner
    rom += bytes(0xA40)
    m = metadata.read_nds(w(tmp_path / "a.nds", bytes(rom)))
    assert (m.title, m.game_id) == ("Pokémon Diamond Nintendo", "ADAE")
    assert m.icon[:8] == b"\x89PNG\r\n\x1a\n"


def pfs0(files: dict[str, bytes]) -> bytes:
    names = b"".join(n.encode() + b"\0" for n in files)
    head = b"PFS0" + struct.pack("<II", len(files), len(names)) + b"\0" * 4
    entries, off, noff = b"", 0, 0
    for n, d in files.items():
        entries += struct.pack("<QQII", off, len(d), noff, 0)
        off += len(d); noff += len(n) + 1
    return head + entries + names + b"".join(files.values())


def test_switch_nsp_ticket_and_xml(tmp_path):
    tik = "01007ef00011e0000000000000000000.tik"
    m = metadata.read_switch(w(tmp_path / "zelda.nsp", pfs0({tik: b"x", "a.nca": b"y"})))
    assert m.game_id == "01007EF00011E000"
    xml = b"<ContentMeta><Type>Application</Type><Id>0x0100225000fee000</Id></ContentMeta>"
    m = metadata.read_switch(w(tmp_path / "x.nsp", pfs0({"h.cnmt.xml": xml})))
    assert m.game_id == "0100225000FEE000"
    m = metadata.read_switch(w(tmp_path / "Game [0100ABCDEF012000][v0].xci", b"\0" * 10))
    assert m.game_id == "0100ABCDEF012000"


def test_3ds_ncsd(tmp_path):
    ncch = bytearray(0x200)
    ncch[0x100:0x104] = b"NCCH"
    struct.pack_into("<Q", ncch, 0x108, 0x0004000000164800)
    ncch[0x150:0x15C] = b"CTR-P-AREE\0\0"
    rom = bytearray(0x400)
    rom[0x100:0x104] = b"NCSD"
    struct.pack_into("<I", rom, 0x120, 2)             # NCCH en 2 * 0x200
    rom += ncch
    m = metadata.read_3ds(w(tmp_path / "a.3ds", bytes(rom)))
    assert m.game_id == "AREE" and m.extra["title_id"] == "0004000000164800"


def test_wiiu_wud(tmp_path):
    assert metadata.read_wiiu(w(tmp_path / "a.wud", b"WUP-P-ALZE" + bytes(64))).game_id == "ALZE"


def test_png_encoder_roundtrip():
    png = metadata.png_encode(2, 2, bytes([255, 0, 0, 255] * 4))
    assert png.startswith(b"\x89PNG") and png.endswith(b"IEND\xaeB`\x82")


def test_extensions_skip_junk():
    assert system_for_extension(".nca") is None


def test_pretty_name():
    assert library.pretty_name("Zelda_BotW [01007EF00011E000][v0]") == "Zelda BotW"


def test_cover_urls():
    u = online.cover_urls("wii", "RSPE01", "x")
    assert u[0] == "https://art.gametdb.com/wii/cover/US/RSPE01.png"
    assert "Named_Boxarts/Super%20Mario%20World.png" in online.cover_urls("snes", None, "Super Mario World")[0]


def test_enrich_switch_and_cover_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("EMUCORE_HOME", str(tmp_path / "home"))
    fake = {"01007EF00011E000": ["Zelda BotW", "https://img/icon.jpg"]}
    png = metadata.png_encode(1, 1, b"\0\0\0\xff")
    calls = []
    monkeypatch.setattr(online, "fetch", lambda url, **k: calls.append(url) or png)
    tik = "01007ef00011e0000000000000000000.tik"
    f = w(tmp_path / "abc123.nsp", pfs0({tik: b"x"}))
    en = library.Enricher()
    en.switch.data = fake
    g = en.enrich(library.game_for_file(f))
    assert g.title == "Zelda BotW" and g.cover and g.cover.read_bytes() == png
    assert calls == ["https://img/icon.jpg"]
    g2 = en.enrich(library.game_for_file(f))      # segunda vez: desde caché, sin red
    assert g2.cover == g.cover and len(calls) == 1
    upd = w(tmp_path / "upd.nsp", pfs0({"01007ef00011e8000000000000000000.tik": b"x"}))
    assert en.enrich(library.game_for_file(upd)).title == "Zelda BotW (Update)"


def test_addons_and_recursive_scan(tmp_path, monkeypatch):
    monkeypatch.setenv("EMUCORE_HOME", str(tmp_path / "home"))
    from emucore import addons, library
    (tmp_path / "d" / "sub").mkdir(parents=True)
    upd = w(tmp_path / "d" / "sub" / "u.nsp", pfs0({"h.cnmt.xml": b"<ContentMeta><Type>Patch</Type><Id>0x0100225000fee800</Id></ContentMeta>"}))
    other = w(tmp_path / "d" / "o.nsp", pfs0({"h.cnmt.xml": b"<ContentMeta><Type>Patch</Type><Id>0x0100999000fee800</Id></ContentMeta>"}))
    n, skipped = addons.add("0100225000FEE000", tmp_path / "d")
    assert n == 1 and skipped == ["o.nsp"]
    st = addons.stage("0100225000FEE000")
    assert [p.name for p in st.iterdir()] == ["u.nsp"]
    e = addons.entries("0100225000FEE000"); e[0]["enabled"] = False
    addons.set_entries("0100225000FEE000", e)
    assert list(addons.stage("0100225000FEE000").iterdir()) == []
    addons.apply_to_emulator(tmp_path / "emu", st)
    assert "external_content_dirs\\1\\path" in (tmp_path / "emu/config/qt-config.ini").read_text()
    assert len(library.scan([str(tmp_path / "d")], True)) == 2
    assert len(library.scan([str(tmp_path / "d")], False)) == 1


def test_wiiu_loadiine_folder(tmp_path):
    from emucore import library
    g = tmp_path / "Mario Kart 8 [AMKE01]"
    (g / "code").mkdir(parents=True); (g / "meta").mkdir()
    (g / "code" / "Turbo.rpx").write_bytes(b"x")
    (g / "meta" / "meta.xml").write_text("<menu><title_id>000500001010EC00</title_id><longname_en>Mario Kart 8</longname_en></menu>")
    games = library.scan([str(tmp_path)])
    assert len(games) == 1 and games[0].system_id == "wiiu"
    m = metadata.read_meta(games[0].path, "wiiu")
    assert m.title == "Mario Kart 8" and m.game_id == "000500001010EC00"
