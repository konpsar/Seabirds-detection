from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = Path("model/model2run.hdf5")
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
