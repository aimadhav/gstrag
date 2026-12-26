"""Offline local retrieval contract and cache failure tests (stdlib unittest)."""

import hashlib
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import numpy as np

from gst_rag.local_vectors import LocalVectorStore
from gst_rag.privacy import redact_sensitive
from gst_rag.vector_store import DIMENSION, Jina, NAMESPACES, PineconeStore, Snapshot


def vector(x=1, y=0):
    return [x, y] + [0.] * (DIMENSION - 2)


def key(text, task="retrieval.passage", model=Jina.model):
    return hashlib.sha256(json.dumps([model, task, redact_sensitive(text)],
                                    ensure_ascii=False).encode()).hexdigest()


class LocalVectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.seed = self.root / "data/app/cache/jina_cache.json"
        self.seed.parent.mkdir(parents=True)
        self.db = self.seed.with_suffix(".sqlite3")
        # Deliberately reverse chunk order to test ties at the namespace cutoff.
        sources = [("z", "icai_book"), ("a", "icai_book"), ("b", "icai_book"),
                   ("firm", "firm_book"), ("notice", "notification")]
        self.records = [{"chunk_id": chunk, "document_id": "doc-" + chunk,
                         "source_type": source, "plan_required": "pro" if source == "firm_book" else "plus",
                         "pages": [1, 2], "embedding_text": "GST ₹ " + chunk}
                        for chunk, source in sources]
        self.snapshot = Snapshot({"records": self.records, "sources": [], "links": []})
        self.cache = {key(r["embedding_text"]): vector(3, 4) for r in self.records}
        self.cache[key(self.records[2]["embedding_text"])] = vector(-1, 0)
        self.cache[key(self.records[3]["embedding_text"])] = vector(10, 0)
        self.write_cache()
        self.store = LocalVectorStore(self.snapshot, self.root)

    def write_cache(self):
        self.seed.write_text(json.dumps(self.cache, ensure_ascii=False), encoding="utf-8")

    def write_db(self, rows):
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                db.execute("CREATE TABLE embeddings (key TEXT PRIMARY KEY, vector TEXT NOT NULL)")
                db.executemany("INSERT INTO embeddings VALUES (?, ?)",
                               [(k, json.dumps(v)) for k, v in rows.items()])

    def test_cosine_per_namespace_and_plan_downgrade(self):
        self.store.connect()
        pro = self.store.search(vector(7), "pro", top_k=1)
        self.assertEqual([r["chunk_id"] for r, _ in pro], ["firm", "a", "notice"])
        np.testing.assert_allclose([s for _, s in pro], [1, .6, .6], atol=1e-7)
        plus = self.store.search(vector(), "plus", top_k=1)
        self.assertEqual([r["chunk_id"] for r, _ in plus], ["a", "notice"])

    def test_negative_scores_and_global_tie_order(self):
        self.store.connect()
        result = self.store.search(vector(), "plus")
        self.assertEqual([r["chunk_id"] for r, _ in result], ["a", "notice", "z", "b"])
        self.assertEqual(result[-1][1], -1.)

    def test_same_records_and_cosines_as_pinecone_contract(self):
        self.store.connect()
        remote = PineconeStore(self.snapshot, key="offline")

        def query(method, path, body=None, **kwargs):
            self.assertEqual((method, path), ("POST", "/query"))
            query_vector = np.array(body["vector"], dtype=float)
            query_vector /= np.linalg.norm(query_vector)
            matches = []
            for record in self.records:
                if NAMESPACES[record["source_type"]] != body["namespace"]:
                    continue
                values = np.array(self.cache[key(record["embedding_text"])], dtype=float)
                score = float(values @ query_vector / np.linalg.norm(values))
                matches.append({"id": self.snapshot.vector_id(record), "score": score,
                                "metadata": self.snapshot.metadata(record)})
            matches.sort(key=lambda m: (-m["score"], self.snapshot.by_id[m["id"]]["chunk_id"]))
            return {"namespace": body["namespace"], "matches": matches[:body["topK"]]}

        with patch.object(remote, "request", side_effect=query):
            for plan in ("plus", "pro"):
                for k in (1, 2, 10):
                    local, expected = self.store.search(vector(8, 2), plan, k), remote.search(vector(8, 2), plan, k)
                    self.assertEqual([r for r, _ in local], [r for r, _ in expected])
                    np.testing.assert_allclose([s for _, s in local], [s for _, s in expected], atol=1e-7)

    def test_no_key_network_or_cache_writes(self):
        before = self.seed.read_bytes(), self.seed.stat().st_mtime_ns
        with patch.dict(os.environ, {}, clear=True), \
                patch("requests.sessions.Session.request", side_effect=AssertionError("network")), \
                patch("gst_rag.vector_store.app_jina", side_effect=AssertionError("encoder")):
            self.store.connect()
            self.store.search(vector(), "pro")
        self.assertEqual((self.seed.read_bytes(), self.seed.stat().st_mtime_ns), before)
        self.assertFalse(self.db.exists())

    def test_sqlite_only_and_json_precedence(self):
        self.write_db(self.cache | {key(self.records[0]["embedding_text"]): vector(-1)})
        original = self.db.read_bytes()
        # JSON wins conflicts, exactly as app_jina does.
        self.store.connect()
        self.assertIn("z", [r["chunk_id"] for r, _ in self.store.search(vector(), "plus", 2)])
        self.seed.unlink()
        fresh = LocalVectorStore(self.snapshot, self.root)
        fresh.connect()
        self.assertEqual(fresh.search(vector(), "plus")[-1][0]["chunk_id"], "z")
        self.assertEqual(self.db.read_bytes(), original)

    def test_mixed_cache_and_legacy_seed(self):
        missing = self.cache.pop(key(self.records[3]["embedding_text"]))
        self.write_cache()
        self.write_db({key(self.records[3]["embedding_text"]): missing})
        legacy = self.root / "data/processed/notification_experiment_v01/jina_cache.json"
        legacy.parent.mkdir(parents=True)
        self.seed.replace(legacy)
        self.store.connect()
        self.assertEqual(len(self.store.search(vector(), "pro")), 5)

    def test_app_seed_shadows_legacy_seed(self):
        legacy = self.root / "data/processed/notification_experiment_v01/jina_cache.json"
        legacy.parent.mkdir(parents=True)
        legacy.write_bytes(self.seed.read_bytes())
        self.seed.write_text("{}")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.store.connect()

    def test_incomplete_pro_cache_blocks_entire_snapshot_and_can_retry(self):
        missing = self.cache.pop(key(self.records[3]["embedding_text"]))
        self.write_cache()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.store.connect()
        with self.assertRaisesRegex(ValueError, "Connect"):
            self.store.search(vector(), "plus")
        self.cache[key(self.records[3]["embedding_text"])] = missing
        self.write_cache()
        self.store.connect()
        self.assertEqual(len(self.store.search(vector(), "pro")), 5)

    def test_query_task_and_other_model_cannot_fill_passage_miss(self):
        text = self.records[0]["embedding_text"]
        del self.cache[key(text)]
        self.cache[key(text, task="retrieval.query")] = vector()
        self.cache[key(text, model="other-model")] = vector()
        self.write_cache()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.store.connect()

    def test_redacted_unicode_whitespace_key_and_duplicate_text(self):
        records = self.records[:2]
        for r in records:
            r["embedding_text"] = "  GST ₹\n reach person@example.com  "
        snapshot = Snapshot({"records": records})
        self.cache = {key(records[0]["embedding_text"]): vector()}
        self.write_cache()
        local = LocalVectorStore(snapshot, self.root)
        local.connect()
        self.assertEqual(len(local.search(vector(), "plus")), 2)

    def test_invalid_cached_vectors_never_publish_partial_snapshot(self):
        for bad in ([], vector()[:-1], [vector()], vector(float("nan")),
                    vector(float("inf")), vector(0), None, "invalid"):
            with self.subTest(bad=str(bad)[:30]):
                self.cache[key(self.records[3]["embedding_text"])] = bad
                self.write_cache()
                local = LocalVectorStore(self.snapshot, self.root)
                with self.assertRaises(ValueError):
                    local.connect()
                with self.assertRaisesRegex(ValueError, "Connect"):
                    local.search(vector(), "plus")

    def test_invalid_queries_plans_and_k(self):
        self.store.connect()
        for bad in ([], vector()[:-1], [vector()], vector(float("nan")), vector(float("inf")), vector(0), None):
            with self.assertRaises(ValueError):
                self.store.search(bad, "plus")
        for plan in ("Pro", "admin", "", None):
            with self.assertRaises(ValueError):
                self.store.search(vector(), plan)
        for k in (0, -1, 101, True, 1.5, None):
            with self.assertRaises(ValueError):
                self.store.search(vector(), "plus", k)

    def test_extreme_finite_vectors_normalize_without_overflow(self):
        self.cache = {k: vector(1e300, 1e300) for k in self.cache}
        self.write_cache()
        self.store.connect()
        for magnitude in (1e300, 1e-300):
            self.assertAlmostEqual(self.store.search(vector(magnitude, magnitude), "plus")[0][1], 1., places=6)

    def test_corrupt_caches_fail_closed(self):
        for payload in ("{", "[]"):
            self.seed.write_text(payload)
            with self.assertRaisesRegex(ValueError, "JSON"):
                self.store.connect()
        self.seed.unlink()
        self.db.write_bytes(b"not sqlite")
        with self.assertRaisesRegex(ValueError, "SQLite"):
            self.store.connect()

    def test_empty_snapshot_and_unconnected_search(self):
        with self.assertRaisesRegex(ValueError, "Connect"):
            self.store.search(vector(), "plus")
        self.seed.unlink()
        local = LocalVectorStore(Snapshot({"records": []}), self.root)
        self.assertEqual(sum(local.connect()["counts"].values()), 0)
        self.assertEqual(local.search(vector(), "pro"), [])

    def test_snapshot_results_and_matrices_are_isolated(self):
        self.records[0]["pages"].append(99)
        self.records[0]["source_type"] = "firm_book"
        self.store.connect()
        result = self.store.search(vector(), "plus")
        result[0][0]["pages"].append(200)
        result[0][0]["source_type"] = "firm_book"
        self.store.snapshot.records.clear()
        again = self.store.search(vector(), "plus")
        self.assertEqual(len(again), 4)
        self.assertTrue(all(r["pages"] == [1, 2] for r, _ in again))
        for _, matrix in self.store._groups.values():
            with self.assertRaises(ValueError):
                matrix.setflags(write=True)

    def test_reload_requires_new_instance_and_snapshot(self):
        self.store.connect()
        info = self.store.connect()
        self.cache = {k: vector(-1) for k in self.cache}
        self.write_cache()
        self.assertEqual(self.store.connect(), info)
        self.assertAlmostEqual(self.store.search(vector(), "pro")[0][1], 1.)
        self.records[0]["pages"] = [9]
        snapshot = Snapshot({"records": self.records, "sources": [], "links": []})
        fresh = LocalVectorStore(snapshot, self.root)
        self.assertNotEqual(fresh.connect()["corpus_id"], info["corpus_id"])
        self.assertEqual(fresh.search(vector(), "pro")[0][1], -1.)


    def test_copy_plan_isolates_every_nested_json_container(self):
        shared = [{"pages": [4, 5], "flags": {"eligible": True}, "empty": []}]
        for record in self.records:
            record["evidence_spans"] = shared
            record["notification"] = {"nested": [{"values": [None, False, 1.5, "₹"]}]}
        local = LocalVectorStore(Snapshot({"records": self.records}), self.root)
        local.connect()
        expected = deepcopy(local.search(vector(), "pro"))
        first = local.search(vector(), "pro")
        second = local.search(vector(), "pro")

        def containers(value):
            if isinstance(value, dict):
                yield value
                for child in value.values():
                    yield from containers(child)
            elif isinstance(value, list):
                yield value
                for child in value:
                    yield from containers(child)

        # No mutable node may be shared with another hit, another call, or the
        # supplied snapshot, even when multiple source records alias one value.
        seen = set()
        for record, _ in first + second:
            for node in containers(record):
                self.assertNotIn(id(node), seen)
                seen.add(id(node))
        source_ids = {id(node) for record in self.records for node in containers(record)}
        self.assertFalse(seen & source_ids)
        for record, _ in first:
            for node in list(containers(record)):
                if isinstance(node, dict):
                    node["tampered"] = []
                else:
                    node.append({"tampered": True})
        self.assertEqual(second, expected)
        self.assertEqual(local.search(vector(), "pro"), expected)
        self.assertEqual(local.snapshot.records, self.records)

    def test_tuple_fields_keep_deepcopy_isolation(self):
        self.records[0]["extension"] = ({"values": [1]}, ("tag", {"nested": [2]}))
        local = LocalVectorStore(Snapshot({"records": self.records}), self.root)
        local.connect()
        first = next(r for r, _ in local.search(vector(), "plus") if r["chunk_id"] == "z")
        first["extension"][0]["values"].append(2)
        first["extension"][1][1]["nested"].append(3)
        second = next(r for r, _ in local.search(vector(), "plus") if r["chunk_id"] == "z")
        self.assertEqual(second["extension"], self.records[0]["extension"])


def benchmark():
    """Paired old/new production-adapter benchmark, with no cache/network writes."""
    import time
    from gst_rag.local_vectors import _normalized
    from gst_rag.vector_store import namespaces_for

    root = Path(__file__).resolve().parents[1]
    started = time.perf_counter()
    snapshot = Snapshot(json.loads((root / "data/app/corpus.json").read_text(encoding="utf-8")))
    store = LocalVectorStore(snapshot, root)
    info = store.connect()
    load_seconds = time.perf_counter() - started
    with np.load(root / "tmp/vector_benchmark_queries.npz") as saved:
        queries = saved["vectors"][:20].copy()
    if queries.shape != (20, DIMENSION):
        raise ValueError("Benchmark requires 20 existing 1024-dimensional query vectors")

    def original(query_vector, plan, top_k=40):
        namespaces = namespaces_for(plan)
        if type(top_k) is not int or not 1 <= top_k <= 100:
            raise ValueError("top_k outside demo bounds")
        query = _normalized(query_vector)
        if store._groups is None:
            raise ValueError("Connect to the complete local snapshot first")
        found = []
        for namespace in namespaces:
            records, matrix = store._groups[namespace]
            scores = matrix @ query
            for index in np.argsort(-scores, kind="stable")[:top_k]:
                found.append((deepcopy(records[index]), float(scores[index])))
        return sorted(found, key=lambda pair: (-pair[1], pair[0]["chunk_id"]))

    report = {"load_seconds": round(load_seconds, 3), "counts": info["counts"],
              "queries": 20, "repeats": 3, "top_k_per_namespace": 40, "plans": {}}
    with patch("requests.sessions.Session.request", side_effect=AssertionError("network")):
        for plan in ("plus", "pro"):
            # Equality includes every record field and exact float scores.
            for query in queries:
                if original(query, plan) != store.search(query, plan, 40):
                    raise AssertionError("Optimized results differ from original adapter")
            times = {"original": [], "optimized": []}
            for repeat in range(3):
                methods = [("original", original), ("optimized", store.search)]
                if repeat % 2:
                    methods.reverse()
                for query in queries:
                    for name, method in methods:
                        start = time.perf_counter()
                        result = method(query, plan, 40)
                        times[name].append((time.perf_counter() - start) * 1000)
                        del result
            report["plans"][plan] = {
                name: dict(zip(("p50_ms", "p95_ms"), np.percentile(values, [50, 95]).round(3).tolist()))
                for name, values in times.items()}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--benchmark"]:
        benchmark()
    else:
        unittest.main()
