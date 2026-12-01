"""Deterministic, network-free controls for progressive-loading tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from threading import Event, Lock

import pandas as pd

type ItemKey = tuple[str, str]


@dataclass(frozen=True)
class Invocation:
    kind: str
    item: str


class FixtureRateLimitError(ConnectionError):
    status_code = 429

    def __init__(self, retry_after: float) -> None:
        if retry_after < 0:
            raise ValueError("retry_after must be non-negative")
        super().__init__("Controlled provider rate limit")
        self.headers = {"Retry-After": str(retry_after)}


@dataclass
class ControlledItem:
    value: object = None
    error: Exception | None = None
    release: Event = field(default_factory=Event)


class ControlledProvider:
    """Block individual fixture requests until a test releases their outcomes."""

    provider_id = "yfinance"

    def __init__(self, *, wait_timeout: float = 10.0) -> None:
        if wait_timeout <= 0:
            raise ValueError("wait_timeout must be positive")
        self._timeout = wait_timeout
        self._lock = Lock()
        self._items: dict[ItemKey, ControlledItem] = {}
        self._calls: list[Invocation] = []

    def hold(self, kind: str, item: str) -> None:
        with self._lock:
            key = (kind, item)
            if key in self._items and not self._items[key].release.is_set():
                raise ValueError(f"fixture item already configured: {key}")
            self._items[key] = ControlledItem()

    def resolve(
        self,
        kind: str,
        item: str,
        *,
        value: object = None,
        error: Exception | None = None,
    ) -> None:
        if value is not None and error is not None:
            raise ValueError("a fixture item cannot have both a value and an error")
        with self._lock:
            control = self._items[(kind, item)]
            if control.release.is_set():
                raise ValueError(f"fixture item already resolved: {(kind, item)}")
            control.value = value
            control.error = error
            control.release.set()

    def request(self, kind: str, item: str) -> object:
        with self._lock:
            control = self._items[(kind, item)]
            self._calls.append(Invocation(kind, item))
        if not control.release.wait(self._timeout):
            raise TimeoutError(f"fixture item was not released: {(kind, item)}")
        if control.error is not None:
            raise control.error
        return control.value

    def invocations(self) -> tuple[Invocation, ...]:
        with self._lock:
            return tuple(self._calls)

    def is_held(self, kind: str, item: str) -> bool:
        with self._lock:
            return (kind, item) in self._items

    def request_if_held(self, kind: str, item: str) -> object:
        with self._lock:
            configured = (kind, item) in self._items
            if not configured:
                self._calls.append(Invocation(kind, item))
                return None
        return self.request(kind, item)

    def fetch_daily_history(
        self,
        symbols: tuple[str, ...],
        *,
        start: date,
        end: date,
        force: bool = False,
    ) -> dict[str, pd.DataFrame]:
        del start, end, force
        histories: dict[str, pd.DataFrame] = {}
        for symbol in symbols:
            result = self.request("history", symbol)
            if not isinstance(result, pd.DataFrame):
                raise TypeError(f"fixture history for {symbol} must be a DataFrame")
            histories[symbol] = result.copy()
        return histories


@dataclass
class ControlledClock:
    now: float = 0.0
    sleeps: list[float] = field(default_factory=list)

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("sleep duration must be non-negative")
        self.sleeps.append(seconds)
        self.now += seconds
