from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from market_data.catalog import load_release
from market_leadership.config import load_settings
from tests.company_evidence_helpers import price_assessment
from tests.contract.test_technical_assessment import _case
from tests.integration.test_catalog_workflows import edit_rows
from tests.support.technical_assessment_fixtures import daily_history


def _unavailable_app() -> None:
    from market_leadership.ui.components.technical_assessment import render_assessment_message

    render_assessment_message("No approved industry representation.")


def test_unavailable_assessment_is_explicit() -> None:
    app = AppTest.from_function(_unavailable_app).run()
    assert not app.exception
    assert any("Technical score" in heading.value for heading in app.subheader)
    assert any("No approved industry representation" in item.value for item in app.info)


def _stock_panel_app() -> None:
    from datetime import date

    import streamlit as st

    from market_leadership.ui.components.technical_assessment import render_technical_assessment

    render_technical_assessment(
        st.session_state["test_snapshot"],
        scope=st.session_state["test_scope"],
        industry_id="test-cloud",
        listing=st.session_state["test_listing"],
        settings=st.session_state["test_settings"],
        as_of=date(2026, 10, 23),
        widget_prefix="test.technical.",
    )


def test_current_authority_fences_cached_stock_panel(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    import market_leadership.ui.components.technical_assessment as panel

    def add_members(rows: list[dict[str, str]]) -> None:
        for number in range(4, 8):
            rows.append(
                dict(
                    rows[0], RowId=f"row-{number}", MembershipId=f"membership-{number}",
                    InstrumentId=f"stock-{number}", ListingId=f"listing-{number}",
                    Ticker=f"PEER_{number}", ProviderSymbol=f"PEER_{number}", SubIndustryId="",
                )
            )

    edit_rows(catalog_release, "stocks", add_members)
    snapshot = load_release(catalog_release)
    scope = snapshot.scope_on("US", date(2026, 10, 23))
    listing = next(
        row.listing
        for row in snapshot.members(scope, "test-cloud", date(2026, 10, 23))
        if row.instrument_id == "test-stock-1"
    )
    assert listing is not None
    calls: list[tuple[str, ...]] = []
    approved = True
    failing = False

    class Store:
        def __init__(self, _root: Path) -> None:
            pass

        def load_source_assessment(self, source_id: str, *, role: str):
            assert source_id == "yfinance" and role == "price"
            return price_assessment(status="approved" if approved else "revoked")

    class Provider:
        def __init__(self, *, retry_limit: int) -> None:
            pass

        def fetch_daily_history(self, symbols, *, start, end):
            calls.append(symbols)
            if failing:
                raise RuntimeError("controlled refresh failure")
            result = {}
            for symbol in symbols:
                frame = (
                    _case()[0] if symbol == "TEST_STOCK_1"
                    else daily_history(start=start.isoformat(), end=end.isoformat())
                )
                frame = frame.loc[
                    (frame.index.date >= start) & (frame.index.date <= end)
                ].copy()
                frame.attrs["source_id"] = "yfinance"
                result[symbol] = frame
            return result

    monkeypatch.setattr(panel, "CompanyEvidenceFiles", Store)
    monkeypatch.setattr(panel, "YFinanceProvider", Provider)
    monkeypatch.setattr(panel, "load_catalog_snapshot", lambda _path: snapshot)
    monkeypatch.setattr(panel, "latest_completed_us_session", lambda as_of: as_of)
    app = AppTest.from_function(_stock_panel_app)
    app.session_state["test_snapshot"] = snapshot
    app.session_state["test_scope"] = scope
    app.session_state["test_listing"] = listing
    app.session_state["test_settings"] = load_settings()
    app.run(timeout=20)
    assert not app.exception
    assert calls
    assert any("100/100" in item.value for item in app.markdown)
    assert any("Volume: 25/25" in item.value for item in app.markdown)
    first_calls = len(calls)
    app.run(timeout=20)
    assert not app.exception
    assert len(calls) == first_calls
    failing = True
    app.button("test.technical.technical_refresh").click().run(timeout=20)
    assert not app.exception
    assert any("controlled refresh failure" in item.value for item in app.info)
    assert not any("100/100" in item.value for item in app.markdown)
    after_failure = len(calls)
    approved = False
    app.run(timeout=20)
    assert not app.exception
    assert any("permission" in item.value for item in app.info)
    assert len(calls) == after_failure
