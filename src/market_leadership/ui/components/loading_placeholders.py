"""Temporary row-level feedback while Discovery data is being acquired."""

from datetime import date
from typing import Literal

import pandas as pd
import streamlit as st

from market_data.domain.catalog import StockRow
from market_data.domain.industry_representations import ReviewedRepresentation


def entity_loading_rows(
    entities: tuple[tuple[str, str], ...],
    representations: dict[str, ReviewedRepresentation],
    *,
    label: Literal["Sector", "Industry"],
) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    for entity_id, name in entities:
        representation = representations.get(entity_id)
        if representation is None:
            representation_label = chart = performance = "Not covered"
        elif representation.invalid_reason:
            representation_label = chart = performance = "Invalid evidence"
        else:
            representation_label = representation.symbol or representation.name
            chart = "Loading..." if representation.kind == "etf" else "Not available"
            performance = "Loading..."
        rows.append(
            {
                label: name,
                "Representation": representation_label,
                "Chart": chart,
                "Performance": performance,
            }
        )
    return pd.DataFrame(rows, columns=[label, "Representation", "Chart", "Performance"])


def stock_loading_rows(members: tuple[StockRow, ...], *, as_of: date) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    for member in members:
        symbol = member.provider_symbol_on(as_of)
        status = "Loading..." if symbol else "Not requested"
        rows.append(
            {
                "Stock": member.name,
                "Ticker": symbol or "Unresolved",
                "Chart": status,
                "Score": status,
            }
        )
    return pd.DataFrame(rows, columns=["Stock", "Ticker", "Chart", "Score"])


def render_loading_rows(frame: pd.DataFrame, *, label: str) -> None:
    st.caption(f"Loading {label}. Results will appear when the current request finishes.")
    st.table(frame, hide_index=True)  # pyright: ignore[reportUnknownMemberType]
