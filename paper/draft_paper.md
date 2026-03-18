# Statistical Consistency Analysis of Published Measurements of the Gravitational Constant

## Abstract

Published measurements of the Newtonian gravitational constant, `G`, have long shown more scatter than would be expected from a tightly consistent metrological dataset. This project analyzes a strict, primary-only subset of published measurements assembled with explicit traceability rules and row-level exclusion auditing. Using standard descriptive tools including the weighted mean, chi-square, reduced chi-square, Birge ratio, normalized residuals, and leave-one-out influence checks, the strict dataset shows clear statistical inconsistency. In the current subset, the reduced chi-square is substantially larger than 1, the Birge ratio is well above 2, and several measurements have normalized residuals with magnitude greater than 2. These results suggest that the quoted uncertainties do not fully account for the between-experiment spread in this subset, or that unresolved systematic effects remain. The analysis is descriptive only and does not identify a cause or support any claim of new physics.

## 1. Introduction

The Newtonian gravitational constant `G` sets the strength of gravitation in Newton's law and remains one of the more difficult fundamental constants to measure precisely in the laboratory. The difficulty arises because gravitational forces between laboratory masses are weak and the experiments are sensitive to geometry, calibration, metrology, material properties, alignment, and other systematic effects.

The long-known metrology problem is not that `G` lacks measurements, but that published values do not always agree within their quoted uncertainties. This project addresses that question in a narrow statistical sense: for a strict subset of directly traceable published measurements, does the observed scatter look consistent with the quoted standard uncertainties?

## 2. Data and Selection Criteria

The analysis uses `data/processed/g_measurements_main_analysis_strict.csv` as the sole dataset. That file is derived from a larger extraction table, but only rows meeting strict criteria were retained:

- experiment-level final values only
- `primary_direct` traceability only
- directly traceable source URL and quoted extraction text required
- one row per experiment group
- no review-derived rows in the strict set
- no component-only rows when a final paper-level result exists
- no unresolved original-versus-corrected conflicts

This strict policy reduces coverage but improves interpretability. The resulting dataset is small, but fully auditable and reproducible from committed scripts and tables.

## 3. Methods

The analysis uses standard descriptive statistics. For measurements `x_i` with quoted standard uncertainties `sigma_i`, the weighted mean is computed with inverse-variance weights, `w_i = 1 / sigma_i^2`. The uncertainty of the weighted mean is `sqrt(1 / sum(w_i))`. The chi-square statistic is computed relative to the weighted mean, and the reduced chi-square is `chi^2 / (n - 1)`. The Birge ratio is the square root of the reduced chi-square.

Residuals are defined as `r_i = x_i - x_w`, where `x_w` is the weighted mean, and normalized residuals are `z_i = r_i / sigma_i`. Leave-one-out calculations recompute the weighted mean after removing each measurement once, to identify which rows most strongly affect the pooled estimate.

## 4. Results

The strict dataset contains 9 measurements. The weighted mean is `6.674368162959e-11 m^3 kg^-1 s^-2` and the standard uncertainty of that weighted mean is `4.603521e-16 m^3 kg^-1 s^-2`. The chi-square is `107.054818` with `8` degrees of freedom, giving a reduced chi-square of `13.381852`, a Birge ratio of `3.658121`, and a chi-square p-value of `1.53e-19`.

These diagnostics indicate that the strict dataset does not behave like a statistically consistent set of measurements under the quoted uncertainties. Six of the nine measurements have `|z| > 2`, and the largest absolute normalized residual is `6.010206`. The forest plot, CODATA deviation plot, normalized residuals chart, and leave-one-out influence plot in `results/figures/` make this pattern visually clear without requiring stronger causal interpretation.

## 5. Discussion

Within this strict subset, the inconsistency is too large to be dismissed as ordinary fluctuation around a common value under the quoted uncertainties. The result is consistent with a situation in which the effective between-experiment spread is larger than the uncertainty accounting captured in the individual papers.

Possible explanations include underestimated uncertainties, unresolved systematic effects, or method-dependent sensitivities that are not fully represented by the reported standard errors. The present analysis does not distinguish among those possibilities. It only shows that the strict subset is statistically incompatible with a simple picture of mutually consistent measurements governed entirely by the quoted uncertainties.

## 6. Limitations

The strict dataset is intentionally small. Several historically important measurements remain outside the strict set because they are currently review-derived, component-only, or entangled with correction-chain ambiguity. This project does not introduce new measurements, re-run any original apparatus, or re-derive uncertainty budgets from first principles. It is therefore not a replacement for experimental metrology.

The analysis is also intentionally limited to descriptive statistics. No random-effects model, hidden-systematics model, or causal mechanism is proposed here.

## 7. Conclusion

For the current strict, primary-only subset of published `G` measurements, the observed spread is not statistically consistent with the quoted standard uncertainties. The result is best read as evidence of substantial between-measurement tension in the published literature, not as evidence for new physics and not as a claim that any single experiment is invalid.

