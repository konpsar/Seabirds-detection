"""Application entry point shared by main.py and the seabird command."""

import multiprocessing
import sys
from pathlib import Path


def main():
    multiprocessing.freeze_support()
    from PySide6.QtWidgets import QApplication
    from .ui.window import MainWindow

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    app.setWindowIcon(window.windowIcon())
    window.show()
    return app.exec()
