from __future__ import annotations

import textwrap
from dataclasses import dataclass
from typing import Any

import matplotlib.pyplot as plt
import nbformat as nbf
import numpy as np
import pandas as pd

from src.extraction.curated_measurements import CODATA_2022_SOURCE_URL, CODATA_2022_VALUE_SI
from src.utils.paths import FIGURES_DIR, NOTEBOOKS_DIR, PROCESSED_DIR, TABLES_DIR, ensure_repo_dirs


STRICT_INPUT_PATH = PROCESSED_DIR / "g_measurements_main_analysis_strict.csv"
SUMMARY_OUTPUT_PATH = TABLES_DIR / "clean_summary_statistics.csv"
RESIDUALS_OUTPUT_PATH = TABLES_DIR / "residuals_table.csv"
LOO_OUTPUT_PATH = TABLES_DIR / "leave_one_out_strict.csv"
NOTEBOOK_OUTPUT_PATH = NOTEBOOKS_DIR / "04_strict_analysis_visuals.ipynb"

FOREST_PLOT_PATH = FIGURES_DIR / "forest_plot_sorted.png"
CODATA_DEVIATION_PLOT_PATH = FIGURES_DIR / "codata_deviation_ppm.png"
NORMALIZED_RESIDUALS_PLOT_PATH = FIGURES_DIR / "normalized_residuals.png"
LOO_INFLUENCE_PLOT_PATH = FIGURES_DIR / "leave_one_out_influence.png"
UNCERTAINTY_YEAR_PLOT_PATH = FIGURES_DIR / "uncertainty_vs_publication_year.png"


@dataclass
class StrictSummary:
    n: int
    weighted_mean_si: float
    weighted_mean_uncertainty_si: float
    unweighted_mean_si: float
    chi_square: float
    reduced_chi_square: float
    birge_ratio: float
    count_abs_z_gt_1: int
    count_abs_z_gt_2: int
    count_abs_z_gt_3: int
    max_abs_z: float
    most_influential_measurement_id: str


def load_strict_dataset() -> pd.DataFrame:
    ensure_repo_dirs()
    frame = pd.read_csv(STRICT_INPUT_PATH)
    if len(frame) == 0:
        raise ValueError("Strict dataset is empty.")
    if frame["measurement_id"].duplicated().any():
        raise ValueError("Strict dataset has duplicate measurement_id values.")
    if frame["experiment_group_id"].duplicated().any():
        raise ValueError("Strict dataset has duplicate experiment_group_id values.")
    if frame["included_in_strict_main_analysis"].ne(True).any():
        raise ValueError("Strict dataset contains rows not marked as included_in_strict_main_analysis == True.")

    frame["normalized_G_value_si"] = pd.to_numeric(frame["normalized_G_value_si"], errors="coerce")
    frame["normalized_uncertainty_si"] = pd.to_numeric(frame["normalized_uncertainty_si"], errors="coerce")
    frame["publication_year"] = pd.to_numeric(frame["publication_year"], errors="coerce")
    frame["relative_uncertainty_ppm"] = pd.to_numeric(frame["relative_uncertainty_ppm"], errors="coerce")

    if frame["normalized_G_value_si"].isna().any():
        raise ValueError("Strict dataset has NaN G values.")
    if frame["normalized_uncertainty_si"].isna().any():
        raise ValueError("Strict dataset has NaN uncertainty values.")
    if (frame["normalized_uncertainty_si"] <= 0).any():
        raise ValueError("Strict dataset has non-positive uncertainties.")
    if frame["value_traceability"].ne("primary_direct").any():
        raise ValueError("Strict dataset contains non-primary_direct rows.")
    return frame.sort_values(["publication_year", "measurement_id"]).reset_index(drop=True)


def compute_weighted_statistics(frame: pd.DataFrame) -> tuple[StrictSummary, pd.DataFrame]:
    values = frame["normalized_G_value_si"].to_numpy(dtype=float)
    sigmas = frame["normalized_uncertainty_si"].to_numpy(dtype=float)
    weights = 1.0 / np.square(sigmas)

    weighted_mean = float(np.sum(weights * values) / np.sum(weights))
    weighted_mean_uncertainty = float(np.sqrt(1.0 / np.sum(weights)))
    unweighted_mean = float(np.mean(values))
    chi_square = float(np.sum(np.square((values - weighted_mean) / sigmas)))
    dof = len(frame) - 1
    reduced_chi_square = float(chi_square / dof)
    birge_ratio = float(np.sqrt(reduced_chi_square))

    residuals = frame.copy()
    residuals["residual_si"] = residuals["normalized_G_value_si"] - weighted_mean
    residuals["normalized_residual_z"] = residuals["residual_si"] / residuals["normalized_uncertainty_si"]
    residuals["codata_deviation_ppm"] = (
        (residuals["normalized_G_value_si"] - CODATA_2022_VALUE_SI) / CODATA_2022_VALUE_SI * 1_000_000.0
    )

    loo = compute_leave_one_out(frame, weighted_mean)
    summary = StrictSummary(
        n=len(frame),
        weighted_mean_si=weighted_mean,
        weighted_mean_uncertainty_si=weighted_mean_uncertainty,
        unweighted_mean_si=unweighted_mean,
        chi_square=chi_square,
        reduced_chi_square=reduced_chi_square,
        birge_ratio=birge_ratio,
        count_abs_z_gt_1=int((residuals["normalized_residual_z"].abs() > 1).sum()),
        count_abs_z_gt_2=int((residuals["normalized_residual_z"].abs() > 2).sum()),
        count_abs_z_gt_3=int((residuals["normalized_residual_z"].abs() > 3).sum()),
        max_abs_z=float(residuals["normalized_residual_z"].abs().max()),
        most_influential_measurement_id=str(loo.iloc[0]["measurement_id"]),
    )
    return summary, residuals


def compute_leave_one_out(frame: pd.DataFrame, full_weighted_mean: float) -> pd.DataFrame:
    rows: list[dict[str, float | str]] = []
    for idx, row in frame.iterrows():
        kept = frame.drop(index=idx)
        values = kept["normalized_G_value_si"].to_numpy(dtype=float)
        sigmas = kept["normalized_uncertainty_si"].to_numpy(dtype=float)
        weights = 1.0 / np.square(sigmas)
        weighted_mean_without_row = float(np.sum(weights * values) / np.sum(weights))
        shift_si = weighted_mean_without_row - full_weighted_mean
        shift_ppm = shift_si / full_weighted_mean * 1_000_000.0
        rows.append(
            {
                "measurement_id": row["measurement_id"],
                "weighted_mean_without_row_si": weighted_mean_without_row,
                "shift_si": shift_si,
                "shift_ppm": shift_ppm,
                "absolute_shift_ppm": abs(shift_ppm),
            }
        )
    return pd.DataFrame(rows).sort_values("absolute_shift_ppm", ascending=False).reset_index(drop=True)


def build_method_color_map(frame: pd.DataFrame) -> dict[str, tuple[float, float, float, float]]:
    cmap = plt.get_cmap("tab10")
    methods = sorted(frame["method_family"].unique())
    return {method: cmap(i % 10) for i, method in enumerate(methods)}


def save_forest_plot(frame: pd.DataFrame, weighted_mean: float) -> None:
    data = frame.sort_values("normalized_G_value_si").reset_index(drop=True)
    y_positions = np.arange(len(data))

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.errorbar(
        data["normalized_G_value_si"],
        y_positions,
        xerr=data["normalized_uncertainty_si"],
        fmt="o",
        color="#1f2937",
        ecolor="#6b7280",
        elinewidth=1.3,
        capsize=3,
        markersize=5,
    )
    ax.axvline(weighted_mean, color="#b91c1c", linestyle="--", linewidth=1.5, label="Weighted mean")
    ax.axvline(CODATA_2022_VALUE_SI, color="#1d4ed8", linestyle=":", linewidth=1.5, label="CODATA 2022")
    ax.set_yticks(y_positions)
    ax.set_yticklabels(data["measurement_id"])
    ax.set_xlabel("G (m$^3$ kg$^{-1}$ s$^{-2}$)")
    ax.set_title("Published G measurements (strict dataset)")
    ax.grid(axis="x", alpha=0.25)
    ax.legend(frameon=False, loc="lower right")

    x_span = data["normalized_G_value_si"].max() - data["normalized_G_value_si"].min()
    for pos, (_, row) in enumerate(data.iterrows()):
        ax.annotate(
            f"{row['normalized_G_value_si']*1e11:.6f}",
            xy=(row["normalized_G_value_si"] + x_span * 0.02, pos),
            va="center",
            fontsize=8,
            color="#374151",
        )

    fig.tight_layout()
    fig.savefig(FOREST_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def save_codata_deviation_plot(frame: pd.DataFrame) -> None:
    data = frame.copy()
    data["codata_deviation_ppm"] = (
        (data["normalized_G_value_si"] - CODATA_2022_VALUE_SI) / CODATA_2022_VALUE_SI * 1_000_000.0
    )
    colors = build_method_color_map(data)

    fig, ax = plt.subplots(figsize=(10, 5))
    for method, group in data.groupby("method_family"):
        ax.scatter(
            group["measurement_id"],
            group["codata_deviation_ppm"],
            label=method,
            color=colors[method],
            s=45,
        )
    ax.axhline(0.0, color="#111827", linestyle="--", linewidth=1)
    ax.set_ylabel("Deviation from CODATA 2022 (ppm)")
    ax.set_xlabel("Measurement ID")
    ax.set_title("Deviation from CODATA 2022")
    ax.tick_params(axis="x", rotation=45)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(CODATA_DEVIATION_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def save_normalized_residuals_plot(residuals: pd.DataFrame) -> None:
    data = residuals.copy()
    highlight = data["normalized_residual_z"].abs() > 2
    colors = np.where(highlight, "#b91c1c", "#475569")

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(data["measurement_id"], data["normalized_residual_z"], color=colors)
    for level, style, color in [
        (0, "-", "#111827"),
        (1, "--", "#9ca3af"),
        (-1, "--", "#9ca3af"),
        (2, ":", "#6b7280"),
        (-2, ":", "#6b7280"),
        (3, ":", "#d97706"),
        (-3, ":", "#d97706"),
    ]:
        ax.axhline(level, linestyle=style, color=color, linewidth=1)
    ax.set_ylabel("Normalized residual z")
    ax.set_xlabel("Measurement ID")
    ax.set_title("Normalized residuals about the weighted mean")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(NORMALIZED_RESIDUALS_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def save_leave_one_out_plot(loo: pd.DataFrame) -> None:
    data = loo.sort_values("absolute_shift_ppm", ascending=False)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(data["measurement_id"], data["shift_ppm"], color="#2563eb")
    ax.axhline(0.0, color="#111827", linestyle="--", linewidth=1)
    ax.set_ylabel("Shift in weighted mean after omission (ppm)")
    ax.set_xlabel("Measurement ID")
    ax.set_title("Leave-one-out influence")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(LOO_INFLUENCE_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def save_uncertainty_vs_year_plot(frame: pd.DataFrame) -> None:
    data = frame.copy()
    colors = build_method_color_map(data)
    fig, ax = plt.subplots(figsize=(9, 5))
    for method, group in data.groupby("method_family"):
        ax.scatter(
            group["publication_year"],
            group["relative_uncertainty_ppm"],
            label=method,
            color=colors[method],
            s=45,
        )
    ax.set_xlabel("Publication year")
    ax.set_ylabel("Relative uncertainty (ppm)")
    ax.set_title("Uncertainty versus publication year")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(UNCERTAINTY_YEAR_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def write_tables(summary: StrictSummary, residuals: pd.DataFrame, loo: pd.DataFrame) -> None:
    summary_frame = pd.DataFrame(
        [
            {
                "n": summary.n,
                "weighted_mean_si": summary.weighted_mean_si,
                "weighted_mean_uncertainty_si": summary.weighted_mean_uncertainty_si,
                "unweighted_mean_si": summary.unweighted_mean_si,
                "chi_square": summary.chi_square,
                "reduced_chi_square": summary.reduced_chi_square,
                "birge_ratio": summary.birge_ratio,
                "count_abs_z_gt_1": summary.count_abs_z_gt_1,
                "count_abs_z_gt_2": summary.count_abs_z_gt_2,
                "count_abs_z_gt_3": summary.count_abs_z_gt_3,
                "max_abs_z": summary.max_abs_z,
                "most_influential_measurement_id": summary.most_influential_measurement_id,
            }
        ]
    )
    summary_frame.to_csv(SUMMARY_OUTPUT_PATH, index=False)

    residuals_table = residuals[
        [
            "measurement_id",
            "publication_year",
            "method_family",
            "normalized_G_value_si",
            "normalized_uncertainty_si",
            "relative_uncertainty_ppm",
            "residual_si",
            "normalized_residual_z",
            "codata_deviation_ppm",
        ]
    ].sort_values("measurement_id")
    residuals_table.to_csv(RESIDUALS_OUTPUT_PATH, index=False)

    loo.to_csv(LOO_OUTPUT_PATH, index=False)


def build_interpretation_block(summary: StrictSummary, residuals: pd.DataFrame, loo: pd.DataFrame) -> str:
    influential = ", ".join(loo.head(3)["measurement_id"].tolist())
    high_residuals = residuals.loc[
        residuals["normalized_residual_z"].abs() > 2, "measurement_id"
    ].tolist()
    high_residual_text = ", ".join(high_residuals) if high_residuals else "none"

    return textwrap.dedent(
        f"""
        ## Interpretation

        - Reduced chi-square measures how large the measurement-to-measurement scatter is relative to the quoted standard uncertainties when the weighted mean is used as the reference.
        - Here the reduced chi-square is {summary.reduced_chi_square:.3f}. Values much larger than 1 indicate that the spread of the included measurements is greater than would be expected if the quoted uncertainties described a mutually consistent set.
        - The Birge ratio is the square root of reduced chi-square. Here it is {summary.birge_ratio:.3f}, which is another way to summarize over-dispersion relative to the quoted uncertainties.
        - The strict dataset has {summary.count_abs_z_gt_2} measurements with |z| > 2. Those rows are: {high_residual_text}.
        - The strongest leave-one-out influences are: {influential}.
        - Descriptively, this strict subset still shows noticeable between-measurement tension relative to the quoted uncertainties.
        - This analysis does not identify the cause of the tension, does not establish a new accepted value of G, and does not justify any claim of new physics.
        """
    ).strip()


def write_notebook(summary: StrictSummary, interpretation: str) -> None:
    nb = nbf.v4.new_notebook()
    nb.cells = [
        nbf.v4.new_markdown_cell(
            "# 04 Strict Analysis Visuals\n\n"
            "This notebook uses only `data/processed/g_measurements_main_analysis_strict.csv` "
            "and the outputs generated from that strict dataset."
        ),
        nbf.v4.new_code_cell(
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "from IPython.display import Image, display\n"
            "root = Path.cwd().resolve()\n"
            "if not (root / 'data').exists():\n"
            "    root = root.parent\n"
            "strict = pd.read_csv(root / 'data' / 'processed' / 'g_measurements_main_analysis_strict.csv')\n"
            "summary = pd.read_csv(root / 'results' / 'tables' / 'clean_summary_statistics.csv')\n"
            "residuals = pd.read_csv(root / 'results' / 'tables' / 'residuals_table.csv')\n"
            "loo = pd.read_csv(root / 'results' / 'tables' / 'leave_one_out_strict.csv')\n"
            "strict"
        ),
        nbf.v4.new_markdown_cell(
            "## Summary statistics\n\n"
            f"- Number of strict rows: `{summary.n}`\n"
            f"- Weighted mean: `{summary.weighted_mean_si:.8e}`\n"
            f"- Weighted-mean standard uncertainty: `{summary.weighted_mean_uncertainty_si:.8e}`\n"
            f"- Reduced chi-square: `{summary.reduced_chi_square:.3f}`\n"
            f"- Birge ratio: `{summary.birge_ratio:.3f}`"
        ),
        nbf.v4.new_code_cell("summary"),
        nbf.v4.new_code_cell(
            "for path in [\n"
            "    root / 'results' / 'figures' / 'forest_plot_sorted.png',\n"
            "    root / 'results' / 'figures' / 'codata_deviation_ppm.png',\n"
            "    root / 'results' / 'figures' / 'normalized_residuals.png',\n"
            "    root / 'results' / 'figures' / 'leave_one_out_influence.png',\n"
            "    root / 'results' / 'figures' / 'uncertainty_vs_publication_year.png',\n"
            "]:\n"
            "    display(Image(filename=str(path)))"
        ),
        nbf.v4.new_markdown_cell(interpretation),
        nbf.v4.new_code_cell("residuals.sort_values('normalized_residual_z', key=lambda s: s.abs(), ascending=False)"),
        nbf.v4.new_code_cell("loo"),
    ]
    NOTEBOOK_OUTPUT_PATH.write_text(nbf.writes(nb), encoding="utf-8")


def run_analysis() -> dict[str, Any]:
    frame = load_strict_dataset()
    summary, residuals = compute_weighted_statistics(frame)
    loo = compute_leave_one_out(frame, summary.weighted_mean_si)

    save_forest_plot(frame, summary.weighted_mean_si)
    save_codata_deviation_plot(frame)
    save_normalized_residuals_plot(residuals)
    save_leave_one_out_plot(loo)
    save_uncertainty_vs_year_plot(frame)
    write_tables(summary, residuals, loo)

    interpretation = build_interpretation_block(summary, residuals, loo)
    write_notebook(summary, interpretation)

    return {
        "frame": frame,
        "summary": summary,
        "residuals": residuals,
        "loo": loo,
        "interpretation": interpretation,
    }


def main() -> dict[str, Any]:
    ensure_repo_dirs()
    return run_analysis()


if __name__ == "__main__":
    result = main()
    summary: StrictSummary = result["summary"]
    loo: pd.DataFrame = result["loo"]
    print(f"strict_rows_used={summary.n}")
    print(f"weighted_mean_si={summary.weighted_mean_si:.12e}")
    print(f"reduced_chi_square={summary.reduced_chi_square:.6f}")
    print(f"birge_ratio={summary.birge_ratio:.6f}")
    print(f"count_abs_z_gt_2={summary.count_abs_z_gt_2}")
    top3 = ", ".join(loo.head(3)["measurement_id"].tolist())
    print(f"top3_leave_one_out_influential={top3}")
