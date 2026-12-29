from dataclasses import replace
from datetime import date
from uuid import uuid4

import pandas as pd
import pytest

from market_leadership.application.consolidation_windows import historical_industry_medians
from market_leadership.ui.cache import (
    TechnicalHistoryRequest,
    evaluate_technical_assessment,
    load_technical_history,
)
from tests.contract.test_technical_assessment import _case
from tests.integration.test_historical_consolidation import _histories, _Snapshot
from tests.support.technical_assessment_fixtures import daily_history


def _request() -> TechnicalHistoryRequest:
    return TechnicalHistoryRequest(
        provider_id="fixture",
        industry_id="industry-1",
        listing_ids=("listing-1",),
        symbols=("A",),
        start=date(2026, 10, 1),
        end=date(2026, 10, 23),
        catalog_revision="catalog-1",
        membership_revision="membership-1",
        authority_revision="authority-1",
        generation=str(uuid4()),
    )


def test_cache_hit_revalidates_authority_and_context() -> None:
    request = _request()
    calls: list[str] = []
    authorized = True

    def validate() -> None:
        if not authorized:
            raise PermissionError("authority revoked")

    def fetch() -> dict[str, pd.DataFrame]:
        calls.append("fetch")
        return {"A": daily_history(start="2026-10-01", end="2026-10-23")}

    load_technical_history(request, validate=validate, fetch=fetch)
    load_technical_history(request, validate=validate, fetch=fetch)
    assert calls == ["fetch"]
    authorized = False
    with pytest.raises(PermissionError, match="revoked"):
        load_technical_history(request, validate=validate, fetch=fetch)
    assert calls == ["fetch"]


def test_failed_refresh_does_not_reuse_prior_generation() -> None:
    request = _request()
    calls: list[str] = []

    def fetch() -> dict[str, pd.DataFrame]:
        calls.append("fetch")
        if len(calls) == 2:
            raise RuntimeError("refresh failed")
        return {"A": daily_history(start="2026-10-01", end="2026-10-23")}

    def validate() -> None:
        pass

    load_technical_history(request, validate=validate, fetch=fetch)
    refreshed = replace(request, generation=str(uuid4()))
    with pytest.raises(RuntimeError, match="refresh failed"):
        load_technical_history(refreshed, validate=validate, fetch=fetch)
    load_technical_history(refreshed, validate=validate, fetch=fetch)
    assert len(calls) == 3


def test_revocation_during_acquisition_does_not_publish_cached_data() -> None:
    request = _request()
    checks = 0
    calls = 0

    def validate() -> None:
        nonlocal checks
        checks += 1
        if checks == 2:
            raise PermissionError("authority revoked during fetch")

    def fetch() -> dict[str, pd.DataFrame]:
        nonlocal calls
        calls += 1
        return {"A": daily_history(start="2026-10-01", end="2026-10-23")}

    with pytest.raises(PermissionError):
        load_technical_history(request, validate=validate, fetch=fetch)
    load_technical_history(request, validate=validate, fetch=fetch)
    assert calls == 2


def test_incomplete_response_is_visible_but_never_cached_as_success() -> None:
    request = replace(_request(), listing_ids=("listing-1", "listing-2"), symbols=("A", "B"))
    calls = 0

    def fetch() -> dict[str, pd.DataFrame]:
        nonlocal calls
        calls += 1
        return {"A": daily_history(start="2026-10-01", end="2026-10-23")}

    def validate() -> None:
        pass

    assert set(load_technical_history(request, validate=validate, fetch=fetch)) == {"A"}
    assert set(load_technical_history(request, validate=validate, fetch=fetch)) == {"A"}
    assert calls == 2


def test_assessment_cache_fences_history_values_and_metadata() -> None:
    history, context, _ = _case()
    symbols = ("A", "B", "C", "D", "E")
    frames = _histories(symbols)
    peers = historical_industry_medians(
        _Snapshot(recent=symbols, earlier=symbols),
        scope="scope",
        industry_id=context.industry_id,
        source_id=context.source_id,
        cutoffs=context.expected_sessions[-10:],
        fetch_history=lambda requested, **kwargs: {symbol: frames[symbol] for symbol in requested},
    )
    args = {"context": context, "peer_medians": peers, "cache_context": ("listing", "revision")}
    first = evaluate_technical_assessment(history, **args)
    assert first.total == 100
    modified = history.copy()
    modified.loc[modified.index[-1], "volume"] = 1000
    assert evaluate_technical_assessment(modified, **args).total == 75
    mismatched = history.copy()
    mismatched.attrs["source_id"] = "other"
    assert evaluate_technical_assessment(mismatched, **args).total is None
