import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from emucore.catalog import EMULATORS
from emucore.config import Config
from emucore.ui import STYLE, MainWindow, SettingsDialog


def test_ui_builds(tmp_path, monkeypatch):
    from emucore import online
    monkeypatch.setattr(online, "fetch", lambda *a, **k: None)   # sin red en pruebas
    monkeypatch.setenv("EMUCORE_HOME", str(tmp_path))
    (tmp_path / "roms").mkdir()
    (tmp_path / "roms" / "Mario.sfc").write_text("")
    cfg = Config(tmp_path / "c.json")
    cfg.rom_dirs.append(str(tmp_path / "roms"))
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(STYLE)
    w = MainWindow(cfg)
    assert w.grid.count() == 1
    dlg = SettingsDialog(cfg, w)
    assert dlg.nav.count() == 1 + len(EMULATORS)
    dlg.accept()
    assert cfg.path.exists()
