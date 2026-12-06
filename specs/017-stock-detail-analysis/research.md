# Stock Detail Analysis Research

## Decisions

### Extend the current stock-detail surface

**Decision**: Add range selection and additional chart/fundamental coverage to the existing detail
workflow. Keep existing identity, chart, moving-average status, peer scorecard, navigation, and
explicit failure safeguards. Profile and quarterly history load with detail rather than through a
separate evidence button.

**Rationale**: `render_stock_detail(...)` already composes verified listing identity, chart,
scorecard, and financial/research evidence. `build_stock_chart_evidence(...)` already truncates
history at the requested cutoff and reports available, insufficient, or unavailable moving
averages. `build_sector_chart(...)` already renders price, available averages, and aligned volume
in a vertically combined chart. The gap is coverage and user control: the renderer currently
shows at most 260 sessions, and no stock-detail range selector exposes the requested six horizons.

**Alternatives considered**: Create a second detail page, add a separate price/volume chart, or
recompute existing moving averages in the UI. These duplicate current behavior and weaken the
typed-data boundary.

### Request history for the selected range plus validated warm-up

**Decision**: Keep history retrieval behind the verified selected-listing loader, triggered by
opening detail or changing the selected chart range. Request only the selected chart range plus
the earlier completed sessions needed for the moving averages and detector; reuse a sufficient
cached history when users change periods. Expand the current 550-calendar-day request limit as
necessary for longer ranges. Keep refresh targeted. Company profile and quarterly history load
with detail through their own evidence path, not through this chart request.

**Rationale**: A 24-month visible window needs more than the current 550-calendar-day ceiling in
many cases. A 150-session moving average requires earlier observations than the visible range.
More importantly, the existing consolidation contract requires a preceding 252 valid BandWidth
observations, each with a 20-session window: detecting an interval at the first visible date can
require 271 valid prior sessions. Gaps, recent listings, and provider limits remain explicit
insufficiency rather than reasons to shorten the declared warm-up.

**Alternatives considered**: Keep a separate initial history-load button (does not meet the
clarified detail-open behavior), fetch the full available history on every rerun, assume 550
calendar days covers 24 months and all warm-ups, or calculate indicators only from the visible
window. These choices either require unnecessary user actions, waste requests, or produce
incomplete/incorrect overlays.

### Reuse the stock-chart evidence and extend its source contract for consolidation

**Decision**: Keep simple moving-average calculations and availability states in
`StockChartEvidence`. Keep the consolidation algorithm owned by feature 001 and pass its typed
interval result to the detail chart. Extend the normalized daily-history contract to carry
adjusted OHLC plus comparable volume only when verified provider observations are available.
Never infer open, high, or low from close; if required fields are missing, consolidation is
insufficient.

**Rationale**: Feature 001's `quiet-sideways-v1` contract derives trend strength, volatility, and
the corridor from an instrument's own adjusted OHLC and volume. The current stock history contract
contains close and volume, which is not enough to compute true range, ATR, ADX, or observed
high/low corridor bounds. The feature 001 contract additionally requires cutoff isolation,
contiguous-session warm-up, explicit gaps, and non-predictive annotations.

**Alternatives considered**: A close-only range, a universal percentage corridor, fixed-duration
consolidation labels, or a duplicate stock-detail detector. Each conflicts with the existing
heuristic or misstates the available evidence.

**Superseded on 2026-11-17**: The accepted clarification replaces `quiet-sideways-v1`
everywhere, including screening. The current decision follows.

### Replace the shared detector with industry-range windows

**Decision**: Replace `quiet-sideways-v1` with one new versioned rule,
`industry-range-windows-v1`, in the shared consolidation domain. Do not keep the ADX,
BandWidth, or volume rule as an alternate path. Evaluate six calendar windows ending at the
latest completed session on or before the cutoff: 1 week, 1 month, 3 months, 6 months, 1 year,
and 1.5 years. A window qualifies only when both its high-low range and absolute net close
change, each as a percent of its own high-low midpoint, are at or below the verified industry's
median high-low range percent for that same window. The chart shows every qualifying window.
The screening flag is true only when the longest window that can actually be checked qualifies.

**Rationale**: The clarification rejected fixed percentages, the stock's own volatility, a sector
fallback, and any predicted breakout length. Using the industry median keeps the range
appropriate to the industry while remaining deterministic and cutoff-isolated. The longest
checked window is the shared screening decision; shorter qualifying windows remain historical
chart evidence.

**Alternatives considered**: Keeping `quiet-sideways-v1` for screening while using the new rule
only on the chart; using the stock's own median when its history is long; using one fixed
percentage; falling back to the parent sector; and estimating how long a later breakout may
last. All were rejected in clarification.

### Load industry history through the existing daily-history cache

**Decision**: The pure detector receives completed adjusted history and a median for each
window. The application layer computes those medians from the verified industry cohort,
including the selected stock when its window is computable, using the existing minimum of five
valid peers. It loads member history through the current `fetch_daily_history` cache, once per
industry node, membership revision, cutoff, and detector version. The request spans the 1.5-year
window, not the retired 271-session warm-up and not the 24-month chart option.

**Rationale**: Stock Lookup often has only the selected stock in cache. A cache-only median
would make the new rule insufficient for ordinary single-stock use. Reusing the cached provider
path avoids a new provider and a new persistence store.

**Alternatives considered**: Reading only the current cache, prefetching every sector, or adding
a market-data provider. None is necessary for the accepted rule.

### Score fundamentals on a separate fixed 1–10 pillar card

**Decision**: Add a pure pillar score beside the unchanged peer Total Score. Its six pillars
are Quality, Growth, Cash flow, Stability, Valuation, and Dividends. Each available component
uses a straight line between the fixed ends in FR-020, and values outside those ends stay at 1
or 10. Missing facts are excluded and shown in completeness. Each displayed score has its
explanation and both threshold ends in secondary text beside it. Dividend yield and payout are
included only when the already selected source provides them; the current evidence path does not,
so that pillar is unavailable without adding a fetch.

**Rationale**: The clarification asked for the stockfinder-style pillar card without replacing
feature 002's peer score and without adding Analyzer's market-regime card. A visible threshold is
required because hover-only help would hide an essential explanation.

**Alternatives considered**: Replacing the peer Total Score, adding a market-regime card,
scoring against peer percentiles, and putting thresholds only in a tooltip. All conflict with
the accepted spec or the constitution.

### Reuse the verified quarterly evidence path and extend explicit row mappings

**Decision**: Continue using the current selected yfinance source, verified issuer-association
gate, `FundamentalBundle`, quarterly financial/cash-flow/balance-sheet tables, evidence
provenance, and explicit partial/failure states. Add only explicit row mappings required for cash
and equivalents, total debt, shareholders' equity, and shares outstanding when the selected
source provides them. Keep historical archive evidence on its existing path.

**Rationale**: `FundamentalRequest` already supports quarterly four-to-eight-quarter requests.
The existing bundle carries profile, market capitalization/date, issuer identity, currency, and
quarterly statement tables. The current row mapping already covers revenue, gross/operating
income, EBIT, net income, diluted EPS, operating cash flow, capex, FCF, total assets, and current
liabilities. The missing balance-sheet and share-count rows must be mapped deliberately. The
company-evidence loader already enforces issuer continuity, source assessment, provenance, and
partial/error reporting.

**Alternatives considered**: Fetch profile data from a second website, attach facts by matching
ticker/name alone, use scraped company pages, or replace missing data with estimates. These
conflict with the provider and identity safeguards and could silently attach another issuer's
facts.

### Preserve established metric definitions and isolate new ratio context

**Decision**: Reuse feature 002's defined gross margin, operating margin, sales YoY, diluted-EPS
YoY, FCF margin, and ROCE semantics. For new history-only context, define net margin as quarterly
net income divided by quarterly revenue, current ratio as quarter-end current assets divided by
current liabilities, and debt-to-equity as quarter-end total debt divided by shareholders'
equity; require compatible dates, currency, and valid denominators. Do not feed any added ratio
into peer percentiles or the existing scorecard.

**Rationale**: Existing raw metrics and score components have separate, approved ownership and
definitions. The additional ratios provide profit, liquidity, and leverage context without
changing score meaning. The quarterly observation data model distinguishes reported values,
derived values, fiscal basis, publication/observation dates, and unavailable reasons.

**Alternatives considered**: Reusing current market multiples as quarterly metrics, deriving
ratios from incompatible statement periods, or treating a peer percentile as an absolute
financial-health threshold. These imply unsupported comparability or alter existing score
semantics.

### Keep valuation multiples as dated, optional snapshots

**Decision**: Display P/E, P/S, EV/EBITDA, or FCF yield only when source values and inputs have
compatible dates and currencies, and label them as latest valuation context rather than quarterly
operating history. Otherwise show them as unavailable or omit the unsupported value.

**Rationale**: Current company market capitalization and profile data are not a verified historical
market-value series. Existing score research also identifies unavailable publication vintages or
matching dated market capitalization as a reason not to fabricate point-in-time peer values.

**Alternatives considered**: Apply today's market capitalization to past quarters or imply
historical comparability from an undated current profile. Both introduce look-ahead or misleading
valuation context.

### Use the existing Streamlit and test architecture

**Decision**: Keep the six range choices in the existing stock detail with a namespaced,
session-local selection; use the existing chart renderer and native UI patterns. Test calculation
and provider normalization with deterministic fixtures, then verify the complete stock-detail
flow at 1440px and 390px.

**Rationale**: The application already uses Python 3.12, Streamlit, Altair, pandas, a typed market
data package, pytest/AppTest, Ruff, and strict Pyright. The constitution requires phone/desktop
browser checks for UI work and bars extra navigation frameworks, data providers, and unmeasured
optimizations.

**Alternatives considered**: Add a charting dependency, create parallel mobile/desktop widgets,
or rely on AppTest alone for responsive acceptance. None is needed and the last does not prove
browser layout or touch/keyboard access.

### Use one verified-listing history path for list, lookup, and detail

**Decision**: Ordinary chart history uses one listing-oriented request in
`application/load_stock_history.py`. It takes the verified catalog listing, provider symbol,
cutoff, and requested window, then calls the existing `fetch_daily_history` and cache identity.
It does not require a company-evidence or issuer-continuity binding. Discovery list charts,
Discovery detail, and Stock Lookup stop using separate fetch paths for the same listing.
`bootstrap.load_selected_stock_history` remains the continuity-aware research loader and is not
the chart owner.

**Rationale**: List charts already call `fetch_daily_history` by catalog symbol
(`discovery_page.py`). Detail and Find a stock call `load_selected_stock_history`
(`bootstrap.py`), which returns empty history when no active issuer association exists. That
split hides a valid chart and makes the same listing behave differently by entry path. The
provider cache key is already provider, symbols, dates, interval, and adjusted basis, so a shared
request can reuse a list fetch in detail when the window is covered.

**Alternatives considered**: Keep the issuer binding as a chart prerequisite (contradicts the
clarification), add a second cache, or leave the list on a direct provider call and only change
detail. The last option preserves the compatibility bug the clarification was meant to remove.

### Calculate one list cohort and reuse it

**Decision**: When the Discovery contained-stock list opens, calculate one verified cohort for
the complete listing-bound member set. Apply industry-first scoring and sector fallback once to
that list. Show each row's Total Score from that result, and reuse the result in detail when
listing, cohort, cutoff, and rules revision match. Stock Lookup scores only its selected listing.
Sector and industry tapes are not score lists.

**Rationale**: The list currently reads `_SCORES_KEY` but does not calculate a cohort on open, so
rows show `Not loaded`. Detail then calls `score_selected_stock` per selected stock, and that call
runs before chart rendering. One list calculation removes repeated requests and keeps every row on
the same percentile population.

**Alternatives considered**: Score each row independently, prefetch a second chart copy for detail,
or blend an industry score with a sector score. Each violates FR-019 or makes cohorts
incomparable.

### Load profile and quarterly history with detail, without blocking the chart

**Decision**: Opening verified detail requests or reuses the company profile, market
capitalization, and latest quarterly bundle when a reviewed issuer association exists. Remove the
"Load financial evidence" action as a prerequisite. If no association exists, or identity
verification fails, profile and quarterly evidence are explicitly unavailable and are not attached.
A verified issuer's profile-field failure does not hide that issuer's valid quarters, and a
quarterly failure does not hide a valid profile. The 2026-11-17 clarification makes the rule
symmetric: a chart, score, profile, or quarterly failure stays explicit and does not hide a valid
result from any of the other three.

**Rationale**: The requested raw quarterly fields are already mapped in the yfinance fundamentals
adapter. The remaining defect is the manual gate in `stock_detail.py` and the chart loader's
dependence on the same issuer binding. Identity checks from feature 011 still prevent attaching
another issuer's facts.

**Alternatives considered**: Auto-load financial facts with no issuer check, keep the manual
button, discard the whole financial bundle when one statement fails, or let a chart or score
exception omit the other sections. The first is unsafe. The others contradict the accepted
clarifications.

### Execute implementation with parallel lightweight agents

**Decision**: Implement the functional scope and the refactor as disjoint lightweight-agent slices.
Wave 1 owns `load_stock_history.py`, `score_industry.py`, and `load_company_evidence.py`
separately. Wave 2 owns one workflow or presentation file each. Wave 3 is one verification agent.
Do not assign the feature to one heavyweight model. Use a heavier model only after one lightweight
attempt fails on a real cross-file conflict. Add no agent runtime to the application.

**Rationale**: The requested execution model matches the file boundaries above. Parallel edits to
`discovery_page.py` would conflict, so workflow wiring stays in a later wave.

**Alternatives considered**: One heavyweight agent for the whole feature, or parallel agents
sharing workflow files. The first is unnecessary, and the second creates merge conflicts without
improving the design.

### Use verified industry-first, sector-fallback scoring

**Decision**: Build the selected stock's industry cohort from active reviewed catalog memberships
and hierarchy. Reuse the existing score calculation and evidence rules. Use the industry score
when its complete Total Score is available. If no verified industry cohort exists, or its result
is insufficient because the existing minimum valid-peer evidence rules are not met, evaluate the
containing verified sector cohort and label that broader context. Do not use fallback to mask
acquisition/processing errors or source/provenance unavailability. Keep one cohort context for the
scorecard; preserve per-metric and per-block states and do not mix percentiles across industry and
sector. A sector result uses the same formulas and rules revision but a distinct comparison level,
verified node, complete cohort fingerprint, and cache identity. If the selected group cannot
produce a complete score, show its existing unavailable/insufficient reason without a numeric
substitute.

**Rationale**: The catalog exposes effective membership paths and nested sector membership, while
`score_industry` already calculates the feature-014 peer metrics with a minimum of five valid
observations per metric. The current stock-detail callers do not acquire a score automatically.
Using provider profile sector labels would bypass reviewed membership. Feature 014's score
contract binds a result to its complete eligible industry cohort; feature 017 therefore makes
comparison level and verified node explicit context/cache identity and permits only a separately
identified sector fallback, without changing formulas or `rules_revision`. Feature 014 also
requires publication-vintage and dated-market-cap evidence that the current yfinance path may not
supply; this is an availability limitation, not permission to relax the score gate. Controlled
fixtures must prove industry success, evidence-insufficiency fallback, and preserved error/
unavailable states; live paths report unavailable evidence honestly.

**Alternatives considered**: Score only by industry (does not satisfy fallback), use sector
unconditionally (loses the more specific verified comparison), infer membership from provider
labels (unverified), blend percentiles from different cohorts (not comparable), or relax
point-in-time requirements (would fabricate unsupported scores).

### Draw stock-detail candles without changing tape charts

**Decision**: Add a stock-detail chart view in the existing Altair module. When a visible session
has finite adjusted open, high, low, and close, draw a wick and body: green when close is greater
than or equal to open, red otherwise. Color that session's volume with the same direction and
label it Up or Down, not Buy or Sell. When open is absent, do not draw a candle and do not invent
open, high, or low. Color that session's volume green when close is greater than or equal to the
prior close, red when close is lower, and green for the first or unchanged session. A visible
range with no complete OHLC session uses a close line, the same averages, and that volume
direction. Overlay the existing 50- and 150-session averages and only the current stock's
consolidation corridor. Sector and industry tapes continue to use the existing line chart and its
volume-signal vocabulary.

**Rationale**: The verified listing history already preserves adjusted OHLC when the provider
supplies it and already refuses to infer missing OHLC from close. The 2026-11-15 clarification
keeps volume red or green when open is missing without creating a candle. Altair can express a
candle as a rule plus a bar, so no chart dependency is required. Reusing the sector line builder
would make stock candles change every tape chart and would relabel tape volume as buy/sell
activity.

**Alternatives considered**: Add a candlestick library (new dependency without a present need),
recolor the shared sector chart (couples unrelated tapes to stock detail), infer missing OHLC
from close (violates the history contract), leave missing-open volume neutral (rejected because
the chart must stay red or green), or hide that volume bar (would drop valid volume).

### Keep Discovery navigation and remove list chrome from open detail

**Decision**: Render breadcrumbs before the selected-stock view and keep them. When a selected
stock is a current member, do not render the contained-stocks heading, industry caption, thumbnail
period, any caption beginning with "SOURCE", any caption beginning with "Peer comparison", or the
contained-stock refresh button. Keep history load errors and continuity warnings. The header
Refresh data action remains the refresh path for that view. Returning to the industry restores the
list controls from the existing session key. Find a stock has no contained-stock list, so this
rule does not remove its own history control. Render the chart and consolidation interval only for
the current listing; a stock change must not leave the previous stock's candles, volume, averages,
or interval visible.

**Rationale**: The list controls are rendered before the selected-stock branch, so they appear
above detail unless the workflow skips them. The chart-period session key is already read before
detail rendering, so moving the widget beside the heading does not require a new state model.
Hiding the control only while the stock is valid avoids hiding the list after a stale selection is
cleared in the same run.

**Alternatives considered**: Remove the list controls from the page entirely (loses the list
view), add a second detail page (duplicates navigation), or remove every caption including
continuity warnings (hides evidence the user did not ask to discard).

### Keep the chart and peer scorecard from sharing pixels

**Decision**: Keep the existing 2:1 chart and scorecard row only when the chart is bounded to its
column and the row reserves at least a 16px gap. Set the stock-detail vconcat to container width
with autosize that contains padding, so axis labels and bottom legends consume space inside the
parent instead of extending the drawn chart. Constrain the chart host and its Vega embed to
`max-width: 100%` and `min-width: 0`, and keep `overflow: hidden` on the host. If that separation
cannot be kept, stack the scorecard fully under the chart, including at `max-width: 640px`. Do not
set a fixed pixel chart width, add a chart library, or change `build_sector_chart`.

**Rationale**: The 2026-11-16 clarification rejects both always stacking and allowing the observed
10% scorecard coverage. The 2026-11-15 host already set container width, bottom legends, and
`overflow: hidden`, and visual review still found the chart covering about 10% of the scorecard.
That overflow matches a Vega view whose padding sits outside the container width, or an embed that
is wider than the chart column. Containing padding and bounding the embed address that failure
without a new dependency. AppTest can prove the spec and the reserved gap. It cannot prove the
painted pixels, so 1440px and 390px browser acceptance remains a human gate.

**Alternatives considered**: Always stack the scorecard (rejected; side-by-side remains allowed
when the gap holds), cap the chart at 55% of the row (rejected; the accepted rule is separation,
not a fixed share), allow about 10% overlap (rejected), or rely again on host `overflow: hidden`
alone (already failed visual review).

### Enumerate existing financial facts with availability conditions

**Decision**: Treat FR-008 through FR-011 as a closed set. Pair every company-profile fact,
quarterly observation, and derived metric with one availability condition: available, not
reported, insufficient, unavailable, unresolved, failed, stale, or not comparable. Missing is not
zero. Zero and negative reported values stay numeric. A failure in one path does not hide a valid
result from another path.

The profile set is company name, selected listing symbol, exchange, verified sector, verified
industry, and market capitalization with currency and observation date. The quarterly set is
revenue, net income, diluted EPS, operating cash flow, capital expenditures, free cash flow, cash
and equivalents, total debt, shareholders' equity, and shares outstanding, for the latest eight
comparable fiscal quarters. The derived history set is revenue YoY, diluted-EPS YoY, gross margin,
operating margin, net margin, FCF margin, current ratio, debt-to-equity, and feature 002 ROCE.
Optional latest snapshots remain P/E, P/S, EV/EBITDA, and FCF yield.

FR-010's "return on equity or invested capital" is satisfied by the existing measures, not a new
formula. Feature 002 history owns ROCE. Feature 002/014 peer scores own ROE. Display a supplied
ROE observation with its existing state, and do not derive a second ROE or blend it with ROCE.

**Rationale**: The reviewer checklist asks for each fact and the condition that makes it
available. Those facts and formulas already exist in the spec, data model, UI labels, and
`build_history_metrics`. Writing the closed list into the contract makes the condition testable
without adding a provider, row, or score input.

**Alternatives considered**: Add ROE as a new history formula (rejected; feature 002 already owns
it), drop ROCE because the spec also names equity (rejected; invested capital is the approved
history measure), or leave availability as a shared paragraph (rejected; it does not let a
reviewer check each fact).

### Shorten only the visible industry ticker box

**Decision**: Add a pure display transform beside `industry_path_label`. The industry tape button
passes that result to `_entity_button_label`. The Industry column value stays the full
`Sector / Parent / Leaf [node_id]` string, so the existing help line `f"{ticker}\n{value}"` and
the breadcrumbs keep the full path and node id. Sector buttons, stored classification names, peer
labels, and the stock-detail `Industry:` line are not inputs to the transform.

The transform takes the text after the final ` / `. It then removes one trailing ` [node_id]`.
A title with no slash uses the whole title and removes that same suffix. If the result is blank
but the original title is not, it returns the title with the node-id brackets removed. It does
not invent a parent section or a disambiguating suffix.

**Rationale**: The accepted clarification asks for the last title section in the box and the full
path in help and breadcrumbs. `industry_path_label` already builds that full path, and
`progressive_tape.py` already puts the column value in `help`. Changing the stored column would
shorten help and breadcrumbs. A display-only call at the industry button keeps one label source
and avoids a second stored name.

**Alternatives considered**: Show the last two sections (rejected; the user chose only the last
section). Add the parent when two leaves share a short name (rejected; the box stays the last
section, and help still disambiguates). Drop only the node id and keep the full path in the box
(rejected; that does not shorten the title). Shorten the Industry column itself (rejected; help
and breadcrumbs read that value).

## Repository Evidence

- [Stock detail](../../src/market_leadership/ui/components/stock_detail.py) already renders the
  selected listing, stock chart, peer scorecard, and financial/company evidence.
- [Stock chart evidence](../../packages/market-data/src/market_data/domain/stock_chart.py)
  centralizes cutoff handling and SMA availability.
- [History loader](../../src/market_leadership/application/load_stock_history.py) currently
  preserves verified listing/issuer continuity. Ordinary chart history must not use that gate.
- [Chart renderer](../../src/market_leadership/ui/sector_chart.py) combines price, available
  averages, and aligned volume but currently truncates its plotted history.
- [Fundamentals model](../../packages/market-data/src/market_data/domain/fundamentals.py) and
  [financial metric contract](../../specs/002-fundamental-grading-layout/contracts/fundamental-data.md)
  define quarterly requests, established formulas, and coverage constraints.
- [Company evidence loader](../../src/market_leadership/application/load_company_evidence.py)
  and [company evidence contract](../../specs/011-company-risk-evidence/contracts/company-evidence-acquisition.md)
  govern issuer checks, source assessment, provenance, cache behavior, and partial failures.
- [Discovery workflow](../../src/market_leadership/ui/workflows/discovery_page.py) fetches list
  history directly and does not calculate a list cohort on open.
  [Stock Lookup](../../src/market_leadership/ui/workflows/stock_lookup.py) and detail still call
  the continuity-gated history loader.
- [Peer score application](../../src/market_leadership/application/score_industry.py) and
  [peer score rules](../../packages/market-data/src/market_data/domain/peer_scores.py) define
  the current score acquisition, context, evidence, and minimum-peer behavior. Feature
  [014's score presentation contract](../../specs/014-fundamental-score-evaluation/contracts/score-presentation.md)
  remains authoritative for score state and point-in-time limitations.
- [Catalog memberships](../../packages/market-data/src/market_data/catalog.py) and the
  [membership adapter](../../src/market_leadership/infrastructure/stock_membership.py) provide
  the verified hierarchy and listing-bound cohort inputs; provider profile labels are not
  membership authority.
- [Consolidation contract](../../specs/001-market-leadership-screener/contracts/consolidation.md)
  is authoritative for the versioned detection rules and chart annotation.
