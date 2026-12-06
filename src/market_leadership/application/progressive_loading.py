"""Bounded process-local execution for independent acquisition requests."""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True, slots=True)
class WorkRequest:
    session_id: str
    generation: int
    identity: str

    def __post_init__(self) -> None:
        if not self.session_id or not self.identity or self.generation < 0:
            raise ValueError("Work requires a session, identity and non-negative generation")


@dataclass(frozen=True, slots=True)
class WorkResult:
    request: WorkRequest
    value: object


class ProgressiveCoordinator:
    def __init__(self, *, max_pending: int) -> None:
        if max_pending < 1:
            raise ValueError("max_pending must be positive")
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="progressive")
        self._lock = Lock()
        self._futures: dict[Future[WorkResult], str] = {}
        self._max_pending = max_pending
        self._closed = False

    def submit(self, request: WorkRequest, acquire: Callable[[], object]) -> Future[WorkResult]:
        with self._lock:
            if self._closed:
                raise RuntimeError("Progressive coordinator is shut down")
            active = sum(
                not future.done() or future.cancelled() for future in self._futures
            )
            if active >= self._max_pending:
                raise RuntimeError("Progressive coordinator capacity exhausted")
            future: Future[WorkResult] = Future()
            self._executor.submit(self._execute, future, request, acquire)
            self._futures[future] = request.session_id
        return future

    def cancel_session(self, session_id: str) -> None:
        with self._lock:
            futures = tuple(
                future for future, owner in self._futures.items() if owner == session_id
            )
        for future in futures:
            future.cancel()

    def shutdown(self) -> None:
        with self._lock:
            self._closed = True
            futures = tuple(self._futures)
        for future in futures:
            future.cancel()
        self._executor.shutdown(wait=True)

    def _execute(
        self, future: Future[WorkResult], request: WorkRequest, acquire: Callable[[], object]
    ) -> None:
        try:
            if future.set_running_or_notify_cancel():
                try:
                    value = acquire()
                except BaseException as error:
                    future.set_exception(error)
                else:
                    future.set_result(WorkResult(request, value))
        finally:
            with self._lock:
                self._futures.pop(future, None)
