# Feature Specification: Stock Comparison Table

**Feature Identifier**: `006-stock-table-columns`

**Status**: Draft; financial-scoring requirements superseded by
[021](../021-company-evidence-reset/spec.md).

## Scope and Ownership

The contained-stock table has five columns and uses the reviewed catalog and membership
identities in [010](../010-manifest-csv-catalogs/spec.md) and
[012](../012-stock-industry-memberships/spec.md). [004](../004-sector-stock-explorer/spec.md)
owns Discovery and chart presentation. Feature 006 absorbs the former 005 table work;
its original score calculation is superseded by 021.

The reset is a target specification, not evidence that the current application has
already changed. CAP Type's acquisition path after financial-score retirement remains
an implementation-planning issue; do not silently change its behavior or invent a source.

## User Scenarios & Testing

### User Story 1 - Compare Stock Table Columns (P1)

A user compares price movement, trading activity, identity and capitalization in a
predictable table. Independently test complete, missing, insufficient and placeholder
rows, including a catalog revision.

1. The table shows Price chart + 50 MA, Volume chart, Ticker, CAP Type and Total Score
   in that order; ticker includes the company name.
2. Insufficient moving-average evidence does not hide an available price chart.
3. Missing or invalid capitalization is explicitly unavailable.
4. Every Total Score cell is explicitly unavailable, including for previously scored rows.

### User Story 2 - Preserve Evidence States (P2)

A user can distinguish unavailable price, volume, capitalization and identity evidence.
An unresolved listing is identifiable; independent valid charts stay visible. A catalog
revision reconciles invalid selections and preserves the five-column layout.

## Requirements

- **FR-001**: Show exactly Price chart + 50 MA, Volume chart, Ticker, CAP Type and
  Total Score, in that order.
- **FR-002**: Preserve each stock's price chart and identify insufficient 50 MA evidence.
- **FR-003**: Preserve each stock's volume chart and identify unavailable/insufficient data.
- **FR-004**: Apply the later [019 CAP amendment](../019-detail-score-reading/spec.md):
  S below $2 billion, M from $2 billion to below $10 billion, L from $10 billion to below
  $50 billion, and XL at or above $50 billion, using an eligible positive USD capitalization
  bound to the verified listing. Labels match the ticker font size.
- **FR-005**: Missing, invalid, stale or non-positive capitalization is `Unavailable`.
- **FR-006**: The former three-component calculation is superseded by 021 FR-009.
- **FR-007**: The Ticker button retains ticker, company name and unresolved-placeholder
  identity without a separate Name column; catalog and detail names remain intact.
- **FR-008**: Table rendering alone MUST NOT initiate hidden price or capitalization loads;
  no financial score calculation or score-loading request is permitted by 021.
- **FR-009**: Rows come from the activated regional stock catalog and reviewed effective
  membership with stable instrument/listing identities. Invalid evidence is explicit.
- **FR-010**: Every Total Score cell is `Unavailable`; no old aggregate, partial mean,
  technical replacement or cached score is displayed.
- **FR-011**: Do not add separate Observed, Chart Status, component-score, Score Status,
  Name or price columns. Preserve chart and placeholder disclosures.
- **FR-012**: Release or membership changes reconcile invalid selections without silent
  substitution or hidden loads. Former financial peer-score reuse is superseded by 021.

## Success Criteria

- **SC-001**: Every controlled table shows exactly the five columns in order.
- **SC-002**: All controlled valid capitalization values meet the thresholds and all
  invalid values are unavailable.
- **SC-003**: Unavailable chart and capitalization evidence is identified without
  suppressing independent available evidence.
- **SC-004**: Users identify ticker, CAP Type and the unavailable Total Score in under
  ten seconds in a representative comparison.
- **SC-005**: Controlled catalog changes yield correct effective rows and no stale
  selections, while preserving five columns and avoiding hidden table loads.
- **SC-006**: Every tested Total Score cell is `Unavailable`; no numeric financial
  aggregate or replacement technical score is shown.

## Responsive and Related Contracts

The [stock-table contract](contracts/stock-table.md) defines display details;
[021's UI contract](../021-company-evidence-reset/contracts/company-evidence-ui.md)
defines the replacement score state and desktop/phone acceptance. Price-source controls
and reviewed listing identity remain unchanged.
