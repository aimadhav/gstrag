"""RRF behavior and live-service boundaries, with synthetic offline providers."""

import copy
from contextlib import contextmanager
import json
import unittest
from unittest.mock import patch

from gst_rag.hybrid import keyword_candidates, reciprocal_rank_fusion
from gst_rag.ingestion import write_json
from gst_rag.service import RetrievalService, Worker
from gst_rag.store import Store
from gst_rag.telemetry import Telemetry
from gst_rag.vector_store import Snapshot
import test_pinecone_service as service_fixtures
from test_vector_store import VECTOR


def row(chunk_id):
    return {"chunk_id": chunk_id, "embedding_text": chunk_id}


class FusionTests(unittest.TestCase):
    def test_agreement_beats_single_branch_and_uses_rank_not_raw_scores(self):
        a, b, c = map(row, ("keyword-only", "both", "dense-only"))
        records, audit = reciprocal_rank_fusion([a, b], [c, b])
        self.assertEqual(records[0], b)
        self.assertAlmostEqual(audit["ranked"][0]["rrf_score"], 2 / 62)
        self.assertEqual(audit["union_candidates"], 3)
        self.assertEqual(audit["fused_candidates"], 3)

    def test_duplicate_hit_cannot_vote_twice_or_shift_subsequent_unique_rank(self):
        a, b = map(row, ("a", "b"))
        records, audit = reciprocal_rank_fusion([a, a, b], [b])
        self.assertEqual(records, [b, a])
        self.assertEqual(audit["keyword_candidates"], 2)
        self.assertEqual(audit["ranked"][0]["keyword_rank"], 2)
        self.assertAlmostEqual(audit["ranked"][1]["rrf_score"], 1 / 61)

    def test_ties_are_reproducible_and_union_is_bounded(self):
        a, b = map(row, ("a", "b"))
        forward, _ = reciprocal_rank_fusion([a], [b])
        reverse, _ = reciprocal_rank_fusion([b], [a])
        self.assertEqual(forward, reverse)
        records, audit = reciprocal_rank_fusion([row(str(i)) for i in range(30)], [], limit=24)
        self.assertEqual(len(records), 24)
        self.assertEqual(audit["union_candidates"], 30)

    def test_empty_keyword_branch_is_explicit_dense_ranking(self):
        dense = [row("a"), row("b")]
        records, audit = reciprocal_rank_fusion([], dense)
        self.assertEqual(records, dense)
        self.assertEqual(audit["keyword_candidates"], 0)
        self.assertEqual(reciprocal_rank_fusion([], [])[0], [])

    def test_zero_overlap_is_not_a_keyword_vote(self):
        rows = [row("b"), row("a"), row("no-match")]
        self.assertEqual(keyword_candidates(rows, [2, 2, 0]), [rows[1], rows[0]])
        with self.assertRaises(ValueError):
            keyword_candidates(rows, [float("nan"), 1, 0])
        with self.assertRaises(ValueError):
            keyword_candidates(rows, [1])

    def test_invalid_fusion_configuration(self):
        for args in ({"k": 0}, {"limit": 0}, {"k": True}):
            with self.assertRaises(ValueError):
                reciprocal_rank_fusion([], [], **args)


class HybridServiceTests(unittest.TestCase):
    def setUp(self):
        # Reuse only setup, not the dense-only assertions in ServiceTests.
        service_fixtures.ServiceTests.setUp(self)
        self.settings.retriever = "hybrid"
        self.service = RetrievalService(self.settings)

    def test_both_branches_reach_reranker_and_keyword_rescues_a_dense_miss(self):
        extra = copy.deepcopy(self.bundle["records"][0])
        extra.update(chunk_id="exact-reference", embedding_text="Section 99 specialreference conditions.",
                     text="Section 99 specialreference conditions.")
        self.bundle["records"].append(extra)
        write_json(self.root / "data/app/corpus.json", self.bundle)
        self.remote.snapshot = Snapshot(self.bundle)
        self.remote.upsert([VECTOR] * len(self.bundle["records"]))
        self.service = RetrievalService(self.settings)
        dense_hit = self.bundle["records"][0]
        self.remote.search = lambda *a, **kw: [(dense_hit, .99)]
        received = []

        class Reranker:
            def rerank(inner, question, records):
                received.extend(records)
                return records, {"status": "reranked"}

        self.service.reranker = Reranker()
        packet = self.service.retrieve("specialreference", [], None, "plus")
        self.assertEqual({r["chunk_id"] for r in received}, {dense_hit["chunk_id"], "exact-reference"})
        self.assertEqual(packet["fusion"]["keyword_candidates"], 1)
        self.assertEqual(packet["fusion"]["dense_candidates"], 1)
        self.assertEqual(packet["fusion"]["method"], "reciprocal_rank_fusion")
        self.assertEqual(packet["fusion"]["dense_backend"], "pinecone")
        self.assertEqual(self.jina_calls, [(["specialreference"], "retrieval.query")])
        self.assertTrue(any(c["document_id"] == extra["document_id"] for c in packet["citations"]))

    def test_plus_lexical_index_ranks_and_rerank_exclude_firm_books(self):
        books, index = self.service.keyword_indexes["plus"]
        self.assertTrue(all(r["source_type"] == "icai_book" for r in books))
        self.assertEqual(len(index.lengths), len(books))
        for plan in ("plus", "pro"):
            packet = self.service.retrieve("SYNTHETIC_PRIVATE_TEXT_firm_book", [], None, plan)
            ids = {r["chunk_id"] for r in packet["fusion"]["ranked"]}
            self.assertEqual("1" in ids, plan == "pro")
            self.assertTrue(all(c["source_type"] != "firm_book" for c in packet["citations"]) if plan == "plus" else True)

    def test_detailed_plus_trace_shows_matches_without_firm_text_or_vectors(self):
        observed = {}

        class Span:
            def __init__(self, name):
                self.name = name

            def update(self, **values):
                observed.setdefault(self.name, {}).update(values)

        class Client:
            @contextmanager
            def start_as_current_observation(self, *, name, **kwargs):
                yield Span(name)

        telemetry = Telemetry(True, Client(), capture_stage_io=True)
        book = self.bundle["records"][0]
        self.remote.search = lambda *a, **kw: [(book, .99)]
        with telemetry.trace({'id': 'synthetic', 'conversation_id': 'session', 'plan_at_retrieval': 'plus'}):
            self.service.retrieve(book['embedding_text'], [], None, 'plus')
        hits = observed['bm25.search']['output']['matches']
        self.assertTrue(hits[0]['matched_terms'])
        self.assertEqual(observed['pinecone.search']['output']['matches'][0]['score'], .99)
        self.assertEqual(observed['jina.embed']['output'], {'vectors': 1, 'dimensions': len(VECTOR)})
        self.assertEqual(observed['retrieval.fusion']['output']['ranked'][0]['dense_rank'], 1)
        self.assertTrue(observed['retrieval.pack_evidence']['output']['chosen'])
        self.assertNotIn('SYNTHETIC_PRIVATE_TEXT_firm_book', json.dumps(observed))

    def test_worker_rebuilds_lexical_indexes_after_snapshot_replacement(self):
        # Keep dense search empty so only the rebuilt lexical index can find it.
        self.remote.search = lambda *a, **kw: []
        store = Store(self.root / "worker.db")
        user = store.create_user("synthetic-user", "not-a-real-password-hash")
        worker = Worker(store, lambda: RetrievalService(self.settings))
        worker.service = old = self.service
        old_record = self.bundle["records"][0]
        first = store.enqueue(user["id"], old_record["embedding_text"], "2023-02-28", ["pencil_sharpeners"], None)
        self.assertTrue(old.is_current())
        self.assertTrue(worker.run_once())
        before = json.loads(store.query(first["id"])["private_packet"])
        self.assertEqual([r["chunk_id"] for r in before["fusion"]["ranked"]], [old_record["chunk_id"]])
        self.assertEqual(before["fusion"]["dense_candidates"], 0)

        replacement = copy.deepcopy(self.bundle)
        replacement["records"][0].update(chunk_id="replacement-book", text="replacementlexicalonly",
                                           embedding_text="replacementlexicalonly")
        candidate = self.root / "data/app/replacement.json"
        write_json(candidate, replacement)
        candidate.replace(self.root / "data/app/corpus.json")
        self.remote.snapshot = Snapshot(replacement)
        self.remote.upsert([VECTOR] * len(replacement["records"]))
        self.assertFalse(old.is_current())

        second = store.enqueue(user["id"], "replacementlexicalonly", "2023-02-28", ["pencil_sharpeners"], None)
        self.assertTrue(worker.run_once())
        self.assertIsNot(worker.service, old)
        self.assertTrue(worker.service.is_current())
        after = json.loads(store.query(second["id"])["private_packet"])
        self.assertEqual([r["chunk_id"] for r in after["fusion"]["ranked"]], ["replacement-book"])
        self.assertEqual(after["fusion"]["dense_candidates"], 0)
        self.assertEqual([c["excerpt"] for c in after["citations"]], ["replacementlexicalonly"])
        for plan in ("plus", "pro"):
            books, index = worker.service.keyword_indexes[plan]
            self.assertNotIn(old_record["chunk_id"], {r["chunk_id"] for r in books})
            self.assertTrue(all(score == 0 for score in index.scores(old_record["embedding_text"])))
        self.assertEqual(old.corpus.records[0], old_record)

    def test_mandatory_notification_is_not_lost_to_fusion_or_reranking(self):
        self.remote.search = lambda *a, **kw: []
        packet = self.service.retrieve("nooverlap", ["pencil_sharpeners"], "2023-03-01", "plus")
        self.assertEqual(packet["fusion"]["fused_candidates"], 0)
        self.assertEqual([c["source_type"] for c in packet["citations"]], ["notification"])
        earlier = self.service.retrieve("nooverlap", ["pencil_sharpeners"], "2023-02-28", "plus")
        self.assertEqual(earlier["citations"], [])

    def test_provider_failure_does_not_silently_change_to_keyword_only(self):
        self.remote.search = lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("synthetic outage"))
        with self.assertRaises(RuntimeError):
            self.service.retrieve("synthetic", [], None, "plus")

    def test_disallowed_or_changed_dense_candidate_is_rejected_before_rerank(self):
        for record in (self.bundle["records"][1], {**self.bundle["records"][0], "embedding_text": "changed"}):
            self.remote.search = lambda *a, **kw: [(record, .9)]
            with self.assertRaises(ValueError):
                self.service.retrieve("synthetic", [], None, "plus")

    def test_sensitive_question_masked_before_embedding_and_audit(self):
        packet = self.service.retrieve("PAN ABCDE1234F", [], None, "plus")
        self.assertEqual(self.jina_calls[-1], (["PAN [PAN_REDACTED]"], "retrieval.query"))
        self.assertNotIn("ABCDE1234F", json.dumps(packet))

    def test_local_dense_variant_uses_same_fusion_without_connecting_pinecone(self):
        self.settings.retriever = "hybrid_jina"
        with patch("gst_rag.service.PineconeStore", side_effect=AssertionError("no remote store")):
            service = RetrievalService(self.settings)
        packet = service.retrieve("SYNTHETIC_PRIVATE_TEXT_icai_book", [], None, "plus")
        self.assertEqual(packet["fusion"]["dense_backend"], "jina")
        self.assertEqual(packet["fusion"]["keyword_candidates"], 1)
        self.assertTrue(all(c["source_type"] != "firm_book" for c in packet["citations"]))
        self.assertTrue(all("firm_book" not in text for texts, _ in self.jina_calls for text in texts))

    def test_unknown_plan_rejected_before_any_provider_call(self):
        with self.assertRaises(ValueError):
            self.service.retrieve("synthetic", [], None, "premium")
        self.assertEqual(self.jina_calls, [])


if __name__ == "__main__":
    unittest.main()
