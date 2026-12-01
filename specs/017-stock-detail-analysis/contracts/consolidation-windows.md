# Consolidation Windows Contract

**Feature**: `017-stock-detail-analysis`  
**Version**: `industry-range-windows-v1`  
**Date**: 2026-11-17  
**Status**: Accepted replacement for feature 001's `quiet-sideways-v1`

This contract is the shared screening rule and the stock-detail chart rule. It does not add a
provider, a chart period, or a breakout forecast.

## Window Boundaries

All windows end at the latest completed session on or before the selected cutoff.

| Length | Start |
|---|---|
| `1w` | Seven calendar days before the cutoff. |
| `1m`, `3m`, `6m` | The existing chart calendar-start helper for that many months. |
| `1y` | The same helper for 12 months. |
| `1.5y` | The same helper for 18 months. |

Sessions on the start date are included. Missing sessions stay missing and are never filled.
The 1-week length is not added to the chart period control. Sector and industry tapes are not
restyled by this contract.

## Qualification

For a computable window:

- midpoint is `(highest adjusted high + lowest adjusted low) / 2`;
- range percent is `(highest high - lowest low) / midpoint * 100`;
- drift percent is the absolute change from the first included close to the last included close,
  divided by that same midpoint and multiplied by 100.

The verified industry median is the median range percent of every computable member window for
that same length. The selected stock is included when computable. Fewer than five computable
member windows makes the median unavailable. There is no sector fallback and no fixed percentage.

The stock window qualifies when its range percent and drift percent are both less than or equal
to the industry median. A window that lacks its own high, low, or close evidence is insufficient,
not a pass or fail.

## Screening And Chart

- Screening is true only when the longest non-insufficient window qualifies.
- If that longest checked window fails, screening is false even when a shorter window qualifies.
- If none can be checked, screening is insufficient.
- The stock-detail chart shows every qualifying window, labeled by length, with subtle shading and
  the observed high/low corridor. Overlapping windows remain visible. A long window may be clipped
  to the selected chart period, but its label and text retain the full detected length and dates.

## Industry History

The application layer loads verified industry-member history through the existing cached
daily-history function. One cached request covers the 1.5-year span for an industry node,
membership revision, cutoff, and detector version. The pure domain function does not fetch data.
The retired 271-session warm-up is not part of this rule.

## Failure Isolation

Insufficient industry evidence does not hide the chart or change its moving averages. It leaves
every dependent window insufficient and says that the industry median is unavailable. Detection
never uses observations after the cutoff.
