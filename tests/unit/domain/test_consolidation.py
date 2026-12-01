from datetime import date

import pandas as pd

from market_data.domain.consolidation import (
    CONSOLIDATION_WINDOW_LENGTHS,
    DETECTOR_VERSION,
    consolidation_window_start,
    detect_consolidation,
    industry_median_range_pct,
    window_range_pct,
)
from market_data.domain.stock_chart import stock_chart_visible_start


def _history(periods: int, *, high_spread: float = 0.01, drift: float = 0.0) -> pd.DataFrame:
    index = pd.bdate_range(end="2026-10-23", periods=periods)
    close = pd.Series([100.0 + drift * step for step in range(periods)], index=index)
    frame = pd.DataFrame(
        {
            "high": close * (1 + high_spread),
            "low": close * (1 - high_spread),
            "close": close,
        },
        index=index,
    )
    frame.attrs["adjusted_ohlc"] = True
    frame.attrs["source_id"] = "fixture"
    return frame


def _medians(value: float) -> dict[str, float]:
    return {length: value for length in CONSOLIDATION_WINDOW_LENGTHS}


def test_windows_follow_calendar_lengths_and_include_the_start_session() -> None:
    as_of = date(2026, 10, 23)
    assert consolidation_window_start(as_of, "1w") == date(2026, 10, 16)
    pairs = (("1m", "1m"), ("3m", "3m"), ("6m", "6m"), ("1y", "12m"), ("1.5y", "18m"))
    for length, period in pairs:
        assert consolidation_window_start(as_of, length) == stock_chart_visible_start(as_of, period)


def test_window_range_includes_boundary_days_and_excludes_other_days() -> None:
    history = pd.DataFrame(
        {
            "high": [500.0, 110.0, 120.0, 500.0],
            "low": [1.0, 90.0, 100.0, 1.0],
            "close": [100.0, 100.0, 100.0, 100.0],
        },
        index=pd.to_datetime(
            ["2026-10-15 12:00", "2026-10-16 12:00", "2026-10-23 16:00", "2026-10-24 12:00"]
        ),
    )
    history.attrs["adjusted_ohlc"] = True

    assert window_range_pct(history, as_of=date(2026, 10, 23), length="1w") == 30 / 105 * 100


def test_non_datetime_index_is_insufficient() -> None:
    history = _history(20).reset_index(drop=True)

    assert window_range_pct(history, as_of=date(2026, 10, 23), length="1w") is None
    result = detect_consolidation(
        "instrument-a",
        history,
        as_of=date(2026, 10, 23),
        industry_median_range_pct=_medians(20),
    )
    assert result.state == "insufficient"
    assert "missing_adjusted_ohlc" in result.reason_codes


def test_window_qualifies_only_against_the_supplied_industry_median() -> None:
    history = _history(500, high_spread=0.02)
    result = detect_consolidation(
        "instrument-a",
        history,
        as_of=date(2026, 10, 23),
        industry_median_range_pct=_medians(20),
    )

    assert result.detector_version == DETECTOR_VERSION
    assert result.source_id == "fixture"
    assert [window.length for window in result.windows] == list(CONSOLIDATION_WINDOW_LENGTHS)
    assert all(window.state == "qualifies" for window in result.windows)
    assert result.screening_state == "consolidating"
    assert not result.intervals


def test_missing_ohlc_is_insufficient_and_is_not_inferred() -> None:
    history = _history(80)
    history = history.drop(columns=["high", "low"])

    result = detect_consolidation(
        "instrument-a",
        history,
        as_of=history.index[-1].date(),
        industry_median_range_pct=_medians(50),
    )

    assert result.state == "insufficient"
    assert "missing_adjusted_ohlc" in result.reason_codes
    assert all(window.state == "insufficient" for window in result.windows)
    assert result.screening_state == "insufficient"


def test_longest_checked_window_controls_screening_when_a_shorter_window_passes() -> None:
    history = _history(500, high_spread=0.01)
    # Widen only the last 20 sessions so short windows fail and the long window still passes.
    history.loc[history.index[-5:], "high"] = 160
    history.loc[history.index[-5:], "low"] = 140
    medians = _medians(30)
    medians["1.5y"] = 5

    result = detect_consolidation(
        "instrument-a",
        history,
        as_of=history.index[-1].date(),
        industry_median_range_pct=medians,
    )

    by_length = {window.length: window.state for window in result.windows}
    assert by_length["1w"] == "does_not_qualify"
    assert by_length["1.5y"] == "does_not_qualify"
    assert result.screening_state == "none_detected"


def test_screening_uses_the_longest_checkable_window_when_the_longest_is_not_checkable() -> None:
    history = _history(40, high_spread=0.01)
    result = detect_consolidation(
        "instrument-a",
        history,
        as_of=history.index[-1].date(),
        industry_median_range_pct=_medians(20),
    )

    by_length = {window.length: window for window in result.windows}
    assert by_length["1w"].state == "qualifies"
    assert by_length["1.5y"].state == "insufficient"
    assert result.screening_state == "consolidating"


def test_industry_median_requires_five_member_ranges() -> None:
    assert industry_median_range_pct([1, 2, 3, 4]) is None
    assert industry_median_range_pct([1, 2, 3, 4, 9]) == 3
