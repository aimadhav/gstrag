"""Retrieve audited evidence, then optionally draft into private human review."""

import logging
import hashlib
import json
import threading
import time

from .benchmark import BM25, allowed, bm25_terms
from .evidence_focus import focused_books
from .conversation import route_question
from .request_timing import correlation, timed
from .notifications import check_updates, notification_context, update_context
from .store import StateError
from .vector_store import PineconeStore, Snapshot, app_jina, namespaces_for
from .token_budget import load_budget_tokenizer
from .rerank import JinaReranker, RerankFailure
from .quality import POLICY_VERSION, smalltalk_reply
from .privacy import redact_sensitive, sanitize_payload
from .telemetry import Telemetry, mask_trace_io, stage
from .hybrid import (CANDIDATE_LIMIT, DENSE_MODES, HYBRID_MODES, PINECONE_MODES,
                     keyword_candidates, reciprocal_rank_fusion)


log = logging.getLogger(__name__)


def corpus_version(path):
    stat = path.stat()
    return (stat.st_ino, stat.st_size, stat.st_mtime_ns)


class Corpus:
    def __init__(self, root, bundle=None):
        self.root = root.resolve()
        self.raw_sha256 = None
        if bundle is None:
            path = self.root / 'data/app/corpus.json'
            self.file_stat = corpus_version(path)
            raw = path.read_bytes()
            if corpus_version(path) != self.file_stat:
                raise ValueError('Corpus changed during snapshot load')
            self.raw_sha256 = hashlib.sha256(raw).hexdigest()
            bundle = json.loads(raw)
        self.bundle = bundle
        self.records, self.links = bundle["records"], bundle["links"]
        self.sources = {source["document_id"]: source for source in bundle["sources"]}
        if len(self.sources) != len(bundle["sources"]):
            raise ValueError("Duplicate corpus source identity")
        for record in self.records:
            source = self.sources[record["document_id"]]
            if source["source_type"] != record["source_type"] or record["plan_required"] != ("pro" if record["source_type"] == "firm_book" else "plus"):
                raise ValueError("Corpus source policy mismatch")

    def pdf_path(self, document_id):
        source = self.sources.get(document_id)
        if source is None:
            raise StateError(404, "source_not_found")
        path = (self.root / source["pdf_path"]).resolve()
        if not path.is_relative_to((self.root / "data/sources").resolve()) or path.suffix.lower() != ".pdf":
            raise StateError(409, "source_path_outside_registered_storage")
        if not path.is_file():
            raise StateError(404, "registered_pdf_unavailable")
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise StateError(409, "source_changed_reingestion_required")
        return path


class RetrievalService:
    def __init__(self, settings):
        self.corpus = Corpus(settings.root)
        self.tokenizer = load_budget_tokenizer()
        self.mode, self.jina, self.pinecone = settings.retriever, None, None
        self.lock = threading.Lock()
        self.reranker = JinaReranker(settings.reranker_model) if settings.reranker == "jina" else None
        # Plan-specific lexical indexes cannot use Pro corpus statistics in Plus.
        self.keyword_indexes = {}
        if self.mode in HYBRID_MODES:
            for plan in ("plus", "pro"):
                books = [r for r in self.corpus.records if allowed(r, plan) and r["source_type"] != "notification"]
                self.keyword_indexes[plan] = (books, BM25(books))
        if self.mode in DENSE_MODES:
            self.jina = app_jina(settings.root)
        if self.mode in {'local', 'hybrid_local'}:
            from .local_vectors import LocalVectorStore
            self.pinecone = LocalVectorStore(Snapshot(self.corpus.bundle), settings.root)
            self.pinecone.connect()
        elif self.mode in PINECONE_MODES:
            self.pinecone = PineconeStore(Snapshot(self.corpus.bundle), settings.pinecone_index)
            # Publication verifies the full snapshot. A cold query only needs index readiness.
            started = time.monotonic()
            with stage('pinecone.connect'):
                self.pinecone.connect()
            log.info("pinecone_ready corpus=%s elapsed_ms=%d", self.pinecone.snapshot.corpus_id[:12],
                     (time.monotonic()-started)*1000)

    def is_current(self):
        """A publication is an atomic file replacement; refresh between jobs."""
        return corpus_version(self.corpus.root / 'data/app/corpus.json') == self.corpus.file_stat

    def trace_passages(self, records):
        """One stable ID per passage, with a short preview for large candidate lists."""
        result = []
        for rank, record in enumerate(records, 1):
            excerpt = record.get('embedding_text', '')
            # Mask before truncation so a cut cannot expose a partial identifier.
            excerpt = mask_trace_io(excerpt)
            source = self.corpus.sources.get(record.get('document_id'), {})
            result.append({'rank': rank, 'chunk_id': record['chunk_id'], 'source_type': record.get('source_type'),
                           'source_name': source.get('name'), 'pages': record.get('pages', []),
                           'preview': excerpt[:400], 'preview_truncated': len(excerpt) > 400})
        return result

    def retrieve(self, question, topics, as_of, plan):
        if plan not in {"plus", "pro"}:
            raise ValueError("Unknown server-side plan")
        question = redact_sensitive(question)
        started = time.monotonic()
        timings = {}
        records = self.corpus.records
        permitted = [r for r in records if allowed(r, plan)]
        fusion = None
        keyword = []
        if self.mode in HYBRID_MODES:
            keyword_started = time.monotonic()
            with stage('bm25.search', 'retriever', metadata={'plan': plan}) as span:
                keyword_books, keyword_index = self.keyword_indexes[plan]
                scores = keyword_index.scores(question)
                keyword = keyword_candidates(keyword_books, scores)
                if span.capture_stage_io:
                    terms = bm25_terms(question)
                    by_id = {record['chunk_id']: score for record, score in zip(keyword_books, scores)}
                    hits = self.trace_passages(keyword)
                    for hit, record in zip(hits, keyword):
                        hit.update(score=by_id[record['chunk_id']],
                                   matched_terms=sorted(terms & bm25_terms(record['embedding_text'])))
                    span.detail(input={'query': question, 'terms': sorted(terms), 'plan': plan},
                                output={'count': len(hits), 'matches': hits})
            timings["keyword_search_seconds"] = round(time.monotonic() - keyword_started, 3)
        if self.mode in PINECONE_MODES or self.mode in {'local', 'hybrid_local'}:
            with self.lock:
                embedding_started = time.monotonic()
                with stage('jina.embed', 'embedding', model='jina-embeddings-v3') as span:
                    span.detail(input={'query': question, 'task': 'retrieval.query'})
                    query = self.jina.encode([question], "retrieval.query")[0]
                    span.detail(output={'vectors': 1, 'dimensions': len(query)})
                timings["embedding_seconds"] = round(time.monotonic() - embedding_started, 3)
                search_started = time.monotonic()
                with stage('local.search' if self.mode in {'local', 'hybrid_local'} else 'pinecone.search',
                           'retriever', metadata={'plan': plan}) as span:
                    top_k = CANDIDATE_LIMIT if self.mode in HYBRID_MODES else 10
                    span.detail(input={'query': question, 'similarity': 'cosine', 'top_k_per_namespace': top_k,
                                       'namespaces': namespaces_for(plan)})
                    matches = self.pinecone.search(query, plan, top_k=top_k)
                    ranked = [record for record, _ in matches]
                    if span.capture_stage_io:
                        hits = self.trace_passages(ranked)
                        for hit, (_, score) in zip(hits, matches):
                            hit['score'] = score
                        span.detail(output={'count': len(hits), 'matches': hits})
                timings["vector_search_seconds"] = round(time.monotonic() - search_started, 3)
        elif self.mode in {"jina", "hybrid_jina"}:
            # One worker owns this cache. The lock also protects manual test calls.
            with self.lock:
                passages = self.jina.encode([r["embedding_text"] for r in permitted], "retrieval.passage")
                query = self.jina.encode([question], "retrieval.query")[0]
                scores = (passages @ query).tolist()
            ranked = [permitted[i] for i in sorted(range(len(scores)), key=lambda i: (-scores[i], i))]
        else:
            scores = BM25(permitted).scores(question)
            ranked = [permitted[i] for i in sorted(range(len(scores)), key=lambda i: (-scores[i], i))]
        ranked_notifications = [r for r in ranked if r["source_type"] == "notification"]
        if self.mode in HYBRID_MODES:
            # Canonical hydration is a second boundary before reranking/providers.
            # Notifications remain in the independent applicability pipeline.
            canonical = {r["chunk_id"]: r for r in permitted}
            dense = []
            for record in ranked:
                current = canonical.get(record["chunk_id"])
                if current is None or current != record:
                    raise ValueError("Dense candidate outside permitted active corpus")
                if current["source_type"] != "notification":
                    dense.append(current)
            fusion_started = time.monotonic()
            with stage('retrieval.fusion', 'retriever', metadata={'method': 'rrf'}) as span:
                dense = dense[:CANDIDATE_LIMIT]
                if span.capture_stage_io:
                    span.detail(input={'keyword': [r['chunk_id'] for r in keyword],
                                       'dense_books': [r['chunk_id'] for r in dense]})
                ranked, fusion = reciprocal_rank_fusion(keyword, dense)
                if span.capture_stage_io:
                    span.detail(output={**fusion, 'ranked': [passage | rank for passage, rank in
                                                             zip(self.trace_passages(ranked), fusion['ranked'])]})
            fusion["dense_backend"] = 'local' if self.mode == 'hybrid_local' else "pinecone" if self.mode == "hybrid" else "jina"
            timings["fusion_seconds"] = round(time.monotonic() - fusion_started, 3)
        # The simple chat UI does not ask users to classify questions or pick a
        # date. Broaden notification candidates, never invent those facts.
        scope = topics or sorted({r["notification"]["topic_id"] for r in permitted if r["source_type"] == "notification"})
        if as_of is None:
            candidates = sorted([r for r in permitted if r["source_type"] == "notification" and r["notification"]["topic_id"] in scope],
                                key=lambda r: (r["notification"]["effective_from"], r["chunk_id"]))
            documents = {r["document_id"] for r in candidates}
            visible_documents = {r["document_id"] for r in permitted}
            check = {"status": "review_required", "reason": "transaction_date_not_provided_applicability_requires_review",
                "candidates": candidates, "links": [link for link in self.corpus.links
                    if link["book_document_id"] in visible_documents and link["notification_document_id"] in documents]}
        else:
            check = check_updates(records, scope, as_of, plan, self.corpus.links)
        books = [r for r in ranked if r["source_type"] != "notification"][:CANDIDATE_LIMIT]
        reranking = {"status": "disabled"}
        if self.reranker and books:
            rerank_started = time.monotonic()
            model = getattr(self.reranker, 'model', None)
            try:
                with stage('jina.rerank', 'retriever',
                           metadata={'candidate_count': len(books), 'model': model}) as span:
                    if span.capture_stage_io:
                        span.detail(input={'query': question, 'model': model, 'candidates': self.trace_passages(books)})
                    books, reranking = self.reranker.rerank(question, books)
                    span.update(metadata={'status': reranking.get('status'), 'cache_hit': reranking.get('cache_hit')})
                    if span.capture_stage_io:
                        scores = {r['chunk_id']: r['score'] for r in reranking.get('top_chunks', [])}
                        span.detail(output={'status': reranking.get('status'),
                                            'matches': [r | {'score': scores.get(r['chunk_id'])}
                                                        for r in self.trace_passages(books)]})
            except Exception as exc:
                reranking = {"status": "fallback", "reason": "reranker_unavailable", "model": model}
                reranking["error_code"] = exc.code if isinstance(exc, RerankFailure) else "invalid_result"
            timings["rerank_seconds"] = round(time.monotonic() - rerank_started, 3)
        books = books[:10]
        with stage('retrieval.pack_evidence') as span:
            context_check, selection = notification_context(check, question, topics, books, ranked_notifications)
            if span.capture_stage_io:
                span.detail(input={'budget': 2048, 'books': self.trace_passages(books),
                                   'notification_selection': selection})
            if self.mode in HYBRID_MODES and not topics:
                books = focused_books(question, books, keyword_books, selection, reranking)
                selection["focused_book_ids"] = [r["chunk_id"] for r in books]
            context, used, packing = update_context(context_check, books, self.tokenizer, 2048, plan, whole_books=True)
            span.update(metadata={'context_tokens': used, 'citation_count': len(context)})
            if span.capture_stage_io:
                span.detail(output={'tokens': used, 'policy': packing,
                                    'chosen': [r | {'citation_id': f'S{i}'} for i, r in
                                               enumerate(self.trace_passages(context), 1)]})
        reasons = [check["reason"], packing]
        if selection["omitted_keys"]:
            reasons.append("notification_candidates_not_in_model_context_admin_scope_review_required")
        citations = []
        for i, record in enumerate(context, 1):
            source = self.corpus.sources[record["document_id"]]
            if not record["pages"] or not all(1 <= p <= source["page_count"] for p in record["pages"]):
                raise ValueError("Context page provenance outside registered PDF")
            citations.append({"citation_id": f"S{i}", "document_id": record["document_id"],
                "source_name": source["name"], "source_type": record["source_type"], "pages": record["pages"],
                "source_refs": record["source_refs"], "excerpt": record["embedding_text"],
                "truncated_for_budget": record.get("truncated_for_budget", False),
                "pdf_url": f"/admin/sources/{record['document_id']}/pdf#page={record['pages'][0]}"})
        timings["retrieval_seconds"] = round(time.monotonic() - started, 3)
        return sanitize_payload({"status": "review_required", "retriever": self.mode, "context_tokens": used, "timings": timings,
            "reranking": reranking, "fusion": fusion,
            "citations": citations, "review_reasons": reasons, "notification_context": selection,
            "notification_keys": sorted({r["notification"]["key"] for r in check["candidates"]}),
            "candidate_links": check["links"], "current_law_verified": False, "generation": "not_configured",
            "history_used_as_evidence": False, "plan_used": plan})


class Worker:
    """SQLite-backed local queue, retried after restart; one process/worker owner."""
    def __init__(self, store, service_factory, drafter=None, guard=None, telemetry=None):
        self.store, self.service_factory = store, service_factory
        self.drafter = drafter
        self.guard, self.telemetry = guard, telemetry or Telemetry()
        self.service = None
        self.stop_event, self.wake_event = threading.Event(), threading.Event()
        self.thread = None

    def run_once(self):
        job = self.store.claim()
        if job is None:
            return False
        job = sanitize_payload(job)  # Includes questions queued before masking was introduced.
        with correlation(job['id']), timed('worker.query'), self.telemetry.trace(job) as span:
            result = self._run_job(job)
            if span.span is not None:
                try:
                    row = self.store.query(job['id'])
                    packet = json.loads(row['private_packet'] or '{}')
                    span.update(metadata={'status': row['status'], 'approval_kind': row['approval_kind'],
                                          'timings': packet.get('timings', {})})
                    if span.capture_chat_io:
                        # Share the result visible to the user at worker completion, never draft_text.
                        status = 'safe_refusal' if row['status'] == 'refused' else row['status']
                        message = (row['answer_text'] if status == 'approved' else row['public_message'])
                        span.update(output={'status': status, 'message': message or (
                            'This query needs admin review before an answer can be shown.'
                            if status == 'pending_review' else None)})
                except (StateError, ValueError):
                    pass
            return result

    def _run_job(self, job):
        topics = json.loads(job["topic_ids"])
        draft_text = None
        retrieved = False
        started = time.monotonic()
        initialisation = 0
        with timed('guard.input'):
            input_check = self.guard.check('input', job['question']) if self.guard else {'status': 'disabled'}
        if input_check['status'] in {'blocked', 'unavailable'}:
            packet = {'status': 'review_required', 'citations': [], 'guardrails': {'input': input_check},
                'generation': 'guardrails_' + input_check['status'], 'review_reasons': ['guardrails_' + input_check['status']],
                'delivery': {'action': 'review', 'policy': POLICY_VERSION}, 'history_used_as_evidence': False}
            if input_check['status'] == 'blocked':
                packet['delivery'].update(action='refusal', message="I can help with GST research, but cannot bypass access rules or reveal private information.")
                packet['review_reasons'] = []
            self.store.finish(job, packet)
            return True
        greeting = smalltalk_reply(job['question'])
        if greeting:
            self.store.finish(job, {'status': 'conversation', 'generation': 'local_conversation_reply', 'delivery': {'action': 'conversation', 'policy': POLICY_VERSION},
                'guardrails': {'input': input_check, 'output': {'status': 'fixed_local_reply'}},
                'history_used_as_evidence': False, 'timings': {'worker_seconds': round(time.monotonic()-started, 3)}}, None)
            return True
        phase = "startup"
        try:
            if self.service is None or not getattr(self.service, "is_current", lambda: True)():
                with stage('retrieval.initialize'):
                    self.service = self.service_factory()
                initialisation = time.monotonic() - started
            phase = "query"
            history = self.store.conversation_context(job.get("parent_query_id"), job["user_id"], job["plan_at_retrieval"])
            route = route_question(job['question'], history)
            if route.clarification:
                packet = {'status': 'clarification_required', 'generation': 'local_query_clarification',
                    'query_route': route.kind, 'citations': [], 'history_used_as_evidence': False,
                    'delivery': {'action': 'clarification', 'policy': POLICY_VERSION, 'message': route.clarification}}
                self.store.finish(job, packet)
                return True
            with timed('retrieval.total'):
                packet = self.service.retrieve(route.query, topics, job["as_of"], job["plan_at_retrieval"])
            packet['query_route'] = route.kind
            packet["conversation_context"] = history
            job["conversation_context"] = history
            retrieved = True
        except Exception as exc:
            log.error("retrieval_failed phase=%s error_type=%s",
                      phase, type(exc).__name__)
            # Never publish provider error bodies, paths, question text, or keys.
            packet = {"status": "review_required", "citations": [], "context_tokens": 0,
                "review_reasons": ["retrieval_unavailable"], "generation": "not_configured", "history_used_as_evidence": False}
        reasons = packet.setdefault("review_reasons", [])
        for missing, reason in [(not job["as_of"], "transaction_date_not_provided_applicability_requires_review"),
                                (not topics, "topic_not_provided_notification_scope_requires_review")]:
            if missing and reason not in reasons:
                reasons.append(reason)
        if retrieved and self.drafter and self.store.job_current(job):
            try:
                from .deadlines import model_budget
                with model_budget(), timed('generation_and_verification'):
                    packet, draft_text = self.drafter.draft(job, packet)
            except Exception:
                packet["generation"] = "generation_unavailable"
                packet.setdefault("review_reasons", []).append("generation_unavailable")
        packet['guardrails'] = {'input': input_check}
        reply = draft_text or packet.get('delivery', {}).get('message')
        if reply and self.guard:
            with timed('guard.output'):
                output_check = self.guard.check('output', reply)
            packet['guardrails']['output'] = output_check
            if output_check['status'] in {'blocked', 'unavailable'}:
                packet['delivery'] = {'action': 'review', 'policy': POLICY_VERSION}
                packet.setdefault('generation_details', {})['automatic_approval'] = False
                packet.setdefault('review_reasons', []).append('guardrails_output_' + output_check['status'])
        packet.setdefault("timings", {}).update(initialisation_seconds=round(initialisation, 3),
            queue_seconds=round(max(0, time.time() - job["created_at"] - (time.monotonic() - started)), 3),
            worker_seconds=round(time.monotonic() - started, 3))
        with timed('store.finish'):
            self.store.finish(job, packet, draft_text)
        with stage('gst.delivery', metadata={'route': packet.get('delivery', {}).get('action', 'review'),
                'citation_count': len(packet.get('citations', [])), 'timings': packet.get('timings', {})}) as span:
            if span.capture_stage_io:
                span.detail(input={'generation': packet.get('generation'), 'guardrails': packet.get('guardrails', {}),
                                   'review_reasons': packet.get('review_reasons', [])},
                            output={'route': packet.get('delivery', {}).get('action', 'review'),
                                    'citation_count': len(packet.get('citations', []))})
        return True

    def start(self):
        self.store.recover_processing()
        def loop():
            if self.guard and self.guard.enabled:
                try:
                    self.guard.check('input', 'What is GST?', run_shadow=False, run_primary=False)
                except Exception:
                    pass  # Requests fail closed if configured rails cannot load.
            # Do not make local policy refusals/greetings wait for cloud-index
            # verification. Retrieval initialises lazily after input policy passes.
            while not self.stop_event.is_set():
                try:
                    worked = self.run_once()
                except Exception:
                    worked = False  # DB contention remains recoverable on restart.
                if not worked:
                    self.wake_event.wait(.25)
                    self.wake_event.clear()
        self.thread = threading.Thread(target=loop, name="gst-local-worker", daemon=True)
        self.thread.start()

    def close(self):
        self.stop_event.set()
        self.wake_event.set()
        if self.thread:
            self.thread.join(timeout=2)
        self.telemetry.close()
        if self.guard and callable(getattr(self.guard, 'close', None)):
            self.guard.close()
