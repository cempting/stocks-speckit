---
id: DECISIONS
title: Decision log
status: living
---

# Decision log

> **021 reset:** Company-evidence and financial-score decisions in this historical log,
> including the Quality/Growth/Cash Flow scorecard and its thresholds, are superseded by
> [021](021-company-evidence-reset/spec.md). They remain here for provenance, not as current
> implementation requirements. Unrelated technical, selection and price-source decisions
> retain their applicable owners.

## Application specification consolidation (2026-11-02)

**D-FCONSOL-01 — Merge overlaps, retain distinct capabilities.** The approved application-only
consolidation merges [003 into 004](004-sector-stock-explorer/spec.md),
[005 into 006](006-stock-table-columns/spec.md), and
[007 into 008](008-industry-representation-tools/spec.md). Features 001, 002, 009, 010, 011,
and 012 remain distinct. The [authority map](README.md) defines ownership and supersession;
the replaced spec paths retain redirects and requirement mappings, with original baselines
preserved alongside them. Supporting artifacts and completed tasks remain historical evidence
to reconcile before execution, not independent instructions to reimplement superseded behavior.
No domain-aspect merge, runtime change, catalog activation, migration completion, or active
feature-pointer change is authorized by this documentation consolidation.

The current presentation has two root tabs and a five-column stock table. 010 owns file-release
authority; 012 separately revises identity/membership/hierarchy and requires reviewed migration.
These decisions do not transfer ETF approvals to a custom scheme or let enrichment reclassify stocks.

## Application catalog decision (2026-10-31)

**D-F010 — File-only manifest authority.** The user selected file-only catalog/review storage
and one stock CSV per region with industry references and an industry-to-sector hierarchy.
The [feature 010 specification](010-manifest-csv-catalogs/spec.md) supersedes conflicting earlier
application storage, configuration, fixed ticker, and automatic proxy defaults.
The manifest consolidates reviewed hierarchy, stock/listing, sector/industry/sub-industry ETF,
benchmark, and retained research/governance sources. Exact classification scope, listing
verification, effective dates, manual approvals, basket weights, and provenance remain required.
No catalog SQLite dependency, automatic largest-stock/index/basket substitute, production fixture,
or hardcoded ETF/stock/benchmark list is a post-cutover authority.

This is an application-scoped supersession, not a deletion of educational domain history.
In particular, D-R20/D-R21/D-R24 and D-DEF-01 do not require automatic proxy creation, complete
GICS coverage, or extra ranking levels in the current screener. Missing reviewed representation
remains visible; baskets are explicitly approved under feature 008. D-R42's global taxonomy
aspiration does not extend feature 010 beyond its initial reviewed US GICS scope. Example symbols
and benchmark names are domain/research references, never approved production listing seeds.
See the [cross-feature authority map](README.md) for preserved UI and calculation requirements.

The implemented database workflows and prior test results remain pre-cutover evidence.
Export/reconciliation and file-only runtime refactoring must be planned and implemented before
claiming the migration is complete; current schemas/commands must not be rewritten as if that
work had already occurred.

These decisions settle conflicts between sources, and places where the sources leave a value unset. They are binding and override the source documents. Each D-L, D-C, D-OPEN and D-R entry was decided by the product owner on 2026-10-26; D-DEF entries are reviewable practitioner defaults. Round-2 and round-3 decisions on open points (`D-R01`…`D-R45`) follow the domain decisions. The remaining open points were closed with documented practitioner defaults (`D-DEF-01`…`D-DEF-42`, section "Defaults by recommendation"); these are binding until the user reviews them. No open point remains (see [open-points.md](open-points.md)). Aspect specs cite these entries as `D-…`.

## Structural decisions

| ID | Topic | Decision | Alternatives not chosen | Sources |
|---|---|---|---|---|
| D-L1 | Layering | Specs have layers. CORE is the neutral market domain. METHOD is the canonical Follow-the-Money method. PROFILE holds alternative strategy profiles. MACRO holds theses and dated observations. | Method-only; neutral-only | — |
| D-L2 | Dated content | Time-bound content (macro outlooks, company reports, dated figures) is kept as MACRO domain knowledge and as fixtures. | Exclude; examples only | S02–S12, S21–S30 |
| D-L3 | Format | Markdown specs with stable IDs, plus a machine-readable `glossary.yaml`. | Markdown only; Gherkin | — |
| D-L4 | Structure | Five bounded contexts (CTX-A…E), each pointing to fine-grained aspects A01–A13. One persona: PER-01 Active rule-based trader. | Aspects only; contexts only | — |
| D-L5 | Language | English. | English + German synonyms; German | — |

## Domain decisions

| ID | Topic | Decision | Alternatives not chosen | Sources |
|---|---|---|---|---|
| D-H | Heartbeat | `heartbeat` = a sideways base that ends in a breakout. The rising "higher highs and higher lows" sense becomes a separate term, `staircase-uptrend`, and the old usage is a deprecated synonym. | Sideways only; staircase only | S05, S07, S13, S30 vs S01, S03 |
| D-X | Exit model | Every exit mechanism counts: the trend exit (close below the 150-SMA), a protective broker stop below the buyer area, and profit-taking. The volatility of the industry and of the stock sets **both** the stop distance and the position size: higher volatility means more conservative exposure. | 150-day only; interchangeable exit profiles | S07, S13, S14, S23, S25, S30 |
| D-S14 | Beginner protocol | S14 becomes the separate, non-canonical profile `prf-beginner-index`, with its mix-up of risk and position size corrected. | Drop; merge into core | S14 |
| D-C01 | Breakout volume | Breakout-day volume of at least 2× the 50-day average is required (parameter). 3× counts as strong and 10× as exceptional. | ≥4× (S07); qualitative only | S05, S30 vs S07, S03, S17, S23 |
| D-C02 | Base length | A base is valid from 3 months (parameter). A base of 18 months or more is tagged `major-base`. | ≥18 months; no minimum | S07, S13, S15, S05, S30 |
| D-C03 | Fundamentals | A survival veto gate is mandatory: cash runway of at least 2 years without dilution, plus debt and burn checks. Record quarter, growth and quality scorecards are optional confirmations only. | Record quarter required; scorecard required | S02, S23, S25, S30 vs S03, S07, S10–S12 |
| D-C04 | Cadence | A weekly routine (scoreboard, MA lines, stops, orders) plus a monthly review (RS ranking, concentration audit, cycle check). Daily work is automated alerts and orders only. | Weekly only; monthly only | S05, S13, S16, S20, S23, S25 |
| D-C05 | Long trend line | The 150-SMA ("purple line") is the canonical trend and exit line (parameter). The 200-day or 10-month line is allowed only for the regime filter. The 50-SMA ("yellow line") is the entry trend line. | 150 fixed; 200 default | S05, S13, S20, S23, S25 vs S16, S17, S19 |
| D-C06, D-C07 | Entry model | Ranking decides where to look (green industries, top RS). A buy requires a heartbeat breakout on ≥2× volume, with price above a rising 50-SMA and never below the 150-SMA. Pure momentum rotation is `prf-momentum-rotation`. | Ranking only; equal profiles | S13, S23, S25 vs S16, S17 |
| D-C08 | Protective stop | Placed just below the last buyer area (conservative mode: the lowest of the last 2–3), then checked against the volatility class (low 5–8 %, medium 10–15 %, high 20–25 %). A wider stop means a smaller position, never a tighter stop. | Volatility table only; chart only | S07, S23, S25, S30 |
| D-C09, D-C10 | Sizing | shares = (equity × risk %) / (entry − stop), with risk ≤ 1 % (range 0.5–1 %). The weight is also capped by the overnight-gap test, and weights scale inversely with volatility. Fractional Kelly is an optional advanced mode. | Fixed fractional only; equal weight | S13, S15, S23, S25, S30, S17, S19 |
| D-C11 | Concentration | Measured on look-through exposure. Defaults: at most 25 % per sector or industry (range 15–40 %) and at most 10 % per position (range 3–10 %). Both are user parameters. A breach blocks new buys in that bucket. | 15 %/5 %; no defaults | S01, S13, S17, S25 |
| D-C12, D-C13 | Profit & trailing | Stops only move up (an invariant). Take half on extension or a quick win; the remainder exits below the 50-SMA, otherwise the 150-SMA trail applies. A breakeven stop after the first rally and a weekly raise on positions up +10 % are optional, not defaults. | S14 thirds as default | S13, S23, S30, S07, S14 |
| D-C14 | Taxonomy | GICS for the US. Other markets (EU, Asia, APAC, Korea, …) may use other schemes. The invariant structure is Market → Industry hierarchy → Company, through a pluggable `classification-scheme` per market. Amended by D-R42: GICS is used for all markets. | Own flat list; abstract only | S13, S16, S19 |
| D-C15, D-C16 | Scoreboard | RS of each industry proxy against the benchmark over 3, 6 and 12 months, weighted, on the weekly close. Green = RS > 0 and rising (above its 50-day RS average). Red = RS < 0 and falling. Anything else is neutral. The day/week/month heatmap is a view. | 6-month only; leave open | S05, S08, S20, S29 |
| D-C15b | Benchmark | Two views side by side: a local benchmark per market in local currency (US S&P 500, EU STOXX 600, KR KOSPI, JP TOPIX, …) and a global benchmark (MSCI ACWI, USD). | S&P everywhere; local only | S19, S29 |
| D-C17 | "Power Moves" | Not a glossary term. It is an informal synonym of `entry-checklist`, whose signals are first-class terms. | Define per S07 / S01 | S01, S03, S07 |
| D-C18, D-C19, D-C20 | Scoring | Our own transparent scorecard with explicit thresholds. TAM ≥ 25× revenue is a hard threshold, so ADPT at 22× is a fail fixture. ROIC is canonical and ROCE a synonym. Our own documented weighted score replaces the Winston Score, which is only an optional imported `external-score`. | Mirror sources; exclude | S04, S10, S11, S12 |
| D-C21 | Overloaded terms | `basket` = an instrument (fund or equal-weight group) giving exposure to one industry. Qualified terms: thematic-ladder, tracked-basket, picks-and-shovels, toll-booth-business, credit-spread, long-bond-yield. | Multi-sense entries | S11, S24, S26, S28, S29 |
| D-C22 | Macro data | Stored as dated `Observation` records {metric, value, unit, asOf, measureType, source} with no reconciliation. A conflict is flagged when the same metric, date and measure type disagree. Theses are kept separate from facts. | Latest wins; no figures | S26, S27, S28 et al. |
| D-C23 | Research reports | A `ResearchReport` covers fundamentals only, with no rating and no price target. Chart assessment is a separate `TechnicalSetup`. Upside scenarios are labelled hypothetical. | Allow TA; no TA at all | S04 vs S10–S12 |
| D-C24 | Cash | The emergency buffer is user-set in months (default 6, range 3–12) and sits outside the portfolio. Investable idle cash is flagged "eroding" when the real yield is below 0. T-bill and short-Treasury ETFs count as cash-like. | Fixed 3–6 months; out of scope | S09, S26, S27, S29, S30 |
| D-C25 | Growth vs value | An observed RS regime (growth ETF vs value ETF). The cycle phase only adds a bias. "Value is dead" is recorded as a thesis (S30). | Growth only; mechanical cycle switch | S18, S20, S30 |
| D-C26 | Exit precedence | Exit triggers are independent. The broker stop executes automatically; a close below the 150-SMA creates a sell for the next session. The first trigger to fire wins (partially, for profit-taking). | 150 governs; stop governs | S23, S25 |
| D-C27 | RS deterioration | A red status blocks new buys in that industry immediately and raises a review/reduce flag at the next weekly session. Dropping out of the top RS group for 2 consecutive monthly reviews also raises the flag and blocks new buys. Neither is ever an automatic exit. (Clarified 2026-10-26: red no longer needs 2 reviews.) | Auto-exit; ignore; 2 reviews for both | S16, S17, S20 |
| D-C29 | Discretionary sells | A manual sell between reviews is never blocked, because reducing risk is always permitted. Each one MUST be journaled as a `rule deviation` with a mandatory reason and reviewed in the next weekly session. Discretionary *buys* between reviews stay blocked. | Queue to next review; free without tracking | S13, S23, S25 (review finding A07 vs A12) |
| D-C28 | Review day | A parameter (any day the market is closed), default Saturday. | Sunday fixed; no default | S05, S07, S23, S25 |

## Decisions on values the sources leave unset

| ID | Topic | Decision | Status |
|---|---|---|---|
| D-OPEN-1 | RS composite | Weights 3 months 40 %, 6 months 30 %, 12 months 30 %. The top RS group is the top 20 % of industries. Both are parameters. | Decided (practitioner convention, not from sources) |
| D-OPEN-2 | "Rising" MA | The linear-regression slope of the SMA over N sessions is > 0, with a flat band around 0: N = 20 sessions, flat band 0.025 %/session. | Confirmed (D-R01) |
| D-OPEN-3 | Overnight-gap test | Single stock: assumed gap 30 %, maximum loss 2 % of equity, so weight ≤ 6.67 %. Funds and baskets: assumed gap 15 %. | Decided |
| D-OPEN-4 | Extension for profit-taking | The threshold depends on the volatility class **and** the market regime: take gains sooner in bearish or sideways markets and let them run in bullish trends. It is modelled as a volatility class × market regime matrix (values and regime definition in D-R02). | Confirmed (D-R01/D-R02) |

## Decisions on open points (round 2, 2026-10-26)

Decided by the product owner on 2026-10-26 (resolutions R1–R29). `D-Rnn` corresponds to resolution `Rnn`. Volatility classes in this section are those of D-R10/D-R11 (ATR%(14), 63-session average): LOW < 1, MEDIUM 1–< 2, HIGH 2–< 4, EXTREME ≥ 4 %/day.

| ID | Topic | Decision | Closes (OPEN ids) | Sources/notes |
|---|---|---|---|---|
| D-R01 | "Rising" MA values | D-OPEN-2 confirmed: linear-regression slope lookback N = 20 sessions; flat band \|normalised slope\| ≤ 0.025 %/session. | — (confirms D-OPEN-2) | A02 R-A02-025 |
| D-R02 | Extension matrix and market regime | D-OPEN-4 confirmed: % close above the 50-SMA, LOW 15/10/5, MEDIUM 25/15/8, HIGH 40/25/12 (bull/sideways/bear). Regime: bullish = benchmark above a rising 150-SMA, bearish = below a falling 150-SMA, else sideways. | OPEN-A07-8 | A02 R-A02-027, A07 R-A07-022. EXTREME row set by D-R31 |
| D-R03 | Entry order mode | Default `CLOSE_CONFIRMED`: buy in the next session after a daily close above the ceiling on ≥ 2× volume. The buy-stop offset is not used in the default mode; a resting buy-stop is not canonical (variant only). | OPEN-A06-1, OPEN-A06-2 | A06 R-A06-023, R-A06-030; S07, S30 |
| D-R04 | Buyer area and stop offset | Buyer area = most recent swing low (a low with 5 higher lows on each side) within the last 3 months. Protective stop = swing low − 1 × ATR(14); then the D-C08 volatility check. | OPEN-A07-4, OPEN-A07-5 | A07 R-A07-010, R-A07-042 |
| D-R05 | Volatility-scaled thresholds (principle) | Detection and entry thresholds scale with the volatility class. The stock's own class is the default; funds and baskets use the class of their industry proxy. | — (principle) | A08 R-A08-032; A04, A06 parameter tables |
| D-R06 | Base detection | LOW/MEDIUM/HIGH: prior decline ≥ 15/25/35 %; range width ≤ 20/30/50 %; ceiling = highest close in the base; touch tolerance 2/3/5 %; minimum 2 touches; minimum duration 3 months (D-C02). | OPEN-A04-1, OPEN-A04-2, OPEN-A04-3 | A04 R-A04-016, R-A04-017. EXTREME touch tolerance set by D-R32 |
| D-R07 | Setup distance and no-chase | SETUP when the close is within 3/5/8 % below the ceiling (LOW/MEDIUM/HIGH). No chase when the next-session open is > 3/5/8 % above the ceiling: wait for a second-chance pullback. | OPEN-A06-3, OPEN-A06-4 | A06 R-A06-017, R-A06-034 |
| D-R08 | Earnings blackout | No new buy within 2/5/10 sessions (LOW/MEDIUM/HIGH) before a scheduled earnings date; buying after the report is allowed. | OPEN-A06-5 | A06 R-A06-019; S30 |
| D-R09 | Total open risk | No portfolio cap on total open risk. The sum of risk at stop is displayed in the portfolio view only. | OPEN-A08-6 | A08 R-A08-033, A09 R-A09-066, PER-01 |
| D-R10 | Volatility metric | ATR%(14) = ATR(14) / close × 100, averaged over the last 63 sessions; the class is reassessed at the weekly review. | OPEN-A08-7 | A08 R-A08-009 |
| D-R11 | Volatility classes incl. EXTREME | Classes LOW < 1, MEDIUM 1–< 2, HIGH 2–< 4, EXTREME ≥ 4 %/day ATR%; the 2–3 band is HIGH (confirmed). EXTREME: stop band 25–35 %, base width ≤ 65 %, prior decline ≥ 35 % (as HIGH), setup/no-chase 12 %, earnings blackout 10 sessions; single stocks only at half risk (`risk_pct` 0.5 %), otherwise via fund/basket. | OPEN-A08-3 | A08 R-A08-009, R-A08-011, R-A08-031 |
| D-R12 | Gap-test breach of an existing position | Flag immediately and put a trim-to-cap item on the next weekly agenda (suggested, journaled if skipped, never automatic). Growth from gains is tolerated up to 1.5 × the gap cap before the trim is required. | OPEN-A08-8 | A08 R-A08-016, R-A08-034 |
| D-R13 | Emergency-buffer shortfall | Warning only; no buy block. | OPEN-A09-7 | A09 R-A09-061. R13's note on the creation of a breach is superseded by D-R14 |
| D-R14 | Buy that would create a concentration breach | Warning only (not blocked). Buys into an already-breached bucket stay blocked (D-C11). | OPEN-A09-6 | A06 R-A06-010, A08 R-A08-005, A09 R-A09-012, R-A09-015 |
| D-R15 | Quick win | Take half at +4/+5/+6/+6 % (LOW/MEDIUM/HIGH/EXTREME), active only while the market regime is bearish; otherwise the extension matrix (D-R02) applies. | OPEN-A07-6 | A07 R-A07-023; S30 |
| D-R16 | Next-session exit order type | Next-session exits (trend exit, remainder exit, profit-taking partials) use market-on-open orders; the protective broker stop stays live in parallel. | OPEN-A07-3 | A01 R-A01-036, A07 R-A07-040 |
| D-R17 | Instruments with < 150 sessions | Tradable. The 50-SMA acts as substitute trend exit until 150 sessions exist; the "never below the 150-SMA" entry check is not applicable until then; the 3-month base minimum still applies. | OPEN-A07-7 | A06 R-A06-006, R-A06-013, A07 R-A07-009 |
| D-R18 | Gating view | Local green is required for buy eligibility; a global red status is a warning only. | OPEN-A02-1 | A02 R-A02-016, R-A02-041 |
| D-R19 | Fundamentals staleness and burn proxy | Fundamentals older than 2 quarters → INSUFFICIENT_DATA, treated as a veto (fail-safe). When only a GAAP loss is available, it is used as the burn proxy, flagged "proxy", and allowed. | OPEN-A05-3, OPEN-A05-8 | A05 R-A05-017, R-A05-018 |
| D-R20 | Industry proxy required; who is investing | Every industry MUST have a representative ETF or index (`IndustryProxy`) so it can be charted and filtered. The scoreboard also shows who is investing (institutional money flow per industry). | — (new requirement; answers OPEN-A01-2 with D-R24) | A01 R-A01-043, A02 R-A02-043 |
| D-R21 | IndustryProxy selection order | Most liquid pure-play ETF > official industry index (S&P, MSCI …) > computed equal-weight basket of the most liquid members (min 5). The proxy type is shown; every industry is chartable and filterable. | — (new requirement) | A01 R-A01-044..046 |
| D-R22 | Money-flow evidence per industry | New evidence entities: ETF fund flows (creations/redemptions $), 13F institutional holding changes (quarterly, ~45 d lag, US), volume footprint (all markets, real time; A04), insider transactions (Form 4 etc.), congressional trading disclosures (US STOCK Act PTRs, up to 45 d lag). Retail flow is not selected. Evidence and views only, never standalone buy triggers (entry stays per D-C06). | — (new requirement) | A04 R-A04-039..044, A02 R-A02-043 |
| D-R23 | Survival-gate debt veto | Minimum interest cover (EBIT / interest, TTM) by size × volatility class (LOW/MEDIUM/HIGH/EXTREME): mega/large > $10B 1.5/2/3/4; mid $2–10B 2/3/4/5; small/micro < $2B 3/4/5/6. Veto if below the threshold, independently of the runway test (amended by D-R30; originally "AND cash runway < 2 years"); financials are exempt (own regulatory ratios). Market-cap tiers in USD equivalent. | OPEN-A05-4 | A05 R-A05-016. A D/E veto is not adopted. Amended by D-R30 (independent veto) |
| D-R24 | Scoreboard level | Default ranking level = GICS Industry (74); drill-down both ways (11 sectors, 25 industry groups, 163 sub-industries), each level with its own proxies (D-R21). | OPEN-A01-2 | A01 `classification.scoreboard_level`, A02 R-A02-042 |
| D-R25 | Role of flow evidence | A combined smart-money evidence panel per industry and per stock (dated, sourced entries). Strong insider/institutional buying raises watchlist priority; heavy insider selling (insider flip, S23) raises a review flag; never an entry or exit trigger. | — (new requirement) | A04 R-A04-041..042, A05 R-A05-044, A06 R-A06-035, A07 R-A07-041, PER-01 |
| D-R26 | Scorecard pillars | The scorecard has three pillars, Quality, Growth and Cash Flow; this replaces the "four questions" group structure. | — (structure; values in D-R28) | A05 R-A05-022 |
| D-R27 | June 2026 FOMC vote | Keep both observations (S08 unanimous, S06 8–4), flag the conflict per D-C22, verify against the Fed statement at data integration. | OPEN-A11-5 | A11 R-A11-048, EX-A11-01 |
| D-R28 | Scorecard weights and pass score | Lens-dependent pillar weights: mature lens Quality 40 / Growth 20 / Cash Flow 40; growth lens Quality 20 / Growth 50 / Cash Flow 30. Each pillar scores 0–100 against explicit thresholds and the peer median; composite pass ≥ 60. Lens chosen per company (S10–S12 quality vs growth lens). The score stays an optional confirmation (D-C03). | OPEN-A05-7 | A05 R-A05-030, R-A05-046; intra-pillar criterion weights equal (D-DEF-21) |
| D-R29 | Valuation | Valuation (P/E, EV/sales …) is context only, shown with a peer comparison; never part of the score or a gate. | — | A05 R-A05-034, R-A05-045 |

## Decisions on open points (round 3, 2026-10-26)

Decided by the product owner on 2026-10-26 (resolutions R30–R45). `D-Rnn` corresponds to resolution `Rnn`; volatility classes as in round 2.

| ID | Topic | Decision | Closes (OPEN ids) | Sources/notes |
|---|---|---|---|---|
| D-R30 | Debt veto independent of runway | The interest-cover test is an independent veto: cover below the size × volatility-class minimum (D-R23 matrix) rejects regardless of runway. The runway test (≥ 2 years, D-C03) remains a separate veto. Financials stay exempt. Amends D-R23 (removes "AND runway < 2 years"). | OPEN-A05-9 | A05 R-A05-016, EX-A05-11; amends D-R23 |
| D-R31 | Extension matrix, EXTREME row | EXTREME = 60 / 35 / 18 % close above the 50-SMA (bullish / sideways / bearish). | OPEN-A07-10 | A07 `exit.extension_threshold_pct[extreme]`, R-A07-022, EX-A07-28 |
| D-R32 | Ceiling touch tolerance, EXTREME | 8 % below the ceiling. | OPEN-A04-9 | A04 `volume.base_ceiling_touch_tolerance_pct`, R-A04-017 |
| D-R33 | Smart-money evidence thresholds | Parameters. STRONG BUYING = ≥ 2 independent sources positive within 90 days, where positive means: ETF net inflow over 4 weeks > 5 % of AUM; 13F institutional ownership up ≥ 2 pp QoQ; an insider cluster of ≥ 2 open-market buys; ≥ 2 congressional buys. HEAVY SELLING = ≥ 3 insider open-market sells within 30 days, or institutional ownership down ≥ 3 pp QoQ. | OPEN-A04-10 | A04 R-A04-042, R-A04-045, R-A04-046, EX-A04-13, EX-A04-14 |
| D-R34 | Stop raise mode | Default `structure`: at each weekly review the stop is raised to the new last buyer area (most recent swing low − 1 × ATR(14)) when that level is higher than the current stop. Breakeven and gain-threshold modes remain optional. | OPEN-A07-9 | A07 `exit.stop_raise_mode`, R-A07-017, EX-A07-29 |
| D-R35 | Trend exit has no buffer and no slope condition | Any daily close below the 150-SMA fires the trend exit; `exit.trend_close_buffer_pct` = 0 and `exit.trend_requires_rising_ma` = false are fixed. | OPEN-A07-1, OPEN-A07-2 | A07 R-A07-006, R-A07-008 |
| D-R36 | Position cap basis | The 10 % per-position cap applies per company, measured look-through across all holdings including funds. Diversified sector/industry funds are not positions for this cap; they are limited by the 25 % sector/industry cap (D-C11). This makes S17-style holdings of 3 funds at ~25 % feasible. | OPEN-A09-1, OPEN-A13-7 | A09 `portfolio.position_cap_basis`, R-A09-011; A08 EX-A08-01; A13 R-A13-048, EX-A13-05 |
| D-R37 | `prf-beginner-index` entry and exit | The canonical A06 entry checklist applied to the S&P 500 tracker (base breakout, or a pullback to the rising 50-SMA as the A06 second-chance entry) plus the A07 150-SMA trend exit. Up to 3 concurrent lots, each with its own stop and targets. | OPEN-A13-2, OPEN-A13-8 | A13 R-A13-037, R-A13-067 |
| D-R38 | Bond funds | Bond funds are strategic allocation holdings: bought to target weight on the staircase, rebalanced at the monthly review, no scoreboard gate and no breakout entry. Exception: high yield (step 4) also gets the 150-SMA trend exit. | OPEN-A10-5 | A10 R-A10-044, R-A10-045 |
| D-R39 | Gold in the signal engine | All gold forms (physical/allocated, ETFs/ETCs, miners) go through the signal engine: breakout entry per A06, exits per A07. S28 level-based buying ("add toward $4,000") is not canonical; written levels may only be watchlist alerts. Size before timing still applies (sizing, concentration). Physical gold has no live broker stop: it exits via price alert + manual sale and is flagged as a sanctioned unprotected-position exception. | OPEN-A11-3 | A11 R-A11-041, R-A11-049; A07 R-A07-043 (exception to R-A07-003); A01 PR-A01-04 |
| D-R40 | Fractional shares and rounding | Fractional shares are allowed iff `Broker.supports_fractional`; otherwise floor to whole shares, and 0 shares means no trade. Tranches of 3 are floored per tranche, the remainder is added to the last tranche. | OPEN-A08-1, OPEN-A13-5 | A08 R-A08-035; A13 R-A13-068; A01 `Broker` |
| D-R41 | Paper fill model | Paper fills at the next-session open plus slippage by volatility class LOW 0.05 / MEDIUM 0.1 / HIGH 0.2 / EXTREME 0.4 %; stops fill at the worse of the stop price and the gap open. | OPEN-A12-4 | A12 R-A12-084, EX-A12-13 |
| D-R42 | Classification and benchmarks worldwide | GICS for all markets (one consistent global view). Local benchmarks: US S&P 500, UK FTSE All-Share, EU STOXX 600, DE CDAX, JP TOPIX, KR KOSPI, CN CSI 300, AU S&P/ASX 200, CA S&P/TSX Composite, IN Nifty 500; global MSCI ACWI. A multi-listed company is governed by its primary listing market. | OPEN-A01-1, OPEN-A01-4, OPEN-A01-5 | A01 R-A01-007, R-A01-008, R-A01-048; amends D-C14, extends D-C15b |
| D-R43 | Liquidity floors and proxy purity | Stocks: 20-day average daily traded value ≥ $5M (USD equivalent). ETFs: AUM ≥ $100M and ADV ≥ $2M. An industry ETF qualifies as industry proxy or basket only with ≥ 60 % of holdings in that industry (D-R21). | OPEN-A01-3, OPEN-A05-2 | A01 R-A01-049, R-A01-050; A05 R-A05-007 |
| D-R44 | Entry tranches and fading volume | Default entry behaviour: 60 % of the intended position at the breakout / 40 % reserved for a second-chance pullback to the ceiling, within the same 1 % risk budget (both tranches together ≤ the effective `sizing.risk_pct`); the second-chance option is enabled by default (user may disable → 100 % at the breakout). Profiles may override (beginner index: lots, D-R37; momentum rotation: 100 % at rebalance). A FADING-volume flag on a SETUP is a warning only (≥ 2× breakout volume is still required). | OPEN-A06-6, OPEN-A06-7 | A06 R-A06-037, R-A06-038 |
| D-R45 | Theme, country and scenario caps | Theme cap 30 % (look-through); single country excluding the home market 60 %; contrarian macro-scenario exposure 15 %. A buy that would create a breach warns (as D-R14); buys into an already-breached theme, country or scenario bucket are blocked (as D-C11). | OPEN-A09-2, OPEN-A09-3 | A09 R-A09-040, R-A09-043, R-A09-068 |

## Defaults by recommendation (reviewable)

The user chose "my defaults, marked for review" for every remaining open point. Each default below is a conservative practitioner convention consistent with the decisions above and with the principle that volatility drives levels and exposure. They are binding until reviewed; a review result becomes a new `D-…` entry.

| ID | Closes | Default | Rationale | Review status |
|---|---|---|---|---|
| D-DEF-01 | OPEN-A01-6 | A node with fewer than 5 eligible members and neither an ETF nor an official index has no valid proxy: `data_quality = insufficient`, shown under its parent node, and its companies are not buy-eligible through that node; re-checked at each monthly review. | Fail-safe; an unproxied node cannot be gated by RS (D-R20). | pending user review |
| D-DEF-02 | OPEN-A02-2 | Top RS group size = ceil(20 % × ranked entries). | Yields the S17 top 3 of 11 sectors; never an empty group. | pending user review |
| D-DEF-03 | OPEN-A02-3 | An active RS-deterioration flag clears at the first monthly review with `cond_m` = false (back in the top RS group) and a status other than red. | Symmetric with the raising rule; red keeps the D-C27 block. | pending user review |
| D-DEF-04 | OPEN-A02-4 | "Recent high" = highest daily close over the last 252 sessions (one year). | Market convention for correction/bear labels. | pending user review |
| D-DEF-05 | OPEN-A02-5 | Heatmap move strength is volatility-scaled: strong if \|relative return\| ≥ 1.0 × ATR%(14, 63-session avg) of the proxy × √(sessions in the timeframe: day 1, week 5, month 21); weak if < 0.5 × that value; otherwise moderate. | Volatility drives levels (D-X principle); the same move means more in a calm sector. | pending user review |
| D-DEF-06 | — (A02 proposed default) | Bear-market label at ≥ 20 % below the recent high (correction ≥ 10 %). | Standard convention; confirms the former proposal. | pending user review |
| D-DEF-07 | OPEN-A03-1 | Sahm rule, standard definition: 3-month average unemployment rate minus the minimum of that 3-month average over the prior 12 months ≥ 0.50 pp. | Original Sahm (2019) definition. | pending user review |
| D-DEF-08 | OPEN-A03-2 | Score bands on `score_ratio` = total_score / number of scored indicators: strongly positive ≥ +0.5 (early/mid); mildly positive +0.2 to < +0.5 (mid/early late); near zero > −0.2 and < +0.2 (late/transition); mildly negative > −0.5 and ≤ −0.2 (late, recession risk rising); strongly negative ≤ −0.5 (recession risk). | Normalising keeps bands valid when the indicator count changes. | pending user review |
| D-DEF-09 | OPEN-A03-3 | Direction = sign of the change of the series average over the window vs the same average one window earlier: monthly series 3-month average vs 3 months earlier; weekly series 4-week average vs 13 weeks earlier; daily series 20-session average vs 63 sessions earlier; "flat" if \|change\| < 0.25 σ. "Sustained" = same condition on ≥ 3 consecutive monthly readings (13 weeks, 63 sessions); "sharp"/"rapid" = change ≥ 1.5 σ, σ = standard deviation of the indicator's window changes over the prior 60 months; PMI "comfortably > 50" = ≥ 52 for 3 consecutive months, "well below 50" = ≤ 45. | Volatility-scaled thresholds per indicator; avoids one-print signals (S18, S20). | pending user review |
| D-DEF-10 | OPEN-A03-4 | Style proxy pair: US Russell 1000 Growth vs Russell 1000 Value (e.g. IWF/IWD); other markets the MSCI <market> Growth vs MSCI <market> Value indices (or tracking funds); global MSCI ACWI Growth vs Value. | Standard, rules-based style indices available per market. | pending user review |
| D-DEF-11 | OPEN-A03-5 | Confidence starts `high` and drops one level for each failed check (single majority, score-band consistency, market confirmation), minimum `low`; `transition` is always `low`. | Confirms the operationalisation of S18 in R-A03-019. | pending user review |
| D-DEF-12 | OPEN-A03-6 | Communication Services → growth group; Real Estate → cyclical group. | GICS 2018 move of internet media to Communication Services; real estate is rate- and cycle-sensitive (S20 early-cycle leader). | pending user review |
| D-DEF-13 | OPEN-A04-4 | Fading-volume window 20 sessions, segment k = 5 sessions; flag when the close rose over the window and fadingRatio ≤ 0.6. | One month of rally; a 40 % volume drop is material and robust to daily noise. | pending user review |
| D-DEF-14 | OPEN-A04-5 | Staircase: swing points with strength 5 (as D-R04), at least 3 consecutive higher swing highs and 3 higher swing lows, each pullback ≤ the class stop-band maximum (LOW 8, MEDIUM 15, HIGH 25, EXTREME 35 %). | Reuses the buyer-area swing definition; pullback depth scaled by volatility. | pending user review |
| D-DEF-15 | OPEN-A04-6 | Kill switch fires when ≥ 60 % of an industry's tracked members (minimum 3 tracked) set their peak close within the 72-hour window and reverse. | Clear majority; avoids single-name noise. | pending user review |
| D-DEF-16 | OPEN-A04-7 | No per-industry or per-class breakout multiples: the single 2.0× minimum (D-C01) applies to every instrument. | Volatility already scales base and entry thresholds (D-R05); the volume confirmation stays uniform. | pending user review |
| D-DEF-17 | OPEN-A04-8 | Non-US insider data from the official regulatory feed, lag = statutory maximum: EU/UK MAR Art. 19 PDMR notices 3 business days; CA SEDI 5 calendar days; AU ASX Appendix 3Y 5 business days; KR DART executive ownership reports 5 business days; JP officer trading reports by the 15th of the following month; IN SEBI PIT 4 trading days; other markets: no insider coverage (panel shows "not covered"). | Official sources only; the lag is labelled per D-R22. | pending user review |
| D-DEF-18 | OPEN-A05-1 | Default single-stock condition (all must hold, recorded with a one-line written reason): survival PASS; stock RS vs its industry proxy > 0 over 3 and 6 months; effective volatility class not EXTREME; the company is ≥ 5 % of the industry proxy or in its top 10 holdings. | Basket-first (S13, S25); a single stock must beat its own basket and be a real industry constituent. | pending user review |
| D-DEF-19 | OPEN-A05-5 | Earnings consistency over 4 quarters (EPS non-decreasing). | S12 example; one fiscal year. | pending user review |
| D-DEF-20 | OPEN-A05-6 | Peers = up to 4 companies of the same GICS sub-industry (else industry) in any market, same market-cap tier preferred, ranked by closeness of TTM revenue (absolute log difference); fewer than 2 peers → peer-relative criteria N_A. | Transparent and reproducible; matches S11/S12 peer sets. | pending user review |
| D-DEF-21 | — (A05 proposed default) | Scorecard criterion weights within a pillar are equal. | D-R28 fixes pillar weights only; equal weights avoid hidden emphasis. | pending user review |
| D-DEF-22 | OPEN-A08-2 | Fractional Kelly needs ≥ 30 closed live trades; k ≤ 0.5 (full Kelly never offered). | Minimum sample for a usable win-rate estimate (S15 estimation error). | pending user review |
| D-DEF-23 | OPEN-A08-4 | BIG_WIN = realised gain ≥ +2 R (2 × planned risk); SMALL_WIN = gain > 0 and < 2 R. | R-multiple is volatility-neutral (risk already scaled by stop distance). | pending user review |
| D-DEF-24 | OPEN-A08-5 | Tier stress maximum impact = 2 % of equity (same as the gap budget): T2 weight ≤ 4 % (−50 %), T3 weight ≤ 2 % (−100 %). | One consistent survivability budget (D-OPEN-3). | pending user review |
| D-DEF-25 | OPEN-A08-9 | First 3 live trades at `sizing.initial_live_risk_pct`. | S07 weeks 9–10: 1 + up to 2 trades. | pending user review |
| D-DEF-26 | OPEN-A09-4 | Fund composition older than 35 days → exposures from that fund are flagged stale (still computed). | Monthly holdings publication plus a short grace period. | pending user review |
| D-DEF-27 | OPEN-A09-5 | Low-diversification flag when the correlation of daily returns between two holdings or buckets is ≥ 0.85 over the last 63 sessions. | Same window as the volatility class (D-R10); S29's 0.91 qualifies. | pending user review |
| D-DEF-28 | OPEN-A10-1 | `bonds.max_staircase_step` = 3 (investment grade) for every profile; the muni side step (5, risk low–medium) is allowed for US tax residents whenever the maximum is ≥ 2; steps 4 and 2 above it need an explicit rule-set change. | Conservative: no high-yield or EM credit by default. | pending user review |
| D-DEF-29 | OPEN-A10-2 | HY OAS < 300 bp is labelled "thin cushion". | Well below the long-run HY average (~450–500 bp); 246 bp (S09) qualifies. | pending user review |
| D-DEF-30 | OPEN-A10-3 | Duration ≤ 3 years = short; ≥ 7 years = long; in between = intermediate. | Common fund-category boundaries; SGOV/VCSH short, LQD long. | pending user review |
| D-DEF-31 | OPEN-A10-4 | Muni state tax is configured per user residence in `TaxContext`: in-state munis exempt from the residence state's tax, out-of-state munis taxed at the state rate; national muni funds are treated as out-of-state unless the fund publishes its in-state share. | Matches US state practice; keeps tax facts dated and user-owned. | pending user review |
| D-DEF-32 | OPEN-A11-1 | Values disagree when \|a − b\| > max(1 % of \|b\|, one unit of the last reported digit); "~" values use ±5 %; ranges conflict only if they do not overlap. | Separates rounding from real disagreement. | pending user review |
| D-DEF-33 | OPEN-A11-2 | Stale after: daily market series (yields, spreads, prices) 5 sessions; weekly series (claims, fund flows) 14 days; monthly releases (CPI, payrolls, PMI) 45 days; quarterly series (GDP, COFER, 13F, CB gold) 120 days; annual figures, estimates and forecasts 400 days. | One publication cycle plus a short grace period. | pending user review |
| D-DEF-34 | OPEN-A11-4 | Recommend a professional allocated vault when physical holdings exceed $25,000 (USD equivalent). | Typical home-insurance limit for precious metals. | pending user review |
| D-DEF-35 | OPEN-A11-6 | Numeric invalidation signs for TH-01…TH-06 and TH-08…TH-15 as listed in A11 §8.2. | Each qualitative sign gets a measurable threshold and source. | pending user review |
| D-DEF-36 | OPEN-A12-2 | `risk.fourth_outcome_review_drawdown_pct` allowed range 15–25 (stricter only). | 25 % is the source value; a user may only review earlier. | pending user review |
| D-DEF-37 | OPEN-A12-5 | Keep S07's five skills for total and band; add `scoreboard_reading` and `exit_discipline` as two extra rated skills used for coaching focus only (not in the total). | Keeps S07 band calibration; covers the method's own steps. | pending user review |
| D-DEF-38 | OPEN-A12-6 | Each Portfolio keeps its own Routine and ReviewSession records; several Portfolios of one household MAY be scheduled on the same day and reviewed back to back; limits are evaluated per Portfolio. | Preserves per-portfolio audit trails and rules. | pending user review |
| D-DEF-39 | OPEN-A13-1 | Minimum 13 weeks (one quarter) between profile switches. | Enough trades and reviews to judge a profile; prevents P/L-driven switching. | pending user review |
| D-DEF-40 | OPEN-A13-3 | `profile.beginner_index.profit_targets_pct`: 3 strictly ascending values, each 5–50 %. | Brackets the S14 example 10/15/25. | pending user review |
| D-DEF-41 | OPEN-A13-4 | Breadth overlay: when > 50 % of universe members close below their own 200-SMA at month end, the equity target exposure is halved (residual to `risk_off_target`). | "Most" = majority; halving is a standard partial de-risking step. | pending user review |
| D-DEF-42 | OPEN-A13-6 | Profile override keys are exactly the owning aspects' parameter keys (A02–A09 §4, e.g. `exit.fixed_trailing_stop_pct`, `entry.second_chance_enabled`); no aliases. | Integration naming task; one key namespace. | pending user review |
