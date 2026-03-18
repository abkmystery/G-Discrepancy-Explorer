from __future__ import annotations

import csv
import logging
from collections import defaultdict

from src.extraction.curated_measurements import CURATED_MEASUREMENTS
from src.utils.logging_utils import configure_logging
from src.utils.paths import EXTRACTED_DIR, RAW_DIR, ensure_repo_dirs


LOGGER = logging.getLogger(__name__)

MEASUREMENT_OUTPUT = EXTRACTED_DIR / "g_measurements_extracted.csv"
SOURCE_OUTPUT = RAW_DIR / "source_manifest.csv"


def build_source_manifest() -> list[dict[str, object]]:
    groups: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for row in CURATED_MEASUREMENTS:
        groups[(str(row["source_url"]), str(row["source_title"]))].append(row)

    manifest = []
    for index, ((source_url, source_title), rows) in enumerate(sorted(groups.items()), start=1):
        manifest.append(
            {
                "source_id": f"source_{index:03d}",
                "source_title": source_title,
                "source_url": source_url,
                "source_type": rows[0]["source_type"],
                "source_host": rows[0]["source_host"],
                "value_traceability_modes": "; ".join(sorted({str(r["value_traceability"]) for r in rows})),
                "measurement_rows": len(rows),
                "measurement_ids": "; ".join(sorted(str(r["measurement_id"]) for r in rows)),
                "notes": rows[0]["notes"],
            }
        )
    return manifest


def write_csv(rows: list[dict[str, object]], path) -> None:
    if not rows:
        raise ValueError(f"No rows available for {path}")
    fieldnames = []
    seen = set()
    for row in rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    configure_logging()
    ensure_repo_dirs()
    LOGGER.info("Writing extracted dataset with %s rows", len(CURATED_MEASUREMENTS))
    write_csv(CURATED_MEASUREMENTS, MEASUREMENT_OUTPUT)
    write_csv(build_source_manifest(), SOURCE_OUTPUT)
    LOGGER.info("Wrote %s", MEASUREMENT_OUTPUT)
    LOGGER.info("Wrote %s", SOURCE_OUTPUT)


if __name__ == "__main__":
    main()
