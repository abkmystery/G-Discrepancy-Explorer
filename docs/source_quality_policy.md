# Source Quality Policy

This project follows a strict source policy.

## Core rules

- Only real sources are allowed.
- No fabricated values, uncertainties, citations, authors, or URLs.
- Every row must carry a source URL and quoted extraction text.
- If a value cannot be verified from a real source, it is excluded.

## Preferred source order

1. Primary journal abstract or journal HTML page
2. Primary preprint abstract or openly mirrored author version
3. Authoritative abstract aggregator or official institutional mirror
4. Authoritative review or review table, only when needed and clearly labeled

## Traceability labels

Rows use a `value_traceability` field to distinguish:

- `primary_direct`
- `authoritative_review_narrative`
- `authoritative_review_table`
- `authoritative_review_component`
- `authoritative_review_correction`

## Quote retention

Each row preserves:

- the quoted text used during extraction
- a location note such as `Abstract`, `Table 3`, or a named subsection

## Confidence labeling

Rows are labeled with an extraction confidence value. In this repository the current values are predominantly `high`, but warning flags still distinguish rows that depend on later corrections or review-derived components.

## Exclusion criteria

Rows are excluded when:

- the source could not be verified
- the measurement claim is only described vaguely
- the uncertainty is missing and cannot be safely recovered
- the item is a proposal or feasibility study rather than a reported measurement
- a later paper is merely a duplicate republication of the same value with no new measurement

## Main-analysis policy

The main statistical analysis prefers one experiment-level row over multiple internal component rows from the same paper. Component rows are kept for audit, but they do not automatically enter the main weighted-mean calculation.

