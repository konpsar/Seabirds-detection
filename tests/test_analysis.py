"""Analysis tests independent of Qt and TensorFlow."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from seabird.analysis.exports import export_table
from seabird.analysis.files import discover
from seabird.analysis.results import result_rows
from seabird.analysis.settings import CLASSES


class AnalysisTest(unittest.TestCase):
    def test_discovery_skips_output_and_optional_timestamps(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            recording = root / "nest" / "call.WAV"
            generated = root / "Seabird_20261213_131600_004000" / "clip.wav"
            timed = root / "call_01h02m03s.wav"
            for path in (recording, generated, timed):
                path.parent.mkdir(exist_ok=True)
                path.touch()
            self.assertEqual(discover(root), [str(timed)])
            self.assertEqual(
                discover(root, recursive=True, exclude=True), [str(recording)]
            )

    def test_duration_keeps_matching_filenames_separate(self):
        rows = pd.DataFrame(
            [
                ("Scopoli", "a", "call.wav", 0, 1),
                ("Scopoli", "a", "call.wav", 3, 5),
                ("Scopoli", "b", "call.wav", 2, 6),
                ("Yelkouan", "b", "other.wav", 3, 4),
            ],
            columns=["class", "wavPath", "wavFile", "start", "stop"],
        )
        totals = result_rows(rows, CLASSES, True, "CALL.")
        self.assertEqual(
            dict(zip(totals.wavPath, totals.TotDuration)), {"a": 3, "b": 4}
        )

    def test_export_preserves_existing_file(self):
        with TemporaryDirectory() as directory:
            first = export_table(pd.DataFrame({"start": [1]}), directory, "txt")
            second = export_table(pd.DataFrame({"start": [2]}), directory, "txt")
            self.assertNotEqual(first, second)
            self.assertEqual(pd.read_csv(first).at[0, "start"], 1)
