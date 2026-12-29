"""Controlled file releases and daily prices for frontend tests."""

import csv
import json
from collections.abc import Callable
from datetime import date
from hashlib import sha256
from pathlib import Path

import pandas as pd
import pytest

from market_data.catalog import load_release


def edit_csv(manifest: Path, role: str, edit: Callable[[list[dict[str, str]]], None]) -> None:
    document = json.loads(manifest.read_text())
    artifact = next(item for item in document["artifacts"] if item["role"] == role)
    path = manifest.parent / artifact["path"]
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        rows = list(reader)
    assert fields is not None
    edit(rows)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    artifact.update(sha256=sha256(path.read_bytes()).hexdigest(), row_count=len(rows))
    document["catalog_revision"] = "0" * 64
    manifest.write_text(json.dumps(document))


def publish_entry(manifest: Path) -> Path:
    document = json.loads(manifest.read_text())
    document["catalog_revision"] = load_release(manifest).catalog_revision
    manifest.write_text(json.dumps(document))
    entry = manifest.parent / "CURRENT.json"
    entry.write_text(
        json.dumps(
            {
                "format": "market-catalog-entry-1",
                "release_id": document["release_id"],
                "manifest_path": manifest.name,
                "manifest_sha256": sha256(manifest.read_bytes()).hexdigest(),
            }
        )
    )
    return entry


def detail_release(manifest: Path) -> Path:
    def hierarchy(rows):
        sector = next(row for row in rows if row["NodeType"] == "sector")
        rows.append(
            dict(sector, NodeId="test-financials", SectorId="test-financials", Name="Financials")
        )
        for row in rows:
            if row["NodeId"] == "test-financials":
                continue
            row["SectorId"] = "test-technology"
            if row["NodeType"] == "sector":
                row.update(NodeId="test-technology", Name="Technology")
            if row["NodeId"] == "test-hardware":
                row["SectorId"] = "test-financials"

    def stocks(rows):
        verified = dict(rows[1])
        rows[2].update(
            verified,
            RowId="detail-row-c",
            MembershipId="detail-membership-c",
            ListingId="detail-listing-c",
        )
        for row, suffix, name, industry in zip(
            rows,
            ("aaa", "bbb", "ccc"),
            ("Alpha", "Beta", "Gamma"),
            ("test-cloud", "test-cloud", "test-hardware"),
            strict=True,
        ):
            row.update(
                InstrumentId=f"instrument-{suffix}",
                Ticker=suffix.upper(),
                ProviderSymbol=suffix.upper(),
                Name=name,
                IndustryId=industry,
                SubIndustryId="",
            )

    edit_csv(manifest, "hierarchy", hierarchy)
    edit_csv(manifest, "stocks", stocks)
    edit_csv(
        manifest, "sector_etfs", lambda rows: [row.update(NodeId="test-technology") for row in rows]
    )
    return manifest


def pagination_release(manifest: Path, count: int) -> Path:
    if count < 0:
        raise ValueError("Pagination fixture count must not be negative")

    def stocks(rows: list[dict[str, str]]) -> None:
        verified = next(row for row in rows if row["ListingResolutionState"] == "verified")
        placeholder = dict(verified)
        placeholder["ResolutionState"] = "placeholder"
        for field in (
            "ListingId", "Ticker", "ProviderSymbol", "Exchange", "Currency", "IsPrimary",
            "ListingResolutionState", "ListingEffectiveFrom", "ListingEffectiveTo",
            "ListingSourceId", "ListingApprovalReference",
        ):
            placeholder[field] = ""
        rows.clear()
        for index in range(count):
            unresolved = index == count - 1
            row = dict(placeholder if unresolved else verified)
            suffix = f"{index:03d}"
            row.update(
                RowId=f"page-row-{suffix}",
                MembershipId=f"page-membership-{suffix}",
                InstrumentId=f"page-stock-{suffix}",
                Name=f"Page stock {suffix}",
                IndustryId="test-cloud",
                SubIndustryId="",
            )
            if not unresolved:
                row.update(
                    ListingId=f"page-listing-{suffix}",
                    Ticker=f"PAGE{suffix}",
                    ProviderSymbol=f"PAGE{suffix}",
                )
            rows.append(row)

    edit_csv(manifest, "stocks", stocks)
    return manifest


def bound_classification(manifest: Path, end: str) -> None:
    for role in ("hierarchy", "sector_etfs", "industry_etfs", "sub_industry_etfs"):
        edit_csv(manifest, role, lambda rows: [row.update(EffectiveTo=end) for row in rows])
    edit_csv(
        manifest, "stocks", lambda rows: [row.update(MembershipEffectiveTo=end) for row in rows]
    )
    document = json.loads(manifest.read_text())
    audit = next(item for item in document["artifacts"] if item["role"] == "audit")
    path = manifest.parent / audit["path"]
    records = [json.loads(line) for line in path.read_text().splitlines()]
    for record in records:
        if record["record_type"] == "basket":
            record["payload"]["period"]["end"] = end
    path.write_text("".join(json.dumps(record) + "\n" for record in records))
    audit["sha256"] = sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(document))


class DailyProvider:
    provider_id = "yfinance"

    def __init__(self, calls: list[tuple[str, ...]]) -> None:
        self.calls = calls

    def fetch_daily_history(
        self, symbols: tuple[str, ...], *, start: date, end: date, force: bool = False,
        context: tuple[object, ...] = (), intent: str = "acquire",
    ) -> dict[str, pd.DataFrame]:
        del start, force, context, intent
        self.calls.append(symbols)
        return {
            symbol: pd.DataFrame(
                {"close": [100 + index / 100 for index in range(400)], "volume": [1000] * 400},
                index=pd.bdate_range(end=end, periods=400),
            )
            for symbol in symbols
        }


def configure_ui(
    monkeypatch: pytest.MonkeyPatch, manifest: Path, *, unfiltered: bool = True
) -> list[tuple[str, ...]]:
    from market_data.company_evidence import CompanyEvidenceFiles
    from market_leadership.application.consolidation_windows import clear_industry_range_cache
    from market_leadership.infrastructure.provider_errors import ProviderRequestError
    from tests.company_evidence_helpers import price_assessment

    if unfiltered:
        import streamlit as st

        multiselect = st.multiselect
        filter_keys = {
            "market_leadership.progressive_discovery.industry_filters",
            "market_leadership.progressive_discovery.stock_filters",
        }

        def unfiltered_multiselect(label, *args, **kwargs):
            key = kwargs.get("key")
            marker = f"{key}.test_unfiltered"
            if key in filter_keys and marker not in st.session_state:
                st.session_state[key] = []
                st.session_state[f"{key}_state"] = []
                st.session_state[marker] = True
            return multiselect(label, *args, **kwargs)

        monkeypatch.setattr(st, "multiselect", unfiltered_multiselect)

    def unavailable_fundamentals(*_args, **_kwargs):
        raise ProviderRequestError("fixture", "fundamentals", retryable=False)

    def reject_live_ticker(*_args, **_kwargs):
        raise AssertionError("UI fixtures must not access the live yfinance ticker")

    calls: list[tuple[str, ...]] = []
    clear_industry_range_cache()
    monkeypatch.setenv("MARKET_CATALOG_MANIFEST_PATH", str(publish_entry(manifest)))
    monkeypatch.setenv("MARKET_UNIVERSE_DATABASE_PATH", str(manifest.parent / "unused.sqlite"))
    monkeypatch.setenv("MARKET_DATA_SOURCE_CACHE_PATH", str(manifest.parent / "price-cache"))
    monkeypatch.setenv("INDUSTRY_ETF_OVERRIDES_PATH", str(manifest.parent / "etf-overrides.json"))
    evidence_root = manifest.parent / "synthetic-company-evidence"
    monkeypatch.setenv("COMPANY_EVIDENCE_ROOT", str(evidence_root))
    store = CompanyEvidenceFiles(evidence_root)
    if not any(item.role == "price" for item in store.list_source_assessments()):
        store.save_source_assessment(price_assessment(), expected_revision=None)
    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *args, **kwargs: DailyProvider(calls),
    )
    monkeypatch.setattr(
        "market_leadership.ui.components.technical_assessment.YFinanceProvider",
        lambda **kwargs: DailyProvider([]),
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.load_fundamental_bundle", unavailable_fundamentals
    )
    monkeypatch.setattr(
        "market_leadership.bootstrap.refresh_fundamental_bundle", unavailable_fundamentals
    )
    monkeypatch.setattr("yfinance.Ticker", reject_live_ticker)
    return calls


def configure_pagination_ui(
    monkeypatch: pytest.MonkeyPatch, manifest: Path, count: int, *, unfiltered: bool = True
) -> tuple[list[tuple[str, ...]], list[str]]:
    from market_leadership.application.load_stock_history import StockHistoryBatch
    from market_leadership.application.score_industry import IndustryScoreResult

    calls = configure_ui(monkeypatch, pagination_release(manifest, count), unfiltered=unfiltered)
    verified_calls: list[str] = []

    def verified_history(_provider, *, symbol, as_of, **_kwargs):
        verified_calls.append(symbol)
        return StockHistoryBatch("yfinance", as_of, ())

    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.load_verified_listing_history",
        verified_history,
    )
    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list",
        lambda _snapshot, **kwargs: IndustryScoreResult(kwargs["as_of"], (), ()),
    )
    return calls, verified_calls
