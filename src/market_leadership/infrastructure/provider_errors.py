from collections.abc import Mapping
from datetime import datetime
from email.utils import parsedate_to_datetime
from math import isfinite
from typing import cast


class ProviderRequestError(RuntimeError):
    def __init__(
        self,
        provider_id: str,
        operation: str,
        *,
        retryable: bool,
        status_code: int | None = None,
        kind: str | None = None,
    ) -> None:
        detail = f"Provider {provider_id} failed during {operation}"
        if status_code is not None:
            detail += f" (HTTP {status_code})"
        super().__init__(detail)
        self.provider_id = provider_id
        self.operation = operation
        self.retryable = retryable
        self.status_code = status_code
        self.kind = kind


def retryable_status_code(error: Exception) -> int | None:
    status = getattr(error, "status_code", None)
    if status is None:
        status = getattr(error, "status", None)
    if status is None:
        response = getattr(error, "response", None)
        status = getattr(response, "status_code", None)
    return status if isinstance(status, int) else None


def is_retryable_provider_failure(error: Exception) -> bool:
    status_code = retryable_status_code(error)
    return (
        status_code == 429
        or (status_code is not None and 500 <= status_code <= 599)
        or isinstance(error, (TimeoutError, ConnectionError, OSError))
    )


def retry_delay(
    error: Exception, *, attempt: int, now: datetime, rate_limited: bool
) -> float | None:
    """Return a safe retry delay, or None when exposed instructions are uncertain."""
    mappings: list[Mapping[object, object]] = []
    inaccessible = False
    for source in (error, getattr(error, "response", None)):
        if source is None:
            continue
        try:
            headers: object = getattr(source, "headers", None)
        except Exception:
            inaccessible = True
            continue
        if isinstance(headers, Mapping):
            mappings.append(cast(Mapping[object, object], headers))

    instructions: list[float] = []
    for mapping in mappings:
        for key, value in mapping.items():
            if not isinstance(key, str) or key.lower() != "retry-after":
                continue
            if not isinstance(value, str):
                return None
            try:
                delay = float(value)
            except ValueError:
                try:
                    parsed = parsedate_to_datetime(value)
                    if parsed.tzinfo is None:
                        return None
                    delay = max(0.0, (parsed - now).total_seconds())
                except (TypeError, ValueError, OverflowError):
                    return None
            if not isfinite(delay) or delay < 0:
                return None
            instructions.append(delay)
    if len(set(instructions)) > 1:
        return None
    if rate_limited and (not mappings or inaccessible):
        return None
    if inaccessible and not instructions and mappings:
        return None
    delay = max([0.5 * (2**attempt), *instructions])
    return delay if delay <= 10 else None
