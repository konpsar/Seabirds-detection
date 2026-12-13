import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pandas as pd
import soundfile as sf
from PySide6 import QtCore as C, QtWidgets as W
from seabird.ui.window import MainWindow
from seabird.analysis.files import discover


class DesktopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def test_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prefs = C.QSettings(str(root / "settings.ini"), C.QSettings.IniFormat)
            with patch("seabird.ui.window.C.QSettings", return_value=prefs):
                w = MainWindow()
            w.show()
            w.expand()
            w.dark.setChecked(True)
            w.run_output = root
            name = "colony.WAV"
            sf.write(root / name, np.sin(np.arange(48000) * 0.3), 24000)
            w.files = discover(root)
            self.assertEqual(len(w.files), 1)
            rows = pd.DataFrame(
                [
                    [0.0, 1.0, "Scopoli", directory, name],
                    [0.5, 2.0, "Yelkouan", directory, name],
                ],
                columns=["start", "stop", "class", "wavPath", "wavFile"],
            )
            w.on_success(rows)
            self.app.processEvents()
            self.assertTrue(w.preview.play.isEnabled())
            self.assertTrue(w.preview.wave.listDataItems())
            w.checkBox_sc.setChecked(False)
            self.assertEqual(list(w.df["class"]), ["Yelkouan"])
            w.change_view()
            self.assertEqual(w.df.TotDuration.sum(), 2.5)
            w.change_view()
            with patch.object(W.QMessageBox, "information"):
                w.export("txt")
                w.export("xlsx")
            self.assertEqual(len(pd.read_excel(root / "Detections_table.xlsx")), 1)
            self.assertTrue((root / "Detections_table.txt").exists())
            w.search.setText("unmatched")
            self.assertTrue(w.df.empty)
            w.on_success(rows.iloc[:0])
            self.assertFalse(w.btn_txt.isEnabled())
            w.close()
