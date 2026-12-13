"""Local-only browser harness for the real Discovery and stock-lookup workflows."""

from __future__ import annotations

import os
import shutil
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import streamlit as st

from market_data.catalog import CatalogSnapshot, load_release
from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.company_evidence import CompanyEvidenceOutcome, CompanyEvidenceRequest
from market_leadership.application.load_company_evidence import CompanyEvidenceLoadResult
from market_leadership.application.ports import MarketDataContext
from tests.company_evidence_helpers import financial_assessment, verified_association
from tests.fixtures.catalogs.ui import pagination_release, publish_entry
from tests.fixtures.progressive_loading import ControlledProvider, FixtureRateLimitError


class FixtureMarketProvider:
    provider_id = "yfinance"

    def __init__(self, controls: ControlledProvider) -> None:
        self.controls = controls

    def fetch_daily_history(
        self,
        symbols: tuple[str, ...],
        *,
        start: date,
        end: date,
        force: bool = False,
        context: tuple[MarketDataContext, ...] = (),
        intent: str = "acquire",
    ) -> dict[str, pd.DataFrame]:
        del force, context, intent
        result: dict[str, pd.DataFrame] = {}
        for symbol in symbols:
            self.controls.request_if_held("history", symbol)
            index = pd.bdate_range(start=start, end=end)
            result[symbol] = pd.DataFrame(
                {"close": [100.0 + n / 100 for n in range(len(index))], "volume": 1000.0},
                index=index,
            )
        return result


@st.cache_resource
def fixture_resources() -> tuple[ControlledProvider, TemporaryDirectory[str], Path]:
    directory = TemporaryDirectory(prefix="progressive-loading-fixture-")
    root = Path(directory.name)
    source = Path(__file__).parent / "catalogs" / "reviewed-us"
    catalog = root / "catalog"
    shutil.copytree(source, catalog)
    manifest = catalog / "manifest.json"
    if os.environ.get("PAGINATION_FIXTURE") == "1":
        pagination_release(manifest, 121)
    entry = publish_entry(manifest)
    snapshot = load_release(manifest)
    store = CompanyEvidenceFiles(root / "evidence")
    if os.environ.get("PAGINATION_FIXTURE") != "1":
        store.save_association(
            verified_association(
                instrument_id="test-stock-1",
                listing_id="test-listing-1",
                provider_symbol="TEST_STOCK_1",
                exchange="TESTEX",
                catalog_revision=snapshot.catalog_revision,
            ),
            expected_revision=None,
        )
    store.save_source_assessment(financial_assessment(), expected_revision=None)
    return ControlledProvider(wait_timeout=120), directory, entry


def _disable_network(*_args: object, **_kwargs: object) -> None:
    raise ValueError("Live market-data access is disabled in this fixture")


def main() -> None:
    st.set_page_config(page_title="Progressive loading fixture", layout="wide")
    if st.config.get_option("server.address") not in {"127.0.0.1", "localhost", "::1"}:
        st.error("This test harness must be bound to a loopback address.")
        return
    controls, temporary, catalog = fixture_resources()
    root = Path(temporary.name)
    os.environ["MARKET_CATALOG_MANIFEST_PATH"] = str(catalog)
    os.environ["COMPANY_EVIDENCE_ROOT"] = str(root / "evidence")
    os.environ["MARKET_DATA_SOURCE_CACHE_PATH"] = str(root / "cache")

    if st.query_params.get("fixture") == "control":
        st.title("Fixture controls")
        st.caption("Open this controller in a separate tab from the workflow.")
        kind = st.selectbox("Request type", ["catalog", "history", "evidence"])
        item = st.text_input("Item", value="catalog" if kind == "catalog" else "TEST_STOCK_1")
        if st.button("Hold item"):
            try:
                controls.hold(kind, item)
                st.success(f"Held {kind}/{item}")
            except ValueError as error:
                st.error(str(error))
        if st.button("Release item"):
            try:
                controls.resolve(kind, item)
                st.success(f"Released {kind}/{item}")
            except (KeyError, ValueError) as error:
                st.error(str(error))
        if st.button("Fail item"):
            try:
                controls.resolve(kind, item, error=ValueError("Controlled fixture failure"))
                st.success(f"Failed {kind}/{item}")
            except (KeyError, ValueError) as error:
                st.error(str(error))
        retry_after = st.number_input("Retry-After seconds", min_value=0.0, value=1.0)
        if st.button("Rate limit item"):
            try:
                controls.resolve(kind, item, error=FixtureRateLimitError(retry_after))
                st.success(f"Rate limited {kind}/{item}")
            except (KeyError, ValueError) as error:
                st.error(str(error))
        st.write("Fixture requests received:", controls.invocations())
        return

    import yfinance

    import market_leadership.bootstrap as bootstrap
    import market_leadership.ui.cache as ui_cache
    import market_leadership.ui.workflows.discovery_page as discovery
    import market_leadership.ui.workflows.stock_lookup as lookup

    provider = FixtureMarketProvider(controls)
    bootstrap.build_request_provider = lambda *_args, **_kwargs: provider
    yfinance.download = _disable_network
    yfinance.Ticker = _disable_network

    def load_evidence(
        request: CompanyEvidenceRequest,
        _catalog: object,
        **_kwargs: object,
    ) -> CompanyEvidenceLoadResult:
        symbol = request.association.provider_symbol
        controls.request_if_held("evidence", symbol)
        now = datetime.now(UTC)
        return CompanyEvidenceLoadResult(
            request.association,
            CompanyEvidenceOutcome("complete", (), (), (), now, now, now),
            None,
        )

    bootstrap.load_selected_company_evidence = load_evidence
    def load_catalog(path: str) -> CatalogSnapshot:
        controls.request_if_held("catalog", "catalog")
        return ui_cache.load_catalog_snapshot(path)

    discovery.load_catalog_snapshot = load_catalog
    lookup.load_catalog_snapshot = load_catalog
    workflow = st.radio("Workflow", ["Discovery", "Find a stock"], horizontal=True)
    if workflow == "Discovery":
        discovery.render_discovery(configure_page=False)
    else:
        lookup.render_stock_lookup(configure_page=False)


main()
