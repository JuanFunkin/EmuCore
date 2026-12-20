"""Interfaz Qt de EmuCore."""
from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QThread, QUrl, Signal
from PySide6.QtGui import QColor, QKeySequence, QDesktopServices, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPushButton,
    QScrollArea, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import addons, cemu_packs, controls, mods, settingsdb, switch_setup
from .catalog import EMULATORS, SYSTEMS
from .config import Config, app_root
from .i18n import LANGUAGES, tr
from .launch import LaunchError, build_command, launch
from .library import Enricher, Game, game_for_file, scan

ASSETS = Path(__file__).parent / "assets"

STYLE = """
* { font-size: 13px; }
QMainWindow, QDialog, QWidget { background: #0b0b14; color: #e8e8f4; }
QListWidget, QTableWidget, QLineEdit, QComboBox, QTabWidget::pane {
    background: #12121f; border: 1px solid #2a2a45; border-radius: 6px; }
QListWidget::item { padding: 8px 10px; }
QListWidget::item:selected, QTableWidget::item:selected { background: #2b3cff; color: white; }
QHeaderView::section { background: #171728; color: #aab; padding: 6px; border: none; }
QPushButton { background: #1b1b33; border: 1px solid #34345a; border-radius: 6px; padding: 6px 14px; }
QPushButton:hover { background: #26264a; border-color: #00b4ff; }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #00a2ff, stop:1 #9b30ff);
    border: none; font-weight: bold; color: white; }
QTabBar::tab { background: #12121f; padding: 8px 16px; border: 1px solid #2a2a45; border-bottom: none; }
QTabBar::tab:selected { background: #1d1d3a; color: #00c2ff; }
QScrollArea { border: none; background: #0b0b14; }
QScrollArea > QWidget > QWidget { background: #0b0b14; }
QLabel, QCheckBox { background: transparent; }
QListWidget { outline: none; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border: 1px solid #4a4a7a; border-radius: 4px; background: #12121f; }
QCheckBox::indicator:hover { border-color: #00b4ff; }
QCheckBox::indicator:checked { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #00a2ff, stop:1 #9b30ff); border-color: #00b4ff; }
QComboBox { padding: 5px 10px; min-height: 22px; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: #12121f; selection-background-color: #2b3cff; border: 1px solid #34345a; }
QLineEdit { padding: 6px 8px; }
QLineEdit:focus, QComboBox:focus { border-color: #00b4ff; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #34345a; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #00b4ff; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal { height: 0; }
QListWidget#nav { padding: 6px; }
QListWidget#nav::item { padding: 11px 14px; border-radius: 8px; margin: 2px 0; }
QListWidget#nav::item:selected { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #1f3dff, stop:1 #7b2cff); color: white; }
QListWidget#nav::item:hover:!selected { background: #1a1a30; }
QGroupBox { border: 1px solid #2a2a45; border-radius: 10px; margin-top: 14px; padding: 14px 12px 10px 12px; background: #0f0f1b; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #00c2ff; font-weight: bold; }
QLabel#title { font-size: 20px; font-weight: bold; color: white; }
QTabBar::tab { border-radius: 6px; margin-right: 4px; padding: 8px 18px; }
QTableWidget { gridline-color: #1d1d33; alternate-background-color: #0f0f1b; }
QPushButton.key { min-width: 120px; }
QLabel#hint { color: #8a8aa8; }
"""


def open_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


# --------------------------------------------------------------------------- mods
class ModsTab(QWidget):
    def __init__(self, cfg: Config, emu_id: str):
        super().__init__()
        self.cfg, self.emu_id = cfg, emu_id
        emu = EMULATORS[emu_id]
        lay = QVBoxLayout(self)
        top = QFormLayout()
        self.kind = QComboBox()
        for k in emu.mods:
            self.kind.addItem(tr(k.label), k)
        self.game_id = QLineEdit()
        self.id_label = QLabel()
        top.addRow(tr("Tipo:"), self.kind)
        top.addRow(self.id_label, self.game_id)
        lay.addLayout(top)
        self.hint = QLabel(wordWrap=True)
        self.hint.setObjectName("hint")
        lay.addWidget(self.hint)
        self.items = QListWidget()
        lay.addWidget(self.items)
        row = QHBoxLayout()
        for text, fn in ((tr("Añadir carpeta…"), self.add_dir), (tr("Añadir archivo/ZIP…"), self.add_file),
                         (tr("Eliminar"), self.remove), (tr("Abrir carpeta"), self.open)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        lay.addLayout(row)
        self.kind.currentIndexChanged.connect(self.refresh)
        self.game_id.textChanged.connect(self.refresh)
        self.refresh()

    def _folder(self) -> Path | None:
        k: ModKind = self.kind.currentData()
        try:
            return mods.kind_dir(self.cfg.data_dir(self.emu_id), k, self.game_id.text().strip())
        except ValueError:
            return None

    def refresh(self):
        k = self.kind.currentData()
        self.id_label.setText(tr(k.needs_id) + ":" if k.needs_id else "")
        self.id_label.setVisible(bool(k.needs_id))
        self.game_id.setVisible(bool(k.needs_id))
        self.hint.setText(tr(k.help) if k.help else "")
        self.items.clear()
        f = self._folder()
        if f:
            for p in mods.list_items(f):
                self.items.addItem(p.name + ("/" if p.is_dir() else ""))

    def _need_folder(self) -> Path | None:
        f = self._folder()
        if f is None:
            QMessageBox.warning(self, "EmuCore", tr("Escribe primero un identificador de juego válido."))
        return f

    def _add(self, src: str):
        f = self._need_folder()
        if f and src:
            try:
                mods.add_item(f, Path(src))
            except (OSError, ValueError) as e:
                QMessageBox.critical(self, "EmuCore", str(e))
            self.refresh()

    def add_dir(self):
        self._add(QFileDialog.getExistingDirectory(self, tr("Carpeta del mod/textura")))

    def add_file(self):
        self._add(QFileDialog.getOpenFileName(self, tr("Archivo o ZIP"))[0])

    def remove(self):
        f, it = self._folder(), self.items.currentItem()
        if f and it:
            if QMessageBox.question(self, "EmuCore", tr("¿Eliminar {name}?", name=it.text())) == QMessageBox.Yes:
                mods.remove_item(f, f / it.text().rstrip("/"))
                self.refresh()

    def open(self):
        f = self._need_folder()
        if f:
            open_folder(f)


# --------------------------------------------------------------------------- Cemu
class GraphicPacksTab(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.filter = QLineEdit(placeholderText=tr("Filtrar por nombre, ruta o Title ID…"))
        dl = QPushButton(tr("Descargar paquetes gráficos"))
        dl.clicked.connect(self.download)
        op = QPushButton(tr("Abrir carpeta"))
        op.clicked.connect(lambda: open_folder(self.cfg.data_dir("cemu") / "graphicPacks"))
        row.addWidget(self.filter, 1)
        row.addWidget(dl)
        row.addWidget(op)
        lay.addLayout(row)
        self.list = QListWidget()
        lay.addWidget(self.list, 1)
        self.status = QLabel()
        self.status.setObjectName("hint")
        lay.addWidget(self.status)
        self.filter.textChanged.connect(self.apply_filter)
        self.list.itemChanged.connect(self.toggled)
        self.reload()

    def reload(self):
        self.list.blockSignals(True)
        self.list.clear()
        packs = cemu_packs.scan(self.cfg.data_dir("cemu"))
        for p in packs:
            it = QListWidgetItem(f"{p.path + ' — ' if p.path else ''}{p.name}")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if p.enabled else Qt.Unchecked)
            it.setData(Qt.UserRole, p.rel)
            it.setData(Qt.UserRole + 1, (p.name + p.path + " ".join(p.title_ids)).lower())
            it.setToolTip(p.description)
            self.list.addItem(it)
        self.list.blockSignals(False)
        self.status.setText(tr("{n} paquetes gráficos encontrados.", n=len(packs)) if packs else
                            tr("No hay paquetes gráficos. Usa «Descargar paquetes gráficos»."))

    def apply_filter(self, text: str):
        t = text.lower().strip()
        for i in range(self.list.count()):
            it = self.list.item(i)
            it.setHidden(bool(t) and t not in it.data(Qt.UserRole + 1))

    def toggled(self, it: QListWidgetItem):
        cemu_packs.set_enabled(self.cfg.data_dir("cemu"), it.data(Qt.UserRole), it.checkState() == Qt.Checked)

    def download(self):
        try:
            tag = cemu_packs.download_latest(self.cfg.data_dir("cemu"), self.status.setText)
        except Exception as e:  # red, JSON, ZIP…
            QMessageBox.critical(self, "EmuCore", tr("No se pudo descargar: {err}", err=e))
            return
        self.reload()
        self.status.setText(tr("Paquetes gráficos actualizados ({tag}).", tag=tag))


# --------------------------------------------------------------------------- ajustes por emulador
class KeyButton(QPushButton):
    """Click, then press a key to bind it (Esc cancels, Delete clears)."""

    def __init__(self, kind: str):
        super().__init__("—")
        self.kind, self.value, self.listening = kind, 0 if kind == "qt" else "", False
        self.setMinimumWidth(110)
        self.clicked.connect(self._listen)

    def set_value(self, v):
        self.value = v
        self.setText(self._name(v))

    def _name(self, v) -> str:
        if self.kind == "qt":
            return QKeySequence(int(v)).toString() if v else "—"
        return str(v) or "—"

    def _listen(self):
        self.listening = True
        self.setText(tr("Pulsa una tecla…"))
        self.setFocus()

    def keyPressEvent(self, e):
        if not self.listening:
            return super().keyPressEvent(e)
        k = e.key()
        if k == Qt.Key_Escape:
            self.set_value(self.value)
        elif k in (Qt.Key_Delete, Qt.Key_Backspace):
            self.set_value(0 if self.kind == "qt" else "")
        elif k:
            self.set_value(k if self.kind == "qt" else self.dolphin_name(k))
        self.listening = False

    @staticmethod
    def dolphin_name(k: int) -> str:
        special = {Qt.Key_Control: "Control", Qt.Key_Backspace: "Back", Qt.Key_Return: "Return",
                   Qt.Key_Enter: "Return", Qt.Key_Escape: "Escape"}
        return special.get(k) or QKeySequence(k).toString()

    def focusOutEvent(self, e):
        if self.listening:
            self.listening = False
            self.set_value(self.value)
        super().focusOutEvent(e)


class ControlsEditor(QWidget):
    """Keyboard mapping in the emulator's own format."""

    def __init__(self, cfg: Config, emu_id: str):
        super().__init__()
        self.cfg, self.emu_id = cfg, emu_id
        lay = QVBoxLayout(self)
        h = QLabel(tr(settingsdb.NATIVE_HINT.get(emu_id, "")), wordWrap=True)
        h.setObjectName("hint")
        lay.addWidget(h)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        grid = QGridLayout(inner)
        grid.setSpacing(12)
        self.btns: dict[str, KeyButton] = {}
        dolphin = emu_id == "dolphin"
        slots = [(f"{t}:{s.id}", s) for t, s in controls.dolphin_slots()] if dolphin else [(s.id, s) for s in controls.slots_for(emu_id)]
        boxes: dict[str, QFormLayout] = {}
        for key, s in slots:
            if s.group not in boxes:
                box = QGroupBox(s.group)
                boxes[s.group] = QFormLayout(box)
                n = len(boxes) - 1
                grid.addWidget(box, n // 2, n % 2, Qt.AlignTop)
            b = KeyButton("dolphin" if dolphin else "qt")
            self.btns[key] = b
            boxes[s.group].addRow(s.label, b)
        grid.setRowStretch(grid.rowCount(), 1)
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        n = QLabel(tr("Teclado. Para mandos físicos usa la ventana de controles del emulador."), wordWrap=True)
        n.setObjectName("hint")
        lay.addWidget(n)
        self.load()

    def _base(self) -> Path:
        return controls.base_dir(self.emu_id, self.cfg.data_dir(self.emu_id), self.cfg.find_exe(self.emu_id))

    def load(self):
        vals = controls.load(self.emu_id, self._base())
        for k, b in self.btns.items():
            b.set_value(vals.get(k, 0 if b.kind == "qt" else ""))

    def apply(self):
        vals = {k: b.value for k, b in self.btns.items()}
        if any(vals.values()):
            controls.save(self.emu_id, self._base(), vals)


# El botón nativo da problemas en estos emuladores (Snes9x falla al abrirse así).
NO_NATIVE = {"nes", "snes9x"}


CATEGORY_NAMES = {
    "Core": "Emulación (CPU / núcleo)", "Interface": "Interfaz", "Display": "Pantalla", "DSP": "Audio (DSP)",
    "General": "General", "Analytics": "Analíticas", "NetPlay": "NetPlay", "Network": "Red", "Movie": "Grabación",
    "GBA": "Game Boy Advance", "Debug": "Depuración", "Settings": "Gráficos", "Enhancements": "Mejoras gráficas",
    "Hacks": "Hacks gráficos", "Hardware": "Hardware gráfico", "Stereoscopy": "Estereoscopía",
    "Achievements": "Logros", "AutoUpdate": "Actualizaciones", "Renderer": "Gráficos", "Audio": "Audio",
    "System": "Sistema", "Cpu": "CPU", "Graphic": "Gráficos", "Layout": "Disposición de pantallas",
    "Utility": "Texturas y utilidades", "UI": "Interfaz", "Controls": "Controles", "Screen": "Pantalla",
    "3D": "Renderizador 3D", "3D.GL": "Renderizador 3D (OpenGL)", "JIT": "JIT", "DS": "Nintendo DS",
    "Emu": "Emulación", "Display ": "Pantalla", "": "General",
}
CATEGORY_ORDER = ["Gráficos", "Mejoras gráficas", "Hacks gráficos", "Hardware gráfico", "Pantalla",
                  "Emulación (CPU / núcleo)", "CPU", "Sistema", "Audio", "Audio (DSP)", "General", "Interfaz"]


def humanize(key: str) -> str:
    t = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|[_/]+", " ", key).strip()
    return (t[:1].upper() + t[1:]) if t else key


class AdvancedTab(QWidget):
    """All settings of the emulator, grouped by category, written to its own config files."""

    def __init__(self, cfg: Config, emu_id: str, controls: bool = False):
        super().__init__()
        self.cfg, self.emu_id, self.controls = cfg, emu_id, controls
        self.rows: list[tuple[str, settingsdb.Opt, QWidget, str | None]] = []
        self.row_ui: list[tuple[QLabel, QWidget, str]] = []
        self.boxes: dict[str, tuple[QGroupBox, list[int]]] = {}
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Buscar ajuste…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.apply_filter)
        reload_b = QPushButton(tr("Recargar"))
        reload_b.clicked.connect(self.reload)
        self.native = QPushButton(tr("Abrir ventana de ajustes nativa"))
        self.native.clicked.connect(self.open_native)
        top.addWidget(self.search, 1)
        top.addWidget(reload_b)
        if emu_id not in NO_NATIVE:
            top.addWidget(self.native)
        lay.addLayout(top)
        body = QHBoxLayout()
        self.cats = QListWidget()
        self.cats.setObjectName("nav")
        self.cats.setFixedWidth(210)
        self.cats.currentRowChanged.connect(self.goto)
        body.addWidget(self.cats)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        body.addWidget(self.scroll, 1)
        lay.addLayout(body, 1)
        self.hint = QLabel("", wordWrap=True)
        self.hint.setObjectName("hint")
        lay.addWidget(self.hint)
        self.reload()

    def _cat(self, rel: str, o: settingsdb.Opt) -> str:
        base = CATEGORY_NAMES.get(o.section, humanize(o.section))
        if self.emu_id == "dolphin" and o.section in ("Settings", "General", "Interface", "Core", "Display"):
            pass
        return tr(base)

    def reload(self):
        self.rows.clear()
        self.row_ui.clear()
        self.boxes.clear()
        self.cats.blockSignals(True)
        self.cats.clear()
        rows = [r for r in settingsdb.load(self.emu_id, self.cfg.data_dir(self.emu_id))
                if settingsdb.is_input(r[0], r[1].section, r[1].key) == self.controls]
        groups: dict[str, list] = {}
        for rel, o, cur in rows:
            groups.setdefault(self._cat(rel, o), []).append((rel, o, cur))
        order = [tr(c) for c in CATEGORY_ORDER]
        names = sorted(groups, key=lambda n: (order.index(n) if n in order else 99, n))
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setSpacing(14)
        for name in names:
            box = QGroupBox(f"{name}  ({len(groups[name])})")
            form = QFormLayout(box)
            form.setVerticalSpacing(10)
            form.setLabelAlignment(Qt.AlignLeft)
            idxs = []
            for rel, o, cur in sorted(groups[name], key=lambda r: (0 if r[1].label else 1, (r[1].label or r[1].key).lower())):
                val = cur if cur is not None else o.default
                if o.kind == "bool":
                    w = QCheckBox()
                    w.setChecked(str(val).lower() in settingsdb.TRUE)
                elif o.kind == "choice":
                    w = QComboBox()
                    for v, lab in o.choices:
                        w.addItem(lab, v)
                    idx = w.findData(str(val))
                    if idx < 0:
                        w.addItem(str(val), str(val))
                        idx = w.count() - 1
                    w.setCurrentIndex(idx)
                else:
                    w = QLineEdit(str(val))
                label = QLabel(o.label or humanize(o.key))
                tip = f"{o.section}/{o.key}\n" + tr("Valor por defecto: {d}", d=o.default or "—")
                label.setToolTip(tip)
                w.setToolTip(tip)
                form.addRow(label, w)
                idxs.append(len(self.rows))
                self.rows.append((rel, o, w, cur))
                self.row_ui.append((label, w, f"{name} {o.section} {o.key} {o.label}".lower()))
            self.boxes[name] = (box, idxs)
            col.addWidget(box)
            self.cats.addItem(f"{name}")
        col.addStretch(1)
        self.scroll.setWidget(inner)
        self.cats.blockSignals(False)
        if self.cats.count():
            self.cats.setCurrentRow(0)
        self.hint.setText(tr("{n} ajustes. Los valores se escriben en los archivos de configuración del emulador al guardar.", n=len(rows))
                          + ("" if any(c is not None for *_, c in self.rows) else
                             "  " + tr("Aún no hay archivo de configuración: se creará al guardar (o abre el emulador una vez).")))

    def goto(self, i: int):
        if i < 0 or self.search.text():
            return
        name = list(self.boxes)[i]
        self.scroll.ensureWidgetVisible(self.boxes[name][0], 0, 10)
        self.scroll.verticalScrollBar().setValue(self.boxes[name][0].y() - 4)

    def apply_filter(self, text: str):
        t = text.lower().strip()
        for name, (box, idxs) in self.boxes.items():
            any_vis = False
            for i in idxs:
                label, w, hay = self.row_ui[i]
                vis = not t or t in hay
                label.setVisible(vis)
                w.setVisible(vis)
                any_vis |= vis
            box.setVisible(any_vis)

    def open_native(self):
        exe = self.cfg.find_exe(self.emu_id)
        if not exe:
            QMessageBox.warning(self, "EmuCore", tr("No encontrado — indica la ruta"))
            return
        import subprocess
        subprocess.Popen([str(exe)], cwd=str(exe.parent))

    @staticmethod
    def _value(w: QWidget) -> str:
        if isinstance(w, QCheckBox):
            return "true" if w.isChecked() else "false"
        if isinstance(w, QComboBox):
            return str(w.currentData())
        return w.text().strip()

    def apply(self):
        changes: dict[str, dict[tuple[str, str], str]] = {}
        for rel, o, w, cur in self.rows:
            v = self._value(w)
            if cur is None and v.lower() == o.default.lower():
                continue  # untouched default
            if isinstance(cur, str) and v.lower() == cur.lower():
                continue
            if o.kind == "bool" and o.default in ("0", "1"):
                v = "1" if v == "true" else "0"
            changes.setdefault(rel, {})[(o.section, o.key)] = v
        settingsdb.save(self.emu_id, self.cfg.data_dir(self.emu_id), changes)


class _SwitchSetupMixin:
    def refresh_switch_status(self):
        d = self.cfg.data_dir(self.emu_id)
        k = switch_setup.keys_status(d)
        self.keys_lbl.setText(tr("Keys instaladas: {k}", k=k) if k else tr("Keys: no instaladas"))
        n = switch_setup.firmware_status(d)
        self.fw_lbl.setText(tr("Firmware: {n} archivos instalados", n=n) if n else tr("Firmware: no instalado"))

    def add_keys(self):
        f, _ = QFileDialog.getOpenFileName(self, tr("Archivo de keys"), "", "Keys (*.keys);;" + tr("Todos los archivos") + " (*)")
        if f:
            done = switch_setup.install_keys(self.cfg.data_dir(self.emu_id), Path(f))
            QMessageBox.information(self, "EmuCore", tr("Instalado: {n}", n=", ".join(done) or "—"))
            self.refresh_switch_status()

    def add_firmware(self):
        box = QMessageBox(self)
        box.setText(tr("¿El firmware está en una carpeta o en un .zip?"))
        z = box.addButton(".zip", QMessageBox.AcceptRole)
        d = box.addButton(tr("Carpeta…"), QMessageBox.AcceptRole)
        box.addButton(tr("Cancelar"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is z:
            p, _ = QFileDialog.getOpenFileName(self, tr("Firmware"), "", "ZIP (*.zip)")
        elif box.clickedButton() is d:
            p = QFileDialog.getExistingDirectory(self, tr("Carpeta del firmware"))
        else:
            return
        if p:
            n = switch_setup.install_firmware(self.cfg.data_dir(self.emu_id), Path(p))
            QMessageBox.information(self, "EmuCore", tr("Archivos de firmware copiados: {n}", n=n))
            self.refresh_switch_status()


class EmulatorPage(_SwitchSetupMixin, QWidget):
    def __init__(self, cfg: Config, emu_id: str):
        super().__init__()
        self.cfg, self.emu_id = cfg, emu_id
        emu = EMULATORS[emu_id]
        tabs = QTabWidget()
        general = QWidget()
        form = QFormLayout(general)
        form.setVerticalSpacing(14)
        form.setContentsMargins(18, 18, 18, 18)
        self.exe = QLineEdit(cfg.exe_override(emu_id))
        found = cfg.find_exe(emu_id)
        self.exe.setPlaceholderText(str(found) if found else tr("No encontrado — indica la ruta"))
        browse = QPushButton("…")
        browse.clicked.connect(self.browse)
        r = QHBoxLayout()
        r.addWidget(self.exe, 1)
        r.addWidget(browse)
        form.addRow(tr("Ejecutable:"), r)
        self.widgets: dict[str, QWidget] = {}
        for s in emu.settings:
            if s.kind == "bool":
                w = QCheckBox()
                w.setChecked(bool(cfg.get(emu_id, s.key)))
            elif s.kind == "choice":
                w = QComboBox()
                w.addItems(s.choices)
                w.setCurrentText(str(cfg.get(emu_id, s.key)))
            else:
                w = QLineEdit(str(cfg.get(emu_id, s.key) or ""))
            self.widgets[s.key] = w
            form.addRow(tr(s.label) + ":", w)
        if emu.notes:
            n = QLabel(tr(emu.notes), wordWrap=True)
            n.setObjectName("hint")
            form.addRow(n)
        open_btn = QPushButton(tr("Abrir carpeta de datos"))
        open_btn.clicked.connect(lambda: open_folder(cfg.data_dir(emu_id)))
        form.addRow(open_btn)
        if emu_id in ("eden", "yuzu"):
            box = QGroupBox(tr("Keys y firmware"))
            bl = QVBoxLayout(box)
            self.keys_lbl, self.fw_lbl = QLabel(), QLabel()
            kb = QPushButton(tr("Agregar keys (prod.keys / title.keys)…"))
            fb = QPushButton(tr("Instalar firmware (carpeta o .zip)…"))
            kb.clicked.connect(self.add_keys)
            fb.clicked.connect(self.add_firmware)
            for w in (kb, self.keys_lbl, fb, self.fw_lbl):
                bl.addWidget(w)
            form.addRow(box)
            self.refresh_switch_status()
        tabs.addTab(general, tr("General"))
        self.ctl = None
        self.adv = AdvancedTab(cfg, emu_id) if settingsdb.files_for(emu_id, cfg.data_dir(emu_id)) else None
        if self.adv:
            tabs.addTab(self.adv, tr("Todos los ajustes"))
            self.ctl = (ControlsEditor(cfg, emu_id) if emu_id in controls.SUPPORTED
                        else AdvancedTab(cfg, emu_id, controls=True))
            tabs.addTab(self.ctl, tr("Controles"))
        if emu.graphic_packs:
            tabs.addTab(GraphicPacksTab(cfg), tr("Paquetes gráficos"))
        if emu.mods:
            tabs.addTab(ModsTab(cfg, emu_id), tr("Mods y texturas"))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(tabs)

    def browse(self):
        p, _ = QFileDialog.getOpenFileName(self, tr("Ejecutable del emulador"))
        if p:
            self.exe.setText(p)

    def apply(self):
        if self.adv:
            self.adv.apply()
        if self.ctl:
            self.ctl.apply()
        self.cfg.set_exe(self.emu_id, self.exe.text().strip())
        for key, w in self.widgets.items():
            if isinstance(w, QCheckBox):
                v = w.isChecked()
            elif isinstance(w, QComboBox):
                v = w.currentText()
            else:
                v = w.text().strip()
            self.cfg.set(self.emu_id, key, v)


class AddonsDialog(QDialog):
    """Properties of a Switch game: enable/disable its updates and DLC."""

    def __init__(self, base_id: str, title: str, parent=None):
        super().__init__(parent)
        self.base_id = base_id
        self.setWindowTitle(tr("Propiedades — {title}", title=title))
        self.resize(560, 380)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"{title}  [{base_id}]"))
        self.list = QListWidget()
        for e in addons.entries(base_id):
            kind = tr("Update") if e["kind"] == "update" else tr("DLC")
            it = QListWidgetItem(f"[{kind}] {e['name']}  ({e['tid']})")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if e.get("enabled", True) else Qt.Unchecked)
            it.setData(Qt.UserRole, e)
            it.setToolTip(e["path"])
            self.list.addItem(it)
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        rm = QPushButton(tr("Quitar de la lista"))
        rm.clicked.connect(lambda: [self.list.takeItem(self.list.row(i)) for i in self.list.selectedItems()])
        ok = QPushButton(tr("Guardar"))
        ok.setObjectName("primary")
        ok.clicked.connect(self.accept)
        row.addWidget(rm)
        row.addStretch(1)
        row.addWidget(ok)
        lay.addLayout(row)

    def accept(self):
        out = []
        for i in range(self.list.count()):
            it = self.list.item(i)
            e = dict(it.data(Qt.UserRole))
            e["enabled"] = it.checkState() == Qt.Checked
            out.append(e)
        addons.set_entries(self.base_id, out)
        super().accept()


class SettingsDialog(QDialog):
    def __init__(self, cfg: Config, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle(tr("Configuración — EmuCore"))
        self.resize(1080, 720)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(14)
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setFixedWidth(240)
        self.stack = QTabWidget()
        self.stack.tabBar().hide()
        lay.addWidget(self.nav)
        right = QVBoxLayout()
        self.title = QLabel("")
        self.title.setObjectName("title")
        right.addWidget(self.title)
        right.addWidget(self.stack, 1)
        btns = QHBoxLayout()
        btns.addStretch(1)
        ok = QPushButton(tr("Guardar"))
        ok.setObjectName("primary")
        cancel = QPushButton(tr("Cancelar"))
        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        right.addLayout(btns)
        lay.addLayout(right, 1)

        self.add_page(tr("General"), self._general())
        self.pages: list[EmulatorPage] = []
        for emu_id, emu in EMULATORS.items():
            p = EmulatorPage(cfg, emu_id)
            self.pages.append(p)
            self.add_page(emu.name, p)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.currentRowChanged.connect(lambda i: self.title.setText(self.nav.item(i).text() if i >= 0 else ""))
        self.nav.setCurrentRow(0)

    def add_page(self, title: str, w: QWidget):
        self.nav.addItem(title)
        self.stack.addTab(w, title)

    def _general(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel(tr("Carpetas de juegos")))
        self.dirs = QListWidget()
        self.dirs.addItems(self.cfg.rom_dirs)
        lay.addWidget(self.dirs, 1)
        row = QHBoxLayout()
        add = QPushButton(tr("Añadir carpeta…"))
        rem = QPushButton(tr("Quitar"))
        add.clicked.connect(self._add_dir)
        rem.clicked.connect(lambda: [self.dirs.takeItem(self.dirs.row(i)) for i in self.dirs.selectedItems()])
        row.addWidget(add)
        row.addWidget(rem)
        row.addStretch(1)
        lay.addLayout(row)
        self.recursive = QCheckBox(tr("Buscar también dentro de las subcarpetas"))
        self.recursive.setChecked(self.cfg.scan_subfolders)
        lay.addWidget(self.recursive)
        form = QFormLayout()
        self.lang = QComboBox()
        for code, name in LANGUAGES.items():
            self.lang.addItem(name, code)
        self.lang.setCurrentIndex(list(LANGUAGES).index(self.cfg.language))
        form.addRow(tr("Idioma (se aplica al reiniciar)") + ":", self.lang)
        self.sys_boxes: dict[str, QComboBox] = {}
        for sid, s in SYSTEMS.items():
            if len(s.emulators) > 1:
                cb = QComboBox()
                for eid in s.emulators:
                    cb.addItem(EMULATORS[eid].name, eid)
                cb.setCurrentIndex(s.emulators.index(self.cfg.emulator_for(sid)))
                self.sys_boxes[sid] = cb
                form.addRow(tr("Emulador para {system}:", system=s.name), cb)
        lay.addLayout(form)
        return w

    def _add_dir(self):
        d = QFileDialog.getExistingDirectory(self, tr("Carpeta de juegos"))
        if d:
            self.dirs.addItem(d)

    def accept(self):
        self.cfg.data["rom_dirs"] = [self.dirs.item(i).text() for i in range(self.dirs.count())]
        self.cfg.data["scan_subfolders"] = self.recursive.isChecked()
        self.cfg.data["language"] = self.lang.currentData()
        for sid, cb in self.sys_boxes.items():
            self.cfg.set_emulator_for(sid, cb.currentData())
        for p in self.pages:
            p.apply()
        self.cfg.save()
        super().accept()


# --------------------------------------------------------------------------- ventana principal

SYSTEM_COLORS = {"nes": "#c0392b", "snes": "#6c5ce7", "n64": "#27ae60", "gc": "#8e44ad", "wii": "#00b4ff",
                 "nds": "#7f8c8d", "3ds": "#e67e22", "wiiu": "#2980b9", "switch": "#e60012"}
ICON = QSize(150, 150)


def placeholder(game: Game) -> QPixmap:
    pm = QPixmap(ICON)
    pm.fill(QColor(SYSTEM_COLORS.get(game.system_id, "#2b3cff")))
    p = QPainter(pm)
    p.setPen(QColor("white"))
    f = QFont()
    f.setBold(True)
    f.setPointSize(26)
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignCenter, (game.title[:2] or "?").upper())
    p.end()
    return pm


def cover_icon(game: Game) -> QIcon:
    if game.cover:
        pm = QPixmap(str(game.cover))
        if not pm.isNull():
            canvas = QPixmap(ICON)
            canvas.fill(QColor("#12121f"))
            scaled = pm.scaled(ICON, Qt.KeepAspectRatio, Qt.FastTransformation if pm.width() <= 64 else Qt.SmoothTransformation)
            p = QPainter(canvas)
            p.drawPixmap((ICON.width() - scaled.width()) // 2, (ICON.height() - scaled.height()) // 2, scaled)
            p.end()
            return QIcon(canvas)
    return QIcon(placeholder(game))


class EnrichWorker(QThread):
    """Lee nombres/IDs y descarga carátulas en segundo plano sin congelar la interfaz."""
    updated = Signal(object)
    progress = Signal(int, int)

    def __init__(self, games: list[Game]):
        super().__init__()
        self.games = games
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        en = Enricher()
        if any(g.system_id == "switch" for g in self.games):
            en.switch.ensure()
        total = len(self.games)
        for i, g in enumerate(self.games):
            if self._stop:
                break
            try:
                en.enrich(g)
            except Exception:  # un archivo corrupto no debe detener el resto
                pass
            self.updated.emit(g)
            self.progress.emit(i + 1, total)
        en.save()


class MainWindow(QMainWindow):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.games: list[Game] = []
        self.procs = []
        self.setWindowTitle("EmuCore")
        self.setWindowIcon(QIcon(str(ASSETS / "icon.png")))
        self.resize(1100, 680)

        root = QWidget()
        self.setCentralWidget(root)
        lay = QHBoxLayout(root)
        side = QVBoxLayout()
        logo = QLabel()
        logo.setPixmap(QIcon(str(ASSETS / "icon.png")).pixmap(190, 190))
        logo.setAlignment(Qt.AlignCenter)
        side.addWidget(logo)
        self.systems = QListWidget()
        self.systems.setFixedWidth(210)
        self.systems.addItem(tr("Todos los sistemas"))
        for s in SYSTEMS.values():
            self.systems.addItem(s.name)
        self.system_ids = [None] + list(SYSTEMS)
        side.addWidget(self.systems, 1)
        lay.addLayout(side)

        main = QVBoxLayout()
        bar = QHBoxLayout()
        self.search = QLineEdit(placeholderText=tr("Buscar juego…"))
        open_btn = QPushButton(tr("Abrir juego…"))
        open_btn.clicked.connect(self.open_game)
        rescan = QPushButton(tr("Actualizar biblioteca"))
        sett = QPushButton(tr("Configuración"))
        play = QPushButton(tr("Jugar"))
        play.setObjectName("primary")
        rescan.clicked.connect(self.rescan)
        sett.clicked.connect(self.open_settings)
        play.clicked.connect(self.play_selected)
        for w in (self.search, open_btn, rescan, sett, play):
            bar.addWidget(w, 1 if w is self.search else 0)
        main.addLayout(bar)
        self.grid = QListWidget()
        self.grid.setContextMenuPolicy(Qt.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self.game_menu)
        self.grid.setViewMode(QListWidget.IconMode)
        self.grid.setIconSize(ICON)
        self.grid.setGridSize(QSize(ICON.width() + 30, ICON.height() + 64))
        self.grid.setResizeMode(QListWidget.Adjust)
        self.grid.setMovement(QListWidget.Static)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(6)
        self.grid.setUniformItemSizes(True)
        self.grid.itemDoubleClicked.connect(self.play_selected)
        main.addWidget(self.grid, 1)
        self.status = QLabel()
        self.status.setObjectName("hint")
        main.addWidget(self.status)
        lay.addLayout(main, 1)

        self.systems.currentRowChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        self.systems.setCurrentRow(0)
        self.rescan()

    def rescan(self):
        if getattr(self, "worker", None) and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(3000)
        self.games = scan(self.cfg.rom_dirs, self.cfg.scan_subfolders)
        self.refresh()
        if self.games:
            self.worker = EnrichWorker(self.games)
            self.worker.updated.connect(self.on_game_updated)
            self.worker.progress.connect(self.on_progress)
            self.worker.finished.connect(lambda: self.refresh(keep=True))
            self.worker.start()

    def on_progress(self, done: int, total: int):
        self.status.setText(tr("Leyendo juegos… {done}/{total}", done=done, total=total))

    def on_game_updated(self, g: Game):
        it = self.items.get(g.path)
        if it is not None:
            it.setText(g.title)
            it.setIcon(cover_icon(g))
            it.setToolTip(f"{g.title}\n{g.path}")

    def refresh(self, *_, keep: bool = False):
        sid = self.system_ids[max(self.systems.currentRow(), 0)]
        q = self.search.text().lower().strip()
        shown = [g for g in self.games if (sid is None or g.system_id == sid) and q in g.title.lower()]
        self.grid.clear()
        self.items = {}
        for g in shown:
            emu = EMULATORS[self.cfg.emulator_for(g.system_id)]
            it = QListWidgetItem(cover_icon(g), g.title)
            it.setData(Qt.UserRole, g)
            it.setToolTip(f"{g.title}\n{SYSTEMS[g.system_id].name} · {emu.name}\n{g.path}")
            it.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            self.grid.addItem(it)
            self.items[g.path] = it
        if not self.cfg.rom_dirs:
            self.status.setText(tr("Añade tus carpetas de juegos en Configuración > General."))
        else:
            self.status.setText(tr("{n} de {total} juegos", n=len(shown), total=len(self.games)))

    def open_settings(self):
        SettingsDialog(self.cfg, self).exec()
        self.rescan()

    def open_game(self):
        exts = " ".join(f"*{e}" for sysd in SYSTEMS.values() for e in sysd.exts)
        filters = [tr("Todos los juegos compatibles") + f" ({exts})"]
        filters += [f"{sysd.name} ({' '.join('*' + e for e in sysd.exts)})" for sysd in SYSTEMS.values()]
        path, _ = QFileDialog.getOpenFileName(self, tr("Abrir juego…"), "", ";;".join(filters))
        if not path:
            return
        g = game_for_file(path)
        if g is None:
            QMessageBox.warning(self, "EmuCore", tr("Formato de archivo no compatible: {name}", name=Path(path).name))
            return
        self.start(g)

    def play_selected(self, *_):
        it = self.grid.currentItem()
        if it is not None:
            self.start(it.data(Qt.UserRole))

    def game_menu(self, pos):
        it = self.grid.itemAt(pos)
        if it is None:
            return
        g: Game = it.data(Qt.UserRole)
        from .catalog import SYSTEMS as _S  # noqa: F401
        m = QMenu(self)
        m.addAction(tr("Jugar"), lambda: self.start(g))
        if g.system_id == "switch" and g.game_id:
            from .metadata import switch_base_id
            base = switch_base_id(g.game_id)[0]
            m.addSeparator()
            m.addAction(tr("Agregar update o DLC…"), lambda: self.add_addons(g, base))
            m.addAction(tr("Propiedades (updates y DLC)…"), lambda: AddonsDialog(base, g.title, self).exec())
        m.exec(self.grid.viewport().mapToGlobal(pos))

    def add_addons(self, g: Game, base: str):
        box = QMessageBox(self)
        box.setWindowTitle("EmuCore")
        box.setText(tr("¿Qué quieres agregar a {title}?", title=g.title))
        f = box.addButton(tr("Archivo…"), QMessageBox.AcceptRole)
        d = box.addButton(tr("Carpeta…"), QMessageBox.AcceptRole)
        box.addButton(tr("Cancelar"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is f:
            p, _ = QFileDialog.getOpenFileName(self, tr("Update o DLC"), "", "Switch (*.nsp *.xci)")
        elif box.clickedButton() is d:
            p = QFileDialog.getExistingDirectory(self, tr("Carpeta con updates/DLC"))
        else:
            return
        if not p:
            return
        n, skipped = addons.add(base, Path(p))
        msg = tr("Agregados: {n}", n=n)
        if skipped:
            msg += "\n" + tr("No corresponden a este juego o no se pudieron leer:") + "\n" + "\n".join(skipped[:15])
        QMessageBox.information(self, "EmuCore", msg)

    def start(self, g: Game):
        try:
            self.procs.append(launch(self.cfg, self.cfg.emulator_for(g.system_id), g.path, g.game_id))
            self.status.setText(tr("Iniciando {title}…", title=g.title))
        except LaunchError as e:
            QMessageBox.warning(self, "EmuCore", str(e))

    def closeEvent(self, e):
        w = getattr(self, "worker", None)
        if w and w.isRunning():
            w.stop()
            w.wait(3000)
        super().closeEvent(e)
