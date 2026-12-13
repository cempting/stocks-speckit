from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

from market_leadership.infrastructure.industry_etf_overrides import IndustryEtfOverrideStore
from tests.fixtures.catalogs.ui import configure_ui, detail_release

APP = Path(__file__).parents[2] / "src/market_leadership/ui/workflows/discovery_page.py"
PREFIX = "market_leadership.progressive_discovery."
OVERRIDE_KEY = "industry_etf_override.industry.US.TEST_CLASSIFICATION.TEST_VERSION."


def _button(app: AppTest, label: str):
    return next(button for button in app.button if button.label == label)


def test_user_can_save_use_and_remove_uncatalogued_etf(monkeypatch, catalog_release):
    calls = configure_ui(monkeypatch, catalog_release)
    app = AppTest.from_file(APP).run(timeout=20)
    app.button(PREFIX + "sector_tape_select_test-sector").click().run(timeout=20)
    app.selectbox(OVERRIDE_KEY + "test-sector").select("test-cloud").run(timeout=20)
    app.text_input[0].input("xbi")
    next(widget for widget in app.date_input if widget.label == "Effective from").set_value(
        date(2020, 2, 1)
    )
    _button(app, "Save ETF").click().run(timeout=20)

    assert not app.exception
    assert any("XBI" in call for call in calls)
    assert "USER SET" in app.button(PREFIX + "industry_tape_select_test-cloud").label
    store = IndustryEtfOverrideStore(catalog_release.parent / "etf-overrides.json")
    assert [(item.node_id, item.symbol) for item in store.load()] == [("test-cloud", "XBI")]

    app.date_input(key=PREFIX + "as_of").set_value(date(2020, 1, 15)).run(timeout=20)
    assert not app.exception
    assert "USER SET" not in app.button(PREFIX + "industry_tape_select_test-cloud").label

    app.date_input(key=PREFIX + "as_of").set_value(date(2026, 10, 23)).run(timeout=20)
    assert "USER SET" in app.button(PREFIX + "industry_tape_select_test-cloud").label
    _button(app, "Remove user-set ETF").click().run(timeout=20)
    assert not app.exception
    assert store.load() == ()
    assert "USER SET" not in app.button(PREFIX + "industry_tape_select_test-cloud").label


def test_etf_editor_filters_by_selected_sector_and_resets_selection(monkeypatch, catalog_release):
    configure_ui(monkeypatch, detail_release(catalog_release))
    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception
    assert any("Select a sector" in item.value for item in app.info)
    assert not any(item.label == "Industry to map" for item in app.selectbox)

    app.button(PREFIX + "sector_tape_select_test-technology").click().run(timeout=30)
    technology = app.selectbox(OVERRIDE_KEY + "test-technology")
    assert any("test-cloud" in option for option in technology.options)
    assert any("test-specialist" in option for option in technology.options)
    assert not any("test-hardware" in option for option in technology.options)
    technology.select("test-cloud").run(timeout=30)
    assert app.text_input

    app.button(PREFIX + "breadcrumb_sectors").click().run(timeout=30)
    assert not any(item.label == "Industry to map" for item in app.selectbox)
    app.button(PREFIX + "sector_tape_select_test-financials").click().run(timeout=30)
    financials = app.selectbox(OVERRIDE_KEY + "test-financials")
    assert any("test-hardware" in option for option in financials.options)
    assert not any("test-cloud" in option for option in financials.options)
    assert financials.value is None
    assert not app.text_input
    assert not app.exception

    app.button(PREFIX + "industry_tape_select_test-hardware").click().run(timeout=30)
    financials = app.selectbox(OVERRIDE_KEY + "test-financials")
    assert any("test-hardware" in option for option in financials.options)
    assert not any("test-cloud" in option for option in financials.options)
    assert not app.exception
