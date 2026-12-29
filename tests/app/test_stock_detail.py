from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from market_data.domain.peer_scores import (
    BlockPeerScore,
    MetricPeerScore,
    PeerScorecard,
)
from market_data.domain.stock_selection import MembershipEntry
from market_leadership.application.score_industry import IndustryScoreResult, StockScoreEvidence
from tests.fixtures.catalogs.ui import (
    DailyProvider,
    configure_pagination_ui,
    configure_ui,
    detail_release,
    edit_csv,
    publish_entry,
)

ROOT = Path(__file__).parents[2]


def test_later_page_placeholder_opens_by_identity_and_returns(monkeypatch, catalog_release):
    configure_pagination_ui(monkeypatch, catalog_release, 21)
    prefix = "market_leadership.progressive_discovery."
    app = AppTest.from_file(ROOT / "src/market_leadership/ui/workflows/discovery_page.py").run(
        timeout=30
    )
    app.button(prefix + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(prefix + "industry_tape_select_test-cloud").click().run(timeout=30)
    app.button(prefix + "page_next").click().run(timeout=30)
    app.button(prefix + "stock_tape_select_page-stock-020").click().run(timeout=30)
    assert not app.exception
    assert app.session_state[prefix + "stock"] == "page-stock-020"
    assert any("Page stock 020" in title.value for title in app.title)
    app.button(prefix + "placeholder_back").click().run(timeout=30)
    assert not app.exception
    assert any("21–21 of 21" in item.value for item in app.caption)


def test_later_page_verified_stock_preserves_page_on_return(monkeypatch, catalog_release):
    _calls, verified = configure_pagination_ui(monkeypatch, catalog_release, 22)
    prefix = "market_leadership.progressive_discovery."
    app = AppTest.from_file(ROOT / "src/market_leadership/ui/workflows/discovery_page.py").run(
        timeout=30
    )
    app.button(prefix + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(prefix + "industry_tape_select_test-cloud").click().run(timeout=30)
    app.segmented_control(prefix + "thumbnail_period").set_value("1w").run(timeout=30)
    as_of = app.date_input[0].value
    app.button(prefix + "page_next").click().run(timeout=30)
    verified.clear()
    app.button(prefix + "stock_tape_select_page-stock-020").click().run(timeout=30)
    assert not app.exception
    assert app.session_state[prefix + "stock"] == "page-stock-020"
    assert any("Page stock 020" in title.value for title in app.title)
    assert set(verified) <= {"PAGE020"}
    app.button(prefix + "breadcrumb_industry").click().run(timeout=30)
    assert not app.exception
    assert any("21–22 of 22" in item.value for item in app.caption)
    assert app.selectbox(prefix + "page_size").value == "20"
    assert app.segmented_control(prefix + "thumbnail_period").value == "1w"
    assert app.date_input[0].value == as_of


def test_removed_selected_stock_is_cleared_against_full_membership(monkeypatch, catalog_release):
    configure_pagination_ui(monkeypatch, catalog_release, 22)
    prefix = "market_leadership.progressive_discovery."
    app = AppTest.from_file(ROOT / "src/market_leadership/ui/workflows/discovery_page.py").run(
        timeout=30
    )
    app.button(prefix + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(prefix + "industry_tape_select_test-cloud").click().run(timeout=30)
    app.button(prefix + "page_next").click().run(timeout=30)
    app.button(prefix + "stock_tape_select_page-stock-020").click().run(timeout=30)
    edit_csv(catalog_release, "stocks", lambda rows: rows.__delitem__(slice(10, None)))
    publish_entry(catalog_release)
    app.run(timeout=30)
    assert not app.exception
    assert prefix + "stock" not in app.session_state
    assert any("1–10 of 10" in item.value for item in app.caption)


def _score_result(members: tuple[MembershipEntry, ...]) -> IndustryScoreResult:
    metric = MetricPeerScore("metric", 1.0, 75.0, 5, "available")
    quality = BlockPeerScore("Quality", 75.0, "available", (metric, metric))
    growth = BlockPeerScore("Growth", 75.0, "available", (metric, metric))
    cash_flow = BlockPeerScore("Cash Flow", 75.0, "available", (metric, metric))
    stocks = tuple(
        StockScoreEvidence(
            member.instrument_id,
            PeerScorecard(member.instrument_id, quality, growth, cash_flow),
            "available",
        )
        for member in members
    )
    return IndustryScoreResult(
        date(2026, 10, 30),
        tuple(member.instrument_id for member in members),
        stocks,
    )


def _run_app(monkeypatch: pytest.MonkeyPatch, catalog_release: Path) -> AppTest:
    configure_ui(monkeypatch, detail_release(catalog_release))
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        lambda _snapshot, **kwargs: IndustryScoreResult(kwargs["as_of"], (), ()),
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_selected_stock",
        lambda *_args, **_kwargs: SimpleNamespace(
            score=None,
            context=None,
            state="unavailable",
            reason="No controlled peer cohort.",
            comparison_label=None,
            fallback_reason=None,
        ),
    )
    return AppTest.from_file(ROOT / "src/market_leadership/ui/workflows/discovery_page.py").run(
        timeout=20
    )


def _select_cloud_industry(app: AppTest) -> AppTest:
    app.button(
        "market_leadership.progressive_discovery.sector_tape_select_test-technology"
    ).click().run(timeout=20)
    return (
        app.button("market_leadership.progressive_discovery.industry_tape_select_test-cloud")
        .click()
        .run(timeout=20)
    )


def _select_stock(app: AppTest, instrument_id: str) -> AppTest:
    return (
        app.button(f"market_leadership.progressive_discovery.stock_tape_select_{instrument_id}")
        .click()
        .run(timeout=20)
    )


@pytest.mark.parametrize(
    "return_key", [None, "market_leadership.progressive_discovery.breadcrumb_industry"]
)
def test_stock_detail_uses_stable_identity_and_returns_to_industry(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path, return_key: str | None
) -> None:
    app = _run_app(monkeypatch, catalog_release)
    app = _select_cloud_industry(app)

    assert not app.exception
    assert not any(button.label == "Load peer scores" for button in app.button)
    app = _select_stock(app, "instrument-aaa")

    assert not app.exception
    assert any(item.value == "AAA · Alpha" for item in app.title), (
        f"titles={[item.value for item in app.title]}, "
        f"subheaders={[item.value for item in app.subheader]}, "
        f"errors={[item.value for item in app.error]}"
    )
    assert any(item.value == "Company score" for item in app.subheader)
    assert any(
        button.key == "market_leadership.progressive_discovery.breadcrumb_sectors"
        for button in app.button
    )
    assert app.button("market_leadership.progressive_discovery.breadcrumb_sectors").label == "US"
    assert sum(item.value == "/" for item in app.caption) == 3
    assert not any(widget.label == "Performance basis" for widget in app.segmented_control)
    assert not any(item.value == "Contained stocks" for item in app.subheader)
    assert not any(widget.label == "Thumbnail period" for widget in app.segmented_control)
    assert not any(button.label == "Refresh selected listing history" for button in app.button)
    rendered = _rendered(app)
    assert "Company score is unavailable" in rendered
    assert "Company score 0" not in rendered
    return_button = (
        app.button(return_key)
        if return_key
        else next(button for button in app.button if button.label == "Back to Discovery")
    )
    return_button.click().run(timeout=20)

    assert not app.exception
    assert not any(item.value == "Contained stocks" for item in app.subheader)
    assert app.session_state["market_leadership.progressive_discovery.sector"] == "test-technology"
    assert not any(
        widget.key
        in {
            "market_leadership.progressive_discovery.industry",
            "market_leadership.progressive_discovery.stock_picker",
        }
        for widget in app.selectbox
    )
    assert not any(widget.label == "Performance basis" for widget in app.segmented_control)
    assert not any(button.label == "Load peer scores" for button in app.button)


def test_open_discovery_detail_hides_named_captions_and_replaces_listing_chart(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    from market_data.domain.catalog import Scope
    from market_leadership.application.score_industry import PeerComparisonContext

    cutoff = date(2026, 10, 30)
    context = PeerComparisonContext(
        Scope("US", "TEST", "2026"),
        "industry",
        "test-cloud",
        "Cloud software",
        cutoff,
        cutoff,
        ("instrument-aaa", "instrument-bbb"),
        (),
        "cohort-cloud",
        "rules-1",
        "verified-facts",
    )
    score_result = IndustryScoreResult(
        cutoff,
        context.eligible_instrument_ids,
        (),
        context.cohort_fingerprint,
        context,
    )
    import market_leadership.ui.components.stock_detail as stock_detail

    recorded_chart_keys: list[str | None] = []
    original_chart = stock_detail.st.altair_chart

    def record_chart(*args, **kwargs):
        recorded_chart_keys.append(kwargs.get("key"))
        return original_chart(*args, **kwargs)

    configure_ui(monkeypatch, detail_release(catalog_release))
    monkeypatch.setattr(stock_detail.st, "altair_chart", record_chart)
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        lambda _snapshot, **_kwargs: score_result,
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_selected_stock",
        lambda *_args, **_kwargs: SimpleNamespace(
            score=None,
            context=None,
            state="unavailable",
            reason="No controlled peer cohort.",
            comparison_label=None,
            fallback_reason=None,
        ),
    )
    app = AppTest.from_file(ROOT / "src/market_leadership/ui/workflows/discovery_page.py").run(
        timeout=20
    )
    app = _select_cloud_industry(app)
    assert any(item.value.startswith("Peer comparison") for item in app.caption)
    app = _select_stock(app, "instrument-aaa")

    assert not app.exception
    captions = [item.value for item in app.caption]
    assert not any(
        value.startswith("SOURCE") or value.startswith("Peer comparison") for value in captions
    )
    assert any("Peer context Technology / test-cloud [test-cloud]" in value for value in captions)
    assert not any(value.startswith("Score context") for value in captions)
    assert any("test-cloud" in value for value in captions)
    assert any(
        button.key == "market_leadership.progressive_discovery.breadcrumb_sectors"
        for button in app.button
    )
    assert any(value.startswith("AAA · Chart period") for value in captions)
    assert recorded_chart_keys[-1] is not None
    assert "instrument-aaa" in recorded_chart_keys[-1]
    assert "AAA" in recorded_chart_keys[-1]

    app.session_state["market_leadership.progressive_discovery.stock"] = "instrument-bbb"
    app = app.run(timeout=20)

    assert not app.exception
    assert any(item.value == "BBB · Beta" for item in app.title)
    assert not any(item.value == "AAA · Alpha" for item in app.title)
    captions = [item.value for item in app.caption]
    assert not any("instrument-aaa" in value or value.startswith("AAA ·") for value in captions)
    assert any(value.startswith("BBB · Chart period") for value in captions)
    assert recorded_chart_keys[-1] is not None
    assert "instrument-bbb" in recorded_chart_keys[-1]
    assert "BBB" in recorded_chart_keys[-1]
    assert "instrument-aaa" not in recorded_chart_keys[-1]

    app.button("market_leadership.progressive_discovery.breadcrumb_industry").click().run(
        timeout=20
    )
    assert not app.exception
    assert any(item.value.startswith("Peer comparison") for item in app.caption)


def test_changing_sector_clears_the_stock_and_industry_tape(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    app = _run_app(monkeypatch, catalog_release)
    app = _select_cloud_industry(app)
    app = _select_stock(app, "instrument-aaa")
    app.button("market_leadership.progressive_discovery.breadcrumb_sectors").click().run(timeout=20)
    app.button(
        "market_leadership.progressive_discovery.sector_tape_select_test-financials"
    ).click().run(timeout=20)

    assert not app.exception
    assert not any(item.value == "Industry momentum" for item in app.subheader)
    assert not any(item.value == "Contained stocks" for item in app.subheader)
    assert any(
        button.key == "market_leadership.progressive_discovery.industry_tape_select_test-hardware"
        for button in app.button
    )


def test_selecting_stock_row_opens_its_stable_identity(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    app = _run_app(monkeypatch, catalog_release)
    app = _select_cloud_industry(app)
    next(button for button in app.button if button.label == "**BBB**  \nBeta").click().run(
        timeout=20
    )

    assert not app.exception
    assert any(item.value == "BBB · Beta" for item in app.title)


def test_stock_detail_displays_unavailable_score_without_manual_action(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    app = _run_app(monkeypatch, catalog_release)
    app = _select_cloud_industry(app)
    app = _select_stock(app, "instrument-aaa")

    assert not app.exception
    assert not any(button.label == "Load peer scores" for button in app.button)
    rendered = _rendered(app)
    assert any(item.value == "Company score" for item in app.subheader)
    assert "Company score is unavailable" in rendered
    assert "Company score 0" not in rendered


def test_local_stock_lookup_opens_exact_listing_without_industry_prefetch(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    history_calls: list[tuple[str, ...]] = []
    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        lambda *_args, **kwargs: (
            history_calls.append(kwargs),
            SimpleNamespace(series=()),
        )[1],
    )
    configure_ui(monkeypatch, detail_release(catalog_release))
    app = AppTest.from_file(ROOT / "streamlit_app.py").run(timeout=20)
    app = _select_cloud_industry(app)
    app = _select_stock(app, "instrument-aaa")
    app.text_input("market_leadership.stock_lookup.lookup_query").set_value("AAA").run(timeout=20)
    app.selectbox("market_leadership.stock_lookup.lookup_instrument").select("instrument-aaa").run(
        timeout=20
    )
    listing_picker = app.selectbox("market_leadership.stock_lookup.lookup_listing")
    assert listing_picker.options
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    next(button for button in app.button if button.label == "Open stock detail").click().run(
        timeout=20
    )

    assert not app.exception
    assert any(item.value == "AAA · Alpha" for item in app.title)
    assert any("industry membership is not required" in item.value for item in app.caption)
    assert history_calls
    assert history_calls[-1]["instrument_id"] == "instrument-aaa"
    assert history_calls[-1]["symbol"] == "AAA"
    assert all("association" not in call for call in history_calls)


def test_automatically_loaded_history_preserves_typed_consolidation_intervals(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    import json

    from market_data.domain.consolidation import (
        ConsolidationInterval,
        ConsolidationResult,
        VolumeContext,
    )

    app = _run_app(monkeypatch, catalog_release)
    history_calls: list[tuple[str, str, date]] = []
    detector_calls: list[tuple[str, int, date]] = []
    as_of = app.date_input("market_leadership.progressive_discovery.as_of").value
    history_index = pd.bdate_range(end=as_of, periods=800)
    history = pd.DataFrame(
        {"close": [100.0] * len(history_index), "volume": [1000.0] * len(history_index)},
        index=history_index,
    )

    def load_history(_provider, **kwargs):
        history_calls.append((kwargs["instrument_id"], kwargs["listing_id"], kwargs["as_of"]))
        from market_leadership.application.load_stock_history import (
            StockHistoryBatch,
            StockHistorySeries,
        )

        return StockHistoryBatch(
            "yfinance",
            as_of,
            (
                StockHistorySeries(
                    str(kwargs["symbol"]),
                    history,
                    as_of,
                    "available",
                    price_state="available",
                    volume_state="available",
                ),
            ),
        )

    def detect(instrument_id, selected_history, *, as_of, **_kwargs):
        detector_calls.append((instrument_id, len(selected_history), as_of))
        observable_start = selected_history.index[0].date()
        start = selected_history.index[-5].date()
        end = selected_history.index[-1].date()
        interval = ConsolidationInterval(
            interval_id="auto-latest",
            instrument_id=instrument_id,
            detector_version="quiet-sideways-v1",
            start_session=start,
            end_session=end,
            duration_sessions=5,
            approx_calendar_duration=(end - start).days + 1,
            lower=95.0,
            upper=105.0,
            width_absolute=10.0,
            width_pct=10.5,
            median_atr14=2.0,
            volume_context=VolumeContext(20, 2.0, 1000.0, 900.0, 0),
            as_of=as_of,
            observable_history_start=observable_start,
            start_boundary_truncated=False,
            ongoing=False,
            current_or_previous_session=True,
        )
        return ConsolidationResult(
            instrument_id,
            "quiet-sideways-v1",
            as_of,
            "controlled",
            "sufficient",
            (),
            (interval,),
            observable_start,
            10.0,
            2.0,
            1.0,
            1.2,
            1000.0,
            False,
        )

    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_history,
    )
    monkeypatch.setattr("market_data.domain.stock_chart.detect_consolidation", detect)
    app = _select_cloud_industry(app)
    app = _select_stock(app, "instrument-aaa")

    assert not app.exception
    assert ("instrument-aaa", "test-listing-1", as_of) in history_calls
    assert detector_calls
    chart_spec = json.loads(app.get("vega_lite_chart")[0].proto.spec)
    assert not any(
        layer.get("mark", {}).get("type") == "rect"
        for layer in chart_spec["vconcat"][0].get("layer", [])
    )
    chart_range = app.selectbox("market_leadership.stock_detail.chart_range")
    assert [option for option in chart_range.options] == [
        "1m",
        "3m",
        "6m",
        "12m",
        "18m",
        "24m",
    ]
    assert not any("consolidation_interval" in item.key for item in app.selectbox)
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    rendered = _rendered(app)
    assert "none detected" not in rendered.lower()
    assert "insufficient evidence" not in rendered.lower()


@pytest.mark.parametrize("missing", ["close", "volume"])
def test_detail_renders_available_series_when_other_series_is_missing(
    missing: str,
) -> None:
    def app_script(missing: str) -> None:
        from datetime import date

        import pandas as pd

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        history = pd.DataFrame(
            {"close": [10.0, 11.0], "volume": [100.0, 110.0]},
            index=pd.date_range("2026-10-22", periods=2),
        )
        history[missing] = float("nan")
        member = MembershipEntry(
            "instrument",
            "company",
            "AAA",
            "Alpha",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        render_stock_detail(
            member,
            build_stock_chart_evidence("instrument", history, as_of=date(2026, 10, 23)),
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
        )

    app = AppTest.from_function(app_script, args=(missing,)).run()
    assert not app.exception
    assert len(app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")) == 1
    missing_label = "Price" if missing == "close" else "Volume"
    assert any(f"{missing_label}: Insufficient" == item.value for item in app.caption)


def test_chart_period_choices_and_selection_reset_for_new_listing() -> None:
    def app_script() -> None:
        from datetime import date

        import pandas as pd
        import streamlit as st

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        instrument_id = st.selectbox("Selected listing", ["instrument-aaa", "instrument-bbb"])
        symbol = "AAA" if instrument_id.endswith("aaa") else "BBB"
        history = pd.DataFrame(
            {"close": range(1, 801), "volume": [1000.0] * 800},
            index=pd.bdate_range("2023-01-02", periods=800),
        )
        member = MembershipEntry(
            instrument_id,
            f"company-{symbol.lower()}",
            symbol,
            f"Company {symbol}",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        render_stock_detail(
            member,
            build_stock_chart_evidence(instrument_id, history, as_of=date(2026, 10, 23)),
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            widget_key_prefix="test.stock_detail.",
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    period = app.selectbox("test.stock_detail.chart_range")
    assert period.options == ["1m", "3m", "6m", "12m", "18m", "24m"]
    assert period.value == "6m"

    app = period.select("1m").run()
    assert not app.exception
    assert app.session_state["test.stock_detail.chart_range"] == "1m"

    app = app.selectbox[0].select("instrument-bbb").run()
    assert not app.exception
    assert app.selectbox("test.stock_detail.chart_range").value == "6m"
    assert app.session_state["test.stock_detail.chart_range"] == "6m"


def test_second_listing_replaces_chart_caption_and_consolidation_interval() -> None:
    from market_data.domain.consolidation import (
        ConsolidationInterval,
        ConsolidationResult,
        VolumeContext,
    )

    history_index = pd.bdate_range(end="2026-10-23", periods=800)

    def interval(
        instrument_id: str, interval_id: str, start: date, end: date
    ) -> ConsolidationInterval:
        return ConsolidationInterval(
            interval_id=interval_id,
            instrument_id=instrument_id,
            detector_version="quiet-sideways-v1",
            start_session=start,
            end_session=end,
            duration_sessions=5,
            approx_calendar_duration=(end - start).days + 1,
            lower=95.0,
            upper=105.0,
            width_absolute=10.0,
            width_pct=10.5,
            median_atr14=2.0,
            volume_context=VolumeContext(20, 2.0, 1000.0, 900.0, 0),
            as_of=date(2026, 10, 23),
            observable_history_start=history_index[0].date(),
            start_boundary_truncated=False,
            ongoing=False,
            current_or_previous_session=False,
        )

    def consolidation(
        instrument_id: str, interval_id: str, start: date, end: date
    ) -> ConsolidationResult:
        return ConsolidationResult(
            instrument_id,
            "quiet-sideways-v1",
            date(2026, 10, 23),
            "synthetic",
            "sufficient",
            (),
            (interval(instrument_id, interval_id, start, end),),
            date(2026, 10, 23),
            10.0,
            2.0,
            1.0,
            1.2,
            1000.0,
            False,
        )

    first = consolidation("instrument-aaa", "aaa-interval", date(2024, 1, 8), date(2024, 1, 12))
    second = consolidation("instrument-bbb", "bbb-interval", date(2025, 6, 9), date(2025, 6, 13))

    def app_script(first_evidence, second_evidence, sessions) -> None:
        from datetime import date

        import pandas as pd
        import streamlit as st

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components import stock_detail

        recorded: dict[str, str | None] = {}
        original_chart = stock_detail.st.altair_chart

        def record_chart(*args, **kwargs):
            recorded["key"] = kwargs.get("key")
            return original_chart(*args, **kwargs)

        stock_detail.st.altair_chart = record_chart
        instrument_id = st.selectbox("Selected listing", ["instrument-aaa", "instrument-bbb"])
        symbol = "AAA" if instrument_id.endswith("aaa") else "BBB"
        evidence = first_evidence if instrument_id.endswith("aaa") else second_evidence
        history = pd.DataFrame(
            {"close": range(1, 801), "volume": [1000.0] * 800},
            index=sessions,
        )
        member = MembershipEntry(
            instrument_id,
            f"company-{symbol.lower()}",
            symbol,
            f"Company {symbol}",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        stock_detail.render_stock_detail(
            member,
            build_stock_chart_evidence(
                instrument_id,
                history,
                as_of=date(2026, 10, 23),
                consolidation_result=evidence,
            ),
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            score_context_label=f"Industry: {symbol} cohort",
            widget_key_prefix="test.stock_detail.",
        )
        st.session_state["recorded_chart_key"] = recorded.get("key")

    app = AppTest.from_function(app_script, args=(first, second, history_index)).run()
    assert not app.exception
    assert not any("Industry: AAA cohort" in item.value for item in app.caption)
    assert not any("2024-01-08" in item.value for item in app.caption)
    assert not any(item.value.startswith("Peer comparison") for item in app.caption)
    assert not any(item.value.startswith("Score context") for item in app.caption)
    assert any("AAA · Chart period" in item.value for item in app.caption)
    assert not any(
        item.key is not None and "consolidation_interval" in item.key for item in app.selectbox
    )
    assert "instrument-aaa" in app.session_state["recorded_chart_key"]
    assert "AAA" in app.session_state["recorded_chart_key"]

    app = app.selectbox[0].select("instrument-bbb").run()
    assert not app.exception
    captions = [item.value for item in app.caption]
    assert any("BBB · Chart period" in value for value in captions)
    assert not any("Industry: BBB cohort" in value for value in captions)
    assert not any("2025-06-09" in value for value in captions)
    assert not any(value.startswith("Peer comparison") for value in captions)
    assert not any(value.startswith("Score context") for value in captions)
    assert not any(
        "instrument-aaa" in value or "AAA · Chart period" in value for value in captions
    )
    assert not any(
        item.key is not None and "consolidation_interval" in item.key for item in app.selectbox
    )
    chart_key = app.session_state["recorded_chart_key"]
    assert "instrument-bbb" in chart_key
    assert "BBB" in chart_key
    assert "instrument-aaa" not in chart_key


def test_consolidation_selection_defaults_to_latest_and_does_not_change_chart_period() -> None:
    from market_data.domain.consolidation import (
        ConsolidationInterval,
        ConsolidationResult,
        VolumeContext,
    )

    history_index = pd.bdate_range(end="2026-10-23", periods=800)

    def interval(interval_id: str, start: date, end: date) -> ConsolidationInterval:
        return ConsolidationInterval(
            interval_id=interval_id,
            instrument_id="instrument",
            detector_version="quiet-sideways-v1",
            start_session=start,
            end_session=end,
            duration_sessions=5,
            approx_calendar_duration=(end - start).days + 1,
            lower=95.0,
            upper=105.0,
            width_absolute=10.0,
            width_pct=10.5,
            median_atr14=2.0,
            volume_context=VolumeContext(20, 2.0, 1000.0, 900.0, 0),
            as_of=date(2026, 10, 23),
            observable_history_start=history_index[0].date(),
            start_boundary_truncated=False,
            ongoing=False,
            current_or_previous_session=False,
        )

    older = interval(
        "older",
        history_index[50].date(),
        history_index[54].date(),
    )
    latest = interval(
        "latest",
        history_index[-5].date(),
        history_index[-1].date(),
    )
    result = ConsolidationResult(
        "instrument",
        "quiet-sideways-v1",
        date(2026, 10, 23),
        "synthetic",
        "sufficient",
        (),
        (older, latest),
        date(2026, 10, 23),
        10.0,
        2.0,
        1.0,
        1.2,
        1000.0,
        False,
    )

    def app_script(result) -> None:
        from datetime import date

        import pandas as pd

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        history_index = pd.bdate_range(end="2026-10-23", periods=800)
        history = pd.DataFrame(
            {
                "close": range(100, 900),
                "volume": [1000.0] * 800,
            },
            index=history_index,
        )
        member = MembershipEntry(
            "instrument",
            "company",
            "AAA",
            "Alpha",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        chart = build_stock_chart_evidence(
            "instrument",
            history,
            as_of=date(2026, 10, 23),
            consolidation_result=result,
        )
        render_stock_detail(
            member,
            chart,
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            widget_key_prefix="test.stock_detail.",
        )

    app = AppTest.from_function(app_script, args=(result,)).run()
    assert not app.exception
    assert not any("consolidation_interval" in item.key for item in app.selectbox)
    assert [option for option in app.selectbox("test.stock_detail.chart_range").options] == [
        "1m",
        "3m",
        "6m",
        "12m",
        "18m",
        "24m",
    ]
    assert app.selectbox("test.stock_detail.chart_range").value == "6m"
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    rendered = _rendered(app)
    assert "none detected" not in rendered.lower()
    assert "insufficient evidence" not in rendered.lower()
    assert latest.start_session.isoformat() not in rendered


@pytest.mark.parametrize(
    ("state", "reason", "message_kind", "message"),
    [
        ("sufficient", (), "info", "No qualifying consolidation interval"),
        ("insufficient", ("volume_not_comparable",), "warning", "volume_not_comparable"),
    ],
)
def test_consolidation_distinguishes_no_interval_from_insufficient_evidence(
    state: Literal["sufficient", "insufficient"],
    reason: tuple[str, ...],
    message_kind: str,
    message: str,
) -> None:
    from market_data.domain.consolidation import ConsolidationResult

    def app_script(result) -> None:
        from datetime import date

        import pandas as pd

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        history = pd.DataFrame(
            {"close": [10.0, 11.0], "volume": [100.0, 110.0]},
            index=pd.date_range("2026-10-22", periods=2),
        )
        member = MembershipEntry(
            "instrument",
            "company",
            "AAA",
            "Alpha",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        chart = build_stock_chart_evidence(
            "instrument",
            history,
            as_of=date(2026, 10, 23),
            consolidation_result=result,
        )
        render_stock_detail(
            member,
            chart,
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            widget_key_prefix="test.stock_detail.",
        )

    detector_result = ConsolidationResult(
        "instrument",
        "quiet-sideways-v1",
        date(2026, 10, 23),
        "synthetic",
        state,
        reason,
        (),
        date(2026, 10, 23),
        None,
        None,
        None,
        None,
        None,
        None,
    )
    app = AppTest.from_function(app_script, args=(detector_result,)).run()

    assert not app.exception
    rendered = _rendered(app)
    assert message_kind in {"info", "warning"}
    assert message not in rendered
    assert "none detected" not in rendered.lower()
    assert not any(item.key == "test.stock_detail.consolidation_interval" for item in app.selectbox)
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")


def test_company_evidence_controls_render_research_provenance_independently() -> None:
    def app_script() -> None:
        from datetime import UTC, date, datetime

        import pandas as pd

        from market_data.domain.company_evidence import CompanyEvidenceOutcome
        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import StockIdentitySelection
        from market_leadership.application.load_company_evidence import (
            CompanyEvidenceLoadResult,
        )
        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.company_evidence_helpers import research_claim, verified_association

        association = verified_association()
        captured_at = datetime(2026, 1, 2, 12, tzinfo=UTC)
        outcome = CompanyEvidenceOutcome(
            state="complete",
            observations=(),
            claims=(research_claim(association),),
            failures=(),
            started_at=captured_at,
            captured_at=captured_at,
            completed_at=captured_at,
            verified_association=association,
        )
        result = CompanyEvidenceLoadResult(association, outcome, None)
        selection = StockIdentitySelection(
            association.instrument_id,
            association.company_id,
            association.region_id,
            "Synthetic issuer",
            association.listing_id,
            association.provider_symbol,
            association.exchange,
            association.trading_currency,
        )
        render_stock_detail(
            selection,
            build_stock_chart_evidence(
                association.instrument_id,
                pd.DataFrame(columns=["close", "volume"]),
                as_of=date(2026, 1, 2),
            ),
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            research_evidence=result,
            on_load_financial=lambda: None,
            on_load_research=lambda: None,
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    assert not any(button.label == "Load financial evidence" for button in app.button)
    assert any(button.label == "Load stored business and moat claims" for button in app.button)
    assert any(
        "Synthetic management-reported subscription revenue" in item.value for item in app.markdown
    )
    assert any("management_claim" in item.value for item in app.caption)
    assert any("Business / Revenue model" in item.value for item in app.caption)
    assert any("https://issuer.example/annual-report" in item.value for item in app.caption)


def test_financial_history_shows_verified_size_eight_quarters_and_data_states() -> None:
    def app_script() -> None:
        from datetime import UTC, date, datetime
        from hashlib import sha256

        import pandas as pd

        from market_data.domain.company_evidence import (
            CompanyEvidenceOutcome,
            EvidenceProvenance,
            FinancialObservation,
        )
        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import StockIdentitySelection
        from market_leadership.application.load_company_evidence import (
            CompanyEvidenceLoadResult,
        )
        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.company_evidence_helpers import verified_association

        association = verified_association(
            instrument_id="instrument-a",
            listing_id="listing-a",
            provider_symbol="SYNTHETIC",
        )
        captured_at = datetime(2026, 4, 2, 12, tzinfo=UTC)
        period_ends = (
            date(2024, 3, 31),
            date(2024, 6, 30),
            date(2024, 9, 30),
            date(2024, 12, 31),
            date(2025, 3, 31),
            date(2025, 6, 30),
            date(2025, 9, 30),
            date(2025, 12, 31),
            date(2026, 3, 31),
        )
        rows = {
            "revenue": 100.0,
            "gross_profit": 40.0,
            "operating_income": 10.0,
            "ebit": 12.0,
            "net_income": 5.0,
            "diluted_eps": 1.0,
            "ocf": 12.0,
            "capex": -2.0,
            "fcf": 10.0,
            "assets": 200.0,
            "current_assets": 150.0,
            "current_liabilities": 100.0,
            "total_debt": 80.0,
            "shareholders_equity": 100.0,
            "cash_and_equivalents": 25.0,
            "shares_outstanding": 100.0,
        }
        observations = []
        for period in period_ends:
            for metric_key, value in rows.items():
                if metric_key == "shares_outstanding" and period == period_ends[1]:
                    continue
                if metric_key == "cash_and_equivalents":
                    value = 0.0
                if metric_key == "net_income" and period == period_ends[-1]:
                    value = -5.0
                observations.append(
                    FinancialObservation(
                        observation_id=f"{metric_key}:{period.isoformat()}",
                        association_id=association.association_id,
                        metric_key=metric_key,
                        value=value,
                        unit="currency" if metric_key != "diluted_eps" else "currency_per_share",
                        currency="USD",
                        source_scale=1.0,
                        period_start=None,
                        period_end=period,
                        basis="quarterly",
                        origin="source_supplied",
                        definition=f"Source-provided {metric_key}",
                        derivation_input_ids=(),
                        provenance=EvidenceProvenance(
                            source_id="yfinance",
                            provider_id="yfinance",
                            assessment_fingerprint="a" * 64,
                            source_url=None,
                            locator=metric_key,
                            publication_date=None,
                            publication_precision="unknown",
                            observed_at=captured_at,
                            period_start=None,
                            period_end=period,
                            payload_sha256=sha256(b"synthetic financial observation").hexdigest(),
                            schema_revision="company-evidence-1",
                            limitations=(),
                        ),
                        state="available",
                        reason=None,
                    )
                )
        observations.append(
            FinancialObservation(
                observation_id="market-capitalization:2026-04-02",
                association_id=association.association_id,
                metric_key="market_capitalization",
                value=1_000_000_000.0,
                unit="currency",
                currency="USD",
                source_scale=1.0,
                period_start=None,
                period_end=date(2026, 4, 2),
                basis="unknown",
                origin="source_supplied",
                definition="Current market capitalization",
                derivation_input_ids=(),
                provenance=EvidenceProvenance(
                    source_id="yfinance",
                    provider_id="yfinance",
                    assessment_fingerprint="a" * 64,
                    source_url=None,
                    locator="marketCap",
                    publication_date=None,
                    publication_precision="unknown",
                    observed_at=captured_at,
                    period_start=None,
                    period_end=date(2026, 4, 2),
                    payload_sha256=sha256(b"synthetic market cap").hexdigest(),
                    schema_revision="company-evidence-1",
                    limitations=(),
                ),
                state="available",
                reason=None,
            )
        )
        observations.append(
            FinancialObservation(
                observation_id="derived:net_margin:2026-03-31",
                association_id=association.association_id,
                metric_key="net_margin",
                value=-0.05,
                unit="ratio",
                currency=None,
                source_scale=1.0,
                period_start=None,
                period_end=date(2026, 3, 31),
                basis="quarterly",
                origin="derived",
                definition="Net income / revenue",
                derivation_input_ids=("net_income:2026-03-31", "revenue:2026-03-31"),
                provenance=EvidenceProvenance(
                    source_id="yfinance",
                    provider_id="yfinance",
                    assessment_fingerprint="a" * 64,
                    source_url=None,
                    locator="derived/net_margin",
                    publication_date=None,
                    publication_precision="unknown",
                    observed_at=captured_at,
                    period_start=None,
                    period_end=date(2026, 3, 31),
                    payload_sha256=sha256(b"synthetic derived observation").hexdigest(),
                    schema_revision="company-evidence-1",
                    limitations=(),
                ),
                state="available",
                reason=None,
            )
        )
        outcome = CompanyEvidenceOutcome(
            state="partial",
            observations=tuple(observations),
            claims=(),
            failures=("Quarterly cash-flow coverage is partial",),
            started_at=captured_at,
            captured_at=captured_at,
            completed_at=captured_at,
            verified_association=association,
        )
        result = CompanyEvidenceLoadResult(association, outcome, None)
        selection = StockIdentitySelection(
            association.instrument_id,
            association.company_id,
            association.region_id,
            "Synthetic issuer",
            association.listing_id,
            association.provider_symbol,
            association.exchange,
            association.trading_currency,
        )

        render_stock_detail(
            selection,
            build_stock_chart_evidence(
                association.instrument_id,
                pd.DataFrame(columns=["close", "volume"]),
                as_of=date(2026, 4, 2),
            ),
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=result,
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    assert not any(button.label == "Load financial evidence" for button in app.button)
    rendered = "\n".join(
        [item.value for item in app.markdown]
        + [item.value for item in app.caption]
        + [item.value for item in app.warning]
        + [item.value for item in app.info]
    )
    assert "Market capitalization" in rendered
    assert "2026-04-02" in rendered
    assert "Derived" in rendered
    assert "Not reported" in rendered
    assert "-5" in rendered
    assert "Quarterly cash-flow coverage is partial" in rendered
    assert rendered.index("2026-03-31") < rendered.index("2025-12-31")
    assert "2024-03-31" not in rendered


@pytest.mark.parametrize("missing", ["close", "volume"])
def test_member_detail_does_not_use_unfiltered_batch_history(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path, missing: str
) -> None:
    class PartialProvider(DailyProvider):
        def fetch_daily_history(
            self, symbols: tuple[str, ...], *, start: date, end: date, force: bool = False,
            context: tuple[object, ...] = (), intent: str = "acquire",
        ) -> dict[str, pd.DataFrame]:
            history = super().fetch_daily_history(
                symbols, start=start, end=end, force=force, context=context, intent=intent
            )
            for symbol in ("AAA", "BBB"):
                if symbol in history:
                    history[symbol][missing] = float("nan")
            return history

    app = _run_app(monkeypatch, catalog_release)
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *args, **kwargs: PartialProvider([]),
    )
    app = _select_cloud_industry(app)
    assert not app.exception
    available_label = "Price" if missing == "volume" else "Volume"
    missing_label = "Volume" if missing == "volume" else "Price"
    assert not any(item.value == f"{available_label} unavailable" for item in app.caption)
    assert sum(item.value == f"{missing_label} unavailable" for item in app.caption) == 2
    app = _select_stock(app, "instrument-aaa")
    assert not app.exception
    assert any(f"{missing_label}: Insufficient" in item.value for item in app.caption)
    assert not any(
        button.label
        in {
            "Load continuity-filtered history",
            "Refresh continuity-filtered history",
        }
        for button in app.button
    )


def test_detail_shows_every_window_and_subtle_pillar_thresholds() -> None:
    from market_data.domain.consolidation import ConsolidationResult, ConsolidationWindow

    window = ConsolidationWindow(
        "1.5y",
        date(2025, 4, 23),
        date(2026, 10, 23),
        "does_not_qualify",
        (),
        range_pct=12.0,
        drift_pct=9.0,
        industry_median_range_pct=6.0,
    )
    short = ConsolidationWindow(
        "3m",
        date(2026, 7, 23),
        date(2026, 10, 23),
        "qualifies",
        (),
        range_pct=4.0,
        drift_pct=1.0,
        industry_median_range_pct=6.0,
        lower=90.0,
        upper=110.0,
    )
    missing = ConsolidationWindow(
        "1w",
        date(2026, 10, 16),
        date(2026, 10, 23),
        "insufficient",
        ("history_too_short",),
    )
    result = ConsolidationResult(
        "instrument",
        "industry-range-windows-v1",
        date(2026, 10, 23),
        "fixture",
        "sufficient",
        (),
        windows=(missing, short, window),
        screening_state="none_detected",
    )
    from tests.company_evidence_helpers import verified_association

    association = verified_association(
        instrument_id="instrument",
        provider_symbol="AAA",
        exchange="NASDAQ",
        trading_currency="USD",
    )
    evidence = _evidence_result(
        association,
        (
            _observation(association, "gross_margin", date(2026, 3, 31), value=0.70),
            _observation(association, "revenue", date(2026, 3, 31), value=12.0, unit="USD"),
        ),
        failures=("Quarterly statement failed",),
        state="partial",
    )
    scorecard = _peer_scorecard("instrument")

    def app_script(result, evidence, scorecard) -> None:
        from datetime import date

        import pandas as pd

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        history = pd.DataFrame(
            {
                "open": [100.0, 101.0],
                "high": [102.0, 103.0],
                "low": [99.0, 100.0],
                "close": [101.0, 102.0],
                "volume": [1000.0, 1000.0],
            },
            index=pd.bdate_range(end="2026-10-23", periods=2),
        )
        member = MembershipEntry(
            "instrument",
            "company",
            "AAA",
            "Alpha",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        render_stock_detail(
            member,
            build_stock_chart_evidence(
                "instrument",
                history,
                as_of=date(2026, 10, 23),
                consolidation_result=result,
            ),
            scorecard=scorecard,  # type: ignore[arg-type]
            score_state="available",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=evidence,  # type: ignore[arg-type]
            widget_key_prefix="test.stock_detail.",
        )

    app = AppTest.from_function(app_script, args=(result, evidence, scorecard)).run()
    assert not app.exception
    rendered = _rendered(app)
    assert "does not qualify" not in rendered
    assert "none detected" not in rendered.lower()
    assert "insufficient evidence" not in rendered.lower()
    headings = [item.value for item in app.subheader]
    assert "Company score" in headings
    assert "Fundamental pillars" not in headings
    assert "Peer scorecard" not in headings
    assert "Company profile" in headings
    assert "Gross margin 70.0%" in rendered
    assert "percent" in rendered
    assert "2026-03-31" in rendered
    assert "0% scores 0; 70% scores full points" in rendered
    assert "1 of 4 facts" in rendered
    assert "not a recommendation" in rendered
    assert "Quarter ended 2026-03-31" in rendered
    assert "Quarterly statement failed" in rendered
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    assert not any(item.key == "test.stock_detail.consolidation_interval" for item in app.selectbox)
    assert "market regime" not in rendered.lower()
    assert "trial" not in rendered.lower()


def _rendered(app: AppTest) -> str:
    return "\n".join(
        [item.value for item in app.markdown]
        + [item.value for item in app.caption]
        + [item.value for item in app.warning]
        + [item.value for item in app.info]
    )


def _observation(
    association: object,
    metric_key: str,
    period: date,
    *,
    value: float | None,
    origin: str = "derived",
    basis: str = "quarterly",
    state: str = "available",
    unit: str = "ratio",
    currency: str | None = None,
    reason: str | None = None,
) -> object:
    from datetime import UTC, datetime
    from hashlib import sha256

    from market_data.domain.company_evidence import EvidenceProvenance, FinancialObservation

    captured_at = datetime(2026, 4, 2, 12, tzinfo=UTC)
    return FinancialObservation(
        observation_id=f"{metric_key}:{period.isoformat()}:{state}",
        association_id=association.association_id,  # type: ignore[attr-defined]
        metric_key=metric_key,
        value=value,
        unit=unit,
        currency=currency,
        source_scale=1.0,
        period_start=None,
        period_end=period,
        basis=basis,  # type: ignore[arg-type]
        origin=origin,  # type: ignore[arg-type]
        definition=f"Display fixture for {metric_key}",
        derivation_input_ids=(),
        provenance=EvidenceProvenance(
            source_id="yfinance",
            provider_id="yfinance",
            assessment_fingerprint="a" * 64,
            source_url=None,
            locator=metric_key,
            publication_date=None,
            publication_precision="unknown",
            observed_at=captured_at,
            period_start=None,
            period_end=period,
            payload_sha256=sha256(metric_key.encode()).hexdigest(),
            schema_revision="company-evidence-1",
            limitations=(),
        ),
        state=state,  # type: ignore[arg-type]
        reason=reason,
    )


def _evidence_result(
    association: object,
    observations: tuple[object, ...],
    *,
    failures: tuple[str, ...] = (),
    state: str = "partial",
    association_state: str = "verified",
) -> object:
    from datetime import UTC, datetime

    from market_data.domain.company_evidence import CompanyEvidenceOutcome
    from market_leadership.application.load_company_evidence import CompanyEvidenceLoadResult

    captured_at = datetime(2026, 4, 2, 12, tzinfo=UTC)
    verified = association if association_state == "verified" else None
    outcome = CompanyEvidenceOutcome(
        state=state,  # type: ignore[arg-type]
        observations=observations,  # type: ignore[arg-type]
        claims=(),
        failures=failures,
        started_at=captured_at,
        captured_at=captured_at,
        completed_at=captured_at,
        association_state=association_state,  # type: ignore[arg-type]
        association_reason=None,
        verified_association=verified,  # type: ignore[arg-type]
    )
    return CompanyEvidenceLoadResult(association, outcome, None)  # type: ignore[arg-type]


def _selection(association: object) -> object:
    from market_data.domain.stock_selection import StockIdentitySelection

    return StockIdentitySelection(
        association.instrument_id,  # type: ignore[attr-defined]
        association.company_id,  # type: ignore[attr-defined]
        association.region_id,  # type: ignore[attr-defined]
        "Synthetic issuer",
        association.listing_id,  # type: ignore[attr-defined]
        association.provider_symbol,  # type: ignore[attr-defined]
        association.exchange,  # type: ignore[attr-defined]
        association.trading_currency,  # type: ignore[attr-defined]
    )


def _detail_chart(instrument_id: str, *, empty: bool = False) -> object:
    from market_data.domain.stock_chart import build_stock_chart_evidence

    if empty:
        history = pd.DataFrame(columns=["close", "volume"])
    else:
        history = pd.DataFrame(
            {"close": [10.0, 11.0], "volume": [100.0, float("nan")]},
            index=pd.date_range("2026-04-01", periods=2),
        )
    return build_stock_chart_evidence(instrument_id, history, as_of=date(2026, 4, 2))


def _peer_scorecard(instrument_id: str) -> object:
    from market_data.domain.peer_scores import BlockPeerScore, MetricPeerScore, PeerScorecard

    metric = MetricPeerScore("metric", 1.0, 75.0, 5, "available")
    block = BlockPeerScore("Quality", 75.0, "available", (metric,))
    growth = BlockPeerScore("Growth", 61.0, "available", (metric,))
    cash_flow = BlockPeerScore("Cash Flow", 42.0, "available", (metric,))
    return PeerScorecard(instrument_id, block, growth, cash_flow)


def test_chart_host_stays_inside_its_column_and_stacks_above_the_scorecard() -> None:
    def app_script() -> None:
        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.app.test_stock_detail import _detail_chart, _peer_scorecard, _selection
        from tests.company_evidence_helpers import verified_association

        association = verified_association()
        render_stock_detail(
            _selection(association),  # type: ignore[arg-type]
            _detail_chart(association.instrument_id),  # type: ignore[arg-type]
            scorecard=_peer_scorecard(association.instrument_id),  # type: ignore[arg-type]
            score_state="available",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    html = "\n".join(element.proto.body for element in app.get("html"))
    host = ".st-key-market_leadership_stock_detail_price_chart_host"
    row = ".st-key-market_leadership_stock_detail_chart_score_row"
    assert host in html
    host_rule = html[html.index(host) : html.index(host) + 180]
    assert "max-width: 100%" in host_rule
    assert "min-width: 0" in host_rule
    assert "overflow: hidden" in host_rule
    assert row in html
    row_style = html[html.index(row) :]
    assert "min-width: 0" in row_style
    row_block = (
        f'{row} > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]'
    )
    outside_media = row_style[: row_style.index("@media (max-width: 640px)")]
    assert row_block in outside_media
    assert "gap: 16px" in outside_media
    assert "max-width: 100%" in outside_media
    assert '[data-testid="stVegaLiteChart"]' in html
    assert ".vega-embed" in html
    media_starts = []
    cursor = 0
    marker = "@media (max-width: 640px)"
    while (found := html.find(marker, cursor)) != -1:
        media_starts.append(found)
        cursor = found + len(marker)
    stacked = [
        html[start : start + 1600]
        for start in media_starts
        if row in html[start : start + 1600]
    ]
    assert stacked
    assert "grid-row: 1" in stacked[0]
    assert "grid-row: 2" in stacked[0]
    assert f'{row} > [data-testid="stLayoutWrapper"]' in stacked[0]
    assert any(item.value == "Company score" for item in app.subheader)
    assert any(item.value == "Price and volume" for item in app.subheader)


def _block_text(node: object) -> str:
    value = getattr(node, "value", None)
    parts = [value] if isinstance(value, str) else []
    children = getattr(node, "children", None)
    if isinstance(children, dict):
        parts.extend(_block_text(child) for child in children.values())
    return "\n".join(part for part in parts if part)


def test_financial_text_stays_outside_the_chart_host() -> None:
    def app_script() -> None:
        from datetime import date

        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.app.test_stock_detail import (
            _detail_chart,
            _evidence_result,
            _observation,
            _selection,
        )
        from tests.company_evidence_helpers import verified_association

        association = verified_association()
        observations = (
            _observation(
                association,
                "revenue",
                date(2026, 3, 31),
                value=100.0,
                origin="source_supplied",
                unit="currency",
                currency="USD",
            ),
            _observation(
                association,
                "market_capitalization",
                date(2026, 4, 2),
                value=1_000_000_000.0,
                origin="source_supplied",
                basis="unknown",
                unit="currency",
                currency="USD",
            ),
        )
        render_stock_detail(
            _selection(association),  # type: ignore[arg-type]
            _detail_chart(association.instrument_id, empty=True),  # type: ignore[arg-type]
            scorecard=None,
            score_state="error",
            score_reason="Score acquisition failed.",
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=_evidence_result(association, observations),  # type: ignore[arg-type]
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    rendered = _block_text(app.main)
    assert rendered.index("Company score") < rendered.index("Company size")
    assert rendered.index("Company size") < rendered.index(
        "Quarterly fundamentals — latest eight periods"
    )
    host = next(
        element
        for element in app.get("container")
        if getattr(element, "key", None) == "market_leadership_stock_detail_price_chart_host"
    )
    host_text = _block_text(host)
    assert "Company size" not in host_text
    assert "Quarterly fundamentals — latest eight periods" not in host_text
    assert "Price: Unavailable" in rendered or "price: unavailable" in rendered.lower()
    html = "\n".join(element.proto.body for element in app.get("html"))
    assert "gap: 16px" in html
    assert "Company size" in rendered
    assert "Quarterly fundamentals — latest eight periods" in rendered


@pytest.mark.parametrize(
    ("state", "message"),
    [
        ("insufficient", "Consolidation evidence is insufficient"),
        ("sufficient", "No qualifying consolidation interval was found"),
    ],
)
def test_consolidation_text_stays_above_and_outside_the_chart_host(
    state: Literal["sufficient", "insufficient"],
    message: str,
) -> None:
    from market_data.domain.consolidation import ConsolidationResult

    def app_script(result) -> None:
        from datetime import date

        import pandas as pd

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        history = pd.DataFrame(
            {"close": [10.0, 11.0, 12.0], "volume": [100.0, 110.0, 120.0]},
            index=pd.date_range("2026-10-21", periods=3),
        )
        member = MembershipEntry(
            "instrument",
            "company",
            "AAA",
            "Alpha",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        render_stock_detail(
            member,
            build_stock_chart_evidence(
                "instrument",
                history,
                as_of=date(2026, 10, 23),
                consolidation_result=result,
            ),
            scorecard=None,
            score_state="not_loaded",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            widget_key_prefix="test.stock_detail.",
        )

    result = ConsolidationResult(
        "instrument",
        "quiet-sideways-v1",
        date(2026, 10, 23),
        "synthetic",
        state,
        ("history_too_short",) if state == "insufficient" else (),
        (),
        date(2026, 10, 23),
        None,
        None,
        None,
        None,
        None,
        None,
    )
    app = AppTest.from_function(app_script, args=(result,)).run()
    assert not app.exception
    markers = _flow_markers(app.main)
    assert "HOST" in markers
    assert message not in "\n".join(markers)
    assert "Consolidation detection" not in markers
    host = next(
        element
        for element in app.get("container")
        if getattr(element, "key", None) == "test_stock_detail_price_chart_host"
    )
    host_text = _block_text(host)
    assert "Consolidation detection" not in host_text
    assert message not in host_text
    html = "\n".join(element.proto.body for element in app.get("html"))
    assert "gap: 16px" in html


def _flow_markers(node: object) -> list[str]:
    markers: list[str] = []
    key = getattr(node, "key", None)
    if key == "test_stock_detail_price_chart_host":
        markers.append("HOST")
    value = getattr(node, "value", None)
    if isinstance(value, str):
        markers.append(value)
    children = getattr(node, "children", None)
    if isinstance(children, dict):
        for child in children.values():
            markers.extend(_flow_markers(child))
    return markers


def test_detail_open_shows_profile_size_and_eight_quarters_without_financial_action() -> None:
    def app_script() -> None:
        from datetime import date

        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.app.test_stock_detail import (
            _detail_chart,
            _evidence_result,
            _observation,
            _selection,
        )
        from tests.company_evidence_helpers import verified_association

        association = verified_association()
        periods = (
            date(2024, 3, 31),
            date(2024, 6, 30),
            date(2024, 9, 30),
            date(2024, 12, 31),
            date(2025, 3, 31),
            date(2025, 6, 30),
            date(2025, 9, 30),
            date(2025, 12, 31),
            date(2026, 3, 31),
        )
        observations = [
            _observation(
                association,
                "revenue",
                period,
                value=100.0,
                origin="source_supplied",
                unit="currency",
                currency="USD",
            )
            for period in periods
        ]
        observations.append(
            _observation(
                association,
                "market_capitalization",
                date(2026, 4, 2),
                value=1_000_000_000.0,
                origin="source_supplied",
                basis="unknown",
                unit="currency",
                currency="USD",
            )
        )
        render_stock_detail(
            _selection(association),  # type: ignore[arg-type]
            _detail_chart(association.instrument_id),  # type: ignore[arg-type]
            scorecard=None,
            score_state="unavailable",
            score_reason="No controlled peer cohort.",
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=_evidence_result(  # type: ignore[arg-type]
                association, tuple(observations)
            ),
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    rendered = _rendered(app)
    assert not any(button.label == "Load financial evidence" for button in app.button)
    assert any(item.value == "Company profile" for item in app.subheader)
    assert "Listing identity SYNTHETIC · NASDAQ ·" in rendered
    assert "Sector: Unavailable" in rendered
    assert "Industry: Unavailable" in rendered
    assert "Market capitalization: 1,000,000,000 USD · As of 2026-04-02" in rendered
    assert "latest eight periods" in rendered
    assert rendered.index("2026-03-31") < rendered.index("2025-12-31")
    assert "2024-03-31" not in rendered
    assert any(item.value == "Company score" for item in app.subheader)
    assert "Company score is unavailable" in rendered
    assert "Company score 0" not in rendered
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")


def test_profile_quarterly_chart_and_score_failures_stay_visible() -> None:
    def app_script() -> None:
        from datetime import date

        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.app.test_stock_detail import (
            _detail_chart,
            _evidence_result,
            _observation,
            _selection,
        )
        from tests.company_evidence_helpers import verified_association

        association = verified_association()
        observations = (
            _observation(
                association,
                "revenue",
                date(2026, 3, 31),
                value=250.0,
                origin="source_supplied",
                unit="currency",
                currency="USD",
            ),
        )
        render_stock_detail(
            _selection(association),  # type: ignore[arg-type]
            _detail_chart(association.instrument_id, empty=True),  # type: ignore[arg-type]
            scorecard=None,
            score_state="error",
            score_reason="Score request failed.",
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=_evidence_result(  # type: ignore[arg-type]
                association,
                observations,
                failures=("Company profile evidence is unavailable",),
            ),
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    rendered = _rendered(app)
    assert "Listing identity SYNTHETIC · NASDAQ ·" in rendered
    assert "Company profile evidence is unavailable" in rendered
    assert "Revenue: 250" in rendered
    assert "Score request failed." not in rendered
    assert any(item.value == "Company score" for item in app.subheader)
    assert "Company score is unavailable" in rendered
    assert not (app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart"))


@pytest.mark.parametrize(
    "failed_path",
    ["chart", "score", "profile", "quarterly"],
    ids=[
        "chart_failure_does_not_hide",
        "score_failure_does_not_hide",
        "profile_failure_does_not_hide",
        "quarterly_failure_does_not_hide",
    ],
)
def test_one_path_failure_does_not_hide_the_other_three(failed_path: str) -> None:
    def app_script(path: str) -> None:
        from datetime import date

        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.app.test_stock_detail import (
            _detail_chart,
            _evidence_result,
            _observation,
            _peer_scorecard,
            _selection,
        )
        from tests.company_evidence_helpers import verified_association

        association = verified_association()
        observations = []
        failures: list[str] = []
        if path == "profile":
            failures.append("Company profile evidence is unavailable")
        else:
            observations.append(
                _observation(
                    association,
                    "market_capitalization",
                    date(2026, 4, 2),
                    value=1_000_000_000.0,
                    origin="source_supplied",
                    basis="unknown",
                    unit="currency",
                    currency="USD",
                )
            )
        if path == "quarterly":
            failures.append("Quarterly history could not be loaded")
        else:
            observations.append(
                _observation(
                    association,
                    "revenue",
                    date(2026, 3, 31),
                    value=250.0,
                    origin="source_supplied",
                    unit="currency",
                    currency="USD",
                )
            )
        render_stock_detail(
            _selection(association),  # type: ignore[arg-type]
            _detail_chart(association.instrument_id, empty=path == "chart"),  # type: ignore[arg-type]
            scorecard=None if path == "score" else _peer_scorecard(association.instrument_id),  # type: ignore[arg-type]
            score_state="error" if path == "score" else "available",
            score_reason="Score request failed." if path == "score" else None,
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=_evidence_result(  # type: ignore[arg-type]
                association,
                tuple(observations),
                failures=tuple(failures),
            ),
        )

    app = AppTest.from_function(app_script, args=(failed_path,)).run()
    assert not app.exception
    rendered = _rendered(app)
    charts = app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    profile_failure = "Company profile evidence is unavailable"
    quarterly_failure = "Quarterly history could not be loaded"
    assert "Score request failed." not in rendered
    assert "75.0" not in rendered
    assert any(item.value == "Company score" for item in app.subheader)
    if failed_path == "chart":
        assert "Price: Unavailable" in rendered
        assert not charts
    else:
        assert "Price: Unavailable" not in rendered
        assert charts
    if failed_path == "profile":
        assert profile_failure in rendered
    else:
        assert profile_failure not in rendered
        assert "Market capitalization:" in rendered
    if failed_path == "quarterly":
        assert quarterly_failure in rendered
        assert "Revenue: 0" not in rendered
        assert "Revenue: 250" not in rendered
    else:
        assert quarterly_failure not in rendered
        assert "Revenue:" in rendered


def test_other_issuer_facts_are_not_rendered_when_profile_is_unavailable() -> None:
    def app_script() -> None:
        from datetime import date

        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.app.test_stock_detail import (
            _detail_chart,
            _evidence_result,
            _observation,
            _selection,
        )
        from tests.company_evidence_helpers import verified_association

        selected = verified_association(
            instrument_id="instrument-selected",
            listing_id="listing-selected",
        )
        other = verified_association(instrument_id="instrument-other", listing_id="listing-other")
        foreign_revenue = _observation(
            other,
            "revenue",
            date(2026, 3, 31),
            value=424242.0,
            origin="source_supplied",
            unit="currency",
            currency="USD",
        )
        foreign_cap = _observation(
            other,
            "market_capitalization",
            date(2026, 4, 2),
            value=777_000_000.0,
            origin="source_supplied",
            basis="unknown",
            unit="currency",
            currency="USD",
        )
        render_stock_detail(
            _selection(selected),  # type: ignore[arg-type]
            _detail_chart(selected.instrument_id),  # type: ignore[arg-type]
            scorecard=None,
            score_state="unavailable",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=_evidence_result(  # type: ignore[arg-type]
                other,
                (foreign_revenue, foreign_cap),
                state="complete",
            ),
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    rendered = _rendered(app)
    assert "Listing identity SYNTHETIC · NASDAQ · listing-selected" in rendered
    assert "424,242" not in rendered
    assert "777,000,000" not in rendered
    assert "Market capitalization: Unavailable" in rendered
    assert "does not match the selected listing" in rendered
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")


def test_reviewed_association_requests_eight_quarters_without_research_action(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import market_leadership.bootstrap as bootstrap

    monkeypatch.setattr(
        bootstrap, "load_selected_company_evidence", bootstrap.load_selected_company_evidence
    )

    def app_script(evidence_root: str) -> None:
        from datetime import date
        from pathlib import Path

        import streamlit as st

        import market_leadership.bootstrap as bootstrap
        from market_data.company_evidence import CompanyEvidenceFiles
        from market_leadership.config import Settings
        from market_leadership.ui.components.company_evidence import (
            render_company_evidence_controls,
        )
        from tests.company_evidence_helpers import (
            financial_assessment,
            research_assessment,
            verified_association,
        )

        recorded: list[tuple[str, int]] = []

        def fake_load(request: object, _snapshot: object) -> None:
            recorded.append((request.scope, request.history_window))  # type: ignore[attr-defined]
            return None

        bootstrap.load_selected_company_evidence = fake_load  # type: ignore[assignment]
        root = Path(evidence_root)
        association = verified_association()
        store = CompanyEvidenceFiles(root)
        store.save_association(association, expected_revision=None)
        store.save_source_assessment(financial_assessment(), expected_revision=None)
        store.save_source_assessment(research_assessment(), expected_revision=None)
        settings = Settings(
            default_provider="yfinance",
            massive_available=False,
            market_data_cache_path=str(root / "cache"),
            source_cache_path=str(root / "source"),
            provider_ids=("yfinance",),
            provider_priorities=(),
            retry_limit=2,
            company_evidence_root=str(root),
        )
        render_company_evidence_controls(
            None,  # type: ignore[arg-type]
            settings,
            instrument_id=association.instrument_id,
            listing_id=association.listing_id,
            region_id=association.region_id,
            as_of=date(2026, 4, 2),
            state_prefix="test.evidence.",
        )
        st.session_state["recorded_evidence_requests"] = recorded

    app = AppTest.from_function(app_script, args=(str(tmp_path),)).run()
    assert not app.exception, app.exception
    assert app.session_state["recorded_evidence_requests"] == [("financial", 8)]
    assert any(
        button.label == "Load stored business and moat claims" for button in app.button
    ) or any("Choose a reviewed disclosure source" in item.value for item in app.info)


def test_failed_current_fundamentals_do_not_fall_back_to_archive_and_can_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import market_leadership.bootstrap as bootstrap

    monkeypatch.setattr(
        bootstrap, "load_selected_company_evidence", bootstrap.load_selected_company_evidence
    )

    def app_script(evidence_root: str) -> None:
        from datetime import UTC, datetime
        from pathlib import Path

        import streamlit as st

        import market_leadership.bootstrap as bootstrap
        from market_data.company_evidence import CompanyEvidenceFiles
        from market_data.domain.company_evidence import CompanyEvidenceOutcome
        from market_leadership.application.load_company_evidence import CompanyEvidenceLoadResult
        from market_leadership.config import Settings
        from market_leadership.ui.components.company_evidence import (
            render_company_evidence_controls,
        )
        from tests.company_evidence_helpers import financial_assessment, verified_association

        root = Path(evidence_root)
        association = verified_association()
        store = CompanyEvidenceFiles(root)
        if not (root / "initialized").exists():
            store.save_association(association, expected_revision=None)
            store.save_source_assessment(financial_assessment(), expected_revision=None)
            (root / "initialized").touch()
        settings = Settings(
            default_provider="yfinance",
            massive_available=False,
            market_data_cache_path=str(root / "cache"),
            source_cache_path=str(root / "source"),
            provider_ids=("yfinance",),
            provider_priorities=(),
            retry_limit=2,
            company_evidence_root=str(root),
        )

        def fake_load(request, _snapshot):
            st.session_state.setdefault("requests", []).append((request.mode, request.refresh))
            now = datetime.now(UTC)
            outcome = CompanyEvidenceOutcome(
                "error", (), (), ("Provider failed",), now, now, now
            )
            return CompanyEvidenceLoadResult(association, outcome, None)

        bootstrap.load_selected_company_evidence = fake_load
        result, _, retry, _ = render_company_evidence_controls(
            None,  # type: ignore[arg-type]
            settings,
            instrument_id=association.instrument_id,
            listing_id=association.listing_id,
            region_id=association.region_id,
            as_of=datetime.now(UTC).date(),
            state_prefix="test.evidence.",
        )
        if result:
            st.write(result.outcome.failures[0])
        if retry:
            st.button("Retry", on_click=retry)

    app = AppTest.from_function(app_script, args=(str(tmp_path),)).run()
    assert not app.exception
    app.run()
    assert app.session_state["requests"] == [("current", False)]
    assert "Provider failed" in _rendered(app)
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["requests"] == [("current", False), ("current", True)]


def test_derived_and_valuation_display_keeps_period_origin_and_snapshot_labels() -> None:
    def app_script() -> None:
        from datetime import date

        from market_leadership.ui.components.stock_detail import render_stock_detail
        from tests.app.test_stock_detail import (
            _detail_chart,
            _evidence_result,
            _observation,
            _peer_scorecard,
            _selection,
        )
        from tests.company_evidence_helpers import verified_association

        association = verified_association()
        period = date(2026, 3, 31)
        snapshot_date = date(2026, 4, 2)
        derived = (
            ("sales_yoy", 0.12, "available", None),
            ("eps_yoy", None, "insufficient", "Prior diluted EPS is not positive"),
            ("gross_margin", 0.4, "available", None),
            ("operating_margin", 0.1, "available", None),
            ("net_margin", 0.05, "available", None),
            ("cash_conversion", 1.2, "available", None),
            ("fcf_margin", 0.08, "available", None),
            ("current_ratio", 1.5, "available", None),
            ("debt_to_equity", 0.8, "available", None),
            ("roce", 0.2, "available", None),
            ("roe", None, "insufficient", "Opening equity is unavailable"),
        )
        observations = [
            _observation(
                association,
                key,
                period,
                value=value,
                state=state,
                reason=reason,
                unit="ratio",
            )
            for key, value, state, reason in derived
        ]
        observations.append(
            _observation(
                association,
                "revenue",
                period,
                value=100.0,
                origin="source_supplied",
                unit="currency",
                currency="USD",
            )
        )
        valuations = (
            ("price_to_earnings", 22.5, "available"),
            ("price_to_sales", 4.0, "available"),
            ("ev_ebitda", 11.0, "available"),
            ("fcf_yield", 0.03, "available"),
        )
        for key, value, state in valuations:
            observations.append(
                _observation(
                    association,
                    key,
                    snapshot_date,
                    value=value,
                    state=state,
                    basis="unknown",
                    unit="ratio",
                )
            )
        observations.append(
            _observation(
                association,
                "price_to_earnings",
                period,
                value=99.0,
                basis="quarterly",
                unit="ratio",
            )
        )
        render_stock_detail(
            _selection(association),  # type: ignore[arg-type]
            _detail_chart(association.instrument_id),  # type: ignore[arg-type]
            scorecard=_peer_scorecard(association.instrument_id),  # type: ignore[arg-type]
            score_state="available",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=_evidence_result(  # type: ignore[arg-type]
                association, tuple(observations), state="complete"
            ),
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception, app.exception
    lines = [item.value for item in app.markdown]
    rendered = _rendered(app)

    def line_for(label: str) -> str:
        matches = [item for item in lines if item.startswith(label)]
        assert matches, f"{label} missing from {lines}"
        return matches[0]

    for label in (
        "Revenue YoY",
        "Gross margin",
        "Operating margin",
        "Net margin",
        "Cash conversion",
        "FCF margin",
        "Current ratio",
        "Debt-to-equity",
        "ROCE",
    ):
        line = line_for(f"{label}:")
        assert "2026-03-31" in line
        assert "Derived" in line
    eps_line = line_for("Diluted EPS YoY:")
    assert "Unavailable" in eps_line
    assert "Insufficient evidence" in eps_line
    assert "2026-03-31" in eps_line
    roe_line = line_for("Return on equity:")
    assert "Unavailable" in roe_line
    assert "2026-03-31" in roe_line
    quarter_lines = [
        item for item in lines if item.startswith("Revenue:") or "Quarter ended" in item
    ]
    assert all("P/E" not in item and "EV/EBITDA" not in item for item in quarter_lines)
    assert "99.00x" not in rendered and "99.0x" not in rendered
    for label in ("P/E:", "P/S:", "EV/EBITDA:", "FCF yield:"):
        line = line_for(label)
        assert "dated snapshot 2026-04-02" in line
        assert "Derived" in line
    assert "3.0%" in line_for("FCF yield:")
    assert any(item.value == "Company score" for item in app.subheader)
    assert "Peer scorecard" not in rendered
    assert "75.0" not in rendered
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")


def test_fundamental_summary_shows_latest_value_and_insufficient_reason() -> None:
    def app_script() -> None:
        from datetime import date

        from market_leadership.ui.components.stock_detail import _render_fundamental_summary
        from tests.app.test_stock_detail import _evidence_result, _observation, _selection
        from tests.company_evidence_helpers import verified_association

        association = verified_association()
        observations = (
            _observation(
                association, "gross_margin", date(2026, 3, 31), value=0.4, unit="ratio"
            ),
            _observation(
                association,
                "gross_margin",
                date(2026, 6, 30),
                value=None,
                state="insufficient",
                reason="Current revenue is unavailable",
                unit="ratio",
            ),
            _observation(
                association, "cash_conversion", date(2026, 6, 30), value=1.2, unit="ratio"
            ),
        )
        _render_fundamental_summary(
            _selection(association),  # type: ignore[arg-type]
            _evidence_result(association, observations),  # type: ignore[arg-type]
        )

    app = AppTest.from_function(app_script).run()
    assert not app.exception
    rendered = _rendered(app)
    assert any(item.value == "Fundamentals" for item in app.subheader)
    assert "Current revenue is unavailable" in rendered
    assert "120.0%" in rendered
    assert "2026-06-30" in rendered
    assert "40.0%" not in rendered


def test_stock_detail_loads_company_profile_and_financial_fundamentals(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    from dataclasses import replace
    from datetime import UTC, datetime

    from market_data.company_evidence import CompanyEvidenceFiles
    from market_data.domain.fundamentals import FinancialQuarter, FundamentalBundle
    from market_leadership.config import load_settings
    from market_leadership.infrastructure.yfinance_fundamentals import BusinessProfile
    from market_leadership.ui.cache import load_catalog_snapshot
    from market_leadership.ui.components.business_description import _cached_business_profile
    from tests.company_evidence_helpers import financial_assessment, verified_association

    _cached_business_profile.clear()
    app = _run_app(monkeypatch, catalog_release)
    settings = load_settings()
    snapshot = load_catalog_snapshot(settings.catalog_manifest_path)
    today = datetime.now(UTC).date()
    listing = snapshot.listing_for_instrument(
        "US", "instrument-aaa", today, listing_id="test-listing-1"
    ).listing
    assert listing is not None
    association = verified_association(
        instrument_id=listing.instrument_id, listing_id=listing.listing_id,
        provider_symbol=listing.provider_symbol or "", exchange=listing.exchange or "",
        catalog_revision=snapshot.catalog_revision,
    )
    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))
    store.save_association(association, expected_revision=None)
    assessment = financial_assessment()
    store.save_source_assessment(
        replace(
            assessment,
            allowed_uses=(*assessment.allowed_uses, "raw_retention", "derived_use"),
            structured_capabilities=("business-description",),
        ),
        expected_revision=None,
    )
    profile_calls: list[str] = []
    financial_calls: list[str] = []

    def profile(symbol, *, retry_limit):
        del retry_limit
        profile_calls.append(symbol)
        return BusinessProfile(
            symbol, "Synthetic cloud services company.", datetime.now(UTC),
            None, None, "issuer.example",
        )

    def financial(request, **_kwargs):
        financial_calls.append(request.symbol)
        return FundamentalBundle(
            symbol=request.symbol, provider_id="yfinance", fetched_at=datetime.now(UTC),
            currency="USD", trading_currency="USD",
            income=(
                FinancialQuarter(
                    date(2025, 12, 31),
                    (("revenue", 200.0), ("gross_profit", 100.0), ("net_income", 20.0)),
                ),
                FinancialQuarter(date(2025, 9, 30), (("revenue", 170.0),)),
                FinancialQuarter(date(2025, 6, 30), (("revenue", 150.0),)),
                FinancialQuarter(date(2025, 3, 31), (("revenue", 130.0),)),
                FinancialQuarter(date(2024, 12, 31), (("revenue", 100.0),)),
            ),
            cash=(
                FinancialQuarter(date(2025, 12, 31), (("ocf", 30.0), ("fcf", 25.0))),
            ),
            balance=(), profile_state="available", profile_domain="issuer.example",
            market_cap=1_200_000_000.0, market_cap_as_of=today,
        )

    monkeypatch.setattr(
        "market_leadership.ui.components.business_description.read_business_profile", profile
    )
    monkeypatch.setattr("market_leadership.bootstrap.load_company_financial_bundle", financial)
    app = _select_stock(_select_cloud_industry(app), "instrument-aaa")

    assert not app.exception
    assert profile_calls == ["AAA"]
    assert financial_calls == ["AAA"]
    assert any("Synthetic cloud services company." in item.value for item in app.text)
    rendered = _rendered(app)
    assert "Market capitalization: 1,200,000,000 USD" in rendered
    assert "50.0%" in rendered
    assert "100.0%" in rendered
    assert "150.0%" in rendered
    for label in ("Quality", "Growth", "Cash flow"):
        assert label in rendered
    assert "yfinance" in rendered


def test_company_score_reading_shows_components_and_does_not_copy_reference_site() -> None:
    from tests.company_evidence_helpers import verified_association

    association = verified_association(instrument_id="instrument", listing_id="listing")
    evidence = _evidence_result(
        association,
        (
            _observation(association, "gross_margin", date(2026, 3, 31), value=0.70),
            _observation(association, "operating_margin", date(2026, 3, 31), value=0.10),
        ),
        state="complete",
    )

    def app_script(evidence) -> None:
        from datetime import date

        import pandas as pd

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        history = pd.DataFrame(
            {"close": [10.0, 11.0], "volume": [100.0, 110.0]},
            index=pd.date_range("2026-03-30", periods=2),
        )
        member = MembershipEntry(
            "instrument",
            "company",
            "AAA",
            "Alpha",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        render_stock_detail(
            member,
            build_stock_chart_evidence("instrument", history, as_of=date(2026, 4, 2)),
            scorecard=None,
            score_state="unavailable",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=evidence,
        )

    app = AppTest.from_function(app_script, args=(evidence,)).run()
    assert not app.exception
    rendered = _rendered(app)
    assert (
        "Gross margin 70.0% · percent · 2026-03-31 · 0% scores 0; 70% scores full points"
        in rendered
    )
    assert (
        "Operating margin 10.0% · percent · 2026-03-31 · 0% scores 0; 30% scores full points"
        in rendered
    )
    assert "1 of 4 facts" in rendered or "2 of 4 facts" in rendered
    assert "not a recommendation" in rendered
    for forbidden in ("Simply Wall St", "Snowflake", "Start your free trial", "mascot"):
        assert forbidden.lower() not in rendered.lower()


def test_score_history_is_beside_the_score_and_not_on_the_price_chart() -> None:
    from tests.company_evidence_helpers import verified_association

    association = verified_association(instrument_id="instrument", listing_id="listing")
    evidence = _evidence_result(
        association,
        (_observation(association, "gross_margin", date(2026, 3, 31), value=0.70),),
        state="complete",
    )

    def app_script(evidence) -> None:
        from datetime import date

        import pandas as pd

        from market_data.domain.stock_chart import build_stock_chart_evidence
        from market_data.domain.stock_selection import MembershipEntry
        from market_leadership.ui.components.stock_detail import render_stock_detail

        history = pd.DataFrame(
            {"close": [10.0, 11.0], "volume": [100.0, 110.0]},
            index=pd.date_range("2026-03-30", periods=2),
        )
        member = MembershipEntry(
            "instrument",
            "company",
            "AAA",
            "Alpha",
            "NASDAQ",
            "USD",
            "sector",
            "Sector",
            "industry",
            "Industry",
            date(2020, 1, 1),
            None,
        )
        render_stock_detail(
            member,
            build_stock_chart_evidence("instrument", history, as_of=date(2026, 4, 2)),
            scorecard=None,
            score_state="unavailable",
            score_reason=None,
            dark_mode=False,
            on_return=lambda: None,
            financial_evidence=evidence,
            widget_key_prefix="test.stock_detail.",
        )

    app = AppTest.from_function(app_script, args=(evidence,)).run()
    assert not app.exception
    rendered = _rendered(app)
    assert "Score history" in rendered
    assert "2026-03-31:" in rendered
    assert "Change: unavailable" in rendered
    host = next(
        element
        for element in app.get("container")
        if getattr(element, "key", None) == "test_stock_detail_price_chart_host"
    )
    assert "Score history" not in _block_text(host)
    assert "Change:" not in _block_text(host)
