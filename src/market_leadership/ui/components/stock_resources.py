"""External research links for the selected verified listing."""

import re
from urllib.parse import quote, urlencode

import streamlit as st

from market_data.domain.catalog import Listing


def _us_ticker(listing: Listing) -> str | None:
    ticker = listing.ticker
    if (
        ticker is not None
        and ticker == listing.provider_symbol
        and re.fullmatch(r"[A-Z]{1,5}", ticker)
        and listing.region_id == "US"
    ):
        return ticker
    return None


def stock_resource_links(listing: Listing) -> tuple[tuple[str, str], ...]:
    symbol = listing.provider_symbol
    if (
        not listing.eligible
        or listing.instrument_type != "stock"
        or not symbol
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.^=-]{0,31}", symbol)
        or ".." in symbol
    ):
        return ()
    links = [("Yahoo Finance", f"https://finance.yahoo.com/quote/{quote(symbol, safe='')}/")]
    ticker = _us_ticker(listing)
    if ticker is not None:
        if listing.exchange in ("NASDAQ", "NYSE", "AMEX"):
            tv_symbol = quote(f"{listing.exchange}-{ticker}", safe="")
            links.append(("TradingView", f"https://www.tradingview.com/symbols/{tv_symbol}/"))
        links.append(("Finviz", f"https://finviz.com/quote.ashx?{urlencode({'t': ticker})}"))
        links.append(("Winston Daily", f"https://winstondaily.com/stocks/{quote(ticker, safe='')}"))
    return tuple(links)


def render_stock_resources(listing: Listing | None) -> None:
    if listing is None:
        return
    links = stock_resource_links(listing)
    if not links:
        return
    st.markdown("**External research**")
    for label, url in links:
        st.link_button(label, url)
    st.caption(
        "External sites may show current data, require an account, or use different symbols."
    )
    if listing.region_id == "US":
        st.markdown("**Ownership and disclosed transactions**")
        ticker = _us_ticker(listing)
        quiver_url = (
            f"https://www.quiverquant.com/congresstrading/stock/{quote(ticker, safe='')}"
            if ticker is not None
            else "https://www.quiverquant.com/congresstrading/"
        )
        for label, url in (
            ("SEC EDGAR: Forms 4 and 13F", "https://www.sec.gov/edgar/search/"),
            ("House financial disclosures", "https://disclosures-clerk.house.gov/FinancialDisclosure"),
            ("Senate financial disclosures", "https://efdsearch.senate.gov/search/"),
            ("Quiver congressional trading", quiver_url),
        ):
            st.link_button(label, url)
        st.caption(
            "SEC, House and Senate links require manual searches; Quiver does too when no "
            "direct ticker link is available. Insider and congressional disclosures are "
            "delayed; 13F filings describe quarterly holdings, not real-time trades."
        )
