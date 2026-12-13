"""Recording discovery and collision-free output names."""

import re
from pathlib import Path


def discover(source, recursive=False, exclude=False):
    if not source or not Path(source).is_dir():
        return []
    root = Path(source)
    paths = root.rglob("*") if recursive else root.iterdir()
    return sorted(
        str(p)
        for p in paths
        if p.is_file()
        and not any(
            re.fullmatch(r"Seabird_\d{8}_\d{6}_\d{6}", part)
            for part in p.relative_to(root).parts[:-1]
        )
        and p.suffix.lower() == ".wav"
        and not (exclude and re.search(r"\d{2}h\d{2}m\d{2}s", p.name))
    )


def unique_path(folder, name):
    path = Path(folder) / name
    candidate, i = path, 1
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}_{i}{path.suffix}")
        i += 1
    return candidate
