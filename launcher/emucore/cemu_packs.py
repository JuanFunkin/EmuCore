"""Paquetes gráficos de Cemu: escaneo, activación/desactivación y descarga.

El estado se guarda en settings.xml (<GraphicPack><Entry filename=... disabled="true"/>),
igual que lo hace Cemu (ver emulators/cemu/src/config/CemuConfig.cpp).
"""
from __future__ import annotations

import io
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

RELEASES_API = "https://api.github.com/repos/cemu-project/cemu_graphic_packs/releases/latest"


@dataclass
class GraphicPack:
    rules: Path            # ruta absoluta a rules.txt
    rel: str               # ruta relativa tal como la guarda Cemu (graphicPacks/.../rules.txt)
    name: str
    path: str = ""
    description: str = ""
    title_ids: list[str] = field(default_factory=list)
    enabled: bool = False


def _parse_rules(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    in_def = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            in_def = line.lower() == "[definition]"
            continue
        if in_def and "=" in line and not line.startswith(("#", ";")):
            k, v = line.split("=", 1)
            out[k.strip().lower()] = v.strip().strip('"')
    return out


def _settings_path(data_dir: Path) -> Path:
    return data_dir / "settings.xml"


def _load_state(data_dir: Path) -> dict[str, bool]:
    """filename normalizado -> habilitado. Los paquetes sin entrada están deshabilitados."""
    state: dict[str, bool] = {}
    try:
        root = ET.parse(_settings_path(data_dir)).getroot()
    except (OSError, ET.ParseError):
        return state
    for e in root.iterfind("./GraphicPack/Entry"):
        fn = (e.get("filename") or "").replace("\\", "/")
        if fn:
            state[fn] = e.get("disabled", "false").lower() != "true"
    return state


def scan(data_dir: Path) -> list[GraphicPack]:
    base = data_dir / "graphicPacks"
    state = _load_state(data_dir)
    packs: list[GraphicPack] = []
    if not base.is_dir():
        return packs
    for rules in base.rglob("rules.txt"):
        try:
            d = _parse_rules(rules.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        rel = "graphicPacks/" + rules.relative_to(base).as_posix()
        packs.append(GraphicPack(
            rules=rules, rel=rel,
            name=d.get("name", rules.parent.name),
            path=d.get("path", ""),
            description=d.get("description", ""),
            title_ids=[t.strip().lower() for t in d.get("titleids", "").split(",") if t.strip()],
            enabled=state.get(rel, False),
        ))
    return sorted(packs, key=lambda p: (p.path.lower(), p.name.lower()))


def set_enabled(data_dir: Path, rel: str, enabled: bool) -> None:
    """Activa/desactiva un paquete editando settings.xml sin tocar el resto."""
    sp = _settings_path(data_dir)
    try:
        tree = ET.parse(sp)
        root = tree.getroot()
    except (OSError, ET.ParseError):
        root = ET.Element("content")
        tree = ET.ElementTree(root)
    gp = root.find("GraphicPack")
    if gp is None:
        gp = ET.SubElement(root, "GraphicPack")
    entry = None
    for e in gp.iterfind("Entry"):
        if (e.get("filename") or "").replace("\\", "/") == rel:
            entry = e
            break
    if entry is None:
        entry = ET.SubElement(gp, "Entry", {"filename": rel})
    if enabled:
        entry.attrib.pop("disabled", None)
    else:
        entry.set("disabled", "true")
    data_dir.mkdir(parents=True, exist_ok=True)
    ET.indent(tree)
    tree.write(sp, encoding="utf-8", xml_declaration=True)


def download_latest(data_dir: Path, progress=lambda msg: None) -> str:
    """Descarga el último release de cemu_graphic_packs a graphicPacks/downloadedGraphicPacks."""
    progress("Consultando la última versión…")
    req = urllib.request.Request(RELEASES_API, headers={"User-Agent": "EmuCore"})
    with urllib.request.urlopen(req, timeout=30) as r:
        release = json.load(r)
    asset = next((a for a in release.get("assets", [])
                  if re.search(r"graphicpacks.*\.zip$", a["name"], re.I)), None)
    if asset is None:
        raise RuntimeError("El release no contiene un ZIP de paquetes gráficos.")
    progress(f"Descargando {asset['name']}…")
    req = urllib.request.Request(asset["browser_download_url"], headers={"User-Agent": "EmuCore"})
    with urllib.request.urlopen(req, timeout=120) as r:
        blob = r.read()
    dest = data_dir / "graphicPacks" / "downloadedGraphicPacks"
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for m in z.namelist():  # evitar rutas fuera del destino
            if Path(m).is_absolute() or ".." in Path(m).parts:
                raise RuntimeError(f"Ruta insegura en el ZIP: {m}")
        z.extractall(dest)
    return release.get("tag_name", asset["name"])
