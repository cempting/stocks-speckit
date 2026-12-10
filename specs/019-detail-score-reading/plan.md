# Implementation Plan: Detail Company Score Reading

**Branch**: `019-detail-score-reading` | **Date**: 2026-11-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/019-detail-score-reading/spec.md`

**021 reconciliation**: The company-score, peer-score, broad financial-history and
company-source permission portions of this historical plan are superseded by
[021](../021-company-evidence-reset/plan.md). Price, catalog, quarantine, chart and
applicable price-source safeguards remain in scope. This notice does not claim that
the reset is implemented; the CAP acquisition path after score retirement is unresolved.

The planning input `017` names the stock-detail surface this feature amends. It does not reopen
feature 017's price chart, Discovery list score, screening consolidation rule, or industry ticker
label.

## Summary

Retain the price, volume and moving-average chart without consolidation annotations;
screening's `industry-range-windows-v1` detector remains unchanged. Preserve active-view
stock and ETF price acquisition and the separate reviewed quarantine store and opt-in
operator tab. Company evidence is automatically acquired for the selected stock under 021;
financial scores are retired and Discovery's Total Score remains unavailable.

## Technical Context

**Language/Version**: Python 3.12.

**Primary Dependencies**: Existing Streamlit application, Altair, pandas, and the internal
`market-data` workspace package. No new dependency.

**Storage**: Company evidence follows 021. Add one explicitly
configured, local durable operator-managed quarantine store, separate from successful market-data
caches. Do not retain operator secrets or user session tokens there.

**Testing**: Existing pytest unit and AppTest suites, Ruff, and strict Pyright. Deterministic
fixtures only. Live-provider tests stay excluded from the default check.

**Target Platform**: Existing Streamlit application in desktop and phone browsers.

**Project Type**: Python/Streamlit application with a shared domain package.

**Performance Goals**: Measure remote/provider invocation counts for the same representative
stock/ETF active-view sequence before and after the amendment. Reduce that count, and make zero
remote calls on an unchanged fresh rerun. Record elapsed timings without promising a percentage.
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
- Company evidence and financial-score retirement follow 021. Do not invent evidence.
- A last successful, permission-eligible exact-request result may be displayed for at most 24
  hours after retrieval following a failed refresh, labeled stale with time and failure.
  It is never a successful refresh or a silently fresh scoring input.
- Chart and company evidence share no pixels and keep at least a 16px gap, or the evidence stacks
  fully under the chart, at 1440px and 390px.
- A company-evidence failure stays explicit and must not hide a valid chart; independent
  evidence outcomes remain independent.

**Scale/Scope**: Price history for active stock and ETF views; company evidence for one open
verified stock under 021. Do not infer a CAP acquisition path or add a company-score batch.

## Constitution Check

The [historical plan](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/019-detail-score-reading/plan.md)
records the original scoring-slice assessments, not acceptance of 021. The retained UI
must meet current constitutional responsiveness: at 1440px and 390px, chart and evidence
remain separate, with at least a 16px gap or a full vertical stack, and controls and
disclosures remain accessible without clipping, page-wide scrolling or hover.
Real-browser and usability checks remain open until performed.

The price-specific selected-source and current-catalog checks, explicit stale/failure
states, 24-hour retained-price limit and request-count acceptance remain. The local-only,
opt-in quarantine operator workflow retains its security and deployment review gates.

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
src/market_leadership/application/score_industry.py  # legacy score path, scheduled for retirement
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

Decisions and rejected alternatives are in [research.md](research.md). The post-reset CAP
acquisition path remains unresolved.

## Phase 1: Design & Contracts

- [Data model](data-model.md) defines retained price, CAP, quarantine and authorization boundaries.
- [Company score contract](contracts/company-score.md) redirects the retired score model to 021.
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

1. Retire financial score computation and presentation under 021. The list retains its
   Total Score column as unavailable; opening detail must not start a financial cohort load.
2. Load selected-company evidence automatically under 021, preserving reviewed issuer identity
   and independent chart, cash-flow and profile outcomes.
3. Stop rendering consolidation evidence on the detail and pass no interval or window into the
   chart. Do not change the screening detector or its evidence states.
4. Preserve shared price authorization, provider selection, catalog revision and listing continuity.

### Execution Model

The original domain and detail slices are historical completion records. The amendment adds a
measured shared-price and price freshness/failure integration slice; company evidence follows 021. Preserve existing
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
2. Preserve the stock-tape CAP display: S `<2B`,
   M `[2B,10B)`, L `[10B,50B)`, XL `>=50B` USD. Require the same verified listing binding
   and USD evidence defined in FR-026; otherwise show unavailable. Do not convert currency.
   The acquisition path after score retirement is unresolved; do not assume the former score
   path; FR-026 prohibits an additional fetch unless the requirements are explicitly revised.
   Preserve applicable price authorization.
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
