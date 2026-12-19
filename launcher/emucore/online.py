"""Bases de datos y carátulas descargadas (con caché local). Todo es opcional: sin red se usan
los datos del propio archivo y el nombre del archivo."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .config import data_root

UA = "EmuCore/0.1 (+https://github.com/JuanFunkin/EmuCore)"
TITLEDB_URL = "https://raw.githubusercontent.com/blawar/titledb/master/US.en.json"
GAMETDB_TXT = {  # id -> título (formato "ID = Título")
    "3ds": "https://www.gametdb.com/3dstdb.txt",
    "wiiu": "https://www.gametdb.com/wiiutdb.txt",
}
LIBRETRO = "https://thumbnails.libretro.com/"
LIBRETRO_SYSTEMS = {
    "nes": "Nintendo - Nintendo Entertainment System",
    "snes": "Nintendo - Super Nintendo Entertainment System",
    "n64": "Nintendo - Nintendo 64",
}
GAMETDB_ART = {  # sistema -> (carpeta, extensiones a probar)
    "gc": ("wii", ("png",)), "wii": ("wii", ("png",)),
    "nds": ("ds", ("jpg", "png")), "3ds": ("3ds", ("jpg", "png")), "wiiu": ("wiiu", ("png", "jpg")),
}
# 4.º carácter del ID -> carpeta de región de GameTDB
REGION = {"E": "US", "P": "EN", "J": "JA", "K": "KO", "D": "DE", "F": "FR", "S": "ES", "I": "IT",
          "H": "NL", "U": "AU", "X": "EN", "Y": "EN", "Z": "EN", "L": "EN", "M": "EN", "N": "US",
          "R": "RU", "W": "ZHTW", "C": "ZHCN", "T": "KO", "Q": "KO", "A": "US", "B": "US", "O": "US"}


def cache_dir() -> Path:
    d = data_root() / "cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch(url: str, timeout: int = 20, limit: int = 8 << 20) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read(limit + 1)
        return data if len(data) <= limit else None
    except Exception:  # sin red, 404, TLS…
        return None


# --------------------------------------------------------------------------- Switch (titledb)
class SwitchTitles:
    """id_base -> (nombre, url_icono). Se descarga una vez y se guarda compacto."""

    def __init__(self):
        self.path = cache_dir() / "switch_titles.json"
        self.data: dict[str, list] = {}
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass

    def ensure(self, max_age_days: int = 60) -> bool:
        if self.data and time.time() - self.path.stat().st_mtime < max_age_days * 86400:
            return True
        raw = fetch(TITLEDB_URL, timeout=120, limit=300 << 20)
        if not raw:
            return bool(self.data)
        try:
            full = json.loads(raw)
        except ValueError:
            return bool(self.data)
        out = {}
        for v in full.values():
            if v and v.get("id") and v.get("name"):
                out[v["id"].upper()] = [v["name"], v.get("iconUrl")]
        self.data = out
        self.path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        return True

    def get(self, title_id: str) -> tuple[str, str | None] | None:
        v = self.data.get(title_id.upper())
        return (v[0], v[1]) if v else None


# --------------------------------------------------------------------------- GameTDB (texto)
def load_gametdb(system_id: str, max_age_days: int = 60) -> dict[str, str]:
    url = GAMETDB_TXT.get(system_id)
    if not url:
        return {}
    path = cache_dir() / f"gametdb_{system_id}.json"
    try:
        if time.time() - path.stat().st_mtime < max_age_days * 86400:
            return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    raw = fetch(url, timeout=60, limit=60 << 20)
    if not raw:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
    out = {}
    for line in raw.decode("utf-8", "replace").splitlines():
        if " = " in line:
            k, v = line.split(" = ", 1)
            if k.strip() and v.strip():
                out[k.strip().upper()] = v.strip()
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


# --------------------------------------------------------------------------- carátulas
def cover_urls(system_id: str, game_id: str | None, file_stem: str) -> list[str]:
    urls: list[str] = []
    if system_id in GAMETDB_ART and game_id:
        folder, exts = GAMETDB_ART[system_id]
        gid = game_id if system_id in ("gc", "wii") else game_id[:4]
        regions = [REGION.get(gid[3:4], "US")] + [r for r in ("US", "EN") if r != REGION.get(gid[3:4], "US")]
        for reg in regions:
            for ext in exts:
                urls.append(f"https://art.gametdb.com/{folder}/cover/{reg}/{gid}.{ext}")
    if system_id in LIBRETRO_SYSTEMS:
        name = "".join("_" if c in '&*/:`<>?\\|"' else c for c in file_stem)
        urls.append(f"{LIBRETRO}{urllib.parse.quote(LIBRETRO_SYSTEMS[system_id])}/Named_Boxarts/{urllib.parse.quote(name)}.png")
    return urls


class CoverCache:
    MISS_TTL = 7 * 86400

    def __init__(self):
        self.dir = cache_dir() / "covers"
        self.dir.mkdir(parents=True, exist_ok=True)

    def _key(self, key: str) -> Path:
        return self.dir / hashlib.sha1(key.encode()).hexdigest()

    def cached(self, key: str) -> Path | None:
        p = self._key(key).with_suffix(".img")
        return p if p.exists() else None

    def store(self, key: str, data: bytes) -> Path:
        p = self._key(key).with_suffix(".img")
        p.write_bytes(data)
        return p

    def get(self, key: str, urls: list[str], embedded: bytes | None = None) -> Path | None:
        p = self.cached(key)
        if p:
            return p
        miss = self._key(key).with_suffix(".miss")
        if not embedded and miss.exists() and time.time() - miss.stat().st_mtime < self.MISS_TTL:
            return None
        for u in urls:
            data = fetch(u, timeout=15, limit=6 << 20)
            if data and data[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"\xff\xd8\xff\xdb"):
                return self.store(key, data)
        if embedded:
            return self.store(key, embedded)
        miss.write_text("")
        return None
