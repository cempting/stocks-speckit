from datetime import UTC, datetime
from pathlib import Path

import pytest

from market_leadership.infrastructure.yfinance_fundamentals import BusinessProfile
from tests.app.test_sector_stock_explorer import PREFIX, _run, _stocks
from tests.app.test_stock_lookup import LOOKUP_PREFIX, _run_lookup


def _show_synthetic_description(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "market_leadership.ui.components.business_description.load_business_profile",
        lambda *_args, **kwargs: BusinessProfile(
            kwargs["listing"].provider_symbol,
            "Synthetic company activities.",
            datetime.now(UTC),
            None,
            None,
            "issuer.example",
        ),
    )
    monkeypatch.setattr(
        "market_leadership.ui.components.stock_resources.stock_resource_links",
        lambda _listing: (("Yahoo Finance", "https://finance.yahoo.com/quote/TEST/"),),
    )


def test_lookup_detail_shows_technical_score_without_changing_company_evidence(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path, tmp_path: Path
) -> None:
    _show_synthetic_description(monkeypatch)
    app, _, _, _ = _run_lookup(monkeypatch, catalog_release, tmp_path)
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    picker.select(next(item for item in picker.options if "share-class-b" in item)).run(timeout=20)
    listing = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing.select(listing.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)
    assert not app.exception
    assert any(item.value == "Technical score" for item in app.subheader)
    assert any(item.value == "Company score" for item in app.subheader)
    assert any("Synthetic company activities." in item.value for item in app.get("text"))
    assert any("Not a historical description" in item.value for item in app.caption)
    assert any("External research" in item.value for item in app.markdown)


def test_lookup_requires_industry_choice_for_multiple_memberships(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path, tmp_path: Path
) -> None:
    app, _, _, _ = _run_lookup(monkeypatch, catalog_release, tmp_path)
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    picker.select(next(item for item in picker.options if "share-class-a" in item)).run(timeout=20)
    listing = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing.select(listing.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)
    assert not app.exception
    industry = app.selectbox(LOOKUP_PREFIX + "detail.technical_industry")
    assert len(industry.options) > 1
    assert any("Choose a verified industry" in item.value for item in app.info)
    industry.select(industry.options[0]).run(timeout=20)
    assert not app.exception
    assert any(item.value == "Technical score" for item in app.subheader)


@pytest.mark.parametrize("dark_mode", [False, True])
def test_discovery_stock_detail_includes_technical_score(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path, dark_mode: bool
) -> None:
    _show_synthetic_description(monkeypatch)
    app = _stocks(_run(monkeypatch, catalog_release))
    app.session_state["dark_mode"] = dark_mode
    app.button(PREFIX + "stock_tape_select_test-stock-1").click().run(timeout=20)
    assert not app.exception
    assert any(item.value == "Technical score" for item in app.subheader)
    assert any(item.value == "Company score" for item in app.subheader)
    assert any("Synthetic company activities." in item.value for item in app.get("text"))
    assert any("External research" in item.value for item in app.markdown)
    theme = next(
        item.proto.body for item in app.get("html") if "--app-background:" in item.proto.body
    )
    assert f"--app-background: {'#111820' if dark_mode else '#f7f8f6'};" in theme
    assert '.stApp [data-testid="stLinkButton"] a[kind="secondary"]' in theme
    assert '.stApp [data-testid="stLinkButton"] a[kind="secondary"]:hover' in theme
