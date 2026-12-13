# Implementation Plan: Company Evidence Reset

**Branch**: `21-reboot-stock-data` (setup feature key: `021-company-evidence-reset`) |
**Date**: 2026-12-07 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/021-company-evidence-reset/spec.md`

## Summary

Replace permission-driven company-evidence acquisition with automatically loaded,
attributed cash-flow and company context for the selected stock. Remove the financial
score and broader financial-metric display, retain the Total Score column as unavailable,
and retire superseded company-specific code. Automate supported issuer matches, provide
evidence-based developer review, and add an isolated industry ETF preview. Use the existing
selected provider, preserve listing verification and price rights, and automatically back up
and remove identified legacy company-only data at first startup without reading it as new
evidence. The design and limits are documented
in [research](research.md), [data model](data-model.md), and
[contracts](contracts/).

**Backlog status**: The [tasks](tasks.md) have been reconciled with first-startup cutover,
in-app reference entry and named three-OS verification. Completed historical markers are
preserved; partial foundation tests are not marked as completed implementation.

## Technical Context

**Language/Version**: Python 3.12 (`>=3.12,<3.13`).

**Primary Dependencies**: Existing Streamlit, yfinance, pandas, shared `market-data`
workspace package and Python standard-library process supervision; no new dependency or
runtime provider.

**Storage**: `st.cache_data` for successful, versioned exact-context requests with one-hour
freshness. Existing catalog, issuer bindings, price-source records and price caches remain.
Back up legacy company-only files before their removal. Persist identity match decisions and
their provenance; no new durable store for company financial evidence.

**Testing**: pytest with controlled provider, identity, clock and loading fixtures; Ruff
and Pyright; real browser validation at 1440px and 390px. Live tests excluded by default.

**Target Platform**: Existing Streamlit app in desktop and phone browsers. The profile,
annual and quarterly timeout/cleanup acceptance checks must pass on macOS, Linux and Windows.
Passing on the local macOS environment alone does not establish cross-platform readiness.

**Project Type**: Python workspace application, shared library, and maintenance tooling.

**Performance Goals**: Only the active stock's required evidence is fetched; no equivalent
provider call on an unchanged fresh rerun or A-to-B-to-A return. Preview only the selected
ETF and industry, without bulk holdings or company prefetch. Independent ready evidence
becomes visible without waiting for a held unrelated component. Each profile, annual and
quarterly company operation has a 10-second whole-request execution deadline, excluding
queue time; timeout must initiate local termination and report failure. If stopping is not
confirmed within 2 additional seconds, report a cleanup failure and retain the slot until
confirmation.

**Constraints**: Single selected provider, bounded requests and provider limits; no
company-source approval gates, silent provider switch, invented company claims, unverified
issuer attribution, success-shaped failure, or removal of price authorization. ETF prices
require an active verified catalog listing; a candidate need not have an approved industry
representation. A timeout does not free capacity until local work has stopped, and a
failure to stop must be explicit. At most 8 company requests wait per process; obsolete
queued work is removed before a full queue yields an explicit busy state and targeted retry.
No new tab is required.
Rights must be reviewed before publication or hosting.
No automatic external identity-reference lookup is allowed. At first startup the cutover
backs up then removes only verified legacy company-only files; it must not remove shared
price authority or valid identity. A failed cutover is visible and retried at a later
startup without blocking the new evidence workflow or using old financial evidence.

**Scale/Scope**: One selected stock detail at a time from Discovery or Find a stock, plus
the existing Discovery stock-list placeholder and one provisional ETF/industry comparison;
no bulk company-data cohort loading.

## Constitution Check

| Gate | Before research | Post-design |
|---|---|---|
| Simplicity, lean delivery, YAGNI | PASS: replace rather than add permission machinery | PASS: one source, one cash-flow measure, persistent identity decisions but no financial evidence store or score |
| Avoid waste and separation of concerns | PASS: limit work to selected detail and preserve existing boundaries | PASS: exact-request cache, independent outcomes and isolated ETF preview; existing approval stays separate |
| Provider and data safeguards | PASS: selected source and pre-publication review retained | PASS: no company permission gate; price source checks, identity, terms, rate limits and explicit failures preserved |
| Session state, caching, responsiveness | PASS: existing application mechanisms apply | PASS: identity validation before cache, generation fencing and 1440px/390px browser checks required for all affected interfaces |
| Migration and backward compatibility | PASS subject to cutover design | PASS: identified legacy company-only files are backed up and removed at first startup; shared price/identity records and recoverable rollback are preserved |
| Verification and implementation order | PASS: deterministic tests first | PASS: targeted and non-live suites, lint/type checks and real browser checks are explicit release gates |

No exception is proposed. PASS denotes a design assessment, not implemented or validated
behavior. Provider timeout, termination and concurrent-access verification remain an
implementation gate; concurrency must not be enabled without them. The 10-second timeout
and local-worker cleanup checks must pass on all three named operating systems before the
company workflow is considered ready. Provider-rights confirmation is a release
prerequisite, not a per-source runtime company-evidence permission.

## Project Structure

### Documentation (this feature)

```text
specs/021-company-evidence-reset/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── company-evidence-acquisition.md
│   ├── company-evidence-ui.md
│   ├── cutover.md
│   └── etf-preview.md
├── quickstart.md
└── tasks.md             # Generated by the later /speckit-tasks phase
```

### Source Code (repository root)

```text
src/market_leadership/
├── application/         # evidence loading, scoring, identity and price request boundaries
├── infrastructure/      # selected-provider adapters and market-data caches
├── ui/                  # list, detail, loading and evidence components
└── bootstrap.py         # dependency wiring
packages/market-data/src/market_data/
├── domain/              # shared identity, evidence and scoring types
└── company_evidence.py  # legacy store shared with price-source administration
services/market-structure/src/market_data_tools/
└── company_evidence_admin.py  # legacy company and shared price administration
tests/{unit,integration,app,fixtures}/
```

**Structure Decision**: Extend existing application/provider/UI layers and shared identity
boundaries; no new service, package or generic plugin. A replacement model must not depend
on the old source-rights data model. Split or preserve shared price and issuer identity
support before retiring company-only code.

## Phase 0: Research Decisions

See [research.md](research.md) for choices, rationale and rejected alternatives. In short:
use the existing selected provider; interpret the most recent valid reported operating
cash flow by sign, with a not-confirmed-latest partial result on one failed statement;
do not infer moat/backlog; support independent-reference matching and developer review
without company permission gates; preview holdings with explicit coverage limitations;
and keep legacy evidence unread. Use independently spawned, supervised company workers
as the planned isolation approach; actual adapter behavior, disk-state safety and supported
platform lifecycle remain verification gates. CAP Type uses an eligible existing USD
observation only. No provider coverage, identity availability or live latency guarantee
is assumed.

## Phase 1: Design and Implementation Sequence

1. **Reconcile documentation and establish failing tests.** T044 completed the earlier
   cleanup, not the later identity and ETF clarifications. Before implementation,
   reconcile any remaining affected specifications, plans, contracts and backlog with the
   new matching, review, automatic cutover and preview behavior and the responsive
   requirements. Cover every
   requirement and both detail entry
   points using deterministic separate profile/statement outcomes, real held requests and
   stale-selection tests. Inventory all imports, entry points, cache schemas, persisted
   paths, UI consumers, and tests for financial scores and company evidence. Identify
   unfinished obligations in 001/002/006/011/012/013/014/017/019/020 superseded only for
   the feature-021 scope; do not mark prior work completed. Develop tests and their narrow
   interfaces in small test-first increments: missing-module or fixture errors are not
   behavioral failures, and the actual adapter acceptance gate follows creation of its
   entry points rather than preventing their creation.
2. **Separate shared authority and identity.** Retain verified catalog and issuer validation,
   listing continuity, price-source assessment storage and administration, price request
   guards and price-cache fingerprint behavior. Extract shared primitives only as necessary.
   Verify old company permissions cannot block the new evidence path and absence of company
   records cannot bypass price checks.    Reuse or migrate identity-only records with explicit provenance, automatic matching and
   developer confirmation; invalidate on changed evidence. Provide in-app entry and selection
   of independent references without automatic external-reference lookup.
3. **Implement selected-stock acquisition.** Introduce the narrow evidence request/result
   defined in [data-model.md](data-model.md), independently obtain selected-source profile
   and statement data, validate identity under the automatic or confirmed-reference path,
   and map annual/quarterly partial
   results without inference. The foundation implements the actual profile, annual and
   quarterly getter entry points before its boundary acceptance tests; story work then adds
   evidence-specific extraction and presentation without deferring those getter calls.
   Ambiguous empty source responses are indeterminate failures;
   do not invent a successful absence. Use fresh exact-context Streamlit caching, bounded
   request policy and generation fencing under
   [the acquisition contract](contracts/company-evidence-acquisition.md). Prove actual
   whole-request 10-second deadline, local termination, concurrent-access safety and
   partial-failure semantics before enabling concurrent company requests or claiming the
   request policy works. Reconcile the existing task backlog with FR-017 and SC-009 first.
4. **Wire both views and the list.** Automatically start evidence on opening a stock from
   either entry point; progressively render each category. Remove financial scores,
   scorecards and broad financial history, stop their list cohort acquisition, and retain
   Total Score as `Unavailable`; CAP Type uses only an already available eligible observation,
   otherwise unavailable. Preserve unrelated chart and technical behavior. Add the temporary
   ETF preview and identity-review surfaces under the
   [UI](contracts/company-evidence-ui.md) and [ETF](contracts/etf-preview.md) contracts.
5. **Cut over and retire.** Remove unreachable company-only permission/loader/store/admin
   paths and obsolete financial score computations and UI only after dependent consumers
   migrate. On first startup, automatically back up and remove only identified legacy
   company-only files. Preserve shared price authority and usable identity records;
   verify backup and support rollback. Report backup/separation failure, retain affected
   files, keep the replacement available without old financial evidence and retry at a
   later startup. Protect against concurrent and repeated startup. Document exact paths,
   compatibility, backup, rollback and failure recovery. Follow the
   [cutover contract](contracts/cutover.md), including crash-safe journaling, validated
   backups, cooperative cross-process writer exclusion and safe handling of unknown or
   mixed files. Existing `fcntl` locks alone are not a Windows implementation. Update
   application and operator documentation.
6. **Validate and reconcile.** Run the planned deterministic tests, affected existing
   price/catalog/identity suites, Ruff, Pyright and full non-live suite when practical.
   Extend the existing controlled browser fixture; record 1440px and 390px observations
   of independent loading, failure, retry, stock switches, identity review and ETF preview.
   Prove the 020 request limits, terminal-failure reuse and 10-second whole-request timeout,
   including reaped local work and safe handling of a failed stop on macOS, Linux and Windows.
   Exercise automatic cutover, backup restore, concurrency, failures and retry in isolated
   temporary stores; no validation runs may operate on the user's actual data.
   Never claim legacy code has
   been retired or browser acceptance passed from planning alone.

See [quickstart.md](quickstart.md) for commands, fixture requirements and release checks.

## Complexity Tracking

No constitution exception or separate service is planned. Per-operation worker processes
add lifecycle complexity because the installed provider's public getters cannot otherwise
be shown to satisfy the whole-request termination requirement. They must be justified by
the actual-boundary tests; a timed future or an unverified thread is not equivalent.
