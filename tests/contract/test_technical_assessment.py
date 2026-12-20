from dataclasses import replace
from datetime import date, timedelta

import pandas as pd
import pytest

from market_data.domain.consolidation import (
    CONSOLIDATION_WINDOW_LENGTHS,
    ConsolidationResult,
    ConsolidationWindow,
    detect_consolidation,
)
from market_data.domain.technical_assessment import (
    AssessmentContext,
    HistoricalPeerEvidence,
    assess_technical,
    assessment_sort_key,
    technical_filter_conditions,
)
from tests.support.technical_assessment_fixtures import daily_history


def _result(cutoff: date, *, qualifies: bool, upper: float = 105.0) -> ConsolidationResult:
    window = ConsolidationWindow(
        "1w",
        cutoff - timedelta(days=31),
        cutoff,
        "qualifies" if qualifies else "does_not_qualify",
        (),
        range_pct=2.0 if qualifies else 4.0,
        drift_pct=1.0,
        industry_median_range_pct=3.0,
        lower=95.0,
        upper=upper,
    )
    return ConsolidationResult(
        "stock-1",
        "industry-range-windows-v1",
        cutoff,
        "fixture",
        "sufficient",
        (),
        observed_through=cutoff,
        windows=(window,) + tuple(
            ConsolidationWindow(length, cutoff, cutoff, "insufficient", ())
            for length in CONSOLIDATION_WINDOW_LENGTHS[1:]
        ),
        screening_state="consolidating" if qualifies else "none_detected",
    )


def _case() -> tuple[pd.DataFrame, AssessmentContext, dict[date, ConsolidationResult]]:
    history = daily_history(start="2024-01-02", end="2026-10-23", amplitude=0)
    history.loc[history.index[-3:], ["open", "high", "low", "close"]] = [110.0, 111.0, 109.0, 110.0]
    history.loc[history.index[-1], "volume"] = 2_000.0
    cutoff = history.index[-1].date()
    context = AssessmentContext(
        entity_id="stock-1",
        industry_id="industry-1",
        source_id="fixture",
        as_of=cutoff,
        observed_on=cutoff,
        state="available",
        expected_sessions=tuple(index.date() for index in history.index),
        peer_evidence=tuple(
            HistoricalPeerEvidence(
                cutoff=index.date(),
                industry_id="industry-1",
                medians=(3.0, None, None, None, None, None),
                valid_counts=(5, 0, 0, 0, 0, 0),
            )
            for index in history.index[-10:]
        ),
    )
    results = {
        index.date(): _result(index.date(), qualifies=False) for index in history.index[-10:]
    }
    base = history.index[-5].date()
    results[base] = _result(base, qualifies=True)
    return history, context, results


def test_full_score_and_breakout_date() -> None:
    history, context, windows = _case()
    result = assess_technical(history, context=context, windows=windows)
    assert result.total == 100
    assert result.breakout.points == 50
    assert result.volume.points == 25
    assert result.sma50_slope.points == 25
    assert result.breakout.event_date == history.index[-3].date()
    assert result.volume.ratio == pytest.approx(2.0)


def test_real_detector_results_are_accepted_with_matching_peer_medians() -> None:
    history, context, _ = _case()
    medians = dict.fromkeys(CONSOLIDATION_WINDOW_LENGTHS, 100.0)
    cutoffs = context.expected_sessions[-10:]
    windows = {
        cutoff: detect_consolidation(
            context.entity_id, history, as_of=cutoff, industry_median_range_pct=medians
        )
        for cutoff in cutoffs
    }
    context = replace(
        context,
        peer_evidence=tuple(
            HistoricalPeerEvidence(
                cutoff=cutoff,
                industry_id=context.industry_id,
                medians=tuple(medians[length] for length in CONSOLIDATION_WINDOW_LENGTHS),
                valid_counts=(5, 5, 5, 5, 5, 5),
            )
            for cutoff in cutoffs
        ),
    )
    result = assess_technical(history, context=context, windows=windows)
    assert result.state == "available"
    assert result.total is not None


def test_technical_filters_reuse_score_components_and_strict_high() -> None:
    history, context, _ = _case()
    conditions = technical_filter_conditions(history, context=context)
    assert conditions == {
        "Above 50 SMA": True,
        "Volume spike": True,
        "50 SMA rising": True,
        "Breakout above 20-session high": False,
    }
    history.loc[history.index[-1], "close"] = 111.0
    assert technical_filter_conditions(history, context=context)["Breakout above 20-session high"]


def test_technical_filters_do_not_match_stale_or_missing_history() -> None:
    history, context, _ = _case()
    result = technical_filter_conditions(history.iloc[:-1], context=context)
    assert all(value is None for value in result.values())
    history.loc[history.index[-1], "volume"] = float("nan")
    result = technical_filter_conditions(history, context=context)
    assert result["Volume spike"] is None
    assert result["Above 50 SMA"] is True


def test_technical_filters_enforce_equal_and_missing_session_boundaries() -> None:
    history, context, _ = _case()
    history.loc[history.index[-55:], "close"] = 100.0
    result = technical_filter_conditions(history, context=context)
    assert result["Above 50 SMA"] is False
    assert result["50 SMA rising"] is False
    assert result["Breakout above 20-session high"] is False
    result = technical_filter_conditions(history.drop(history.index[-10]), context=context)
    assert result["Above 50 SMA"] is None
    assert result["50 SMA rising"] is None
    assert result["Breakout above 20-session high"] is None
    assert result["Volume spike"] is None


def test_latest_close_at_resistance_is_not_a_breakout() -> None:
    history, context, windows = _case()
    history.loc[history.index[-1], "close"] = 105.0
    result = assess_technical(history, context=context, windows=windows)
    assert result.breakout.points == 0


@pytest.mark.parametrize(("first_above", "expected"), [(-5, 50), (-6, 0)])
def test_breakout_recency_boundary(first_above: int, expected: int) -> None:
    history, context, windows = _case()
    history.loc[history.index[-10:], ["open", "high", "low", "close"]] = [
        100.0,
        101.0,
        99.0,
        100.0,
    ]
    history.loc[history.index[first_above:], ["open", "high", "low", "close"]] = [
        110.0,
        111.0,
        109.0,
        110.0,
    ]
    windows[history.index[-5].date()] = _result(history.index[-5].date(), qualifies=False)
    base = history.index[-10].date()
    windows[base] = _result(base, qualifies=True)
    result = assess_technical(history, context=context, windows=windows)
    assert result.breakout.points == expected


def test_close_equal_to_sma_does_not_qualify() -> None:
    history, context, windows = _case()
    history.loc[:, ["open", "high", "low", "close"]] = [100.0, 102.0, 98.0, 100.0]
    history.loc[history.index[-3], "close"] = 101.0
    history.loc[history.index[-2], "close"] = 99.0
    windows[history.index[-5].date()] = _result(history.index[-5].date(), qualifies=False)
    base = history.index[-2].date()
    windows[base] = _result(base, qualifies=True, upper=99.5)
    result = assess_technical(history, context=context, windows=windows)
    assert result.breakout.sma50 == pytest.approx(100.0)
    assert result.breakout.points == 0


def test_only_first_crossing_of_a_base_counts() -> None:
    history, context, windows = _case()
    history.loc[history.index[-6], ["open", "high", "low", "close"]] = [110.0, 111.0, 109.0, 110.0]
    base = history.index[-10].date()
    windows[base] = _result(base, qualifies=True)
    windows[history.index[-5].date()] = _result(history.index[-5].date(), qualifies=False)
    result = assess_technical(history, context=context, windows=windows)
    assert result.breakout.points == 0


def test_latest_base_wins_when_crossing_event_is_shared() -> None:
    history, context, windows = _case()
    base = history.index[-4].date()
    windows[base] = _result(base, qualifies=True)
    result = assess_technical(history, context=context, windows=windows)
    assert result.breakout.points == 50
    assert result.window is not None
    assert result.window.end_session == base


def test_recent_volume_equality_and_missing_baseline() -> None:
    history, context, windows = _case()
    result = assess_technical(history, context=context, windows=windows)
    assert result.volume.points == 25
    history.loc[history.index[-25:-1], "volume"] = 0.0
    invalid = assess_technical(history, context=context, windows=windows)
    assert invalid.total is None
    assert invalid.volume.state == "insufficient"


def test_equal_volume_maxima_choose_latest_session() -> None:
    history, context, windows = _case()
    history.loc[history.index[-5:], "volume"] = [2000.0, 2100.0, 1000.0, 1000.0, 1000.0]
    result = assess_technical(history, context=context, windows=windows)
    assert result.volume.ratio == pytest.approx(2.0)
    assert result.volume.event_date == history.index[-4].date()


def test_valid_absent_breakout_is_zero_not_insufficient() -> None:
    history, context, windows = _case()
    windows = {day: _result(day, qualifies=False) for day in windows}
    result = assess_technical(history, context=context, windows=windows)
    assert result.breakout.state == "available"
    assert result.breakout.points == 0
    assert result.total == 50


@pytest.mark.parametrize("upper", [None, float("nan"), float("inf"), 0.0, -1.0])
def test_invalid_qualifying_resistance_is_not_a_known_absent_breakout(
    upper: float | None,
) -> None:
    history, context, windows = _case()
    cutoff = history.index[-5].date()
    result = windows[cutoff]
    windows[cutoff] = replace(
        result, windows=(replace(result.windows[0], upper=upper), *result.windows[1:])
    )
    assessment = assess_technical(history, context=context, windows=windows)
    assert assessment.breakout.state == "insufficient"
    assert assessment.total is None


def test_inconsistent_screening_state_is_not_a_known_absent_breakout() -> None:
    history, context, windows = _case()
    cutoff = history.index[-5].date()
    windows[cutoff] = replace(windows[cutoff], screening_state="none_detected")
    assessment = assess_technical(history, context=context, windows=windows)
    assert assessment.breakout.state == "insufficient"
    assert assessment.total is None


def test_duration_counts_observed_sessions_not_calendar_session_gaps() -> None:
    history, context, windows = _case()
    cutoff = history.index[-5].date()
    result = windows[cutoff]
    start = history.index[-250].date()
    windows[cutoff] = replace(
        result, windows=(replace(result.windows[0], start_session=start), *result.windows[1:])
    )
    history = history.drop(index=history.index[-200])
    assessment = assess_technical(history, context=context, windows=windows)
    assert assessment.total == 100
    assert assessment.duration_sessions == sum(
        start <= index.date() <= cutoff for index in history.index
    )


def test_invalid_or_mismatched_detector_result_is_insufficient() -> None:
    history, context, windows = _case()
    day = history.index[-4].date()
    windows[day] = replace(windows[day], instrument_id="different-stock")
    result = assess_technical(history, context=context, windows=windows)
    assert result.total is None
    assert result.breakout.state == "insufficient"
    assert result.volume.points == 25


@pytest.mark.parametrize("kind", ["no_median", "wrong_industry", "too_few_peers", "wrong_state"])
def test_unverified_window_evidence_is_insufficient(kind: str) -> None:
    history, context, windows = _case()
    cutoff = history.index[-5].date()
    if kind == "no_median":
        result = windows[cutoff]
        windows[cutoff] = replace(
            result,
            windows=(
                replace(result.windows[0], industry_median_range_pct=None),
                *result.windows[1:],
            ),
        )
    elif kind == "wrong_state":
        result = windows[cutoff]
        windows[cutoff] = replace(
            result,
            windows=(replace(result.windows[0], range_pct=4.0), *result.windows[1:]),
        )
    else:
        peers = list(context.peer_evidence)
        position = next(i for i, peer in enumerate(peers) if peer.cutoff == cutoff)
        peers[position] = (
            replace(peers[position], industry_id="another-industry")
            if kind == "wrong_industry"
            else replace(peers[position], valid_counts=(4, 0, 0, 0, 0, 0))
        )
        context = replace(context, peer_evidence=tuple(peers))
    result = assess_technical(history, context=context, windows=windows)
    assert result.total is None
    assert result.breakout.state == "insufficient"


@pytest.mark.parametrize("kind", ["missing", "reordered"])
def test_invalid_detector_window_sequence_is_insufficient(kind: str) -> None:
    history, context, windows = _case()
    cutoff = history.index[-5].date()
    detected = windows[cutoff].windows
    invalid = detected[:1] if kind == "missing" else detected[::-1]
    windows[cutoff] = replace(windows[cutoff], windows=invalid)
    result = assess_technical(history, context=context, windows=windows)
    assert result.total is None
    assert result.breakout.state == "insufficient"


def test_flat_sma_has_zero_slope_points() -> None:
    history, context, windows = _case()
    history.loc[:, "close"] = 100.0
    result = assess_technical(history, context=context, windows=windows)
    assert result.sma50_slope.points == 0


def test_stale_context_and_missing_window_are_not_zero_scores() -> None:
    history, context, windows = _case()
    stale = assess_technical(history, context=replace(context, state="stale"), windows=windows)
    assert stale.total is None
    assert stale.state == "stale"
    windows.pop(history.index[-2].date())
    incomplete = assess_technical(history, context=context, windows=windows)
    assert incomplete.total is None
    assert incomplete.breakout.state == "insufficient"


def test_missing_old_session_preserves_independent_recent_evidence() -> None:
    history, context, windows = _case()
    history = history.drop(history.index[-100])
    result = assess_technical(history, context=context, windows=windows)
    assert result.total is None
    assert result.breakout.state == "insufficient"
    assert result.volume.points == 25
    assert result.sma50_slope.points == 25


def test_history_not_reaching_expected_latest_session_is_stale() -> None:
    history, context, windows = _case()
    history = history.iloc[:-1].copy()
    context = replace(context, observed_on=history.index[-1].date())
    result = assess_technical(history, context=context, windows=windows)
    assert result.total is None
    assert result.state == "stale"


def test_source_mismatch_cannot_produce_a_total() -> None:
    history, context, windows = _case()
    history.attrs["source_id"] = "different-source"
    result = assess_technical(history, context=context, windows=windows)
    assert result.total is None
    assert result.state == "insufficient"


def test_unadjusted_price_does_not_make_sma_evidence_valid() -> None:
    history, context, windows = _case()
    history.attrs["adjusted_ohlc"] = False
    result = assess_technical(history, context=context, windows=windows)
    assert result.total is None
    assert result.breakout.state == "insufficient"
    assert result.sma50_slope.state == "insufficient"
    assert result.volume.points == 25


def test_future_prices_cannot_change_assessment() -> None:
    history, context, windows = _case()
    before = assess_technical(history, context=context, windows=windows)
    future = history.iloc[[-1]].copy()
    future.index = pd.DatetimeIndex([history.index[-1] + timedelta(days=4)])
    future.loc[:, "close"] = 500.0
    augmented = pd.concat([history, future])
    augmented.attrs.update(history.attrs)
    after = assess_technical(augmented, context=context, windows=windows)
    assert after.total == before.total
    assert after.breakout.event_date == before.breakout.event_date


def test_equal_score_sorts_longer_window_first() -> None:
    history, context, windows = _case()
    short = assess_technical(history, context=context, windows=windows)
    longer_windows = dict(windows)
    base = history.index[-5].date()
    selected = longer_windows[base]
    longer = replace(
        selected.windows[0], start_session=selected.windows[0].start_session - timedelta(days=60)
    )
    longer_windows[base] = replace(selected, windows=(longer, *selected.windows[1:]))
    long = assess_technical(history, context=context, windows=longer_windows)
    assert assessment_sort_key(long) < assessment_sort_key(short)
