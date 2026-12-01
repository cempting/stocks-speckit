from concurrent.futures import CancelledError
from dataclasses import FrozenInstanceError
from threading import Event

import pytest

from market_leadership.application.progressive_loading import (
    ProgressiveCoordinator,
    WorkRequest,
)


def test_work_requests_are_immutable() -> None:
    request = WorkRequest("session-a", 1, "chart")
    with pytest.raises(FrozenInstanceError):
        request.generation = 2


def test_queue_is_bounded_and_cancelled_work_does_not_run() -> None:
    started = Event()
    release = Event()
    cancelled_ran = Event()
    coordinator = ProgressiveCoordinator(max_pending=2)

    def blocked() -> str:
        started.set()
        assert release.wait(5)
        return "first"

    try:
        first = coordinator.submit(WorkRequest("a", 1, "one"), blocked)
        assert started.wait(2)
        second = coordinator.submit(
            WorkRequest("a", 1, "two"), lambda: cancelled_ran.set()
        )
        with pytest.raises(RuntimeError, match="capacity"):
            coordinator.submit(WorkRequest("b", 1, "three"), lambda: "third")
        coordinator.cancel_session("a")
        with pytest.raises(CancelledError):
            second.result(timeout=2)
        release.set()
        assert first.result(timeout=2).value == "first"
        assert not cancelled_ran.is_set()
    finally:
        release.set()
        coordinator.shutdown()


def test_results_are_bound_to_owning_session_and_generation() -> None:
    coordinator = ProgressiveCoordinator(max_pending=2)
    try:
        a = coordinator.submit(WorkRequest("a", 1, "chart"), lambda: "A")
        b = coordinator.submit(WorkRequest("b", 2, "chart"), lambda: "B")
        result_a = a.result(timeout=2)
        result_b = b.result(timeout=2)
        assert result_a.request == WorkRequest("a", 1, "chart")
        assert result_a.value == "A"
        assert result_b.request == WorkRequest("b", 2, "chart")
        assert result_b.value == "B"
    finally:
        coordinator.shutdown()


def test_worker_failure_is_observable_and_capacity_is_released() -> None:
    coordinator = ProgressiveCoordinator(max_pending=1)

    def fail() -> str:
        raise ValueError("controlled failure")

    try:
        result = coordinator.submit(WorkRequest("a", 1, "chart"), fail)
        with pytest.raises(ValueError, match="controlled failure"):
            result.result(timeout=2)
        next_result = coordinator.submit(WorkRequest("a", 1, "next"), lambda: "ok")
        assert next_result.result(timeout=2).value == "ok"
    finally:
        coordinator.shutdown()


def test_cancelled_queue_entries_remain_bounded_until_worker_drains_them() -> None:
    started = Event()
    release = Event()
    coordinator = ProgressiveCoordinator(max_pending=2)

    def blocked() -> None:
        started.set()
        assert release.wait(5)

    try:
        running = coordinator.submit(WorkRequest("a", 1, "running"), blocked)
        assert started.wait(2)
        queued = coordinator.submit(WorkRequest("a", 1, "queued"), lambda: None)
        coordinator.cancel_session("a")
        assert queued.cancelled()
        with pytest.raises(RuntimeError, match="capacity"):
            coordinator.submit(WorkRequest("b", 1, "new"), lambda: None)
        release.set()
        running.result(timeout=2)
    finally:
        release.set()
        coordinator.shutdown()


def test_worker_does_not_use_streamlit_context(monkeypatch: pytest.MonkeyPatch) -> None:
    import streamlit

    class ForbiddenSessionState:
        def __getattr__(self, _name: str) -> object:
            raise AssertionError("worker accessed Streamlit session state")

        def __getitem__(self, _key: str) -> object:
            raise AssertionError("worker accessed Streamlit session state")

        def __setitem__(self, _key: str, _value: object) -> None:
            raise AssertionError("worker accessed Streamlit session state")

    monkeypatch.setattr(streamlit, "session_state", ForbiddenSessionState())
    coordinator = ProgressiveCoordinator(max_pending=1)
    try:
        result = coordinator.submit(WorkRequest("a", 1, "chart"), lambda: 1)
        assert result.result(timeout=2).value == 1
    finally:
        coordinator.shutdown()
    with pytest.raises(RuntimeError, match="shut"):
        coordinator.submit(WorkRequest("a", 1, "late"), lambda: 1)
