from datetime import UTC, date, datetime, timedelta
from math import ceil
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from market_data.domain.peer_scores import BlockPeerScore, PeerScorecard
from market_data.domain.stock_chart import stock_detail_history_lookback_days
from market_leadership.application.load_stock_history import StockHistoryBatch, StockHistorySeries
from market_leadership.application.score_industry import (
    PEER_OBSERVATION_BASIS,
    PEER_SCORE_RULES_REVISION,
    IndustryScoreResult,
    PeerComparisonContext,
    StockScoreEvidence,
)
from market_leadership.bootstrap import build_request_provider
from tests.company_evidence_helpers import (
    financial_assessment,
    price_assessment,
    verified_association,
)
from tests.fixtures.catalogs.ui import (
    DailyProvider,
    configure_pagination_ui,
    configure_ui,
    detail_release,
    edit_csv,
    publish_entry,
)
from tests.support.technical_assessment_fixtures import daily_history

_PREFIX = "market_leadership.progressive_discovery."
_MA_WARMUP_DAYS = ceil(150 * 365.25 / 252)

APP = Path(__file__).parents[2] / "src/market_leadership/ui/workflows/discovery_page.py"


class TechnicalFilterProvider(DailyProvider):
    def fetch_daily_history(
        self, symbols, *, start, end, force=False, context=(), intent="acquire"
    ):
        from market_leadership.application.market_sessions import latest_completed_us_session

        self.calls.append(symbols)
        result = {}
        for symbol in symbols:
            history = daily_history(start=str(start), end=str(end), trend=0.1, amplitude=0)
            history.attrs["source_id"] = "yfinance"
            if symbol in {"PAGE020", "TEST_ETF"}:
                history.loc[pd.Timestamp(latest_completed_us_session(end)), "volume"] = 2_000.0
            result[symbol] = history
        return result


def test_stock_technical_filters_combine_before_pagination(monkeypatch, catalog_release):
    calls, verified = configure_pagination_ui(monkeypatch, catalog_release, 22, unfiltered=False)
    verified_windows: list[dict[str, object]] = []

    def verified_history(_provider, *, symbol, as_of, **kwargs):
        verified.append(symbol)
        verified_windows.append(kwargs)
        return StockHistoryBatch("yfinance", as_of, ())

    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        verified_history,
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *_args, **_kwargs: TechnicalFilterProvider(calls),
    )
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    assert not app.exception
    assert app.multiselect(_PREFIX + "stock_filters").value == ["Above 50 SMA"]
    assert not any(select.label == "Stocks per page" for select in app.selectbox)
    assert len([
        button for button in app.button if "filtered_stock_tape_select_" in (button.key or "")
    ]) == 21
    assert not verified
    app.multiselect(_PREFIX + "stock_filters").set_value(
        ["Above 50 SMA", "Volume spike", "50 SMA rising", "Breakout above 20-session high"]
    ).run(timeout=30)
    assert not app.exception
    assert [
        button.key for button in app.button
        if "filtered_stock_tape_select_" in (button.key or "")
    ] == [
        _PREFIX + "filtered_stock_tape_select_page-stock-020"
    ]
    assert not verified
    app.button(_PREFIX + "filtered_stock_tape_select_page-stock-020").click().run(timeout=30)
    assert not app.exception
    assert app.session_state[_PREFIX + "stock"] == "page-stock-020"
    assert verified == ["PAGE020"]
    as_of = app.date_input(_PREFIX + "as_of").value
    expected_lookback = max(120, (as_of - _preview_start(as_of, "3m")).days +
                            ceil(50 * 365.25 / 252) + 14)
    assert verified_windows[0]["end"] == as_of - timedelta(days=expected_lookback + 1)
    app.button(_PREFIX + "breadcrumb_industry").click().run(timeout=30)
    assert app.multiselect(_PREFIX + "stock_filters").value == [
        "Above 50 SMA", "Volume spike", "50 SMA rising", "Breakout above 20-session high"
    ]
    app.multiselect(_PREFIX + "stock_filters").set_value([]).run(timeout=30)
    assert not app.exception
    assert any(button.key == _PREFIX + "stock_tape_select_page-stock-000" for button in app.button)
    app.button(_PREFIX + "breadcrumb_sector").click().run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    assert app.multiselect(_PREFIX + "stock_filters").value == []


def test_industry_technical_filters_use_representation(monkeypatch, catalog_release):
    calls = configure_ui(monkeypatch, catalog_release, unfiltered=False)
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *_args, **_kwargs: TechnicalFilterProvider(calls),
    )
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    assert not app.exception
    assert app.multiselect(_PREFIX + "industry_filters").value == [
        "Above 50 SMA", "Volume spike"
    ]
    industry_buttons = [
        button.key for button in app.button if "industry_tape_select_" in str(button.key)
    ]
    assert industry_buttons == [_PREFIX + "industry_tape_select_test-cloud"]
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    app.button(_PREFIX + "breadcrumb_sector").click().run(timeout=30)
    assert not app.exception
    assert app.multiselect(_PREFIX + "industry_filters").value == [
        "Above 50 SMA", "Volume spike"
    ]
    app.multiselect(_PREFIX + "industry_filters").set_value([]).run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    app.button(_PREFIX + "breadcrumb_sector").click().run(timeout=30)
    assert app.multiselect(_PREFIX + "industry_filters").value == []


def test_stock_filters_exclude_unavailable_data(monkeypatch, catalog_release):
    configure_pagination_ui(monkeypatch, catalog_release, 3)
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    app.multiselect(_PREFIX + "stock_filters").set_value(["Volume spike"]).run(timeout=30)
    assert not app.exception
    assert any("No stocks match" in item.value for item in app.info)
    assert not any("stock_tape_select_" in str(button.key) for button in app.button)


def test_filtered_thumbnails_follow_period_and_fetch_in_batches(monkeypatch, catalog_release):
    calls, verified = configure_pagination_ui(monkeypatch, catalog_release, 3, unfiltered=False)

    class RangeProvider(TechnicalFilterProvider):
        def __init__(self):
            super().__init__(calls)
            self.ranges: list[tuple[tuple[str, ...], date, date]] = []

        def fetch_daily_history(self, symbols, *, start, end, **kwargs):
            self.ranges.append((symbols, start, end))
            return super().fetch_daily_history(symbols, start=start, end=end, **kwargs)

    provider = RangeProvider()
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider", lambda *_args, **_kwargs: provider
    )
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)

    app.segmented_control(_PREFIX + "thumbnail_period").set_value("1w").run(timeout=30)
    app.segmented_control(_PREFIX + "thumbnail_period").set_value("1y").run(timeout=30)
    assert not app.exception
    assert any(
        len(symbols) == 2 and (end - start).days > 365
        for symbols, start, end in provider.ranges
    )
    assert not verified


def test_filtered_large_industry_scans_all_members_without_chart_or_score_requests(
    monkeypatch, catalog_release
):
    calls, verified = configure_pagination_ui(monkeypatch, catalog_release, 121, unfiltered=False)
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *_args, **_kwargs: TechnicalFilterProvider(calls),
    )
    score_calls: list[object] = []
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        lambda *_args, **_kwargs: score_calls.append(True),
    )
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    calls.clear()
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=60)
    assert not app.exception
    assert len([
        button for button in app.button if "filtered_stock_tape_select_" in (button.key or "")
    ]) == 120
    member_calls = [call for call in calls if any(symbol.startswith("PAGE") for symbol in call)]
    assert list(map(len, member_calls)) == [25, 25, 25, 25, 20]
    assert not verified
    assert not score_calls
    calls.clear()
    app.run(timeout=60)
    assert not app.exception
    assert not any(any(symbol.startswith("PAGE") for symbol in call) for call in calls)
    assert not verified
    assert not score_calls


def test_filtered_scan_reports_failed_batch_and_continues(monkeypatch, catalog_release):
    calls, _ = configure_pagination_ui(monkeypatch, catalog_release, 121, unfiltered=False)

    class PartialFilterProvider(TechnicalFilterProvider):
        def fetch_daily_history(self, symbols, *, start, end, **kwargs):
            if "PAGE025" in symbols:
                raise OSError("controlled batch failure")
            return super().fetch_daily_history(symbols, start=start, end=end, **kwargs)

    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *_args, **_kwargs: PartialFilterProvider(calls),
    )
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=60)
    assert not app.exception
    assert len([
        button for button in app.button if "filtered_stock_tape_select_" in (button.key or "")
    ]) == 95


def test_member_chart_requests_follow_visible_page(monkeypatch, catalog_release):
    from market_leadership.ui.components.loading_placeholders import stock_loading_rows

    calls, verified = configure_pagination_ui(monkeypatch, catalog_release, 22)
    loading_ids: list[tuple[str, ...]] = []

    def record_loading(members, *, as_of):
        loading_ids.append(tuple(member.instrument_id for member in members))
        return stock_loading_rows(members, as_of=as_of)

    monkeypatch.setattr(
        "market_leadership.ui.components.loading_placeholders.stock_loading_rows", record_loading
    )
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    calls.clear()
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    assert not app.exception
    expected = tuple(f"PAGE{i:03d}" for i in range(20))
    assert loading_ids[-1] == tuple(f"page-stock-{i:03d}" for i in range(20))
    member_calls = [call for call in calls if any(symbol.startswith("PAGE") for symbol in call)]
    assert member_calls == [expected]
    assert verified == list(expected)
    calls.clear()
    verified.clear()
    app.button(_PREFIX + "page_next").click().run(timeout=30)
    assert not app.exception
    assert [call for call in calls if any(symbol.startswith("PAGE") for symbol in call)] == [
        ("PAGE020",)
    ]
    assert verified == ["PAGE020"]
    assert loading_ids[-1] == ("page-stock-020", "page-stock-021")
    calls.clear()
    verified.clear()
    app.button(_PREFIX + "page_previous").click().run(timeout=30)
    assert not [call for call in calls if any(symbol.startswith("PAGE") for symbol in call)]
    assert not verified
    next(button for button in app.button if button.label == "Refresh data").click().run(timeout=30)
    assert not app.exception
    assert [call for call in calls if any(symbol.startswith("PAGE") for symbol in call)] == [
        expected
    ]
    assert verified == list(expected)
    calls.clear()
    verified.clear()
    app.selectbox(_PREFIX + "page_size").select("50").run(timeout=30)
    assert not [call for call in calls if any(symbol.startswith("PAGE") for symbol in call)]
    assert not verified


def test_member_page_failure_is_visible_and_retryable(monkeypatch, catalog_release):
    calls, _verified = configure_pagination_ui(monkeypatch, catalog_release, 22)
    failed = False

    class FailOnceProvider(DailyProvider):
        def fetch_daily_history(
            self, symbols, *, start, end, force=False, context=(), intent="acquire"
        ):
            nonlocal failed
            if len(symbols) > 1 and symbols[0].startswith("PAGE") and not failed:
                failed = True
                raise ValueError("controlled member failure")
            return super().fetch_daily_history(
                symbols, start=start, end=end, force=force, context=context, intent=intent
            )

    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *_args, **_kwargs: FailOnceProvider(calls),
    )
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    assert any("controlled member failure" in error.value for error in app.error)
    app.run(timeout=30)
    assert not app.exception
    assert not any("controlled member failure" in error.value for error in app.error)
    assert any(call == tuple(f"PAGE{i:03d}" for i in range(20)) for call in calls)


@pytest.mark.parametrize("industry", [False, True])
def test_discovery_uses_one_yfinance_path_and_discloses_dates(
    monkeypatch, catalog_release, industry
):
    calls = configure_ui(monkeypatch, catalog_release)
    app = AppTest.from_file(APP).run(timeout=20)
    if industry:
        app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=20)
    assert not app.exception
    text = " ".join(str(item.value) for item in (*app.caption, *app.markdown))
    assert "SOURCE YFINANCE" in text
    assert "REQUESTED" in text and "OBSERVED" in text and "ADJUSTED DAILY BARS" in text
    elements = list(app)
    source_index = next(
        index for index, item in enumerate(elements)
        if item.type == "caption" and item.value.startswith("SOURCE YFINANCE")
    )
    tape_index = next(
        index for index, item in enumerate(elements)
        if item.type == "button"
        and item.key == _PREFIX + (
            "industry_tape_select_test-cloud" if industry else "sector_tape_select_test-sector"
        )
    )
    assert source_index > tape_index
    assert not any(widget.label in {"Discovery mode", "Data provider"} for widget in app.selectbox)
    assert not any(widget.label == "Search retained stock identities" for widget in app.text_input)
    expected_calls = [("TEST_ETF",)]
    if industry:
        expected_calls.append(("TEST_ETF", "TEST_INVENTORY"))
    assert calls == expected_calls
    app.run(timeout=20)
    assert calls == [*expected_calls, expected_calls[-1]]


def test_unchanged_discovery_rerun_reuses_production_price_cache(
    monkeypatch, catalog_release
):
    calls = configure_ui(monkeypatch, catalog_release)

    class BoundedDailyProvider(DailyProvider):
        def fetch_daily_history(
            self, symbols, *, start, end, force=False, context=(), intent="acquire"
        ):
            histories = super().fetch_daily_history(
                symbols, start=start, end=end, force=force, context=context, intent=intent
            )
            return {
                symbol: frame.loc[frame.index.date >= start]
                for symbol, frame in histories.items()
            }

    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider", build_request_provider
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap._build_provider_adapter",
        lambda *_args, **_kwargs: BoundedDailyProvider(calls),
    )
    app = AppTest.from_file(APP).run(timeout=20)
    app.date_input[0].set_value(date(2026, 12, 11)).run(timeout=20)
    assert not app.exception
    before = list(calls)
    assert before

    app.run(timeout=20)

    assert not app.exception
    assert calls == before


def test_missing_price_approval_still_loads_discovery_data(
    monkeypatch, catalog_release, tmp_path
):
    calls = configure_ui(monkeypatch, catalog_release)
    monkeypatch.setenv("COMPANY_EVIDENCE_ROOT", str(tmp_path / "empty-evidence"))

    app = AppTest.from_file(APP).run(timeout=20)

    assert not app.exception
    assert not app.error
    assert calls == [("TEST_ETF",)]
    assert not any("Loading ETF" in item.value for item in app.caption)


def test_missing_observed_date_is_disclosed_after_the_list(monkeypatch, catalog_release):
    configure_ui(monkeypatch, catalog_release)

    class EmptyProvider:
        def fetch_daily_history(self, symbols, *, start, end, force=False, context=()):
            return {
                symbol: pd.DataFrame(
                    {"close": pd.Series(dtype=float), "volume": pd.Series(dtype=float)},
                    index=pd.DatetimeIndex([]),
                )
                for symbol in symbols
            }

    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *args, **kwargs: EmptyProvider(),
    )
    app = AppTest.from_file(APP).run(timeout=20)

    assert not app.exception
    assert any("stale or insufficient" in item.value for item in app.warning)
    elements = list(app)
    source_index = next(
        index for index, item in enumerate(elements)
        if item.type == "caption" and item.value.startswith("SOURCE YFINANCE")
    )
    tape_index = next(
        index for index, item in enumerate(elements)
        if item.type == "button" and item.key == _PREFIX + "sector_tape_select_test-sector"
    )
    assert "OBSERVED UNAVAILABLE" in elements[source_index].value
    assert source_index > tape_index


def test_etf_loading_rows_exist_before_fetch_and_clear_on_failure(monkeypatch, catalog_release):
    configure_ui(monkeypatch, catalog_release)
    original_table = st.table
    loading_frames = []

    def record_table(frame, **kwargs):
        loading_frames.append(frame.copy())
        return original_table(frame, **kwargs)

    class FailingProvider:
        def fetch_daily_history(self, symbols, *, start, end, force=False, context=()):
            assert symbols == ("TEST_ETF",)
            assert loading_frames[-1]["Chart"].tolist() == ["Loading..."]
            raise ValueError("controlled failure")

    monkeypatch.setattr(st, "table", record_table)
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *args, **kwargs: FailingProvider(),
    )

    app = AppTest.from_file(APP).run(timeout=20)
    assert len(app.exception) == 1
    assert "controlled failure" in app.exception[0].message
    assert any("could not be loaded" in item.value for item in app.error)
    assert not any("Loading ETF" in item.value for item in app.caption)


def test_stock_loading_rows_exist_before_member_fetch(monkeypatch, catalog_release):
    configure_ui(monkeypatch, catalog_release)
    original_table = st.table
    loading_frames = []

    def record_table(frame, **kwargs):
        loading_frames.append(frame.copy())
        return original_table(frame, **kwargs)

    def load_members(_cache, symbols, as_of, **_kwargs):
        frame = loading_frames[-1]
        assert frame["Ticker"].tolist() == ["TEST_STOCK_1", "Unresolved"]
        assert frame["Chart"].tolist() == ["Loading...", "Not requested"]
        return _listing_batch(symbols[0], as_of, as_of - timedelta(days=30))

    def unavailable_score(*_args, **_kwargs):
        raise ValueError("controlled score failure")

    def load_verified(_provider, **kwargs):
        return _listing_batch(kwargs["symbol"], kwargs["as_of"], kwargs["start"])

    monkeypatch.setattr(st, "table", record_table)
    monkeypatch.setattr("market_leadership.ui.cache.load_member_history", load_members)
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list", unavailable_score
    )
    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_verified,
    )
    app = AppTest.from_file(APP).run(timeout=20)
    app.button(_PREFIX + "sector_tape_select_test-sector").click().run(timeout=20)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=20)

    assert not app.exception
    assert not any("Loading stock charts" in item.value for item in app.caption)
    assert any("TEST\\_STOCK\\_1" in item.label for item in app.button)


def test_entity_tooltip_exposes_dates_without_changing_state_or_requests(
    monkeypatch, catalog_release
):
    calls = configure_ui(monkeypatch, catalog_release)
    app = AppTest.from_file(APP).run(timeout=20)
    before = list(calls)
    text = app.button(_PREFIX + "sector_tape_select_test-sector").help
    assert "SOURCE YFINANCE" in text and "REQUESTED" in text and "OBSERVED" in text
    assert calls == before
    period = app.segmented_control("market_leadership.progressive_discovery.thumbnail_period")
    assert period.value == "3m"


def _row_history_start(as_of: date, preview_start: date) -> date:
    del as_of
    return preview_start - timedelta(days=_MA_WARMUP_DAYS)


def _detail_history_start(as_of: date, visible_range: str) -> date:
    return as_of - timedelta(days=stock_detail_history_lookback_days(as_of, visible_range))


def _preview_start(as_of: date, period: str) -> date:
    offsets = {
        "1w": pd.DateOffset(weeks=1),
        "1m": pd.DateOffset(months=1),
        "3m": pd.DateOffset(months=3),
        "6m": pd.DateOffset(months=6),
        "1y": pd.DateOffset(years=1),
    }
    return (pd.Timestamp(as_of) - offsets[period]).date()


def _scorecard(instrument_id: str, value: float) -> PeerScorecard:
    block = BlockPeerScore("quality", value, "available", ())
    return PeerScorecard(instrument_id, block, block, block)


def _listing_batch(symbol: str, as_of: date, start: date) -> StockHistoryBatch:
    index = pd.bdate_range(start, as_of)
    if len(index) == 0:
        index = pd.bdate_range(end=as_of, periods=3)
    history = pd.DataFrame(
        {
            "close": [10.0 + index_ for index_ in range(len(index))],
            "volume": [100.0] * len(index),
        },
        index=index,
    )
    return StockHistoryBatch(
        "yfinance",
        as_of,
        (
            StockHistorySeries(
                symbol,
                history,
                as_of,
                "available",
                price_state="available",
                volume_state="available",
            ),
        ),
    )


def _visible_values(app: AppTest) -> list[str]:
    values: list[str] = []
    for collection in (app.markdown, app.caption, app.text, app.info, app.error, app.warning):
        values.extend(str(item.value) for item in collection)
    return values


def _open_cloud_list(app: AppTest) -> AppTest:
    app.button(_PREFIX + "sector_tape_select_test-technology").click().run(timeout=30)
    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    return app


def test_contained_list_scores_once_and_reuses_listing_history(monkeypatch, catalog_release):
    history_calls: list[dict[str, object]] = []
    score_calls: list[dict[str, object]] = []
    continuity_calls: list[object] = []
    per_row_score_calls: list[object] = []

    def load_history(_provider, **kwargs):
        history_calls.append(kwargs)
        return _listing_batch(str(kwargs["symbol"]), kwargs["as_of"], kwargs["start"])

    def score_contained_list(snapshot, **kwargs):
        score_calls.append({"snapshot": snapshot, **kwargs})
        as_of = kwargs["as_of"]
        scope = kwargs["scope"]
        industry_id = kwargs["industry_id"]
        fingerprint = snapshot.cohort_fingerprint(scope, industry_id, as_of)
        ids = ("instrument-aaa", "instrument-bbb")
        listings = (
            ("instrument-aaa", "test-listing-1"),
            ("instrument-bbb", "test-listing-2"),
        )
        context = PeerComparisonContext(
            scope=scope,
            comparison_level="industry",
            comparison_node_id=industry_id,
            comparison_name="Cloud software",
            membership_as_of=as_of,
            analysis_cutoff=as_of,
            eligible_instrument_ids=ids,
            eligible_listing_ids=listings,
            cohort_fingerprint=fingerprint,
            rules_revision=PEER_SCORE_RULES_REVISION,
            observation_basis=PEER_OBSERVATION_BASIS,
        )
        stocks = tuple(
            StockScoreEvidence(
                instrument_id,
                _scorecard(instrument_id, 80.0 if instrument_id.endswith("aaa") else 40.0),
                "available",
                market_cap=50_000_000_000 if instrument_id.endswith("aaa") else 2_000_000_000,
            )
            for instrument_id in ids
        )
        return IndustryScoreResult(as_of, ids, stocks, fingerprint, context)

    configure_ui(monkeypatch, detail_release(catalog_release))
    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_history,
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        score_contained_list,
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.load_selected_stock_history",
        lambda *_args, **_kwargs: continuity_calls.append(_args) or (_ for _ in ()).throw(
            AssertionError("chart history must not use the continuity loader")
        ),
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_selected_stock",
        lambda *_args, **_kwargs: per_row_score_calls.append(_args) or (_ for _ in ()).throw(
            AssertionError("contained list must not score one row at a time")
        ),
    )

    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception
    assert score_calls == []
    assert history_calls == []
    assert not any(item.value == "Total Score" for item in app.caption)

    app.button(_PREFIX + "sector_tape_select_test-technology").click().run(timeout=30)
    assert not app.exception
    assert score_calls == []
    assert history_calls == []
    assert not any(item.value == "Total Score" for item in app.caption)

    app.button(_PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    assert not app.exception
    as_of = app.date_input(_PREFIX + "as_of").value
    assert len(score_calls) == 1
    assert score_calls[0]["industry_id"] == "test-cloud"
    assert score_calls[0]["as_of"] == as_of
    assert score_calls[0]["instrument_id"] in {"instrument-aaa", "instrument-bbb"}
    assert per_row_score_calls == []
    assert continuity_calls == []
    row_start = _row_history_start(as_of, _preview_start(as_of, "3m"))
    assert {call["symbol"] for call in history_calls} == {"AAA", "BBB"}
    assert {call["listing_id"] for call in history_calls} == {
        "test-listing-1",
        "test-listing-2",
    }
    assert {call["instrument_id"] for call in history_calls} == {
        "instrument-aaa",
        "instrument-bbb",
    }
    assert all(call["start"] == row_start and call["end"] == as_of for call in history_calls)
    assert all(call["start"] > _detail_history_start(as_of, "24m") for call in history_calls)
    assert all("association" not in call for call in history_calls)
    visible = _visible_values(app)
    assert any(item.value == "Total Score" for item in app.caption)
    assert visible.count("80.0") >= 1
    assert visible.count("40.0") >= 1
    cap_labels = [
        item.proto.body
        for item in app.get("html")
        if 'class="tape-cap-label"' in item.proto.body
    ]
    assert any(">XL</" in label for label in cap_labels)
    assert any(">M</" in label for label in cap_labels)
    assert any("Peer comparison Industry: Cloud software" in item for item in visible)
    scores = app.session_state[_PREFIX + "scores"]
    assert isinstance(scores, dict) and len(scores) == 1
    cache_key = next(iter(scores))
    assert cache_key[3] == "industry"
    assert cache_key[4] == "test-cloud"
    assert cache_key[5] == score_calls[0]["snapshot"].cohort_fingerprint(
        score_calls[0]["scope"], "test-cloud", as_of
    )
    assert cache_key[6] == as_of
    assert cache_key[7] == PEER_SCORE_RULES_REVISION
    assert cache_key[8] == PEER_OBSERVATION_BASIS

    app.run(timeout=30)
    assert not app.exception
    assert len(score_calls) == 1
    assert len(history_calls) == 2

    list_calls = list(history_calls)
    app.button(_PREFIX + "stock_tape_select_instrument-aaa").click().run(timeout=30)
    assert not app.exception
    assert any(item.value == "Company score" for item in app.subheader)
    assert len(score_calls) == 1
    stored = app.session_state[_PREFIX + "scores"][cache_key]
    assert stored.stocks[0].scorecard is not None
    assert continuity_calls == []
    assert per_row_score_calls == []
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    assert any("dated issuer binding" in item.value for item in app.info)
    detail_start = _detail_history_start(as_of, "6m")
    aaa_calls = [call for call in history_calls if call["symbol"] == "AAA"]
    assert len(aaa_calls) == 2
    assert aaa_calls[1]["instrument_id"] == "instrument-aaa"
    assert aaa_calls[1]["listing_id"] == "test-listing-1"
    assert aaa_calls[1]["start"] == detail_start
    assert aaa_calls[1]["end"] == row_start - timedelta(days=1)
    assert len([call for call in history_calls if call["symbol"] == "BBB"]) == 1
    assert app.selectbox("market_leadership.stock_detail.chart_range").value == "6m"
    chart_range = app.selectbox("market_leadership.stock_detail.chart_range")
    assert [option for option in chart_range.options] == [
        "1m",
        "3m",
        "6m",
        "12m",
        "18m",
        "24m",
    ]

    app.selectbox("market_leadership.stock_detail.chart_range").select("1m").run(timeout=30)
    assert not app.exception
    assert history_calls == list_calls + [aaa_calls[1]]
    assert len(score_calls) == 1

    app.selectbox("market_leadership.stock_detail.chart_range").select("24m").run(timeout=30)
    assert not app.exception
    assert len(score_calls) == 1
    assert history_calls[-1]["symbol"] == "AAA"
    assert history_calls[-1]["start"] == _detail_history_start(as_of, "24m")
    assert history_calls[-1]["end"] == detail_start - timedelta(days=1)

    covered_count = len(history_calls)
    app.run(timeout=30)
    assert not app.exception
    assert len(history_calls) == covered_count
    assert len(score_calls) == 1

    stale_key = cache_key[:5] + ("other-cohort",) + cache_key[6:]
    app.session_state[_PREFIX + "scores"] = {stale_key: scores[cache_key]}
    app.run(timeout=30)
    assert not app.exception
    assert len(score_calls) == 1

    app.button("market_leadership.stock_detail.back").click().run(timeout=30)
    assert not app.exception
    assert len(score_calls) == 2
    assert score_calls[1]["industry_id"] == "test-cloud"
    visible = _visible_values(app)
    assert any(item.value == "Total Score" for item in app.caption)
    assert "Company score" not in visible
    assert visible.count("80.0") >= 1
    assert visible.count("40.0") >= 1


def test_contained_list_uses_one_explicit_non_score_state(monkeypatch, catalog_release):
    history_calls: list[dict[str, object]] = []

    def load_history(_provider, **kwargs):
        history_calls.append(kwargs)
        return _listing_batch(str(kwargs["symbol"]), kwargs["as_of"], kwargs["start"])

    def score_contained_list(_snapshot, **kwargs):
        return IndustryScoreResult(kwargs["as_of"], (), ())

    configure_ui(monkeypatch, detail_release(catalog_release))
    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_history,
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        score_contained_list,
    )
    app = _open_cloud_list(AppTest.from_file(APP).run(timeout=30))
    assert not app.exception
    values = [item.value for item in app.markdown]
    assert values.count("Unavailable") >= 2
    assert "Fundamental pillars" not in values
    assert "Not loaded" not in values
    assert "80.0" not in values
    assert history_calls
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")


def test_discovery_score_failure_keeps_automatically_loaded_chart_visible(
    monkeypatch, catalog_release
):
    def load_history(_provider, **kwargs):
        return _listing_batch(str(kwargs["symbol"]), kwargs["as_of"], kwargs["start"])

    configure_ui(monkeypatch, detail_release(catalog_release))
    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_history,
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            RuntimeError("controlled peer acquisition failure")
        ),
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.load_selected_stock_history",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("continuity-gated history must not replace a listing chart")
        ),
    )
    app = _open_cloud_list(AppTest.from_file(APP).run(timeout=30))
    assert not app.exception
    assert [item.value for item in app.markdown].count("Error") >= 2
    assert any("controlled peer acquisition failure" in item.value for item in app.caption)
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")

    app.button(_PREFIX + "stock_tape_select_instrument-aaa").click().run(timeout=30)
    assert not app.exception
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    assert any(item.value == "Company score" for item in app.subheader)
    assert not any(item.value == "Error" for item in app.metric)
    rendered = "\n".join(item.value for item in (*app.markdown, *app.caption))
    assert "Company score 0" not in rendered


def test_detail_profile_failure_does_not_hide_listing_chart(monkeypatch, catalog_release):
    evidence_calls: list[object] = []

    def load_history(_provider, **kwargs):
        return _listing_batch(str(kwargs["symbol"]), kwargs["as_of"], kwargs["start"])

    def score_contained_list(snapshot, **kwargs):
        as_of = kwargs["as_of"]
        scope = kwargs["scope"]
        ids = ("instrument-aaa", "instrument-bbb")
        fingerprint = snapshot.cohort_fingerprint(scope, "test-technology", as_of)
        context = PeerComparisonContext(
            scope=scope,
            comparison_level="sector",
            comparison_node_id="test-technology",
            comparison_name="Technology",
            membership_as_of=as_of,
            analysis_cutoff=as_of,
            eligible_instrument_ids=ids,
            eligible_listing_ids=(
                ("instrument-aaa", "test-listing-1"),
                ("instrument-bbb", "test-listing-2"),
            ),
            cohort_fingerprint=fingerprint,
            rules_revision=PEER_SCORE_RULES_REVISION,
            observation_basis=PEER_OBSERVATION_BASIS,
        )
        stocks = tuple(
            StockScoreEvidence(instrument_id, _scorecard(instrument_id, 55.0), "available")
            for instrument_id in ids
        )
        return IndustryScoreResult(as_of, ids, stocks, fingerprint, context)

    association = verified_association(
        instrument_id="instrument-aaa",
        listing_id="test-listing-1",
        provider_symbol="AAA",
        exchange="TESTEX",
    )

    def find_association(_self, **kwargs):
        if kwargs.get("instrument_id") == "instrument-aaa":
            return association
        return None

    def load_evidence(request, _snapshot):
        evidence_calls.append(request)
        raise RuntimeError("controlled profile failure")

    configure_ui(monkeypatch, detail_release(catalog_release))
    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_history,
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        score_contained_list,
    )
    monkeypatch.setattr(
        "market_data.company_evidence.CompanyEvidenceFiles.find_active_association",
        find_association,
    )
    monkeypatch.setattr(
        "market_data.company_evidence.CompanyEvidenceFiles.list_source_assessments",
        lambda _self: (financial_assessment(), price_assessment()),
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.load_selected_company_evidence",
        load_evidence,
    )
    app = _open_cloud_list(AppTest.from_file(APP).run(timeout=30))
    app.button(_PREFIX + "stock_tape_select_instrument-aaa").click().run(timeout=30)

    assert not app.exception
    assert evidence_calls
    assert all(request.scope == "financial" for request in evidence_calls)
    assert not any(
        button.label == "Load financial evidence" and False for button in app.button
    )
    assert app.session_state[_PREFIX + "evidence_financial_generation"] >= 1
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    assert any("controlled profile failure" in item.value for item in app.error)
    assert any(item.value == "Company score" for item in app.subheader)
    assert any("Company score could not be read" in item.value for item in app.warning)
    assert not any("Score context" in item.value for item in app.caption)
    assert not any(item.value.startswith("Peer comparison") for item in app.caption)
    assert not any(
        "Sector fallback: Industry evidence was insufficient" in item.value for item in app.caption
    )
    assert any("research" in item.value.lower() for item in (*app.info, *app.caption))


def test_missing_purpose_benchmarks_are_explicit_and_never_defaulted(monkeypatch, catalog_release):
    calls = configure_ui(monkeypatch, catalog_release)
    edit_csv(catalog_release, "benchmarks", lambda rows: rows.clear())
    publish_entry(catalog_release)
    app = AppTest.from_file(APP).run(timeout=20)
    assert not app.exception
    messages = " ".join(item.value for item in (*app.error, *app.warning))
    assert "sp500_comparison" in messages and "market_sentiment" in messages
    assert all("SPY" not in symbols for symbols in calls)


def test_comparison_and_sentiment_use_independent_file_listings(monkeypatch, catalog_release):
    def listings(rows):
        original = dict(rows[0])
        for purpose in ("COMPARISON", "SENTIMENT"):
            rows.append(
                dict(
                    original,
                    ListingId=f"test-{purpose.lower()}",
                    InstrumentId=f"test-{purpose.lower()}-instrument",
                    Ticker=f"TEST_{purpose}",
                    ProviderSymbol=f"TEST_{purpose}",
                )
            )

    edit_csv(catalog_release, "etf_listings", listings)
    edit_csv(
        catalog_release,
        "benchmarks",
        lambda rows: [
            row.update(
                ListingId="test-comparison"
                if row["Purpose"] == "sp500_comparison"
                else "test-sentiment"
            )
            for row in rows
        ],
    )
    calls = configure_ui(monkeypatch, catalog_release)
    app = AppTest.from_file(APP).run(timeout=20)
    assert not app.exception
    assert set(calls[0]) == {"TEST_COMPARISON", "TEST_SENTIMENT", "TEST_ETF"}


@pytest.mark.parametrize("stale", [False, True])
def test_daily_controls_reuse_existing_requests_and_ignore_incomplete_future_prices(
    monkeypatch, catalog_release, stale
):
    from market_leadership.application import market_sessions
    from market_leadership.ui.workflows import discovery_page

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            current = datetime(2026, 10, 30, 19, tzinfo=UTC)
            return current.astimezone(tz) if tz is not None else current.replace(tzinfo=None)

    class EvidenceProvider(DailyProvider):
        def fetch_daily_history(self, symbols, *, start, end, force=False, context=()):
            frames = super().fetch_daily_history(symbols, start=start, end=end, force=force)
            for symbol, frame in frames.items():
                frame.loc[pd.Timestamp("2026-10-28"), "close"] = 100.0
                frame.loc[pd.Timestamp("2026-10-29"), "close"] = 102.0
                frame.loc[pd.Timestamp("2026-10-30"), "close"] = 10000.0
                if stale:
                    frame = frame.loc[frame.index.date <= date(2026, 10, 28)].copy()
                frame.loc[pd.Timestamp("2026-11-02")] = [10000.0, 1000]
                frames[symbol] = frame
            return frames

    calls = configure_ui(monkeypatch, catalog_release)
    monkeypatch.setattr(market_sessions, "datetime", FrozenDatetime)
    monkeypatch.setattr(discovery_page, "datetime", FrozenDatetime)
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *args, **kwargs: EvidenceProvider(calls),
    )
    prefix = "market_leadership.progressive_discovery."

    def render():
        from market_leadership.ui.workflows.discovery_page import render_discovery

        render_discovery()

    app = AppTest.from_function(render).run(timeout=20)
    assert not app.exception
    assert app.date_input[0].value == date(2026, 10, 30)
    assert calls == [("TEST_ETF",)]

    def cells():
        return [
            element.proto.body
            for element in app.get("html")
            if "font-variant-numeric: tabular-nums" in element.proto.body
        ]

    if stale:
        assert "Unavailable" in cells()[0]
        assert "1d:" in app.button(prefix + "sector_tape_select_test-sector").help
        assert "2026-10-29" in app.button(prefix + "sector_tape_select_test-sector").help
    else:
        assert "2.00%" in cells()[0]
    assert any("stale or insufficient" in item.value for item in app.warning)
    for level in ("sector", "industry"):
        original = cells()
        symbols = calls[-1]
        for period in ("1w", "1m", "3m", "6m", "1y"):
            count = len(calls)
            app.segmented_control(prefix + "thumbnail_period").set_value(period).run()
            assert not app.exception
            assert len(calls) == count + 1
            assert calls[-1] == symbols
            assert cells() == original
        count = len(calls)
        app.segmented_control(prefix + "performance_basis").set_value("vs S&P 500").run()
        assert not app.exception
        assert len(calls) == count + 1 and calls[-1] == symbols
        if level == "sector" and not stale:
            assert "0.00%" in cells()[0]
        app.segmented_control(prefix + "performance_basis").set_value("Absolute").run()
        assert cells() == original
        assert calls[-1] == symbols
        if level == "sector":
            app.button(prefix + "sector_tape_select_test-sector").click().run()
            assert not app.exception
            assert app.session_state[prefix + "sector"] == "test-sector"
            assert set(calls[-1]) == {"TEST_ETF", "TEST_INVENTORY"}
    app.button(prefix + "breadcrumb_sectors").click().run()
    assert not app.exception
    assert calls[-1] == ("TEST_ETF",)
    assert app.segmented_control(prefix + "thumbnail_period").value == "1y"
    assert app.segmented_control(prefix + "performance_basis").value == "Absolute"


def test_industry_ticker_box_shows_last_section_and_keeps_full_path(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    configure_ui(monkeypatch, catalog_release)
    app = AppTest.from_file(APP).run(timeout=20)
    assert not app.exception
    sector = app.button(_PREFIX + "sector_tape_select_test-sector")
    assert r"test\-sector" in sector.label
    sector.click().run(timeout=20)
    assert not app.exception
    industry = app.button(_PREFIX + "industry_tape_select_test-cloud")
    leaf = industry.label.split("**  \n", 1)[1]
    assert leaf == r"test\-cloud"
    assert r"test\-sector" not in industry.label
    assert r"\[test\-cloud\]" not in industry.label
    assert "test-sector / test-cloud [test-cloud]" in industry.help
    industry.click().run(timeout=20)
    assert not app.exception
    visible = [str(item.value) for item in (*app.caption, *app.button)]
    assert any("test-sector / test-cloud [test-cloud]" in value for value in visible)
