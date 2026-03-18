from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.extraction.curated_measurements import CODATA_2022_SOURCE_URL, CODATA_2022_VALUE_SI
from src.utils.paths import FIGURES_DIR, PROCESSED_DIR, RAW_DIR, RESULTS_DIR, TABLES_DIR


st.set_page_config(page_title="G-Discrepancy-Explorer", layout="wide")


FIGURE_PATHS = {
    "Forest plot": FIGURES_DIR / "forest_plot_sorted.png",
    "CODATA deviation": FIGURES_DIR / "codata_deviation_ppm.png",
    "Normalized residuals": FIGURES_DIR / "normalized_residuals.png",
    "Leave-one-out influence": FIGURES_DIR / "leave_one_out_influence.png",
    "Uncertainty vs publication year": FIGURES_DIR / "uncertainty_vs_publication_year.png",
    "Chi-square diagnostic": FIGURES_DIR / "chi_square_diagnostic.png",
}


@st.cache_data
def load_data() -> dict[str, pd.DataFrame | str]:
    return {
        "strict": pd.read_csv(PROCESSED_DIR / "g_measurements_main_analysis_strict.csv"),
        "audit": pd.read_csv(PROCESSED_DIR / "g_measurements_exclusion_audit.csv"),
        "residuals": pd.read_csv(TABLES_DIR / "residuals_table.csv"),
        "loo": pd.read_csv(TABLES_DIR / "leave_one_out_strict.csv"),
        "summary": pd.read_csv(TABLES_DIR / "clean_summary_statistics.csv"),
        "consistency": pd.read_csv(TABLES_DIR / "statistical_consistency_summary.csv"),
        "source_manifest": pd.read_csv(RAW_DIR / "source_manifest.csv"),
        "scientific_summary": (RESULTS_DIR / "interpretation" / "scientific_summary.md").read_text(
            encoding="utf-8"
        ),
    }


def format_si(value: float) -> str:
    return f"{float(value):.8e}"


def render_overview(data: dict[str, pd.DataFrame | str]) -> None:
    strict = data["strict"]
    summary = data["summary"].iloc[0]
    consistency = data["consistency"].iloc[0]

    st.title("G-Discrepancy-Explorer")
    st.write(
        "This app presents a strict, primary-only consistency analysis of published measurements of "
        "the Newtonian gravitational constant, G."
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Strict rows", int(summary["n"]))
    col2.metric("Reduced chi-square", f"{summary['reduced_chi_square']:.3f}")
    col3.metric("Birge ratio", f"{summary['birge_ratio']:.3f}")
    col4.metric("|z| > 2", str(int(summary["count_abs_z_gt_2"])))

    st.subheader("What is G?")
    st.write(
        "Big G is the Newtonian constant of gravitation. It is distinct from little g, which is the "
        "local gravitational acceleration near Earth. Measuring G in the laboratory is difficult because "
        "the forces are weak and the experiments are sensitive to subtle systematic effects."
    )
    st.caption(
        "Reference value used in deviation plots: CODATA 2022, "
        f"G = {format_si(CODATA_2022_VALUE_SI)} SI. Source: {CODATA_2022_SOURCE_URL}"
    )

    st.subheader("Current strict-dataset interpretation")
    st.write(
        "The strict subset is not statistically consistent within the quoted standard uncertainties. "
        "This is a descriptive metrology result only; it does not establish a cause or support any claim "
        "of new physics."
    )
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "interpretation_flag": consistency["interpretation_flag"],
                    "chi_square_p_value": consistency["p_value"],
                    "most_influential_measurement_id": summary["most_influential_measurement_id"],
                    "max_abs_z": summary["max_abs_z"],
                }
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("Scientific interpretation text", expanded=False):
        st.markdown(str(data["scientific_summary"]))

    st.caption(f"Unique source URLs in the strict dataset: {strict['source_url'].nunique()}")


def render_data_explorer(strict: pd.DataFrame) -> None:
    st.title("Strict Dataset")
    year_min = int(strict["publication_year"].min())
    year_max = int(strict["publication_year"].max())
    year_range = st.slider(
        "Publication year",
        min_value=year_min,
        max_value=year_max,
        value=(year_min, year_max),
    )
    methods = st.multiselect("Method family", sorted(strict["method_family"].dropna().unique()))
    labs = st.multiselect("Institution", sorted(strict["lab_or_institution"].dropna().unique()))

    filtered = strict[
        (strict["publication_year"] >= year_range[0]) & (strict["publication_year"] <= year_range[1])
    ].copy()
    if methods:
        filtered = filtered[filtered["method_family"].isin(methods)]
    if labs:
        filtered = filtered[filtered["lab_or_institution"].isin(labs)]

    st.caption("This table uses only the strict main-analysis dataset.")
    st.dataframe(
        filtered[
            [
                "measurement_id",
                "publication_year",
                "paper_title",
                "method_family",
                "method_subtype",
                "lab_or_institution",
                "normalized_G_value_si",
                "normalized_uncertainty_si",
                "relative_uncertainty_ppm",
                "source_url",
                "quoted_extraction_text",
                "selection_reason",
                "notes",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )


def render_visuals() -> None:
    st.title("Figures")
    st.caption("All figures shown here are generated from the strict dataset only.")

    for label, path in FIGURE_PATHS.items():
        st.subheader(label)
        if Path(path).exists():
            st.image(str(path), use_container_width=True)
        else:
            st.warning(f"Missing figure: {path.name}")


def render_statistics(data: dict[str, pd.DataFrame | str]) -> None:
    summary = data["summary"].iloc[0]
    consistency = data["consistency"].iloc[0]
    residuals = data["residuals"].copy()
    loo = data["loo"].copy()

    st.title("Statistics")

    col1, col2 = st.columns(2)
    col1.metric("Weighted mean", format_si(summary["weighted_mean_si"]))
    col1.metric("Weighted uncertainty", format_si(summary["weighted_mean_uncertainty_si"]))
    col1.metric("Unweighted mean", format_si(summary["unweighted_mean_si"]))
    col1.metric("Maximum |z|", f"{summary['max_abs_z']:.3f}")
    col2.metric("Chi-square", f"{consistency['chi_square']:.3f}")
    col2.metric("Reduced chi-square", f"{consistency['reduced_chi_square']:.3f}")
    col2.metric("Birge ratio", f"{consistency['birge_ratio']:.3f}")
    col2.metric("Chi-square p-value", f"{consistency['p_value']:.3e}")

    st.write(
        "Reduced chi-square compares the observed spread with the spread expected from the quoted standard "
        "uncertainties. Here it is well above 1, and the Birge ratio is well above 2, which indicates "
        "strong statistical tension in this strict subset."
    )

    st.subheader("Residuals table")
    residuals["abs_z"] = residuals["normalized_residual_z"].abs()
    st.dataframe(
        residuals.sort_values("abs_z", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Leave-one-out influence")
    st.dataframe(loo.sort_values("absolute_shift_ppm", ascending=False), use_container_width=True, hide_index=True)


def render_sources_audit(data: dict[str, pd.DataFrame | str]) -> None:
    strict = data["strict"]
    audit = data["audit"]
    source_manifest = data["source_manifest"]

    st.title("Sources and Audit")
    st.subheader("Source manifest")
    st.dataframe(source_manifest, use_container_width=True, hide_index=True)

    st.subheader("Strict included rows")
    st.dataframe(
        strict[
            [
                "measurement_id",
                "paper_title",
                "publication_year",
                "source_url",
                "value_traceability",
                "quoted_extraction_location",
                "quoted_extraction_text",
                "selection_reason",
                "notes",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Exclusion audit")
    st.dataframe(audit, use_container_width=True, hide_index=True)


def main() -> None:
    data = load_data()
    page = st.sidebar.radio(
        "Page",
        ["Overview", "Strict Dataset", "Figures", "Statistics", "Sources and Audit"],
    )

    if page == "Overview":
        render_overview(data)
    elif page == "Strict Dataset":
        render_data_explorer(data["strict"])
    elif page == "Figures":
        render_visuals()
    elif page == "Statistics":
        render_statistics(data)
    else:
        render_sources_audit(data)


if __name__ == "__main__":
    main()
