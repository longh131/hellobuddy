"""Project paths. Never hard-code a drive letter."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.yaml"
CONFIG_EXAMPLE = ROOT / "config.example.yaml"
DATA_DIR = ROOT / "data"
LIBRARY_DIR = ROOT / "library"
CURRICULUM_DIR = ROOT / "curriculum"
MODELS_DIR = ROOT / "models" / "sensevoice"
LOG_DIR = ROOT / "logs"
DB_PATH = DATA_DIR / "buddy.db"


def ensure_dirs() -> None:
    """Create local folders that must exist on every computer."""
    for path in (DATA_DIR, LIBRARY_DIR, MODELS_DIR, LOG_DIR):
        path.mkdir(parents=True, exist_ok=True)
