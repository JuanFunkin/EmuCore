"""Gestión de mods y texturas personalizadas (Dolphin, Azahar, Eden/Yuzu)."""
from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path

from .catalog import ModKind

_SAFE_ID = re.compile(r"^[A-Za-z0-9_.\-]+$")


def kind_dir(data_dir: Path, kind: ModKind, game_id: str = "") -> Path:
    if "{game_id}" in kind.subpath:
        if not _SAFE_ID.match(game_id or ""):
            raise ValueError("Identificador de juego inválido (solo letras, números, _ . -).")
        return data_dir / kind.subpath.format(game_id=game_id)
    return data_dir / kind.subpath


def list_items(folder: Path) -> list[Path]:
    return sorted(folder.iterdir(), key=lambda p: p.name.lower()) if folder.is_dir() else []


def add_item(folder: Path, source: Path) -> Path:
    """Copia una carpeta/archivo o extrae un ZIP dentro de `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        dest = folder / source.name
        shutil.copytree(source, dest, dirs_exist_ok=True)
        return dest
    if source.suffix.lower() == ".zip":
        dest = folder / source.stem
        with zipfile.ZipFile(source) as z:
            for m in z.namelist():
                if Path(m).is_absolute() or ".." in Path(m).parts:
                    raise ValueError(f"Ruta insegura en el ZIP: {m}")
            z.extractall(dest)
        return dest
    dest = folder / source.name
    shutil.copy2(source, dest)
    return dest


def remove_item(folder: Path, item: Path) -> None:
    item = item.resolve()
    if folder.resolve() not in item.parents:
        raise ValueError("Elemento fuera de la carpeta de mods.")
    shutil.rmtree(item) if item.is_dir() else item.unlink()
