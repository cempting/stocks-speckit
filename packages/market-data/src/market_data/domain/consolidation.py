"""Industry-range consolidation windows.

``quiet-sideways-v1`` is retired. Screening and stock detail share
``industry-range-windows-v1``.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from math import isfinite
from statistics import median
from typing import Literal

import pandas as pd

from market_data.domain.peer_scores import MIN_VALID_PEERS

DETECTOR_VERSION = "industry-range-windows-v1"
CONSOLIDATION_WINDOW_LENGTHS = ("1w", "1m", "3m", "6m", "1y", "1.5y")
_WINDOW_MONTHS = {"1m": 1, "3m": 3, "6m": 6, "1y": 12, "1.5y": 18}
# Retained only so older imports keep resolving. Chart lookback no longer uses it.
CONSOLIDATION_HISTORY_WARMUP_SESSIONS = 271

WindowState = Literal["qualifies", "does_not_qualify", "insufficient"]
ScreeningState = Literal["consolidating", "none_detected", "insufficient"]


@dataclass(frozen=True, slots=True)
class VolumeContext:
    lookback_sessions: int
    spike_multiplier: float
    median_volume: float
    latest_volume: float
    spike_sessions: int


@dataclass(frozen=True, slots=True)
class ConsolidationInterval:
    """Chart annotation retained for sector tapes. Not a detector result."""

    interval_id: str
    instrument_id: str
    detector_version: str
    start_session: date
    end_session: date
    duration_sessions: int
    approx_calendar_duration: int
    lower: float
    upper: float
    width_absolute: float
    width_pct: float
    median_atr14: float
    volume_context: VolumeContext
    as_of: date
    observable_history_start: date
    start_boundary_truncated: bool
    ongoing: bool
    current_or_previous_session: bool


@dataclass(frozen=True, slots=True)
class ConsolidationWindow:
    length: str
    start_session: date
    end_session: date
    state: WindowState
    reason_codes: tuple[str, ...]
    range_pct: float | None = None
    drift_pct: float | None = None
    industry_median_range_pct: float | None = None
    lower: float | None = None
    upper: float | None = None


@dataclass(frozen=True, slots=True)
class ConsolidationResult:
    instrument_id: str
    detector_version: str
    as_of: date
    source_id: str | None
    state: Literal["sufficient", "insufficient"]
    reason_codes: tuple[str, ...]
    intervals: tuple[ConsolidationInterval, ...] = ()
    observed_through: date | None = None
    latest_adx14: float | None = None
    latest_atr14: float | None = None
    latest_bandwidth: float | None = None
    latest_bandwidth_median: float | None = None
    latest_volume_baseline: float | None = None
    latest_volume_spike: bool | None = None
    windows: tuple[ConsolidationWindow, ...] = ()
    screening_state: ScreeningState = "insufficient"


def consolidation_window_start(as_of: date, length: str) -> date:
    if length == "1w":
        return as_of - timedelta(days=7)
    months = _WINDOW_MONTHS.get(length)
    if months is None:
        raise ValueError(f"Unknown consolidation window: {length}")
    return (pd.Timestamp(as_of) - pd.DateOffset(months=months)).date()


def industry_median_range_pct(range_pcts: list[float] | tuple[float, ...]) -> float | None:
    finite = [value for value in range_pcts if isfinite(value) and value >= 0]
    if len(finite) < MIN_VALID_PEERS:
        return None
    return float(median(finite))


def detect_consolidation(
    instrument_id: str,
    history: pd.DataFrame,
    *,
    as_of: date,
    industry_median_range_pct: Mapping[str, float | None] | None = None,
) -> ConsolidationResult:
    if not instrument_id.strip():
        raise ValueError("instrument_id is required")
    medians = dict(industry_median_range_pct or {})
    source_id = history.attrs.get("source_id") if hasattr(history, "attrs") else None
    end_session = _end_session(history, as_of)
    adjusted = bool(getattr(history, "attrs", {}).get("adjusted_ohlc") is True)
    windows: list[ConsolidationWindow] = []
    for length in CONSOLIDATION_WINDOW_LENGTHS:
        windows.append(
            _evaluate_window(
                history,
                length=length,
                as_of=as_of,
                end_session=end_session,
                adjusted=adjusted,
                median=medians.get(length),
            )
        )
    checked = [window for window in windows if window.state != "insufficient"]
    if not checked:
        screening: ScreeningState = "insufficient"
    elif checked[-1].state == "qualifies":
        screening = "consolidating"
    else:
        screening = "none_detected"
    reason_codes = tuple(
        dict.fromkeys(code for window in windows for code in window.reason_codes)
    )
    return ConsolidationResult(
        instrument_id=instrument_id,
        detector_version=DETECTOR_VERSION,
        as_of=as_of,
        source_id=source_id if isinstance(source_id, str) else None,
        state="sufficient" if checked else "insufficient",
        reason_codes=reason_codes,
        observed_through=end_session,
        windows=tuple(windows),
        screening_state=screening,
    )


def _end_session(history: pd.DataFrame, as_of: date) -> date | None:
    if history.empty or not isinstance(history.index, pd.DatetimeIndex):
        return None
    eligible = history.index[history.index.normalize() <= pd.Timestamp(as_of)]
    if len(eligible) == 0:
        return None
    return eligible.max().date()


def _evaluate_window(
    history: pd.DataFrame,
    *,
    length: str,
    as_of: date,
    end_session: date | None,
    adjusted: bool,
    median: float | None,
) -> ConsolidationWindow:
    start = consolidation_window_start(as_of, length)
    end = end_session or as_of
    if end_session is None or not adjusted or not _has_ohlc(history):
        return ConsolidationWindow(
            length,
            start,
            end,
            "insufficient",
            ("missing_adjusted_ohlc",),
            industry_median_range_pct=_finite_or_none(median),
        )
    if median is None or not isfinite(median) or median < 0:
        return ConsolidationWindow(
            length,
            start,
            end,
            "insufficient",
            ("industry_median_unavailable",),
        )
    earliest = history.index.min().date()
    if earliest > start:
        return ConsolidationWindow(
            length,
            start,
            end_session,
            "insufficient",
            ("history_too_short",),
            industry_median_range_pct=float(median),
        )
    rows = _window_rows(history, start, end_session)
    measured = _measure(rows)
    if measured is None:
        return ConsolidationWindow(
            length,
            start,
            end_session,
            "insufficient",
            ("missing_adjusted_ohlc",),
            industry_median_range_pct=float(median),
        )
    range_pct, drift_pct, lower, upper = measured
    qualifies = range_pct <= median and drift_pct <= median
    return ConsolidationWindow(
        length,
        start,
        end_session,
        "qualifies" if qualifies else "does_not_qualify",
        (),
        range_pct=range_pct,
        drift_pct=drift_pct,
        industry_median_range_pct=float(median),
        lower=lower,
        upper=upper,
    )


def window_range_pct(history: pd.DataFrame, *, as_of: date, length: str) -> float | None:
    """High-low range percent for one member window, or None when it cannot be computed."""

    if getattr(history, "attrs", {}).get("adjusted_ohlc") is not True:
        return None
    end_session = _end_session(history, as_of)
    if end_session is None or not _has_ohlc(history):
        return None
    rows = _window_rows(history, consolidation_window_start(as_of, length), end_session)
    measured = _measure(rows)
    return None if measured is None else measured[0]


def _has_ohlc(history: pd.DataFrame) -> bool:
    return {"high", "low", "close"}.issubset(history.columns)


def _window_rows(history: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    if not isinstance(history.index, pd.DatetimeIndex):
        raise TypeError("history must have a DatetimeIndex")
    index = history.index.normalize()
    mask = (index >= pd.Timestamp(start)) & (index <= pd.Timestamp(end))
    return history.loc[mask]


def _measure(rows: pd.DataFrame) -> tuple[float, float, float, float] | None:
    if rows.empty:
        return None
    high = pd.to_numeric(rows["high"], errors="coerce")
    low = pd.to_numeric(rows["low"], errors="coerce")
    close = pd.to_numeric(rows["close"], errors="coerce")
    if not bool(high.notna().all() and low.notna().all() and close.notna().all()):
        return None
    if bool((high < low).any()):
        return None
    lower = float(low.min())
    upper = float(high.max())
    midpoint = (upper + lower) / 2
    if not isfinite(midpoint) or midpoint <= 0:
        return None
    first = float(close.iloc[0])
    last = float(close.iloc[-1])
    range_pct = (upper - lower) / midpoint * 100
    drift_pct = abs(last - first) / midpoint * 100
    if not isfinite(range_pct) or not isfinite(drift_pct):
        return None
    return range_pct, drift_pct, lower, upper


def _finite_or_none(value: float | None) -> float | None:
    if value is None or not isfinite(value):
        return None
    return float(value)
