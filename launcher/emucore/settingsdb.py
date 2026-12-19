"""Per-emulator settings schemas and file backends."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import iniedit

SCHEMA_DIR = Path(__file__).parent / "schemas"


@dataclass
class Opt:
    section: str
    key: str
    kind: str = "text"          # bool int float string text choice
    default: str = ""
    label: str = ""
    choices: tuple = ()          # ((value, label), ...)
    file: str = ""


def C(section, key, label, kind="text", default="", choices=(), file=""):
    return Opt(section, key, kind, default, label, tuple(choices), file)


B = "bool"
_GFX = (("0", "Software"), ("1", "OpenGL"), ("2", "Vulkan"))

CURATED: dict[str, list[Opt]] = {
    "eden": [
        C("Renderer", "backend", "Graphics API", "choice", "1", (("0", "OpenGL"), ("1", "Vulkan"), ("2", "Null"))),
        C("Renderer", "resolution_setup", "Resolution (0.25x..8x index)", "choice", "2",
          [(str(i), t) for i, t in enumerate(["0.5x", "0.75x", "1x (720p/1080p)", "1.5x", "2x", "3x", "4x", "5x", "6x", "7x", "8x"])]),
        C("Renderer", "use_vsync", "VSync", "choice", "2", (("0", "Off"), ("1", "On"), ("2", "Mailbox"), ("3", "FIFO relaxed"))),
        C("Renderer", "aspect_ratio", "Aspect ratio", "choice", "0", (("0", "Default 16:9"), ("1", "Force 4:3"), ("2", "Force 21:9"), ("3", "Force 16:10"), ("4", "Stretch"))),
        C("Renderer", "anti_aliasing", "Anti-aliasing", "choice", "0", (("0", "None"), ("1", "FXAA"), ("2", "SMAA"))),
        C("Renderer", "scaling_filter", "Window adapting filter", "choice", "1", (("0", "Nearest"), ("1", "Bilinear"), ("2", "Bicubic"), ("3", "Gaussian"), ("4", "ScaleForce"), ("5", "FSR"))),
        C("Renderer", "gpu_accuracy", "GPU accuracy", "choice", "0", (("0", "Normal"), ("1", "High"), ("2", "Extreme"))),
        C("Renderer", "use_disk_shader_cache", "Disk shader cache", B, "true"),
        C("Renderer", "use_asynchronous_gpu_emulation", "Async GPU emulation", B, "true"),
        C("Renderer", "use_fast_gpu_time", "Fast GPU time", B, "true"),
        C("Renderer", "async_presentation", "Async presentation", B, "false"),
        C("Renderer", "fullscreen_mode", "Fullscreen mode", "choice", "1", (("0", "Borderless"), ("1", "Exclusive"))),
        C("Renderer", "max_anisotropy", "Anisotropic filtering", "choice", "0", (("0", "Auto"), ("1", "2x"), ("2", "4x"), ("3", "8x"), ("4", "16x"))),
        C("Core", "use_multi_core", "Multicore CPU", B, "true"),
        C("Cpu", "cpu_accuracy", "CPU accuracy", "choice", "0", (("0", "Auto"), ("1", "Accurate"), ("2", "Unsafe"), ("3", "Paranoid"))),
        C("Cpu", "cpuopt_unsafe_unfuse_fma", "Unsafe: unfuse FMA", B, "true"),
        C("System", "use_docked_mode", "Docked mode", "choice", "1", (("0", "Handheld"), ("1", "Docked"))),
        C("System", "language_index", "Language", "choice", "1", [(str(i), n) for i, n in enumerate(["Japanese", "American English", "French", "German", "Italian", "Spanish", "Chinese", "Korean", "Dutch", "Portuguese", "Russian", "Taiwanese", "British English"])]),
        C("System", "region_index", "Region", "choice", "1", (("0", "Japan"), ("1", "USA"), ("2", "Europe"), ("3", "Australia"), ("4", "China"), ("5", "Korea"), ("6", "Taiwan"))),
        C("Audio", "output_engine", "Audio backend", "text", "auto"),
        C("Audio", "volume", "Volume (0-200)", "int", "100"),
        C("UI", "fullscreen", "Start fullscreen", B, "false"),
        C("UI", "confirmStop", "Confirm on stop", "choice", "0", (("0", "Always"), ("1", "Only if game unresponsive"), ("2", "Never"))),
    ],
    "azahar": [
        C("Renderer", "graphics_api", "Graphics API", "choice", "1", _GFX),
        C("Renderer", "resolution_factor", "Internal resolution (x native)", "choice", "1", [(str(i), f"{i}x") for i in range(1, 11)]),
        C("Renderer", "use_vsync", "VSync", B, "true"),
        C("Renderer", "use_hw_shader", "Hardware shaders", B, "true"),
        C("Renderer", "use_disk_shader_cache", "Disk shader cache", B, "true"),
        C("Renderer", "async_shader_compilation", "Async shader compilation", B, "false"),
        C("Renderer", "texture_filter", "Texture filter", "choice", "0", [(str(i), n) for i, n in enumerate(["None", "Anime4K", "Bicubic", "ScaleForce", "xBRZ", "MMPX"])]),
        C("Renderer", "filter_mode", "Linear filtering", B, "true"),
        C("Renderer", "shaders_accurate_mul", "Accurate multiplication", B, "true"),
        C("Renderer", "disable_right_eye_render", "Disable right eye (3D off)", B, "true"),
        C("Layout", "layout_option", "Screen layout", "choice", "0", [(str(i), n) for i, n in enumerate(["Default", "Single screen", "Large screen", "Side by side", "Separate windows", "Hybrid"])]),
        C("Core", "use_cpu_jit", "CPU JIT", B, "true"),
        C("Core", "cpu_clock_percentage", "CPU clock %", "int", "100"),
        C("System", "is_new_3ds", "New 3DS mode", B, "true"),
        C("System", "region_value", "Region", "choice", "-1", (("-1", "Auto"), ("0", "Japan"), ("1", "USA"), ("2", "Europe"), ("3", "Australia"), ("4", "China"), ("5", "Korea"), ("6", "Taiwan"))),
        C("Utility", "custom_textures", "Custom textures", B, "false"),
        C("Utility", "preload_textures", "Preload custom textures", B, "false"),
        C("Utility", "async_custom_loading", "Async texture loading", B, "true"),
        C("Utility", "dump_textures", "Dump textures", B, "false"),
        C("Audio", "volume", "Volume (0-1)", "float", "1"),
        C("UI", "fullscreen", "Start fullscreen", B, "false"),
    ],
    "cemu": [
        C("Graphic", "api", "Graphics API", "choice", "1", (("0", "OpenGL"), ("1", "Vulkan"))),
        C("Graphic", "VSync", "VSync", "choice", "0", (("0", "Off"), ("1", "On"), ("2", "Adaptive"))),
        C("Graphic", "GX2DrawdoneSync", "Full sync at GX2DrawDone", B, "true"),
        C("Graphic", "UpscaleFilter", "Upscale filter", "choice", "0", (("0", "Bilinear"), ("1", "Bicubic"), ("2", "Hermite"), ("3", "Nearest"))),
        C("Graphic", "DownscaleFilter", "Downscale filter", "choice", "0", (("0", "Bilinear"), ("1", "Bicubic"), ("2", "Hermite"), ("3", "Nearest"))),
        C("Graphic", "FullscreenScaling", "Fullscreen scaling", "choice", "0", (("0", "Keep aspect"), ("1", "Stretch"))),
        C("Graphic", "AsyncCompile", "Async shader compile", B, "true"),
        C("Graphic", "vkAccurateBarriers", "Accurate barriers", B, "true"),
        C("Audio", "api", "Audio API", "choice", "3", (("0", "DirectSound"), ("1", "XAudio2"), ("3", "Cubeb"))),
        C("Audio", "delay", "Audio latency", "int", "2"),
        C("", "fullscreen", "Start fullscreen", B, "false"),
        C("", "check_update", "Check for updates", B, "false"),
        C("", "console_language", "Console language", "choice", "1", [(str(i), n) for i, n in enumerate(["Japanese", "English", "French", "German", "Italian", "Spanish", "Chinese", "Korean", "Dutch", "Portuguese", "Russian", "Taiwanese"])]),
        C("", "use_discord_presence", "Discord presence", B, "false"),
        C("", "disable_screensaver", "Disable screensaver", B, "true"),
    ],
    "melonds": [
        C("3D", "Renderer", "3D renderer", "choice", "1", (("0", "Software"), ("1", "OpenGL"), ("2", "OpenGL compute"))),
        C("3D.GL", "ScaleFactor", "Internal resolution (x)", "int", "1"),
        C("3D.GL", "BetterPolygons", "Better polygons", B, "false"),
        C("3D.GL", "HiresCoordinates", "High-res coordinates", B, "false"),
        C("Screen", "VSync", "VSync", B, "false"),
        C("Screen", "Filter", "Linear filter", B, "true"),
        C("JIT", "Enable", "JIT recompiler", B, "false"),
        C("DS", "DirectBoot", "Direct boot", B, "false"),
        C("Emu", "ExternalBIOSEnable", "Use external BIOS", B, "false"),
        C("Audio", "Volume", "Volume (0-256)", "int", "256"),
    ],
    "snes9x": [
        C("Display", "Fullscreen", "Fullscreen", B, "false"),
        C("Display", "VSync", "VSync", B, "true"),
        C("Display", "MaintainAspectRatio", "Keep aspect ratio", B, "true"),
        C("Display", "BilinearFilter", "Bilinear filter", B, "true"),
        C("Display", "Shader", "Shader preset", "text", ""),
        C("Display", "HighResolutionMode7", "Hi-res Mode 7", B, "false"),
        C("Sound", "Volume", "Volume", "text", ""),
        C("Emulation", "FrameSkip", "Frame skip", "text", ""),
    ],
    "project64": [
        C("Settings", "Auto Full Screen", "Start fullscreen", B, "0"),
        C("Settings", "Hide Advanced Settings", "Hide advanced settings", B, "1"),
    ],
}

# emulator -> (config file relative to data dir, backend, qt style)
FILES: dict[str, tuple[str, str, bool]] = {
    "eden": ("config/qt-config.ini", "ini", True),
    "yuzu": ("config/qt-config.ini", "ini", True),
    "azahar": ("config/qt-config.ini", "ini", True),
    "cemu": ("settings.xml", "xml", False),
    "melonds": ("melonDS.toml", "ini", False),
    "snes9x": ("snes9x.conf", "ini", False),
    "project64": ("Config/Project64.cfg", "ini", False),
    "nes": ("", "ini", False),
}
TRUE = {"true", "1", "yes", "on"}


def dolphin_schema() -> list[Opt]:
    p = SCHEMA_DIR / "dolphin.json"
    if not p.is_file():
        return []
    return [Opt(r["section"], r["key"], r["kind"], r["default"], "", (), r["file"])
            for r in json.loads(p.read_text(encoding="utf-8"))]


def schema_for(emu_id: str) -> list[Opt]:
    return dolphin_schema() if emu_id == "dolphin" else list(CURATED.get(emu_id, []))


def files_for(emu_id: str, data_dir: Path) -> list[tuple[str, Path, str, bool]]:
    """[(relative-id, absolute path, backend, qt)]"""
    if emu_id == "dolphin":
        return [(f, data_dir / f, "ini", False)
                for f in ("Config/Dolphin.ini", "Config/GFX.ini", "Config/WiimoteNew.ini", "Config/FreeLookNew.ini")]
    rel, be, qt = FILES.get(emu_id, ("", "ini", False))
    return [(rel, data_dir / rel, be, qt)] if rel else []


def _sep(emu_id: str) -> str:
    return " = " if emu_id == "melonds" else "="


def load(emu_id: str, data_dir: Path):
    """Return rows [(file, Opt, current value or None)] incl. unknown keys found on disk."""
    schema = schema_for(emu_id)
    rows, seen = [], set()
    for rel, path, be, _qt in files_for(emu_id, data_dir):
        cur = iniedit.xml_read(path) if be == "xml" else iniedit.ini_read(path, "=")
        for o in schema:
            if (o.file or rel) != rel:
                continue
            v = cur.get((o.section, o.key))
            rows.append((rel, o, v.strip('"') if isinstance(v, str) else v))
            seen.add((rel, o.section, o.key))
        for (s, k), v in cur.items():
            if (rel, s, k) in seen or "\\" in k or k.startswith("#"):
                continue
            rows.append((rel, Opt(s, k, "text", "", ""), v.strip('"')))
    return rows


def save(emu_id: str, data_dir: Path, changes: dict[str, dict[tuple[str, str], str]]) -> None:
    fmap = {rel: (path, be, qt) for rel, path, be, qt in files_for(emu_id, data_dir)}
    for rel, ch in changes.items():
        if not ch or rel not in fmap:
            continue
        path, be, qt = fmap[rel]
        if be == "xml":
            iniedit.xml_write(path, ch)
        else:
            if emu_id == "melonds":  # TOML: quote strings
                ch = {k: (v if v in ("true", "false") or v.lstrip("-").replace(".", "", 1).isdigit() else f'"{v}"')
                      for k, v in ch.items()}
            iniedit.ini_write(path, ch, _sep(emu_id), qt)
