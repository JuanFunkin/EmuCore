"""Keyboard control mapping written in each emulator's own format (no Qt needed).

Verified against the bundled sources: Eden/Yuzu (`player_0_button_a`, ParamPackage),
Azahar (`profiles\\1\\button_a`, ParamPackage). Dolphin uses its `Buttons/A = `X``
expression syntax (best effort for key names).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from . import iniedit

# Qt::Key values used as defaults for unbound sticks
KEY_W, KEY_A, KEY_S, KEY_D, KEY_SHIFT = 0x57, 0x41, 0x53, 0x44, 0x01000020


@dataclass(frozen=True)
class Slot:
    id: str        # unique within an emulator
    group: str
    label: str


def _esc(s: str) -> str:
    return s.replace("$", "$2").replace(":", "$0").replace(",", "$1")


def _unesc(s: str) -> str:
    return s.replace("$1", ",").replace("$0", ":").replace("$2", "$")


def kb(code: int) -> str:
    return f"engine:keyboard,code:{code},toggle:0"


def analog(k: dict[str, int], scale: float = 0.5) -> str:
    parts = [f"{d}:{_esc(kb(k[d]))}" for d in ("up", "down", "left", "right", "modifier")]
    return "engine:analog_from_button," + ",".join(parts) + f",modifier_scale:{scale}"


def _code(param: str) -> int:
    m = re.search(r"code:(\d+)", param)
    return int(m.group(1)) if m else 0


def _parse_analog(param: str) -> dict[str, int]:
    out = {}
    for d in ("up", "down", "left", "right", "modifier"):
        m = re.search(rf"(?:^|,){d}:([^,]*)", param)
        if m:
            out[d] = _code(_unesc(m.group(1)))
    return out


# ------------------------------------------------------------------ slots
def _sticks(prefix: str, names: dict[str, str], group: str) -> list[Slot]:
    dirs = (("up", "↑"), ("down", "↓"), ("left", "←"), ("right", "→"), ("modifier", "Modifier (slow)"))
    return [Slot(f"{n}.{d}", group.format(name=lbl), lab) for n, lbl in names.items() for d, lab in dirs]


SWITCH_BTN = [("a", "A"), ("b", "B"), ("x", "X"), ("y", "Y"), ("l", "L"), ("r", "R"), ("zl", "ZL"), ("zr", "ZR"),
              ("plus", "+"), ("minus", "−"), ("dup", "D-Pad ↑"), ("ddown", "D-Pad ↓"), ("dleft", "D-Pad ←"),
              ("dright", "D-Pad →"), ("lstick", "L3 (click)"), ("rstick", "R3 (click)"), ("home", "Home"),
              ("screenshot", "Screenshot")]
SWITCH = ([Slot(i, "Buttons", l) for i, l in SWITCH_BTN]
          + _sticks("", {"lstick_axis": "Left stick", "rstick_axis": "Right stick"}, "{name}"))

N3DS_BTN = [("a", "A"), ("b", "B"), ("x", "X"), ("y", "Y"), ("l", "L"), ("r", "R"), ("zl", "ZL"), ("zr", "ZR"),
            ("start", "Start"), ("select", "Select"), ("up", "D-Pad ↑"), ("down", "D-Pad ↓"),
            ("left", "D-Pad ←"), ("right", "D-Pad →"), ("home", "Home")]
N3DS = ([Slot(i, "Buttons", l) for i, l in N3DS_BTN]
        + _sticks("", {"circle_pad": "Circle Pad", "c_stick": "C-Stick"}, "{name}"))

GC = ([Slot(f"Buttons/{b}", "GameCube — Buttons", b) for b in ("A", "B", "X", "Y", "Z", "Start")]
      + [Slot(f"Main Stick/{d}", "GameCube — Main stick", d) for d in ("Up", "Down", "Left", "Right", "Modifier")]
      + [Slot(f"C-Stick/{d}", "GameCube — C-stick", d) for d in ("Up", "Down", "Left", "Right", "Modifier")]
      + [Slot(f"Triggers/{d}", "GameCube — Triggers", d) for d in ("L", "R")]
      + [Slot(f"D-Pad/{d}", "GameCube — D-Pad", d) for d in ("Up", "Down", "Left", "Right")])
WII = ([Slot(f"Buttons/{b}", "Wii Remote — Buttons", b) for b in ("A", "B", "1", "2", "-", "+", "Home")]
       + [Slot(f"D-Pad/{d}", "Wii Remote — D-Pad", d) for d in ("Up", "Down", "Left", "Right")]
       + [Slot(f"Shake/{d}", "Wii Remote — Shake", d) for d in ("X", "Y", "Z")])

SUPPORTED = ("eden", "yuzu", "azahar", "dolphin", "cemu", "melonds", "snes9x", "project64", "nes")


_Q = 0x01000000
# Qt::Key -> Windows virtual-key / SDL scancode for the non-letter keys
_VK = {_Q + 0x12: 0x25, _Q + 0x13: 0x26, _Q + 0x14: 0x27, _Q + 0x15: 0x28, _Q + 4: 0x0D, _Q + 5: 0x0D,
       _Q + 1: 9, _Q + 3: 8, _Q + 0: 0x1B, _Q + 0x20: 0x10, _Q + 0x21: 0x11, _Q + 0x23: 0x12,
       _Q + 6: 0x2D, _Q + 7: 0x2E, _Q + 0x10: 0x24, _Q + 0x11: 0x23, _Q + 0x16: 0x21, _Q + 0x17: 0x22}
_VK.update({_Q + 0x30 + i: 0x70 + i for i in range(12)})
_SC = {_Q + 4: 40, _Q + 5: 40, _Q + 0: 41, _Q + 3: 42, _Q + 1: 43, 0x20: 44, _Q + 0x14: 79, _Q + 0x12: 80,
       _Q + 0x15: 81, _Q + 0x13: 82, _Q + 0x20: 225, _Q + 0x21: 224, _Q + 0x23: 226, _Q + 6: 73,
       _Q + 0x10: 74, _Q + 0x16: 75, _Q + 7: 76, _Q + 0x11: 77, _Q + 0x17: 78}
_SC.update({_Q + 0x30 + i: 58 + i for i in range(12)})
_SC.update({0x30 + i: 30 + i for i in range(1, 10)})
_SC[0x30] = 39


def qt_to_vk(k: int) -> int:
    return _VK.get(k, k if (0x30 <= k <= 0x5A or k == 0x20) else 0)


def vk_to_qt(v: int) -> int:
    inv = {b: a for a, b in _VK.items() if a != _Q + 5}
    return inv.get(v, v if (0x30 <= v <= 0x5A or v == 0x20) else 0)


def qt_to_sdl(k: int) -> int:
    if 0x41 <= k <= 0x5A:
        return 4 + k - 0x41
    return _SC.get(k, 0)


def sdl_to_qt(sc: int) -> int:
    if 4 <= sc <= 29:
        return 0x41 + sc - 4
    inv = {b: a for a, b in _SC.items() if a != _Q + 5}
    return inv.get(sc, 0)


# ---- Cemu (VPAD / Wii U GamePad, keyboard) ----
CEMU = ([Slot(str(i), "Buttons", l) for i, l in
         [(1, "A"), (2, "B"), (3, "X"), (4, "Y"), (5, "L"), (6, "R"), (7, "ZL"), (8, "ZR"), (9, "+"), (10, "−"),
          (11, "D-Pad ↑"), (12, "D-Pad ↓"), (13, "D-Pad ←"), (14, "D-Pad →"), (15, "L3 (click)"),
          (16, "R3 (click)"), (27, "Home"), (26, "Screen toggle"), (25, "Mic")]]
        + [Slot(str(i), "Left stick", l) for i, l in [(17, "↑"), (18, "↓"), (19, "←"), (20, "→")]]
        + [Slot(str(i), "Right stick", l) for i, l in [(21, "↑"), (22, "↓"), (23, "←"), (24, "→")]])

# ---- melonDS ----
MELON = [Slot(b, "Nintendo DS", b) for b in ("A", "B", "X", "Y", "L", "R", "Start", "Select", "Up", "Down", "Left", "Right")]

# ---- Snes9x ----
SNES = [Slot(b, "Controller 1", b) for b in ("Up", "Down", "Left", "Right", "A", "B", "X", "Y", "L", "R", "Start", "Select")]

# ---- Project64 ----
PJ64 = ([Slot(k, "N64 — Buttons", l) for k, l in [("ButtonA", "A"), ("ButtonB", "B"), ("ButtonStart", "Start"),
                                                   ("ButtonZ", "Z"), ("ButtonL", "L"), ("ButtonR", "R")]]
        + [Slot(k, "N64 — D-Pad", l) for k, l in [("DPadUp", "↑"), ("DPadDown", "↓"), ("DPadLeft", "←"), ("DPadRight", "→")]]
        + [Slot(k, "N64 — C buttons", l) for k, l in [("CButtonUp", "C ↑"), ("CButtonDown", "C ↓"), ("CButtonLeft", "C ←"), ("CButtonRight", "C →")]]
        + [Slot(k, "N64 — Analog stick", l) for k, l in [("AnalogUp", "↑"), ("AnalogDown", "↓"), ("AnalogLeft", "←"), ("AnalogRight", "→")]])
_PJ_GUID = "{A15C6E10-0000-4000-8000-000000000001}"


# ---- NES (patched build reads nes-controls.ini next to the exe; SDL key names) ----
NES = [Slot(k, "NES — Controller 1", l) for k, l in
       [("A", "A"), ("B", "B"), ("Start", "Start"), ("Select", "Select"), ("Up", "↑"), ("Down", "↓"),
        ("Left", "←"), ("Right", "→"), ("TurboA", "Turbo A"), ("TurboB", "Turbo B")]]
_SDL_NAMES = {_Q + 0x14: "Right", _Q + 0x12: "Left", _Q + 0x15: "Down", _Q + 0x13: "Up", _Q + 4: "Return",
              _Q + 5: "Return", 0x20: "Space", _Q + 1: "Tab", _Q + 3: "Backspace", _Q + 0: "Escape",
              _Q + 0x20: "Left Shift", _Q + 0x21: "Left Ctrl", _Q + 0x23: "Left Alt"}


def _nes_name(k: int) -> str:
    return _SDL_NAMES.get(k) or (chr(k) if 0x30 <= k <= 0x5A else "")


def _nes_parse(name: str) -> int:
    name = name.strip()
    for q, n in _SDL_NAMES.items():
        if n.lower() == name.lower() and q != _Q + 5:
            return q
    return ord(name.upper()) if len(name) == 1 else 0


def slots_for(emu: str) -> list[Slot]:
    return {"eden": SWITCH, "yuzu": SWITCH, "azahar": N3DS, "dolphin": GC + WII, "cemu": CEMU,
            "melonds": MELON, "snes9x": SNES, "project64": PJ64, "nes": NES}.get(emu, [])


def _qt_name(k: int) -> str:
    from PySide6.QtGui import QKeySequence
    return QKeySequence(k).toString()


def _qt_parse(name: str) -> int:
    from PySide6.QtGui import QKeySequence
    seq = QKeySequence.fromString(name)
    return int(seq[0].key()) if seq.count() else 0


def _cemu_xml(base: Path) -> Path:
    return base / "controllerProfiles" / "controller0.xml"


def _load_cemu(base: Path) -> dict[str, int]:
    out = {s.id: 0 for s in CEMU}
    try:
        import xml.etree.ElementTree as ET
        root = ET.parse(_cemu_xml(base)).getroot()
        for e in root.iter("entry"):
            m, b = e.findtext("mapping", "").strip(), e.findtext("button", "").strip()
            if m in out and b.isdigit():
                out[m] = vk_to_qt(int(b))
    except Exception:
        pass
    return out


def _save_cemu(base: Path, vals: dict[str, int]) -> None:
    ent = "".join(f"\t\t\t<entry>\n\t\t\t\t<mapping>{k}</mapping>\n\t\t\t\t<button>{qt_to_vk(v)}</button>\n\t\t\t</entry>\n"
                  for k, v in vals.items() if v and qt_to_vk(v))
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<emulated_controller>\n\t<type>Wii U GamePad</type>\n'
           '\t<controller>\n\t\t<api>Keyboard</api>\n\t\t<uuid>keyboard</uuid>\n\t\t<display_name>Keyboard</display_name>\n'
           '\t\t<axis>\n\t\t\t<deadzone>0.25</deadzone>\n\t\t\t<range>1</range>\n\t\t</axis>\n'
           '\t\t<rotation>\n\t\t\t<deadzone>0.25</deadzone>\n\t\t\t<range>1</range>\n\t\t</rotation>\n'
           '\t\t<trigger>\n\t\t\t<deadzone>0.25</deadzone>\n\t\t\t<range>1</range>\n\t\t</trigger>\n'
           f'\t\t<mappings>\n{ent}\t\t</mappings>\n\t</controller>\n</emulated_controller>\n')
    p = _cemu_xml(base)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(xml, encoding="utf-8")


# ------------------------------------------------------------------ Eden / Yuzu
def _qt_path(emu: str, data: Path) -> Path:
    return data / "config" / "qt-config.ini"


def _load_qt(emu: str, data: Path) -> dict[str, int]:
    cur = iniedit.ini_read(_qt_path(emu, data))
    out: dict[str, int] = {}
    for s in slots_for(emu):
        if "." in s.id:
            n, d = s.id.split(".")
            name = n.replace("_axis", "")
            key = f"player_0_{name}" if emu != "azahar" else f"profiles\\1\\{name}"
            sec = "Controls"
            v = cur.get((sec, key), "").strip('"')
            val = _parse_analog(v).get(d, 0) if v else 0
        else:
            key = f"player_0_button_{s.id}" if emu != "azahar" else f"profiles\\1\\button_{s.id}"
            v = cur.get(("Controls", key), "").strip('"')
            val = _code(v) if v else 0
        out[s.id] = val
    return out


def _save_qt(emu: str, data: Path, vals: dict[str, int]) -> None:
    ch: dict[tuple[str, str], str] = {}
    az = emu == "azahar"
    if az:
        iniedit.ini_write(_qt_path(emu, data), {("Controls", "profiles\\size"): "1",
                                                ("Controls", "profiles\\1\\name"): "default"}, "=", qt=False)
    else:
        ch[("Controls", "player_0_connected")] = "true"
    sticks: dict[str, dict[str, int]] = {}
    for s in slots_for(emu):
        v = vals.get(s.id, 0)
        if "." in s.id:
            n, d = s.id.split(".")
            sticks.setdefault(n, {})[d] = v
        elif v:
            key = f"profiles\\1\\button_{s.id}" if az else f"player_0_button_{s.id}"
            ch[("Controls", key)] = f'"{kb(v)}"'
    dflt = {"up": KEY_W, "down": KEY_S, "left": KEY_A, "right": KEY_D, "modifier": KEY_SHIFT}
    for n, k in sticks.items():
        if any(k.values()):
            full = {d: k.get(d) or dflt[d] for d in dflt}
            name = n.replace("_axis", "")
            key = f"profiles\\1\\{name}" if az else f"player_0_{name}"
            ch[("Controls", key)] = f'"{analog(full)}"'
    iniedit.ini_write(_qt_path(emu, data), ch, "=", qt=True)


# ------------------------------------------------------------------ Dolphin
_DOLPHIN = {"GC": ("Config/GCPadNew.ini", "GCPad1", GC), "WII": ("Config/WiimoteNew.ini", "Wiimote1", WII)}


def _load_dolphin(data: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for tag, (rel, sec, slots) in _DOLPHIN.items():
        cur = iniedit.ini_read(data / rel)
        for s in slots:
            out[f"{tag}:{s.id}"] = cur.get((sec, s.id), "").strip("`")
    return out


def _save_dolphin(data: Path, vals: dict[str, str]) -> None:
    for tag, (rel, sec, slots) in _DOLPHIN.items():
        ch = {(sec, s.id): f"`{vals[f'{tag}:{s.id}']}`" for s in slots if vals.get(f"{tag}:{s.id}")}
        if ch:
            ch[(sec, "Device")] = "DInput/0/Keyboard Mouse"
            if tag == "WII":
                ch[(sec, "Source")] = "1"
            iniedit.ini_write(data / rel, ch, " = ")


def load(emu: str, data: Path) -> dict:
    if emu == "dolphin":
        return _load_dolphin(data)
    if emu == "cemu":
        return _load_cemu(data)
    if emu == "nes":
        cur = iniedit.ini_read(data / "nes-controls.ini", "=")
        return {s.id: _nes_parse(cur.get(("", s.id), "")) for s in NES}
    if emu == "melonds":
        cur = iniedit.ini_read(data / "melonDS.toml", "=")
        return {s.id: int(cur.get(("Instance0.Keyboard", s.id), "0").strip() or 0) if cur.get(("Instance0.Keyboard", s.id), "0").strip().lstrip("-").isdigit() else 0
                for s in MELON}
    if emu == "snes9x":
        cur = iniedit.ini_read(data / "snes9x-qt.conf", "=")
        return {s.id: _qt_parse(cur.get(("Controller_0", s.id + "0"), "").strip('"').removeprefix("Keyboard ")) for s in SNES}
    if emu == "project64":
        cur = iniedit.ini_read(data / "Config" / "Project64.cfg", "=")
        out = {}
        for s in PJ64:
            parts = cur.get(("Controller 1", s.id), "").strip('"').split()
            ok = len(parts) >= 2 and parts[0].upper() == _PJ_GUID.upper()
            out[s.id] = sdl_to_qt(int(parts[1], 16)) if ok else 0
        return out
    return _load_qt(emu, data)


def save(emu: str, data: Path, vals: dict) -> None:
    if emu == "dolphin":
        _save_dolphin(data, vals)
    elif emu == "cemu":
        _save_cemu(data, vals)
    elif emu == "nes":
        ch = {("", s.id): _nes_name(vals[s.id]) for s in NES if vals.get(s.id) and _nes_name(vals[s.id])}
        iniedit.ini_write(data / "nes-controls.ini", ch, "=")
    elif emu == "melonds":
        ch = {("Instance0.Keyboard", s.id): str(vals[s.id]) for s in MELON if vals.get(s.id)}
        iniedit.ini_write(data / "melonDS.toml", ch, " = ")
    elif emu == "snes9x":
        ch = {("Controller_0", s.id + "0"): f"Keyboard {_qt_name(vals[s.id])}" for s in SNES if vals.get(s.id)}
        iniedit.ini_write(data / "snes9x-qt.conf", ch, "=")
    elif emu == "project64":
        ch = {("Controller 1", s.id): f"{_PJ_GUID} {qt_to_sdl(vals[s.id]):02X} 0 5"
              for s in PJ64 if vals.get(s.id) and qt_to_sdl(vals[s.id])}
        iniedit.ini_write(data / "Config" / "Project64.cfg", ch, "=")
    else:
        _save_qt(emu, data, vals)


def base_dir(emu: str, data_dir: Path, exe: Path | None) -> Path:
    """Folder that holds the control files of this emulator."""
    if emu in ("snes9x", "project64", "nes") and exe:
        return exe.parent
    return data_dir


def dolphin_slots() -> list[tuple[str, Slot]]:
    return [("GC", s) for s in GC] + [("WII", s) for s in WII]
