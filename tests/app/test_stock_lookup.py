import csv
import json
from copy import deepcopy
from dataclasses import replace
from datetime import date
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

from market_data.domain.catalog import Scope
from market_data.domain.stock_chart import stock_detail_history_lookback_days
from market_leadership.application.ports import PriceRequestContext, UserPriceRequestContext
from tests.fixtures.catalogs.ui import configure_ui, edit_csv, publish_entry
from tests.membership_helpers import build_v2_release, membership_fixture

ROOT = Path(__file__).parents[2]
LOOKUP_PREFIX = "market_leadership.stock_lookup."


def _run_lookup(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
    *,
    include_canada: bool = False,
) -> tuple[AppTest, list[tuple[str, ...]], list[str], list[str]]:
    manifest = build_v2_release(
        catalog_release,
        tmp_path / "catalog-v2",
        membership_fixture(deep_levels=4),
    )
    if include_canada:
        _add_canada_region(manifest)
    provider_calls = configure_ui(monkeypatch, manifest)
    history_calls: list[str] = []
    evidence_calls: list[str] = []

    def load_selected_history(*_args, **_kwargs):
        history_calls.append("selected history")
        return SimpleNamespace(series=())

    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_selected_history,
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.load_selected_company_evidence",
        lambda *_args, **_kwargs: evidence_calls.append("company evidence"),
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
    return (
        AppTest.from_file(
            ROOT / "src/market_leadership/ui/workflows/stock_lookup.py"
        ).run(timeout=20),
        provider_calls,
        history_calls,
        evidence_calls,
    )


def _add_canada_region(manifest: Path) -> None:
    document = json.loads(manifest.read_text())
    canada = deepcopy(document["regions"][0])
    canada.update(region_id="CA", name="Test Canada")
    document["regions"].append(canada)
    for artifact in tuple(document["artifacts"]):
        if artifact["role"] == "audit":
            continue
        source = manifest.parent / artifact["path"]
        with source.open(newline="") as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = list(reader)
        assert fields
        target = manifest.parent / f"canada-{artifact['role']}.csv"
        with target.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            if artifact["role"] == "hierarchy":
                writer.writerow(
                    dict(
                        rows[0],
                        RegionId="CA",
                        NodeId="ca-sector",
                        SectorId="ca-sector",
                        Name="Canadian sector",
                    )
                )
        document["artifacts"].append(
            dict(
                artifact,
                artifact_id=f"canada-{artifact['role']}",
                region_id="CA",
                path=target.name,
                row_count=1 if artifact["role"] == "hierarchy" else 0,
                sha256=sha256(target.read_bytes()).hexdigest(),
            )
        )
    manifest.write_text(json.dumps(document))
    publish_entry(manifest)


def test_lookup_requires_explicit_identity_and_listing_before_automatic_loading(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, provider_calls, history_calls, evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    assert not any(widget.label == "Stocks per page" for widget in app.selectbox)
    assert not any(button.label in {"Previous", "Next"} for button in app.button)
    assert not history_calls
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)

    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    assert any("share-class-a" in option for option in instrument_picker.options)
    assert any("share-class-b" in option for option in instrument_picker.options)
    assert instrument_picker.value is None

    selected_option = next(
        option for option in instrument_picker.options if "share-class-b" in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    assert listing_picker.value is None
    assert listing_picker.options
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    provider_calls.clear()
    history_calls.clear()
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)

    assert not app.exception
    assert not any(widget.label == "Stocks per page" for widget in app.selectbox)
    assert any("share-class-b" in item.value for item in app.caption)
    assert history_calls == ["selected history"]
    assert provider_calls
    assert all(call and all(isinstance(symbol, str) for symbol in call) for call in provider_calls)
    assert evidence_calls == []


@pytest.mark.parametrize("context_kind", ["user_set", "wrong_listing"])
def test_lookup_rejects_nonmatching_price_context_before_loading_history(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
    context_kind: str,
) -> None:
    from market_leadership.bootstrap import resolve_price_contexts

    app, _provider_calls, history_calls, _evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )

    def resolve_incorrect_context(*args, **kwargs):
        context = resolve_price_contexts(*args, **kwargs)[0]
        assert isinstance(context, PriceRequestContext)
        if context_kind == "user_set":
            assert context.listing.provider_symbol is not None
            return (
                UserPriceRequestContext(
                    scope=Scope("US", "TEST_CLASSIFICATION", "TEST_VERSION"),
                    node_id="test-cloud",
                    symbol=context.listing.provider_symbol,
                    effective_from=date(2020, 1, 1),
                    as_of=kwargs["as_of"],
                    mapping_revision=context.mapping_revision,
                    intended_uses=context.intended_uses,
                ),
            )
        return (replace(context, listing=replace(context.listing, listing_id="different")),)

    monkeypatch.setattr(
        "market_leadership.bootstrap.resolve_price_contexts", resolve_incorrect_context
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.load_authorized_industry_medians", lambda *_a, **_kw: None
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    instrument_picker.select(
        next(option for option in instrument_picker.options if "share-class-b" in option)
    ).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    history_calls.clear()
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)

    assert not app.exception
    assert history_calls == []
    assert any(
        "Price listing does not match the selected listing" in item.value for item in app.error
    )


def test_detail_open_automatically_loads_history_and_peer_score_once(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, _provider_calls, history_calls, evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    score_calls: list[tuple[str, date]] = []

    def score_selected_stock(_snapshot, *, instrument_id, as_of, **_kwargs):
        score_calls.append((instrument_id, as_of))
        return SimpleNamespace(
            score=None,
            context=None,
            state="unavailable",
            reason="Controlled test score evidence.",
            comparison_label=None,
            fallback_reason=None,
        )

    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_selected_stock",
        score_selected_stock,
        raising=False,
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(
        option for option in instrument_picker.options if "share-class-b" in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)

    assert not app.exception
    assert history_calls == ["selected history"]
    assert score_calls == []
    assert any(item.value == "Company score" for item in app.subheader)
    assert evidence_calls == []
    assert not any(button.key == LOOKUP_PREFIX + "load_lookup_history" for button in app.button)

    app.run(timeout=20)

    assert not app.exception
    assert history_calls == ["selected history"]
    assert score_calls == []
    assert evidence_calls == []


def test_lookup_history_failure_does_not_skip_peer_score_request(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, _provider_calls, _history_calls, _evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    score_calls: list[tuple[str, date]] = []

    def fail_history(*_args, **_kwargs):
        raise ValueError("controlled history failure")

    def score_selected_stock(_snapshot, *, instrument_id, as_of, **_kwargs):
        score_calls.append((instrument_id, as_of))
        raise AssertionError("Find a stock must not call score_selected_stock")

    def find_association(_self, **kwargs):
        from tests.company_evidence_helpers import verified_association

        return verified_association(
            instrument_id=kwargs["instrument_id"],
            listing_id=kwargs["listing_id"],
        )

    def load_evidence(request, _snapshot):
        from tests.app.test_stock_detail import _evidence_result, _observation

        association = request.association
        return _evidence_result(
            association,
            (
                _observation(
                    association,
                    "gross_margin",
                    date(2026, 3, 31),
                    value=0.70,
                ),
            ),
            state="complete",
        )

    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        fail_history,
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_selected_stock",
        score_selected_stock,
        raising=False,
    )
    monkeypatch.setattr(
        "market_data.company_evidence.CompanyEvidenceFiles.find_active_association",
        find_association,
    )
    from tests.company_evidence_helpers import financial_assessment, price_assessment

    monkeypatch.setattr(
        "market_data.company_evidence.CompanyEvidenceFiles.list_source_assessments",
        lambda _self: (financial_assessment(), price_assessment()),
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.load_selected_company_evidence",
        load_evidence,
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(
        option for option in instrument_picker.options if "share-class-b" in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)

    assert not app.exception
    assert any("controlled history failure" in item.value for item in app.error)
    assert score_calls == []
    rendered = "\n".join(item.value for item in (*app.markdown, *app.caption))
    assert "Company score" in rendered or any(
        item.value == "Company score" for item in app.subheader
    )
    assert "Gross margin 70.0%" in rendered


def test_selected_chart_range_automatically_expands_and_reuses_history_coverage(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, _provider_calls, _history_calls, _evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    lookbacks: list[int] = []

    def load_history(*_args, **kwargs):
        lookbacks.append((kwargs["as_of"] - kwargs["start"]).days)
        return SimpleNamespace(series=())

    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        load_history,
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(
        option for option in instrument_picker.options if "share-class-b" in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)

    as_of = app.date_input(LOOKUP_PREFIX + "as_of").value
    expected_default_lookback = stock_detail_history_lookback_days(as_of, "6m")
    expected_lookback = stock_detail_history_lookback_days(as_of, "24m")
    assert lookbacks == [expected_default_lookback]

    range_key = LOOKUP_PREFIX + "detail.chart_range"
    app.selectbox(range_key).select("24m").run(timeout=20)

    assert not app.exception
    assert lookbacks == [expected_default_lookback, expected_lookback]

    app.selectbox(range_key).select("1m").run(timeout=20)
    assert not app.exception
    assert lookbacks == [expected_default_lookback, expected_lookback]


def test_changing_as_of_date_clears_selected_lookup_context(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, _provider_calls, _history_calls, _evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(
        option for option in instrument_picker.options if "share-class-b" in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)
    assert app.session_state[LOOKUP_PREFIX + "lookup_open"] is True

    app.date_input(LOOKUP_PREFIX + "as_of").set_value(date(2026, 10, 1)).run(timeout=20)

    assert not app.exception
    assert LOOKUP_PREFIX + "lookup_open" not in app.session_state
    assert LOOKUP_PREFIX + "lookup_history" not in app.session_state
    assert app.selectbox(LOOKUP_PREFIX + "lookup_instrument").value is None


def test_changing_region_clears_selected_lookup_and_history_state(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, _provider_calls, history_calls, _evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path, include_canada=True
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(
        option for option in instrument_picker.options if "share-class-b" in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)
    assert history_calls == ["selected history"]

    app.selectbox(LOOKUP_PREFIX + "region").select("Test Canada").run(timeout=20)

    assert not app.exception
    assert LOOKUP_PREFIX + "lookup_open" not in app.session_state
    assert LOOKUP_PREFIX + "lookup_history" not in app.session_state
    assert LOOKUP_PREFIX + "lookup_instrument" not in app.session_state
    assert any("No retained stock identity matches" in item.value for item in app.info)


def test_catalog_revision_change_clears_selected_lookup_and_history_state(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, _provider_calls, history_calls, _evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("share-class").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(
        option for option in instrument_picker.options if "share-class-b" in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    listing_picker = app.selectbox(LOOKUP_PREFIX + "lookup_listing")
    listing_picker.select(listing_picker.options[0]).run(timeout=20)
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)
    assert history_calls == ["selected history"]

    manifest = tmp_path / "catalog-v2" / "manifest.json"
    edit_csv(manifest, "hierarchy", lambda rows: rows[0].update(Name="Revised sector"))
    publish_entry(manifest)
    app.run(timeout=20)

    assert not app.exception
    assert LOOKUP_PREFIX + "lookup_open" not in app.session_state
    assert LOOKUP_PREFIX + "lookup_history" not in app.session_state
    assert app.selectbox(LOOKUP_PREFIX + "lookup_instrument").value is None


@pytest.mark.parametrize(
    ("query", "instrument_id"),
    [
        ("unassigned", "unassigned"),
        ("unverified-listing", "unverified-listing"),
    ],
)
def test_lookup_opens_without_a_verified_listing_or_remote_prefetch(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
    query: str,
    instrument_id: str,
) -> None:
    app, provider_calls, history_calls, evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value(query).run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(
        option for option in instrument_picker.options if instrument_id in option
    )
    instrument_picker.select(selected_option).run(timeout=20)
    assert not any(
        item.key == LOOKUP_PREFIX + "lookup_listing" for item in app.selectbox
    )
    provider_calls.clear()
    history_calls.clear()
    app.button(LOOKUP_PREFIX + "open_lookup").click().run(timeout=20)

    assert not app.exception
    assert any(instrument_id in item.value for item in app.caption)
    assert any(
        "No verified listing is active" in item.value for item in app.info
    )
    assert provider_calls == []
    assert history_calls == []
    assert evidence_calls == []


def test_no_match_clears_the_previous_lookup_selection(
    monkeypatch: pytest.MonkeyPatch,
    catalog_release: Path,
    tmp_path: Path,
) -> None:
    app, _provider_calls, _history_calls, _evidence_calls = _run_lookup(
        monkeypatch, catalog_release, tmp_path
    )
    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("unassigned").run(timeout=20)
    instrument_picker = app.selectbox(LOOKUP_PREFIX + "lookup_instrument")
    selected_option = next(option for option in instrument_picker.options if "unassigned" in option)
    instrument_picker.select(selected_option).run(timeout=20)

    app.text_input(LOOKUP_PREFIX + "lookup_query").set_value("no-such-retained-stock").run(
        timeout=20
    )

    assert not app.exception
    assert any("No retained stock identity matches" in item.value for item in app.info)
    assert LOOKUP_PREFIX + "lookup_instrument" not in app.session_state
