"""Process-local resilience for synchronous clients; no retries or provider calls."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import math
import threading
import time
from typing import TypeVar


T = TypeVar("T")


class CircuitOpen(RuntimeError):
    """Admission rejected because the circuit is open or a probe is running."""


class ConcurrencyTimeout(TimeoutError):
    """No provider slot was admitted before the monotonic deadline."""


class CircuitBreaker:
    """Count consecutive failures and admit exactly one probe after cooldown.

    ``is_failure`` classifies exceptions without replacing them. It must be a
    fast, pure function. By default every Exception counts; BaseException-only
    cancellations never count. Older admissions cannot change a newer epoch.
    """

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 30.0,
        *,
        clock: Callable[[], float] = time.monotonic,
        is_failure: Callable[[Exception], bool] | None = None,
    ) -> None:
        if type(failure_threshold) is not int or failure_threshold < 1:
            raise ValueError("failure_threshold must be a positive integer")
        if not math.isfinite(recovery_timeout) or recovery_timeout < 0:
            raise ValueError("recovery_timeout must be finite and nonnegative")
        self._threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._clock = clock
        self._is_failure = is_failure if is_failure is not None else lambda exc: True
        self._lock = threading.Lock()
        self._state = "closed"
        self._failures = 0
        self._opened_at = 0.0
        self._epoch = 0

    @property
    def state(self) -> str:
        """Snapshot: open remains open until a caller actually starts a probe."""
        with self._lock:
            return self._state

    def _open(self) -> None:
        # Caller holds _lock.
        self._state = "open"
        self._opened_at = self._clock()
        self._epoch += 1

    def run(self, call: Callable[[], T]) -> T:
        with self._lock:
            if self._state == "half_open":
                raise CircuitOpen("provider recovery probe in progress")
            if self._state == "open":
                if self._clock() - self._opened_at < self._recovery_timeout:
                    raise CircuitOpen("provider circuit open")
                self._state = "half_open"
            epoch = self._epoch
            probe = self._state == "half_open"

        # Never hold the state lock while executing client code.
        try:
            result = call()
        except BaseException as exc:
            try:
                failed = isinstance(exc, Exception) and self._is_failure(exc)
            finally:
                # Even cancellation or a broken classifier must free a probe.
                with self._lock:
                    if epoch == self._epoch and probe:
                        self._open()
            with self._lock:
                if epoch == self._epoch and failed:
                    self._failures += 1
                    if self._failures >= self._threshold:
                        self._open()
            raise
        else:
            with self._lock:
                if epoch == self._epoch:
                    self._failures = 0
                    if probe:
                        self._state = "closed"
                        self._epoch += 1
            return result


class ProviderConcurrency:
    """Bound active synchronous calls with a deadline-bounded semaphore wait.

    A deadline is an absolute value from the injected monotonic clock. This
    controls admission only; it cannot interrupt a running synchronous call.
    """

    def __init__(
        self, max_concurrency: int, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        if type(max_concurrency) is not int or max_concurrency < 1:
            raise ValueError("max_concurrency must be a positive integer")
        self._semaphore = threading.BoundedSemaphore(max_concurrency)
        self._clock = clock

    @contextmanager
    def slot(self, *, deadline: float) -> Iterator[None]:
        """Acquire until deadline and release on every exit, including cancellation."""
        if not math.isfinite(deadline):
            raise ValueError("deadline must be finite")
        while True:
            remaining = deadline - self._clock()
            if remaining <= 0:
                raise ConcurrencyTimeout("provider concurrency deadline expired")
            if self._semaphore.acquire(timeout=min(remaining, threading.TIMEOUT_MAX)):
                break
        try:
            # A wakeup at/after the deadline is not permission to start a call.
            if self._clock() >= deadline:
                raise ConcurrencyTimeout("provider concurrency deadline expired")
            yield
        finally:
            self._semaphore.release()

    def run(self, call: Callable[[], T], *, deadline: float) -> T:
        with self.slot(deadline=deadline):
            return call()
