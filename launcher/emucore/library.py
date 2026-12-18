"""Escaneo de la biblioteca de juegos."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .catalog import SYSTEMS, system_for_extension


@dataclass(frozen=True)
class Game:
    title: str
    path: Path
    system_id: str


def scan(dirs: list[str]) -> list[Game]:
    games: dict[Path, Game] = {}
    for d in dirs:
        root = Path(d)
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            if not p.is_file():
                continue
            s = system_for_extension(p.suffix)
            if s is None or p in games:
                continue
            games[p] = Game(p.stem, p, s.id)
    return sorted(games.values(), key=lambda g: (SYSTEMS[g.system_id].name, g.title.lower()))
