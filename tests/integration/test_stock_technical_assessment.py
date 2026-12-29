from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from market_data.catalog import load_release
from market_leadership.application.consolidation_windows import historical_industry_medians
from market_leadership.application.technical_assessment import (
    acquire_technical_assessment,
    assess_reviewed_history,
    with_price_authority,
)
from tests.company_evidence_helpers import price_assessment
from tests.contract.test_technical_assessment import _case
from tests.integration.test_catalog_workflows import edit_rows
from tests.integration.test_historical_consolidation import _histories, _Snapshot
from tests.support.technical_assessment_fixtures import daily_history


def test_acquisition_is_bounded_to_selected_listing_and_industry(catalog_release: Path) -> None:
    snapshot = load_release(catalog_release)
    as_of = date(2026, 10, 23)
    scope = snapshot.scope_on("US", as_of)
    listing = snapshot.members(scope, "test-cloud", as_of)[0].listing
    assert listing is not None
    requests = []

    def fetch(listings, *, start, end, membership_revision):
        requests.append((tuple(item.provider_symbol for item in listings), start, end))
        return {
            item.provider_symbol: daily_history(end="2026-10-23")
            for item in listings
        }

    result = acquire_technical_assessment(
        snapshot, scope=scope, industry_id="test-cloud", listing=listing,
        as_of=as_of, source_id="fixture", fetch_history=fetch,
    )
    assert result.assessment.total is None
    assert result.assessment.volume.state == "available"
    assert all(symbols == ("TEST_STOCK_1",) for symbols, _, _ in requests)
    assert all(end <= as_of and start >= date(2025, 3, 1) for _, start, end in requests)


def test_selected_stock_must_belong_to_exact_industry(catalog_release: Path) -> None:
    snapshot = load_release(catalog_release)
    as_of = date(2026, 10, 23)
    scope = snapshot.scope_on("US", as_of)
    listing = snapshot.members(scope, "test-hardware", as_of)[0].listing
    assert listing is not None
    with pytest.raises(ValueError, match="membership"):
        acquire_technical_assessment(
            snapshot, scope=scope, industry_id="test-cloud", listing=listing,
            as_of=as_of, source_id="fixture", fetch_history=lambda *a, **k: {},
        )


def test_real_reviewed_cohort_produces_a_score(catalog_release: Path) -> None:
    def add_members(rows: list[dict[str, str]]) -> None:
        original = rows[0]
        for number in range(4, 8):
            rows.append(
                dict(
                    original,
                    RowId=f"row-{number}",
                    MembershipId=f"membership-{number}",
                    InstrumentId=f"stock-{number}",
                    ListingId=f"listing-{number}",
                    Ticker=f"PEER_{number}",
                    ProviderSymbol=f"PEER_{number}",
                    SubIndustryId="",
                )
            )

    edit_rows(catalog_release, "stocks", add_members)
    snapshot = load_release(catalog_release)
    as_of = date(2026, 10, 23)
    scope = snapshot.scope_on("US", as_of)
    listing = next(
        row.listing for row in snapshot.members(scope, "test-cloud", as_of)
        if row.instrument_id == "test-stock-1"
    )
    assert listing is not None
    selected, _, _ = _case()

    def fetch(listings, *, start, end, membership_revision):
        return {
            item.provider_symbol: (
                selected if item.listing_id == listing.listing_id
                else daily_history(end="2026-10-23")
            )
            for item in listings
        }

    result = acquire_technical_assessment(
        snapshot, scope=scope, industry_id="test-cloud", listing=listing,
        as_of=as_of, source_id="fixture", fetch_history=fetch,
    )
    assert result.assessment.total == 100
    assert all(evidence.valid_counts["1m"] == 5 for evidence in result.peer_medians.values())


def test_price_authority_is_required_before_acquisition() -> None:
    called: list[bool] = []
    with pytest.raises(PermissionError, match="price-source"):
        with_price_authority(
            source_id="yfinance",
            checked_on=date(2026, 10, 23),
            catalog_revision="revision-1",
            load_revision=lambda: "revision-1",
            load_assessment=lambda: price_assessment(allowed_uses=("display",)),
            action=lambda: called.append(True),
        )
    assert not called


@pytest.mark.parametrize("changed", ["catalog", "permission"])
def test_authority_changes_discard_acquired_evidence(changed: str) -> None:
    state = {"revision": "revision-1", "denied": False}

    def acquire() -> str:
        if changed == "catalog":
            state["revision"] = "revision-2"
        else:
            state["denied"] = True
        return "evidence"

    with pytest.raises((PermissionError, ValueError), match="changed|price-source"):
        with_price_authority(
            source_id="yfinance",
            checked_on=date(2026, 10, 23),
            catalog_revision="revision-1",
            load_revision=lambda: state["revision"],
            load_assessment=lambda: price_assessment(
                status="denied" if state["denied"] else "approved"
            ),
            action=acquire,
        )


def test_unchanged_reviewed_authority_allows_acquisition() -> None:
    assert with_price_authority(
        source_id="yfinance",
        checked_on=date(2026, 10, 23),
        catalog_revision="revision-1",
        load_revision=lambda: "revision-1",
        load_assessment=price_assessment,
        action=lambda: "evidence",
    ) == "evidence"


def test_assessment_uses_real_historical_detector_and_exact_industry_peers() -> None:
    history, context, _ = _case()
    symbols = ("A", "B", "C", "D", "E")
    peers = _histories(symbols)
    evidence = historical_industry_medians(
        _Snapshot(recent=symbols, earlier=symbols),
        scope="scope",
        industry_id=context.industry_id,
        source_id=context.source_id,
        cutoffs=context.expected_sessions[-10:],
        fetch_history=lambda requested, **kwargs: {symbol: peers[symbol] for symbol in requested},
    )
    result = assess_reviewed_history(history, context=context, peer_medians=evidence)
    assert result.state == "available"
    assert result.total is not None
    assert result.context.industry_id == "industry-1"


def test_insufficient_peer_coverage_preserves_independent_volume() -> None:
    history, context, _ = _case()
    symbols = ("A", "B", "C", "D")
    peers = _histories(symbols)
    evidence = historical_industry_medians(
        _Snapshot(recent=symbols, earlier=symbols),
        scope="scope",
        industry_id=context.industry_id,
        source_id=context.source_id,
        cutoffs=context.expected_sessions[-10:],
        fetch_history=lambda requested, **kwargs: {symbol: peers[symbol] for symbol in requested},
    )
    result = assess_reviewed_history(history, context=context, peer_medians=evidence)
    assert result.total is None
    assert result.breakout.state == "insufficient"
    assert result.volume.points == 25


def test_selected_history_gap_excludes_affected_long_windows() -> None:
    history, context, _ = _case()
    history = history.drop(history.index[-200])
    symbols = ("A", "B", "C", "D", "E")
    peers = _histories(symbols)
    evidence = historical_industry_medians(
        _Snapshot(recent=symbols, earlier=symbols),
        scope="scope",
        industry_id=context.industry_id,
        source_id=context.source_id,
        cutoffs=context.expected_sessions[-10:],
        fetch_history=lambda requested, **kwargs: {symbol: peers[symbol] for symbol in requested},
    )
    result = assess_reviewed_history(history, context=context, peer_medians=evidence)
    assert result.total == 100
    assert result.window is not None
    assert result.window.length == "6m"


def test_mismatched_industry_evidence_cannot_score() -> None:
    history, context, _ = _case()
    symbols = ("A", "B", "C", "D", "E")
    peers = _histories(symbols)
    evidence = historical_industry_medians(
        _Snapshot(recent=symbols, earlier=symbols),
        scope="scope",
        industry_id=context.industry_id,
        source_id=context.source_id,
        cutoffs=context.expected_sessions[-10:],
        fetch_history=lambda requested, **kwargs: {symbol: peers[symbol] for symbol in requested},
    )
    cutoff = context.expected_sessions[-5]
    evidence[cutoff] = replace(evidence[cutoff], industry_id="another-industry")
    result = assess_reviewed_history(history, context=context, peer_medians=evidence)
    assert result.total is None
    assert result.breakout.state == "insufficient"


def test_mismatched_peer_source_evidence_cannot_score() -> None:
    history, context, _ = _case()
    symbols = ("A", "B", "C", "D", "E")
    peers = _histories(symbols)
    evidence = historical_industry_medians(
        _Snapshot(recent=symbols, earlier=symbols),
        scope="scope",
        industry_id=context.industry_id,
        source_id=context.source_id,
        cutoffs=context.expected_sessions[-10:],
        fetch_history=lambda requested, **kwargs: {symbol: peers[symbol] for symbol in requested},
    )
    cutoff = context.expected_sessions[-5]
    evidence[cutoff] = replace(evidence[cutoff], source_id="another-provider")
    result = assess_reviewed_history(history, context=context, peer_medians=evidence)
    assert result.total is None
    assert result.breakout.state == "insufficient"
