"""Bounded workers for a single application process and a single SQLite store."""

from dataclasses import dataclass
import logging
import threading

from .guardrails import NemoGuard
from .service import Worker


log = logging.getLogger(__name__)


@dataclass
class _Slot:
    worker: object = None
    owner: int | None = None
    prepared: bool = False
    ready: bool = False


class _ClaimGate:
    """Serialize claims with closing, while leaving provider calls concurrent."""

    def __init__(self, pool):
        self.pool = pool

    def claim(self):
        with self.pool._condition:
            if self.pool._closed:
                return None
            return self.pool.store.claim()

    def __getattr__(self, name):
        return getattr(self.pool.store, name)


class _IntakeGuard:
    # Intake masking is stateless: never borrow a busy slot's guard runtime.
    mask_input = staticmethod(NemoGuard.mask_input)

    def __init__(self, pool):
        self.pool = pool

    @property
    def status(self):
        with self.pool._condition:
            statuses = [getattr(s.worker.guard, 'status', 'disabled')
                        for s in self.pool._slots if s.worker is not None]
        if not statuses:
            return 'not_loaded'
        return statuses[0] if len(set(statuses)) == 1 else 'mixed'


class WorkerPool:
    """Own fixed execution slots; factories must return independent instances.

    ``run_once`` uses an idle slot without creating a thread, and returns False
    when closed, saturated, or out of jobs. ``close`` drains in-flight work and
    waits for resources to be unused before closing them. Instances cannot restart.
    """

    def __init__(self, store, service_factory, drafter_factory, guard_factory,
                 telemetry_factory, concurrency=2, preload=False):
        if isinstance(concurrency, bool) or not isinstance(concurrency, int) or concurrency < 1:
            raise ValueError('concurrency must be a positive integer')
        self.store = store
        self.service_factory = service_factory
        self.drafter_factory = drafter_factory
        self.guard_factory = guard_factory
        self.telemetry_factory = telemetry_factory
        self.concurrency, self.preload = concurrency, preload
        self.wake_event = threading.Event()
        self._condition = threading.Condition()
        self._closed = False
        self._started = False
        self._recovered = False
        self._close_complete = threading.Event()
        self._slots = [_Slot() for _ in range(concurrency)]
        self._threads = []
        self._store_gate = _ClaimGate(self)
        self.guard = _IntakeGuard(self)

    def _recover(self):
        # Caller holds the condition; also covers manual run_once before start.
        if not self._recovered:
            self.store.recover_processing()
            self._recovered = True

    @staticmethod
    def _dispose(resources):
        seen = set()
        for resource in resources:
            if resource is None or id(resource) in seen:
                continue
            seen.add(id(resource))
            close = getattr(resource, 'close', None)
            if callable(close):
                try:
                    close()
                except Exception:
                    log.warning('worker_pool_resource_close_failed')

    def _prepare(self, slot):
        if slot.worker is not None:
            return
        resources = []
        try:
            drafter = self.drafter_factory()
            resources.append(drafter)
            guard = self.guard_factory()
            resources.append(guard)
            telemetry = self.telemetry_factory()
            resources.append(telemetry)
            worker = Worker(self._store_gate, self.service_factory, drafter, guard, telemetry)
        except Exception:
            self._dispose(resources)
            raise
        # Publish only after construction; the slot remains exclusively reserved.
        with self._condition:
            slot.worker = worker
        ready = True
        if guard is not None and getattr(guard, 'enabled', False):
            try:
                result = guard.check('input', 'What is GST?', run_shadow=False, run_primary=False)
                if result.get('status') in {'blocked', 'unavailable'}:
                    ready = False
            except Exception:
                # Preserve Worker's fail-closed checks on actual requests.
                log.warning('worker_pool_guard_warmup_failed')
                ready = False
        if self.preload:
            try:
                worker.service = self.service_factory()
                if worker.service is None:
                    ready = False
            except Exception:
                # Worker retries initialization and keeps the normal review path.
                log.warning('worker_pool_preload_failed')
                ready = False
        with self._condition:
            slot.ready = ready

    def _execute(self, slot):
        try:
            try:
                self._prepare(slot)
            finally:
                with self._condition:
                    slot.prepared = True
                    self._condition.notify_all()
            return slot.worker.run_once()
        finally:
            with self._condition:
                slot.owner = None
                self._condition.notify_all()

    def run_once(self):
        with self._condition:
            if self._closed:
                return False
            slot = next((s for s in self._slots if s.owner is None), None)
            if slot is None:
                return False
            self._recover()
            slot.owner = threading.get_ident()
        return self._execute(slot)

    def wait_ready(self, timeout=60):
        """Wait for all slot preparation attempts; False on failure/timeout/close.

        Start the pool first. This reports startup preparation, not provider
        health after startup; failed preload remains unready even if a later
        query's lazy initialization succeeds.
        """
        with self._condition:
            self._condition.wait_for(
                lambda: self._closed or all(s.prepared for s in self._slots),
                timeout=timeout,
            )
            return not self._closed and all(s.prepared and s.ready for s in self._slots)

    def _loop(self, slot):
        while True:
            with self._condition:
                if self._closed:
                    return
                if slot.owner is not None:
                    self._condition.wait(.25)
                    continue
                slot.owner = threading.get_ident()
            try:
                worked = self._execute(slot)
            except Exception:
                log.warning('worker_pool_iteration_failed')
                worked = False
            if not worked:
                self.wake_event.wait(.25)
                self.wake_event.clear()

    def start(self):
        with self._condition:
            if self._closed or self._started:
                return
            self._recover()
            self._started = True
            # Never call Worker.start: it would recover other slots' live jobs.
            for index, slot in enumerate(self._slots):
                thread = threading.Thread(target=self._loop, args=(slot,),
                                          name=f'gst-pool-{index}', daemon=True)
                thread.start()
                self._threads.append(thread)

    def close(self):
        with self._condition:
            if any(s.owner == threading.get_ident() for s in self._slots):
                raise RuntimeError('close must be called outside a pool job')
            first_closer = not self._closed
            self._closed = True
            self.wake_event.set()
            self._condition.notify_all()
        if not first_closer:
            self._close_complete.wait()
            return
        try:
            for thread in self._threads:
                thread.join()
            with self._condition:
                self._condition.wait_for(lambda: all(s.owner is None for s in self._slots))
            resources = []
            for slot in self._slots:
                if slot.worker is not None:
                    resources.extend([slot.worker.service, slot.worker.drafter,
                                      slot.worker.guard, slot.worker.telemetry])
            self._dispose(resources)
        finally:
            self._close_complete.set()
