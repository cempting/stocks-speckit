# Stock Detail Reading Contract

**Authority**: [Feature 019 specification](../spec.md). This contract supersedes the feature 017
detail presentation rules for consolidation annotations and the dual score cards. It does not
supersede feature 017's price-chart rules, contained-list score contract, or screening
consolidation contract.

## What the Detail Shows

On open from Discovery or Find a stock, the detail still shows the feature 017 price and volume
chart, company profile, and latest quarterly history when those results are available. No separate
score action is added.

The former score area shows one "Company score" reading:

- Company name, listing symbol, and financial as-of period when established; otherwise show
  "financial period unavailable" without inferring a period. Keep retrieved-current
  provenance visible when applicable.
- The integer score, strength label, point statement, and non-advisory sentence.
- Every pillar, with counted points and completeness, or "Not counted".
- Each scored component's latest value, unit, period or applicable observation provenance,
  label, and scoring ends, visible without hover and without leaving the detail.
- A source-provided current multiple is labeled "retrieved-current", with its retrieval time
  and any known observation date; an unknown observation date is disclosed rather than inferred
  from the retrieval time or fiscal period.
- Up to five quarterly score points and the integer change, or an explicit unavailable change.
- Score history is not drawn on the price chart.

The detail does not show:

- A peer Total Score card, peer percentiles, or a "Peer comparison" scorecard.
- The "Fundamental pillars" 1–10 card.
- A market-regime card.
- Consolidation shading, brackets, length labels, price-corridor callouts, or the chart text
  "none detected" or "insufficient evidence".
- The reference site's product name, mascot, editorial prose, byline, or trial prompt.

Changing the chart range among 1m, 3m, 6m, 12m, 18m, and 24m does not reveal consolidation
shading and does not change the company score. Changing the selected listing replaces the chart
and the reading before display.

## Layout

The chart and the company-score reading share no pixels and keep at least a 16px gap, or the
reading stacks fully under the chart. This applies at 1440px and 390px. Coverage of any part of
the reading fails. Explanations stay readable without hover and operable by touch. The page does
not require horizontal scrolling. A quarterly series may scroll inside its own visible region.

The period control remains beside the "Price and volume" heading and stacks under that heading
at phone width, as already required by feature 017.

## Failure Isolation

| Failure | Must remain visible | Must not hide |
|---|---|---|
| Company score | Unavailable or error reason | Valid chart, profile, or quarterly history |
| Chart | Chart gap or failure | Valid company score, profile, or quarterly history |
| Profile or quarterly history | Existing limitation or failure | Valid chart or company score |
| Discovery list score | List non-score state | A valid company score on the opened detail |

A company score must not be copied onto a list row. A list Total Score must not be presented as
the company score.

On a failed refresh, an eligible matching last-success result may be displayed for at most 24
hours after retrieval, with a stale label, retrieval time and the failure reason. It is not a
successful refresh or a silently fresh score input. See [the fetching contract](yfinance-fetching.md).

## Discovery List and Find a Stock

- The contained-stock list keeps one peer-cohort Total Score per row and the industry or sector
  context label. It does not show the company score.
- Opening and closing a detail does not clear or replace that list result for the same cohort and
  cutoff while its underlying uses remain permitted. Denied or revoked required uses produce an
  explicit non-score state rather than a retained unauthorized score.
- Find a stock does not calculate a peer score for the removed detail card and does not gain a
  multi-stock score list.
- Except for the contained-stock CAP labels, explicit failed-history presentation and
  FR-028 symbol-equivalence notice in
  [the stock-list and quarantine contract](stock-list-quarantine.md), list chrome, industry
  ticker shortening, breadcrumbs, and Find a stock refresh behavior stay as specified by
  feature 017. That contract also governs the separately approved local quarantine store and
  opt-in operator tab; neither changes the list's peer Total Score for permitted uses.

## Superseded Feature 017 Presentation

The following feature 017 requirements no longer apply to stock detail:

- User Story 2 acceptance scenarios that require consolidation highlights on the detail chart.
- User Story 4 and the functional rules that require the peer scorecard and fundamental pillar
  card to appear together on the detail.
- The detail layout rule that the score area contains those two cards.

These feature 017 requirements remain in force:

- User Story 1 chart content, ranges, colors, and gap handling.
- The Discovery contained-stock list Total Score and its one-cohort fallback rule.
- Screening consolidation pass/fail and evidence states outside the detail chart.
- Company profile, quarterly history, and the prohibition on a market-regime card.
