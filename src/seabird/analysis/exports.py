"""Analysis reports and detection table exports."""

from datetime import datetime
import pandas as pd

from .files import unique_path
from .settings import CLASSES


def write_report(s, data, started, workers):
    ended = datetime.now()
    report = [
        f"Analysis started: {started}",
        f"Analysis ended: {ended}",
        f"Directory analyzed: {s.source}",
        f"Subfolders included: {s.recursive}",
        f"Probability threshold: {s.threshold}",
        f"CPUs used: {workers}",
        f"Extract WAV: {s.extract_wavs}",
        f"Extract TextGrid: {s.extract_tgs}",
        "",
        "Stats:",
    ]
    report.extend(
        f"{name}: {int((data['class'] == name).sum())}"
        for name in (*CLASSES, "Overlap")
    )
    report.extend(["", f"List of wav files processed ({len(s.files)}):", *s.files])
    unique_path(s.output, f"Analysis_report_{ended:%d%m%y_%H%M%S}.txt").write_text(
        "\n".join(report), encoding="utf-8"
    )


def export_table(data, folder, ext):
    path = unique_path(folder, f"Detections_table.{ext}")
    if ext == "xlsx":
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            data.to_excel(writer, index=False)
            for row in writer.sheets["Sheet1"].iter_rows(min_row=2):
                for cell in row:
                    if cell.data_type == "f":
                        cell.data_type = "s"
    else:
        data.to_csv(path, index=False, sep="\t")
    return path
