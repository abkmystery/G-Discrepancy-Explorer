from __future__ import annotations

import logging
import re
from typing import Any

import numpy as np
import pandas as pd

from src.utils.logging_utils import configure_logging
from src.utils.paths import EXTRACTED_DIR, PROCESSED_DIR, ensure_repo_dirs


LOGGER = logging.getLogger(__name__)

EXTRACTED_PATH = EXTRACTED_DIR / "g_measurements_extracted.csv"
STRICT_PATH = PROCESSED_DIR / "g_measurements_main_analysis_strict.csv"
AUDIT_PATH = PROCESSED_DIR / "g_measurements_exclusion_audit.csv"

ALLOWED_PRIMARY_SOURCE_TYPES = {
    "primary_journal_abstract",
    "primary_journal_page",
    "primary_preprint_abstract",
    "primary_abstract_aggregator",
}

DIRECT_TOTAL_UNCERTAINTY_TYPES = {
    "combined_standard_uncertainty",
}

RELATIVE_STANDARD_UNCERTAINTY_TYPE = "relative_standard_uncertainty_only_in_abstract"
SEPARATE_COMPONENT_UNCERTAINTY_TYPE = "statistical_plus_systematic_reported_separately"


def _non_empty(value: Any) -> bool:
    return pd.notna(value) and str(value).strip() != ""


def parse_relative_uncertainty_ppm(text: Any) -> float | None:
    if not _non_empty(text):
        return None
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*ppm", str(text))
    return float(match.group(1)) if match else None


def compute_strict_uncertainty(row: pd.Series) -> tuple[float | None, bool, str]:
    uncertainty_type = row["uncertainty_type"]
    if uncertainty_type in DIRECT_TOTAL_UNCERTAINTY_TYPES and pd.notna(row["normalized_uncertainty_si"]):
        return float(row["normalized_uncertainty_si"]), False, ""

    if uncertainty_type == RELATIVE_STANDARD_UNCERTAINTY_TYPE:
        ppm = parse_relative_uncertainty_ppm(row["reported_uncertainty"])
        if ppm is None or pd.isna(row["normalized_G_value_si"]):
            return None, False, "relative_standard_uncertainty_not_parseable"
        sigma = float(row["normalized_G_value_si"]) * ppm * 1e-6
        return sigma, True, "converted_from_explicit_relative_standard_uncertainty"

    if uncertainty_type == SEPARATE_COMPONENT_UNCERTAINTY_TYPE:
        return None, False, "separate_statistical_and_systematic_components_no_explicit_total"

    return None, False, "no_single_usable_total_uncertainty"


def build_tables(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    out = frame.copy()
    out["experiment_group_id"] = out["experiment_id"]
    out["publication_year"] = out["year"]
    out["experiment_year"] = pd.NA
    out["correction_year"] = pd.NA

    strict_uncertainties = out.apply(compute_strict_uncertainty, axis=1, result_type="expand")
    strict_uncertainties.columns = [
        "strict_normalized_uncertainty_si",
        "combined_by_pipeline",
        "uncertainty_resolution_note",
    ]
    out = pd.concat([out, strict_uncertainties], axis=1)

    out["has_source_url"] = out["source_url"].apply(_non_empty)
    out["has_quote"] = out["quoted_extraction_text"].apply(_non_empty)
    out["value_traceability_primary"] = out["value_traceability"].eq("primary_direct")
    out["allowed_primary_source_type"] = out["source_type"].isin(ALLOWED_PRIMARY_SOURCE_TYPES)
    out["component_row_flag"] = out["measurement_scope"].eq("within_paper_component")
    out["experiment_level_flag"] = out["measurement_scope"].eq("experiment_level")
    out["traceability_issue_flag"] = ~(
        out["value_traceability_primary"]
        & out["allowed_primary_source_type"]
        & out["has_source_url"]
        & out["has_quote"]
    )
    out["uncertainty_issue_flag"] = out["strict_normalized_uncertainty_si"].isna()
    out["numeric_value_flag"] = pd.to_numeric(out["normalized_G_value_si"], errors="coerce").notna()
    out["numeric_uncertainty_flag"] = pd.to_numeric(
        out["strict_normalized_uncertainty_si"], errors="coerce"
    ).notna()
    out["duplicate_group_key"] = out.groupby("experiment_group_id")["measurement_id"].transform("size")
    out.loc[out["duplicate_group_key"].eq(1), "duplicate_group_key"] = pd.NA
    out["duplicate_group_key"] = out["experiment_group_id"].where(out["duplicate_group_key"].notna(), pd.NA)
    out["superseded_by_measurement_id"] = pd.NA
    out["correction_conflict_flag"] = False
    out["superseded_row"] = False

    for experiment_group_id, group in out.groupby("experiment_group_id", dropna=False):
        later_corrections = group[group["measurement_scope"] == "later_correction"]
        if later_corrections.empty:
            continue
        direct_primary_corrections = later_corrections[
            later_corrections["value_traceability_primary"] & later_corrections["allowed_primary_source_type"]
        ]
        if direct_primary_corrections.empty:
            correction_id = later_corrections.iloc[0]["measurement_id"]
            impacted = out["experiment_group_id"].eq(experiment_group_id) & out["measurement_scope"].isin(
                ["experiment_level", "superseded_original", "later_correction"]
            )
            out.loc[impacted, "correction_conflict_flag"] = True
            out.loc[
                impacted & out["measurement_scope"].ne("later_correction"),
                "superseded_by_measurement_id",
            ] = correction_id
            out.loc[out["measurement_id"].eq(correction_id), "superseded_row"] = True
        else:
            corrected_id = direct_primary_corrections.iloc[0]["measurement_id"]
            originals = out["experiment_group_id"].eq(experiment_group_id) & ~out["measurement_id"].eq(corrected_id)
            out.loc[originals, "correction_conflict_flag"] = True
            out.loc[originals, "superseded_by_measurement_id"] = corrected_id

    out["included_in_strict_main_analysis"] = False
    out["selected_as_experiment_representative"] = False
    out["selection_reason"] = ""
    out["exclusion_reason"] = ""

    for idx, row in out.iterrows():
        reasons: list[str] = []

        if not row["value_traceability_primary"]:
            reasons.append("value_traceability is not primary_direct")
        if not row["allowed_primary_source_type"]:
            reasons.append("source_type is not an allowed primary source type for the strict dataset")
        if not row["has_source_url"]:
            reasons.append("missing source_url")
        if not row["has_quote"]:
            reasons.append("missing quoted_extraction_text")
        if not row["numeric_value_flag"]:
            reasons.append("missing numeric normalized_G_value_si")
        if row["component_row_flag"]:
            reasons.append("component-only row")
        if not row["experiment_level_flag"]:
            reasons.append("not an experiment-level final value")
        if row["correction_conflict_flag"]:
            reasons.append("correction conflict for the experiment group")
        if not row["numeric_uncertainty_flag"]:
            reasons.append(row["uncertainty_resolution_note"] or "missing numeric total uncertainty")

        if reasons:
            out.at[idx, "exclusion_reason"] = "; ".join(reasons)
            continue

        out.at[idx, "included_in_strict_main_analysis"] = True
        out.at[idx, "selected_as_experiment_representative"] = True
        if row["combined_by_pipeline"]:
            out.at[
                idx,
                "selection_reason",
            ] = (
                "primary_direct experiment-level final value; numeric SI uncertainty computed from the "
                "explicit relative standard uncertainty reported in the primary source"
            )
        else:
            out.at[
                idx,
                "selection_reason",
            ] = "primary_direct experiment-level final value with directly usable total standard uncertainty"

    included = out[out["included_in_strict_main_analysis"]].copy()
    duplicate_groups = included["experiment_group_id"][included["experiment_group_id"].duplicated()].unique()
    if len(duplicate_groups) > 0:
        raise ValueError(
            "Strict main-analysis selection left multiple rows in the same experiment group: "
            + ", ".join(str(x) for x in duplicate_groups)
        )

    included["normalized_uncertainty_si"] = included["strict_normalized_uncertainty_si"]
    included["relative_uncertainty_ppm"] = (
        included["normalized_uncertainty_si"] / included["normalized_G_value_si"] * 1_000_000.0
    )
    included["notes"] = included["notes"].fillna("")
    included.loc[included["combined_by_pipeline"], "notes"] = included["notes"].where(
        included["notes"].ne(""),
        "Uncertainty converted from explicitly reported relative standard uncertainty in the primary source.",
    )

    strict_columns = [
        "measurement_id",
        "experiment_group_id",
        "paper_title",
        "authors",
        "experiment_year",
        "publication_year",
        "correction_year",
        "journal_or_source",
        "source_url",
        "primary_publication_url",
        "value_traceability",
        "quoted_extraction_text",
        "quoted_extraction_location",
        "method_family",
        "method_subtype",
        "lab_or_institution",
        "normalized_G_value_si",
        "normalized_uncertainty_si",
        "relative_uncertainty_ppm",
        "included_in_strict_main_analysis",
        "combined_by_pipeline",
        "superseded_row",
        "selected_as_experiment_representative",
        "selection_reason",
        "exclusion_reason",
        "notes",
    ]
    strict_main = included[strict_columns].sort_values(["publication_year", "measurement_id"]).reset_index(drop=True)
    for col in ["selection_reason", "exclusion_reason", "notes", "experiment_year", "correction_year"]:
        strict_main[col] = strict_main[col].fillna("")

    audit = out.copy()
    audit["included_in_strict_main_analysis"] = audit["included_in_strict_main_analysis"].astype(bool)
    audit["inclusion_or_exclusion_reason"] = np.where(
        audit["included_in_strict_main_analysis"],
        audit["selection_reason"],
        audit["exclusion_reason"],
    )
    audit["reviewer_notes"] = ""
    audit.loc[
        audit["combined_by_pipeline"],
        "reviewer_notes",
    ] = "Used explicit relative standard uncertainty from the primary abstract to compute an absolute SI uncertainty."
    audit.loc[
        audit["source_type"].str.startswith("authoritative_review"),
        "reviewer_notes",
    ] = audit["reviewer_notes"].where(
        audit["reviewer_notes"].eq(""),
        audit["reviewer_notes"] + " ",
    ) + "Review-derived row preserved for audit only."

    audit_columns = [
        "measurement_id",
        "included_in_strict_main_analysis",
        "inclusion_or_exclusion_reason",
        "duplicate_group_key",
        "superseded_by_measurement_id",
        "uncertainty_issue_flag",
        "traceability_issue_flag",
        "component_row_flag",
        "correction_conflict_flag",
        "reviewer_notes",
    ]
    audit = audit[audit_columns].sort_values("measurement_id").reset_index(drop=True)
    for col in ["inclusion_or_exclusion_reason", "duplicate_group_key", "superseded_by_measurement_id", "reviewer_notes"]:
        audit[col] = audit[col].fillna("")
    return strict_main, audit


def run_quality_checks(strict_main: pd.DataFrame, audit: pd.DataFrame, extracted: pd.DataFrame) -> dict[str, Any]:
    checks = {
        "extracted_row_count": int(len(extracted)),
        "strict_main_row_count": int(len(strict_main)),
        "duplicate_measurement_id_in_strict_main": bool(strict_main["measurement_id"].duplicated().any()),
        "duplicate_experiment_group_id_in_strict_main": bool(strict_main["experiment_group_id"].duplicated().any()),
        "strict_main_missing_numeric_value": bool(
            pd.to_numeric(strict_main["normalized_G_value_si"], errors="coerce").isna().any()
        ),
        "strict_main_missing_numeric_uncertainty": bool(
            pd.to_numeric(strict_main["normalized_uncertainty_si"], errors="coerce").isna().any()
        ),
        "strict_main_non_primary_traceability": bool(
            strict_main["value_traceability"].ne("primary_direct").any()
        ),
        "strict_main_review_rows_present": bool(
            extracted.set_index("measurement_id")
            .loc[strict_main["measurement_id"], "source_type"]
            .str.startswith("authoritative_review")
            .any()
        ),
        "strict_main_superseded_rows_present": bool(strict_main["superseded_row"].astype(bool).any()),
        "strict_main_component_rows_present": bool(
            extracted.set_index("measurement_id")
            .loc[strict_main["measurement_id"], "measurement_scope"]
            .eq("within_paper_component")
            .any()
        ),
    }
    if len(audit) != len(extracted):
        raise ValueError("Audit row count does not match extracted row count.")
    return checks


def main() -> None:
    configure_logging()
    ensure_repo_dirs()
    extracted = pd.read_csv(EXTRACTED_PATH)
    strict_main, audit = build_tables(extracted)
    strict_main.to_csv(STRICT_PATH, index=False)
    audit.to_csv(AUDIT_PATH, index=False)
    checks = run_quality_checks(strict_main, audit, extracted)
    LOGGER.info("Wrote strict main-analysis dataset to %s", STRICT_PATH)
    LOGGER.info("Wrote exclusion audit to %s", AUDIT_PATH)
    for key, value in checks.items():
        LOGGER.info("%s=%s", key, value)


if __name__ == "__main__":
    main()
