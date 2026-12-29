"""Row-specific chart previews and stock evidence projections for Discovery tapes."""

import base64
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from math import isfinite
from typing import cast
from xml.etree import ElementTree

import altair as alt
import pandas as pd
import streamlit as st

from market_data.domain.peer_scores import BlockPeerScore, PeerScorecard
from market_data.domain.stock_chart import build_discovery_chart_preview
from market_leadership.ui.catalog_labels import industry_ticker_box_label
from market_leadership.ui.dataframe import render_dataframe
from market_leadership.ui.performance_table import (
    PERFORMANCE_STYLE_COLUMNS,
    performance_column_styles,
)

_ChartSeries = Sequence[Mapping[str, object]]
_THUMBNAIL_HEIGHT = 84

_ENTITY_TAPE_STYLE = """
<style>
.tape-performance-label {
    display: none;
}
.tape-scroll-cue {
    display: none;
}
.tape-performance-cell[tabindex="0"]:focus-visible {
    outline: 2px solid currentColor;
    outline-offset: -2px;
}
[class*="st-key-tape_details_"] [data-testid="stText"] {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
@media (max-width: 640px) {
    [class*="st-key-entity_tape_"] {
        container-type: inline-size;
        overflow-x: auto;
        max-width: 100%;
    }
    [class*="st-key-entity_tape_"] [class*="st-key-tape_headers_"] {
        display: none;
    }
    [class*="st-key-entity_tape_"] > [data-testid="stLayoutWrapper"]
        > [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: minmax(100px, 2.25fr) repeat(6, minmax(64px, 1fr));
        gap: 0.5rem;
    }
    [class*="st-key-entity_tape_"] > [data-testid="stLayoutWrapper"]
        > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        min-width: 0 !important;
        width: auto !important;
    }
    [class*="st-key-entity_tape_"] > [data-testid="stLayoutWrapper"]
        > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(-n+2) {
        grid-column: 1 / -1;
        width: 100cqw !important;
        max-width: 100cqw;
    }
    @media (max-width: 639px) {
        .tape-scroll-cue {
            display: block;
            font-size: 0.75rem;
            white-space: normal;
            overflow-wrap: anywhere;
        }
    }
    [class*="st-key-entity_tape_"] .tape-performance-cell {
        padding: 0.25rem !important;
        flex-direction: column;
        align-items: flex-end !important;
        justify-content: center !important;
        font-size: 0.75rem;
        overflow-wrap: anywhere;
    }
    [class*="st-key-entity_tape_"] .tape-performance-label {
        display: block;
        font-size: 0.75rem;
    }
}
</style>
"""

_ENTITY_BUTTON_STYLE = f"""
<style>
[class*="st-key-tape_entity_"] button {{
    min-height: {_THUMBNAIL_HEIGHT}px;
    height: auto;
    white-space: normal;
}}
[class*="st-key-tape_entity_"] button [data-testid="stMarkdownContainer"] {{
    min-width: 0;
    overflow: visible;
    white-space: normal;
}}
[class*="st-key-tape_entity_"] button p {{
    margin: 0;
    font-size: 0.75rem;
    line-height: 1.3;
    white-space: normal;
    overflow-wrap: anywhere;
    text-overflow: clip;
}}
[class*="st-key-tape_entity_"] button p strong,
.tape-cap-label {{
    font-size: 1.5rem;
    line-height: 1.2;
}}
[class*="st-key-tape_entity_fixed_"] button {{
    height: {_THUMBNAIL_HEIGHT}px;
    max-height: {_THUMBNAIL_HEIGHT}px;
    box-sizing: border-box;
    overflow: hidden;
}}
[class*="st-key-tape_entity_fixed_"] button [data-testid="stMarkdownContainer"] {{
    max-height: 100%;
    overflow: hidden;
}}
[class*="st-key-tape_entity_fixed_"] button p {{
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    overflow: hidden;
}}
</style>
"""


USER_SET_STATUS_PREFIX = "User-set: "


def _entity_button_label(ticker: str, name: str) -> str:
    escaped = [re.sub(r"([\\`*_{}\[\]()#+.!|<>$~-])", r"\\\1", text) for text in (ticker, name)]
    return f"**{escaped[0]}**  \n{escaped[1]}"


@dataclass(frozen=True, slots=True)
class StockTapeRow:
    instrument_id: str
    ticker: str
    name: str
    history: pd.DataFrame
    price_state: str
    observed_on: date | None = None
    price_reason: str | None = None
    scorecard: PeerScorecard | None = None
    score_state: str = "not_loaded"
    score_reason: str | None = None
    market_cap: float | None = None
    resolution_state: str = "identified"
    company_market_cap: float | None = None
    company_quality: float | None = None
    company_growth: float | None = None
    company_cash_flow: float | None = None


def chart_series(history: pd.DataFrame | None, *, limit: int = 30) -> list[float]:
    if history is None or history.empty or "close" not in history.columns:
        return []
    return [float(value) for value in history.sort_index()["close"].tail(limit)]


def attach_chart_series(
    frame: pd.DataFrame,
    *,
    identity_column: str,
    history_by_id: dict[str, pd.DataFrame],
    preview_start: date | None = None,
) -> pd.DataFrame:
    if identity_column not in frame.columns:
        raise ValueError(f"Tape frame is missing its {identity_column} identity column")
    result = frame.copy()
    price_series: list[_ChartSeries | str] = []
    volume_series: list[_ChartSeries | str] = []
    for identifier in result[identity_column]:
        history = history_by_id.get(str(identifier))
        price, volume = _preview_payloads(history, preview_start=preview_start)
        price_series.append(price)
        volume_series.append(volume)
    result.insert(0, "Price chart", price_series)
    result.insert(1, "Volume chart", volume_series)
    return result


def _overall_score_text(scorecard: PeerScorecard | None, state: str) -> str:
    if state == "error":
        return "Error"
    if state == "not_loaded":
        return "Not loaded"
    if state == "insufficient":
        return "Insufficient"
    if scorecard is None:
        return "Unavailable"

    components: tuple[BlockPeerScore, ...] = (
        scorecard.quality,
        scorecard.growth,
        scorecard.cash_flow,
    )
    if any(component.state == "insufficient" for component in components):
        return "Insufficient"
    if not all(
        component.state == "available"
        and component.value is not None
        and isfinite(component.value)
        and 0 <= component.value <= 100
        for component in components
    ):
        return "Unavailable"
    score = sum(component.value for component in components if component.value is not None) / len(
        components
    )
    return f"{score:.1f}"


def _cap_type_text(market_cap: float | None, *, state: str, resolution_state: str) -> str:
    if state in ("error", "not_loaded", "placeholder") or resolution_state == "placeholder":
        return "Unavailable"
    if market_cap is None or not isfinite(market_cap) or market_cap <= 0:
        return "Unavailable"
    if market_cap >= 50_000_000_000:
        return "XL"
    if market_cap >= 10_000_000_000:
        return "L"
    if market_cap >= 2_000_000_000:
        return "M"
    return "S"


def build_stock_tape_frame(
    rows: tuple[StockTapeRow, ...], *, preview_start: date | None = None,
    include_company_fundamentals: bool = False,
) -> pd.DataFrame:
    frame = pd.DataFrame(
        [
            {
                "Price chart": _preview_payloads(row.history, preview_start=preview_start)[0],
                "Volume chart": _preview_payloads(row.history, preview_start=preview_start)[1],
                "Ticker": (
                    "Unresolved placeholder"
                    if row.resolution_state == "placeholder"
                    else row.ticker
                ),
                "Name": row.name,
                "CAP Type": _cap_type_text(
                    row.company_market_cap
                    if row.company_market_cap is not None else row.market_cap,
                    state="available" if row.company_market_cap is not None else row.score_state,
                    resolution_state=row.resolution_state,
                ),
                "Total Score": _overall_score_text(row.scorecard, row.score_state),
                **(
                    {
                        "Market cap (USD)": (
                            f"${row.company_market_cap:,.0f}"
                            if row.company_market_cap is not None else "Unavailable"
                        ),
                        "Quality": _company_pillar_text(row.company_quality),
                        "Growth": _company_pillar_text(row.company_growth),
                        "Cash flow": _company_pillar_text(row.company_cash_flow),
                    }
                    if include_company_fundamentals else {}
                ),
                "Instrument ID": row.instrument_id,
                "Resolution": row.resolution_state,
            }
            for row in rows
        ]
    )
    return frame


def _company_pillar_text(value: float | None) -> str:
    return f"{value:.1f}" if value is not None and isfinite(value) else "Unavailable"


def _preview_payloads(
    history: pd.DataFrame | None,
    *,
    preview_start: date | None = None,
) -> tuple[_ChartSeries | str, _ChartSeries | str]:
    if history is None or history.empty:
        return "Unavailable", "Unavailable"
    preview = build_discovery_chart_preview(
        history,
        as_of=pd.DatetimeIndex(history.index).max().date(),
    )
    if preview_start is not None:
        preview = preview.loc[pd.DatetimeIndex(preview.index).date >= preview_start]
    price = [
        {
            "session": pd.Timestamp(str(session)).date().isoformat(),
            "close": float(row["close"]) if pd.notna(row["close"]) else None,
            "sma50": float(row["sma50"]) if pd.notna(row["sma50"]) else None,
        }
        for session, row in preview.iterrows()
        if pd.notna(row["close"])
    ]
    volume = [
        {
            "session": pd.Timestamp(str(session)).date().isoformat(),
            "volume": float(row["volume"]) if pd.notna(row["volume"]) else None,
            "direction": str(row["direction"]),
        }
        for session, row in preview.iterrows()
        if pd.notna(row["volume"])
    ]
    return price or "Unavailable", volume or "Unavailable"


def build_table_thumbnails(
    history: pd.DataFrame, *, as_of: date, preview_start: date, dark_mode: bool = False
) -> tuple[str | None, str | None, bool]:
    if history.empty:
        return None, None, False
    preview = build_discovery_chart_preview(history, as_of=as_of)
    preview = preview.loc[pd.DatetimeIndex(preview.index).date >= preview_start]
    if preview.empty:
        return None, None, False

    width, height, margin = 135, _THUMBNAIL_HEIGHT, 3
    background = "#111820" if dark_mode else "#f7f8f6"

    def canvas() -> ElementTree.Element:
        root = ElementTree.Element(
            "svg", {"xmlns": "http://www.w3.org/2000/svg", "width": str(width),
                    "height": str(height), "viewBox": f"0 0 {width} {height}"}
        )
        ElementTree.SubElement(root, "rect", {
            "width": str(width), "height": str(height), "fill": background,
        })
        return root

    def data_url(root: ElementTree.Element) -> str:
        encoded = base64.b64encode(ElementTree.tostring(root, encoding="utf-8")).decode("ascii")
        return f"data:image/svg+xml;base64,{encoded}"

    closes = [float(value) if pd.notna(value) and isfinite(float(value)) else None
              for value in preview["close"]]
    averages = [float(value) if pd.notna(value) and isfinite(float(value)) else None
                for value in preview["sma50"]]
    available_prices = [value for value in (*closes, *averages) if value is not None]
    price_url: str | None = None
    if any(value is not None for value in closes):
        price = canvas()
        low, high = min(available_prices), max(available_prices)
        if high == low:
            low -= 0.5
            high += 0.5
        span = high - low
        for values, color in ((closes, "#7dd3fc" if dark_mode else "#17324d"),
                              (averages, "#e09f3e")):
            points: list[str] = []
            for index, value in enumerate(values):
                if value is not None:
                    x = margin + index * (width - 2 * margin) / max(len(values) - 1, 1)
                    y = height - margin - (value - low) * (height - 2 * margin) / span
                    points.append(f"{x:.2f},{y:.2f}")
                if (value is None or index == len(values) - 1) and points:
                    if len(points) == 1:
                        point_x, point_y = points[0].split(",")
                        ElementTree.SubElement(price, "circle", {
                            "cx": point_x, "cy": point_y, "r": "1", "fill": color,
                        })
                    else:
                        ElementTree.SubElement(price, "polyline", {
                            "points": " ".join(points), "fill": "none", "stroke": color,
                            "stroke-width": "1.5",
                        })
                    points = []
        price_url = data_url(price)

    volumes = [float(value) if pd.notna(value) and isfinite(float(value)) and value >= 0 else None
               for value in preview["volume"]]
    volume_url: str | None = None
    valid_volumes = [value for value in volumes if value is not None]
    if valid_volumes:
        volume = canvas()
        maximum = max(valid_volumes) or 1.0
        bar_width = (width - 2 * margin) / len(volumes)
        colors = {"up": "#16a34a", "down": "#dc2626", "neutral": "#6f8f7b"}
        for index, (value, direction) in enumerate(zip(volumes, preview["direction"], strict=True)):
            if value is None:
                continue
            bar_height = value / maximum * (height - 2 * margin)
            ElementTree.SubElement(volume, "rect", {
                "x": f"{margin + index * bar_width:.2f}",
                "y": f"{height - margin - bar_height:.2f}",
                "width": f"{max(bar_width - 0.3, 0.2):.2f}",
                "height": f"{bar_height:.2f}",
                "fill": colors.get(str(direction), colors["neutral"]),
            })
        volume_url = data_url(volume)
    return price_url, volume_url, any(value is not None for value in averages)


def build_price_thumbnail(
    series: object, *, dark_mode: bool = False
) -> alt.Chart | alt.LayerChart | None:
    records = _chart_records(series)
    if not records:
        return None
    frame = pd.DataFrame.from_records(records)
    if "session" not in frame or "close" not in frame:
        return None
    price = (
        alt.Chart(frame)
        .mark_line(  # pyright: ignore[reportUnknownMemberType]
            color="#7dd3fc" if dark_mode else "#17324d", strokeWidth=1.5
        )
        .encode(
            x=alt.X("session:T", axis=None),
            y=alt.Y("close:Q", axis=None, scale=alt.Scale(zero=False)),
        )
    )
    sma_frame = frame.dropna(subset=["sma50"])
    if sma_frame.empty:
        return price.properties(
            width=135, height=_THUMBNAIL_HEIGHT, background="#111820" if dark_mode else "#f7f8f6"
        ).configure_view(strokeWidth=0)  # pyright: ignore[reportUnknownMemberType]
    average = (
        alt.Chart(sma_frame)
        .mark_line(color="#e09f3e", strokeWidth=1)  # pyright: ignore[reportUnknownMemberType]
        .encode(x=alt.X("session:T", axis=None), y=alt.Y("sma50:Q", axis=None))
    )
    return (
        alt.layer(price, average)
        .properties(
            width=135, height=_THUMBNAIL_HEIGHT, background="#111820" if dark_mode else "#f7f8f6"
        )
        .configure_view(strokeWidth=0)  # pyright: ignore[reportUnknownMemberType]
    )


def build_volume_thumbnail(series: object, *, dark_mode: bool = False) -> alt.Chart | None:
    records = _chart_records(series)
    if not records:
        return None
    frame = pd.DataFrame.from_records(records)
    if not {"session", "volume", "direction"}.issubset(frame.columns):
        return None
    return (
        alt.Chart(frame)
        .mark_bar()  # pyright: ignore[reportUnknownMemberType]
        .encode(
            x=alt.X("session:T", axis=None),
            y=alt.Y("volume:Q", axis=None),
            color=alt.Color(
                "direction:N",
                scale=alt.Scale(
                    domain=["up", "down", "neutral"],
                    range=["#16a34a", "#dc2626", "#6f8f7b"],
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("session:T", title="Session"),
                alt.Tooltip("volume:Q", title="Volume"),
                alt.Tooltip("direction:N", title="Price direction"),
            ],
        )
        .properties(
            width=135, height=_THUMBNAIL_HEIGHT, background="#111820" if dark_mode else "#f7f8f6"
        )
        .configure_view(strokeWidth=0)
    )


def _chart_records(series: object) -> list[dict[str, object]] | None:
    if not isinstance(series, list) or not series:
        return None
    records: list[dict[str, object]] = []
    for item in cast(list[object], series):
        if not isinstance(item, dict):
            return None
        if not all(isinstance(key, str) for key in cast(dict[object, object], item)):
            return None
        records.append(cast(dict[str, object], item))
    return records


def _render_visual_tape(
    frame: pd.DataFrame,
    *,
    key: str,
    selectable: bool,
    show_volume_legend: bool = True,
    on_entity_select: Callable[[str], None] | None = None,
) -> tuple[int, ...]:
    price_column = "Price chart"
    volume_column = "Volume chart"
    if price_column not in frame.columns or volume_column not in frame.columns:
        render_dataframe(frame, hide_index=True, key=key)
        return ()
    if selectable or on_entity_select is not None:
        st.html(_ENTITY_BUTTON_STYLE)
    if selectable and "CAP Type" in frame.columns:
        st.caption(
            "CAP Type (USD): S under 2 billion; M 2 to under 10 billion; "
            "L 10 to under 50 billion; XL 50 billion or more."
        )
    if show_volume_legend:
        st.caption(str(frame.attrs.get("volume_legend", "")))
    hidden_columns = ("Instrument ID", "Resolution", "Node ID")
    if "Sector" in frame.columns or "Industry" in frame.columns:
        hidden_columns += ("Status", "1d reason")
    if "Sector" in frame.columns:
        hidden_columns += ("Ticker",)
    if "Industry" in frame.columns:
        hidden_columns += ("ETF", "Representation", "Representation type")
    content_columns = [
        column
        for column in frame.columns
        if column not in (price_column, volume_column, *hidden_columns)
        and (not selectable or column != "Name")
    ]
    weights = [
        1.3,
        1.3,
        *(2.5 if column in ("Sector", "Industry") else 1.0 for column in content_columns),
    ]
    with st.container(key=f"tape_headers_{key}"):
        headings = st.columns(weights)
        headings[0].caption("Price + 50 MA")
        headings[1].caption("Volume by price direction")
        for heading, label in zip(headings[2:], content_columns, strict=True):
            heading.caption(label)

    performance_styles = {
        column: performance_column_styles(
            frame[column], dark_mode=bool(st.session_state.get("dark_mode", False))
        )
        for column in PERFORMANCE_STYLE_COLUMNS
        if column in content_columns
    }
    last_performance_column = (
        next(
            (column for column in reversed(content_columns) if column in performance_styles),
            None,
        )
        if "Sector" in frame.columns or "Industry" in frame.columns
        else None
    )
    selected_rows: list[int] = []
    for row_index, (_, row) in enumerate(frame.iterrows()):
        # entity_details: tuple[str, str] | None = None
        cells = st.columns(weights)
        with cells[0]:
            chart = build_price_thumbnail(
                row[price_column], dark_mode=bool(st.session_state.get("dark_mode", False))
            )
            if chart is None:
                st.caption("Price unavailable")
            else:
                st.altair_chart(chart, width="stretch", key=f"{key}_price_{row_index}")
                records = _chart_records(row[price_column])
                if records and not any(
                    isinstance(value := point.get("sma50"), (int, float)) and isfinite(value)
                    for point in records
                ):
                    st.caption("50 MA: Insufficient")
        with cells[1]:
            chart = build_volume_thumbnail(
                row[volume_column], dark_mode=bool(st.session_state.get("dark_mode", False))
            )
            if chart is None:
                st.caption("Volume unavailable")
            else:
                st.altair_chart(chart, width="stretch", key=f"{key}_volume_{row_index}")
        for cell, column in zip(cells[2:], content_columns, strict=True):
            value = row[column]
            with cell:
                if on_entity_select is not None and column in ("Sector", "Industry"):
                    help_text = str(row["Status"])
                    if daily_reason := row.get("1d reason"):
                        help_text += f"\n1d: {daily_reason}"
                    if column == "Industry":
                        help_text += f"\nRepresentation: {row['Representation']}"
                        help_text += f"\nRepresentation type: {row['Representation type']}"
                    ticker = row.get("ETF" if column == "Industry" else "Ticker")
                    if not isinstance(ticker, str) or ticker.strip() in (
                        "",
                        "Unavailable",
                        "Not covered",
                        "Not an ETF",
                    ):
                        ticker = "No ticker"
                    help_text = f"{ticker}\n{value}\n\n{help_text}"
                    button_name = str(value)
                    if column == "Industry":
                        button_name = industry_ticker_box_label(button_name)
                        if str(row["Status"]).startswith(USER_SET_STATUS_PREFIX):
                            button_name += " (USER SET)"
                    if context := frame.attrs.get("evidence_context"):
                        help_text += f"\n\n{context}"
                    # entity_details = (ticker, help_text)
                    button_key = f"{key}_select_{row['Node ID']}"
                    with st.container(key=f"tape_entity_fixed_{button_key}"):
                        st.button(
                            _entity_button_label(ticker, button_name),
                            key=button_key,
                            help=help_text,
                            on_click=on_entity_select,
                            args=(str(row["Node ID"]),),
                            use_container_width=True,
                        )
                elif selectable and column == "Ticker":
                    button_key = f"{key}_select_{row['Instrument ID']}"
                    with st.container(key=f"tape_entity_{button_key}"):
                        if st.button(
                            _entity_button_label(str(value), str(row["Name"])),
                            key=button_key,
                            use_container_width=True,
                        ):
                            selected_rows.append(row_index)
                elif selectable and column == "CAP Type" and value in ("S", "M", "L", "XL"):
                    st.html(f'<span class="tape-cap-label">{value}</span>')
                elif column in performance_styles:
                    text = f"{float(value):.2f}%" if pd.notna(value) else "Unavailable"
                    style = performance_styles[column][row_index]
                    keyboard_attributes = (
                        f' tabindex="0" role="group" aria-label="{column} return: {text}"'
                        if column == last_performance_column
                        else ""
                    )
                    st.html(
                        f'<div class="tape-performance-cell"{keyboard_attributes} '
                        f'style="{style}; padding: 0.5rem; border-radius: 0.25rem; '
                        f'height: {_THUMBNAIL_HEIGHT}px; box-sizing: border-box; display: flex; '
                        f'align-items: center; justify-content: flex-end; '
                        f'text-align: right; font-variant-numeric: tabular-nums">'
                        f'<span class="tape-performance-label">{column}</span>'
                        f'<span class="tape-performance-value">{text}</span></div>'
                    )
                else:
                    st.write(value)
        #if entity_details is not None:
        #    ticker, help_text = entity_details
        #    with st.container(key=f"tape_details_{key}_{row_index}"):
        #        with st.expander(f"Full name and evidence: {ticker}"):
        #            st.text(help_text)
    return tuple(selected_rows)


def render_chart_tape(
    frame: pd.DataFrame,
    *,
    key: str,
    on_select: Callable[[str], None] | None = None,
) -> None:
    if "Sector" in frame.columns or "Industry" in frame.columns:
        st.html(_ENTITY_TAPE_STYLE)
        with st.container(key=f"entity_tape_{key}"):
            st.html(
                '<div class="tape-scroll-cue" role="note">'
                'Swipe within the table or use Tab to reach the final return field.</div>'
            )
            _render_visual_tape(frame, key=key, selectable=False, on_entity_select=on_select)
    else:
        _render_visual_tape(frame, key=key, selectable=False, on_entity_select=on_select)


def render_selectable_stock_tape(
    frame: pd.DataFrame, *, key: str, show_volume_legend: bool = True
) -> tuple[int, ...]:
    return _render_visual_tape(
        frame,
        key=key,
        selectable=True,
        show_volume_legend=show_volume_legend,
    )
