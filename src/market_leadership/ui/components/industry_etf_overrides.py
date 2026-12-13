"""Controls for local, user-set industry ETF mappings."""

from datetime import date

import streamlit as st

from market_data.domain.catalog import HierarchyNode, Scope
from market_leadership.infrastructure.industry_etf_overrides import (
    IndustryEtfOverride,
    IndustryEtfOverrideStore,
)
from market_leadership.ui.catalog_labels import industry_path_label


def render_industry_etf_overrides(
    store: IndustryEtfOverrideStore,
    *,
    scope: Scope,
    nodes: tuple[HierarchyNode, ...],
    sector_id: str | None,
    as_of: date,
    entries: tuple[IndustryEtfOverride, ...],
) -> None:
    with st.expander("Set an industry ETF"):
        st.caption(
            "User-set tickers are not reviewed ETF listings or catalog approvals. "
            "The mapping applies from its effective date and does not change stock membership."
        )
        if sector_id is None:
            st.info("Select a sector in Discovery to choose an industry ETF.")
            return
        industries = tuple(
            node for node in nodes
            if node.node_type in ("industry", "sub_industry") and node.sector_id == sector_id
        )
        if not industries:
            st.info("The selected sector has no active industries.")
            return
        names = {node.node_id: industry_path_label(node, nodes) for node in industries}
        existing = {entry.node_id: entry for entry in entries if entry.scope == scope}
        widget_scope = (
            f"{scope.region_id}.{scope.classification_id}.{scope.classification_version}.{sector_id}"
        )
        node_id = st.selectbox(
            "Industry to map",
            tuple(names),
            index=None,
            format_func=lambda value: names[value],
            key=f"industry_etf_override.industry.{widget_scope}",
        )
        if node_id is None:
            return
        current = existing.get(node_id)
        if current:
            st.info(
                f"Current user-set ETF: {current.symbol}, effective "
                f"{current.effective_from.isoformat()}."
            )
        with st.form(key=f"industry_etf_override.form.{widget_scope}.{node_id}"):
            ticker = st.text_input(
                "Yahoo Finance ETF ticker",
                value=current.symbol if current else "",
                help="Enter the provider ticker, including any exchange suffix.",
            )
            effective = st.date_input(
                "Effective from",
                value=current.effective_from if current else as_of,
                help="Before this date the reviewed catalog mapping is used.",
            )
            save = st.form_submit_button("Save ETF")
            remove = st.form_submit_button("Remove user-set ETF")
        try:
            if save:
                store.set(IndustryEtfOverride(scope, node_id, ticker.strip().upper(), effective))
                st.rerun()
            elif remove:
                if current is None:
                    st.info("There is no user-set ETF for this industry.")
                else:
                    store.remove(scope, node_id)
                    st.rerun()
        except (OSError, ValueError) as error:
            st.error(f"Could not update the industry ETF: {error}")
