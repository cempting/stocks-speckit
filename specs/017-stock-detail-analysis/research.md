# Stock Detail Analysis Research

The [historical research](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/research.md)
records the earlier chart, consolidation and financial-score design decisions and their
evidence. The financial score, broad history and company-permission portions are superseded
by [021](../021-company-evidence-reset/research.md), not current implementation guidance.

Retained technical conclusions and requirements are specified in the
[chart UI contract](contracts/stock-detail-ui.md), the
[consolidation-window contract](contracts/consolidation-windows.md), and the
[ticker-box contract](contracts/industry-ticker-box.md): use the verified listing's
history, include moving-average warm-up, do not invent missing OHLC, and evaluate
screening windows against the verified industry's corresponding median. Feature 019
removes detail consolidation annotations without removing screening.
