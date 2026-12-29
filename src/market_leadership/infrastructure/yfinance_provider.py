import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from importlib import import_module
from threading import Lock
from time import sleep
from typing import Any, Literal, cast

import numpy as np
import pandas as pd

from market_leadership.application.ports import (
    DataPointRequest,
    MarketDataContext,
    PriceRequestIntent,
    ProviderCapability,
)
from market_leadership.infrastructure.provider_errors import (
    ProviderRequestError,
    is_retryable_provider_failure,
    retry_delay,
    retryable_status_code,
)
from market_leadership.infrastructure.provider_validation import canonicalize_daily_history

yf = import_module("yfinance")
_RATE_LIMIT_ERROR = cast(type[Exception], yf.exceptions.YFRateLimitError)

_download_lock = Lock()
logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class HistoryOutcome:
    state: Literal["available", "unavailable", "error"]
    history: pd.DataFrame | None = None
    reason: str | None = None


class YFinanceProvider:
    provider_id = "yfinance"

    @staticmethod
    def capabilities() -> tuple[ProviderCapability, ...]:
        return (
            ProviderCapability(
                data_point="daily_history",
                markets=frozenset({"US"}),
                frequencies=frozenset({"1d"}),
                currencies=frozenset({"USD"}),
                return_bases=frozenset({"adjusted"}),
            ),
        )

    def fetch_canonical(self, request: DataPointRequest) -> dict[str, pd.DataFrame]:
        if not any(capability.covers(request) for capability in self.capabilities()):
            raise NotImplementedError(
                f"yfinance does not provide verified canonical {request.data_point} "
                "for the requested market, frequency, currency and return basis"
            )
        return self.fetch_daily_history(request.identifiers, start=request.start, end=request.end)

    def __init__(
        self,
        downloader: Callable[..., pd.DataFrame] | None = None,
        retry_limit: int = 2,
        sleeper: Callable[[float], None] = sleep,
        utcnow: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        if not 0 <= retry_limit <= 2:
            raise ValueError("retry_limit must be between zero and two")
        self._retry_limit = retry_limit
        self._sleeper = sleeper
        self._utcnow = utcnow
        self._downloader: Callable[..., pd.DataFrame] = downloader or cast(
            Callable[..., pd.DataFrame], yf.download
        )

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
        del force, context
        PriceRequestIntent(intent)
        if end < start:
            raise ValueError("history end date must not precede its start")
        normalized = tuple(sorted({symbol.strip().upper() for symbol in symbols}))
        if not normalized or any(not symbol for symbol in normalized):
            raise ValueError("at least one non-empty symbol is required")
        if intent == "diagnostic" and len(normalized) != 1:
            raise ValueError("diagnostic requires exactly one symbol")
        batch_size = 1 if intent == "retry" else 5
        result: dict[str, pd.DataFrame] = {}
        for offset in range(0, len(normalized), batch_size):
            batch = normalized[offset : offset + batch_size]
            downloaded = self._download(
                batch, start=start, end=end, diagnostic=intent == "diagnostic"
            )
            result.update(
                {symbol: self._extract_symbol(downloaded, symbol, batch) for symbol in batch}
            )
        return canonicalize_daily_history(
            result,
            normalized,
            start=start,
            end=end,
            source_id=self.provider_id,
        )

    def fetch_daily_history_outcomes(
        self,
        symbols: tuple[str, ...],
        *,
        start: date,
        end: date,
        intent: str = "acquire",
    ) -> dict[str, HistoryOutcome]:
        PriceRequestIntent(intent)
        if end < start:
            raise ValueError("history end date must not precede its start")
        normalized = tuple(sorted({symbol.strip().upper() for symbol in symbols}))
        if not normalized or any(not symbol for symbol in normalized):
            raise ValueError("at least one non-empty symbol is required")
        if intent == "diagnostic" and len(normalized) != 1:
            raise ValueError("diagnostic requires exactly one symbol")
        batch_size = 1 if intent == "retry" else 5
        outcomes: dict[str, HistoryOutcome] = {}
        for offset in range(0, len(normalized), batch_size):
            batch = normalized[offset : offset + batch_size]
            try:
                downloaded = self._download(
                    batch, start=start, end=end, diagnostic=intent == "diagnostic"
                )
            except ProviderRequestError as error:
                reason = "Provider request timeout" if error.kind == "timeout" else str(error)
                outcomes.update(
                    {symbol: HistoryOutcome("error", reason=reason) for symbol in batch}
                )
                continue
            for symbol in batch:
                try:
                    history = canonicalize_daily_history(
                        {symbol: self._extract_symbol(downloaded, symbol, batch)},
                        (symbol,),
                        start=start,
                        end=end,
                        source_id=self.provider_id,
                    )[symbol]
                except (TypeError, ValueError):
                    outcomes[symbol] = HistoryOutcome(
                        "error", reason="Provider returned invalid daily history"
                    )
                    continue
                outcomes[symbol] = (
                    HistoryOutcome(
                        "unavailable", reason="Provider returned an ambiguous empty result"
                    )
                    if history.empty
                    else HistoryOutcome("available", history=history)
                )
        return outcomes

    def _download(
        self, symbols: tuple[str, ...], *, start: date, end: date, diagnostic: bool
    ) -> pd.DataFrame:
        downloaded: pd.DataFrame | None = None
        retries = 0 if diagnostic else self._retry_limit
        for attempt in range(retries + 1):
            try:
                # yfinance 0.2.66 resets process-global state for each download.
                with _download_lock:
                    if diagnostic:
                        history = cast(Callable[..., pd.DataFrame], yf.Ticker(symbols[0]).history)
                        downloaded = history(
                            start=start.isoformat(),
                            end=(end + timedelta(days=1)).isoformat(),
                            interval="1d",
                            auto_adjust=True,
                            actions=True,
                            timeout=10,
                            raise_errors=True,
                        )
                    else:
                        downloaded = self._downloader(
                            tickers=list(symbols),
                            start=start.isoformat(),
                            end=(end + timedelta(days=1)).isoformat(),
                            interval="1d",
                            auto_adjust=True,
                            actions=True,
                            progress=False,
                            group_by="ticker",
                            threads=False,
                            timeout=10,
                        )
                break
            except Exception as error:
                retryable = is_retryable_provider_failure(error) or isinstance(
                    error, _RATE_LIMIT_ERROR
                )
                status_code = retryable_status_code(error)
                if retryable and attempt < retries:
                    delay = retry_delay(
                        error,
                        attempt=attempt,
                        now=self._utcnow(),
                        rate_limited=status_code == 429 or isinstance(error, _RATE_LIMIT_ERROR),
                    )
                    if delay is not None:
                        self._sleeper(delay)
                        continue
                raise ProviderRequestError(
                    self.provider_id,
                    "daily history",
                    retryable=retryable,
                    status_code=status_code,
                    kind="timeout" if isinstance(error, TimeoutError) else None,
                ) from None
        assert downloaded is not None
        return downloaded

    @staticmethod
    def _extract_symbol(
        downloaded: pd.DataFrame,
        symbol: str,
        requested_symbols: tuple[str, ...],
    ) -> pd.DataFrame:
        if downloaded.empty:
            return YFinanceProvider._empty_history()

        symbol_frame: Any
        if isinstance(downloaded.columns, pd.MultiIndex):
            if symbol in downloaded.columns.get_level_values(0):
                symbol_frame = downloaded[symbol]
            elif symbol in downloaded.columns.get_level_values(1):
                symbol_frame = downloaded.xs(symbol, axis=1, level=1)
            else:
                return YFinanceProvider._empty_history()
        elif len(requested_symbols) == 1:
            symbol_frame = downloaded
        else:
            return YFinanceProvider._empty_history()

        normalized = symbol_frame.copy()
        normalized.columns = [
            {
                "stock splits": "split_ratio",
                "split ratio": "split_ratio",
            }.get(str(column).strip().lower(), str(column).strip().lower())
            for column in normalized.columns
        ]
        if not {"close", "volume"}.issubset(normalized.columns):
            raise ValueError(f"Daily history for {symbol} lacks canonical columns")
        has_adjusted_ohlc = {"open", "high", "low"}.issubset(normalized.columns)
        columns = (
            ["open", "high", "low", "close", "volume"] if has_adjusted_ohlc else ["close", "volume"]
        )
        has_split_evidence = "split_ratio" in normalized.columns
        if has_split_evidence:
            columns.append("split_ratio")
        result = normalized.loc[:, columns].dropna(how="all").sort_index().copy()
        complete = result.loc[:, ["close", "volume"]].notna().all(axis=1)
        if complete.any():
            result = result.loc[: result.index[complete][-1]]
        result.index = pd.DatetimeIndex(result.index).tz_localize(None)
        if has_adjusted_ohlc:
            prices = result[["open", "high", "low", "close"]].apply(
                pd.to_numeric, errors="coerce"
            )
            valid_values = np.isfinite(prices).all(axis=1) & (prices > 0).all(axis=1)
            inconsistent = valid_values & (
                (prices["high"] < prices[["open", "low", "close"]].max(axis=1))
                | (prices["low"] > prices[["open", "high", "close"]].min(axis=1))
            )
            if inconsistent.any():
                dates = ", ".join(result.index[inconsistent].strftime("%Y-%m-%d"))
                logger.warning(
                    "yfinance returned inconsistent OHLC for %s on %s; "
                    "open, high and low are unavailable for those dates",
                    symbol,
                    dates,
                )
                result.loc[inconsistent, ["open", "high", "low"]] = float("nan")
        split_actions_complete = has_split_evidence and result["split_ratio"].notna().all()
        has_split_action = split_actions_complete and (result["split_ratio"] > 0).any()
        result.attrs["adjusted_ohlc"] = has_adjusted_ohlc
        result.attrs["volume_comparable"] = (
            has_adjusted_ohlc and split_actions_complete and not has_split_action
        )
        return result

    @staticmethod
    def _empty_history() -> pd.DataFrame:
        return pd.DataFrame(
            {
                "close": pd.Series(dtype="float64"),
                "volume": pd.Series(dtype="float64"),
            }
        )
