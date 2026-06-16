"""
app.py

Entry point of the desktop application.

Run from sign_language_app/:
    python src/app.py
"""

import os
import sys
from pathlib import Path

# Allow importing top-level modules (config, backend, ui...) regardless of where
# the script is run from.
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QMessageBox

from backend import Signary
from ui import theme
from ui.main_window import MainWindow

DEFAULT_USER = "Lucas Kovač"


def _light_palette() -> QPalette:
    """Force a light palette so the app looks the same even when Windows is in dark mode."""
    p = QPalette()
    p.setColor(QPalette.Window, QColor(theme.BG))
    p.setColor(QPalette.Base, QColor(theme.SURFACE))
    p.setColor(QPalette.AlternateBase, QColor(theme.SURFACE_ALT))
    p.setColor(QPalette.Text, QColor(theme.TEXT))
    p.setColor(QPalette.WindowText, QColor(theme.TEXT))
    p.setColor(QPalette.Button, QColor(theme.SURFACE))
    p.setColor(QPalette.ButtonText, QColor(theme.TEXT))
    p.setColor(QPalette.ToolTipBase, QColor(theme.SURFACE))
    p.setColor(QPalette.ToolTipText, QColor(theme.TEXT))
    p.setColor(QPalette.Highlight, QColor(theme.PRIMARY))
    p.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    return p


def main() -> int:
    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("Signary")
    app.setStyle("Fusion")
    app.setPalette(_light_palette())
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(theme.build_qss())

    user = os.environ.get("SIGNARY_USER", DEFAULT_USER)

    try:
        backend = Signary(user_name=user)
    except FileNotFoundError as exc:
        QMessageBox.critical(
            None, "Signary — missing model",
            f"{exc}\n\nTrain the model first, then reopen the app.",
        )
        return 1

    window = MainWindow(backend)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
