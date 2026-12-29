from dataclasses import replace
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from market_data.company_evidence import CompanyEvidenceFiles
from market_leadership.ui.components.fundamental_sorting import FundamentalSortValue
from tests.app.test_discovery import TechnicalFilterProvider
from tests.company_evidence_helpers import financial_assessment, verified_association
from tests.fixtures.catalogs.ui import configure_pagination_ui

ROOT = Path(__file__).parents[2]
PREFIX = "market_leadership.progressive_discovery."


def _app_with_fake_sort_values(monkeypatch: pytest.MonkeyPatch, manifest: Path, count: int):
    history_calls, _ = configure_pagination_ui(monkeypatch, manifest, count)
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *_args, **_kwargs: TechnicalFilterProvider(history_calls),
    )
    assessment = financial_assessment()
    approved = replace(assessment, allowed_uses=(*assessment.allowed_uses, "derived_use"))
    store = CompanyEvidenceFiles(manifest.parent / "synthetic-company-evidence")
    store.save_source_assessment(approved, expected_revision=None)
    calls: list[str] = []

    def load(member, **_kwargs):
        calls.append(member.instrument_id)
        if member.listing is None:
            raise ValueError("No verified listing")
        index = int(member.instrument_id.rsplit("-", 1)[1])
        association = verified_association(
            instrument_id=member.instrument_id, listing_id=member.listing.listing_id
        )
        return FundamentalSortValue(
            member.instrument_id, association, "a" * 64, float(index + 1),
            None if index == 0 else float(min(index, 23)), float(index), float(index),
        )

    monkeypatch.setattr(
        "market_leadership.ui.components.fundamental_sorting.load_sort_value", load
    )
    def validate(*_args, **_kwargs):
        if store.load_source_assessment("yfinance", role="financial") != approved:
            raise PermissionError("Financial source permissions changed.")

    monkeypatch.setattr(
        "market_leadership.ui.components.fundamental_sorting.validate_sort_value", validate
    )
    app = AppTest.from_file(ROOT / "src/market_leadership/ui/workflows/discovery_page.py").run(
        timeout=30
    )
    app.button(PREFIX + "sector_tape_select_test-sector").click().run(timeout=30)
    app.button(PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30)
    return app, calls


def _stock_buttons(app: AppTest, key: str) -> list[str]:
    return [
        item.key.removeprefix(key)
        for item in app.button
        if item.key and item.key.startswith(key)
    ]


def test_fundamental_sort_is_opt_in_batched_and_applied_before_pagination(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    app, calls = _app_with_fake_sort_values(monkeypatch, catalog_release, 26)
    app.selectbox(PREFIX + "fundamental_sort").select("Quality").run(timeout=30)
    assert calls == []
    assert any("unloaded values remain unranked" in item.value for item in app.caption)

    app.button(PREFIX + "load_fundamental_batch").click().run(timeout=30)
    assert not app.exception
    assert len(calls) == 25
    assert any("25 of 26" in item.value for item in app.caption)
    first_page = _stock_buttons(app, PREFIX + "stock_tape_select_")
    assert first_page[:3] == ["page-stock-023", "page-stock-024", "page-stock-022"]
    assert "page-stock-000" not in first_page
    app.button(PREFIX + "page_next").click().run(timeout=30)
    second_page = _stock_buttons(app, PREFIX + "stock_tape_select_")
    assert second_page[-2:] == ["page-stock-000", "page-stock-025"]
    assert len(calls) == 25

    app.selectbox(PREFIX + "fundamental_direction").select("Lowest first").run(timeout=30)
    assert _stock_buttons(app, PREFIX + "stock_tape_select_")[:2] == [
        "page-stock-001", "page-stock-002"
    ]
    assert len(calls) == 25
    app.selectbox(PREFIX + "fundamental_direction").select("Highest first").run(timeout=30)
    for criterion in ("Market cap", "Growth", "Cash flow"):
        app.selectbox(PREFIX + "fundamental_sort").select(criterion).run(timeout=30)
        assert _stock_buttons(app, PREFIX + "stock_tape_select_")[0] == "page-stock-024"
    app.button(PREFIX + "load_fundamental_batch").click().run(timeout=30)
    assert len(calls) == 26
    assert any("1 unavailable" in item.value for item in app.caption)
    store = CompanyEvidenceFiles(catalog_release.parent / "synthetic-company-evidence")
    approved = store.load_source_assessment("yfinance", role="financial")
    store.save_source_assessment(
        replace(approved, status="revoked", allowed_uses=(), fingerprint="f" * 64),
        expected_revision=approved.fingerprint,
    )
    app.run(timeout=30)
    assert not app.exception
    assert any("26 unavailable" in item.value for item in app.caption)
    assert len(calls) == 26


def test_filtered_sort_preserves_selection_identity_without_refetch(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    app, calls = _app_with_fake_sort_values(monkeypatch, catalog_release, 4)
    app.selectbox(PREFIX + "fundamental_sort").select("Quality").run(timeout=30)
    app.button(PREFIX + "load_fundamental_batch").click().run(timeout=30)
    app.multiselect(PREFIX + "stock_filters").set_value(["Above 50 SMA"]).run(timeout=30)
    assert not app.exception
    keys = _stock_buttons(app, PREFIX + "filtered_stock_tape_select_")
    assert keys == ["page-stock-002", "page-stock-001", "page-stock-000"], (
        [item.value for item in app.caption], [item.value for item in app.info]
    )
    app.button(PREFIX + "filtered_stock_tape_select_page-stock-001").click().run(timeout=30)
    assert not app.exception
    assert app.session_state[PREFIX + "stock"] == "page-stock-001"
    assert len(calls) == 4
