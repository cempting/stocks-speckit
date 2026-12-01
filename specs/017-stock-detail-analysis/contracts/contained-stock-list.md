# Contained-Stock List Contract

**Authority**: [Feature 017 specification](../spec.md), especially FR-018 and FR-019. Data
invariants are in [data-model.md](../data-model.md). Detail behavior is in
[stock-detail-ui.md](stock-detail-ui.md).

This contract covers the Discovery contained-stock list only. Sector tapes and industry tapes are
not score lists. Stock Lookup has no multi-stock score list.

## Cohort

- When the contained-stock list opens, calculate one verified cohort for the complete
  listing-bound member set.
- Apply the industry-first rule once. Use sector fallback only when no verified industry cohort
  exists or industry evidence is insufficient under the existing valid-peer rules.
- Do not use sector fallback to hide an acquisition, processing, source, or provenance failure.
- Every row shows its Total Score from that one result, or every row shows the same explicit
  non-score state. Do not mix cohorts across rows.
- Name the industry or sector context used by the list.
- Do not make a separate score request per row. Paging and sorting reuse the stored result.

## Chart History

- Row charts use the same verified-listing history boundary as detail and Find a stock.
- A missing company-evidence binding does not hide a row chart.
- Opening a listed stock reuses that row's fetched history when it covers the selected range and
  warm-up. It does not prefetch a second copy.
- A list does not prefetch the 24-month window for every row. A longer detail range may request
  only missing coverage.

## Open Detail Chrome

- Breadcrumbs remain visible and operable while a contained stock is open.
- Do not show the contained-stocks heading, its industry caption, the thumbnail-period control,
  any caption beginning with "SOURCE", any caption beginning with "Peer comparison", or the
  contained-stock history refresh button on that detail.
- Keep history load errors and continuity warnings. The page-level Refresh data action remains the
  refresh path.
- Clearing the stock selection restores the contained-stock heading, thumbnail period, and list.
- This rule does not apply to sector tapes, industry tapes, or Find a stock.

## Detail Reuse

- Opening a listed stock reuses the list score when listing, cohort, cutoff, and rules revision
  match.
- A mismatched identity calculates or reuses one cohort for that listing; it does not present the
  old list result as comparable.
- A failed list score is not retried as a successful score merely because detail opens.

## Responsive Behavior

- Total Score and its industry or sector label remain readable at 1440px and 390px.
- A missing score does not remove the row chart or require hover to discover the reason.
