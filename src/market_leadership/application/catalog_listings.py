"""Collect listing records represented across a catalog snapshot."""

from market_data.catalog import CatalogSnapshot
from market_data.domain.catalog import Listing


def catalog_listings(snapshot: CatalogSnapshot) -> tuple[Listing, ...]:
    return (
        *snapshot.listings,
        *snapshot.regional_listings,
        *(row.listing for row in snapshot.stocks if row.listing is not None),
        *(listing for member in snapshot.catalog_members for listing in member.listings),
    )
