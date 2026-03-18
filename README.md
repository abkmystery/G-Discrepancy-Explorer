# G-Discrepancy-Explorer

`G-Discrepancy-Explorer` is a reproducible research project about a narrow question in precision metrology:

**Do published measurements of the Newtonian gravitational constant, `G`, agree within their quoted uncertainties?**

The repository keeps a full extraction audit, but the current scientific story is built from a strict primary-only core dataset in [data/processed/g_measurements_main_analysis_strict.csv](data/processed/g_measurements_main_analysis_strict.csv).

## Key findings

- Strict dataset size: `9` experiment-level measurements
- Reduced chi-square: `13.381852`
- Birge ratio: `3.658121`
- Chi-square p-value: `1.53e-19`
- Measurements with `|z| > 2`: `6 of 9`
- Most influential leave-one-out measurement: `hust_2018_tos_weighted`

These values indicate that the strict subset of published measurements is **not statistically consistent** within the quoted standard uncertainties. The result suggests unresolved systematics and/or underestimated uncertainties at the between-experiment level, but it does not identify a cause.

## What the project explores

This repository assembles published `G` measurements, documents source quality and exclusion logic, and computes a conservative statistical consistency analysis. The emphasis is on traceability, reproducibility, and cautious interpretation.

## Strict dataset

The project now distinguishes between:

- the full extracted audit table: `data/extracted/g_measurements_extracted.csv`
- the strict scientific core dataset: `data/processed/g_measurements_main_analysis_strict.csv`

The strict dataset includes only:

- experiment-level final values
- `primary_direct` rows
- one row per experiment group
- rows with usable numeric SI values and usable total uncertainties

## Example plots

The most useful figures for the current strict analysis are:

- forest plot: `results/figures/forest_plot_sorted.png`
- normalized residuals: `results/figures/normalized_residuals.png`
- leave-one-out influence: `results/figures/leave_one_out_influence.png`
- chi-square diagnostic: `results/figures/chi_square_diagnostic.png`

![Forest plot](results/figures/forest_plot_sorted.png)
![Normalized residuals](results/figures/normalized_residuals.png)
![Chi-square diagnostic](results/figures/chi_square_diagnostic.png)

## How to run

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Rebuild the full strict workflow from the curated extraction table:

```bash
python -m src.extraction.build_extracted_dataset
python -m src.cleaning.build_strict_main_analysis
python -m src.analysis.strict_analysis
python -m src.analysis.statistical_consistency
```

Launch the app:

```bash
python -m streamlit run src/app/streamlit_app.py
```

## Dataset description

Important files:

- `data/processed/g_measurements_main_analysis_strict.csv`: strict primary-only core dataset
- `data/processed/g_measurements_exclusion_audit.csv`: row-by-row inclusion and exclusion audit
- `results/tables/clean_summary_statistics.csv`: descriptive strict-analysis statistics
- `results/tables/statistical_consistency_summary.csv`: chi-square consistency interpretation
- `results/interpretation/scientific_summary.md`: concise scientific interpretation
- `paper/draft_paper.md`: minimal paper draft

## Interpretation boundary

This repository supports a statistical statement about inconsistency in a strict subset of published measurements. It does **not**:

- solve the `G` discrepancy
- identify the cause of the disagreement
- prove any experiment is wrong
- support a claim of new physics
