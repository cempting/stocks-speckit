from pathlib import Path

import pytest

from tests.app.test_sector_stock_explorer import PREFIX, _run, _select_industry


def test_empty_industry_shows_technical_unavailable(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    app = _run(monkeypatch, catalog_release)
    app.button(PREFIX + "sector_tape_select_test-sector").click().run(timeout=20)
    _select_industry(app, PREFIX, "test-empty").run(timeout=20)
    assert not app.exception
    assert any(item.value == "Technical score" for item in app.subheader)
    assert any("no active stock memberships" in item.value for item in app.info)
