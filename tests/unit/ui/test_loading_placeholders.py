from datetime import date
from decimal import Decimal
from pathlib import Path

from market_data.catalog import load_release
from market_data.domain.industry_representations import BasketConstituent, ReviewedRepresentation
from market_leadership.ui.components.loading_placeholders import (
    entity_loading_rows,
    stock_loading_rows,
)

AS_OF = date(2026, 10, 30)


def test_entity_loading_rows_distinguish_etfs_baskets_and_unavailable_evidence() -> None:
    etf = ReviewedRepresentation(
        "e", "etf", "etf", "ETF", "source", "approval", AS_OF, symbol="ETF"
    )
    basket = ReviewedRepresentation(
        "b",
        "basket",
        "basket",
        "Basket",
        "source",
        "approval",
        AS_OF,
        constituents=(BasketConstituent("listing", "STOCK", Decimal("100")),),
    )
    invalid = ReviewedRepresentation("i", "invalid", "etf", "Invalid", "", "", AS_OF, symbol="BAD")
    frame = entity_loading_rows(
        (
            ("etf", "ETF sector"),
            ("basket", "Basket sector"),
            ("missing", "No coverage"),
            ("invalid", "Bad evidence"),
        ),
        {"etf": etf, "basket": basket, "invalid": invalid},
        label="Sector",
    )

    assert frame["Sector"].tolist() == [
        "ETF sector",
        "Basket sector",
        "No coverage",
        "Bad evidence",
    ]
    assert frame["Representation"].tolist() == ["ETF", "Basket", "Not covered", "Invalid evidence"]
    assert frame["Chart"].tolist() == [
        "Loading...",
        "Not available",
        "Not covered",
        "Invalid evidence",
    ]
    assert frame["Performance"].tolist() == [
        "Loading...",
        "Loading...",
        "Not covered",
        "Invalid evidence",
    ]


def test_stock_loading_rows_do_not_label_unresolved_listings_as_loading(
    catalog_release: Path,
) -> None:
    snapshot = load_release(catalog_release)
    scope = snapshot.scope_on("US", AS_OF)
    members = snapshot.members(scope, "test-cloud", AS_OF)

    frame = stock_loading_rows(members, as_of=AS_OF)

    assert frame["Stock"].tolist() == [member.name for member in members]
    for member, row in zip(members, frame.to_dict("records"), strict=True):
        symbol = member.provider_symbol_on(AS_OF)
        assert row["Ticker"] == (symbol or "Unresolved")
        assert row["Chart"] == ("Loading..." if symbol else "Not requested")
        assert row["Score"] == ("Loading..." if symbol else "Not requested")
