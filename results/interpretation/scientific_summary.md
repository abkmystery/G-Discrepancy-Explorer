# Scientific Summary

## Plain English explanation

### What does reduced chi-square mean?

Reduced chi-square compares the observed spread of the strict-dataset measurements with the spread that would be expected from their quoted standard uncertainties. A value near 1 suggests the measurements are statistically consistent with those uncertainties. A value far above 1 indicates that the measurements scatter more than expected.

### What does Birge ratio mean?

The Birge ratio is the square root of reduced chi-square. It provides a compact way to summarize how much the observed scatter exceeds the expectation from the quoted uncertainties. Values above 1.5 suggest strong tension, and values above 2 suggest severe inconsistency.

## Actual result interpretation

- Number of strict measurements: 9
- Degrees of freedom: 8
- Chi-square: 107.054818
- Reduced chi-square: 13.381852
- Birge ratio: 3.658121
- Chi-square p-value: 1.532774e-19
- Interpretation flag: `strong_tension`

For this strict dataset, the measurements do **not** appear statistically consistent within their quoted uncertainties. The reduced chi-square is far above 1, the Birge ratio is above 2, and the chi-square p-value is very small. Under the thresholds used here, that corresponds to **severe inconsistency**.

## Key findings

- Maximum absolute normalized residual: 6.010206
- Count of measurements with |z| > 2: 6
- Measurements with |z| > 2: bipm_2001_combined, bipm_2013_weighted_mean, hust_2009, hust_2018_tos_weighted, lens_2014, luther_1982_prl
- Most influential leave-one-out measurement: hust_2018_tos_weighted
- Top three leave-one-out influences: hust_2018_tos_weighted, bipm_2013_weighted_mean, hust_2018_aaf_weighted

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
