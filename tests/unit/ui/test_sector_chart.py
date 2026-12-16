from datetime import date, timedelta

import pandas as pd

from market_data.domain.consolidation import (
    ConsolidationInterval,
    ConsolidationWindow,
    VolumeContext,
)
from market_leadership.ui.sector_chart import build_sector_chart, build_stock_price_chart


def _interval(start: date, end: date) -> ConsolidationInterval:
    return ConsolidationInterval(
        interval_id="interval-a",
        instrument_id="instrument-a",
        detector_version="quiet-sideways-v1",
        start_session=start,
        end_session=end,
        duration_sessions=5,
        approx_calendar_duration=(end - start).days + 1,
        lower=95.0,
        upper=105.0,
        width_absolute=10.0,
        width_pct=100 * (105 / 95 - 1),
        median_atr14=2.0,
        volume_context=VolumeContext(20, 2.0, 1000.0, 900.0, 0),
        as_of=end,
        observable_history_start=start,
        start_boundary_truncated=False,
        ongoing=True,
        current_or_previous_session=True,
    )


def test_stock_price_chart_draws_every_qualifying_window_without_forecast_words() -> None:
    index = pd.bdate_range(end="2026-10-23", periods=40)
    frame = pd.DataFrame(
        {
            "open": [100.0] * 40,
            "high": [101.0] * 40,
            "low": [99.0] * 40,
            "close": [100.0] * 40,
            "volume": [1000.0] * 40,
        },
        index=index,
    )
    windows = (
        ConsolidationWindow(
            "1m",
            index[0].date(),
            index[-1].date(),
            "qualifies",
            (),
            range_pct=2.0,
            drift_pct=0.2,
            industry_median_range_pct=4.0,
            lower=99.0,
            upper=101.0,
        ),
        ConsolidationWindow(
            "3m",
            index[0].date() - timedelta(days=40),
            index[-1].date(),
            "qualifies",
            (),
            range_pct=3.0,
            drift_pct=0.4,
            industry_median_range_pct=5.0,
            lower=98.0,
            upper=102.0,
        ),
    )
    spec = build_stock_price_chart(frame, consolidation_windows=windows).to_dict()
    layers = spec["vconcat"][0]["layer"]
    assert sum(layer["mark"]["type"] == "rect" for layer in layers) == 1
    text = str(spec)
    assert "1m" in text and "3m" in text
    for forbidden in ("consolidation", "forecast", "breakout"):
        assert forbidden not in text.lower()


def test_sector_chart_uses_dark_mode_palette() -> None:
    index = pd.date_range("2026-01-01", periods=60, freq="B")
    frame = pd.DataFrame(
        {
            "close": range(100, 160),
            "sma50": range(95, 155),
            "volume": range(1_000_000, 1_000_060),
        },
        index=index,
    )

    specification = build_sector_chart(frame, dark_mode=True).to_dict()

    assert specification["background"] == "#111820"
    assert specification["vconcat"][0]["encoding"]["color"]["scale"]["range"] == [
        "#7dd3fc",
        "#f4b860",
    ]
    assert specification["config"]["axis"]["labelColor"] == "#aebbc8"


def test_sector_chart_colors_volume_by_close_direction() -> None:
    index = pd.date_range("2026-01-01", periods=4, freq="B")
    frame = pd.DataFrame(
        {
            "close": [100, 105, 101, 101],
            "sma50": [100, 101, 102, 103],
            "volume": [1_000_000, 1_100_000, 900_000, 800_000],
        },
        index=index,
    )

    specification = build_sector_chart(frame).to_dict()
    volume_specification = specification["vconcat"][1]

    assert volume_specification["encoding"]["color"]["field"] == "volume_signal"
    assert volume_specification["encoding"]["color"]["scale"] == {
        "domain": ["Buy", "Sell", "Neutral"],
        "range": ["#16a34a", "#dc2626", "#6f8f7b"],
    }
    assert volume_specification["encoding"]["tooltip"][2]["field"] == "volume_signal"
    volume_data_name = volume_specification["data"]["name"]
    assert [row["volume_signal"] for row in specification["datasets"][volume_data_name]] == [
        "Neutral",
        "Buy",
        "Sell",
        "Neutral",
    ]


def test_stock_detail_chart_includes_both_moving_average_series() -> None:
    index = pd.date_range("2026-01-01", periods=4, freq="B")
    frame = pd.DataFrame(
        {
            "close": [100, 105, 101, 101],
            "sma50": [99, 100, 101, 102],
            "sma150": [95, 96, 97, 98],
            "volume": [1_000_000, 1_100_000, 900_000, 800_000],
        },
        index=index,
    )

    specification = build_sector_chart(frame).to_dict()
    price_data = specification["datasets"][specification["vconcat"][0]["data"]["name"]]

    assert {row["series"] for row in price_data} == {"close", "sma50", "sma150"}


def test_stock_detail_can_render_more_than_thumbnail_history_limit() -> None:
    index = pd.date_range("2025-01-01", periods=300, freq="B")
    frame = pd.DataFrame(
        {
            "close": range(100, 400),
            "sma50": range(95, 395),
            "sma150": range(50, 350),
            "volume": range(1_000_000, 1_000_300),
        },
        index=index,
    )

    limited = build_sector_chart(frame).to_dict()
    full = build_sector_chart(frame, max_rows=None).to_dict()

    limited_volume = limited["datasets"][limited["vconcat"][1]["data"]["name"]]
    full_volume = full["datasets"][full["vconcat"][1]["data"]["name"]]
    assert len(limited_volume) == 260
    assert len(full_volume) == 300


def test_stock_detail_chart_shades_interval_and_draws_observed_corridor_bounds() -> None:
    index = pd.date_range("2026-10-20", periods=5, freq="B")
    frame = pd.DataFrame(
        {
            "close": [100, 101, 102, 101, 103],
            "sma50": [99, 99.5, 100, 100.5, 101],
            "sma150": [95, 95, 95, 95, 95],
            "volume": [1_000, 1_100, 900, 1_200, 1_000],
        },
        index=index,
    )
    interval = _interval(index[0].date() - timedelta(days=5), index[-1].date())

    specification = build_sector_chart(
        frame,
        max_rows=None,
        consolidation_interval=interval,
    ).to_dict()

    price = specification["vconcat"][0]
    rectangle = next(layer for layer in price["layer"] if layer["mark"]["type"] == "rect")
    rectangle_data = specification["datasets"][rectangle["data"]["name"]][0]
    assert rectangle_data["lower"] == 95.0
    assert rectangle_data["upper"] == 105.0
    assert rectangle_data["plot_start"] == pd.Timestamp(index[0]).isoformat()
    assert rectangle_data["plot_end"] == pd.Timestamp(index[-1]).isoformat()
    assert any(layer["mark"]["type"] == "rule" for layer in price["layer"])


def test_stock_price_chart_draws_red_and_green_candles_and_volume() -> None:
    index = pd.date_range("2026-01-01", periods=4, freq="B")
    frame = pd.DataFrame(
        {
            "open": [100, 104, 103, 101],
            "high": [106, 108, 104, 102],
            "low": [99, 103, 100, 99],
            "close": [105, 103, 101, 101],
            "sma50": [99, 100, 101, 102],
            "sma150": [95, 96, 97, 98],
            "volume": [1_000_000, 1_100_000, 900_000, 800_000],
        },
        index=index,
    )

    specification = build_stock_price_chart(frame).to_dict()
    price = specification["vconcat"][0]
    volume = specification["vconcat"][1]

    assert any(layer["mark"]["type"] == "bar" for layer in price["layer"])
    assert any(layer["mark"]["type"] == "rule" for layer in price["layer"])
    assert volume["encoding"]["color"]["scale"] == {
        "domain": ["Up", "Down"],
        "range": ["#16a34a", "#dc2626"],
    }
    volume_rows = specification["datasets"][volume["data"]["name"]]
    assert [row["direction"] for row in volume_rows] == ["Up", "Down", "Down", "Up"]
    assert "Buy" not in {row["direction"] for row in volume_rows}


def test_stock_price_chart_uses_complete_sorted_date_domain() -> None:
    index = pd.to_datetime(["2026-01-03", "2026-01-01", "2026-01-02"])
    frame = pd.DataFrame(
        {"close": [103.0, 101.0, 102.0], "volume": [30, 10, 20]}, index=index
    )

    specification = build_stock_price_chart(frame).to_dict()
    price = specification["vconcat"][0]
    volume = specification["vconcat"][1]
    assert price["layer"][0]["encoding"]["x"]["scale"]["domain"] == [
        "2026-01-01T00:00:00",
        "2026-01-03T00:00:00",
    ]
    assert volume["encoding"]["x"]["scale"]["domain"] == [
        "2026-01-01T00:00:00",
        "2026-01-03T00:00:00",
    ]


def test_stock_price_chart_colors_missing_open_volume_without_inventing_candle() -> None:
    index = pd.date_range("2026-01-01", periods=4, freq="B")
    frame = pd.DataFrame(
        {
            "open": [float("nan"), 104.0, float("nan"), float("nan")],
            "high": [float("nan"), 108.0, float("nan"), float("nan")],
            "low": [float("nan"), 103.0, float("nan"), float("nan")],
            "close": [100.0, 103.0, 103.0, 101.0],
            "volume": [10, 11, 12, 13],
        },
        index=index,
    )

    specification = build_stock_price_chart(frame).to_dict()
    price = specification["vconcat"][0]
    assert any(layer["mark"]["type"] == "bar" for layer in price["layer"])
    datasets = list(specification["datasets"].values())
    candle_rows = [row for rows in datasets if len(rows) == 1 for row in rows]
    assert [(row["open"], row["close"]) for row in candle_rows] == [(104.0, 103.0)]
    volume_rows = next(rows for rows in datasets if len(rows) == 4)
    assert [row["direction"] for row in volume_rows] == ["Up", "Down", "Up", "Down"]
    missing_open_rows = [row for row in volume_rows if row["open"] != 104.0]
    assert len(missing_open_rows) == 3
    assert all(row["open"] is None for row in missing_open_rows)
    assert all(row["open"] != row["close"] for row in missing_open_rows)


def test_stock_price_chart_does_not_invent_candles_without_ohlc() -> None:
    index = pd.date_range("2026-01-01", periods=3, freq="B")
    frame = pd.DataFrame(
        {
            "close": [100, 101, 99],
            "sma50": [100, 100, 100],
            "volume": [10, 11, 12],
        },
        index=index,
    )

    specification = build_stock_price_chart(frame).to_dict()
    price = specification["vconcat"][0]
    marks = [layer["mark"]["type"] for layer in price["layer"]]

    assert "line" in marks
    assert "bar" not in marks
    assert "open" not in specification["datasets"][specification["vconcat"][1]["data"]["name"]][0]


def _autosize_contains_padding(specification: dict[str, object]) -> list[dict[str, object]]:
    found: list[dict[str, object]] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            autosize = node.get("autosize")
            if isinstance(autosize, dict) and autosize.get("contains") == "padding":
                found.append(autosize)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(specification)
    return found


def _legends(specification: dict[str, object]) -> list[dict[str, object]]:
    found: list[dict[str, object]] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            legend = node.get("legend")
            if isinstance(legend, dict) and "orient" in legend:
                found.append(legend)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(specification)
    return found


def test_stock_price_chart_fits_container_and_keeps_legends_below_panes() -> None:
    index = pd.date_range("2026-01-01", periods=3, freq="B")
    frame = pd.DataFrame(
        {
            "open": [100.0, 101.0, 99.0],
            "high": [102.0, 103.0, 100.0],
            "low": [99.0, 100.0, 98.0],
            "close": [101.0, 100.0, 99.0],
            "sma50": [100.0, 100.0, 100.0],
            "sma150": [95.0, 95.0, 95.0],
            "volume": [10, 11, 12],
        },
        index=index,
    )

    specification = build_stock_price_chart(frame).to_dict()
    legends = _legends(specification)

    # Altair's VConcatChart rejects a top-level width parameter. Container width on
    # each pane is the spec that keeps the chart inside its parent.
    assert specification["vconcat"][0]["width"] == "container"
    assert specification["vconcat"][1]["width"] == "container"
    assert all(not isinstance(pane.get("width"), (int, float)) for pane in specification["vconcat"])
    assert specification["vconcat"][0]["height"] == 190
    assert specification["vconcat"][1]["height"] == 70
    padding = _autosize_contains_padding(specification)
    assert padding
    assert specification.get("autosize", {}).get("contains") == "padding" or all(
        pane.get("autosize", {}).get("contains") == "padding" for pane in specification["vconcat"]
    )
    assert legends
    assert all(
        legend["orient"] == "bottom" and legend["direction"] == "horizontal" for legend in legends
    )

    close_only = frame.drop(columns=["open", "high", "low"])
    close_only_spec = build_stock_price_chart(close_only).to_dict()
    close_marks = [layer["mark"]["type"] for layer in close_only_spec["vconcat"][0]["layer"]]
    assert "line" in close_marks
    assert "bar" not in close_marks
    volume_name = close_only_spec["vconcat"][1]["data"]["name"]
    assert "open" not in close_only_spec["datasets"][volume_name][0]

    sector = build_sector_chart(frame.loc[:, ["close", "sma50", "sma150", "volume"]]).to_dict()
    sector_volume = sector["vconcat"][1]
    assert sector_volume["encoding"]["color"]["scale"]["domain"] == ["Buy", "Sell", "Neutral"]
    assert not _autosize_contains_padding(sector)


def test_stock_price_chart_does_not_label_consolidation_on_the_price_pane() -> None:
    index = pd.date_range("2026-01-01", periods=5, freq="B")
    frame = pd.DataFrame(
        {
            "open": [100.0, 101.0, 99.0, 100.0, 102.0],
            "high": [103.0, 104.0, 101.0, 103.0, 104.0],
            "low": [98.0, 99.0, 97.0, 98.0, 100.0],
            "close": [101.0, 100.0, 99.0, 102.0, 103.0],
            "volume": [10, 11, 12, 13, 14],
        },
        index=index,
    )
    specification = build_stock_price_chart(
        frame,
        consolidation_interval=_interval(index[1].date(), index[3].date()),
    ).to_dict()
    price = specification["vconcat"][0]
    marks = [layer["mark"]["type"] for layer in price["layer"]]
    assert "rect" in marks
    assert "rule" in marks

    forbidden = ("consolidation", "forecast", "breakout")
    text_payloads: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            if node.get("type") == "text" or "text" in node:
                text_payloads.append(str(node.get("text", node)))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(specification)
    assert not any(word in payload.lower() for payload in text_payloads for word in forbidden)
    assert _autosize_contains_padding(specification)
