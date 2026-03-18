# Methodology

## Scope

This repository collects published measurements of the Newtonian gravitational constant `G` and organizes them into two layers:

- an extracted layer that preserves quoted source text and traceability metadata
- a processed layer that normalizes values into SI form for plotting and summary statistics

Rows are included only when a reported value can be tied to a real source URL and a quoted snippet.

## Data model

The extraction dataset stores:

- bibliographic metadata
- the extraction source URL
- the primary publication URL when the extraction source is a review
- the quoted text used to justify the row
- measurement-family metadata
- flags for component rows, superseded rows, and later corrections

The processed dataset adds:

- `normalized_G_value_si`
- `normalized_uncertainty_si`
- `relative_uncertainty_ppm`
- deviation from the CODATA 2022 reference value

## Main-analysis datasets

The repository now distinguishes between:

- the legacy permissive main-analysis table, kept for backward compatibility
- the strict main-analysis table, `data/processed/g_measurements_main_analysis_strict.csv`, which should be used for research-grade descriptive statistics

The strict table applies deterministic rules:

- only `primary_direct` rows are eligible
- review-derived rows are excluded from strict main
- component rows are excluded from strict main
- unresolved correction conflicts exclude the affected experiment family from strict main
- separate statistical/systematic uncertainties are not combined unless the source treatment is explicit enough to justify it

## CODATA reference

Deviation plots use the NIST CODATA 2022 recommended value:

- `G = 6.67430e-11 m^3 kg^-1 s^-2`
- standard uncertainty `1.5e-15 m^3 kg^-1 s^-2`

Source: [NIST CODATA page](https://physics.nist.gov/cgi-bin/cuu/Value?bg=)

## Formulas

Let each included measurement be `x_i` with standard uncertainty `sigma_i`.

Weighted mean:

```text
w_i = 1 / sigma_i^2
x_w = sum(w_i x_i) / sum(w_i)
u(x_w) = sqrt(1 / sum(w_i))
```

Unweighted mean:

```text
x_bar = (1 / n) sum(x_i)
```

Chi-square against the weighted mean:

```text
chi^2 = sum(((x_i - x_w) / sigma_i)^2)
```

Reduced chi-square:

```text
chi^2_red = chi^2 / (n - 1)
```

Birge ratio:

```text
R_B = sqrt(chi^2_red)
```

Residuals:

```text
r_i = x_i - x_w
z_i = r_i / sigma_i
```

CODATA deviation in ppm:

```text
ppm_i = ((x_i - x_CODATA) / x_CODATA) * 10^6
```

## Leave-one-out sensitivity

For each main-analysis row, the code recomputes the weighted mean after dropping that row once. The resulting shift in the weighted mean is reported in SI units and ppm.

## What is not done

- no random-effects model is used by default
- no hidden-systematics model is fit
- no attempt is made to infer "true" apparatus biases
- no claim is made that the discrepancy is solved
- no review-derived rows are mixed into the strict main-analysis dataset
