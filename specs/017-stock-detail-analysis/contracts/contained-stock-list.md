# Contained-Stock List Contract

The [021 reset](../../021-company-evidence-reset/spec.md) supersedes the former peer-cohort
score and sector-fallback rules in this contract. The five-column presentation follows
[006](../../006-stock-table-columns/contracts/stock-table.md); Total Score is always
`Unavailable`. The [historical contract](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/contracts/contained-stock-list.md)
records the earlier behavior.

## Chart History

- Row charts use the same verified-listing history boundary as detail and Find a stock.
  A missing company-evidence binding does not hide a row chart.
- Opening a listed stock reuses that row's history when it covers the selected range and
  warm-up; it does not prefetch a second copy.
- The list does not prefetch the 24-month window for every row. A longer detail range may
  request only missing coverage.

## Open Detail Chrome

- Breadcrumbs remain visible and operable while a contained stock is open.
- Do not show the contained-stocks heading, its industry caption, the thumbnail-period
  control, captions beginning with "SOURCE" or "Peer comparison", or the contained-stock
  history refresh button on detail. Retain history errors and continuity warnings;
  page-level Refresh data remains the refresh path.
- Clearing selection restores the contained-stock heading, thumbnail period and list.
  This rule does not apply to sector tapes, industry tapes or Find a stock.

## Responsive Behavior

At 1440px and 390px the unavailable Total Score remains readable without hover, and the
score state does not remove a row chart.
