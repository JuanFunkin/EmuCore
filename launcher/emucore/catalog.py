"""Catálogo de sistemas y emuladores soportados por EmuCore."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Setting:
    key: str
    label: str
    kind: str  # "bool" | "str" | "choice"
    default: object = None
    choices: tuple[str, ...] = ()
    # Argumentos que se agregan a la línea de comandos cuando el ajuste está activo.
    # Puede usar {value}. Para "bool" se agregan solo si es True.
    args: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModKind:
    """Carpeta de mods/texturas con ruta relativa al directorio de datos del emulador."""
    id: str
    label: str
    subpath: str            # puede incluir {game_id}
    needs_id: str = ""      # "" | etiqueta del identificador (p. ej. "Game ID")
    help: str = ""


@dataclass(frozen=True)
class Emulator:
    id: str
    name: str
    exes: tuple[str, ...]
    rom_args: tuple[str, ...] = ("{rom}",)
    settings: tuple[Setting, ...] = ()
    mods: tuple[ModKind, ...] = ()
    # Directorio de datos (relativo a la carpeta del ejecutable) que activa el modo portable.
    portable_dir: str = ""
    # Si el emulador acepta -u <dir> para su carpeta de usuario.
    user_dir_flag: str = ""
    graphic_packs: bool = False
    notes: str = ""


@dataclass(frozen=True)
class System:
    id: str
    name: str
    exts: tuple[str, ...]
    emulators: tuple[str, ...]  # el primero es el predeterminado


FULLSCREEN = lambda *a: Setting("fullscreen", "Pantalla completa", "bool", False, args=a)  # noqa: E731
EXTRA = Setting("extra_args", "Argumentos extra (línea de comandos)", "str", "")

EMULATORS: dict[str, Emulator] = {e.id: e for e in (
    Emulator(
        "nes", "NES (emulador en C)", ("nes", "nes.exe"),
        settings=(EXTRA,),
        notes="Emulador NES en C puro (SDL). Sin mods ni texturas.",
    ),
    Emulator(
        "snes9x", "Snes9x", ("snes9x-qt", "snes9x-qt.exe", "snes9x", "snes9x-gtk", "snes9x.exe", "snes9x-x64.exe"),
        settings=(EXTRA,),
        notes="Los trucos (cheats) se administran desde el propio Snes9x.",
    ),
    Emulator(
        "project64", "Project64", ("Project64.exe", "project64"),
        settings=(EXTRA,),
        notes="Las texturas HD dependen del plugin de video (GLideN64) configurado en Project64.",
    ),
    Emulator(
        "dolphin", "Dolphin (GameCube / Wii)", ("Dolphin.exe", "dolphin-emu", "Dolphin"),
        rom_args=("-b", "-e", "{rom}"),
        user_dir_flag="-u",
        settings=(
            FULLSCREEN("-C", "Dolphin.Display.Fullscreen=True"),
            Setting("backend", "Backend de video", "choice", "Predeterminado",
                    ("Predeterminado", "Vulkan", "OGL", "D3D11", "D3D12", "Metal", "Null"),
                    args=("-v", "{value}")),
            Setting("hires", "Cargar texturas personalizadas", "bool", True,
                    args=("-C", "Graphics.Settings.HiresTextures=True")),
            Setting("hires_cache", "Cachear texturas en memoria", "bool", False,
                    args=("-C", "Graphics.Settings.CacheHiresTextures=True")),
            Setting("gfx_mods", "Activar mods gráficos", "bool", True,
                    args=("-C", "Graphics.Settings.EnableMods=True")),
            EXTRA,
        ),
        mods=(
            ModKind("textures", "Texturas personalizadas", "Load/Textures/{game_id}", "Game ID (p. ej. GALE01)",
                    "Cada juego usa su propia carpeta con el Game ID de 6 caracteres."),
            ModKind("graphicmods", "Mods gráficos", "Load/GraphicMods", "",
                    "Cada mod es una carpeta con su metadata.json."),
            ModKind("riivolution", "Parches Riivolution", "Load/Riivolution", ""),
            ModKind("gamesettings", "Parches / cheats (GameSettings)", "GameSettings", "",
                    "Archivos <GameID>.ini con parches, Action Replay o Gecko."),
        ),
    ),
    Emulator(
        "melonds", "melonDS (Nintendo DS)", ("melonDS", "melonDS.exe"),
        settings=(FULLSCREEN("-f"), EXTRA),
    ),
    Emulator(
        "azahar", "Azahar (Nintendo 3DS)", ("azahar.exe", "azahar", "azahar-qt", "azahar.AppImage"),
        portable_dir="user",
        settings=(FULLSCREEN("-f"), EXTRA),
        mods=(
            ModKind("textures", "Texturas personalizadas", "load/textures/{game_id}", "Title ID (16 hex)",
                    "Activa «Usar texturas personalizadas» en Emulación > Configurar > Mejoras."),
            ModKind("mods", "Mods (romfs / exefs)", "load/mods/{game_id}", "Title ID (16 hex)"),
            ModKind("dump", "Texturas volcadas", "dump/textures/{game_id}", "Title ID (16 hex)"),
        ),
        notes="Azahar es el sucesor mantenido de Citra.",
    ),
    Emulator(
        "cemu", "Cemu (Wii U)", ("Cemu.exe", "Cemu", "cemu", "Cemu.AppImage"),
        rom_args=("-g", "{rom}"),
        portable_dir="portable",
        graphic_packs=True,
        settings=(FULLSCREEN("-f"), EXTRA),
    ),
    Emulator(
        "eden", "Eden (Nintendo Switch)", ("eden", "eden.exe", "eden-cli"),
        rom_args=("-g", "{rom}"),
        portable_dir="user",
        settings=(FULLSCREEN("-f"), EXTRA),
        mods=(
            ModKind("mods", "Mods (romfs / exefs / cheats)", "load/{game_id}", "Title ID (16 hex)",
                    "Cada mod es una subcarpeta: load/<TitleID>/<NombreMod>/{romfs,exefs,cheats}."),
        ),
    ),
    Emulator(
        "yuzu", "Yuzu (Nintendo Switch, alterno)", ("yuzu", "yuzu.exe", "yuzu-cmd"),
        rom_args=("-g", "{rom}"),
        portable_dir="user",
        settings=(FULLSCREEN("-f"), EXTRA),
        mods=(
            ModKind("mods", "Mods (romfs / exefs / cheats)", "load/{game_id}", "Title ID (16 hex)"),
        ),
    ),
)}

SYSTEMS: dict[str, System] = {s.id: s for s in (
    System("nes", "NES", (".nes", ".nsf", ".unf"), ("nes",)),
    System("snes", "Super Nintendo", (".sfc", ".smc", ".swc", ".fig"), ("snes9x",)),
    System("n64", "Nintendo 64", (".z64", ".n64", ".v64", ".ndd"), ("project64",)),
    System("gc", "GameCube", (".gcm", ".gcz", ".ciso", ".iso"), ("dolphin",)),
    System("wii", "Wii", (".wbfs", ".rvz", ".wad", ".dol"), ("dolphin",)),
    System("nds", "Nintendo DS", (".nds", ".dsi", ".srl"), ("melonds",)),
    System("3ds", "Nintendo 3DS", (".3ds", ".cci", ".cxi", ".cia", ".3dsx"), ("azahar",)),
    System("wiiu", "Wii U", (".wua", ".wud", ".wux", ".rpx"), ("cemu",)),
    System("switch", "Nintendo Switch", (".nsp", ".xci", ".nro", ".nca"), ("eden", "yuzu")),
)}


def system_for_extension(ext: str) -> System | None:
    ext = ext.lower()
    for s in SYSTEMS.values():
        if ext in s.exts:
            return s
    return None
