"""Pure historical-window technical assessment."""

from dataclasses import dataclass
from datetime import date
from math import isfinite
from typing import Literal

import pandas as pd

from market_data.domain.consolidation import (
    CONSOLIDATION_WINDOW_LENGTHS,
    ConsolidationResult,
    ConsolidationWindow,
)

EvidenceState = Literal["available", "insufficient", "unavailable", "stale", "error"]


@dataclass(frozen=True, slots=True)
class HistoricalPeerEvidence:
    cutoff: date
    industry_id: str
    medians: tuple[float | None, ...]
    valid_counts: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class AssessmentContext:
    entity_id: str
    industry_id: str
    source_id: str
    as_of: date
    observed_on: date | None
    state: EvidenceState
    expected_sessions: tuple[date, ...] = ()
    reason: str | None = None
    peer_evidence: tuple[HistoricalPeerEvidence, ...] = ()


@dataclass(frozen=True, slots=True)
class ComponentEvidence:
    state: EvidenceState
    points: int | None
    reason: str | None = None
    event_date: date | None = None
    ratio: float | None = None
    resistance: float | None = None
    current: float | None = None
    previous: float | None = None
    sma50: float | None = None
    sma150: float | None = None


@dataclass(frozen=True, slots=True)
class TechnicalAssessment:
    context: AssessmentContext
    state: EvidenceState
    total: int | None
    breakout: ComponentEvidence
    volume: ComponentEvidence
    sma50_slope: ComponentEvidence
    window: ConsolidationWindow | None
    duration_sessions: int | None
    reason: str | None = None


def _unavailable(state: EvidenceState, reason: str) -> ComponentEvidence:
    return ComponentEvidence(state, None, reason)


def _valid_series(series: pd.Series, *, positive: bool) -> bool:
    return bool(
        series.notna().all()
        and series.map(
            lambda value: isfinite(float(value)) and (value > 0 if positive else value >= 0)
        ).all()
    )


def _qualifying_window(result: ConsolidationResult) -> ConsolidationWindow | None:
    checkable = [window for window in result.windows if window.state != "insufficient"]
    if not checkable or checkable[-1].state != "qualifies":
        return None
    return checkable[-1]


def _valid_window_result(
    result: ConsolidationResult, context: AssessmentContext, day: date
) -> bool:
    checkable = [window for window in result.windows if window.state != "insufficient"]
    matching = [evidence for evidence in context.peer_evidence if evidence.cutoff == day]
    if (
        result.instrument_id != context.entity_id
        or result.as_of != day
        or result.source_id != context.source_id
        or result.detector_version != "industry-range-windows-v1"
        or result.state != "sufficient"
        or result.observed_through != day
        or tuple(window.length for window in result.windows) != CONSOLIDATION_WINDOW_LENGTHS
        or len(matching) != 1
        or not checkable
    ):
        return False
    peer = matching[0]
    if (
        peer.industry_id != context.industry_id
        or len(peer.medians) != len(CONSOLIDATION_WINDOW_LENGTHS)
        or len(peer.valid_counts) != len(CONSOLIDATION_WINDOW_LENGTHS)
    ):
        return False
    for window, median, count in zip(
        result.windows, peer.medians, peer.valid_counts, strict=True
    ):
        if window.state == "insufficient":
            continue
        if (
            window.state not in ("qualifies", "does_not_qualify")
            or count < 5
            or median is None
            or not isfinite(median)
            or median < 0
            or window.industry_median_range_pct != median
            or window.range_pct is None
            or window.drift_pct is None
            or not isfinite(window.range_pct)
            or not isfinite(window.drift_pct)
            or window.range_pct < 0
            or window.drift_pct < 0
            or (window.state == "qualifies")
            != (window.range_pct <= median and window.drift_pct <= median)
        ):
            return False
    expected_state = "consolidating" if checkable[-1].state == "qualifies" else "none_detected"
    return result.screening_state == expected_state and all(
        window.start_session <= window.end_session == day
        and (
            window.state != "qualifies"
            or (
                window.lower is not None
                and window.upper is not None
                and isfinite(window.lower)
                and isfinite(window.upper)
                and 0 < window.lower <= window.upper
            )
        )
        for window in checkable
    )


def assess_technical(
    history: pd.DataFrame,
    *,
    context: AssessmentContext,
    windows: dict[date, ConsolidationResult],
) -> TechnicalAssessment:
    """Assess one verified context from completed bars and per-cutoff window results."""
    if not context.entity_id or not context.industry_id or not context.source_id:
        raise ValueError("Assessment requires entity, industry and source identities")
    if context.state != "available":
        reason = context.reason or f"Assessment context is {context.state}."
        unavailable = _unavailable(context.state, reason)
        return TechnicalAssessment(
            context, context.state, None, unavailable, unavailable, unavailable, None, None, reason
        )
    if history.attrs.get("source_id") != context.source_id:
        reason = "History source does not match the assessment context."
        invalid = _unavailable("insufficient", reason)
        return TechnicalAssessment(
            context, "insufficient", None, invalid, invalid, invalid, None, None, reason
        )
    if not isinstance(history.index, pd.DatetimeIndex) or history.index.has_duplicates:
        reason = "History must have unique dated observations."
        invalid = _unavailable("insufficient", reason)
        return TechnicalAssessment(
            context, "insufficient", None, invalid, invalid, invalid, None, None, reason
        )

    completed = history.loc[history.index.date <= context.as_of].sort_index().copy()
    observed_dates = tuple(index.date() for index in completed.index)
    dates = tuple(day for day in context.expected_sessions if day <= context.as_of)
    if (
        not observed_dates
        or not dates
        or context.observed_on != observed_dates[-1]
        or tuple(sorted(set(dates))) != dates
        or len(set(observed_dates)) != len(observed_dates)
        or not set(observed_dates).issubset(dates)
    ):
        reason = "Expected completed sessions or observed date do not match history."
        invalid = _unavailable("insufficient", reason)
        return TechnicalAssessment(
            context, "insufficient", None, invalid, invalid, invalid, None, None, reason
        )
    if observed_dates[-1] != dates[-1]:
        reason = "History does not reach the expected completed session."
        stale = _unavailable("stale", reason)
        return TechnicalAssessment(
            context, "stale", None, stale, stale, stale, None, None, reason
        )
    completed.index = pd.DatetimeIndex(observed_dates)
    completed = completed.reindex(pd.DatetimeIndex(dates))

    closes = pd.to_numeric(
        completed.get("close", pd.Series(index=completed.index, dtype=float)), errors="coerce"
    )
    volumes = pd.to_numeric(
        completed.get("volume", pd.Series(index=completed.index, dtype=float)), errors="coerce"
    )
    sma50: float | None = None
    sma150: float | None = None
    previous50: float | None = None
    adjusted = history.attrs.get("adjusted_ohlc") is True
    if adjusted and len(closes) >= 55 and _valid_series(closes.iloc[-55:], positive=True):
        sma50 = float(closes.iloc[-50:].mean())
        previous50 = float(closes.iloc[-55:-5].mean())
    if adjusted and len(closes) >= 150 and _valid_series(closes.iloc[-150:], positive=True):
        sma150 = float(closes.iloc[-150:].mean())

    if sma50 is None or previous50 is None:
        slope = _unavailable(
            "insufficient", "At least 55 valid adjusted completed closes are required."
        )
    else:
        slope = ComponentEvidence(
            "available", 25 if sma50 > previous50 else 0, current=sma50, previous=previous50
        )

    if history.attrs.get("volume_comparable") is not True:
        volume = _unavailable("insufficient", "Volume comparability is not established.")
    elif len(volumes) < 25 or not _valid_series(volumes.iloc[-25:], positive=False):
        volume = _unavailable("insufficient", "Recent volume or its baseline is incomplete.")
    else:
        ratios: list[tuple[float, date]] = []
        for position in range(len(volumes) - 5, len(volumes)):
            baseline = float(volumes.iloc[position - 20 : position].mean())
            if not isfinite(baseline) or baseline <= 0:
                ratios.clear()
                break
            ratios.append((float(volumes.iloc[position]) / baseline, dates[position]))
        if not ratios:
            volume = _unavailable("insufficient", "Recent volume baseline must be positive.")
        else:
            ratio, volume_date = max(ratios)
            volume = ComponentEvidence(
                "available", 25 if ratio >= 2.0 else 0, event_date=volume_date, ratio=ratio
            )

    selected: ConsolidationWindow | None = None
    duration: int | None = None
    breakout: ComponentEvidence
    candidate_dates = dates[-10:]
    valid_results = all(
        day in windows and _valid_window_result(windows[day], context, day)
        for day in candidate_dates
    )
    if (
        len(candidate_dates) < 10
        or not valid_results
        or sma50 is None
        or sma150 is None
        or not adjusted
    ):
        breakout = _unavailable(
            "insufficient", "Historical windows or adjusted prices are insufficient."
        )
    else:
        positions = {day: position for position, day in enumerate(dates)}
        events: list[tuple[int, int, ConsolidationWindow]] = []
        for day in candidate_dates:
            candidate = _qualifying_window(windows[day])
            if candidate is None or candidate.upper is None:
                continue
            position = positions[day]
            for event_pos in range(position + 1, min(position + 6, len(dates))):
                prior = float(closes.iloc[event_pos - 1])
                current = float(closes.iloc[event_pos])
                if prior <= candidate.upper < current:
                    if event_pos >= len(dates) - 5 and float(closes.iloc[-1]) > max(
                        candidate.upper, sma50, sma150
                    ):
                        events.append((event_pos, position, candidate))
                    break
        if events:
            event_pos, _, selected = max(events, key=lambda event: (event[0], event[1]))
            breakout = ComponentEvidence(
                "available",
                50,
                event_date=dates[event_pos],
                resistance=selected.upper,
                current=float(closes.iloc[-1]),
                sma50=sma50,
                sma150=sma150,
            )
        else:
            for day in reversed(dates[-6:]):
                selected = _qualifying_window(windows[day])
                if selected is not None:
                    break
            breakout = ComponentEvidence(
                "available", 0, current=float(closes.iloc[-1]), sma50=sma50, sma150=sma150
            )
        if selected is not None:
            duration = sum(
                selected.start_session <= day <= selected.end_session for day in observed_dates
            )

    components = (breakout, volume, slope)
    failure = next((item for item in components if item.state != "available"), None)
    if failure is not None:
        return TechnicalAssessment(
            context,
            failure.state,
            None,
            breakout,
            volume,
            slope,
            selected,
            duration,
            failure.reason,
        )
    total = sum(item.points for item in components if item.points is not None)
    return TechnicalAssessment(
        context, "available", total, breakout, volume, slope, selected, duration
    )


def assessment_sort_key(result: TechnicalAssessment) -> tuple[int, int, str]:
    """Sort available totals and observed windows in descending order."""
    return (
        -(result.total if result.total is not None else -1),
        -(result.duration_sessions if result.duration_sessions is not None else -1),
        result.context.entity_id,
    )


def technical_filter_conditions(
    history: pd.DataFrame, *, context: AssessmentContext
) -> dict[str, bool | None]:
    conditions: dict[str, bool | None] = {
        "Above 50 SMA": None,
        "Volume spike": None,
        "50 SMA rising": None,
        "Breakout above 20-session high": None,
    }
    assessment = assess_technical(history, context=context, windows={})
    if assessment.volume.state == "available":
        conditions["Volume spike"] = assessment.volume.points == 25
    if assessment.sma50_slope.state == "available":
        conditions["50 SMA rising"] = assessment.sma50_slope.points == 25
    if (
        context.state != "available"
        or history.attrs.get("source_id") != context.source_id
        or history.attrs.get("adjusted_ohlc") is not True
        or not isinstance(history.index, pd.DatetimeIndex)
        or history.index.has_duplicates
        or not context.expected_sessions
    ):
        return conditions
    dates = tuple(day for day in context.expected_sessions if day <= context.as_of)
    completed = history.loc[history.index.date <= context.as_of].sort_index()
    observed = tuple(index.date() for index in completed.index)
    if (
        not dates
        or tuple(sorted(set(dates))) != dates
        or not observed
        or len(set(observed)) != len(observed)
        or not set(observed).issubset(dates)
        or observed[-1] != dates[-1]
        or context.observed_on != observed[-1]
    ):
        return conditions
    closes = pd.to_numeric(
        completed.get("close", pd.Series(index=completed.index, dtype=float)), errors="coerce"
    )
    closes.index = pd.DatetimeIndex(observed)
    closes = closes.reindex(pd.DatetimeIndex(dates))
    if len(closes) >= 50 and _valid_series(closes.iloc[-50:], positive=True):
        conditions["Above 50 SMA"] = float(closes.iloc[-1]) > float(closes.iloc[-50:].mean())
    if len(closes) >= 21 and _valid_series(closes.iloc[-21:], positive=True):
        conditions["Breakout above 20-session high"] = (
            float(closes.iloc[-1]) > float(closes.iloc[-21:-1].max())
        )
    return conditions
