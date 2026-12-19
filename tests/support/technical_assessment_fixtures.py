"""Deterministic daily sessions for technical-assessment tests."""

from datetime import date
from math import sin

import pandas as pd

from market_leadership.application.exchange_calendar import get_calendar


def daily_history(
    *,
    start: str = "2021-01-04",
    end: str = "2026-10-23",
    trend: float = 0.0,
    amplitude: float = 1.0,
    volume: float = 1_000.0,
    intervals: tuple[tuple[date, date, float, float], ...] = (),
    gaps: tuple[date, ...] = (),
    split_on: date | None = None,
    comparable: bool = True,
    as_of: date | None = None,
    fresh: bool = True,
) -> pd.DataFrame:
    sessions = get_calendar("XNYS").sessions_in_range(start, end).tz_localize(None)
    closes = [100.0 + trend * i + amplitude * sin(i * 0.5) for i in range(len(sessions))]
    result = pd.DataFrame(
        {
            "open": closes,
            "high": [value + 1.0 for value in closes],
            "low": [value - 1.0 for value in closes],
            "close": closes,
            "volume": volume,
            "split_ratio": 0.0,
        },
        index=sessions,
    )
    for interval_start, interval_end, midpoint, interval_amplitude in intervals:
        mask = (result.index.date >= interval_start) & (result.index.date <= interval_end)
        index = result.index[mask]
        interval_close = [midpoint + interval_amplitude * sin(i * 0.5) for i in range(len(index))]
        result.loc[index, "open"] = interval_close
        result.loc[index, "close"] = interval_close
        result.loc[index, "high"] = [value + 1.0 for value in interval_close]
        result.loc[index, "low"] = [value - 1.0 for value in interval_close]
    if split_on is not None and pd.Timestamp(split_on) in result.index:
        result.loc[pd.Timestamp(split_on), "split_ratio"] = 2.0
    if gaps:
        result = result.drop(index=[pd.Timestamp(gap) for gap in gaps], errors="ignore")
    result.attrs.update(
        adjusted_ohlc=True,
        volume_comparable=comparable,
        source_id="fixture",
        requested_as_of=as_of or date.fromisoformat(end),
        fresh=fresh,
    )
    return result
