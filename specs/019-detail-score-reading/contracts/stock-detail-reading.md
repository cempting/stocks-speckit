# Stock Detail Reading Contract

[019](../spec.md) supersedes 017's detail-chart consolidation annotations. The
[021 reset](../../021-company-evidence-reset/contracts/company-evidence-ui.md) supersedes
the company score, its historical series, the peer-score list, and broad quarterly
financial-history display. The [historical contract](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/019-detail-score-reading/contracts/stock-detail-reading.md)
records those former requirements.

## Retained Detail and List Behavior

- On opening from Discovery or Find a stock, retain 017's selected-listing price/volume
  chart, six period controls, colors, gaps and moving averages. Company evidence loads
  automatically and independently under 021.
- The detail does not show consolidation shading, brackets, length labels, corridor
  callouts, or the chart text "none detected" or "insufficient evidence". Screening
  consolidation calculations and their evidence states remain unchanged outside detail.
- Changing chart period does not change the listing or company evidence; changing the
  listing replaces the old listing's chart and evidence before display.
- Preserve the five-column stock list; every Total Score is `Unavailable` under 021. Keep
  CAP Type and other list behavior subject to the
  [stock-list and quarantine contract](stock-list-quarantine.md).
- Retain the prohibition on a market-regime card and on copying the reference site's
  product name, mascot, editorial prose, byline or trial prompts.
- Keep breadcrumbs, industry ticker shortening, Find a stock refresh behavior, explicit
  failed-history states and the FR-028 symbol-equivalence notice under their current owners.

## Isolation and Responsiveness

Chart failures do not hide independently valid company evidence, and company-evidence
failures do not hide the chart. The 021 acquisition contract governs targeted retry and
stale evidence; price-source approvals and the price-fetching contract are unchanged.

At 1440px and 390px, the chart, company evidence, controls, sources and error/retry actions
remain readable and operable without overlap, clipping, page-wide horizontal scrolling or
hover-only disclosure. The period control stays beside the "Price and volume" heading and
stacks below it at phone width. Use real-browser checks; rendering alone is not proof.
