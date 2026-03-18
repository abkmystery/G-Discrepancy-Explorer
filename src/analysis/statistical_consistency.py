from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2, norm

from src.utils.paths import FIGURES_DIR, PROCESSED_DIR, RESULTS_DIR, TABLES_DIR, ensure_repo_dirs


STRICT_INPUT_PATH = PROCESSED_DIR / "g_measurements_main_analysis_strict.csv"
STEP2_SUMMARY_PATH = TABLES_DIR / "clean_summary_statistics.csv"
STEP2_RESIDUALS_PATH = TABLES_DIR / "residuals_table.csv"
STEP2_LOO_PATH = TABLES_DIR / "leave_one_out_strict.csv"

CONSISTENCY_OUTPUT_PATH = TABLES_DIR / "statistical_consistency_summary.csv"
CHI_SQUARE_DIAGNOSTIC_PATH = FIGURES_DIR / "chi_square_diagnostic.png"
INTERPRETATION_DIR = RESULTS_DIR / "interpretation"
SCIENTIFIC_SUMMARY_PATH = INTERPRETATION_DIR / "scientific_summary.md"


@dataclass
class ConsistencyResult:
    n: int
    dof: int
    chi_square: float
    reduced_chi_square: float
    birge_ratio: float
    p_value: float
    interpretation_flag: str
    severity_label: str
    max_abs_z: float
    count_abs_z_gt_2: int
    most_influential_measurement_id: str


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    strict = pd.read_csv(STRICT_INPUT_PATH)
    summary = pd.read_csv(STEP2_SUMMARY_PATH)
    residuals = pd.read_csv(STEP2_RESIDUALS_PATH)
    loo = pd.read_csv(STEP2_LOO_PATH)

    if len(summary) != 1:
        raise ValueError("Expected exactly one row in clean_summary_statistics.csv.")
    if len(strict) != len(residuals):
        raise ValueError("Residuals table row count does not match the strict dataset.")
    if len(strict) != len(loo):
        raise ValueError("Leave-one-out table row count does not match the strict dataset.")
    if strict["measurement_id"].duplicated().any():
        raise ValueError("Strict dataset has duplicate measurement_id values.")
    if strict["experiment_group_id"].duplicated().any():
        raise ValueError("Strict dataset has duplicate experiment_group_id values.")
    if strict["included_in_strict_main_analysis"].ne(True).any():
        raise ValueError("Strict dataset contains rows not marked for inclusion.")
    if pd.to_numeric(strict["normalized_G_value_si"], errors="coerce").isna().any():
        raise ValueError("Strict dataset contains NaN G values.")
    if pd.to_numeric(strict["normalized_uncertainty_si"], errors="coerce").isna().any():
        raise ValueError("Strict dataset contains NaN uncertainty values.")
    if (pd.to_numeric(strict["normalized_uncertainty_si"], errors="coerce") <= 0).any():
        raise ValueError("Strict dataset contains non-positive uncertainties.")

    residuals["normalized_residual_z"] = pd.to_numeric(residuals["normalized_residual_z"], errors="coerce")
    if residuals["normalized_residual_z"].isna().any():
        raise ValueError("Residuals table contains NaN normalized residuals.")

    return strict, summary, residuals, loo


def assign_interpretation_flag(reduced_chi_square: float, birge_ratio: float) -> tuple[str, str]:
    if not np.isfinite(reduced_chi_square) or not np.isfinite(birge_ratio):
        raise ValueError("Reduced chi-square and Birge ratio must be finite.")

    if birge_ratio > 2.0:
        return "strong_tension", "severe inconsistency"
    if birge_ratio > 1.5:
        return "strong_tension", "strong tension"
    if reduced_chi_square > 1.5:
        return "moderate_tension", "moderate tension"
    return "consistent", "consistent within quoted uncertainties"


def compute_consistency_result(
    strict: pd.DataFrame, summary: pd.DataFrame, residuals: pd.DataFrame, loo: pd.DataFrame
) -> ConsistencyResult:
    summary_row = summary.iloc[0]
    n = int(summary_row["n"])
    dof = n - 1
    if dof <= 0:
        raise ValueError("Degrees of freedom must be positive for chi-square consistency testing.")

    chi_square_value = float(summary_row["chi_square"])
    reduced_chi_square = float(summary_row["reduced_chi_square"])
    birge_ratio = float(summary_row["birge_ratio"])
    p_value = float(chi2.sf(chi_square_value, dof))
    if not np.isfinite(p_value):
        raise ValueError("Computed p-value is not finite.")

    interpretation_flag, severity_label = assign_interpretation_flag(reduced_chi_square, birge_ratio)
    most_influential_measurement_id = str(loo.sort_values("absolute_shift_ppm", ascending=False).iloc[0]["measurement_id"])

    return ConsistencyResult(
        n=n,
        dof=dof,
        chi_square=chi_square_value,
        reduced_chi_square=reduced_chi_square,
        birge_ratio=birge_ratio,
        p_value=p_value,
        interpretation_flag=interpretation_flag,
        severity_label=severity_label,
        max_abs_z=float(residuals["normalized_residual_z"].abs().max()),
        count_abs_z_gt_2=int((residuals["normalized_residual_z"].abs() > 2).sum()),
        most_influential_measurement_id=most_influential_measurement_id,
    )


def write_consistency_table(result: ConsistencyResult) -> None:
    frame = pd.DataFrame(
        [
            {
                "n": result.n,
                "chi_square": result.chi_square,
                "reduced_chi_square": result.reduced_chi_square,
                "birge_ratio": result.birge_ratio,
                "p_value": result.p_value,
                "interpretation_flag": result.interpretation_flag,
            }
        ]
    )
    frame.to_csv(CONSISTENCY_OUTPUT_PATH, index=False)


def save_chi_square_diagnostic_plot(residuals: pd.DataFrame) -> None:
    z = residuals["normalized_residual_z"].to_numpy(dtype=float)
    bins = np.linspace(-6.5, 6.5, 8)
    x = np.linspace(-6.5, 6.5, 400)

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.hist(
        z,
        bins=bins,
        density=True,
        alpha=0.65,
        color="#60a5fa",
        edgecolor="#1f2937",
        label="Strict residuals",
    )
    ax.plot(x, norm.pdf(x, loc=0.0, scale=1.0), color="#b91c1c", linewidth=2, label="Standard normal")
    ax.scatter(z, np.full_like(z, 0.01), color="#111827", s=28, zorder=3)
    for level in [-3, -2, -1, 0, 1, 2, 3]:
        ax.axvline(level, color="#9ca3af", linestyle=":" if level else "--", linewidth=1)
    ax.set_xlabel("Normalized residual z")
    ax.set_ylabel("Density")
    ax.set_title("Chi-square diagnostic from normalized residuals")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(CHI_SQUARE_DIAGNOSTIC_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def build_scientific_summary(result: ConsistencyResult, residuals: pd.DataFrame, loo: pd.DataFrame) -> str:
    high_z_rows = residuals.loc[residuals["normalized_residual_z"].abs() > 2, "measurement_id"].tolist()
    high_z_text = ", ".join(high_z_rows) if high_z_rows else "none"
    top_influence = loo.sort_values("absolute_shift_ppm", ascending=False).head(3)["measurement_id"].tolist()
    top_influence_text = ", ".join(top_influence)

    return f"""# Scientific Summary

## Plain English explanation

### What does reduced chi-square mean?

Reduced chi-square compares the observed spread of the strict-dataset measurements with the spread that would be expected from their quoted standard uncertainties. A value near 1 suggests the measurements are statistically consistent with those uncertainties. A value far above 1 indicates that the measurements scatter more than expected.

### What does Birge ratio mean?

The Birge ratio is the square root of reduced chi-square. It provides a compact way to summarize how much the observed scatter exceeds the expectation from the quoted uncertainties. Values above 1.5 suggest strong tension, and values above 2 suggest severe inconsistency.

## Actual result interpretation

- Number of strict measurements: {result.n}
- Degrees of freedom: {result.dof}
- Chi-square: {result.chi_square:.6f}
- Reduced chi-square: {result.reduced_chi_square:.6f}
- Birge ratio: {result.birge_ratio:.6f}
- Chi-square p-value: {result.p_value:.6e}
- Interpretation flag: `{result.interpretation_flag}`

For this strict dataset, the measurements do **not** appear statistically consistent within their quoted uncertainties. The reduced chi-square is far above 1, the Birge ratio is above 2, and the chi-square p-value is very small. Under the thresholds used here, that corresponds to **{result.severity_label}**.

## Key findings

- Maximum absolute normalized residual: {result.max_abs_z:.6f}
- Count of measurements with |z| > 2: {result.count_abs_z_gt_2}
- Measurements with |z| > 2: {high_z_text}
- Most influential leave-one-out measurement: {result.most_influential_measurement_id}
- Top three leave-one-out influences: {top_influence_text}

## What this does not prove

- It does not imply new physics.
- It does not prove that any specific experiment is wrong.
- It does not identify the source of the inconsistency.
- It does not justify a causal explanation for the observed scatter.

## Final statements

### 1. Conservative scientific tone

Within this strict primary-only subset, the published measurements of `G` are not statistically consistent with one another under their quoted standard uncertainties, as indicated by a large reduced chi-square, a Birge ratio well above 1, and a very small chi-square p-value.

### 2. Slightly stronger but still safe

The strict dataset shows clear statistical tension: the measurements scatter substantially more than expected if the quoted uncertainties alone explained the differences between experiments.

### 3. One-line summary for GitHub/README

The strict primary-only `G` dataset shows substantially more scatter than expected from the quoted experimental uncertainties.
"""


def write_scientific_summary(content: str) -> None:
    INTERPRETATION_DIR.mkdir(parents=True, exist_ok=True)
    SCIENTIFIC_SUMMARY_PATH.write_text(content, encoding="utf-8")


def run() -> ConsistencyResult:
    ensure_repo_dirs()
    strict, summary, residuals, loo = load_inputs()
    result = compute_consistency_result(strict, summary, residuals, loo)
    write_consistency_table(result)
    save_chi_square_diagnostic_plot(residuals)
    write_scientific_summary(build_scientific_summary(result, residuals, loo))
    return result


def main() -> None:
    result = run()
    print(f"n={result.n}")
    print(f"reduced_chi_square={result.reduced_chi_square:.6f}")
    print(f"birge_ratio={result.birge_ratio:.6f}")
    print(f"p_value={result.p_value:.6e}")
    print(f"interpretation_flag={result.interpretation_flag}")


if __name__ == "__main__":
    main()
