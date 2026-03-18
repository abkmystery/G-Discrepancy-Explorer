from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import requests

from src.utils.logging_utils import configure_logging
from src.utils.paths import RAW_DIR, ensure_repo_dirs


LOGGER = logging.getLogger(__name__)


def main() -> None:
    configure_logging()
    ensure_repo_dirs()
    manifest_path = RAW_DIR / "source_manifest.csv"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Expected a source manifest at {manifest_path}. Run extraction first."
        )

    cache_dir = RAW_DIR / "cached_pages"
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest = pd.read_csv(manifest_path)
    session = requests.Session()
    session.headers.update({"User-Agent": "G-Discrepancy-Explorer/0.1"})

    for row in manifest.itertuples(index=False):
        output_path = cache_dir / f"{row.source_id}.html"
        if output_path.exists():
            continue
        try:
            response = session.get(row.source_url, timeout=30)
            response.raise_for_status()
            output_path.write_text(response.text, encoding="utf-8")
            LOGGER.info("Cached %s", row.source_url)
        except Exception as exc:  # pragma: no cover - network-dependent
            LOGGER.warning("Could not cache %s: %s", row.source_url, exc)


if __name__ == "__main__":
    main()

