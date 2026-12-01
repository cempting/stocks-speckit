from datetime import date

import pytest

from market_data.domain.catalog import HierarchyNode, Period, Scope
from market_leadership.ui.catalog_labels import industry_path_label, industry_ticker_box_label

_SCOPE = Scope("US", "TEST", "2026")
_PERIOD = Period(date(2020, 1, 1))


def _node(
    node_id: str,
    kind: str,
    name: str,
    sector_id: str,
    parent: str | None,
) -> HierarchyNode:
    return HierarchyNode(
        _SCOPE,
        node_id,
        kind,
        name,
        sector_id,
        parent,
        _PERIOD,
        "source",
        "approval",
        "own",
    )


def test_industry_path_label_keeps_the_full_path_and_node_id() -> None:
    sector = _node("technology", "sector", "Technology", "technology", None)
    industry = _node("semiconductors", "industry", "Semiconductors", "technology", None)
    leaf = _node("semi", "sub_industry", "Semiconductor Equipment", "technology", "semiconductors")

    assert industry_path_label(leaf, (sector, industry, leaf)) == (
        "Technology / Semiconductors / Semiconductor Equipment [semi]"
    )


@pytest.mark.parametrize(
    ("path_label", "expected"),
    [
        (
            "Technology / Semiconductors / Semiconductor Equipment [semi]",
            "Semiconductor Equipment",
        ),
        ("Semiconductors [semiconductors]", "Semiconductors"),
        ("[semi]", "semi"),
        ("Technology / Equipment [legacy] tools [semi]", "Equipment [legacy] tools"),
    ],
)
def test_industry_ticker_box_label_uses_the_last_section_without_the_node_id(
    path_label: str,
    expected: str,
) -> None:
    assert industry_ticker_box_label(path_label) == expected
