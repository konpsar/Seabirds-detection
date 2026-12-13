"""Pure table transformations used by the desktop and exports."""

from .settings import CLASSES


def result_rows(data, selected, duration_mode, query):
    """Sum durations across species filters, or filter individual detections."""
    if duration_mode and not data.empty:
        data = (
            data.assign(TotDuration=data["stop"] - data["start"])
            .groupby(["class", "wavFile", "wavPath"], as_index=False)["TotDuration"]
            .sum()
            .round(3)
        )
    elif len(selected) != len(CLASSES):
        data = data.loc[data["class"].isin(selected)]
    return data.loc[
        data.wavFile.astype(str).str.contains(query, case=False, regex=False)
    ]
