from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
EXTRACTED_DIR = DATA_DIR / "extracted"
PROCESSED_DIR = DATA_DIR / "processed"
RESULTS_DIR = REPO_ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"
TABLES_DIR = RESULTS_DIR / "tables"
DOCS_DIR = REPO_ROOT / "docs"
PAPER_DIR = REPO_ROOT / "paper"
NOTEBOOKS_DIR = REPO_ROOT / "notebooks"


def ensure_repo_dirs() -> None:
    for directory in (
        RAW_DIR,
        EXTRACTED_DIR,
        PROCESSED_DIR,
        FIGURES_DIR,
        TABLES_DIR,
        DOCS_DIR,
        PAPER_DIR,
        NOTEBOOKS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
