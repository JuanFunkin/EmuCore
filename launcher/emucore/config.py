"""Configuración persistente de EmuCore (JSON) y rutas."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from .catalog import EMULATORS, SYSTEMS


def app_root() -> Path:
    """Carpeta donde vive EmuCore (junto al ejecutable, o la raíz del repo en desarrollo)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def data_root() -> Path:
    env = os.environ.get("EMUCORE_HOME")
    if env:
        return Path(env)
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", Path.home())) / "EmuCore"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "EmuCore"


class Config:
    def __init__(self, path: Path | None = None):
        self.path = path or data_root() / "config.json"
        self.data: dict = {
            "rom_dirs": [],
            "scan_subfolders": True,
            "emulator_paths": {},
            "system_emulator": {},
            "emulators": {},
            "language": "auto",   # auto | es | en
        }
        self.load()

    def load(self) -> None:
        try:
            self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    @property
    def language(self) -> str:
        return self.data.get("language") if self.data.get("language") in ("auto", "es", "en") else "auto"

    # --- ROMs ---
    @property
    def scan_subfolders(self) -> bool:
        return bool(self.data.get("scan_subfolders", True))

    @property
    def rom_dirs(self) -> list[str]:
        return self.data["rom_dirs"]

    # --- emulador elegido por sistema ---
    def emulator_for(self, system_id: str) -> str:
        chosen = self.data["system_emulator"].get(system_id)
        options = SYSTEMS[system_id].emulators
        return chosen if chosen in options else options[0]

    def set_emulator_for(self, system_id: str, emu_id: str) -> None:
        self.data["system_emulator"][system_id] = emu_id

    # --- ajustes por emulador ---
    def get(self, emu_id: str, key: str):
        stored = self.data["emulators"].get(emu_id, {})
        if key in stored:
            return stored[key]
        for s in EMULATORS[emu_id].settings:
            if s.key == key:
                return s.default
        return None

    def set(self, emu_id: str, key: str, value) -> None:
        self.data["emulators"].setdefault(emu_id, {})[key] = value

    # --- rutas ---
    def exe_override(self, emu_id: str) -> str:
        return self.data["emulator_paths"].get(emu_id, "")

    def set_exe(self, emu_id: str, path: str) -> None:
        if path:
            self.data["emulator_paths"][emu_id] = path
        else:
            self.data["emulator_paths"].pop(emu_id, None)

    def find_exe(self, emu_id: str) -> Path | None:
        """Ruta manual, o búsqueda en <raíz>/emulators/<id>/ (hasta 3 niveles)."""
        manual = self.exe_override(emu_id)
        if manual and Path(manual).is_file():
            return Path(manual)
        base = app_root() / "emulators" / emu_id
        if not base.is_dir():
            return None
        names = {n.lower() for n in EMULATORS[emu_id].exes}
        for depth_glob in ("*", "*/*", "*/*/*"):
            for p in sorted(base.glob(depth_glob)):
                if p.is_file() and p.name.lower() in names:
                    return p
        return None

    def data_dir(self, emu_id: str) -> Path:
        """Carpeta de datos de usuario (mods, texturas, ajustes) del emulador."""
        emu = EMULATORS[emu_id]
        if emu.user_dir_flag:
            return data_root() / "data" / emu_id
        exe = self.find_exe(emu_id)
        base = exe.parent if exe else app_root() / "emulators" / emu_id
        return base / emu.portable_dir if emu.portable_dir else data_root() / "data" / emu_id
