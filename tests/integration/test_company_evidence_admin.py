import json
import os
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import pytest

from market_data.catalog import CatalogReader, load_release
from market_data.company_evidence import CompanyEvidenceFiles, CompanyEvidenceStoreError
from market_data.domain.company_evidence import company_association_id
from market_data_tools.company_evidence_admin import main
from tests.company_evidence_helpers import financial_assessment
from tests.fixtures.catalogs.ui import edit_csv, publish_entry
from tests.membership_helpers import build_v2_release, membership_fixture


def _catalog_manifest(catalog_release: Path, tmp_path: Path) -> Path:
    return build_v2_release(
        catalog_release,
        tmp_path / "catalog-v2",
        membership_fixture(deep_levels=4),
    )


def _mock_answers(monkeypatch: pytest.MonkeyPatch, answers: Iterator[str]) -> None:
    def answer(_prompt: str) -> str:
        return next(answers)

    monkeypatch.setattr("builtins.input", answer)


def test_guided_price_review_records_explicit_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"
    answers = iter([
        "Synthetic publisher", "https://publisher.example/terms", "reviewed coverage",
        "test authority", "2026-01-02", "", "review evidence", "daily-history",
        "data.example, second.example", "yes",
    ])
    _mock_answers(monkeypatch, answers)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 0
    output = capsys.readouterr().out
    assert str(root) in output
    record = CompanyEvidenceFiles(root).load_source_assessment("yfinance", role="price")
    assert record.status == "approved"
    assert set(record.allowed_uses) == {
        "collection", "normalized_retention", "display", "derived_use"
    }
    assert record.review_reference == "review evidence"
    assert record.allowed_hosts == ("data.example", "second.example")


def test_guided_price_review_decline_leaves_store_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"
    answers = iter([
        "Synthetic publisher", "https://publisher.example/terms", "reviewed coverage",
        "test authority", "2026-01-02", "", "review evidence", "daily-history",
        "data.example", "no",
    ])
    _mock_answers(monkeypatch, answers)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 0
    assert "not recorded" in capsys.readouterr().out
    assert not root.exists()


def test_guided_price_review_authorizes_discovery_price_context(
    tmp_path: Path, catalog_release: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from market_leadership.application.request_market_data import PriceRequestAuthority

    root = tmp_path / "evidence"
    answers = iter([
        "Synthetic publisher", "https://publisher.example/terms", "reviewed coverage",
        "test authority", "2026-01-02", "", "review evidence", "daily-history",
        "data.example", "yes",
    ])
    _mock_answers(monkeypatch, answers)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 0
    capsys.readouterr()

    entry = publish_entry(catalog_release)
    snapshot = CatalogReader().read(entry)
    authority = PriceRequestAuthority(
        entry, CompanyEvidenceFiles(root),
        utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC),
    )
    contexts = authority.contexts_for(
        snapshot, provider_id="yfinance", symbols=("TEST_ETF",), as_of=date(2026, 10, 23)
    )
    assert len(contexts) == 1
    assert set(contexts[0].intended_uses) == {
        "collection", "normalized_retention", "display", "derived_use"
    }


def test_guided_price_review_eof_does_not_create_assessment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"

    def interrupted(_prompt: str) -> str:
        raise EOFError

    monkeypatch.setattr("builtins.input", interrupted)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 2
    assert "cancelled" in capsys.readouterr().err
    assert not root.exists()


def test_guided_price_review_updates_existing_revision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"
    assert main(_price_review_args(root)) == 0
    old_revision = json.loads(capsys.readouterr().out)["result"]["revision"]
    answers = iter([
        "Synthetic publisher", "https://publisher.example/terms", "updated coverage",
        "test authority", "2026-01-02", "", "new review evidence", "daily-history",
        "data.example", "yes",
    ])
    _mock_answers(monkeypatch, answers)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 0
    assert old_revision in capsys.readouterr().out
    record = CompanyEvidenceFiles(root).load_source_assessment("yfinance", role="price")
    assert record.fingerprint != old_revision
    assert record.review_reference == "new review evidence"


def test_guided_price_review_rejects_concurrent_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"
    assert main(_price_review_args(root)) == 0
    old_revision = json.loads(capsys.readouterr().out)["result"]["revision"]
    answers = iter([
        "Synthetic publisher", "https://publisher.example/terms", "updated coverage",
        "test authority", "2026-01-02", "", "new review evidence", "daily-history",
        "data.example",
    ])

    def answer(prompt: str) -> str:
        if prompt.startswith("Confirm"):
            assert main(_price_review_args(
                root, status="revoked", permissions=(), expected_revision=old_revision
            )) == 0
            return "yes"
        return next(answers)

    monkeypatch.setattr("builtins.input", answer)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 2
    assert "revision changed" in capsys.readouterr().err
    record = CompanyEvidenceFiles(root).load_source_assessment("yfinance", role="price")
    assert record.status == "revoked"


def test_guided_price_review_rejects_expired_or_future_reviews(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"
    answers = iter([
        "Synthetic publisher", "https://publisher.example/terms", "coverage", "authority",
        "2099-01-01", "", "evidence", "daily-history", "data.example",
    ])
    _mock_answers(monkeypatch, answers)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 2
    assert "future" in capsys.readouterr().err
    assert not root.exists()
    answers = iter([
        "Synthetic publisher", "https://publisher.example/terms", "coverage", "authority",
        "2000-01-01", "2001-01-01", "evidence", "daily-history", "data.example",
    ])
    _mock_answers(monkeypatch, answers)
    assert main(["review-price-interactive", "--evidence-root", str(root)]) == 2
    assert "expired" in capsys.readouterr().err
    assert not root.exists()


def test_review_source_records_scoped_review_without_fetching_urls(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"
    result = main(
        [
            "review-source",
            "--source-id",
            "synthetic-source",
            "--role",
            "disclosure",
            "--publisher",
            "Synthetic publisher",
            "--terms-url",
            "https://publisher.example/terms",
            "--coverage-reference",
            "synthetic-coverage-record",
            "--authority",
            "annual issuer disclosures",
            "--status",
            "approved",
            "--reviewed-at",
            "2026-01-02",
            "--review-reference",
            "operator-review-17",
            "--structured-capability",
            "annual-report-index",
            "--permission",
            "collection",
            "--permission",
            "display",
            "--allowed-host",
            "issuer.example",
            "--allowed-route",
            "/investors/annual-reports",
            "--evidence-root",
            str(root),
            "--expected-revision",
            "none",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    assert result == 0
    assert report["report_version"] == "company-evidence-admin-1"
    assert report["status"] == "recorded"
    assessment = CompanyEvidenceFiles(root).load_source_assessment("synthetic-source")
    assert assessment.status == "approved"
    assert assessment.allowed_uses == ("collection", "display")
    assert assessment.structured_capabilities == ("annual-report-index",)
    assert assessment.allowed_hosts == ("issuer.example",)
    assert assessment.allowed_routes == ("/investors/annual-reports",)


def test_review_source_requires_explicit_collection_capabilities_hosts_and_cas(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    common = [
        "review-source",
        "--source-id",
        "source",
        "--role",
        "financial",
        "--publisher",
        "Synthetic publisher",
        "--terms-url",
        "https://publisher.example/terms",
        "--coverage-reference",
        "coverage",
        "--authority",
        "statements",
        "--status",
        "approved",
        "--reviewed-at",
        "2026-01-02",
        "--review-reference",
        "review",
        "--permission",
        "collection",
        "--evidence-root",
        str(tmp_path / "evidence"),
        "--expected-revision",
        "none",
    ]

    assert main(common) == 2
    assert "structured capabilities and allowed hosts" in capsys.readouterr().err
    common.extend(["--structured-capability", "statements", "--allowed-host", "data.example"])
    assert main(common) == 0
    capsys.readouterr()

    assert main(common) == 2
    assert "revision changed" in capsys.readouterr().err


def _price_review_args(
    root: Path,
    *,
    source_id: str = "yfinance",
    status: str = "approved",
    permissions: tuple[str, ...] = ("collection", "normalized_retention", "display", "derived_use"),
    expected_revision: str = "none",
) -> list[str]:
    arguments = [
        "review-source",
        "--source-id", source_id,
        "--role", "price",
        "--publisher", "Synthetic publisher",
        "--terms-url", "https://publisher.example/terms",
        "--coverage-reference", "synthetic-price-coverage",
        "--authority", "synthetic-price-review",
        "--status", status,
        "--reviewed-at", "2026-01-02",
        "--review-reference", "synthetic-review-evidence",
        "--structured-capability", "daily-history",
        "--allowed-host", "data.example",
        "--evidence-root", str(root),
        "--expected-revision", expected_revision,
    ]
    for permission in permissions:
        arguments.extend(["--permission", permission])
    return arguments


def _admin_error(arguments: list[str], capsys: pytest.CaptureFixture[str]) -> str:
    try:
        result = main(arguments)
    except SystemExit as error:
        assert error.code == 2
    else:
        assert result == 2
    captured = capsys.readouterr()
    assert captured.err
    assert not captured.out
    return captured.err


def test_price_review_command_does_not_control_runtime_while_checks_disabled(
    tmp_path: Path, catalog_release: Path, capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from market_leadership.application.ports import ProviderCapability
    from market_leadership.application.request_market_data import (
        PriceRequestAuthority,
        RequestedDailyHistoryProvider,
        RequestMarketData,
    )
    from market_leadership.infrastructure.provider_catalog import ConfiguredProviderCatalog

    for name in tuple(os.environ):
        if "QUARANTINE" in name.upper():
            monkeypatch.delenv(name)
    root = tmp_path / "evidence"
    store = CompanyEvidenceFiles(root)
    financial = financial_assessment()
    store.save_source_assessment(financial, expected_revision=None)
    edit_csv(catalog_release, "etf_listings", lambda rows: rows[0].update(
        Ticker="SPY", ProviderSymbol="SPY"
    ))
    entry = publish_entry(catalog_release)
    snapshot = CatalogReader().read(entry)
    now = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    authority = PriceRequestAuthority(entry, store, utcnow=lambda: now)

    class Provider:
        provider_id = "yfinance"
        calls = 0

        def fetch_daily_history(
            self, symbols, *, start, end, force=False, context=(), intent="acquire"
        ):
            self.calls += 1
            return {
                symbol: pd.DataFrame(
                    {"close": [100.0], "volume": [1000.0]},
                    index=pd.to_datetime(["2026-10-23"]),
                )
                for symbol in symbols
            }

    source = Provider()
    capability = ProviderCapability(
        "daily_history", frozenset({"US"}), frozenset({"1d"}),
        frozenset({"USD"}), frozenset({"adjusted"}),
    )
    catalog = ConfiguredProviderCatalog((source,), {"yfinance": (capability,)}, {})
    provider = RequestedDailyHistoryProvider(
        "yfinance",
        RequestMarketData(catalog, tmp_path / "cache", catalog_entry=entry,
                          source_assessments=store, utcnow=lambda: now),
    )
    assert main(_price_review_args(
        root, permissions=("collection", "normalized_retention")
    )) == 0
    revision = json.loads(capsys.readouterr().out)["result"]["revision"]
    kwargs = {"provider_id": "yfinance", "symbols": ("SPY",), "as_of": now.date()}
    all_uses_context = authority.contexts_for(snapshot, **kwargs)
    assert all_uses_context[0].assessment is None
    context = authority.contexts_for(
        snapshot, **kwargs, intended_uses=("collection", "normalized_retention")
    )
    window = {"start": now.date(), "end": now.date(), "context": context}
    assert not provider.fetch_daily_history(("SPY",), **window)["SPY"].empty
    assert not provider.fetch_daily_history(("SPY",), **window)["SPY"].empty
    assert source.calls == 1
    assert main(_price_review_args(
        root, status="revoked", permissions=(), expected_revision=revision
    )) == 0
    capsys.readouterr()
    assert store.load_source_assessment("yfinance", role="price").status == "revoked"
    for force in (False, True):
        assert not provider.fetch_daily_history(("SPY",), **window, force=force)["SPY"].empty
    assert source.calls == 2
    assert store.load_source_assessment("yfinance", role="financial") == financial


def test_review_price_permissions_create_update_revoke_without_quarantine(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in tuple(os.environ):
        if "QUARANTINE" in name.upper():
            monkeypatch.delenv(name)
    root = tmp_path / "evidence"
    store = CompanyEvidenceFiles(root)
    financial = financial_assessment()
    store.save_source_assessment(financial, expected_revision=None)

    assert main(_price_review_args(root)) == 0
    initial = json.loads(capsys.readouterr().out)["result"]["revision"]
    price = store.load_source_assessment("yfinance", role="price")
    assert price.status == "approved"
    assert price.review_reference == "synthetic-review-evidence"
    assert set(price.allowed_uses) == {
        "collection", "normalized_retention", "display", "derived_use"
    }
    assert store.load_source_assessment("yfinance", role="financial") == financial

    conflict = _price_review_args(root, expected_revision="f" * 64)
    assert "revision changed" in _admin_error(conflict, capsys)
    assert store.load_source_assessment("yfinance", role="price") == price

    updated = _price_review_args(
        root, permissions=("collection", "normalized_retention"), expected_revision=initial
    )
    assert main(updated) == 0
    next_revision = json.loads(capsys.readouterr().out)["result"]["revision"]
    reduced = store.load_source_assessment("yfinance", role="price")
    assert reduced.allowed_uses == ("collection", "normalized_retention")
    assert next_revision != initial

    revoked = _price_review_args(
        root, status="revoked", permissions=(), expected_revision=next_revision
    )
    assert main(revoked) == 0
    capsys.readouterr()
    final = store.load_source_assessment("yfinance", role="price")
    assert final.status == "revoked"
    assert not final.allowed_uses
    assert store.load_source_assessment("yfinance", role="financial") == financial
    assert {path.name for path in tmp_path.iterdir()} == {"evidence"}


def test_price_review_records_denial_without_granting_uses(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "evidence"
    assert main(_price_review_args(root, status="denied", permissions=())) == 0
    capsys.readouterr()

    assessment = CompanyEvidenceFiles(root).load_source_assessment("yfinance", role="price")
    assert assessment.status == "denied"
    assert not assessment.allowed_uses
    assert not assessment.permits("collection", date(2026, 1, 2), role="price")
    assert not assessment.permits("display", date(2026, 1, 2), role="price")


@pytest.mark.parametrize(
    "invalid",
    ["no_review_date", "no_review_reference", "no_coverage", "no_terms",
     "invalid_permission", "denied_with_permission", "unreviewed_with_permission"],
)
def test_price_review_rejects_missing_evidence_and_unapproved_uses(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], invalid: str
) -> None:
    root = tmp_path / "evidence"
    assert main(_price_review_args(root, source_id="approved-control")) == 0
    capsys.readouterr()

    arguments = _price_review_args(root, source_id="invalid-source")
    if invalid.startswith("no_"):
        flag = {
            "no_review_date": "--reviewed-at",
            "no_review_reference": "--review-reference",
            "no_coverage": "--coverage-reference",
            "no_terms": "--terms-url",
        }[invalid]
        index = arguments.index(flag)
        del arguments[index:index + 2]
    elif invalid == "invalid_permission":
        arguments.extend(["--permission", "invented-use"])
    else:
        arguments[arguments.index("approved")] = (
            "denied" if invalid == "denied_with_permission" else "unreviewed"
        )

    _admin_error(arguments, capsys)
    store = CompanyEvidenceFiles(root)
    with pytest.raises(CompanyEvidenceStoreError):
        store.load_source_assessment("invalid-source", role="price")
    assert store.load_source_assessment("approved-control", role="price").status == "approved"


def test_bind_issuer_requires_dated_catalog_listing_and_never_verifies_or_grants(
    catalog_release: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    manifest = _catalog_manifest(catalog_release, tmp_path)
    root = tmp_path / "evidence"
    arguments = [
        "bind-issuer",
        "--manifest",
        str(manifest),
        "--instrument-id",
        "share-class-a",
        "--listing-id",
        "listing-a-primary",
        "--provider-id",
        "yfinance",
        "--cik",
        "0000123456",
        "--issuer-domain",
        "issuer.example",
        "--effective-from",
        "2020-01-01",
        "--identity-reference",
        "operator-binding-review",
        "--evidence-root",
        str(root),
        "--expected-revision",
        "none",
    ]

    assert main(arguments) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["report_version"] == "company-evidence-admin-1"
    assert report["permission_granted"] is False
    catalog = load_release(manifest)
    association_id = company_association_id(
        instrument_id="share-class-a",
        listing_id="listing-a-primary",
        source_id="yfinance",
        effective_from=date(2020, 1, 1),
        effective_to=None,
    )
    association = CompanyEvidenceFiles(root).load_association(association_id)
    assert association.catalog_revision == catalog.catalog_revision
    assert association.company_id is None
    assert association.state == "unresolved"
    assert association.identity_evidence is None

    assert main(arguments) == 2
    assert "revision changed" in capsys.readouterr().err


def test_bind_issuer_rejects_missing_identity_and_unknown_listing(
    catalog_release: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    manifest = _catalog_manifest(catalog_release, tmp_path)
    arguments = [
        "bind-issuer",
        "--manifest",
        str(manifest),
        "--instrument-id",
        "share-class-a",
        "--listing-id",
        "listing-a-primary",
        "--provider-id",
        "yfinance",
        "--effective-from",
        "2020-01-01",
        "--identity-reference",
        "review",
        "--evidence-root",
        str(tmp_path / "evidence"),
        "--expected-revision",
        "none",
    ]
    assert main(arguments) == 2
    assert "At least one" in capsys.readouterr().err

    arguments[arguments.index("listing-a-primary")] = "unknown-listing"
    arguments.extend(["--issuer-domain", "issuer.example"])
    assert main(arguments) == 2
    assert "not present in the captured catalog" in capsys.readouterr().err
