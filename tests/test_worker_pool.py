"""Offline concurrency and access checks, using only temporary SQLite stores."""

from concurrent.futures import ThreadPoolExecutor
import json
import logging
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from gst_rag.guardrails import NemoGuard
from gst_rag.store import Store
from gst_rag.telemetry import Telemetry
from gst_rag.worker_pool import WorkerPool


class Resource:
    def __init__(self):
        self.closed = 0

    def close(self):
        self.closed += 1


class Guard(Resource):
    enabled = True
    status = 'ready'
    mask_input = staticmethod(NemoGuard.mask_input)

    def __init__(self):
        super().__init__()
        self.checks = []

    def check(self, kind, text, **options):
        self.checks.append((kind, options))
        return {'status': 'allowed'}


class Tracing(Telemetry):
    def __init__(self):
        super().__init__(False)
        self.closed = 0

    def close(self):
        self.closed += 1


class Drafter(Resource):
    def __init__(self):
        super().__init__()
        self.calls = []

    def draft(self, job, packet):
        self.calls.append(job['id'])
        return packet, 'PRIVATE synthetic draft [S1]'


class Retrieval(Resource):
    def __init__(self, callback=None):
        super().__init__()
        self.callback = callback
        self.plans = []

    def retrieve(self, question, topics, as_of, plan):
        self.plans.append(plan)
        if self.callback:
            self.callback()
        source = 'firm_book' if plan == 'pro' else 'icai_book'
        return {'status': 'review_required', 'generation': 'synthetic',
                'review_reasons': ['synthetic_review'], 'history_used_as_evidence': False,
                'citations': [{'citation_id': 'S1', 'source_type': source,
                               'source_name': 'Synthetic evidence', 'pages': [1],
                               'excerpt': 'PRIVATE synthetic evidence'}]}


class TrackingStore(Store):
    def __init__(self, path):
        self.recoveries = 0
        self.claims = []
        super().__init__(path)

    def recover_processing(self):
        self.recoveries += 1
        return super().recover_processing()

    def claim(self):
        job = super().claim()
        if job:
            self.claims.append(job['id'])
        return job


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(logging.getLogger('gst_rag.request_timing'), 'disabled', True))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = TrackingStore(self.root / 'jobs.sqlite3')
        self.plus = self.store.create_user('plus', 'not-a-real-password-hash')
        self.pro = self.store.create_user('pro', 'not-a-real-password-hash', 'pro')
        self.resources = {kind: [] for kind in ('service', 'drafter', 'guard', 'telemetry')}

    def enqueue(self, user=None):
        return self.store.enqueue((user or self.plus)['id'], 'Explain GST registration',
                                  '2023-03-01', ['other_gst'])

    def pool(self, callback=None, **options):
        def factory(kind, create):
            def build():
                resource = create()
                self.resources[kind].append(resource)
                return resource
            return build
        pool = WorkerPool(self.store, factory('service', lambda: Retrieval(callback)),
                          factory('drafter', Drafter), factory('guard', Guard),
                          factory('telemetry', Tracing), **options)
        self.addCleanup(pool.close)
        return pool

    def wait_until(self, predicate):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if predicate():
                return
            threading.Event().wait(.01)
        self.fail('Timed out waiting for pool state')

    def test_concurrent_acquisition_is_unique_and_dependencies_are_per_slot(self):
        rows = [self.enqueue(self.pro if i % 2 else self.plus) for i in range(10)]
        barrier = threading.Barrier(3)
        release = threading.Event()
        self.addCleanup(release.set)

        def block():
            barrier.wait(timeout=5)
            if not release.wait(5):
                raise RuntimeError('test did not release workers')

        pool = self.pool(block)
        with patch('gst_rag.service.Worker.start', side_effect=AssertionError('child start')):
            pool.start()
            barrier.wait(timeout=5)
            pool.start()
            self.assertFalse(pool.run_once())  # Both slots are occupied.
            self.assertEqual(len(pool._threads), 2)
            self.assertEqual(len(self.store.claims), 2)
            self.assertEqual(self.store.recoveries, 1)
            for kind in self.resources:
                self.assertEqual(len(self.resources[kind]), 2, kind)
                self.assertIsNot(*self.resources[kind])
            # Subsequent work no longer needs the first-call barrier.
            for service in self.resources['service']:
                service.callback = None
            release.set()
            pool.wake_event.set()
            self.wait_until(lambda: all(self.store.query(r['id'])['status'] == 'pending_review'
                                       for r in rows))
        pool.close()
        self.assertCountEqual(self.store.claims, [r['id'] for r in rows])
        self.assertEqual(len(set(self.store.claims)), 10)
        for kind, resources in self.resources.items():
            self.assertTrue(all(r.closed == 1 for r in resources), kind)

    def test_parallel_run_once_calls_share_the_same_capacity(self):
        for i in range(6):
            self.enqueue(self.pro if i % 2 else self.plus)
        entered = threading.Barrier(3)
        release = threading.Event()
        pool = self.pool(lambda: (entered.wait(timeout=5), release.wait(5)))
        with ThreadPoolExecutor(max_workers=6) as callers:
            futures = [callers.submit(pool.run_once) for _ in range(6)]
            try:
                entered.wait(timeout=5)
                self.wait_until(lambda: sum(f.done() for f in futures) == 4)
                self.assertEqual(len(self.store.claims), 2)
            finally:
                release.set()
            self.assertEqual(sum(f.result(timeout=5) for f in futures), 2)
        self.assertEqual(pool._threads, [])
        self.assertEqual(self.store.recoveries, 1)

    def test_close_drains_active_jobs_without_claiming_backlog(self):
        rows = [self.enqueue() for _ in range(4)]
        entered = threading.Barrier(3)
        release = threading.Event()
        pool = self.pool(lambda: (entered.wait(timeout=5), release.wait(5)))
        pool.start()
        entered.wait(timeout=5)
        with ThreadPoolExecutor(max_workers=2) as closers:
            close = closers.submit(pool.close)
            again = closers.submit(pool.close)
            try:
                self.wait_until(lambda: pool._closed)
                self.assertFalse(close.done())
                self.assertFalse(pool.run_once())
                self.assertTrue(all(not r.closed for rs in self.resources.values() for r in rs))
            finally:
                release.set()
            close.result(timeout=5)
            again.result(timeout=5)
        self.assertEqual(len(self.store.claims), 2)
        self.assertEqual(sorted(self.store.query(r['id'])['status'] for r in rows),
                         ['pending_review', 'pending_review', 'queued', 'queued'])
        pool.start()
        self.assertFalse(pool.run_once())
        self.assertTrue(all(not t.is_alive() for t in pool._threads))
        self.assertTrue(all(r.closed == 1 for rs in self.resources.values() for r in rs))

    def test_close_during_preparation_cannot_claim(self):
        row = self.enqueue()
        entered, release = threading.Event(), threading.Event()
        pool = self.pool(preload=True)
        original_factory = pool.service_factory

        def prepare():
            entered.set()
            release.wait(5)
            return original_factory()

        pool.service_factory = prepare
        with ThreadPoolExecutor(max_workers=2) as callers:
            run = callers.submit(pool.run_once)
            self.assertTrue(entered.wait(5))
            close = callers.submit(pool.close)
            try:
                self.wait_until(lambda: pool._closed)
                self.assertFalse(close.done())
            finally:
                release.set()
            self.assertFalse(run.result(timeout=5))
            close.result(timeout=5)
        self.assertEqual(self.store.claims, [])
        self.assertEqual(self.store.query(row['id'])['status'], 'queued')
        self.assertEqual(self.resources['service'][0].closed, 1)

    def test_recovery_occurs_once_before_manual_work_and_start(self):
        row = self.enqueue()
        self.store.claim()  # Simulate work interrupted by a previous process.
        pool = self.pool()
        self.assertTrue(pool.run_once())
        self.assertEqual(self.store.query(row['id'])['status'], 'pending_review')
        pool.start()
        pool.close()
        self.assertEqual(self.store.recoveries, 1)
        self.assertEqual(len(self.store.claims), 2)

    def test_warmup_and_optional_preload_precede_claim(self):
        for preload in (False, True):
            with self.subTest(preload=preload):
                pool = self.pool(concurrency=1, preload=preload)
                original_claim = self.store.claim

                def checked_claim():
                    guard = self.resources['guard'][-1]
                    self.assertEqual(guard.checks, [('input', {'run_shadow': False,
                                                             'run_primary': False})])
                    self.assertEqual(len(self.resources['service']), int(preload))
                    return original_claim()

                with patch.object(self.store, 'claim', side_effect=checked_claim):
                    self.assertFalse(pool.run_once())
                pool.close()
                for resources in self.resources.values():
                    resources.clear()

    def test_invalid_concurrency_and_close_without_start(self):
        for value in (0, -1, True, 1.5, '2'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.pool(concurrency=value)
        pool = self.pool()
        pool.close()
        pool.close()
        pool.start()
        self.assertFalse(pool.run_once())
        self.assertEqual(self.store.recoveries, 0)
        self.assertTrue(all(not rs for rs in self.resources.values()))

    def test_intake_masking_does_not_initialize_providers(self):
        pool = self.pool()
        self.assertEqual(pool.guard.mask_input('PAN ABCDE1234F'), 'PAN [PAN_REDACTED]')
        self.assertEqual(pool.guard.status, 'not_loaded')
        self.assertTrue(all(not rs for rs in self.resources.values()))

    def test_plan_change_during_retrieval_skips_draft_and_requeues(self):
        row = self.enqueue(self.pro)
        pool = self.pool(lambda: self.store.set_plan(self.pro['id'], 'plus'), concurrency=1)
        self.assertTrue(pool.run_once())
        current = self.store.query(row['id'])
        self.assertEqual(current['status'], 'queued')
        self.assertIsNone(current['private_packet'])
        self.assertIsNone(current['draft_text'])
        self.assertEqual(self.resources['drafter'][0].calls, [])
        self.resources['service'][0].callback = None
        self.assertTrue(pool.run_once())
        packet = json.loads(self.store.query(row['id'])['private_packet'])
        self.assertEqual(packet['citations'][0]['source_type'], 'icai_book')
        self.assertEqual(self.resources['service'][0].plans, ['pro', 'plus'])

    def test_factory_failure_cleans_partial_resources_without_claim(self):
        self.enqueue()
        pool = self.pool()

        def fail():
            raise RuntimeError('synthetic factory failure')

        pool.guard_factory = fail
        with self.assertRaises(RuntimeError):
            pool.run_once()
        self.assertEqual(self.resources['drafter'][0].closed, 1)
        self.assertEqual(self.store.claims, [])
        pool.guard_factory = Guard
        self.assertTrue(pool.run_once())

    def test_wait_ready_waits_for_every_preloaded_slot(self):
        pool = self.pool(preload=True)
        entered = threading.Barrier(3)
        release = threading.Event()
        factory = pool.service_factory

        def preload():
            entered.wait(timeout=5)
            release.wait(5)
            return factory()

        pool.service_factory = preload
        pool.start()
        try:
            entered.wait(timeout=5)
            self.assertFalse(pool.wait_ready(timeout=.01))
            with ThreadPoolExecutor(max_workers=1) as callers:
                waiting = callers.submit(pool.wait_ready, 5)
                release.set()
                self.assertTrue(waiting.result(timeout=5))
        finally:
            release.set()
        self.assertTrue(pool.wait_ready(timeout=0))
        self.assertEqual(len(self.resources['service']), 2)
        self.assertEqual(self.store.claims, [])

    def test_preload_failure_keeps_readiness_false_after_lazy_retry(self):
        pool = self.pool(concurrency=1, preload=True)
        factory = pool.service_factory
        attempts = []

        def retry():
            attempts.append(True)
            if len(attempts) == 1:
                raise RuntimeError('synthetic preload failure')
            return factory()

        pool.service_factory = retry
        row = self.enqueue()
        with self.assertLogs('gst_rag.worker_pool', level='WARNING'):
            self.assertTrue(pool.run_once())
        self.assertEqual(len(attempts), 2)
        self.assertEqual(self.store.query(row['id'])['status'], 'pending_review')
        self.assertFalse(pool.wait_ready(timeout=0))

    def test_guard_warmup_failure_is_unready_and_requests_fail_closed(self):
        class Unavailable(Guard):
            def check(self, kind, text, **options):
                if options:
                    raise RuntimeError('synthetic warmup failure')
                return {'status': 'unavailable'}

        pool = self.pool(concurrency=1)
        pool.guard_factory = Unavailable
        row = self.enqueue()
        with self.assertLogs('gst_rag.worker_pool', level='WARNING'):
            self.assertTrue(pool.run_once())
        self.assertFalse(pool.wait_ready(timeout=0))
        current = self.store.query(row['id'])
        self.assertEqual(current['status'], 'pending_review')
        self.assertEqual(json.loads(current['private_packet'])['generation'], 'guardrails_unavailable')
        self.assertEqual(self.resources['service'], [])
        self.assertEqual(self.resources['drafter'][0].calls, [])

    def test_unavailable_guard_result_is_unready(self):
        guard = Guard()
        guard.check = lambda *args, **kwargs: {'status': 'unavailable'}
        pool = self.pool(concurrency=1)
        pool.guard_factory = lambda: guard
        self.assertFalse(pool.run_once())
        self.assertFalse(pool.wait_ready(timeout=0))

    def test_readiness_before_start_and_after_close(self):
        pool = self.pool()
        self.assertFalse(pool.wait_ready(timeout=.01))
        pool.start()
        self.assertTrue(pool.wait_ready(timeout=5))
        pool.close()
        self.assertFalse(pool.wait_ready(timeout=0))

    def test_close_wakes_readiness_waiters(self):
        pool = self.pool()
        with ThreadPoolExecutor(max_workers=1) as callers:
            ready = callers.submit(pool.wait_ready, 5)
            pool.close()
            self.assertFalse(ready.result(timeout=1))

    def test_factory_failure_reports_unready(self):
        pool = self.pool(concurrency=1)

        def fail():
            raise RuntimeError('synthetic factory failure')

        pool.guard_factory = fail
        with self.assertRaises(RuntimeError):
            pool.run_once()
        self.assertFalse(pool.wait_ready(timeout=0))

    def test_normal_api_submit_and_plus_pro_visibility(self):
        # Wire the new contract through the existing entry point only in this
        # test; production integration belongs to the main agent.
        from fastapi.testclient import TestClient
        from gst_rag.api import create_app
        from gst_rag.auth import Settings, issue_token

        settings = Settings(self.root, self.store.path, 'synthetic-secret-' * 4,
                            worker_enabled=False, generation='off')
        corpus = self.root / 'data/app/corpus.json'
        corpus.parent.mkdir(parents=True)
        corpus.write_text(json.dumps({'records': [], 'sources': [], 'links': []}), encoding='utf-8')
        admin = self.store.create_user('admin', 'unused-hash', 'pro', 'admin')
        pool = self.pool()

        def headers(user):
            return {'Authorization': 'Bearer ' + issue_token(user, settings)}

        with patch('gst_rag.api.Worker', return_value=pool):
            app = create_app(settings, self.store)
        with TestClient(app) as client:
            self.assertEqual(client.post('/queries', json={'question': 'GST'}).status_code, 401)
            for user, source in ((self.plus, 'icai_book'), (self.pro, 'firm_book')):
                submitted = client.post('/queries', headers=headers(user), json={
                    'question': 'Explain GST for PAN ABCDE1234F',
                    'as_of': '2023-03-01', 'topic_ids': ['other_gst']})
                self.assertEqual(submitted.status_code, 202, submitted.text)
                row_id = submitted.json()['id']
                self.assertIn('[PAN_REDACTED]', self.store.query(row_id)['question'])
                self.assertTrue(pool.run_once())
                private = self.store.query(row_id)
                self.assertEqual(json.loads(private['private_packet'])['citations'][0]['source_type'], source)
                public = client.get('/queries/' + row_id, headers=headers(user))
                self.assertEqual(public.status_code, 200)
                self.assertIsNone(public.json()['answer'])
                self.assertEqual(public.json()['citations'], [])
                self.assertNotIn('PRIVATE', public.text)
                other = self.pro if user is self.plus else self.plus
                self.assertEqual(client.get('/queries/' + row_id, headers=headers(other)).status_code, 404)
                approved = client.post('/admin/queries/' + row_id + '/decision',
                                       headers=headers(admin), json={
                                           'revision': private['revision'], 'action': 'approve',
                                           'citation_ids': ['S1']})
                self.assertEqual(approved.status_code, 200, approved.text)
                public = client.get('/queries/' + row_id, headers=headers(user)).json()
                self.assertEqual(public['status'], 'approved')
                self.assertEqual(public['citations'][0]['source_type'], source)
            # Existing tokens use the current plan on newly submitted work.
            self.store.set_plan(self.pro['id'], 'plus')
            submitted = client.post('/queries', headers=headers(self.pro), json={
                'question': 'Explain GST registration after plan change',
                'as_of': '2023-03-01', 'topic_ids': ['other_gst']})
            self.assertEqual(submitted.status_code, 202, submitted.text)
            self.assertTrue(pool.run_once())
            current = self.store.query(submitted.json()['id'])
            self.assertEqual(current['plan_at_retrieval'], 'plus')
            self.assertEqual(json.loads(current['private_packet'])['citations'][0]['source_type'], 'icai_book')


if __name__ == '__main__':
    unittest.main()
