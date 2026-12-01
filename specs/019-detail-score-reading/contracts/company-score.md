# Company Score Contract

**Authority**: [Feature 019 specification](../spec.md). This contract replaces the detail-only
1–10 pillar-card calculation. It does not replace feature 014 peer formulas or the Discovery list
Total Score.

The score function is pure. It accepts prepared facts and returns a reading. It does not fetch
market data, read session state, or render UI.

## Inputs

- A current fact map for the selected listing. Percent facts are percent points, not ratios.
- An eligible source-provided current multiple may enter the current fact map even when its
  observation date is unknown. Its displayed component must say "retrieved-current", show its
  actual retrieval time, and state that the observation date is unknown when applicable.
  Retrieval time must not be presented as the observation date or as the fiscal period.
- Optional earlier fact maps, one per loaded fiscal quarter, oldest to newest. Each map carries
  only facts known for that quarter.
- Valuation facts are included in a historical map only when their observation date is on or
  before that quarter's end and their historical availability is established. A current
  snapshot's retrieval date, a fiscal period end, or a nearby chart close alone is not proof.
- The acquisition amendment may add bounded selected-source requests for the active stock;
  evidence is subject to [the fetching contract](yfinance-fetching.md). The score stays pure.

Absent keys mean the component is missing. The function must not infer a key from another
company or from today's price.

## Budgets and Components

| Pillar | Budget | Scored components |
|---|---:|---|
| Quality | 30 | Gross margin, operating margin, net margin, return on capital |
| Growth | 20 | Revenue growth, diluted-EPS growth, EPS consistency |
| Cash flow | 10 | Free-cash-flow margin, one cash-flow sign |
| Stability | 10 | Debt-to-equity, current ratio, interest cover |
| Valuation | 10 | P/E, P/S, EV/EBITDA, FCF yield |
| Ownership | 15 | Insider ownership percent |
| Dividends | 10 | Dividend yield, payout |

Return on capital uses return on equity when present, otherwise return on invested capital.
EPS consistency is the share of comparable year-over-year diluted-EPS growth pairs among the
latest two to eight loaded pairs. Fewer than four comparable pairs leaves it missing. A pair
counts as growth only when the later diluted EPS is greater than the earlier one.

The cash-flow sign uses free cash flow when that value is present, otherwise operating cash flow.
Positive scores full points. A non-positive reported value scores 0. If neither value is present,
the sign component is missing.

## Ends

The first number scores 0 and the second scores the component's full points, except where marked
reversed:

- Gross margin 0% to 70%. Operating margin 0% to 30%. Net margin 0% to 20%.
- Return on capital 0% to 30%.
- Revenue growth and diluted-EPS growth −10% to 35%.
- EPS consistency 0 of the comparable pairs to all of them.
- Free-cash-flow margin −10% to 25%.
- Current ratio 0.6 to 2.5. Interest cover 1x to 8x.
- FCF yield 0% to 8%. Insider ownership 0% to 10%. Dividend yield 0% to 6%.
- Reversed: debt-to-equity 2.0 to 0.2. P/E 55 to 8. P/S 10 to 1. EV/EBITDA 30 to 8. Payout 90%
  to 25%.

Values at or beyond an end stay at 0 or full points. A reported zero is scored when its component
is otherwise countable. It is not treated as missing.

## Exclusion

- A missing component is omitted. It is not scored as zero.
- P/E is not meaningful when earnings are missing or non-positive. It is omitted.
- Ownership is not counted when insider ownership is absent.
- Interest cover is omitted when absent. Stability can still be counted from its other facts.
- Dividends are not counted for an explicit non-payer, or when neither eligible dividend yield
  nor eligible payout is positive. Otherwise score both eligible components, including a reported
  zero yield with a positive payout; the zero is not missing and receives its defined low-end score.
- A pillar with no scored component is not counted and is omitted from the denominator.
- If no pillar is counted, the reading is unavailable. The score is absent, not 0.

Available components in a counted pillar share that pillar's nominal budget equally. Their exact
points sum to the pillar's exact earned points.

## Rounding, Labels, and Statement

Half up means a non-negative value whose fractional part is exactly .5 rounds away from zero.
Do not use banker's rounding.

- Displayed pillar points and displayed earned points are exact sums rounded half up.
- The score is `round_half_up(100 * exact_earned / counted_budget)`.
- Labels use exact shares before display rounding: below 40% Weak, 40% up to 60% Mixed, 60% up
  to 80% Good, 80% or more Strong. Uncounted pillars are "Not counted".
- The statement uses the displayed earned integer, the counted budget, and the score.

The non-advisory sentence names every strongest counted pillar and every weakest counted pillar
by exact earned share. It states that the reading describes reported facts and is not a
recommendation. It does not predict price, a breakout, or a return.

## History

Apply the same rules to each loaded quarter. Omit quarters with no counted pillar. Return at most
five scoreable quarters, oldest to newest. The change is the newest score minus the oldest shown
score. One scoreable quarter leaves the change unavailable. Historical valuation must not be
filled from a later snapshot.
