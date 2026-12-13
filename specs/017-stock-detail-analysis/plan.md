# Implementation Plan: Stock Detail Analysis

The retained scope is the selected-listing chart, technical screening and Discovery
ticker/detail presentation specified in [017](spec.md), the
[detail UI contract](contracts/stock-detail-ui.md), and the
[consolidation contract](contracts/consolidation-windows.md). The historical plan is
[available at the pre-reset revision](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/plan.md).

## Boundaries

- Reuse the existing verified-listing history, provider, cache and selected-range state;
  chart history does not require an issuer association. Load only missing selected-range
  and moving-average warm-up coverage.
- Preserve the six selectable ranges, adjusted price/volume presentation, moving averages,
  chart gap behavior, ticker-box labels and contained-list navigation.
- Use the industry-range window detector for screening, with the exact evidence and
  longest-checkable-window rules in its contract. [019](../019-detail-score-reading/spec.md)
  removes consolidation annotations from detail.
- Company evidence and financial-score retirement follow
  [021](../021-company-evidence-reset/plan.md); do not implement the former pillar or peer
  score requirements. Preserve price-source authorization and reviewed issuer identity.
- Existing Python/Streamlit dependencies and application boundaries remain; no new provider,
  service, root tab or durable store is introduced by this reconciliation.

## Verification

Use focused, synthetic offline chart and screening tests, followed by applicable existing
regressions. A human browser check at 1440px and 390px remains open as
[T012](tasks.md). Do not treat historical automated checkpoints or this documentation
reconciliation as current browser or 021 acceptance.
