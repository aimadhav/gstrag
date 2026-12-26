"""Bounded Jina reranking of already-authorised candidates, with LRU reuse."""
from collections import OrderedDict
import hashlib
import json
import math
import os
import time

import requests
from .request_timing import timed_http
from .privacy import redact_sensitive
from .hybrid import CANDIDATE_LIMIT


class RerankFailure(RuntimeError):
    def __init__(self, code):
        super().__init__("reranker_unavailable")
        self.code = code


class JinaReranker:
    def __init__(self, model="jina-reranker-v3.5", key=None, session=None):
        self.model = model
        self.key = key or os.environ.get("JINA_API_KEY")
        self.session = session or requests.Session()
        self.cache = OrderedDict()

    def rerank(self, question, records, top_n=10):
        question = redact_sensitive(question)
        if not self.key:
            raise RuntimeError("reranker_not_configured")
        records = records[:CANDIDATE_LIMIT]
        top_n = min(top_n, len(records))
        if not top_n:
            return [], {"status": "empty", "model": self.model, "input_count": 0}
        documents = [redact_sensitive(r["embedding_text"]) for r in records]
        identity = hashlib.sha256(json.dumps([self.model, question, documents, top_n], ensure_ascii=False).encode()).hexdigest()
        started = time.monotonic()
        cached = identity in self.cache
        if cached:
            entries = self.cache.pop(identity)
        else:
            payload = {"model": self.model, "query": question, "documents": documents,
                       "top_n": top_n, "return_documents": False}
            for attempt in range(2):
                try:
                    response = timed_http('http.jina.rerank', self.session.post, "https://api.jina.ai/v1/rerank",
                        headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"},
                        json=payload, timeout=(5, 8), allow_redirects=False)
                except requests.Timeout:
                    raise RerankFailure("timeout") from None
                except requests.RequestException:
                    raise RerankFailure("transport") from None
                if response.status_code == 200:
                    break
                retry = getattr(response, "headers", {}).get("Retry-After", "2")
                if (attempt or response.status_code not in {429, 502, 503, 504}
                        or not retry.isdigit() or int(retry) > 5):
                    raise RerankFailure(f"http_{response.status_code}")
                time.sleep(max(1, int(retry)))
            entries = response.json().get("results", [])
        indexes = [r.get("index") for r in entries]
        if (len(entries) != top_n or len(set(indexes)) != top_n
                or any(type(i) is not int or not 0 <= i < len(records) for i in indexes)
                or any(type(r.get("relevance_score")) not in {float, int}
                       or not math.isfinite(r["relevance_score"]) for r in entries)):
            raise ValueError("invalid_reranker_result")
        self.cache[identity] = entries
        while len(self.cache) > 64:
            self.cache.popitem(last=False)
        return [records[i] for i in indexes], {"status": "reranked", "model": self.model,
            "input_count": len(records), "output_count": top_n, "cache_hit": cached,
            "seconds": round(time.monotonic() - started, 3),
            "top_chunks": [{"chunk_id": records[r["index"]]["chunk_id"], "score": r["relevance_score"]} for r in entries]}
