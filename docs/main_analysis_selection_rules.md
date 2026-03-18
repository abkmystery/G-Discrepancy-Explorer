# Main Analysis Selection Rules

This document defines the strict experiment-level selection policy for `data/processed/g_measurements_main_analysis_strict.csv`.

## Purpose

The strict main-analysis dataset is intended to support trustworthy descriptive statistics and later visualizations without mixing in review-derived values, component-only rows, or unresolved correction conflicts.

## Deterministic inclusion requirements

A row is included in the strict main-analysis dataset only if all of the following are true:

1. `value_traceability == primary_direct`
2. `source_type` is one of:
   - `primary_journal_abstract`
   - `primary_journal_page`
   - `primary_preprint_abstract`
   - `primary_abstract_aggregator`
3. `source_url` is present
4. `quoted_extraction_text` is present
5. `measurement_scope == experiment_level`
6. `normalized_G_value_si` is numeric
7. the row has a single usable total standard uncertainty in SI units
8. the row is not in a correction-conflict family

## Automatic exclusions

The following are always excluded from the strict main-analysis dataset and preserved only in the exclusion audit:

- all `authoritative_review_*` source types
- all `within_paper_component` rows
- all rows lacking a directly usable or explicitly convertible total uncertainty
- all rows in experiment families where an original value exists but the only corrected value is non-primary

## Uncertainty handling

### Included directly

Rows with `uncertainty_type == combined_standard_uncertainty` are included without modification.

### Allowed pipeline conversion

Rows with `uncertainty_type == relative_standard_uncertainty_only_in_abstract` may be included if the primary source explicitly states a relative standard uncertainty in ppm. In that case:

```text
sigma_SI = G_SI * ppm * 1e-6
```

These rows are marked with `combined_by_pipeline = true`.

### Not allowed in Step 1 strict main

Rows with separate statistical and systematic components are excluded unless the source explicitly provides a final combined standard uncertainty or an explicit rule for combining them. The current repository does not have that explicit instruction for the affected rows, so they remain excluded.

## Duplicate and correction policy

Selection is performed by `experiment_group_id`.

### Component rows

If a paper reports internal per-mode, per-fibre, or per-condition values and also reports a paper-level final value, only the paper-level final value may enter strict main.

### Later corrections

If an experiment family contains a later correction row:

- keep the corrected row only if the corrected row is itself `primary_direct` and otherwise satisfies the strict policy
- if the corrected row is not directly primary, exclude both the original and corrected rows from strict main

This rule is applied to avoid mixing an outdated original with a non-primary corrected replacement.

## Fail-loud rule

After all filters are applied, there must be at most one included row per `experiment_group_id`. If multiple rows survive in a group, the pipeline must fail rather than choose heuristically.

## Audit outputs

Every extracted row appears exactly once in `data/processed/g_measurements_exclusion_audit.csv` with:

- inclusion/exclusion status
- the exact reason for inclusion or exclusion
- duplicate-group information when applicable
- correction-conflict information when applicable
- uncertainty and traceability flags

