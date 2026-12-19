"""Line-preserving INI/TOML-ish editor and a leaf-level XML editor."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

_SEC = re.compile(r"^\s*\[(.+?)\]\s*$")


def _read(p: Path) -> list[str]:
    if not p.is_file():
        return []
    return p.read_text(encoding="utf-8-sig", errors="replace").splitlines()


def _split(line: str, sep: str):
    if not line.strip() or line.lstrip()[:1] in ";#" or _SEC.match(line) or sep not in line:
        return None
    k, v = line.split(sep, 1)
    return k.strip(), v.strip()


def ini_read(p: Path, sep: str = "=") -> dict[tuple[str, str], str]:
    out, sec = {}, ""
    for ln in _read(p):
        m = _SEC.match(ln)
        if m:
            sec = m.group(1)
            continue
        kv = _split(ln, sep)
        if kv:
            out[(sec, kv[0])] = kv[1]
    return out


def ini_write(p: Path, changes: dict[tuple[str, str], str], sep: str = "=", qt: bool = False) -> None:
    """Set keys, preserving everything else. qt=True also writes Qt's
    `key\\default=false` / `key\\use_global=true` companions."""
    lines = _read(p)
    todo = dict(changes)
    if qt:
        for (s, k), v in list(changes.items()):
            todo[(s, k + "\\default")] = "false"
            if (s, k + "\\use_global") not in todo:
                todo[(s, k + "\\use_global")] = "true"
    sec, out = "", []
    last_idx: dict[str, int] = {}
    for ln in lines:
        m = _SEC.match(ln)
        if m:
            sec = m.group(1)
            last_idx[sec] = len(out)
        else:
            kv = _split(ln, sep)
            if kv and (sec, kv[0]) in todo:
                ln = f"{kv[0]}{sep}{todo.pop((sec, kv[0]))}"
        out.append(ln)
        if sec in last_idx and ln.strip():
            last_idx[sec] = len(out)
    for (s, k), v in todo.items():
        row = f"{k}{sep}{v}"
        if s in last_idx:
            i = last_idx[s]
            out.insert(i, row)
            for ss in last_idx:
                if last_idx[ss] >= i and ss != s:
                    last_idx[ss] += 1
            last_idx[s] = i + 1
        else:
            if out and out[-1].strip():
                out.append("")
            if s:
                out.append(f"[{s}]")
            out.append(row)
            last_idx[s] = len(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(out) + "\n", encoding="utf-8")


def xml_read(p: Path) -> dict[tuple[str, str], str]:
    out = {}
    try:
        root = ET.parse(p).getroot()
    except Exception:
        return out

    def walk(el, path):
        kids = list(el)
        if not kids:
            out[(path.rsplit("/", 1)[0] if "/" in path else "", el.tag)] = (el.text or "").strip()
            return
        for c in kids:
            walk(c, f"{path}/{c.tag}" if path else c.tag)
    for c in root:
        if list(c):
            for cc in c:
                walk(cc, f"{c.tag}/{cc.tag}")
        else:
            out[("", c.tag)] = (c.text or "").strip()
    return out


def xml_write(p: Path, changes: dict[tuple[str, str], str]) -> None:
    if p.is_file():
        try:
            tree = ET.parse(p)
            root = tree.getroot()
        except Exception:
            root = ET.Element("content")
            tree = ET.ElementTree(root)
    else:
        root = ET.Element("content")
        tree = ET.ElementTree(root)
    for (sec, key), v in changes.items():
        el = root
        for part in [x for x in sec.split("/") if x]:
            nxt = el.find(part)
            el = nxt if nxt is not None else ET.SubElement(el, part)
        leaf = el.find(key)
        if leaf is None:
            leaf = ET.SubElement(el, key)
        leaf.text = v
    ET.indent(tree)
    p.parent.mkdir(parents=True, exist_ok=True)
    tree.write(p, encoding="utf-8", xml_declaration=True)
