from __future__ import annotations

import logging

from src.analysis.statistical_consistency import run as run_consistency
from src.analysis.strict_analysis import run_analysis
from src.utils.logging_utils import configure_logging
from src.utils.paths import ensure_repo_dirs


LOGGER = logging.getLogger(__name__)


def main() -> None:
    configure_logging()
    ensure_repo_dirs()
    run_analysis()
    result = run_consistency()
    LOGGER.info(
        "Generated strict figures, tables, and consistency summary with n=%s and reduced_chi_square=%.6f",
        result.n,
        result.reduced_chi_square,
    )


if __name__ == "__main__":
    main()
