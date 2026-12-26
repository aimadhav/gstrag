"""Offline stdlib tests for synchronous provider resilience."""

from concurrent.futures import ThreadPoolExecutor
import threading
import time
import unittest
from unittest.mock import Mock, patch

from gst_rag.model_resilience import (
    CircuitBreaker, CircuitOpen, ConcurrencyTimeout, ProviderConcurrency,
)


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def fail(error):
    raise error


class CircuitBreakerTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.breaker = CircuitBreaker(2, 10, clock=self.clock)

    def trip(self):
        for _ in range(2):
            with self.assertRaises(OSError):
                self.breaker.run(lambda: fail(OSError("offline")))

    def test_consecutive_failures_and_success_reset(self):
        error = OSError("same exception")
        with self.assertRaises(OSError) as caught:
            self.breaker.run(lambda: fail(error))
        self.assertIs(caught.exception, error)
        value = object()
        self.assertIs(self.breaker.run(lambda: value), value)
        with self.assertRaises(OSError):
            self.breaker.run(lambda: fail(error))
        self.assertEqual(self.breaker.state, "closed")
        with self.assertRaises(OSError):
            self.breaker.run(lambda: fail(error))
        self.assertEqual(self.breaker.state, "open")

    def test_open_rejects_without_calling_and_boundary_probe_closes(self):
        self.trip()
        call = Mock(return_value="recovered")
        self.clock.advance(9.999)
        with self.assertRaises(CircuitOpen):
            self.breaker.run(call)
        call.assert_not_called()
        self.clock.now = 110.0
        self.assertEqual(self.breaker.state, "open")
        self.assertEqual(self.breaker.run(call), "recovered")
        call.assert_called_once_with()
        self.assertEqual(self.breaker.state, "closed")

    def test_failed_probe_restarts_entire_cooldown(self):
        self.trip()
        self.clock.advance(10)
        with self.assertRaises(OSError):
            self.breaker.run(lambda: fail(OSError()))
        self.clock.advance(9)
        with self.assertRaises(CircuitOpen):
            self.breaker.run(lambda: None)
        self.clock.advance(1)
        self.breaker.run(lambda: None)
        self.assertEqual(self.breaker.state, "closed")

    def test_only_one_half_open_probe_and_no_lock_during_call(self):
        self.trip()
        self.clock.advance(10)
        entered, release = threading.Event(), threading.Event()

        def probe():
            self.assertEqual(self.breaker.state, "half_open")
            entered.set()
            self.assertTrue(release.wait(3))
            return "ok"

        with ThreadPoolExecutor(max_workers=9) as pool:
            future = pool.submit(self.breaker.run, probe)
            try:
                self.assertTrue(entered.wait(3))
                call = Mock()
                others = [pool.submit(self.breaker.run, call) for _ in range(8)]
                for other in others:
                    with self.assertRaises(CircuitOpen):
                        other.result(timeout=3)
                call.assert_not_called()
            finally:
                release.set()
            self.assertEqual(future.result(timeout=3), "ok")

    def test_stale_success_or_failure_cannot_change_new_epoch(self):
        for stale_error in (None, OSError("old failure")):
            with self.subTest(stale_error=stale_error):
                self.setUp()
                entered, release = threading.Event(), threading.Event()

                def old_call():
                    entered.set()
                    self.assertTrue(release.wait(3))
                    if stale_error:
                        raise stale_error
                    return "old result"

                with ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(self.breaker.run, old_call)
                    try:
                        self.assertTrue(entered.wait(3))
                        self.trip()
                        self.clock.advance(10)
                        self.breaker.run(lambda: "probe")
                    finally:
                        release.set()
                    if stale_error:
                        with self.assertRaises(OSError):
                            future.result(timeout=3)
                    else:
                        self.assertEqual(future.result(timeout=3), "old result")
                # Old failure must not count against the recovered circuit.
                with self.assertRaises(OSError):
                    self.breaker.run(lambda: fail(OSError()))
                self.assertEqual(self.breaker.state, "closed")

    def test_old_success_does_not_close_open_circuit(self):
        def call():
            self.trip()
            return "old"

        self.assertEqual(self.breaker.run(call), "old")
        self.assertEqual(self.breaker.state, "open")

    def test_simultaneous_failures_reach_threshold(self):
        breaker = CircuitBreaker(8, clock=self.clock)
        barrier = threading.Barrier(8)

        def call():
            barrier.wait(timeout=3)
            raise OSError("offline")

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(breaker.run, call) for _ in range(8)]
            for future in futures:
                with self.assertRaises(OSError):
                    future.result(timeout=3)
        self.assertEqual(breaker.state, "open")

    def test_exception_classifier_preserves_errors_and_failure_count(self):
        breaker = CircuitBreaker(2, clock=self.clock,
                                 is_failure=lambda exc: isinstance(exc, OSError))
        for error in (OSError(), ValueError(), OSError()):
            with self.assertRaises(type(error)) as caught:
                breaker.run(lambda: fail(error))
            self.assertIs(caught.exception, error)
        self.assertEqual(breaker.state, "open")

    def test_neutral_probe_and_cancellation_reopen_without_becoming_stuck(self):
        for error in (ValueError(), KeyboardInterrupt()):
            with self.subTest(error=error):
                breaker = CircuitBreaker(1, 10, clock=self.clock,
                                         is_failure=lambda exc: isinstance(exc, OSError))
                with self.assertRaises(OSError):
                    breaker.run(lambda: fail(OSError()))
                self.clock.advance(10)
                with self.assertRaises(type(error)):
                    breaker.run(lambda: fail(error))
                self.assertEqual(breaker.state, "open")
                self.clock.advance(10)
                breaker.run(lambda: None)
                self.assertEqual(breaker.state, "closed")

    def test_classifier_exception_does_not_strand_probe(self):
        classifier = Mock(return_value=True)
        breaker = CircuitBreaker(1, 0, clock=self.clock, is_failure=classifier)
        with self.assertRaises(OSError):
            breaker.run(lambda: fail(OSError()))
        classifier.side_effect = RuntimeError("classifier bug")
        with self.assertRaises(RuntimeError):
            breaker.run(lambda: fail(OSError()))
        self.assertEqual(breaker.state, "open")
        breaker.run(lambda: None)
        self.assertEqual(breaker.state, "closed")

    def test_cancellation_in_closed_state_does_not_count(self):
        breaker = CircuitBreaker(1)
        with self.assertRaises(KeyboardInterrupt):
            breaker.run(lambda: fail(KeyboardInterrupt()))
        self.assertEqual(breaker.state, "closed")

    def test_invalid_configuration(self):
        for threshold in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                CircuitBreaker(threshold)
        for timeout in (-1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                CircuitBreaker(recovery_timeout=timeout)


class ProviderConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.gate = ProviderConcurrency(1, clock=self.clock)

    def test_return_and_release_on_success_exception_and_cancellation(self):
        value = object()
        self.assertIs(self.gate.run(lambda: value, deadline=101), value)
        for error in (OSError(), KeyboardInterrupt()):
            with self.assertRaises(type(error)) as caught:
                self.gate.run(lambda: fail(error), deadline=101)
            self.assertIs(caught.exception, error)
            self.assertEqual(self.gate.run(lambda: "released", deadline=101), "released")

    def test_expired_deadline_never_calls_client(self):
        for deadline in (99, 100):
            call = Mock()
            with self.assertRaises(ConcurrencyTimeout):
                self.gate.run(call, deadline=deadline)
            call.assert_not_called()

    def test_expiry_after_acquisition_releases_slot(self):
        clock = Mock(side_effect=[100, 101, 100, 100])
        gate = ProviderConcurrency(1, clock=clock)
        call = Mock()
        with self.assertRaises(ConcurrencyTimeout):
            gate.run(call, deadline=101)
        call.assert_not_called()
        self.assertEqual(gate.run(lambda: "free", deadline=101), "free")

    def test_wait_uses_remaining_budget_and_platform_timeout_bound(self):
        with patch("gst_rag.model_resilience.threading.BoundedSemaphore") as factory:
            semaphore = factory.return_value
            gate = ProviderConcurrency(1, clock=self.clock)

            def acquire(*, timeout):
                self.assertEqual(timeout, 2)
                self.clock.advance(2)
                return False

            semaphore.acquire.side_effect = acquire
            with self.assertRaises(ConcurrencyTimeout):
                gate.run(lambda: self.fail("must not call"), deadline=102)
            semaphore.release.assert_not_called()
            semaphore.acquire.side_effect = None
            semaphore.acquire.return_value = True
            gate.run(lambda: None, deadline=1e30)
            self.assertEqual(semaphore.acquire.call_args.kwargs["timeout"], threading.TIMEOUT_MAX)

    def test_real_contention_times_out_then_reuses_slot(self):
        gate = ProviderConcurrency(1)
        call = Mock()
        with ThreadPoolExecutor(max_workers=1) as pool:
            with gate.slot(deadline=time.monotonic() + 3):
                future = pool.submit(gate.run, call, deadline=time.monotonic() + 0.02)
                with self.assertRaises(ConcurrencyTimeout):
                    future.result(timeout=3)
            call.assert_not_called()
            self.assertEqual(gate.run(lambda: "ok", deadline=time.monotonic() + 3), "ok")

    def test_active_calls_never_exceed_capacity(self):
        gate = ProviderConcurrency(2)
        barrier = threading.Barrier(3)
        release = threading.Event()

        def hold():
            barrier.wait(timeout=3)
            self.assertTrue(release.wait(3))

        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [pool.submit(gate.run, hold, deadline=time.monotonic() + 3)
                       for _ in range(2)]
            try:
                barrier.wait(timeout=3)
                blocked = pool.submit(gate.run, lambda: self.fail("third active call"),
                                      deadline=time.monotonic() + 0.02)
                with self.assertRaises(ConcurrencyTimeout):
                    blocked.result(timeout=3)
            finally:
                release.set()
            for future in futures:
                future.result(timeout=3)

    def test_waiter_is_admitted_when_holder_releases(self):
        gate = ProviderConcurrency(1)
        waiting = threading.Event()

        def waiter():
            waiting.set()
            return gate.run(lambda: "admitted", deadline=time.monotonic() + 3)

        with ThreadPoolExecutor(max_workers=1) as pool:
            with gate.slot(deadline=time.monotonic() + 3):
                future = pool.submit(waiter)
                self.assertTrue(waiting.wait(3))
                self.assertFalse(future.done())
            self.assertEqual(future.result(timeout=3), "admitted")

    def test_deadline_does_not_interrupt_running_call(self):
        def call():
            self.clock.advance(5)
            return "completed"

        self.assertEqual(self.gate.run(call, deadline=101), "completed")
        with self.assertRaises(ConcurrencyTimeout):
            self.gate.run(lambda: None, deadline=101)

    def test_invalid_configuration_and_deadlines(self):
        for capacity in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                ProviderConcurrency(capacity)
        for deadline in (float("inf"), float("-inf"), float("nan")):
            with self.assertRaises(ValueError):
                self.gate.run(lambda: None, deadline=deadline)

    def test_queue_timeout_does_not_count_as_provider_failure(self):
        breaker = CircuitBreaker(1, clock=self.clock)
        with self.assertRaises(ConcurrencyTimeout):
            self.gate.run(lambda: breaker.run(lambda: None), deadline=100)
        self.assertEqual(breaker.state, "closed")


if __name__ == "__main__":
    unittest.main()
