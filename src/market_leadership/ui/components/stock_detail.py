"""Detailed chart and company-score view for one validated stock identity."""

from collections.abc import Callable
from datetime import date

import streamlit as st

from market_data.domain.company_evidence import FinancialObservation
from market_data.domain.fundamental_pillars import (
    CompanyScoreReading,
    ScoreComponent,
    ScoreQuarterInput,
    company_score_error,
    score_company_reading,
)
from market_data.domain.peer_scores import PeerScorecard
from market_data.domain.stock_chart import (
    STOCK_CHART_PERIODS,
    StockChartEvidence,
    build_stock_chart_evidence,
)
from market_data.domain.stock_selection import (
    MembershipEntry,
    StockIdentitySelection,
)
from market_leadership.application.load_company_evidence import CompanyEvidenceLoadResult
from market_leadership.ui.sector_chart import build_stock_price_chart

_FINANCIAL_LABELS = {
    "revenue": "Revenue",
    "gross_profit": "Gross profit",
    "operating_income": "Operating income",
    "ebit": "EBIT",
    "net_income": "Net income",
    "diluted_eps": "Diluted EPS",
    "ocf": "Operating cash flow",
    "capex": "Capital expenditure",
    "fcf": "Free cash flow",
    "assets": "Total assets",
    "current_assets": "Current assets",
    "current_liabilities": "Current liabilities",
    "cash_and_equivalents": "Cash and equivalents",
    "total_debt": "Total debt",
    "shareholders_equity": "Shareholders' equity",
    "shares_outstanding": "Shares outstanding",
    "sales_yoy": "Revenue YoY",
    "eps_yoy": "Diluted EPS YoY",
    "gross_margin": "Gross margin",
    "operating_margin": "Operating margin",
    "net_margin": "Net margin",
    "cash_conversion": "Cash conversion",
    "fcf_margin": "FCF margin",
    "roce": "ROCE",
    "roe": "Return on equity",
    "current_ratio": "Current ratio",
    "debt_to_equity": "Debt-to-equity",
}
_PERCENT_METRICS = {
    "sales_yoy",
    "eps_yoy",
    "gross_margin",
    "operating_margin",
    "net_margin",
    "cash_conversion",
    "fcf_margin",
    "roce",
    "roe",
}
_VALUATION_LABELS = {
    "pe": "P/E",
    "price_to_earnings": "P/E",
    "ps": "P/S",
    "price_to_sales": "P/S",
    "ev_ebitda": "EV/EBITDA",
    "fcf_yield": "FCF yield",
}
_FUNDAMENTAL_GROUPS = (
    ("Quality", ("gross_margin", "operating_margin", "roce")),
    ("Growth", ("sales_yoy", "eps_yoy")),
    ("Cash flow", ("cash_conversion", "fcf_margin")),
)


def render_stock_detail(
    member: MembershipEntry | StockIdentitySelection,
    chart: StockChartEvidence,
    *,
    scorecard: PeerScorecard | None,
    score_state: str,
    score_reason: str | None,
    dark_mode: bool,
    on_return: Callable[[], None],
    financial_evidence: CompanyEvidenceLoadResult | None = None,
    research_evidence: CompanyEvidenceLoadResult | None = None,
    on_load_financial: Callable[[], None] | None = None,
    on_load_research: Callable[[], None] | None = None,
    comparison_context_label: str | None = None,
    score_context_label: str | None = None,
    score_fallback_reason: str | None = None,
    direct_membership_paths: tuple[str, ...] = (),
    widget_key_prefix: str = "market_leadership.stock_detail.",
    back_button_label: str = "Back to Discovery",
    technical_panel: Callable[[], None] | None = None,
    description_panel: Callable[[], None] | None = None,
    resources_panel: Callable[[], None] | None = None,
) -> None:
    del scorecard, score_state, score_reason, score_context_label, score_fallback_reason
    st.title(f"{member.symbol or 'Unlisted'} · {member.name}")
    if isinstance(member, MembershipEntry):
        st.caption(
            f"Instrument {member.instrument_id} · Company "
            f"{member.company_id or 'unassigned'} · "
            f"Peer context {comparison_context_label or member.industry_name}"
        )
        st.caption("Direct reviewed memberships:")
        if direct_membership_paths:
            for path in direct_membership_paths:
                st.caption(path)
        else:
            st.info("No active direct membership path is available for this instrument.")
    else:
        st.caption(
            "Selected by retained stock/listing identity; industry membership is not required."
        )
        st.caption(
            f"Instrument {member.instrument_id} · Company "
            f"{member.company_id or 'unassigned'} · Region {member.region_id} · "
            f"Listing {member.listing_id or 'unavailable'}"
        )
        if member.listing_id is None:
            st.info("No verified listing is active for this instrument on the selected date.")
        elif member.currency:
            st.caption(
                f"Selected listing {member.symbol} · {member.exchange or 'exchange unavailable'} · "
                f"Trading currency {member.currency}"
            )
    listing_identity = (
        (member.listing_id, member.symbol, member.exchange)
        if isinstance(member, StockIdentitySelection)
        else (member.symbol, member.exchange)
    )
    chart_range_key = widget_key_prefix + "chart_range"
    chart_range_context_key = widget_key_prefix + "chart_range_context"
    chart_context = (member.instrument_id, listing_identity)
    if st.session_state.get(chart_range_context_key) != chart_context:
        st.session_state.pop(chart_range_key, None)
        st.session_state[chart_range_context_key] = chart_context
    if st.session_state.get(chart_range_key) not in STOCK_CHART_PERIODS:
        st.session_state.pop(chart_range_key, None)

    host_key = _price_chart_host_key(widget_key_prefix)
    row_key = _chart_score_row_key(widget_key_prefix)
    st.html(_chart_layout_style(host_key, row_key))
    heading_key = _price_volume_heading_key(widget_key_prefix)
    st.html(_price_volume_heading_style(heading_key))
    with st.container(key=heading_key):
        heading_column, period_column = st.columns((3, 1), vertical_alignment="bottom")
        with heading_column:
            st.subheader("Price and volume")
        with period_column:
            chart_range = st.selectbox(
                "Chart period",
                options=STOCK_CHART_PERIODS,
                index=2,
                key=chart_range_key,
            )
    selected_chart = build_stock_chart_evidence(
        chart.instrument_id,
        chart.history,
        as_of=chart.requested_as_of,
        visible_range=chart_range,
    )
    visible_start = (
        selected_chart.history.index[0].date()
        if not selected_chart.history.empty
        else "no observations"
    )
    observed = (
        selected_chart.observed_on.isoformat()
        if selected_chart.observed_on
        else "unavailable"
    )
    st.caption(
        f"{member.symbol or 'Unlisted'} · Chart period {chart_range} · from "
        f"{visible_start} · requested through {selected_chart.requested_as_of.isoformat()} · "
        f"observed through {observed}"
    )
    for label, state in (
        ("Price", selected_chart.price_state),
        ("Volume", selected_chart.volume_state),
        ("50 MA", selected_chart.sma50_state),
        ("150-session SMA", selected_chart.sma150_state),
    ):
        if state != "available":
            st.caption(f"{label}: {state.title()}")
    with st.container(key=host_key):
        if (
            selected_chart.price_state != "unavailable"
            or selected_chart.volume_state != "unavailable"
        ):
            frame = selected_chart.history.copy()
            if frame["close"].notna().sum() == 0:
                frame["close"] = float("nan")
            if frame["volume"].notna().sum() == 0:
                frame["volume"] = float("nan")
            st.altair_chart(
                build_stock_price_chart(frame, dark_mode=dark_mode, max_rows=None),
                width="stretch",
                key=_price_chart_key(widget_key_prefix, member.instrument_id, listing_identity),
            )

    if technical_panel is not None:
        technical_panel()

    _render_company_score(
        member,
        financial_evidence if _same_listing(member, financial_evidence) else None,
    )

    _render_fundamental_summary(member, financial_evidence)
    if on_load_financial is not None:
        st.button(
            "Retry fundamentals",
            key=widget_key_prefix + "retry_fundamentals",
            on_click=on_load_financial,
        )
    _render_company_profile(member, financial_evidence)
    if description_panel is not None:
        description_panel()
    if resources_panel is not None:
        resources_panel()
    attached_financial = (
        financial_evidence
        if _same_listing(member, financial_evidence) and _facts_attachable(financial_evidence)
        else None
    )
    if attached_financial is not None:
        _render_financial_evidence(attached_financial)
    elif financial_evidence is not None and not _same_listing(member, financial_evidence):
        st.warning("Company profile evidence does not match the selected listing and is not shown.")
    elif financial_evidence is not None:
        for failure in financial_evidence.outcome.failures:
            st.warning(failure)
        st.caption(
            f"Financial evidence: {financial_evidence.outcome.state} · "
            f"issuer {financial_evidence.outcome.association_state}"
        )

    if on_load_research is not None or research_evidence is not None:
        if on_load_research is not None:
            st.button(
                "Load stored business and moat claims",
                key=widget_key_prefix + "load_research",
                on_click=on_load_research,
            )
        if research_evidence is not None:
            _render_research_evidence(research_evidence)
        else:
            st.caption("Stored research: not loaded.")

    st.button(
        back_button_label,
        key=widget_key_prefix + "back",
        on_click=on_return,
    )


def _safe_widget_key(widget_key_prefix: str) -> str:
    return "".join(char if char.isalnum() else "_" for char in widget_key_prefix)


def _price_chart_host_key(widget_key_prefix: str) -> str:
    return f"{_safe_widget_key(widget_key_prefix)}price_chart_host"


def _chart_score_row_key(widget_key_prefix: str) -> str:
    return f"{_safe_widget_key(widget_key_prefix)}chart_score_row"


def _chart_layout_style(host_key: str, row_key: str) -> str:
    host = f".st-key-{host_key}"
    row = f".st-key-{row_key}"
    row_block = (
        f"{row} > [data-testid=\"stLayoutWrapper\"] > [data-testid=\"stHorizontalBlock\"]"
    )
    return f"""
<style>
{host} {{
    max-width: 100%;
    min-width: 0;
    overflow: hidden;
}}
{host} [data-testid="stVegaLiteChart"],
{host} .vega-embed,
{host} iframe,
{host} canvas {{
    max-width: 100%;
    min-width: 0;
}}
{row_block} {{
    gap: 16px;
}}
{row_block} > [data-testid="stColumn"] {{
    min-width: 0 !important;
    max-width: 100%;
}}
@media (max-width: 640px) {{
    {row_block} {{
        display: grid !important;
        grid-template-columns: minmax(0, 1fr);
        gap: 16px;
    }}
    {row_block} > [data-testid="stColumn"] {{
        width: 100% !important;
        min-width: 0 !important;
        max-width: 100%;
        grid-column: 1;
    }}
    {row} > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {{
        grid-row: 1;
    }}
    {row} > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) {{
        grid-row: 2;
    }}
}}
</style>
"""


def _price_volume_heading_key(widget_key_prefix: str) -> str:
    safe = "".join(char if char.isalnum() else "_" for char in widget_key_prefix)
    return f"{safe}price_volume_heading"


def _price_volume_heading_style(container_key: str) -> str:
    selector = f".st-key-{container_key}"
    return f"""
<style>
@media (max-width: 640px) {{
    {selector} > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] {{
        display: grid !important;
        grid-template-columns: minmax(0, 1fr);
        gap: 0.5rem;
        align-items: start;
    }}
    {selector} > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
        width: 100% !important;
        min-width: 0 !important;
        grid-column: 1;
    }}
    {selector} > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {{
        grid-row: 1;
    }}
    {selector} > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) {{
        grid-row: 2;
    }}
    {selector} h3,
    {selector} [data-testid="stMarkdownContainer"] p {{
        overflow-wrap: anywhere;
        white-space: normal;
    }}
}}
</style>
"""


def _price_chart_key(
    widget_key_prefix: str,
    instrument_id: str,
    listing_identity: tuple[object, ...],
) -> str:
    identity = ".".join(str(part) for part in (instrument_id, *listing_identity))
    return f"{widget_key_prefix}price_chart.{identity}"


def _render_company_score(
    member: MembershipEntry | StockIdentitySelection,
    financial_evidence: CompanyEvidenceLoadResult | None,
) -> None:
    st.subheader("Company score")
    symbol = member.symbol or "Unlisted"
    st.caption(f"{member.name} · {symbol}")
    try:
        reading = company_reading_for_evidence(financial_evidence)
    except (TypeError, ValueError, AttributeError) as error:
        st.warning(f"Company score could not be read: {error}")
        return
    if reading.state == "error":
        st.warning(f"Company score could not be read: {reading.reason}")
        return
    if reading.state != "available" or reading.score is None:
        st.caption(
            "Company score is unavailable. Missing facts are excluded, not scored as zero."
        )
        return
    if reading.as_of_period is not None:
        st.caption(f"As of {reading.as_of_period.isoformat()}")
    st.markdown(f"**{reading.score}** {reading.label}")
    if reading.statement:
        st.caption(reading.statement)
    if reading.sentence:
        st.caption(reading.sentence)
    for pillar in reading.pillars:
        counted = pillar.state == "counted" and pillar.displayed_earned is not None
        heading = (
            f"**{pillar.displayed_earned}** {pillar.name} · {pillar.label}"
            if counted
            else f"{pillar.name}: Not counted"
        )
        st.markdown(heading)
        st.caption(f"{pillar.available_count} of {pillar.defined_count} facts")
        for component in pillar.components:
            st.caption(_component_text(component))
    st.caption("Score history")
    if not reading.history:
        st.caption("Change: unavailable")
        return
    for point in reading.history:
        st.caption(f"{point.period_end.isoformat()}: {point.score}")
    if reading.change is None:
        st.caption("Change: unavailable")
    else:
        st.caption(f"Change: {reading.change:+d}")


def _component_text(component: ScoreComponent) -> str:
    if component.state == "missing":
        return f"{component.label}: missing. {component.ends}".strip()
    if component.state == "not_meaningful":
        return f"{component.label}: not meaningful. {component.ends}".strip()
    period = component.period.isoformat() if component.period else "period unavailable"
    return (
        f"{component.label} {_format_component_value(component)} · "
        f"{component.unit or 'value'} · {period} · {component.ends}"
    )


def _format_component_value(component: ScoreComponent) -> str:
    if component.value is None:
        return "unavailable"
    if component.unit == "sign":
        return "positive" if component.value > 0 else "not positive"
    if component.unit == "percent":
        return f"{component.value:.1f}%"
    return f"{component.value:.2f}"


def company_reading_for_evidence(
    financial_evidence: CompanyEvidenceLoadResult | None,
) -> CompanyScoreReading:
    if financial_evidence is None:
        return score_company_reading({})
    outcome = financial_evidence.outcome
    if outcome.state == "error":
        reason = "; ".join(outcome.failures) or "Company evidence failed to load."
        return company_score_error(reason)
    observations = [
        item
        for item in outcome.observations
        if (
            item.state == "available"
            and item.value is not None
            and item.association_id == financial_evidence.association.association_id
        )
    ]
    current, periods, as_of = _current_facts(observations)
    quarters = _quarter_inputs(observations)
    pairs = _eps_pairs(observations, None)
    return score_company_reading(
        current,
        as_of_period=as_of,
        periods=periods,
        quarters=quarters,
        eps_pairs=pairs,
    )


def _current_facts(
    observations: list[FinancialObservation],
) -> tuple[dict[str, float], dict[str, date], date | None]:
    latest: dict[str, FinancialObservation] = {}
    for item in observations:
        current = latest.get(item.metric_key)
        if current is None or item.period_end >= current.period_end:
            latest[item.metric_key] = item
    facts = {
        key: _score_fact_value(key, item.value, item.unit)
        for key, item in latest.items()
        if item.value is not None
    }
    periods = {key: item.period_end for key, item in latest.items()}
    quarterly = [item.period_end for item in observations if item.basis == "quarterly"]
    as_of = max(quarterly) if quarterly else (max(periods.values()) if periods else None)
    return facts, periods, as_of


def _quarter_inputs(observations: list[FinancialObservation]) -> tuple[ScoreQuarterInput, ...]:
    periods = sorted({item.period_end for item in observations if item.basis == "quarterly"})
    periods = periods[-8:]
    valuation = [item for item in observations if item.basis != "quarterly"]
    latest_valuation = max((item.period_end for item in valuation), default=None)
    inputs: list[ScoreQuarterInput] = []
    for period in periods:
        facts: dict[str, float | None] = {}
        for item in observations:
            if item.basis == "quarterly" and item.period_end == period and item.value is not None:
                facts[item.metric_key] = _score_fact_value(item.metric_key, item.value, item.unit)
            elif (
                item.basis != "quarterly"
                and item.period_end <= period
                and item.value is not None
            ):
                current_period = facts.get(f"{item.metric_key}__ordinal")
                if current_period is None or item.period_end.toordinal() >= current_period:
                    facts[item.metric_key] = _score_fact_value(
                        item.metric_key, item.value, item.unit
                    )
                    facts[f"{item.metric_key}__ordinal"] = float(item.period_end.toordinal())
        cleaned = {
            key: value
            for key, value in facts.items()
            if not key.endswith("__ordinal") and isinstance(value, float)
        }
        inputs.append(
            ScoreQuarterInput(
                period,
                cleaned,
                valuation_observed_on=latest_valuation,
                eps_pairs=_eps_pairs(observations, period),
            )
        )
    return tuple(inputs)


def _eps_pairs(
    observations: list[FinancialObservation],
    through: date | None,
) -> tuple[tuple[float | None, float | None], ...]:
    series = sorted(
        (
            item
            for item in observations
            if item.metric_key == "diluted_eps"
            and item.basis == "quarterly"
            and item.value is not None
            and (through is None or item.period_end <= through)
        ),
        key=lambda item: item.period_end,
    )
    pairs = [
        (series[index - 4].value, series[index].value)
        for index in range(4, len(series))
    ]
    return tuple(pairs[-8:])


def _score_fact_value(key: str, value: float, unit: str) -> float:
    percent_keys = {
        "gross_margin",
        "operating_margin",
        "net_margin",
        "roe",
        "roce",
        "roic",
        "sales_yoy",
        "eps_yoy",
        "revenue_growth",
        "eps_growth",
        "fcf_margin",
        "dividend_yield",
        "payout",
        "dividend_payout",
        "insider_ownership",
        "insider_percent",
        "insider_ownership_percent",
    }
    if key in percent_keys and unit == "ratio":
        return value * 100
    if key == "fcf_yield" and unit == "ratio" and abs(value) <= 1:
        return value * 100
    return value


def _listing_identity_label(member: MembershipEntry | StockIdentitySelection) -> str:
    symbol = member.symbol or "unavailable"
    exchange = member.exchange or "exchange unavailable"
    if isinstance(member, StockIdentitySelection):
        return f"Listing identity {symbol} · {exchange} · {member.listing_id or 'unavailable'}"
    return f"Listing identity {symbol} · {exchange}"


def _same_listing(
    member: MembershipEntry | StockIdentitySelection,
    result: CompanyEvidenceLoadResult | None,
) -> bool:
    if result is None:
        return False
    association = result.association
    if association.instrument_id != member.instrument_id:
        return False
    if isinstance(member, StockIdentitySelection) and member.listing_id is not None:
        return association.listing_id == member.listing_id
    return True


def _facts_attachable(result: CompanyEvidenceLoadResult | None) -> bool:
    return result is not None and (
        result.outcome.association_state == "verified"
        and result.outcome.state in ("complete", "partial")
    )


def _render_company_profile(
    member: MembershipEntry | StockIdentitySelection,
    result: CompanyEvidenceLoadResult | None,
) -> None:
    st.subheader("Company profile")
    st.caption(_listing_identity_label(member))
    st.write(f"Company name: {member.name}")
    if isinstance(member, MembershipEntry) and member.sector_name:
        st.write(f"Sector: {member.sector_name}")
    else:
        st.write("Sector: Unavailable")
    if isinstance(member, MembershipEntry) and member.industry_name:
        st.write(f"Industry: {member.industry_name}")
    else:
        st.write("Industry: Unavailable")
    market_cap = None
    if _same_listing(member, result) and _facts_attachable(result) and result is not None:
        market_caps = [
            item
            for item in result.outcome.observations
            if item.metric_key == "market_capitalization"
            and item.state == "available"
            and item.value is not None
            and item.association_id == result.association.association_id
        ]
        if market_caps:
            market_cap = max(market_caps, key=lambda item: item.period_end)
    if market_cap is None:
        st.write("Market capitalization: Unavailable")
        return
    amount = f"{market_cap.value:,.0f} {market_cap.currency or market_cap.unit}"
    st.write(f"Market capitalization: {amount} · As of {market_cap.period_end.isoformat()}")
    _render_observation_context(market_cap)


def _render_fundamental_summary(
    member: MembershipEntry | StockIdentitySelection,
    result: CompanyEvidenceLoadResult | None,
) -> None:
    st.subheader("Fundamentals")
    if result is None:
        st.info(
            "Fundamentals are unavailable without a reviewed issuer binding and "
            "approved financial-source permissions."
        )
        return
    if not _same_listing(member, result):
        st.info("Fundamentals are unavailable because the issuer listing does not match.")
        return
    if not _facts_attachable(result):
        reason = result.outcome.association_reason or "; ".join(result.outcome.failures)
        st.info(f"Fundamentals unavailable: {reason or result.outcome.state}.")
        return
    quarterly = tuple(
        item
        for item in result.outcome.observations
        if item.basis == "quarterly"
        and item.association_id == result.association.association_id
    )
    if not quarterly:
        st.info("No quarterly fundamentals are available for this listing.")
        return
    st.caption("Latest reported period for each metric; periods may differ.")
    for group, keys in _FUNDAMENTAL_GROUPS:
        st.markdown(f"**{group}**")
        for key in keys:
            matches = [item for item in quarterly if item.metric_key == key]
            if not matches:
                st.write(f"**{_FINANCIAL_LABELS[key]}:** Unavailable")
                continue
            item = max(matches, key=lambda value: value.period_end)
            value, status = _observation_display(item)
            st.write(
                f"**{_FINANCIAL_LABELS[key]}:** {value} · {status} · "
                f"quarter ended {item.period_end.isoformat()}"
            )
            if item.reason and item.state != "available":
                st.caption(item.reason)


def _render_financial_evidence(result: CompanyEvidenceLoadResult) -> None:
    outcome = result.outcome
    st.caption(f"Financial evidence: {outcome.state} · issuer {outcome.association_state}")
    st.caption(
        f"Instrument {result.association.instrument_id} · "
        f"listing {result.association.listing_id} · "
        f"company ID {result.association.company_id or 'unassigned'}"
    )
    if outcome.association_reason:
        st.info(outcome.association_reason)
    if outcome.failures:
        for failure in outcome.failures:
            st.warning(failure)
    observations = outcome.observations
    st.markdown("**Company size**")
    market_caps = [
        item
        for item in observations
        if item.metric_key == "market_capitalization" and item.state == "available"
    ]
    if market_caps:
        market_cap = max(market_caps, key=lambda item: item.period_end)
        amount = (
            "unavailable"
            if market_cap.value is None
            else f"{market_cap.value:,.0f} {market_cap.currency or market_cap.unit}"
        )
        st.write(f"Market capitalization: {amount} · As of {market_cap.period_end.isoformat()}")
        _render_observation_context(market_cap)
    else:
        st.caption("Market capitalization: Not reported")

    quarterly = tuple(
        item
        for item in observations
        if item.basis == "quarterly"
        and item.metric_key not in _VALUATION_LABELS
        and item.association_id == result.association.association_id
    )
    periods = tuple(sorted({item.period_end for item in quarterly}, reverse=True)[:8])
    st.markdown("**Quarterly fundamentals — latest eight periods**")
    visible_keys = {item.metric_key for item in quarterly if item.metric_key in _FINANCIAL_LABELS}
    key_order = tuple(key for key in _FINANCIAL_LABELS if key in visible_keys)
    for period in periods:
        st.markdown(f"**Quarter ended {period.isoformat()}**")
        facts = {item.metric_key: item for item in quarterly if item.period_end == period}
        for key in key_order:
            item = facts.get(key)
            label = _FINANCIAL_LABELS[key]
            if item is None:
                st.write(f"{label}: Not reported")
                continue
            value, status = _observation_display(item)
            st.write(
                f"{label}: {value} · {item.currency or item.unit} · {status} · "
                f"period {item.period_end.isoformat()}"
            )
            _render_observation_context(item)
    _render_valuation_snapshots(result)
    for projection in result.projections:
        if projection.observation.metric_key in _VALUATION_LABELS:
            continue
        item = projection.observation
        value = _format_financial_value(item.metric_key, item.value, item.currency, item.unit)
        st.write(
            f"Issuer-shared {item.metric_key}: {value} {item.currency or item.unit} · "
            f"{item.period_end.isoformat()} · {item.basis}"
        )
        _render_observation_context(
            item,
            prefix=f"Acquired for listing association {projection.acquisition_association_id} · ",
        )


def _observation_display(item: FinancialObservation) -> tuple[str, str]:
    if item.value is None or item.state != "available":
        status = (
            "Insufficient evidence"
            if item.state == "insufficient"
            else item.state.replace("_", " ").title()
        )
        return "Unavailable", status
    return (
        _format_financial_value(item.metric_key, item.value, item.currency, item.unit),
        item.origin.replace("_", " ").title(),
    )


def _render_valuation_snapshots(result: CompanyEvidenceLoadResult) -> None:
    snapshots = tuple(
        item
        for item in result.outcome.observations
        if item.metric_key in _VALUATION_LABELS
        and item.basis != "quarterly"
        and item.association_id == result.association.association_id
    )
    if not snapshots:
        return
    st.markdown("**Dated valuation snapshots**")
    ordered = tuple(
        key for key in _VALUATION_LABELS if any(item.metric_key == key for item in snapshots)
    )
    for key in ordered:
        matches = [item for item in snapshots if item.metric_key == key]
        item = max(matches, key=lambda candidate: candidate.period_end)
        value, status = _observation_display(item)
        st.write(
            f"{_VALUATION_LABELS[key]}: {value} · dated snapshot "
            f"{item.period_end.isoformat()} · {status}"
        )
        _render_observation_context(item)


def _format_financial_value(
    metric_key: str,
    value: float | None,
    currency: str | None,
    unit: str,
) -> str:
    if value is None:
        return "Unavailable"
    if metric_key in _PERCENT_METRICS or metric_key == "fcf_yield":
        if unit == "ratio":
            return f"{value * 100:.1f}%"
        if unit in ("percent", "%"):
            return f"{value:.1f}%"
        return f"{value:g}"
    if metric_key in ("current_ratio", "debt_to_equity"):
        return f"{value:.2f}x"
    if metric_key == "shares_outstanding":
        return f"{value:,.0f}"
    if unit == "currency_per_share":
        return f"{value:g} {currency or 'currency'}/share"
    if unit == "currency":
        return f"{value:,.0f}"
    return f"{value:g}"


def _render_observation_context(
    item: FinancialObservation,
    *,
    prefix: str = "",
) -> None:
    st.caption(
        f"{prefix}{item.definition} · scale {item.source_scale:g} · "
        f"source {item.provenance.source_id} · "
        f"publication {item.provenance.publication_date or 'unknown'} · "
        f"observed {item.provenance.observed_at.isoformat()}"
    )


def _render_research_evidence(result: CompanyEvidenceLoadResult) -> None:
    outcome = result.outcome
    st.caption(f"Stored research: {outcome.state} · issuer {outcome.association_state}")
    if outcome.association_reason:
        st.info(outcome.association_reason)
    for failure in outcome.failures:
        st.warning(failure)
    for claim in outcome.claims:
        st.write(claim.summary or f"{claim.topic}: {claim.value} {claim.unit or ''}")
        st.caption(
            f"{claim.kind} · {claim.qualifications} · source {claim.provenance.source_id} · "
            f"captured {claim.provenance.observed_at.isoformat()} · "
            f"publication {claim.provenance.publication_date or 'unknown'}"
        )
        st.caption(
            f"{claim.provenance.locator or 'Source locator unavailable'} · "
            f"{claim.provenance.source_url or 'Source URL unavailable'}"
        )
