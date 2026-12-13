"""Detector adapter: no Qt dependencies."""

from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from datetime import datetime
import multiprocessing as mp
import sys
import pandas as pd

from .settings import CLASSES, MODEL_PATH, PROJECT_ROOT
from .files import unique_path
from .exports import write_report


def detector_files(root):
    yield root / MODEL_PATH
    if root != PROJECT_ROOT:
        yield root / "src/lib.py"


def analyze_recording(settings, filename):
    # Call the original predictor directly. Its CSV wrapper builds Windows-only paths.
    if settings.root == PROJECT_ROOT:
        from ..detector.lib import params, load_wav_part, produce_textgrid_file
        from ..detector.detect_from_wavfile_multilabel_Yamnet import (
            detect_from_wavfile_multilabel_Yamnet,
        )
    else:
        # Original external checkouts use top-level imports inside spawned workers.
        source_dir = str(settings.root / "src")
        if source_dir not in sys.path:
            sys.path.insert(0, source_dir)
        from lib import params, load_wav_part, produce_textgrid_file
        from detect_from_wavfile_multilabel_Yamnet import (
            detect_from_wavfile_multilabel_Yamnet,
        )
    import soundfile as sf

    source = Path(filename)
    model = settings.root / MODEL_PATH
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
    for path in detector_files(s.root):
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
    write_report(s, data, started, workers)
    return data
