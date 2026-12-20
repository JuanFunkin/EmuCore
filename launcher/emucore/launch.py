"""Construcción de la línea de comandos y lanzamiento de emuladores."""
from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

from .catalog import EMULATORS
from .i18n import tr
from .config import Config


class LaunchError(Exception):
    pass


def build_command(cfg: Config, emu_id: str, rom: str | Path, game_id: str | None = None) -> list[str]:
    emu = EMULATORS[emu_id]
    exe = cfg.find_exe(emu_id)
    if exe is None:
        raise LaunchError(tr(
            "No se encontró el ejecutable de {name}. Compílalo en emulators/{id}/ o indica la ruta en Configuración.",
            name=emu.name, id=emu_id,
        ))
    cmd: list[str] = [str(exe)]
    if emu.user_dir_flag:
        d = cfg.data_dir(emu_id)
        d.mkdir(parents=True, exist_ok=True)
        cmd += [emu.user_dir_flag, str(d)]
    elif emu.portable_dir:
        cfg.data_dir(emu_id).mkdir(parents=True, exist_ok=True)

    for s in emu.settings:
        value = cfg.get(emu_id, s.key)
        if s.kind == "bool" and value and s.args:
            cmd += list(s.args)
        elif s.kind == "choice" and s.args and value and value != s.default:
            cmd += [a.format(value=value) for a in s.args]
        elif s.key == "extra_args" and value:
            cmd += shlex.split(str(value))

    if game_id and emu_id in ("eden", "yuzu"):
        from . import addons
        from .metadata import switch_base_id
        base = switch_base_id(game_id)[0]
        addons.apply_to_emulator(cfg.data_dir(emu_id), addons.stage(base))

    cmd += [a.format(rom=str(rom)) for a in emu.rom_args]
    return cmd


def launch(cfg: Config, emu_id: str, rom: str | Path, game_id: str | None = None) -> subprocess.Popen:
    cmd = build_command(cfg, emu_id, rom, game_id)
    try:
        return subprocess.Popen(cmd, cwd=str(Path(cmd[0]).parent))
    except OSError as e:
        raise LaunchError(tr("No se pudo iniciar {exe}: {err}", exe=cmd[0], err=e)) from e
