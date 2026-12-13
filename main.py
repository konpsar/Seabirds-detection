import sys
import multiprocessing
from pathlib import Path

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from PySide6 import QtWidgets
    from ui import MyWin

    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MyWin(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    window.show()
    sys.exit(app.exec())
