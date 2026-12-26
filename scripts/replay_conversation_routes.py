"""Isolated Pro replay of the eight recorded cases, with original vs current routing.

Uses configured live providers. Does not write the application database or indexes.
Stops on Gemini 429. Reports evidence IDs and status; draft text stays in the
isolated temporary database until the report is written.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import tempfile
import time

import requests
from gst_rag.auth import Settings
from gst_rag.conversation import QueryRoute
from gst_rag.generation import DraftingService, GeminiClient
from gst_rag.guardrails import NemoGuard
from gst_rag.service import RetrievalService, Worker
from gst_rag.store import Store
import gst_rag.service as service_module

QUESTIONS = [
    'Can a composition dealer buy goods interstate?',
    'When is GST payable on an advance for services?',
    'What is transaction value under GST?',
    'When is reverse charge applicable?',
    'How does GST TDS work?',
    'When can an exporter claim an ITC refund?',
    'What is GSTR-1 used for?',
    'What happens during a GST audit?',
]


class ObservedSession(requests.Session):
    def __init__(self):
        super().__init__()
        self.statuses = []

    def send(self, request, **kwargs):
        response = super().send(request, **kwargs)
        self.statuses.append(response.status_code)
        return response


def old_route(question, history):
    earlier = [t['text'] for t in history if t['role'] == 'user']
    query = ('Earlier user questions (topic context only): ' + ' | '.join(earlier[-3:]) +
             '\nFollow-up: ' + question) if earlier else question
    return QueryRoute('legacy', query)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='outputs/conversation_replay.json')
    args = parser.parse_args()
    settings = Settings.local()
    db = sqlite3.connect('file:data/app/gstrag.sqlite3?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    cases = []
    for q in QUESTIONS:
        row = db.execute('SELECT * FROM queries WHERE question=? ORDER BY created_at DESC LIMIT 1', (q,)).fetchone()
        if not row:
            raise ValueError('Recorded case missing')
        history, parent = [], row['parent_query_id']
        while parent and len(history) < 3:
            r = db.execute('SELECT question,parent_query_id FROM queries WHERE id=?', (parent,)).fetchone()
            if not r:
                break
            history.append(r['question'])
            parent = r['parent_query_id']
        cases.append((q, list(reversed(history)), row['as_of'], json.loads(row['topic_ids'])))
    db.close()
    session = ObservedSession()
    guard = NemoGuard(settings.nemo_enabled, lightning_primary=settings.nemo_lightning_primary,
                      nvidia_shadow=settings.nemo_nvidia_shadow, nvidia_key=settings.nvidia_api_key,
                      nvidia_model=settings.nemo_nvidia_model)
    service = RetrievalService(settings)
    results = []
    original_route = service_module.route_question
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix='route-replay-', dir='tmp') as tmp:
            store = Store(Path(tmp) / 'replay.sqlite3')
            user = store.create_user('replay', 'unused', 'pro')
            worker = Worker(store, lambda: service, DraftingService(settings, GeminiClient(settings, session)), guard)
            for i, (q, history, as_of, topics) in enumerate(cases):
                for variant in ('legacy', 'current_first'):
                    service_module.route_question = old_route if variant == 'legacy' else original_route
                    parent = None
                    for prior in history:
                        r = store.enqueue(user['id'], prior, None, [], parent)
                        parent = r['id']
                        # Seed only conversation questions. Prior generated answers are
                        # deliberately absent in this controlled retrieval comparison.
                        with store.connection() as con:
                            con.execute("UPDATE queries SET status='approved' WHERE id=?", (parent,))
                    job = store.enqueue(user['id'], q, as_of, topics, parent)
                    started = time.perf_counter()
                    worker.run_once()
                    row = store.query(job['id'])
                    packet = json.loads(row['private_packet'] or '{}')
                    result = dict(case=i+1, question=q, variant=variant, status=row['status'],
                        generation=packet.get('generation'), route=packet.get('query_route'),
                        review_reasons=packet.get('review_reasons', []), quality=packet.get('quality_check', {}).get('status'),
                        timings=packet.get('timings', {}), elapsed_seconds=round(time.perf_counter()-started, 3),
                        evidence=[{k: c.get(k) for k in ('document_id', 'source_name', 'source_type', 'pages', 'citation_id')}
                                  | {'excerpt': c.get('excerpt', '')} for c in packet.get('citations', [])],
                        provider_statuses=list(session.statuses))
                    results.append(result)
                    output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
                    print(i+1, variant, row['status'], packet.get('generation'), result['elapsed_seconds'], flush=True)
                    if 429 in session.statuses:
                        print('Stopped at Gemini 429; partial report saved.', flush=True)
                        return
                    session.statuses.clear()
    finally:
        service_module.route_question = original_route
        guard.close()
        session.close()


if __name__ == '__main__':
    main()
