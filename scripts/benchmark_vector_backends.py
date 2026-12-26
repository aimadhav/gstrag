"""Read-only vector experiment. Requires optional faiss-cpu and configured APIs.

Queries are independently authored examples, not the frozen evaluation set.
Writes only the requested report. Never publishes or updates an index.
"""
import argparse
import collections
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import ssl
import statistics
import threading
import time

import numpy as np
import requests
from dotenv import load_dotenv

from gst_rag.privacy import redact_sensitive
from gst_rag.vector_store import API_VERSION, DIMENSION, Jina, NAMESPACES, PineconeStore, Snapshot, namespaces_for

QUERIES = [
    "How is a mixed supply taxed?", "What makes a supply composite?",
    "What is the value of a supply when parties are related?",
    "When is tax due on an advance for services?", "Who pays GST under reverse charge?",
    "What are the conditions for composition levy?", "What is GST TDS?",
    "What information is reported in GSTR-1?", "What happens during a GST audit?",
    "When can an exporter claim a refund of input tax credit?",
    "How does the principal supply affect a composite supply?",
    "What is the difference between a credit note and a debit note?",
    "What are the conditions for input tax credit on capital goods?",
    "How is aggregate turnover calculated for composition taxpayers?",
    "When must an e-commerce operator collect tax at source?",
    "What are the rules for valuing supplies without a monetary price?",
    "What is the effect of a notification changing a tax rate?",
    "How does time of supply work for goods?", "What is a nil rated supply?",
    "What are the requirements for a tax invoice?",
]


def cache_key(text, task):
    return hashlib.sha256(json.dumps([Jina.model, task, redact_sensitive(text)], ensure_ascii=False).encode()).hexdigest()


def stats(values):
    return {"p50_ms": round(float(np.percentile(values, 50)), 3),
            "p95_ms": round(float(np.percentile(values, 95)), 3),
            "mean_ms": round(float(np.mean(values)), 3)}


def rss():
    try:
        import psutil
        return psutil.Process().memory_info().rss
    except ImportError:
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="outputs/vector_backend_benchmark.json")
    parser.add_argument("--queries", type=int, default=20)
    parser.add_argument("--remote-queries", type=int, default=12)
    args = parser.parse_args()
    load_dotenv(".env")
    import faiss
    faiss.omp_set_num_threads(1)
    begin = time.perf_counter()
    snapshot = Snapshot(json.loads(Path("data/app/corpus.json").read_text(encoding="utf-8")))
    records = snapshot.records
    legacy = json.loads(Path("data/app/cache/jina_cache.json").read_text(encoding="utf-8"))
    db = sqlite3.connect("file:data/app/cache/jina_cache.sqlite3?mode=ro", uri=True)
    cache = {k: json.loads(v) for k, v in db.execute("SELECT key,vector FROM embeddings")}
    cache = legacy | cache
    missing = [r["chunk_id"] for r in records if cache_key(r["embedding_text"], "retrieval.passage") not in cache]
    if missing:
        raise ValueError(f"{len(missing)} document vectors missing; refusing incomplete comparison")
    vectors = np.asarray([cache[cache_key(r["embedding_text"], "retrieval.passage")] for r in records], dtype="float32")
    if vectors.shape != (len(records), DIMENSION) or not np.isfinite(vectors).all():
        raise ValueError("Invalid document vectors")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if (norms == 0).any():
        raise ValueError("Zero vector")
    vectors = np.ascontiguousarray(vectors / norms)
    groups = {ns: np.array([i for i, r in enumerate(records) if NAMESPACES[r["source_type"]] == ns], dtype=int)
              for ns in NAMESPACES.values()}
    indexes, matrices = {}, {}
    t = time.perf_counter()
    for ns, ids in groups.items():
        matrices[ns] = np.ascontiguousarray(vectors[ids])
    matrix_init = (time.perf_counter() - t) * 1000
    t = time.perf_counter()
    for ns, matrix in matrices.items():
        index = faiss.IndexFlatIP(DIMENSION)
        index.add(matrix)
        indexes[ns] = index
    faiss_init = (time.perf_counter() - t) * 1000
    init_ms = (time.perf_counter() - begin) * 1000
    queries = QUERIES[:max(1, min(args.queries, len(QUERIES)))]
    qvectors = []
    # Only these newly authored, non-sensitive queries go to Jina.
    absent = [q for q in queries if cache_key(q, "retrieval.query") not in cache]
    if absent:
        response = requests.post("https://api.jina.ai/v1/embeddings", timeout=(5, 120),
            headers={"Authorization": "Bearer " + os.environ["JINA_API_KEY"]},
            json={"model": Jina.model, "task": "retrieval.query", "normalized": True,
                  "embedding_type": "float", "truncate": False, "input": absent})
        response.raise_for_status()
        rows = sorted(response.json()["data"], key=lambda x: x["index"])
        if [r["index"] for r in rows] != list(range(len(absent))):
            raise ValueError("Invalid query embedding response")
        cache.update({cache_key(q, "retrieval.query"): row["embedding"] for q, row in zip(absent, rows)})
    for q in queries:
        v = np.asarray(cache[cache_key(q, "retrieval.query")], dtype="float32")
        if v.shape != (DIMENSION,) or not np.isfinite(v).all() or not np.linalg.norm(v):
            raise ValueError("Invalid query vector")
        qvectors.append(np.ascontiguousarray(v / np.linalg.norm(v)))
    # Keep non-sensitive experimental query vectors for exact reproducibility.
    np.savez("tmp/vector_benchmark_queries.npz", vectors=np.asarray(qvectors))
    store = PineconeStore(snapshot)
    t = time.perf_counter()
    info = store.connect()
    connect_ms = (time.perf_counter() - t) * 1000
    host = requests.utils.urlparse(store.host).hostname
    network_probe = {}
    try:
        t = time.perf_counter()
        address = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)[0][4]
        network_probe["dns_ms"] = round((time.perf_counter()-t)*1000, 2)
        t = time.perf_counter()
        with socket.create_connection(address[:2], timeout=10) as sock:
            network_probe["tcp_ms"] = round((time.perf_counter()-t)*1000, 2)
            t = time.perf_counter()
            with ssl.create_default_context().wrap_socket(sock, server_hostname=host):
                network_probe["tls_ms"] = round((time.perf_counter()-t)*1000, 2)
    except OSError as exc:
        network_probe["error"] = type(exc).__name__
    local = threading.local()
    sessions = []
    session_lock = threading.Lock()
    def session(ns):
        if not hasattr(local, "sessions"):
            local.sessions = {}
        if ns not in local.sessions:
            local.sessions[ns] = requests.Session()
            with session_lock:
                sessions.append(local.sessions[ns])
        return local.sessions[ns]
    http = []
    def remote(ns, v):
        t = time.perf_counter()
        # Same bounded retries as the serving adapter, including backoff.
        for attempt in range(3):
            try:
                r = session(ns).post(store.host + "/query", headers={"Api-Key": store.key,
                    "X-Pinecone-Api-Version": API_VERSION}, json={"namespace": ns, "vector": v.tolist(),
                    "topK": 40, "includeValues": False, "includeMetadata": True,
                    "filter": {"corpus_id": {"$eq": snapshot.corpus_id}, "embedding_model": {"$eq": Jina.model}}},
                    timeout=(5, 30), allow_redirects=False)
                if r.status_code in {408, 500, 502, 503, 504} and attempt < 2:
                    time.sleep(.5 * 2**attempt)
                    continue
                r.raise_for_status()
                break
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(.5 * 2**attempt)
        payload = r.json()
        if payload.get("namespace", ns) != ns:
            raise ValueError("Unexpected namespace")
        matches = []
        for m in payload["matches"]:
            rec = snapshot.by_id.get(m["id"])
            if rec is None or NAMESPACES[rec["source_type"]] != ns or m.get("metadata") != snapshot.metadata(rec):
                raise ValueError("Invalid or stale metadata")
            matches.append((m["id"], float(m["score"])))
        http.append({"namespace": ns, "ms": (time.perf_counter()-t)*1000, "attempts": attempt+1,
                     "headers_ms": r.elapsed.total_seconds()*1000, "bytes": len(r.content)})
        return matches
    def local_search(kind, ns, v):
        if kind == "numpy":
            scores = matrices[ns] @ v
            order = np.argsort(-scores, kind="stable")[:40]
            values = scores[order]
        else:
            values, order = indexes[ns].search(v.reshape(1, -1), min(40, len(groups[ns])))
            values, order = values[0], order[0]
        return [(snapshot.vector_id(records[groups[ns][int(i)]]), float(s)) for i, s in zip(order, values)]
    report = {"counts": {k: len(v) for k, v in groups.items()}, "dimension": DIMENSION,
              "raw_vector_bytes": vectors.nbytes, "matrix_init_ms": matrix_init, "faiss_init_ms": faiss_init,
              "snapshot_and_cache_init_ms": init_ms, "rss_bytes": rss(), "pinecone_connect_ms": connect_ms,
              "pinecone_config": {k: info.get(k) for k in ("dimension", "metric", "spec", "vector_type")},
              "network_probe": network_probe, "plans": {}, "http": []}
    for plan in ("plus", "pro"):
        ns = namespaces_for(plan)
        timing = {k: [] for k in ("sequential", "parallel", "numpy", "faiss")}
        comparison = []
        with ThreadPoolExecutor(max_workers=len(ns)) as pool:
            for qi, v in enumerate(qvectors):
                outputs = {}
                methods = ("sequential", "parallel", "numpy", "faiss") if qi < args.remote_queries else ("numpy", "faiss")
                for method in methods:
                    t = time.perf_counter()
                    if method == "sequential":
                        out = [remote(n, v) for n in ns]
                    elif method == "parallel":
                        out = list(pool.map(lambda n: remote(n, v), ns))
                    else:
                        out = [local_search(method, n, v) for n in ns]
                    timing[method].append((time.perf_counter()-t)*1000)
                    outputs[method] = out
                for ni, n in enumerate(ns):
                    ref = dict(outputs["numpy"][ni])
                    for method in ("faiss", "sequential", "parallel"):
                        if method not in outputs:
                            continue
                        other = dict(outputs[method][ni])
                        common = ref.keys() & other.keys()
                        comparison.append({"query": qi, "namespace": n, "method": method,
                            "overlap": len(common), "reference_count": len(ref),
                            "max_common_score_delta": max((abs(ref[k]-other[k]) for k in common), default=None),
                            "only_local": len(ref.keys()-other.keys()), "only_other": len(other.keys()-ref.keys()),
                            "local_only_ids": sorted(ref.keys()-other.keys()),
                            "other_only_ids": sorted(other.keys()-ref.keys()),
                            "local_boundary_score": min(ref.values()),
                            "other_boundary_score": min(other.values()),
                            "local_scores_for_differences": {k: ref[k] for k in ref.keys()-other.keys()},
                            "other_scores_for_differences": {k: other[k] for k in other.keys()-ref.keys()}})
        report["plans"][plan] = {"latency": {k: stats(v) for k, v in timing.items() if v},
                                  "sample_counts": {k: len(v) for k, v in timing.items()},
                                  "parity": comparison}
    report["http"] = [{**h, "ms": round(h["ms"], 2), "headers_ms": round(h["headers_ms"], 2)} for h in http]
    report["http_summary"] = {ns: {"latency": stats([h["ms"] for h in http if h["namespace"] == ns]),
        "retries": sum(h["attempts"]-1 for h in http if h["namespace"] == ns),
        "mean_bytes": round(statistics.mean(h["bytes"] for h in http if h["namespace"] == ns))}
        for ns in groups}
    # Warm concurrent local requests, one BLAS thread is recommended for repeatability.
    for kind in ("numpy", "faiss"):
        for workers in (1, 5, 10):
            t = time.perf_counter()
            def timed(v):
                start = time.perf_counter()
                for n in namespaces_for("pro"):
                    local_search(kind, n, v)
                return (time.perf_counter()-start)*1000
            cpu = time.process_time()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                samples = list(pool.map(timed, qvectors))
            report.setdefault("concurrent_local", {}).setdefault(kind, {})[workers] = {
                **stats(samples), "wall_ms": round((time.perf_counter()-t)*1000, 2),
                "cpu_ms": round((time.process_time()-cpu)*1000, 2)}
    for s in sessions:
        s.close()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("counts", "dimension", "raw_vector_bytes", "matrix_init_ms",
          "faiss_init_ms", "snapshot_and_cache_init_ms", "rss_bytes", "network_probe", "http_summary",
          "concurrent_local")}, indent=2))
    for plan, results in report["plans"].items():
        print(plan, results["latency"], results["sample_counts"])


if __name__ == "__main__":
    main()
