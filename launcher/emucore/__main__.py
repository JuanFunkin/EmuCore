import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .config import Config
from .ui import ASSETS, STYLE, MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("EmuCore")
    app.setWindowIcon(QIcon(str(ASSETS / "icon.png")))
    app.setStyleSheet(STYLE)
    win = MainWindow(Config())
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
