"""Interfaz Qt de EmuCore."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
    QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import cemu_packs, mods
from .catalog import EMULATORS, SYSTEMS
from .config import Config, app_root
from .i18n import LANGUAGES, tr
from .launch import LaunchError, build_command, launch
from .library import Game, scan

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
class EmulatorPage(QWidget):
    def __init__(self, cfg: Config, emu_id: str):
        super().__init__()
        self.cfg, self.emu_id = cfg, emu_id
        emu = EMULATORS[emu_id]
        tabs = QTabWidget()
        general = QWidget()
        form = QFormLayout(general)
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
        tabs.addTab(general, tr("General"))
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
        self.cfg.set_exe(self.emu_id, self.exe.text().strip())
        for key, w in self.widgets.items():
            if isinstance(w, QCheckBox):
                v = w.isChecked()
            elif isinstance(w, QComboBox):
                v = w.currentText()
            else:
                v = w.text().strip()
            self.cfg.set(self.emu_id, key, v)


class SettingsDialog(QDialog):
    def __init__(self, cfg: Config, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle(tr("Configuración — EmuCore"))
        self.resize(860, 560)
        lay = QHBoxLayout(self)
        self.nav = QListWidget()
        self.nav.setFixedWidth(210)
        self.stack = QTabWidget()
        self.stack.tabBar().hide()
        lay.addWidget(self.nav)
        right = QVBoxLayout()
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
        self.cfg.data["language"] = self.lang.currentData()
        for sid, cb in self.sys_boxes.items():
            self.cfg.set_emulator_for(sid, cb.currentData())
        for p in self.pages:
            p.apply()
        self.cfg.save()
        super().accept()


# --------------------------------------------------------------------------- ventana principal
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
        rescan = QPushButton(tr("Actualizar biblioteca"))
        sett = QPushButton(tr("Configuración"))
        play = QPushButton(tr("Jugar"))
        play.setObjectName("primary")
        rescan.clicked.connect(self.rescan)
        sett.clicked.connect(self.open_settings)
        play.clicked.connect(self.play_selected)
        for w in (self.search, rescan, sett, play):
            bar.addWidget(w, 1 if w is self.search else 0)
        main.addLayout(bar)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([tr("Juego"), tr("Sistema"), tr("Emulador")])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 480)
        self.table.setColumnWidth(1, 160)
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.doubleClicked.connect(self.play_selected)
        main.addWidget(self.table, 1)
        self.status = QLabel()
        self.status.setObjectName("hint")
        main.addWidget(self.status)
        lay.addLayout(main, 1)

        self.systems.currentRowChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        self.systems.setCurrentRow(0)
        self.rescan()

    def rescan(self):
        self.games = scan(self.cfg.rom_dirs)
        self.refresh()

    def refresh(self, *_):
        sid = self.system_ids[max(self.systems.currentRow(), 0)]
        q = self.search.text().lower().strip()
        shown = [g for g in self.games if (sid is None or g.system_id == sid) and q in g.title.lower()]
        self.table.setRowCount(len(shown))
        for r, g in enumerate(shown):
            emu = EMULATORS[self.cfg.emulator_for(g.system_id)]
            for c, text in enumerate((g.title, SYSTEMS[g.system_id].name, emu.name)):
                it = QTableWidgetItem(text)
                if c == 0:
                    it.setData(Qt.UserRole, g)
                self.table.setItem(r, c, it)
        if not self.cfg.rom_dirs:
            self.status.setText(tr("Añade tus carpetas de juegos en Configuración > General."))
        else:
            self.status.setText(tr("{n} de {total} juegos", n=len(shown), total=len(self.games)))

    def open_settings(self):
        SettingsDialog(self.cfg, self).exec()
        self.rescan()

    def play_selected(self, *_):
        row = self.table.currentRow()
        if row < 0:
            return
        g: Game = self.table.item(row, 0).data(Qt.UserRole)
        try:
            self.procs.append(launch(self.cfg, self.cfg.emulator_for(g.system_id), g.path))
            self.status.setText(tr("Iniciando {title}…", title=g.title))
        except LaunchError as e:
            QMessageBox.warning(self, "EmuCore", str(e))
