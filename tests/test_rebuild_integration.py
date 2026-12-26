"""Rebuild integration boundaries with isolated state and synthetic providers."""
import tempfile
import unittest
import asyncio
import os
from pathlib import Path
from gst_rag.store import Store, StateError
from gst_rag.generation import PrimaryWithFallback, GenerationError
from gst_rag.auth import Settings
from gst_rag.deadlines import model_budget, request_timeout


class RebuildTests(unittest.TestCase):
    def test_normal_factory_selects_pool_and_keeps_drafts_private(self):
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from gst_rag.api import create_app
        from gst_rag.auth import issue_token
        from gst_rag.worker_pool import WorkerPool
        class Retrieval:
            def retrieve(self, question, topics, as_of, plan):
                return {'status': 'review_required', 'citations': [], 'plan_used': plan,
                        'review_reasons': ['synthetic_review'], 'history_used_as_evidence': False}
        class Drafter:
            def configuration_status(self): return 'synthetic'
            def draft(self, job, packet):
                packet['delivery'] = {'action': 'review'}
                return packet, 'PRIVATE DRAFT'
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            settings = Settings(root, root/'db', 'x'*32, worker_enabled=False,
                                worker_concurrency=2, nemo_enabled=False)
            store = Store(settings.db_path)
            with patch('gst_rag.api.RetrievalService', side_effect=lambda s: Retrieval()), \
                 patch('gst_rag.api.DraftingService', side_effect=lambda s: Drafter()):
                app = create_app(settings, store)
            self.assertIsInstance(app.state.worker, WorkerPool)
            with TestClient(app) as client:
                for plan in ('plus', 'pro'):
                    u = store.create_user(plan, 'hash', plan=plan)
                    headers = {'Authorization': 'Bearer ' + issue_token(u, settings)}
                    row = client.post('/queries', headers=headers, json={'question': 'What is GST?'}).json()
                    self.assertTrue(app.state.worker.run_once())
                    result = client.get('/queries/'+row['id'], headers=headers).json()
                    self.assertEqual(result['status'], 'pending_review')
                    self.assertIsNone(result['answer'])
                    self.assertNotIn('PRIVATE DRAFT', str(result))

    def test_queue_owner_rejects_second_process_handle(self):
        from gst_rag.process_owner import QueueOwner
        with tempfile.TemporaryDirectory() as d:
            first, second = QueueOwner(Path(d)/'db'), QueueOwner(Path(d)/'db')
            first.acquire()
            try:
                with self.assertRaises(RuntimeError): second.acquire()
            finally: first.close()
            second.acquire()
            second.close()

    def test_snapshot_version_ignores_access_time(self):
        from gst_rag.service import corpus_version
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'corpus.json'
            path.write_text('{}')
            before = corpus_version(path)
            st = path.stat()
            os.utime(path, ns=(st.st_atime_ns + 1000000000, st.st_mtime_ns))
            self.assertEqual(corpus_version(path), before)
            path.write_text('{"changed":true}')
            self.assertNotEqual(corpus_version(path), before)

    def test_stream_serializes_only_owner_public_queries(self):
        from gst_rag.api import create_app
        from gst_rag.auth import issue_token
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            settings = Settings(root, root / 'db.sqlite', 'x' * 32, worker_enabled=False)
            store = Store(settings.db_path)
            u, v = store.create_user('u', 'hash'), store.create_user('v', 'hash')
            first = store.enqueue(u['id'], 'owner question', None, [])
            store.enqueue(v['id'], 'other private question', None, [])
            app = create_app(settings, store)
            endpoint = next(r.endpoint for r in app.routes if getattr(r, 'path', '') == '/events/queries')
            class Request:
                headers = {'authorization': 'Bearer ' + issue_token(u, settings)}
                async def is_disconnected(self): return False
            async def read_one():
                response = await endpoint(Request(), u)
                stream = response.body_iterator
                try: return await anext(stream)
                finally: await stream.aclose()
            event = asyncio.run(read_one())
            self.assertIn('owner question', event)
            self.assertNotIn('other private question', event)
            self.assertNotIn('draft_text', event)
            self.assertNotIn('private_packet', event)

    def test_admission_is_per_user_and_global(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(Path(d) / 'db.sqlite')
            u = store.create_user('u', 'hash')
            v = store.create_user('v', 'hash')
            store.enqueue(u['id'], 'first', None, [], max_pending=2, max_per_user=1)
            with self.assertRaises(StateError) as e:
                store.enqueue(u['id'], 'second', None, [], max_pending=2, max_per_user=1)
            self.assertEqual(e.exception.status, 429)
            store.enqueue(v['id'], 'third', None, [], max_pending=2, max_per_user=1)
            with self.assertRaises(StateError):
                store.enqueue(v['id'], 'fourth', None, [], max_pending=2, max_per_user=5)

    def test_transport_circuit_skips_primary_for_verification(self):
        class Provider:
            calls = 0
            def generate(self, data):
                self.calls += 1
                raise GenerationError('provider_unavailable')
            verify = generate
        class Backup:
            calls = 0
            def generate(self, data):
                self.calls += 1
                return {}, {}
            verify = generate
        settings = Settings(Path('.'), Path('unused'), 'x' * 32, gemini_key='synthetic')
        p, b = Provider(), Backup()
        client = PrimaryWithFallback(settings, p, b)
        client.generate({})
        client.verify({})
        self.assertEqual(p.calls, 1)
        self.assertEqual(b.calls, 2)

    def test_expired_model_budget_prevents_another_attempt(self):
        with model_budget(-1):
            with self.assertRaises(TimeoutError):
                request_timeout()
