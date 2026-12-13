# Implementation Plan: Progressive Loading and Bounded Batches

**Branch**: `019-detail-score-reading` (current Git branch) | **Date**: 2026-11-23 | **Spec**: [spec.md](spec.md)

**Feature directory**: `specs/020-progressive-loading` (independent of Git branch)

## Summary

Show per-element loading states across Discovery sector, industry and contained-stock tables,
and for stock details opened through Discovery or Find a stock. Deliver ready elements while
other required data is pending; distinguish unavailable, empty, not-requested, stale, and
failed states. Fetch only active-view data through bounded, rate-aware acquisition and reuse
valid exact-request caches. Preserve listing identity, price permissions, freshness,
applicable explicit loading controls, selection and partial-failure contracts.
Company evidence and financial-score retirement follow [021](../021-company-evidence-reset/spec.md).

## Technical Context

**Language/Version**: Python 3.12.

**Primary Dependencies**: Existing Streamlit, pandas, Altair, yfinance, and `market-data`
workspace package; no new dependencies planned.

**Storage**: Existing session-local selection/result state, Streamlit data caches and
market-data cache; no new durable store.

**Testing**: pytest unit, integration and Streamlit AppTest; controlled delayed-provider
fixtures and real browser checks at 1440px and 390px. Live tests excluded by default.

**Target Platform**: Existing Streamlit application in desktop and phone browsers.

**Project Type**: Python/Streamlit application with a shared domain package.

**Performance Goals**: Meet [spec success criteria](spec.md#success-criteria-mandatory):
each known pending item is represented, independent completions are visible, and unchanged
fresh reruns make zero remote calls for identical data. Record provider invocation counts,
batch boundaries and actual browser-observed progress; do not promise unmeasured latency.

**Constraints**: Use only the selected source; no guaranteed avoidance of an unpublished
provider limit. Preserve feature 019's five-symbol, single-download, bounded-retry policy
and exact-request stale-result rules; honor explicit rate-limit wait instructions without
exceeding retry budgets. Distinguish application-level calls from internal provider HTTP
requests. The retry budget counts attempts, not total waiting time. Bound work across sessions
in a process and document any multi-process limitation.
Preserve tested identities, catalog revisions, permitted evidence, peer-cohort semantics and
refresh scope. Do not equate an unresolved catalog placeholder with an active loading state.

**Scale/Scope**: Discovery sector and industry rows, contained-stock rows/cells/mini-charts,
and detail chart and company evidence on both entry points. Other tabs and
unrequested evidence remain outside scope. Only known rows get row-level placeholders; use a
table-level placeholder before identities are available.

**2026-11-24 planning input**: Measure a controlled TBC-like quote-summary failure alongside
the rest of the stock list; reuse each session's identical completed outcomes on unchanged
reruns and expose a deliberate retry; isolate component failures while preserving other
evidence; never automatically retry a reliably confirmed HTTP 404; and let independent stock
work progress while another symbol is slow. The TBC symbol in tests is synthetic: no live
provider or actual-company conclusion is required. This is a focused addition to the active
progressive-loading feature, not a separate provider or a replacement for existing work.

## Constitution Check

### Initial gate

| Principle or constraint | Result | Design response |
|---|---|---|
| I–III: simplicity, lean delivery, YAGNI | PASS | Extend existing workflows, containers and providers; no new provider, tab, queue service, or speculative abstraction. |
| IV: avoid waste | PASS | Only active-view data; reuse exact fresh requests, deduplicate compatible work, compare call counts and batch against feature 019. |
| V–VI: separation, cohesion and coupling | PASS | View-specific presentation consumes explicit per-item outcomes; acquisition owns batching and failures; domain scoring remains unchanged. |
| UI and responsive usability | PASS | Existing native navigation; validate all affected states at 1440px and 390px, including touch and table-local scrolling. |
| Provider and cache | PASS | One selected source; retain provider/request/range keys, explicit TTL, scoped refresh, and no success-shaped failure cache. Review provider terms before publication. |
| Session state and selections | PASS | Namespaced context/generation keys; preserve valid selections and reject results for obsolete contexts. |
| Test and operational gates | PASS | Tests first, deterministic provider/clock/sleeper fixtures, targeted suites, full non-live suite when practical, Ruff/Pyright, and recorded browser evidence. |

### Post-design gate

PASS. The design adds no external service or durable storage. The existing process-wide
download serialization is reused and strengthened as needed rather than bypassed. The
multi-process/shared-account rate limit cannot be guaranteed by a single-process lock and
must remain an explicit deployment limitation, not a claim of provider compliance. If
implementation requires an unapproved provider, tab, or architecture exception, stop and
reconcile the specification and constitution before proceeding.

The 2026-11-24 addition passes the design-level gates only if it preserves verified
listing and price-source permission rules, separates session failures from cached successes and avoids
unreviewed exclusions. Concurrent fundamentals execution and an enforceable provider timeout
are **unverified implementation/release gates**, not established properties. The installed
public profile interface may not expose the particular logged HTTP status; ambiguous outcomes
must remain explicit rather than claiming the observed 404 was classified. Its underlying
transport may retry an HTTP error internally before the public API returns; the current
boundary cannot guarantee no such retry for the reported log.

## Project Structure

### Documentation

```text
specs/020-progressive-loading/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── progressive-ui.md
│   └── acquisition.md
├── quickstart.md
└── checklists/requirements.md
```

### Source and tests

```text
src/market_leadership/
├── application/                 # request orchestration, histories, evidence and cohort scoring
├── infrastructure/              # selected provider, rate handling and persistent cache
└── ui/
    ├── cache.py
    ├── components/              # progressive_tape, stock_detail, company_evidence
    └── workflows/               # discovery_page and stock_lookup
packages/market-data/src/market_data/  # existing calculation and identity contracts
tests/{unit,integration,contract,app}/
```

**Structure Decision**: Keep orchestration and provider policy in their existing layers;
UI components receive explicit display states and never execute provider calls. Both detail
entry points share the detail renderer. Favor a small view-local state representation over a
general scheduling framework.

## Implementation Approach

1. Establish deterministic tests for per-row/cell and section transitions, baseline call
   counts, exact request identity, stale handling, and rate-limit behavior before editing.
   Capture a failing browser-level delayed-load test: AppTest's final snapshot alone cannot
   prove an intermediate placeholder was delivered to the browser.
2. Derive a context token from all identity, scope, catalog revision, requested dates/ranges,
   applicable price permissions, mode and refresh generation. Company evidence uses 021's
   context without a company-source permission gate. Set up visible table/section hosts before
   synchronous acquisition. Represent table rows once catalog identities are known and map
   each independently acquired value to a pending/ready/terminal state.
3. Perform bounded compatible batches in a process-local bounded worker, and use a
   session-owned polling fragment to render accumulated outcomes as batches/sections finish.
   The worker receives immutable request inputs and returns plain outcomes; it never calls
   Streamlit or accesses session state. Reuse a single process-level execution coordinator,
   discard queued obsolete work, and do not share user-specific values between sessions.
   Preserve row selection keys and ordering. Total Score remains unavailable under 021.
4. Refactor both stock-detail workflows so chart and selected-company evidence
   can update independently, reusing the shared detail component. Ensure a slow
   metric or detail section does not hide ready peers; do not trigger unrequested research.
5. Reuse/complete feature 019's acquisition policy for compatible history operations; cover
   other active-view remote operations with a bounded policy and no automatic per-item fanout.
   Preserve successes, isolate item failures, and prevent failures from being cached as data.
   See [acquisition contract](contracts/acquisition.md).
6. Handle reruns and context changes with generation checks before each publication and
   cancellation of remaining obsolete work where possible. Streamlit calls, cache access and
   session state remain on the owning script thread; workers perform only plain acquisition.
   Stop polling when all requested work is terminal. Prove with a browser test that new
   selections cannot show old results, including the period before a queued rerun starts; if
   the chosen execution model cannot do so, redesign before implementation is accepted.
7. Verify deterministic transitions, rate-policy bounds, partial failures and existing
   behaviors, then perform and record real desktop/phone browser validation as described in
   [quickstart.md](quickstart.md).

## Quote-summary failure and stock-list responsiveness

1. Before changing acquisition, run a deterministic, network-free baseline with a synthetic
   `TBC` alongside successful and delayed peers. Record per-symbol, per-component
   application-controlled invocations, attempts, and elapsed time for initial load, unchanged
   rerun, and selected retry; specify the fake clock and delays. Distinguish application calls
   from any separately instrumented internal HTTP calls and do not invent current timings.
2. Introduce a structured acquisition outcome at an actually observable provider boundary:
   only classify an HTTP 404 when exposed as reliable typed status by a supported interface.
   The installed yfinance `Ticker.info` path can log and swallow an internal quote-summary
   error before attempting fallback. An internal log line or an empty result alone is not a
   typed outcome and must not be interpreted as a confirmed 404. See
   [acquisition contract](contracts/acquisition.md).
3. Keep profile, statements, price history and other symbols separate. A confirmed
   quote-summary 404 is terminal and non-retryable for that component's automatic attempts;
   it does not prove a listing is invalid or prevent independent statement requests.
   Preserve successful validated evidence subject to the confirmed association rules in 021,
   including the supported developer-confirmed reference path.
4. On the script thread, retain terminal failure/ambiguity outcomes in session-local,
   exact-context view state separately from successful cache entries. Unchanged reruns reuse
   that display outcome without retrying; explicit retry or scoped refresh starts only the
   selected new component generation without changing the view generation or clearing
   unrelated completed outcomes. Context, identity, authorization and catalog changes invalidate
   affected outcomes; no cross-user reuse, permanent exclusion, or implicit quarantine.
5. Adapt the process-local coordinator so a held fundamentals request cannot prevent an
   independently schedulable peer from completing. The current coordinator has one worker;
   a single FIFO worker is not sufficient. Use a strictly bounded, separately controlled
   fundamentals lane with at most two active requests and a bounded queue, while preserving
   the one-download history policy. Prove concurrent-access safety for the chosen isolation
   model and the installed provider, including thread safety if provider state is shared
   between threads, before enabling concurrent acquisition. Apply 021's 10-second
   whole-request deadline and local-stop requirement to profile, annual and quarterly
   company requests. An application-side wait timeout does not terminate a blocked thread
   or free its worker; if a supported way to enforce the required bound is unavailable,
   do not claim the responsiveness gate passes.
   Workers use no Streamlit calls, caches or session state; only the script thread publishes
   results after full context/generation checks.
6. On both desktop and phone, exercise a held symbol, a ready peer, a component failure,
   a selected retry and an in-flight selection change using real browser observations. Record
   measured outcomes and compare them to the controlled baseline. The interim synchronous
   placeholder table is useful but does not yet satisfy independent updates.

**Planning reconciliation**: Existing [tasks.md](tasks.md) predates these specifics. Preserve
its completed markers and implementation work; update or extend its tasks before executing
this addition rather than treating the present checklist as coverage of these requirements.
Existing feature 019's [quarantine contract](../019-detail-score-reading/contracts/stock-list-quarantine.md)
continues to require reviewed, scoped, temporary exclusions; this plan does not enable one
or convert an observed 404 into a listing or delisting decision.

**Selected feasibility direction**: Investigate an officially documented Yahoo data-access
arrangement and its rights and contract implications. Generic Yahoo API terms do not establish
that a suitable Finance endpoint is available, free, authorized for the deployment, or exposes
the required status/timeout/retry controls. Record verified product-specific documentation
and applicable access rights before adopting any alternative. A change to the selected access
interface requires reconciling feature 019's `yf.Ticker` contract; using a paid source or
multiple runtime sources requires a separate constitution-compatible decision. No credentials,
agreement acceptance, production API calls or source switch are authorized by this plan.
Until feasibility and rights are established, the internal-404 guarantee remains blocked.

**NEEDS CLARIFICATION — BLOCKING**: The public Yahoo developer catalog examined does not
document a suitable Finance quotes/statements API. Yahoo's
[business contact page](https://www.yahooinc.com/contact) lists Yahoo Finance as an interest
area but does not confirm data access; submitting it requires contact details and consent.
An authorized human can request the product-specific evidence listed in
[research.md](research.md#supported-same-source-access-investigation). Do not submit the form,
accept terms, collect credentials, or infer a price or entitlement as part of this plan. If
the requested evidence is unavailable or incompatible with the constitution, stop and obtain
a new decision rather than implementing a speculative endpoint. This means the 404-specific
plan has not passed the feasibility/rights gate.

## Complexity Tracking

No constitution exception is planned.
