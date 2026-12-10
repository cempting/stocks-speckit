# Implementation Plan: Stock Identity and Industry Membership Revision

**Branch**: `main` (observed during refinement; no branch created/switched) | **Date**: 2026-11-01 | **Refined**: 2026-11-02 | **Spec**: [spec.md](spec.md)

**Input**: Clarified feature 012 specification, now including the approved
2026-11-02 refinements. Initial planning used an attachment-matching specification;
021 now supersedes the former 011 company-evidence acquisition model.

**Status**: Phase 0 research, Phase 1 design and [task generation](tasks.md) complete;
the three acceptance-boundary refinements below are integrated. Implementation,
migration and source approvals remain pending.

## Summary

Extend the existing file catalog, not its persistence architecture. Introduce release
v2 and typed instrument/membership/listing projections from one stock CSV per region.
Permit reviewed overlapping memberships and deeper single-parent industry trees.
Retained v1 data keeps its original operational validation and classification meaning.

Reuse MembershipId, reviewed listing gates, immutable publication, stable scoped
identities, existing charts, and unchanged calculation functions. Use the dedicated
Find a stock workflow owned by 015 and separate instrument selection from industry comparison.
Selected-company evidence uses the confirmed issuer and exact-request boundaries in
[021](../021-company-evidence-reset/contracts/company-evidence-acquisition.md), not
the superseded feature 011 acquisition model or a substituted listing-bound bundle.

Affected membership and stock-detail UI must satisfy the responsive contracts in
[016](../016-add-daily-performance/contracts/daily-performance-ui.md) and
[021](../021-company-evidence-reset/contracts/company-evidence-ui.md): reflow without
page-wide horizontal scrolling, keep essential evidence accessible without hover and
controls touch-operable, and validate in a real browser at 1440px and 390px. Local table
scrolling is allowed; historical validation does not establish these results.

## Technical Context

**Language/Version**: Python `>=3.12,<3.13`, from [pyproject.toml](../../pyproject.toml).

**Primary Dependencies**: Existing Streamlit, pandas, NumPy, jsonschema, yfinance,
PyArrow, exchange-calendars. No new dependency or provider-selection changes.

**Storage**: Existing manifest-managed CSV/JSONL releases, captured hashes, writer
lock, staging, and atomic CURRENT publication. Replacement company evidence uses 021's
versioned cache, not stock CSVs or the former 011 evidence store.

**Testing**: pytest, Streamlit AppTest, Ruff, strict Pyright; synthetic temporary
catalogs and injected clocks/providers, without live services in acceptance tests.

**Target Platform**: Existing macOS/Linux local/server Streamlit deployment.
Retain POSIX locking; no new Windows support.

**Project Type**: Single Python application with existing domain/application/
infrastructure/UI layers.

**Performance Goals**: Preserve the existing 10,000-instrument/500-node reference
test's cold <=5 s, warm <=1 s and no-warm-reparse bounds. Planning baseline:
one test passed, 1.49 s test-call duration and 2.13 s total pytest duration.
These are not separate cold/warm measurements. Extend the reference workload
with overlapping assertions and deeper branches; record phase timings and memory
on the same reference environment.

**Constraints**: Retain 64 MiB artifact and 1 MiB manifest/record limits, observable
failures, identity-aware cache hits, 021 automatic selected-company evidence loading,
all current root workflows under 004/015, and existing mandatory stock-table columns.

**Scale/Scope**: Existing US catalog and retained records; existing 10,000-instrument
benchmark plus membership/listing copies. No new regional coverage, configurable
depth cap, multiple-parent network, provider, or portfolio capability.

## Constitution Check

*Evaluated before research and again after design.*

| Gate | Before | Post-design evidence |
|---|---|---|
| Simplicity / lean delivery / YAGNI | Pass | Joined regional CSV retained; one migration-report role; no new database/framework |
| Avoid waste | Pass | Deduplicated instrument cohorts, selected-subtree traversal, issuer/price reuse |
| Separation / narrow contracts | Pass | Catalog, issuer attachment, price retrieval, calculations, and UI state stay distinct |
| Single source / permissions | Pass | Existing yfinance path; migration and lookup grant no listing or source permissions |
| Cache / session isolation | Pass | Integrity checks precede reuse; evidence and comparative keys are distinct; selections session-local |
| Test first / explicit errors | Pass | Each slice starts with failing unit/contract/integration/AppTest acceptance cases |
| Incompatible-change migration | Pass | Explicit v2, strict v1 data semantics, complete reconciliation and guarded restoration |

No exception is required. Company-evidence integration follows 021's confirmed issuer
identity and acquisition rules; fixture stubs do not waive missing production identity checks.

## Project Structure

### Documentation (this feature)

```text
specs/012-stock-industry-memberships/
  spec.md
  plan.md
  research.md
  data-model.md
  quickstart.md
  checklists/requirements.md
  contracts/
    catalog-v2.md
    membership-migration.md
    membership-migration.schema.json
    navigation-peer-context.md
  tasks.md                     # generated; all implementation tasks remain unchecked
```

### Source Code (repository root)

```text
packages/market-data/src/market_data/
  catalog.py
  domain/catalog.py
  domain/stock_selection.py
  schemas/catalog-manifest-v2.schema.json
  schemas/membership-migration.schema.json # planned packaged resource
services/market-structure/src/market_data_tools/
  membership_migration.py                 # planned bounded converter/reconciler
  catalog_admin.py
src/market_leadership/
  application/industry_representations.py
  infrastructure/catalog_files.py         # compatibility alias, not implementation owner
  infrastructure/stock_membership.py
  ui/cache.py
  ui/navigation.py
  ui/workflows/discovery_page.py
  ui/workflows/industry_deep_dive.py
  ui/workflows/stock_lookup.py
tests/
  unit/
  contract/
  integration/
  app/
```

**Structure Decision**: Extend existing layers and stock-detail components.
The tools-owned migration module isolates preparation from shared catalog reading/publication.
Use 021's acquisition/cache boundary and 015 placement; no new provider, durable evidence
store, generic graph engine, or scoring service.

On 013 adoption, the current four root workflows consume one pinned validated service
context, including retained-stock lookup. This reconciliation does not complete US3/US4
or change identity/listing rules. Constitution 4.1.0 permits the four-tab layout.

## Phase 0 - Research

[research.md](research.md) resolves format dispatch, joined-file ownership, dated
forest validation, descendant queries, cache/selection separation, reviewed identity boundaries,
immutable migration reports, historical governance, restoration and baseline validation.
There are no unresolved technical clarification markers.

## Phase 1 - Design and Contracts

- [Data model](data-model.md): ownership, fields, immutable projections, periods and states.
- [Catalog v2](contracts/catalog-v2.md): exact format/header boundary and shared queries.
- [Migration](contracts/membership-migration.md) and
  [report schema](contracts/membership-migration.schema.json): source accounting,
  compatible approval carry-forward, guarded adoption and cross-version restoration.
- [Navigation/peers](contracts/navigation-peer-context.md): retained lookup, membership
  paths, independent selection, company/listing keys and exact comparative contexts.
- [Quickstart](quickstart.md): runnable current baseline and prospective end-to-end checks.

## Delivery Order and Acceptance Coverage

Add failing tests first in each slice; concrete IDs are in [tasks.md](tasks.md).

| Slice | Required outcomes | Coverage |
|---|---|---|
| 1. Versioned projections | Strict v1 data, explicit v2, nullable identity, independent instrument/listing inventory | FR-001, FR-003-FR-005, FR-007; SC-001 |
| 2. Membership / dated forest | Overlap, temporal parents, exact all-depth sets, deduplicated instruments | FR-006, FR-008-FR-012; SC-002-SC-004, SC-008 |
| 3. Migration / lifecycle | Complete reconciliation, compatible approvals, immutable history, rejected adoption, restoration | FR-018-FR-022; SC-006, SC-008 |
| 4. Navigation / comparisons | Unassigned lookup, all paths, valid selection retention, separate industry results | FR-013-FR-016, FR-023-FR-024; SC-005, SC-007 |
| 5. Issuer attachment | Confirmed issuer and verified listing identity, no enrichment reclassification; company evidence follows 021 | FR-002, FR-015-FR-017 |
| 6. End-to-end / performance | Retained stories, layout, technical behavior, providers and exact membership sets | FR-001-FR-024 as amended; SC-001-SC-009 as amended |

### Feature 011 dependency reconciliation

[021](../021-company-evidence-reset/spec.md) replaces 011's financial and research
permission workflows. Its independently supported issuer matching and evidence requirements
remain separate from membership: no symbol-only fallback or membership-as-issuer proof.
Automatic matching and developer review follow 021; no implementation is implied.

### Acceptance-boundary refinements (2026-11-02)

- Financial cohort loading and research-scope permission acceptance are superseded
  by 021; do not infer cross-issuer identity or unsupported company claims.
- Bound history by the requested range and reviewed listing/issuer continuity,
  independently of membership. Test mixed predecessor/successor response dates,
  inclusive boundaries and unverifiable gaps before charting/calculation and on
  cache reuse. Use existing dated listing/source references, not a new financial
  acquisition requirement or catalog identity inference.

## Complexity Tracking

No violations. V2 and an immutable report role are necessary because v1 data forbids
overlap, deeper parents and unassigned stock rows. Retain legacy archives unchanged.
For restoration, add only an explicitly versioned nonoperational report-history role
to the new reader's v1 metadata support; v1 data validation stays strict. An old
binary unable to read that history extension must fail explicitly.

## Planning Validation

- Existing catalog performance baseline: 1 passed; phase bounds are retained,
  not claimed as measurements of future v2 behavior.
- Seven design Markdown artifacts: relative links resolve, code fences balance,
  and no unresolved clarification markers remain.
- Migration schema passes Draft 2020-12 schema validation. Four valid summary/record
  variants and three invalid approval/unknown-field variants were checked.
  Complete source accounting and target/source approval applicability remain
  semantic implementation tests, not JSON Schema guarantees.
- Initial planning prerequisite resolution found research, data model, contracts
  and quickstart; task generation subsequently added tasks.md with 60 unchecked tasks.
- At initial planning, the repository spec matched its read-only attachment checksum.
  The approved 2026-11-02 refinements subsequently changed only feature documentation;
  no runtime code, company-evidence artifacts, catalog data or configuration changed.
- No extension hooks file was present before or after planning. No branch or
  commit was created by this command.
