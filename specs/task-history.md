# Consolidated Task History

**Reconciled**: 2026-11-06. This ledger is historical evidence, not an executable
backlog or acceptance claim for current requirements. Task IDs are qualified by
feature and must not be renumbered, reused, or reopened as new work.

## Completion and Retirement Ledger

Ranges are inclusive and account for every task in the removed historical backlogs.
Completed records retain their historical status; unchecked retired work is
**Superseded (not completed)**, never checked complete.

| Feature | Task IDs | Status | Current owner / disposition |
|---|---|---|---|
| 001 | T001-T048 | Completed | Original foundation and live-discovery increments; not proof of revised technical screening or acceptance |
| 001 | T049-T098 | Superseded (not completed) | Retired weekly/multi-market/breadth/flow and obsolete runtime-mode work; current [001 backlog](001-market-leadership-screener/tasks.md) starts at T099 |
| 001 | T109-T110, T112 | Superseded (not completed) | Financial-score and cohort-loading work replaced by [021](021-company-evidence-reset/spec.md) |
| 002 | T001-T004 | Completed | Historical fundamental-matrix implementation; its requirements are superseded by [021](021-company-evidence-reset/spec.md) |
| 002 | T005-T008 | Superseded (not completed) | Historical multi-sector proposals; no new work implied |
| 003 | T001-T011 | Completed | Historical snapshot/live momentum increments; current navigation, controls and evidence follow [004](004-sector-stock-explorer/spec.md) and lookup placement follows 015 |
| 005 | T001-T006 | Completed | Historical aggregate-score/table increment; current five-column presentation follows [006](006-stock-table-columns/spec.md) |
| 006 | T001-T010 | Completed | Original table implementation and score handoff; current five-column presentation follows [006](006-stock-table-columns/spec.md) and score retirement follows 021 |
| 007 | T001-T011 | Superseded (not completed) | Independent ETF-only backlog retired by consolidation into [008](008-industry-representation-tools/spec.md); accepted ETF/basket requirements remain, not claimed implemented by retirement |
| 011 | T001-T061 | Superseded (not completed) | Former company-evidence and permission workflow replaced by [021](021-company-evidence-reset/spec.md); retained identity and price safeguards still apply |
| 012 | T036, T039 | Superseded (not completed) | Financial peer-cohort request reuse and scoring replaced by 021; remaining membership tasks stay open |
| 013 | T082 | Superseded (not completed) | Company-source financial/research permission enforcement replaced by 021; price and issuer safeguards remain |
| 014 | T001-T014 | Superseded (not completed) | Former fundamental-score evaluation replaced by [021](021-company-evidence-reset/spec.md) |
| 017 | T001-T011, T013-T035 | Completed | Historical stock-detail, technical and score work; score portions are superseded by 021. Human browser gate T012 remains open in the [017 backlog](017-stock-detail-analysis/tasks.md) |
| 019 | T033-T038, T048-T049 | Superseded (not completed) | Broad financial score acquisition, presentation and score-specific reviews replaced by 021; price, chart, CAP and responsive tasks remain open |

**Totals**: 113 completed IDs and 154 superseded IDs across twelve historical backlogs.
Other active backlogs and their completion markers remain unchanged.

## Original Descriptions and Evidence

The immutable pre-cleanup Git baseline preserves the complete original task
descriptions, referenced tests, dependency histories, plans and specifications:

- [001 original tasks](https://github.com/cempting/stocks-speckit/blob/429b58961efaa944f052025baff555b2841017f1/specs/001-market-leadership-screener/tasks.md)
- [003 original tasks](https://github.com/cempting/stocks-speckit/blob/429b58961efaa944f052025baff555b2841017f1/specs/003-industry-momentum-table/tasks.md)
- [005 original tasks](https://github.com/cempting/stocks-speckit/blob/429b58961efaa944f052025baff555b2841017f1/specs/005-contained-stock-score/tasks.md)
- [006 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/006-stock-table-columns/tasks.md)
- [007 original tasks](https://github.com/cempting/stocks-speckit/blob/429b58961efaa944f052025baff555b2841017f1/specs/007-industry-etf-momentum/tasks.md)
- [002 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/002-fundamental-grading-layout/tasks.md)
- [011 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/011-company-risk-evidence/tasks.md)
- [012 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/012-stock-industry-memberships/tasks.md)
- [013 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/013-market-structure-service/tasks.md)
- [014 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/014-fundamental-score-evaluation/tasks.md)
- [017 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/tasks.md)
- [019 tasks before the evidence reset](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/019-detail-score-reading/tasks.md)

These sources can also be inspected locally with `git show
429b58961efaa944f052025baff555b2841017f1:specs/<feature>/tasks.md`.
001's later retirement of T049-T098 is recorded above; the older source's unchecked
boxes must not be interpreted as current pending work. Historical filenames,
selectors, modes, column labels and storage designs are not current instructions.

The redirect specifications for [003](003-industry-momentum-table/spec.md) and
[007](007-industry-etf-momentum/spec.md) map their retained FR/SC IDs to active owners.
[005](005-contained-stock-score/spec.md) points to historical traceability, retained 006
table behavior and the 021 financial-score retirement.
Supporting contracts remain where referenced, especially
[003's live UI contract](003-industry-momentum-table/contracts/live-discovery-ui.md).
Preserve the current four tabs, five-column stock table, chart geometry, palettes,
controls, scoped loading and independent state. Cleanup adds no implementation,
migration, source permission, new validation result or constitution exception.
