"""Install Switch keys and firmware for Eden / Yuzu (portable `user/` folder)."""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

KEY_FILES = ("prod.keys", "title.keys", "dev.keys")


def keys_dir(data: Path) -> Path:
    return data / "keys"


def firmware_dir(data: Path) -> Path:
    return data / "nand" / "system" / "Contents" / "registered"


def install_keys(data: Path, src: Path) -> list[str]:
    """`src` = a keys file or a folder containing them. Returns installed names."""
    files = [src] if src.is_file() else [p for p in src.rglob("*") if p.name.lower() in KEY_FILES]
    out = []
    keys_dir(data).mkdir(parents=True, exist_ok=True)
    for f in files:
        if f.name.lower() not in KEY_FILES and f.suffix.lower() != ".keys":
            continue
        shutil.copy2(f, keys_dir(data) / f.name.lower())
        out.append(f.name)
    return out


def keys_status(data: Path) -> str:
    return ", ".join(n for n in KEY_FILES if (keys_dir(data) / n).is_file())


def install_firmware(data: Path, src: Path) -> int:
    """`src` = folder or .zip with the firmware .nca files. Returns files copied."""
    dst = firmware_dir(data)
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    if src.is_file() and src.suffix.lower() == ".zip":
        with zipfile.ZipFile(src) as z:
            for m in z.infolist():
                name = Path(m.filename).name
                if m.is_dir() or not name.lower().endswith(".nca"):
                    continue
                with z.open(m) as fi, open(dst / name, "wb") as fo:
                    shutil.copyfileobj(fi, fo)
                n += 1
    else:
        for f in (src.rglob("*.nca") if src.is_dir() else []):
            shutil.copy2(f, dst / f.name)
            n += 1
    return n


def firmware_status(data: Path) -> int:
    d = firmware_dir(data)
    return len(list(d.glob("*.nca"))) if d.is_dir() else 0
