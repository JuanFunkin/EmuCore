"""Switch updates and DLC: per-game registry with enable/disable.

At launch, only the enabled files are staged in one folder that is handed to
Eden/Yuzu through their `external_content_dirs` setting (they scan NSP/XCI there).
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from . import iniedit
from .config import data_root
from .metadata import read_meta, switch_base_id

EXTS = {".nsp", ".xci"}


def _db() -> Path:
    return data_root() / "addons.json"


def load() -> dict[str, list[dict]]:
    try:
        return json.loads(_db().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(db: dict) -> None:
    _db().parent.mkdir(parents=True, exist_ok=True)
    _db().write_text(json.dumps(db, indent=1), encoding="utf-8")


def candidates(src: Path) -> list[Path]:
    if src.is_dir():
        return sorted(p for p in src.rglob("*") if p.suffix.lower() in EXTS)
    return [src] if src.suffix.lower() in EXTS else []


def add(base_id: str, src: Path) -> tuple[int, list[str]]:
    """Register files from `src` (file or folder). Returns (added, skipped names)."""
    db, added, skipped = load(), 0, []
    lst = db.setdefault(base_id.upper(), [])
    have = {e["path"] for e in lst}
    for f in candidates(src):
        tid = read_meta(f, "switch").game_id
        if not tid:
            skipped.append(f.name)
            continue
        base, kind = switch_base_id(tid)
        if kind == "base" or base != base_id.upper():
            skipped.append(f.name)
            continue
        if str(f) in have:
            continue
        lst.append({"path": str(f), "kind": kind, "tid": tid.upper(), "name": f.name, "enabled": True})
        added += 1
    save(db)
    return added, skipped


def entries(base_id: str) -> list[dict]:
    return load().get(base_id.upper(), [])


def set_entries(base_id: str, lst: list[dict]) -> None:
    db = load()
    db[base_id.upper()] = lst
    save(db)


def stage(base_id: str) -> Path:
    """Rebuild the staging folder with the enabled add-ons of this game."""
    d = data_root() / "cache" / "switch_content"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    for e in entries(base_id):
        src = Path(e["path"])
        if not e.get("enabled", True) or not src.is_file():
            continue
        dst = d / src.name
        try:
            os.link(src, dst)
        except OSError:
            try:
                os.symlink(src, dst)
            except OSError:
                shutil.copy2(src, dst)
    return d


def apply_to_emulator(cfg_dir: Path, staged: Path) -> None:
    """Point Eden/Yuzu's external_content_dirs at the staging folder."""
    p = cfg_dir / "config" / "qt-config.ini"
    iniedit.ini_write(p, {
        ("Paths", "external_content_dirs\\size"): "1",
        ("Paths", "external_content_dirs\\1\\path"): str(staged).replace("\\", "/"),
    })
