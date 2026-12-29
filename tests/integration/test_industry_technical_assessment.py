from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from market_data.catalog import load_release
from market_leadership.application.technical_assessment import acquire_technical_assessment
from tests.support.technical_assessment_fixtures import daily_history


def test_only_exact_reviewed_representation_can_be_assessed(catalog_release: Path) -> None:
    snapshot = load_release(catalog_release)
    as_of = date(2026, 10, 23)
    scope = snapshot.scope_on("US", as_of)
    mapping = next(item for item in snapshot.representations if item.node_id == "test-cloud")
    listing = next(item for item in snapshot.listings if item.listing_id == mapping.listing_id)
    requests = []

    def fetch(listings, *, start, end, membership_revision):
        requests.append(tuple(item.provider_symbol for item in listings))
        return {item.provider_symbol: daily_history(end="2026-10-23") for item in listings}

    result = acquire_technical_assessment(
        snapshot, scope=scope, industry_id="test-cloud", listing=listing,
        as_of=as_of, source_id="fixture", fetch_history=fetch,
        representation_id=mapping.representation_id,
    )
    assert result.assessment.total is None
    assert requests[0] == (listing.provider_symbol,)
    assert all(set(symbols) <= {listing.provider_symbol, "TEST_STOCK_1"} for symbols in requests)

    for wrong_listing, wrong_id in (
        (listing, "unapproved"),
        (replace(listing, listing_id="unreviewed-listing"), mapping.representation_id),
    ):
        with pytest.raises(ValueError, match="approved industry representation"):
            acquire_technical_assessment(
                snapshot, scope=scope, industry_id="test-cloud", listing=wrong_listing,
                as_of=as_of, source_id="fixture", fetch_history=fetch,
                representation_id=wrong_id,
            )
