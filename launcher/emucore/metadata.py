"""Lectura de nombre / ID / icono directamente de los archivos de juego (sin Qt, sin red)."""
from __future__ import annotations

import re
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET


@dataclass
class Meta:
    title: str | None = None
    game_id: str | None = None          # ID de disco/cartucho (GC, Wii, DS, 3DS, Wii U) o Title ID (Switch)
    icon: bytes | None = None           # imagen incrustada (PNG o JPEG)
    extra: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- utilidades
def _read(path: Path, offset: int, size: int) -> bytes:
    with open(path, "rb") as f:
        f.seek(offset)
        return f.read(size)


def _clean(raw: bytes, encoding: str = "ascii") -> str:
    return raw.split(b"\0", 1)[0].decode(encoding, "replace").strip()


def _printable(s: str) -> bool:
    return bool(s) and all(32 <= ord(c) < 127 or ord(c) > 159 for c in s)


def png_encode(width: int, height: int, rgba: bytes) -> bytes:
    """PNG RGBA mínimo (para iconos incrustados como el de Nintendo DS)."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + rgba[y * width * 4:(y + 1) * width * 4] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# --------------------------------------------------------------------------- SNES
def read_snes(path: Path) -> Meta:
    size = path.stat().st_size
    base = 512 if size % 1024 == 512 else 0
    for off in (0x7FC0, 0xFFC0, 0x40FFC0):
        if base + off + 0x30 > size:
            continue
        h = _read(path, base + off, 0x30)
        checksum, complement = struct.unpack_from("<HH", h, 0x1C)
        if (checksum ^ complement) != 0xFFFF:
            continue
        title = _clean(h[:21], "shift_jis")
        if _printable(title):
            return Meta(title=title)
    return Meta()


# --------------------------------------------------------------------------- N64
def read_n64(path: Path) -> Meta:
    h = bytearray(_read(path, 0, 0x40))
    if len(h) < 0x40:
        return Meta()
    magic = bytes(h[:4])
    if magic == b"\x37\x80\x40\x12":          # .v64: palabras de 16 bits intercambiadas
        for i in range(0, len(h), 2):
            h[i], h[i + 1] = h[i + 1], h[i]
    elif magic == b"\x40\x12\x37\x80":        # .n64: palabras de 32 bits invertidas
        for i in range(0, len(h), 4):
            h[i:i + 4] = h[i:i + 4][::-1]
    elif magic != b"\x80\x37\x12\x40":
        return Meta()
    title = _clean(bytes(h[0x20:0x34]), "shift_jis")
    gid = bytes(h[0x3B:0x3F]).decode("ascii", "replace")
    return Meta(title=title if _printable(title) else None, game_id=gid if gid.isalnum() else None)


# --------------------------------------------------------------------------- GameCube / Wii
def _disc_header(h: bytes) -> Meta:
    if len(h) < 0x60:
        return Meta()
    gid = h[:6].decode("ascii", "replace")
    if not re.fullmatch(r"[A-Z0-9]{6}", gid):
        return Meta()
    is_disc = h[0x18:0x1C] == b"\x5d\x1c\x9e\xa3" or h[0x1C:0x20] == b"\xc2\x33\x9f\x3d"
    title = _clean(h[0x20:0x60], "shift_jis") if is_disc else ""
    return Meta(title=title or None, game_id=gid)


def read_dolphin_disc(path: Path) -> Meta:
    ext = path.suffix.lower()
    if ext == ".wbfs":
        if _read(path, 0, 4) != b"WBFS":
            return Meta()
        return _disc_header(_read(path, 0x200, 0x80))
    if ext in (".rvz", ".wia"):
        if _read(path, 0, 4) not in (b"RVZ\x01", b"WIA\x01"):
            return Meta()
        return _disc_header(_read(path, 0x58, 0x80))   # cabecera del disco sin comprimir
    if ext == ".ciso":
        return _disc_header(_read(path, 0x8000, 0x80))
    if ext in (".iso", ".gcm"):
        return _disc_header(_read(path, 0, 0x80))
    return Meta()


# --------------------------------------------------------------------------- Nintendo DS
def read_nds(path: Path) -> Meta:
    h = _read(path, 0, 0x200)
    if len(h) < 0x200:
        return Meta()
    code = h[0x0C:0x10].decode("ascii", "replace")
    title = _clean(h[:12], "ascii")
    meta = Meta(title=title or None, game_id=code if code.isalnum() else None)
    banner_off = struct.unpack_from("<I", h, 0x68)[0]
    if banner_off and banner_off + 0xA40 <= path.stat().st_size:
        b = _read(path, banner_off, 0xA40)
        try:
            name = b[0x240 + 0x100:0x240 + 0x200].decode("utf-16-le", "replace").split("\0", 1)[0]
            name = " ".join(x.strip() for x in name.splitlines() if x.strip())  # 1.ª línea = título
            if name:
                meta.title = name
            meta.icon = _nds_icon(b[0x20:0x220], b[0x220:0x240])
        except (struct.error, ValueError):
            pass
    return meta


def _nds_icon(bitmap: bytes, palette: bytes) -> bytes:
    pal = []
    for i in range(16):
        v = struct.unpack_from("<H", palette, i * 2)[0]
        r, g, bl = (v & 31), (v >> 5) & 31, (v >> 10) & 31
        pal.append((r * 255 // 31, g * 255 // 31, bl * 255 // 31, 0 if i == 0 else 255))
    px = [[(0, 0, 0, 0)] * 32 for _ in range(32)]
    for t in range(16):                      # 4x4 teselas de 8x8
        tx, ty = (t % 4) * 8, (t // 4) * 8
        for y in range(8):
            for xb in range(4):
                byte = bitmap[t * 32 + y * 4 + xb]
                px[ty + y][tx + xb * 2] = pal[byte & 15]
                px[ty + y][tx + xb * 2 + 1] = pal[byte >> 4]
    return png_encode(32, 32, bytes(c for row in px for p in row for c in p))


# --------------------------------------------------------------------------- Nintendo 3DS
def read_3ds(path: Path) -> Meta:
    ext = path.suffix.lower()
    off = 0
    if ext in (".3ds", ".cci"):
        if _read(path, 0x100, 4) != b"NCSD":
            return Meta()
        off = struct.unpack_from("<I", _read(path, 0x120, 8), 0)[0] * 0x200
    if ext not in (".3ds", ".cci", ".cxi"):
        return Meta()
    h = _read(path, off, 0x200)
    if h[0x100:0x104] != b"NCCH":
        return Meta()
    title_id = struct.unpack_from("<Q", h, 0x108)[0]
    product = _clean(h[0x150:0x160])                      # p. ej. CTR-P-AREE
    gid = product.split("-")[-1] if product.startswith("CTR") else None
    return Meta(game_id=gid, extra={"title_id": f"{title_id:016X}", "product_code": product})


# --------------------------------------------------------------------------- Wii U
def _wiiu_meta_xml(path: Path) -> Meta:
    xml = path.parent.parent / "meta" / "meta.xml"
    if not xml.is_file():
        return Meta()
    txt = xml.read_text(encoding="utf-8", errors="replace")

    def tag(name):
        m = re.search(rf"<{name}[^>]*>(.*?)</{name}>", txt, re.S)
        return m.group(1).strip() if m else ""
    title = (tag("longname_en") or tag("shortname_en")).replace("\n", " ").strip()
    tid = tag("title_id").lower().removeprefix("0x")
    icon = path.parent.parent / "meta" / "iconTex.tga"
    return Meta(title=title or None, game_id=tid.upper() or None, extra={"title_id": tid.upper()})


def read_wiiu(path: Path) -> Meta:
    if path.suffix.lower() == ".rpx":
        return _wiiu_meta_xml(path)
    if path.suffix.lower() == ".wud":
        h = _read(path, 0, 0x10)
        m = re.match(rb"WUP-[A-Z]-([A-Z0-9]{4})", h)
        if m:
            return Meta(game_id=m.group(1).decode())
    return Meta()


# --------------------------------------------------------------------------- Switch
_TID_IN_NAME = re.compile(r"\[(0100[0-9A-Fa-f]{12})\]")


def _pfs0_names(path: Path) -> list[tuple[str, int, int]]:
    with open(path, "rb") as f:
        head = f.read(0x10)
        if head[:4] != b"PFS0":
            return []
        count, strsize = struct.unpack_from("<II", head, 4)
        if count > 4096 or strsize > 1 << 20:
            return []
        entries = f.read(count * 0x18)
        strtab = f.read(strsize)
    data_off = 0x10 + count * 0x18 + strsize
    out = []
    for i in range(count):
        off, size, name_off, _ = struct.unpack_from("<QQII", entries, i * 0x18)
        name = strtab[name_off:strtab.index(b"\0", name_off)].decode("utf-8", "replace")
        out.append((name, data_off + off, size))
    return out


def read_switch(path: Path) -> Meta:
    ext = path.suffix.lower()
    m = _TID_IN_NAME.search(path.name)
    if ext == ".nsp":
        try:
            for name, off, size in _pfs0_names(path):
                if name.endswith(".cnmt.xml") and size < 1 << 20:
                    root = ET.fromstring(_read(path, off, size))
                    tid = (root.findtext("Id") or "").replace("0x", "").upper()
                    if re.fullmatch(r"[0-9A-F]{16}", tid):
                        return Meta(game_id=tid)
            for name, _, _ in _pfs0_names(path):
                if name.endswith(".tik") and re.fullmatch(r"[0-9a-fA-F]{32}\.tik", name):
                    return Meta(game_id=name[:16].upper())
        except (OSError, ValueError, struct.error, ET.ParseError):
            pass
    if ext == ".nro":
        meta = _read_nro(path)
        if meta.title:
            return meta
    if m:
        return Meta(game_id=m.group(1).upper())
    return Meta()


def _read_nro(path: Path) -> Meta:
    try:
        h = _read(path, 0, 0x20)
        if h[0x10:0x14] != b"NRO0":
            return Meta()
        nro_size = struct.unpack_from("<I", h, 0x18)[0]
        a = _read(path, nro_size, 0x38)
        if a[:4] != b"ASET":
            return Meta()
        icon_off, icon_size, nacp_off, nacp_size = struct.unpack_from("<QQQQ", a, 0x8)
        title = None
        if nacp_size >= 0x200:
            title = _clean(_read(path, nro_size + nacp_off, 0x200)[:0x200], "utf-8") or None
        icon = _read(path, nro_size + icon_off, icon_size) if 0 < icon_size < 1 << 22 else None
        return Meta(title=title, icon=icon)
    except (OSError, struct.error):
        return Meta()


def switch_base_id(tid: str) -> tuple[str, str]:
    """(id_base, tipo): update = base+0x800; DLC = base+0x1000+n. Ambos se asocian al juego base."""
    v = int(tid, 16)
    if v & 0xFFF == 0x800:
        return f"{v & ~0xFFF:016X}", "update"
    if v & 0xFFF and (v >> 12) & 1:
        return f"{(v & ~0xFFF) - 0x1000:016X}", "dlc"
    return tid.upper(), "base"


READERS = {
    "snes": read_snes,
    "n64": read_n64,
    "gc": read_dolphin_disc,
    "wii": read_dolphin_disc,
    "nds": read_nds,
    "3ds": read_3ds,
    "wiiu": read_wiiu,
    "switch": read_switch,
}


def read_meta(path: Path, system_id: str) -> Meta:
    reader = READERS.get(system_id)
    if reader is None:
        return Meta()
    try:
        return reader(path)
    except (OSError, ValueError, struct.error):
        return Meta()
