"""Run the analysis outside the Qt event loop."""

from PySide6 import QtCore as C
from ..analysis.pipeline import analyze


class Worker(C.QObject):
    progress = C.Signal(int, int)
    success = C.Signal(object)
    failure = C.Signal(str)
    finished = C.Signal()

    def __init__(self, settings):
        super().__init__()
        self.settings = settings

    @C.Slot()
    def run(self):
        try:
            self.success.emit(analyze(self.settings, self.progress.emit))
        except Exception as exc:
            import traceback

            traceback.print_exc()
            self.failure.emit(str(exc))
        finally:
            self.finished.emit()
