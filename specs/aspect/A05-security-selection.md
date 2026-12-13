---
id: A05
title: Security Selection
context: CTX-C
layers: [CORE, METHOD]
status: draft
sources: [S01, S02, S03, S04, S05, S06, S07, S08, S10, S11, S12, S13, S16, S19, S20, S21, S22, S23, S24, S25, S28, S29, S30]
decisions: [D-C02, D-C03, D-C04, D-C06, D-C11, D-C14, D-C15, D-C17, D-C18, D-C19, D-C20, D-C21, D-C22, D-C23, D-C25, D-C27, D-C28, D-OPEN-1, D-R11, D-R19, D-R21, D-R23, D-R25, D-R26, D-R28, D-R29, D-R30, D-R43, D-DEF-18, D-DEF-19, D-DEF-20, D-DEF-21]
depends_on: [A01, A02, A04]
---
# A05 — Security Selection

> **Company-evidence reset:** [021](../021-company-evidence-reset/spec.md) supersedes
> this aspect's company scorecard and financial-evidence implementation guidance.
> Remaining selection, survival, report and trading-method material is educational,
> not an instruction to add those features to 021. The
> [original aspect](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/aspect/A05-security-selection.md)
> remains available as historical evidence.

## 1. Purpose & scope
Defines how a candidate instrument is chosen once A02 says where money is going: the drill-down
green industry → [[basket]] (industry fund or custom basket) → individual holdings ([[industry-first-selection]]),
the educational fundamental [[survival-check]] veto gate (D-C03, independent debt veto D-R23/D-R30),
valuation as context only (D-R29), the [[record-quarter]]
confirmation signal, and the `ResearchReport` entity (fundamentals only, D-C23).

Excludes: industry RS and status (A02), chart patterns and volume (A04), entry conditions, watchlist states and
orders (A06), stops/exits (A07), sizing (A08), concentration and look-through limits (A09), macro theses (A11).
A selection result is never a buy instruction: buys happen only through the A06 entry checklist.

## 2. Concepts
- [[industry-first-selection]] — the order: industry first, then vehicle.
- [[scoreboard-green]], [[scoreboard-red]], [[scoreboard-neutral]], [[top-rs-group]] — A02 inputs defining "where to look" (D-C06).
- [[rs-deterioration]] — A02 flag that blocks new selections in an industry (D-C27).
- [[basket]] — industry exposure instrument (fund or equal-weight group), D-C21.
- [[custom-industry-basket]] — fallback when no suitable fund exists in the user's market.
- [[industry-proxy]] — the instrument or index used by A02 for RS (owned by A01, D-R21); an ETF proxy is often the preferred basket, an index proxy is not buyable.
- [[smart-money-evidence]] — dated insider/institutional evidence shown on candidates; may raise priority, never eligibility (D-R25).
- [[exchange-traded-fund]], [[ucits]], [[isin-domicile]], [[expense-ratio]], [[fund-size]], [[liquidity]] — fund screening attributes (A01).
- [[look-through-exposure]], [[equal-weight-index]] — inspecting what a fund holds.
- [[industry-relative-strength]], [[rs-rating]] — ranking holdings inside a basket.
- [[survival-check]], [[cash-runway]], [[cash-burn]], [[dilution]], [[share-count]], [[net-debt]], [[interest-coverage]], [[danger-zone-flag]], [[zombie-company]] — the veto gate.
- [[gross-margin]], [[operating-margin]], [[net-margin]], [[roic]], [[free-cash-flow]], [[operating-cash-flow]], [[debt-to-equity]], [[financial-leverage]], [[pe-ratio]], [[forward-pe]], [[earnings-per-share]], [[moat]], [[pricing-power]] — financial vocabulary.
- [[total-addressable-market]], [[market-penetration]], [[capex]] — general business concepts.
- [[record-quarter]], [[profitability-inflection]], [[revenue-inflection]], [[catalyst]], [[re-rating]], [[guidance]], [[remaining-performance-obligations]] — fundamental confirmations and context.
- [[research-report]] — fundamentals-only document (D-C23); chart view lives in [[technical-setup]] (A06).
- [[three-filter-screen]], [[ten-x-checklist]] — non-canonical screening variants.
- [[picks-and-shovels]], [[toll-booth-business]], [[pure-play]], [[thematic-ladder]], [[tracked-basket]] — qualified theme vocabulary (D-C21).
- [[ipo-trap]], [[value-investing]], [[valuation]], [[price-to-sales]] — rejected or subordinate selection logics.
- [[watchlist]] — destination of selected candidates (states owned by A06).

## 3. Entities
| Entity | Attribute | Type/unit | Constraints | Notes |
|---|---|---|---|---|
| Industry | id, schemeNodeId, marketId, status, inTopRsGroup, rsDeteriorationFlag | — | from A02 / A01 (D-C14) | read-only here |
| Basket | id, kind (FUND, CUSTOM_EQUAL_WEIGHT), industryId, marketId | — | D-C21 | an Instrument for FUND |
| | instrumentId (FUND), wrapper (ETF, UCITS, INDEX_FUND), isin, domicile | — | must be purchasable in user's market | A01 |
| | expenseRatioPct, aumCcy, avgDollarVolume | %, currency | — | ranking inputs |
| | industryPurity | % of holdings in target industry | 0–100 | "tracks exposure cleanly" (S19) |
| | top10WeightPct, weighting (CAP, EQUAL) | % | — | concentration inside fund (S12) |
| BasketConstituent (new) | basketId, instrumentId, weightPct, asOf | % | sum ≈ 100 | holdings of a fund or custom basket |
| Company | id, name, instrumentIds[], industryNodeId, marketCap, ipoDate | — | — | A01 |
| FinancialSnapshot (new) | companyId, fiscalPeriodEnd, currency, revenue, grossMarginPct, operatingMarginPct, netMarginPct, roicPct, leveredFcfMarginPct, ocf, capex, fcf, cash, totalDebt, totalEquity, interestExpense, epsDiluted, sharesOutstanding, source, retrievedAt | currency, % | one per company per fiscal period | all metrics dated |
| FundamentalCheck | id, companyId, kind = SURVIVAL, asOf, fiscalPeriodEnd | — | mandatory before entry for STOCK | D-C03 |
| | quarterlyCashBurn | currency/quarter | >= 0; 0 if self-funding | from OCF − capex, non-cash items excluded; GAAP-loss proxy when nothing else exists (D-R19) |
| | burnBasisUsed, proxyFlag | enum {OCF_MINUS_CAPEX, ADJ_OPERATING_LOSS, GAAP_LOSS_PROXY}, bool | proxyFlag = true unless OCF_MINUS_CAPEX | D-R19 |
| | interestCoverTtm, interestCoverMin, marketCapTierUsd, volClass, financialsExempt | x, x, enum {MEGA_LARGE, MID, SMALL_MICRO}, enum, bool | interestCoverMin from `fundamentals.min_interest_cover` | D-R23 |
| | dataAgeQuarters | int | > `fundamentals.max_quarters_stale` → INSUFFICIENT_DATA | D-R19 |
| | runwayYears | years | INF if self-funding | — |
| | dangerZone | bool | R-A05-016 | — |
| | shareCountChangeYoYPct | % | — | dilution info |
| | result | enum PASS, FAIL, INSUFFICIENT_DATA | — | — |
| | reasons[] | text | non-empty if not PASS | — |
| ValuationContext (new) | companyId, asOf, metrics {pe, forwardPe, evToSales, priceToSales, fcfYield …}, peerMedians, peerGroupId | x, % | display only; never in a score, rank or gate | D-R29 |
| PeerGroup (new) | companyId, peers[] (2–4), rationale, asOf | — | peers in same industry node unless justified | S11 |
| Signal (RecordQuarter) | companyId, fiscalPeriodEnd, metric (EPS, REVENUE), grade (VERY_STRONG, STRONG, MODERATE, WEAK) | — | R-A05-026 | first-class signal (D-C17) |
| ResearchReport | id, title, publishedDate, author, coverage[] (companyIds), peers[], dataWindow, dataSources[], sections[], financials[] (FinancialSnapshot refs), peerComparison, catalysts[], riskFactors[], lowerRiskAlternatives[] (Basket refs), watchItems[], citations[] | — | — | D-C23 |
| | rating, priceTarget | — | MUST be null | D-C23 |
| | scenarios[] {description, assumptions, label = HYPOTHETICAL} | — | label mandatory | D-C23 |
| SelectionCandidate (new) | id, runDate, industryId, vehicle (BASKET, STOCK), instrumentId, rank, rankInputs, survivalCheckId, smartMoneyEvidenceRef, status (SELECTED, REJECTED), rejectReasons[] | — | output of PR-A05-01 | goes to A06 Watchlist; evidence never changes status (D-R25) |

## 4. Parameters
| Parameter | Default | Allowed range | Unit | Decision/Source |
|---|---|---|---|---|
| `selection.eligible_status` | GREEN | {GREEN} | — | D-C06 |
| `selection.require_top_rs_group` | true | true | bool | D-C06 (group size owned by A02, D-OPEN-1 top 20%) |
| `selection.basket_first` | true | bool | — | S13, S25 |
| `selection.single_stock_condition` | default rule set (R-A05-047): survival PASS; RS vs industry proxy > 0 over 3 and 6 months; effective class not EXTREME; company ≥ 5% of the proxy or in its top 10; written one-line reason | user MAY add stricter conditions | — | S13/S25 blank; D-DEF-18 |
| `selection.fund_compare_count` | 3 | 2–3 | funds | S05 ("Compare 2–3 options") |
| `selection.custom_basket_min_members` | 3 | 3–8 | names | S19 |
| `selection.custom_basket_max_members` | 8 | 3–8 | names | S19 |
| `selection.holdings_shortlist_max` | 8 | 3–8 | names | S19 ("top 3–8 names") |
| `selection.min_industry_purity_pct` | 60 | ≥ 60 | % of fund holdings in the target industry | D-R43 (= A01 `classification.proxy_min_purity_pct`) |
| `selection.min_avg_dollar_volume` | = A01 `instrument.min_liquidity.*` (stocks $5M; ETFs AUM $100M, $2M) | — | USD equivalent | S19, S07; D-R43 |
| `fundamentals.min_cash_runway_years` | 2 | >= 2 | years | D-C03, S02 |
| `fundamentals.burn_basis` | OCF_MINUS_CAPEX (fallback ADJ_OPERATING_LOSS, then GAAP_LOSS_PROXY flagged "proxy") | {OCF_MINUS_CAPEX, ADJ_OPERATING_LOSS, GAAP_LOSS_PROXY} | — | S30, S22 (non-cash items excluded); D-R19 |
| `fundamentals.max_quarters_stale` | 2 | 2 | quarters (older → INSUFFICIENT_DATA = veto) | D-R19 |
| `fundamentals.market_cap_tiers_usd` | MEGA_LARGE > 10B; MID 2–10B; SMALL_MICRO < 2B | — | USD equivalent | D-R23 |
| `fundamentals.min_interest_cover[tier][low/medium/high/extreme]` | MEGA_LARGE 1.5 / 2 / 3 / 4; MID 2 / 3 / 4 / 5; SMALL_MICRO 3 / 4 / 5 / 6 | > 0 | x (EBIT / interest, TTM) | D-R23 |
| `fundamentals.debt_veto_independent_of_runway` | true | true | — | D-R30 (amends D-R23: the interest-cover veto no longer requires runway < 2 years) |
| `fundamentals.debt_veto_financials_exempt` | true | true | — | D-R23 (own regulatory ratios) |

## 5. Rules
Drill-down: industry → basket → holdings
- **R-A05-001** (hard, METHOD) — Selection MUST start from an industry whose scoreboard status is GREEN and which is in the top RS group; RED or NEUTRAL industries produce no candidates. _Sources: S13 "Shop in green.", S25, S30 "Look only inside the rising industries." Decision: D-C06, D-C15_
- **R-A05-002** (hard, METHOD) — An industry with an active RS-deterioration flag MUST produce no new candidates. _Sources: S16, S20. Decision: D-C27_
- **R-A05-003** (hard, METHOD) — Selection MUST NOT start from a company, a news item or a valuation screen; a company enters only as a holding of an eligible industry. _Sources: S13 "The first one is which industry.", S05 "Follow the industry, not the stock."_
- **R-A05-004** (soft, METHOD) — For each eligible industry the default vehicle is a basket; a single stock is selected only when `selection.single_stock_condition` (default R-A05-047) is met and recorded. _Sources: S13, S25 "I buy the basket first." Decision: D-C21, D-DEF-18_
- **R-A05-005** (hard, CORE) — A fund is eligible only if it is purchasable in the user's market/wrapper (e.g. UCITS for EU/UK retail) at the user's broker; availability is checked before any comparison. _Sources: S13 "Filter by region first, then sort by cost.", S25, S21. Cross-ref: A01_
- **R-A05-006** (soft, CORE) — Among eligible funds for one industry, the app MUST compare up to `selection.fund_compare_count` funds on: industry purity, expense ratio (lower better), fund size and liquidity (larger better), geographic exposure, weighting and top-10 concentration. _Sources: S05, S13, S19, S12_
- **R-A05-007** (hard, CORE) — A fund whose holdings do not track the target industry cleanly (purity < `selection.min_industry_purity_pct`, 60%) is not a valid basket for that industry. _Sources: S19 "prefer liquid industry ETF when it tracks exposure cleanly". Decision: D-R43_
- **R-A05-008** (hard, CORE) — Before using any fund as a basket, its holdings and weights MUST be loaded; a cap-weighted fund dominated by few names is labelled "concentrated" and its look-through exposure goes to A09. _Sources: S12 "'Diversified' does not always mean 'equally weighted.'", S13, S30. Decision: D-C11_
- **R-A05-009** (soft, METHOD) — If no eligible fund exists for the industry in the user's market, the app MAY propose a custom equal-weight basket of the `selection.custom_basket_min_members`..`max_members` most liquid names of the industry node. _Sources: S19. Decision: D-C21_
- **R-A05-010** (hard, METHOD) — Every member of a custom basket and every single-stock candidate MUST pass the survival check (R-A05-013..019). _Sources: S13, S23, S30. Decision: D-C03_
- **R-A05-011** (soft, METHOD) — Holdings inside the basket are ranked by: liquidity filter passed, industry-relative strength > 0, RS rating, and trend facts from A06 (above rising 50-SMA, not below 150-SMA); at most `selection.holdings_shortlist_max` names are shortlisted. _Sources: S19 "Prefer stocks that are outperforming their own industry", S01_
- **R-A05-012** (soft, METHOD) — Theme qualifiers ([[picks-and-shovels]], [[toll-booth-business]], [[pure-play]]) MAY be stored as tags on candidates to explain a preference; they MUST NOT override R-A05-001..011. _Sources: S22, S24, S11. Decision: D-C21_

Survival veto gate (mandatory, D-C03)
- **R-A05-013** (hard, METHOD) — Every single-company candidate MUST have a FundamentalCheck SURVIVAL with result PASS dated from the latest reported fiscal period before it can reach the A06 entry checklist. _Sources: S13, S23, S25, S30 "The cash check can only reject it." Decision: D-C03_
- **R-A05-014** (hard, METHOD) — The survival check can only reject; a PASS is never a reason to buy and never raises a rank. _Sources: S13 "Never as the reason to buy.", S30. Decision: D-C03_
- **R-A05-015** (hard, METHOD) — runwayYears MUST be computed from existing cash only (no assumed share issuance or new borrowing); a company with quarterlyCashBurn = 0 (self-funding: OCF − capex >= 0) has unlimited runway. Runway < `fundamentals.min_cash_runway_years` (2) → FAIL. _Sources: S02 "survive at least two years without selling more shares", S30. Decision: D-C03_
- **R-A05-016** (hard, METHOD) — Debt veto (dangerZone), independent of the runway test: interestCoverTtm = EBIT / interest expense over the trailing twelve months; dangerZone = interestCoverTtm < `fundamentals.min_interest_cover[tier][volClass]`, whatever the runway; dangerZone = true → FAIL with reason DEBT_SERVICE. The runway test (R-A05-015) remains a separate veto. The tier comes from market cap in USD equivalent (MEGA_LARGE > $10B, MID $2–10B, SMALL_MICRO < $2B) and volClass is the stock's own class (A08). Financials (banks, insurers and other companies under regulatory capital ratios) are exempt. _Sources: S29, S28 danger zone filter, S08 zombie companies. Decision: D-C03, D-R23, D-R30_
- **R-A05-017** (hard, METHOD) — Cash burn MUST exclude non-cash accounting items (e.g. warrant revaluations); GAAP net loss alone MUST NOT be used as burn when cash-flow data or an adjusted operating loss exist. When only a GAAP loss is available, it MAY be used as the burn proxy (`GAAP_LOSS_PROXY`), the check MUST carry proxyFlag = true and the reason "proxy basis"; this is allowed and does not by itself yield INSUFFICIENT_DATA. _Sources: S22 IonQ "$1.58B of that is a non-cash accounting item". Decision: D-R19_
- **R-A05-018** (hard, METHOD) — Missing data, or a latest fiscal period older than `fundamentals.max_quarters_stale` (2) quarters, → result INSUFFICIENT_DATA, which is a veto and blocks entry like FAIL (fail-safe). _Sources: derived from D-C03 (mandatory gate). Decision: D-R19_
- **R-A05-019** (soft, CORE) — A rising share count (dilution) is shown as information on the check; a falling share count is shown as favourable. Neither changes the result unless it changes runway. _Sources: S30, S02, S04_
- **R-A05-020** (hard, METHOD) — For FUND baskets the survival check is not applicable (single-company risk removed); the candidate record states N_A. _Sources: S13, S25 "You literally cannot pick the wrong company if you own all of them."_

Former scorecard rules are superseded by [021](../021-company-evidence-reset/spec.md). Record-quarter and valuation notes below remain educational only.
- **R-A05-026** (soft, METHOD) — RecordQuarter grade: VERY_STRONG if latest quarterly EPS > 0 and the prior quarter's EPS <= 0 (profitability inflection); STRONG if latest EPS = max of all reported quarters; MODERATE if latest > prior but not a record; WEAK if latest < prior. The signal is an optional confirmation only. _Sources: S07, S03. Decision: D-C03, D-C17_
- **R-A05-034** (soft, METHOD) — As an educational convention, a valuation figure carries its asOf date and is shown as stale after the next reported period. _Sources: S10 "least important of our metrics", S12 "a fixed number would be stale". Decision: D-R29_

ResearchReport (D-C23)
- **R-A05-036** (hard, METHOD) — A ResearchReport MUST contain no rating and no price target (fields null). _Sources: S10, S11, S12. Decision: D-C23_
- **R-A05-037** (hard, METHOD) — Chart, pattern and volume assessments MUST NOT be stored in a ResearchReport; they are stored as TechnicalSetup (A06) linked by instrument and date. _Sources: S04 (chart section, spring effect) vs S10–S12 policy. Decision: D-C23_
- **R-A05-038** (hard, METHOD) — Any upside/capture scenario MUST be labelled HYPOTHETICAL with its assumptions and MUST NOT be compared to price as a target. _Sources: S04 "illustrative, not a price target". Decision: D-C23_
- **R-A05-039** (hard, CORE) — Every financial figure in a report MUST reference a FinancialSnapshot with fiscalPeriodEnd and source; macro figures reference A11 Observations. _Sources: S12 (period-end dates, two-source corroboration). Decision: D-C22_
- **R-A05-040** (soft, METHOD) — A report SHOULD list risk factors and at least one lower-risk basket alternative. _Sources: S10, S11, S12, S04_

Rejected selection logics
- **R-A05-041** (hard, METHOD) — Cheap valuation alone (low P/E, low P/NAV, high FCF yield) MUST NOT make a candidate; selection follows R-A05-001. _Sources: S30, S13 "Nothing on the red side is cheap". Decision: D-C25_
- **R-A05-042** (hard, METHOD) — A newly listed company without enough history for a qualifying base (A04 `volume.base_min_months`) cannot be selected for entry ([[ipo-trap]]). _Sources: S03 "Do NOT plan to buy any IPO on day one". Decision: D-C02_
- **R-A05-043** (soft, METHOD) — A theme the user likes but cannot underwrite at company level SHOULD be held via a basket rather than a single stock. _Sources: S11, S24 thematic ladder. Decision: D-C21_

Round-2 additions (2026-10-26)
- **R-A05-044** (soft, METHOD) — Each SelectionCandidate SHOULD show the A04 [[smart-money-evidence]] panel of the stock and its industry; strong insider/institutional buying MAY raise the candidate's rank among otherwise equal holdings, but evidence MUST NOT make an ineligible candidate eligible, override the survival gate or create a buy. _Decision: D-R25, D-R22, D-C06_

Round-3 additions (2026-10-26)
- **R-A05-047** (hard, METHOD) — The default single-stock condition is met only if all hold and are recorded on the SelectionCandidate: (a) survival check PASS; (b) the stock's RS vs its industry proxy is > 0 over both 3 and 6 months; (c) its effective volatility class (A08) is not EXTREME; (d) the company is ≥ 5% of the industry proxy or among its top 10 holdings; (e) a one-line written reason. Otherwise the basket is the vehicle. The user MAY add stricter conditions in the PersonalRuleSet, never looser ones. _Sources: S13, S25 (basket first). Decision: D-DEF-18_

## 6. Processes
**PR-A05-01 Selection drill-down** — trigger: weekly review (D-C04, D-C28) after the A02 scoreboard update; RS universe refresh monthly. Inputs: scoreboard, classification (A01), fund universe, financial snapshots, A04/A06 chart facts.
1. Take industries with status GREEN, in top RS group, no deterioration flag (R-A05-001/002).
2. For each: list funds available in the user's market (R-A05-005); load holdings (R-A05-008); compare up to 3 (R-A05-006/007); pick the basket.
3. If no fund: propose custom basket of 3–8 liquid names; run survival check per member (R-A05-009/010).
4. If the user's single-stock condition applies: rank holdings (R-A05-011), shortlist ≤ 8, run survival check (PR-A05-02).
5. Emit SelectionCandidates (SELECTED / REJECTED with reasons) → A06 watchlist.
Output: candidate list per industry; no orders.

**PR-A05-02 Survival check** — trigger: new candidate; each new fiscal period for held/watched stocks.
1. Load latest FinancialSnapshot; if missing or older than 2 quarters → INSUFFICIENT_DATA (R-A05-018).
2. Compute quarterlyCashBurn = max(0, −(OCF − capex)) per quarter, excluding non-cash items; fall back to adjusted operating loss, then GAAP-loss proxy with proxyFlag (R-A05-017).
3. runwayYears = cash / (4 × burn), INF if burn = 0; FAIL if < 2 (R-A05-015).
4. Unless financials-exempt: compute interestCoverTtm, look up the minimum by tier × class, set dangerZone (R-A05-016); FAIL if true.
5. Record share-count change (R-A05-019); write FundamentalCheck with reasons.

**PR-A05-03** — Superseded by [021](../021-company-evidence-reset/spec.md).

**PR-A05-04 Research report production** — trigger: ad hoc. Steps: create report shell with null rating/target (R-A05-036); attach dated snapshots (R-A05-039); label scenarios HYPOTHETICAL (R-A05-038); move any chart content to a linked TechnicalSetup (R-A05-037); add risks and lower-risk baskets (R-A05-040).

## 7. Calculations
```
quarterlyCashBurn = max(0, -(OCF_q - capex_q))            # currency per quarter; non-cash items excluded
runwayYears       = cash / (4 * quarterlyCashBurn)        # INF if burn = 0
DE                = total_debt / total_equity
net_debt          = total_debt - cash
interest_cover    = EBIT_TTM / interest_expense_TTM            # debt veto if < min[tier][class], independent of runway (D-R30)
tier              = MEGA_LARGE (mcap_usd > 10B) | MID (2B..10B) | SMALL_MICRO (< 2B)
dataAgeQuarters   = count of fiscal quarter-ends after fiscalPeriodEnd up to the evaluation date   # > 2 → INSUFFICIENT_DATA
IRS               = return(stock, L) - return(industry_proxy, L)
recordQuarter     = EPS_q(latest) == max(EPS_q(all reported))
```

## 8. Examples / fixtures
**EX-A05-01 Drill-down (S25, Saturday 22 Aug 2026 snapshot)** — Given GREEN: computer hardware, oil and gas, engineering; RED: IT services, casinos, software. When PR-A05-01 runs. Then candidates only from the three green industries (if also in top RS group); no candidate from software even for a "very large software business" (R-A05-001/003).

**EX-A05-02 Fund availability (S25, Aug 2026, illustrative)** — Given drone funds: 9 in US, 1 in UK. Then a UK user's comparison contains 1 fund (no padding to 3); a US user's up to 3 (R-A05-005/006).
- Edge: an EU retail user and a US-listed ETF only → not eligible; app proposes the UCITS equivalent or a custom basket (R-A05-005/009).

**EX-A05-03 Survival check pass/fail (S02, 2 Jun 2026; S30, 24 Oct 2026)**
| Company | Cash | Burn / quarter | Runway | Expected |
|---|---|---|---|---|
| BETA (S02) | $1.59B | ~$120M | 13.25 q = 3.31 y | PASS |
| RGTI (S02) | $569M, $0 debt | ~$26M op loss (proxy) | 21.9 q = 5.47 y | PASS |
| KDP (S30) | ~$3.3B | none (~$700M generated last quarter) | INF | PASS |
| Synthetic edge | $100M | $13M | 1.92 y | FAIL (< 2) |
| Synthetic edge | $104M | $13M | 2.00 y | PASS (boundary inclusive) |
A PASS adds no rank (R-A05-014). RGTI later fails S02's own valuation filter (P/S > 700x) — irrelevant to the gate.

**EX-A05-04 Non-cash loss (S22, 14 Aug 2026)** — Given IonQ Q2 2026 GAAP net loss $1.87B of which $1.58B non-cash warrant items; adjusted operating loss ~$120M; cash ~$2.0B pro-forma. When burn basis ADJ_OPERATING_LOSS. Then burn $120M/q, runway = 2.0B/(4×0.12B) = 4.17 y → PASS; using GAAP loss would give 0.27 y → wrongly FAIL (R-A05-017).

**EX-A05-05** — Superseded scorecard example; see the historical aspect linked above.

**EX-A05-06** — Superseded scorecard example; see the historical aspect linked above.

**EX-A05-07** — Superseded scorecard example; see the historical aspect linked above.

**EX-A05-08** — Superseded scorecard example; see the historical aspect linked above.

**EX-A05-09 Record-quarter grades (synthetic, S07 rule)** — EPS series −0.10, −0.05, 0.02 → VERY_STRONG; 0.30, 0.40, 0.55 (all-time high) → STRONG; 0.80 (2024 high), 0.50, 0.60 → MODERATE; 0.60, 0.50 → WEAK.

**EX-A05-11 Debt veto by tier × class (synthetic, D-R23, D-R30)** — Given a small cap ($1.4B, SMALL_MICRO), class HIGH (minimum 5.0x), interest cover TTM 3.2x. When runway is 1.5 y → FAIL with reasons RUNWAY and DEBT_SERVICE. When runway is 3.0 y → still FAIL with reason DEBT_SERVICE (3.2 < 5.0; the debt veto is independent of runway, D-R30). Same company as a mid cap ($3B, MID, HIGH → 4.0x) → 3.2 < 4.0 → FAIL (DEBT_SERVICE). Interest cover 5.0x as a small cap → 5.0 ≥ 5.0 → no debt veto; with runway 3.0 y → PASS. A bank with interest cover 0.8x → exempt; regulatory ratios out of scope.

**EX-A05-12 Stale data and burn proxy (synthetic, D-R19)** — Given evaluation date 2026-10-31 and the latest FinancialSnapshot for the fiscal quarter ending 2025-12-31 (quarter-ends since: 2026-03-31, 06-30, 09-30 → age 3 > 2) → INSUFFICIENT_DATA, veto. With the 2026-06-30 quarter loaded (age 1) and only a GAAP loss of $10M/quarter, cash $90M → proxy runway = 90/(4 × 10) = 2.25 y → PASS with proxyFlag.

**EX-A05-13** — Superseded scorecard example; see the historical aspect linked above.

**EX-A05-14 Single-stock condition and fund purity (synthetic, D-DEF-18, D-R43)** — Given an industry ETF with 72% of holdings in the industry → valid basket; another with 48% → not a valid basket for that industry (R-A05-007). A stock in that industry with survival PASS, RS vs the ETF +3.1 pp (3 months) and +5.4 pp (6 months), effective class HIGH, weight 6.2% of the ETF and the written reason "largest supplier, beats its basket" → single-stock condition met (R-A05-047). The same stock with effective class EXTREME, or with 6-month RS −0.8 pp → condition not met → the basket is the vehicle.

**EX-A05-15** — Superseded scorecard example; see the historical aspect linked above.

**EX-A05-10 Valuation alone (edge)** — Given gold miners with FCF yield ~10% vs 50-y avg ~4.1% and P/NAV ~0.8x (S21, Aug 2026) while S08 (July 2026) found 0 of 50 miners with a qualifying setup and the group 20–62% below highs. Then no candidate from valuation (R-A05-041); miners become candidates only when their industry is GREEN and setups appear (A06).

## 9. Variants & open points
Variants not chosen:
- S25 "survival 'yes, could cease to exist' → smaller position" → replaced by veto (D-C03).
- S07/S03 record quarter as required Power Move → optional confirmation only (D-C03, D-C17).
- S02 three-filter screen (cash runway, institutional tailwind, revenue inflection) and S04 ten-x checklist → optional screens; S02 counts product launches as "tailwind" (definition loosened), S04 applied steps differ from its own intro.
- S01 "review basic fundamentals before any investment" as general review → subsumed by survival gate.

- Valuation as a scored group → context only (D-R29).
- D/E ratio veto in the survival gate → not adopted; interest-cover veto per D-R23.

Open points:
- Variant (not chosen): interest-cover veto only when runway < 2 years (D-R23 as first decided) — independent veto (D-R30).
- Closed by D-DEF-18 — OPEN-A05-1 (default single-stock condition; pending user review).
- Closed by D-R43 — OPEN-A05-2 (industry purity ≥ 60%).
- Closed by D-DEF-19 — OPEN-A05-5 (4 quarters; pending user review).
- Closed by D-DEF-20 — OPEN-A05-6 (peer selection method; pending user review).
- Closed by D-R30 — OPEN-A05-9 (independent debt veto).

Closed by round-2 decisions (2026-10-26): OPEN-A05-3 (D-R19), OPEN-A05-4 (D-R23), OPEN-A05-7 (D-R28), OPEN-A05-8 (D-R19).

**Glossary additions (merged into glossary v0.2.0):**
| slug | term | layer | definition | sources |
|---|---|---|---|---|
| peer-group | Peer Group | CORE | Companies selected for comparison on a stated basis. | S11, S12 |

## 10. Traceability
| Rule/Concept | Sources |
|---|---|
| R-A05-001..004 industry-first, basket-first | S13, S25, S05, S30, S16, S20; D-C06, D-C27, D-C21 |
| R-A05-005..009 fund screening, custom basket | S13, S25, S05, S19, S12, S21; D-C11, D-C21 |
| R-A05-010..020 survival veto gate | S02, S13, S23, S25, S30, S22, S28, S29, S08; D-C03 |
| R-A05-026 and R-A05-034 record quarter and valuation | S10, S11, S12, S04, S06, S07, S03; D-C17..D-C20, D-C03 |
| R-A05-036..040 ResearchReport | S04, S10, S11, S12; D-C22, D-C23 |
| R-A05-041..043 rejected logics | S30, S13, S03, S11, S24; D-C02, D-C25, D-C21 |
| R-A05-044 smart-money evidence | S10, S12; D-C03, D-R22, D-R25, D-R28, D-R29 |
| R-A05-047 single-stock condition | S11, S12, S13, S25; D-DEF-18, D-DEF-20 |
| R-A05-007, R-A05-016 purity, independent debt veto | S19, S28, S29; D-R30, D-R43 |
| EX-A05 fixtures | S02, S04, S08, S11, S12, S21, S22, S25, S30 |
