# Stock Table Contract

Feature [006](../spec.md) owns the contained-stock table. Its financial-score behavior is
superseded by [021](../../021-company-evidence-reset/spec.md).

## Visible Columns

Show exactly: Price chart + 50 MA, Volume chart, Ticker, CAP Type and Total Score. The ticker
button includes ticker above the full wrapping company name; its ticker font is at least twice
the name's size under [015](../../015-dedicated-stock-lookup/spec.md). Name, instrument ID and
resolution remain internal metadata. Preserve chart geometry, independent chart evidence,
unresolved-placeholder identity and the discoverable table-local scrolling required at phone
widths.

## CAP Type

| Evidence | Display |
|---|---|
| Current eligible USD capitalization >= $50B | `XL` |
| Current eligible USD capitalization >= $10B and < $50B | `L` |
| Current eligible USD capitalization >= $2B and < $10B | `M` |
| Current eligible USD capitalization > $0 and < $2B | `S` |
| Missing, invalid, stale, non-positive, unloaded, failed, or placeholder evidence | `Unavailable` |

The value must be bound to the verified listing, with USD denomination established as
specified by [019](../../019-detail-score-reading/spec.md); labels match ticker font size.
Do not silently assign a category or introduce a hidden request. The replacement path for
capitalization after retirement of score-cohort loading requires resolution in 021 planning;
the documentation reset does not claim that migration is implemented.

## Total Score and Chart Evidence

Every Total Score cell displays `Unavailable`; do not compute or reuse a financial aggregate
or substitute a technical score. Retain the price chart, its insufficient-moving-average
disclosure, the volume chart and its unavailable/insufficient disclosure.

Do not restore separate Observed, Chart Status, component-score, Score Status, Name or price
columns. Catalog changes reconcile invalid selections and preserve valid independent evidence
without implicit loading. On reviewed 012 adoption, effective descendant membership
deduplicates instruments.

## Acceptance Evidence

Tests cover capitalization boundaries, unavailable states, exact column order, no hidden
loads, chart disclosures, placeholder identity, and `Unavailable` in every Total Score row.
Validate affected table behavior in a real browser at 1440px and 390px.
