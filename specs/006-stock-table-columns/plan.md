# Plan: Stock Table Columns

The completed original table plan is historical:
[original plan](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/006-stock-table-columns/plan.md).

The active table requirements are in [006](spec.md) and its
[table contract](contracts/stock-table.md). The replacement company-evidence and score
retirement plan is [021](../021-company-evidence-reset/plan.md). CAP Type's acquisition
path after retiring score loading is unresolved; 021 must resolve it without silently
altering table behavior. This documentation change does not implement that migration.

Use the table contract and [021 UI contract](../021-company-evidence-reset/contracts/company-evidence-ui.md)
for responsive reflow, touch-operable controls and essential non-hover details; avoid
page-wide horizontal scrolling while allowing local table scrolling. Validate affected
views in a real browser at 1440px and 390px; no browser acceptance is implied here.
