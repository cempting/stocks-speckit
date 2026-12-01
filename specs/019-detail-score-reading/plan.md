# Implementation Plan: Detail Company Score Reading

**Branch**: `019-detail-score-reading` | **Date**: 2026-11-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/019-detail-score-reading/spec.md`

The planning input `017` names the stock-detail surface this feature amends. It does not reopen
feature 017's price chart, Discovery list score, screening consolidation rule, or industry ticker
label.

## Summary

Replace the stock-detail peer scorecard and fundamental pillar card with one company-score
reading, and stop drawing consolidation intervals on that detail chart. Keep feature 017 User
Story 1's price, volume, and moving-average chart. Keep the Discovery contained-stock list peer
Total Score and its one-cohort calculation. Leave screening's `industry-range-windows-v1`
detector unchanged.

The reading remains a pure function over prepared evidence. The 2026-11-23 amendment permits
bounded additional requests to the selected source for active-view stock and ETF prices and
stock facts; it does not add a provider or insider-trade workflow. The subsequent stock-list
amendment explicitly adds a separate reviewed quarantine store and an opt-in local operator tab.
Find a stock stops requesting a peer score
solely to feed the removed detail card. Discovery still calculates the list cohort and does not
copy the company score back onto list rows.

## Technical Context

**Language/Version**: Python 3.12.

**Primary Dependencies**: Existing Streamlit application, Altair, pandas, and the internal
`market-data` workspace package. No new dependency.

**Storage**: Reuse company-evidence and list-cohort state as before. Add one explicitly
configured, local durable operator-managed quarantine store, separate from successful market-data
caches. Do not retain operator secrets or user session tokens there. The company score is derived
for the active detail render and not written into the list-score session result.

**Testing**: Existing pytest unit and AppTest suites, Ruff, and strict Pyright. Deterministic
fixtures only. Live-provider tests stay excluded from the default check.

**Target Platform**: Existing Streamlit application in desktop and phone browsers.

**Project Type**: Python/Streamlit application with a shared domain package.

**Performance Goals**: Measure remote/provider invocation counts for the same representative
stock/ETF active-view sequence before and after the amendment. Reduce that count, and make zero
remote calls on an unchanged fresh rerun. Record elapsed timings without promising a percentage.
Historical coverage depends on the selected source; display at most five scoreable quarters.
Also record a separately identified workflow-level baseline and comparison through the actual
stock and ETF views and their actual cache layers. Record any absent Streamlit price cache
without adding one to manufacture the baseline. Report cache, provider, and mocked downloader
calls separately; do not treat mocks as measured HTTP calls or invent a pre-change baseline.

**Constraints**:

- Extend the existing shared price provider, cache and company-evidence path as well as detail.
  Add only the explicitly approved opt-in quarantine operator tab and separate quarantine store;
  do not add a second provider or speculative ETF metadata fetch.
- Detail chart history, candle colors, ranges, and moving averages stay on the feature 017 path.
- Detail must pass no consolidation interval or window into the chart. The chart primitive may keep
  its optional overlay parameters. Screening continues to own `industry-range-windows-v1`.
- The Discovery list Total Score remains the feature 014 peer score from the one list cohort in
  `score_industry.py`. This feature must not change that formula, fallback rule, or row label.
  Keep results only while their underlying uses are permitted; explicitly mark affected scores
  without permitted required inputs as non-score states.
- Expand the company-evidence bundle with valid source facts and bounded active-stock requests.
  Missing insider ownership and interest cover remain uncounted; never invent their values.
- Label an eligible source-provided current multiple as retrieved-current, with retrieval time
  and any unknown observation date. Historical use requires dated observation and availability
  evidence; retrieval time alone is not proof.
- If an available current score has no established fiscal period, show "financial period
  unavailable" alongside any retrieved-current provenance; do not infer a fiscal period.
- A last successful, permission-eligible exact-request result may be displayed for at most 24
  hours after retrieval following a failed refresh, labeled stale with time and failure.
  It is never a successful refresh or a silently fresh scoring input.
- Missing and not-meaningful facts are excluded. A reported zero remains a reported zero.
  Dividends is uncounted for an explicit non-payer or when neither eligible dividend yield nor
  payout is positive. Otherwise both eligible components count, including a zero yield with a
  positive payout.
- Round displayed points and the 0–100 score half up, away from zero. Do not use Python's
  banker's `round`.
- Chart and score reading share no pixels and keep at least a 16px gap, or the reading stacks
  fully under the chart, at 1440px and 390px.
- A company-score failure stays explicit and must not hide a valid chart, profile, or quarterly
  history. The reverse is also required. A list-score failure is not a company score, and a
  company score is not written back as a list Total Score.

**Scale/Scope**: Price history for active stock and ETF views; additional company-detail facts
for one open verified stock. The existing Discovery list cohort retains its required fundamental
loads for verified, authorized members and uses, separately from detail acquisition. Seven pillar
budgets, at most eight comparable quarters and five displayed score-history points. No extra CAP
fetch or multi-stock company-score batch.

## Constitution Check

### Initial Gate (before Phase 0)

This gate describes the original detail-only slice. The later stock-list amendment supersedes
its no-new-tab and detail-only scope statements only for the approved CAP presentation,
symbol-equivalence notice, quarantine store and opt-in operator tab.

| Principle or constraint | Status | Plan application |
|---|---|---|
| I. Keep It Simple | PASS | Replace the detail-only 1–10 pillar card with the required 0–100 reading. Do not add a second scoring service. |
| II. Lean Delivery | PASS | Limit the change to detail presentation, the detail score function, and the lookup request that existed only for the removed card. |
| III. YAGNI | PASS | Fetch only facts and history required by active views; no insider ledger or speculative ETF metadata. |
| IV. Avoid Waste | PASS | Reuse fresh evidence, measure active-view requests and stop the unused lookup peer-score request. |
| V. Separation of Concerns | PASS | Domain scoring does not fetch or render. Workflows keep list scoring. Detail rendering does not own screening detection. |
| VI. High Cohesion, Low Coupling | PASS | The score function accepts prepared facts. UI maps the existing evidence bundle and does not import peer-percentile math. |
| Python/Streamlit and navigation | PASS | Stay on the current detail surface. No new tab or router. |
| Single provider, caching, permissions | PASS | No new source. Cache exact eligible requests; explicitly label retained stale successes and failures. Rights review remains a release gate. |
| Session state, data minimization, errors | PASS | Do not store the company score in the list cohort session result. Failures stay distinct. |
| Responsive UI and validation | PASS | Reuse the current chart/score separation rule for one reading. Browser checks remain 1440px and 390px. |
| Test-first and documentation gates | PASS | Extend the existing pillar and detail tests before implementation. Browser usability stays a human gate. |

The user selected request-count acceptance, partial results, and a 24-hour stale-display limit.
Feature 017 remains the owner of the price chart, list
score, and screening detector. This plan supersedes only 017's detail consolidation presentation
and dual-card presentation.

### Post-Design Gate

| Principle or constraint | Status | Post-design note |
|---|---|---|
| I–VI and application constraints | PASS | The reading is derived, not stored. Typed shared-provider outcomes add no provider or public HTTP API; the separately approved quarantine store is limited to the operator workflow. |
| Responsive separation | PASS | The UI contract keeps the 16px gap or full stack and forbids chart coverage of the reading. |
| Ownership boundaries | PASS | List Total Score and screening consolidation stay in their feature 017 contracts. |
| Stock-list amendment and operator workflow | PASS with release gates | Approved fifth tab is local-only, opt-in and authorized; state changes use a separate scoped store. Deployment must enforce local access and satisfy security and browser gates before enablement. |

## Project Structure

### Documentation (this feature)

```text
specs/019-detail-score-reading/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── company-score.md
│   ├── stock-detail-reading.md
│   ├── stock-list-quarantine.md
│   └── yfinance-fetching.md
└── tasks.md                 # /speckit-tasks, not this command
```

### Source Code (repository root)

```text
packages/market-data/src/market_data/domain/fundamental_pillars.py
src/market_leadership/ui/components/stock_detail.py
src/market_leadership/ui/workflows/stock_lookup.py
src/market_leadership/ui/workflows/discovery_page.py
src/market_leadership/application/ports.py
src/market_leadership/application/request_market_data.py
src/market_leadership/application/load_stock_history.py
src/market_leadership/application/load_company_evidence.py
src/market_leadership/application/score_industry.py  # CAP evidence propagation only, if needed
src/market_leadership/application/quarantine.py   # planned
src/market_leadership/infrastructure/yfinance_provider.py
src/market_leadership/infrastructure/massive_provider.py
src/market_leadership/infrastructure/parquet_provider.py
src/market_leadership/infrastructure/yfinance_fundamentals.py
src/market_leadership/infrastructure/market_data_cache.py
src/market_leadership/infrastructure/quarantine_store.py   # planned
src/market_leadership/config.py
src/market_leadership/app.py
src/market_leadership/ui/cache.py
src/market_leadership/ui/components/progressive_tape.py
src/market_leadership/ui/operator_auth.py                  # planned
src/market_leadership/ui/workflows/quarantine_operator.py  # planned
packages/market-data/src/market_data/domain/fundamentals.py
packages/market-data/src/market_data/domain/company_evidence.py
tests/benchmarks/test_active_view_workflow.py
tests/unit/domain/test_fundamental_pillars.py
tests/app/test_stock_detail.py
tests/app/test_stock_lookup.py
tests/app/test_discovery.py
```

Unchanged owners:

```text
src/market_leadership/application/consolidation_windows.py
packages/market-data/src/market_data/domain/consolidation.py
src/market_leadership/ui/sector_chart.py          # overlay stays optional and unused by detail
```

**Structure Decision**: Keep the current multi-package layout and shared provider/cache boundaries.
Do not add a parallel score module or unrelated page. The approved stock-list amendment changes
the existing tape and adds only the opt-in operator tab and separate local quarantine store.

## Phase 0: Research Decisions

Decisions and rejected alternatives are in [research.md](research.md). No technical-context item
remains unresolved.

## Phase 1: Design & Contracts

- [Data model](data-model.md) defines the derived company-score reading, pillars, components, and
  quarter history. It does not redefine the list Total Score or daily chart observations.
- [Company score contract](contracts/company-score.md) defines budgets, ends, exclusion, rounding,
  labels, and history calculation.
- [Stock detail reading contract](contracts/stock-detail-reading.md) defines what the detail shows
  and which feature 017 presentation rules this feature supersedes.
- [Fetch contract](contracts/yfinance-fetching.md) specifies request identity, per-symbol
  outcomes, freshness, failure visibility and temporal provenance for the amendment.
- [Stock list and quarantine contract](contracts/stock-list-quarantine.md) defines CAP labels,
  failure attribution, reviewed exclusions, operator authorization and recovery.
- [Quickstart](quickstart.md) defines the offline validation commands and expected outcomes.
- No public HTTP API is introduced. The later stock-list amendment adds the explicitly scoped
  local SQLite quarantine schema described in the new contract.

### Dependency and Implementation Boundaries

1. Replace `score_fundamental_pillars` with a company-score function that accepts prepared numeric
   facts and optional per-quarter fact sets. It must not fetch data, read session state, or call
   peer scoring.
2. Expand the verified company-evidence bundle for facts the selected source can support, then
   map it in `stock_detail.py`. Fetch only missing active-stock evidence when justified and
   bounded. If ownership or interest cover is unavailable, exclude that component.
3. Compute EPS consistency for this reading from loaded diluted-EPS observations as the share of
   comparable year-over-year growth quarters. Do not change feature 002's existing EPS consistency
   metric, which counts positive EPS values and is a different measure.
4. Treat non-positive or missing earnings as a not-meaningful price-to-earnings component. Do not
   score that multiple.
5. Use one cash-flow sign component. Prefer free cash flow when present; otherwise use operating
   cash flow. Do not let both signs consume the cash-flow budget.
6. Render one "Company score" reading in the current score area. Remove the "Peer scorecard" and
   "Fundamental pillars" subsections from detail. Show pillar points, completeness, component
   values, ends, and the non-advisory sentence without hover.
7. Stop rendering consolidation evidence on the detail and pass no interval or window into the
   chart. Do not change the screening detector or its tests except where a detail test currently
   requires the removed annotation.
8. In Find a stock, stop calling `score_selected_stock` for the open detail. Do not create a list
   cohort there.
9. In Discovery, keep the list cohort and row Total Score. Detail open must not clear that result
   or replace it with the company score. The detail renderer must not show the peer scorecard even
   if the workflow still holds the list result.
10. Keep chart, company-score, profile, and quarterly failures independent. Remove the detail peer
    score from that isolation set. List-score failure remains a list concern.

### Execution Model

The original domain and detail slices remain complete. The amendment adds a measured shared-price
slice, a company-evidence slice, and a freshness/failure integration slice. Preserve existing
completed task history; implement new unchecked tasks in dependency order. Affected shared
providers must preserve behavior for ETF discovery and stock workflows, not just stock lookup.

The currently pinned yfinance 0.2.66 `download` may log individual errors and return empty frames
instead of raising. A missing frame is therefore an explicit ambiguous per-symbol failure, not
proof of absence or an automatically classified rate-limit error. Use only supported public
interfaces and do not read mutable private globals. Validate concurrency controls and candidate
batch sizes against recorded measurements; the reference document's 50–100 symbols, four
threads and two seconds are not verified upstream limits.

Before further retrieval edits, record the workflow-level baseline with its exact provenance.
Document tested batch and retry policy, including conservative fallback when measurements or
provider guidance do not establish limits. Carry explicit selected-failure retry intent across
the request, cache and provider boundaries separately from ordinary refresh and diagnostic;
use one-symbol yfinance downloader calls within the documented retry bounds without disturbing
unrelated successes or automatically fanning out exhausted batches. Verify existing provider and cache compatibility;
document migration guidance and versioning impact if the port changes incompatibly. Execute
the specified human and browser sample reviews or keep each unresolved review as an explicit
release gate.

### Stock-list and reviewed quarantine amendment

1. Retain the completed T045 post-concurrency baseline and T047 policy. Integrate with the
   unfinished T026–T032 per-symbol and cache work rather than creating a parallel price path.
   The four-symbol active-view fixture must include mixed successes and ambiguous emptiness.
2. Use the existing market-cap observation for the stock-tape CAP display: S `<2B`,
   M `[2B,10B)`, L `[10B,50B)`, XL `>=50B` USD. Require the same verified listing binding
   and USD evidence defined in FR-026; otherwise show unavailable. Do not convert currency
   or add a fetch. Propagate existing evidence through the list score path if needed without
   changing peer formulas or fallback. Preserve scores and cohort behavior for permitted uses;
   deny affected acquisition, cache reuse and scoring when permissions are missing, denied or
   revoked, and show an explicit non-score state when required score inputs are not permitted.
   Denial of CAP display alone does not suppress an independently permitted peer score.
   Preserve other existing unavailable states. Match actual rendered ticker font size using
   shared styling and browser measurement, not a guessed CSS value.
3. Keep `yf.download` for batches. A deliberate bounded individual diagnostic may use the
   0.2.66 `Ticker.history(..., raise_errors=True)` public surface and known exception classes.
   Verify semantics against the installed version and preserve parameters; capture only
   observed typed failures, never derive a permanent delisting or classify ambiguous emptiness.
   Successful diagnostic data must satisfy the same validation, identity and freshness contract.
4. Normalize case/whitespace but apply a dot-class conversion only from an explicitly reviewed
   pairing of the dotted and corresponding hyphenated spellings for the same listing. An
   identical dotted ticker/provider-symbol pair does not establish that equivalence. An ambiguous
   spelling or missing equivalence remains unchanged. When a displayed stock, ETF or benchmark
   ticker's dot-to-hyphen equivalence is unverified, show a visible, no-hover notice beside that symbol in the active view without
   adding symbol displays solely for the notice, classifying a successful load as failed or
   inferring the dot's meaning. Carry the reviewed notice state through stock and Discovery
   listing paths, including stock details reached from Discovery and Find a stock. Keep provider
   symbol, reviewed mapping revision, listing identity and request window in the outcome and quarantine match;
   no guessed suffixes, retries to aliases, or cross-issuer substitutions.
5. Add a dedicated local quarantine repository and application use cases: record candidates,
   approve a reviewed request-scoped exclusion, release, expire, and deliberately retry.
   Use validated atomic transactional persistence and concurrent-update handling, explicit
   schema/versioning and safe failure behavior. Never let a corrupt/unreadable store silently
   suppress requests or appear empty and healthy. Expiry is at most seven days. Suppression
   yields an explicit per-symbol unavailable result; it is not a cache success. A deliberate
   retry bypasses only its selected exclusion for one logical request, which may contain the
   bounded provider attempts, without releasing the approval.
6. Add an opt-in fifth native Streamlit tab, `Quarantine Review`, for authorized local operators.
   Keep the four existing tab labels and behavior unchanged. Bind to loopback and prohibit
   externally accessible proxies and tunnels. The deployment owner verifies and records
   listener and proxy/tunnel evidence for the deployment; security review checks it before
   enablement. The deployment-controlled verification record identifies the reviewed deployment,
   listener-configuration fingerprint, verification evidence and passing security review. Check
   the record and review on mutations, failing closed for missing, invalid, known-outdated,
   revoked or mismatched deployment or listener evidence. The trusted owner prevents external tunnels,
   disables operator access before planned changes and immediately on discovering exposure,
   and reverifies with security review before re-enabling. A record or flag cannot itself
   establish the network boundary or detect an independently added tunnel; no continuous
   automatic detection is claimed. Shared-secret authentication rejects empty secrets, uses timing-safe
   comparison, and shares an atomic, restart-persistent deployment-wide limiter: five failures
   in 15 minutes lock sign-in for 15 minutes. Authorization expires after 15 minutes idle or
   one hour total, and an application restart invalidates it and requires a new sign-in without
   resetting the limiter. Every mutation checks authorization server-side and never logs or persists
   secrets. An unconfigured or unverifiably local deployment must not expose mutations.
   The shared secret identifies an operator session, not a named individual; audit records
   must not claim a verified person. Security and operator deployment review are release gates.
7. Test fail-first: CAP boundaries, listing binding, USD evidence and typography; actual supported diagnostic outcomes and
   ambiguous failures; verified symbol mapping and collision rejection; scoped store lifecycle,
   corruption/concurrency and cross-request isolation; authentication, invalid configuration,
   denied mutations and sanitized audit. Prove the deployment-wide lockout across sessions,
   concurrent attempts and restart, both authorization expiry boundaries across new sessions
   and concurrent attempts before restart and after a new sign-in, and authorization invalidation on restart; test deployment and
   listener-fingerprint mismatches and revocation during an authorized session. Preserve
   stock/ETF and other-provider compatibility.
   Test selected retry from the UI through the provider with a matching eligible cached value
   and an unrelated successful symbol; confirm the selected one-symbol downloader call occurs.
   Run existing benchmark comparisons and desktop/phone browser checks. Human and rights gates
   remain open until actually performed. Generate new work without rewriting completed tasks.

The shared price request boundary must carry verified listing, mapping revision and current
permission context from active-view callers to the per-symbol cache and provider selection.
Before each price cache reuse or acquisition, obtain the current authoritative reviewed
catalog through the existing `CatalogReader` and configured catalog entry, then compare its
revision and verified listing record with the requested listing ID and provider symbol.
Revalidate outside any cache whose hit would bypass the check; do not trust a caller-supplied
revision or a session-held snapshot as the current authority. An unavailable or invalid
catalog, changed binding or superseded revision fails explicitly, including forced, retry,
diagnostic and stale-display paths. A catalog-wide revision change makes older price entries
ineligible even if an individual listing mapping is unchanged. Callers must construct a new
request from the current reviewed identity; do not silently substitute it into an old request.
Reject missing, invalid or denied context before cache reuse or remote acquisition. The T025
post-change fixture supplies explicitly synthetic reviewed identities and permissions while
retaining its original symbol, window and sequence under one unchanged current catalog revision;
the recorded baseline did not model those inputs and must remain identified as such.

Use the existing reviewed source-assessment system as the price-permission authority. Extend
its scope and use checks to require explicit selected-source price approval for collection,
normalized retention, display and derived use as applicable; company-financial-fact approval
does not imply price approval. Recheck current approval before cache reuse, acquisition and
other affected uses. Fixture approvals are synthetic and do not close the provider-rights gate.
Extend the existing trusted local company-evidence administration command for reviewed price
permission creation, update and revocation, with deployment-owner-controlled access, explicit
review evidence and conflict-safe writes. It must work without the optional quarantine tab and
must not create approval automatically.
Preserve or resolve verified listing identities for ETF representations, benchmarks and each
reviewed basket constituent before Discovery constructs price requests; retain the reviewed
basket composition and existing unavailable behavior.

## Complexity Tracking

The approved operator tab, authentication and persistent store are necessary for the user's
explicitly selected reviewed quarantine workflow; they supersede the earlier no-tab/no-store
scope only for this feature. They do not authorize a public administration endpoint or a new
market-data provider. The seven-pillar budget and rounding remain unchanged.
