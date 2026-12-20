"""Biblioteca de juegos: escaneo rápido por extensión + enriquecimiento (nombre, ID, carátula)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import metadata, online
from .catalog import SYSTEMS, system_for_extension


@dataclass
class Game:
    path: Path
    system_id: str
    title: str = ""
    game_id: str | None = None
    cover: Path | None = None
    kind: str = "base"          # base | update | dlc (Switch)
    key: str = ""               # clave de caché de la carátula
    extra: dict = field(default_factory=dict)

    def __hash__(self) -> int:
        return hash(self.path)


_TAGS = re.compile(r"\s*[\[\(](?:[0-9A-Fa-f]{16}|v\d+[^\])]*|[0-9A-Fa-f]{32})[\]\)]")


def pretty_name(stem: str) -> str:
    s = _TAGS.sub("", stem).replace("_", " ")
    return re.sub(r"\s+", " ", s).strip() or stem


def scan(dirs: list[str], recursive: bool = True) -> list[Game]:
    games: dict[Path, Game] = {}
    for d in dirs:
        root = Path(d)
        if not root.is_dir():
            continue
        for p in (root.rglob("*") if recursive else root.glob("*")):
            if p in games or not p.is_file() or p.name.startswith("."):
                continue
            s = system_for_extension(p.suffix)
            if s is None:
                continue
            if p.suffix.lower() == ".rpx":
                # Wii U extraído (loadiine): <juego>/code/*.rpx + meta/meta.xml
                if p.parent.name.lower() != "code" or any(g.path.parent == p.parent for g in games.values()):
                    continue
                games[p] = Game(p, s.id, pretty_name(p.parent.parent.name))
                continue
            games[p] = Game(p, s.id, pretty_name(p.stem))
    return sorted(games.values(), key=lambda g: (SYSTEMS[g.system_id].name, g.title.lower()))


def game_for_file(path: str | Path) -> Game | None:
    p = Path(path)
    s = system_for_extension(p.suffix)
    if s and p.suffix.lower() == ".rpx" and p.parent.name.lower() == "code":
        return Game(p, s.id, pretty_name(p.parent.parent.name))
    return Game(p, s.id, pretty_name(p.stem)) if s else None


# --------------------------------------------------------------------------- enriquecimiento
class Enricher:
    """Lee metadatos del archivo (con caché por ruta+tamaño+fecha) y resuelve nombre/carátula."""

    def __init__(self):
        self.meta_path = online.cache_dir() / "meta.json"
        try:
            self.meta_cache: dict = json.loads(self.meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.meta_cache = {}
        self.covers = online.CoverCache()
        self.switch = online.SwitchTitles()
        self._tdb: dict[str, dict] = {}
        self._online_ready = False

    def save(self) -> None:
        self.meta_path.write_text(json.dumps(self.meta_cache), encoding="utf-8")

    def _read(self, g: Game) -> metadata.Meta:
        st = g.path.stat()
        k = f"{g.path}|{st.st_size}|{int(st.st_mtime)}"
        hit = self.meta_cache.get(k)
        if hit is not None:
            m = metadata.Meta(hit.get("title"), hit.get("game_id"), None, hit.get("extra", {}))
            if hit.get("icon_key"):
                p = self.covers.cached(hit["icon_key"])
                m.icon = p.read_bytes() if p else None
            return m
        m = metadata.read_meta(g.path, g.system_id)
        entry = {"title": m.title, "game_id": m.game_id, "extra": m.extra}
        if m.icon:
            ik = f"icon|{g.path}|{st.st_size}|{int(st.st_mtime)}"
            self.covers.store(ik, m.icon)
            entry["icon_key"] = ik
        self.meta_cache[k] = entry
        return m

    def enrich(self, g: Game, online_lookup: bool = True) -> Game:
        m = self._read(g)
        icon_url = None
        if g.system_id == "switch":
            if m.game_id:
                base, g.kind = metadata.switch_base_id(m.game_id)
                g.game_id = base
                hit = self.switch.get(base)
                if hit:
                    g.title, icon_url = hit[0], hit[1]
                    if g.kind != "base":
                        g.title += " (Update)" if g.kind == "update" else " (DLC)"
            if m.title:
                g.title = m.title
        else:
            if m.title:
                g.title = m.title
            g.game_id = m.game_id
            if g.system_id in ("3ds", "wiiu") and m.game_id and online_lookup:
                if g.system_id not in self._tdb:
                    self._tdb[g.system_id] = online.load_gametdb(g.system_id)
                g.title = self._tdb[g.system_id].get(m.game_id.upper(), g.title)
        g.extra = m.extra
        # carátula
        g.key = f"{g.system_id}|{g.game_id or g.path.stem}"
        urls = [icon_url] if icon_url else online.cover_urls(g.system_id, g.game_id, g.path.stem)
        if online_lookup:
            g.cover = self.covers.get(g.key, urls, embedded=m.icon)
        else:
            g.cover = self.covers.cached(g.key)
        return g
