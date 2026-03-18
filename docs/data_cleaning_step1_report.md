# Data Cleaning Step 1 Report

## Scope

Step 1 rebuilt the main-analysis dataset to a strict experiment-level, primary-direct-only subset and preserved all extracted rows in a row-by-row exclusion audit.

## Starting counts

- extracted rows at start: 34
- legacy main-analysis rows at start: 15

## Final strict counts

- strict main-analysis rows: 9
- excluded rows: 25

## Included strict rows

- `luther_1982_prl`
- `zumberge_1991_prl`
- `bipm_2001_combined`
- `hust_2009`
- `bipm_2013_weighted_mean`
- `lens_2014`
- `uci_2014_unweighted_mean`
- `hust_2018_tos_weighted`
- `hust_2018_aaf_weighted`

## Excluded categories

- `source_type is not an allowed primary source type for the strict dataset`: 18
- `not an experiment-level final value`: 18
- `component-only row`: 14
- `value_traceability is not primary_direct`: 10
- `correction conflict for the experiment group`: 6
- `no_single_usable_total_uncertainty`: 3
- `separate_statistical_and_systematic_components_no_explicit_total`: 2

These counts overlap because a single row can fail multiple rules.

## Important exclusions

- `uwash_2000_original` and `uwash_2000_corrected_review` were both excluded because the experiment has a later correction, but the corrected replacement is not directly primary in the current extracted dataset.
- `jila_2010_original` and `jila_2010_corrected` were both excluded for the same reason.
- `fixler_2007` and `lamporesi_2008` were excluded because the current source records preserve separate statistical and systematic uncertainties without an explicit final combined standard uncertainty.
- `uwup_2002`, `msl_2003`, `uzur_2006`, `hust_1998_original`, and `hust_2005_corrected` were excluded because the current extraction for those experiment-level values is review-derived rather than directly primary.

## What changed from the legacy main-analysis table

- removed all review-derived rows from the strict dataset
- removed all rows that depended on correction summaries rather than directly primary corrected values
- removed all component rows and retained only experiment-level final rows
- replaced the old HUST-18 absolute-uncertainty carryover from review material with a direct pipeline conversion from the primary abstract's explicit relative standard uncertainties

## Remaining unresolved ambiguities

- UWash-00 correction chain: original primary value exists, but the corrected replacement is currently only review-derived in this repo
- JILA-10 correction chain: same issue as UWash-00
- Fixler 2007 and Lamporesi 2008: total uncertainty treatment remains ambiguous in the current source excerpts
- UWup-02, MSL-03, UZur-06, and HUST-98/05: current rows are not strict-primary because the extraction source is review material

## Remaining risks before Step 2

- the strict dataset is intentionally narrower than the full audit table and excludes several historically important experiments
- historical coverage is therefore incomplete until more primary-source extraction work is done
- any later descriptive statistics should use the strict dataset, not the legacy permissive main-analysis table

## Readiness statement

The current strict dataset is ready for trustworthy descriptive statistics on the strict subset itself. It is not yet a complete primary-only historical panel, so Step 2 should treat it as a conservative core dataset while prioritizing primary-source expansion for the excluded experiment families.
