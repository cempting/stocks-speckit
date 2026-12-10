# Data Model: Stock Table Columns

The table row retains instrument identity, name, price and volume evidence, optional
current capitalization, and Total Score's unavailable display state. It presents exactly
the five columns defined in the [stock-table contract](contracts/stock-table.md).

Under the later [019 amendment](../019-detail-score-reading/spec.md), CAP Type is XL at or
above $50 billion, L from $10 billion to below $50 billion, M from $2 billion to below
$10 billion, S for a positive value below $2 billion, and Unavailable for missing, stale,
invalid or ineligible evidence. The value requires verified listing binding and established
USD denomination. The post-reset acquisition path remains unresolved; do not infer one
from the retired score model.

The former financial bundle, stock-score and score-derived capitalization handoff are
superseded by [021](../021-company-evidence-reset/data-model.md). The
[historical model](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/006-stock-table-columns/data-model.md)
records the earlier design, not the target contract.
