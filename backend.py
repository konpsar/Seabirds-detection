"""Detector adapter: no Qt dependencies."""

from dataclasses import dataclass, replace
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from datetime import datetime
import multiprocessing as mp
import re
import sys
import pandas as pd

CLASSES = ("Scopoli", "Yelkouan")


@dataclass(frozen=True)
class Settings:
    source: Path
    output: Path
    files: tuple
    recursive: bool
    extract_wavs: bool
    extract_tgs: bool
    threshold: float
    cpus: int
    root: Path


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


def analyze_recording(settings, filename):
    # Call the original predictor directly. Its CSV wrapper builds Windows-only paths.
    sys.path.insert(0, str(settings.root / "src"))
    from lib import params, load_wav_part, produce_textgrid_file
    from detect_from_wavfile_multilabel_Yamnet import (
        detect_from_wavfile_multilabel_Yamnet,
    )
    import soundfile as sf

    source = Path(filename)
    model = settings.root / "model" / "model2run.hdf5"
    config = dict(params, probThreshold=settings.threshold)
    if sf.info(filename).duration < config["durationInSeconds"]:
        raise ValueError(
            f"{source.name} is shorter than one detection window (0.96 s)."
        )
    detections = detect_from_wavfile_multilabel_Yamnet(str(model), config, filename)
    relative = source.parent.relative_to(settings.source)
    rows = []
    for species in (*CLASSES, "Overlap"):
        for index, (start, stop) in enumerate(detections.get(species.lower(), [])):
            rows.append((start, stop, species, str(source.parent), source.name))
            if settings.extract_wavs:
                folder = settings.output / species / relative
                folder.mkdir(parents=True, exist_ok=True)
                samples, rate, _ = load_wav_part(filename, start, stop)
                h, rest = divmod(int(start), 3600)
                m, sec = divmod(rest, 60)
                name = f"{source.stem}_{h:02d}h{m:02d}m{sec:02d}s_{index + 1}.wav"
                sf.write(unique_path(folder, name), samples.T, rate)
    if settings.extract_tgs:
        folder = settings.output / relative
        folder.mkdir(parents=True, exist_ok=True)
        path = unique_path(folder, source.stem + ".textgrid")
        produce_textgrid_file(
            detections, path.stem, {"pathToSaveTextgrids": str(folder)}
        )
    return rows


def analyze(s, progress):
    for path in (s.root / "src/lib.py", s.root / "model/model2run.hdf5"):
        if not path.is_file():
            raise FileNotFoundError(f"Missing detector file: {path}")
    s.output.mkdir(parents=True, exist_ok=True)
    started = datetime.now()
    rows = []
    workers = min(s.cpus, len(s.files))
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=mp.get_context("spawn")
    ) as pool:
        options = replace(s, files=())
        jobs = [pool.submit(analyze_recording, options, path) for path in s.files]
        for done, job in enumerate(as_completed(jobs), 1):
            job.result()
            progress(done, len(jobs))
        for job in jobs:
            rows.extend(job.result())
    data = pd.DataFrame(
        rows, columns=["start", "stop", "class", "wavPath", "wavFile"]
    ).round(3)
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
    return data
