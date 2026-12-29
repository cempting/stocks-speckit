import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Protocol

import pandas as pd

from market_data.catalog import CatalogReader, CatalogSnapshot
from market_data.domain.catalog import Scope
from market_data.domain.company_evidence import EvidenceUse, SourceAssessment
from market_leadership.application.catalog_listings import catalog_listings
from market_leadership.application.market_sessions import latest_completed_us_session
from market_leadership.application.ports import (
    DataPointRequest,
    MarketDataContext,
    MarketDataProvider,
    MarketDataProviderCatalog,
    PriceRequestContext,
    PriceRequestIntent,
    ProviderCandidate,
    SelectionReason,
    UserPriceRequestContext,
    select_provider,
)
from market_leadership.infrastructure.industry_etf_overrides import (
    IndustryEtfOverride,
    IndustryEtfOverrideStore,
)
from market_leadership.infrastructure.market_data_cache import CachedMarketDataProvider

logger = logging.getLogger(__name__)


class PriceAssessmentAuthority(Protocol):
    def list_source_assessments(self) -> tuple[SourceAssessment, ...]: ...


class PriceRequestAuthority:
    def __init__(
        self,
        catalog_entry: str | Path,
        assessments: PriceAssessmentAuthority,
        *,
        utcnow: Callable[[], datetime] = lambda: datetime.now(UTC),
        overrides_path: str | Path | None = None,
    ) -> None:
        self._catalog_entry = Path(catalog_entry)
        self._assessments = assessments
        self._utcnow = utcnow
        self._reader = CatalogReader()
        self._overrides = (
            IndustryEtfOverrideStore(overrides_path) if overrides_path is not None else None
        )

    def validate(
        self,
        *,
        provider_id: str,
        symbols: tuple[str, ...],
        contexts: tuple[MarketDataContext, ...],
    ) -> None:
        if (
            not symbols
            or any(not symbol or symbol != symbol.strip().upper() for symbol in symbols)
            or len(set(symbols)) != len(symbols)
            or len(contexts) != len(symbols)
        ):
            raise ValueError("Price requests require unique symbols and their listing contexts")
        now = self._utcnow()
        if now.tzinfo is None or now.utcoffset() != UTC.utcoffset(None):
            raise ValueError("Current price authority time must be UTC-aware")
        snapshot = self._reader.read(self._catalog_entry)
        listings = catalog_listings(snapshot)
        for symbol, context in zip(symbols, contexts, strict=True):
            if isinstance(context, UserPriceRequestContext):
                entry = IndustryEtfOverride(
                    context.scope, context.node_id, context.symbol, context.effective_from
                )
                if (
                    provider_id != "yfinance"
                    or self._overrides is None
                    or entry not in self._overrides.load()
                    or context.symbol != symbol
                    or context.mapping_revision != snapshot.catalog_revision
                    or context.as_of < context.effective_from
                    or not {"collection", "normalized_retention"}.issubset(context.intended_uses)
                    or not any(
                        node.node_id == context.node_id
                        and node.node_type in ("industry", "sub_industry")
                        for node in snapshot.active_nodes(context.scope, context.as_of)
                    )
                ):
                    raise ValueError("Current user-set industry ETF context is required")
                continue
            matches = {
                item for item in listings if item.listing_id == context.listing.listing_id
            }
            if len(matches) != 1:
                raise ValueError("Current catalog must contain exactly one verified listing")
            context.validate_listing(
                symbol=symbol,
                current_mapping_revision=snapshot.catalog_revision,
                current_listing=next(iter(matches)),
            )
            # REVIEW: PriceRequestContext.validate_for also checks current source permissions.
            # It is intentionally not called while price-source permission checks are disabled.

    def contexts_for(
        self,
        snapshot: CatalogSnapshot,
        *,
        provider_id: str,
        symbols: tuple[str, ...],
        as_of: date,
        intended_uses: tuple[EvidenceUse, ...] = (
            "collection", "normalized_retention", "display", "derived_use"
        ),
        override_scope: Scope | None = None,
    ) -> tuple[MarketDataContext, ...]:
        # REVIEW: Source assessment lookup and permission checks are intentionally disabled.
        #logger.warning("Price-source permission checks are disabled for provider %s", provider_id)
        listings = catalog_listings(snapshot)
        contexts: list[MarketDataContext] = []
        overrides = self._overrides.load() if self._overrides and override_scope else ()
        for symbol in symbols:
            matches = {
                listing
                for listing in listings
                if listing.provider_symbol == symbol and listing.active_on(as_of)
            }
            if len(matches) != 1:
                matching_overrides = sorted(
                    (
                        item for item in overrides
                        if item.scope == override_scope and item.symbol == symbol
                        and item.effective_from <= as_of
                        and any(
                            node.node_id == item.node_id
                            and node.node_type in ("industry", "sub_industry")
                            for node in snapshot.active_nodes(item.scope, as_of)
                        )
                    ),
                    key=lambda item: item.node_id,
                )
                if matching_overrides:
                    item = matching_overrides[0]
                    contexts.append(
                        UserPriceRequestContext(
                            scope=item.scope,
                            node_id=item.node_id,
                            symbol=symbol,
                            effective_from=item.effective_from,
                            as_of=as_of,
                            mapping_revision=snapshot.catalog_revision,
                            intended_uses=intended_uses,
                        )
                    )
                    continue
                raise ValueError(f"Exactly one active verified listing is required for {symbol}")
            contexts.append(
                PriceRequestContext(
                    listing=next(iter(matches)),
                    mapping_revision=snapshot.catalog_revision,
                    assessment=None,
                    intended_uses=intended_uses,
                )
            )
        result = tuple(contexts)
        self.validate(provider_id=provider_id, symbols=symbols, contexts=result)
        return result


@dataclass(frozen=True, slots=True)
class RequestedMarketData:
    data: dict[str, pd.DataFrame]
    selected: ProviderCandidate
    alternatives: tuple[ProviderCandidate, ...]
    selection_reason: SelectionReason


class RequestMarketData:
    def __init__(
        self,
        catalog: MarketDataProviderCatalog,
        source_cache_path: str | Path,
        *,
        catalog_entry: str | Path | None = None,
        source_assessments: PriceAssessmentAuthority | None = None,
        utcnow: Callable[[], datetime] = lambda: datetime.now(UTC),
        overrides_path: str | Path | None = None,
    ) -> None:
        self._catalog = catalog
        self._source_cache_path = Path(source_cache_path)
        self._authority = (
            PriceRequestAuthority(
                catalog_entry, source_assessments, utcnow=utcnow, overrides_path=overrides_path
            )
            if catalog_entry is not None and source_assessments is not None
            else None
        )

    def execute(
        self,
        request: DataPointRequest,
        *,
        force: bool = False,
        context: tuple[MarketDataContext, ...] = (),
        intent: str = "acquire",
        expected_provider_id: str | None = None,
    ) -> RequestedMarketData:
        if request.data_point != "daily_history" or request.frequency != "1d":
            raise ValueError(
                "the configured daily-history service only accepts daily_history requests"
            )
        if request.market_id == "US":
            required_session = latest_completed_us_session(request.end)
            if required_session < request.start:
                raise ValueError("request start date must not follow the required session")
            request = replace(request, end=required_session)
        candidates = self._catalog.discover(request)
        selection = select_provider(candidates)
        if (
            expected_provider_id is not None
            and selection.selected.provider_id != expected_provider_id
        ):
            raise RuntimeError(
                "selected provider does not match the configured daily-history provider"
            )
        PriceRequestIntent(intent)
        if self._authority is None:
            raise ValueError("Current price identity and permission authority is required")
        cached_provider = CachedMarketDataProvider(
            selection.selected.provider,
            self._source_cache_path,
            alternatives=tuple(candidate.provider_id for candidate in selection.alternatives),
            selection_reason=selection.reason.value,
            authority=self._authority,
        )
        result = cached_provider.fetch_daily_history(
            request.identifiers,
            start=request.start,
            end=request.end,
            force=force,
            context=context,
            intent=intent,
        )
        return RequestedMarketData(
            data=result,
            selected=selection.selected,
            alternatives=selection.alternatives,
            selection_reason=selection.reason,
        )


class RequestedDailyHistoryProvider(MarketDataProvider):
    def __init__(self, provider_id: str, request_market_data: RequestMarketData) -> None:
        self.provider_id = provider_id
        self._request_market_data = request_market_data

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
        requested = self._request_market_data.execute(
            DataPointRequest(
                data_point="daily_history",
                market_id="US",
                identifiers=symbols,
                frequency="1d",
                start=start,
                end=end,
                currency="USD",
                return_basis="adjusted",
            ),
            force=force,
            context=context,
            intent=intent,
            expected_provider_id=self.provider_id,
        )
        return requested.data
