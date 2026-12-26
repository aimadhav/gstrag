"""Explicit live smoke, capped at three Gemini requests and no firm-content export.

First verifies the existing transport against fictional test text. On success,
uses the real configured retriever with ICAI/notification evidence through the
ASGI API. Real-corpus export requires --allow-public-corpus. Accounts and SQLite
are temporary. Routine results may be auto-released in this temporary database
under the selective-review policy. Nothing is manually approved or indexed.
No API key or raw provider error
is printed or written. This is a smoke test, not an answer-quality benchmark.
"""

import argparse
import copy
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import time

from dotenv import load_dotenv
from fastapi.testclient import TestClient
import requests

from gst_rag.api import create_app
from gst_rag.auth import PASSWORDS, Settings
from gst_rag.generation import DraftingService, GeminiClient, GenerationError, validate_answer
from gst_rag.ingestion import write_json
from gst_rag.store import Store
from gst_rag.vector_store import namespaces_for

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ("Fictional software-test note, not GST law: a training bundle contains "
           "one device and its installation. The two components are supplied together.")


class BoundedSession:
    """Metadata by default; opt-in local payload trace, never auth headers."""
    def __init__(self, trace=False, max_calls=3):
        if type(max_calls) is not int or not 1 <= max_calls <= 18:
            raise ValueError("Explicit live request cap must be between 1 and 18")
        self.max_calls = max_calls
        self.session = requests.Session()
        self.calls = []
        self.trace = [] if trace else None

    def post(self, url, **kwargs):
        if len(self.calls) >= self.max_calls:
            raise GenerationError("live_test_call_limit")
        data = json.loads(kwargs["json"]["contents"][0]["parts"][0]["text"])
        if any(c["source_type"] == "firm_book" for c in data["evidence"]):
            raise GenerationError("evidence_policy_rejected")
        call = {"source_types": sorted({c["source_type"] for c in data["evidence"]})}
        self.calls.append(call)
        entry = None
        if self.trace is not None:
            # Opt-in local developer artifact only. Never copy request headers.
            entry = {"request_body": copy.deepcopy(kwargs["json"]), "input": data}
            self.trace.append(entry)
        started = time.monotonic()
        try:
            response = self.session.post(url, **kwargs)
            call["http_status"] = response.status_code
            if entry is not None and response.status_code == 200:
                payload = response.json()
                entry["response_candidates"] = [{
                    "finish_reason": candidate.get("finishReason"),
                    "answer_text": "".join(part.get("text", "") for part in candidate.get("content", {}).get("parts", [])
                                           if not part.get("thought"))}
                    for candidate in payload.get("candidates", [])]
                entry["usage"] = {key: value for key, value in payload.get("usageMetadata", {}).items()
                    if key in {"promptTokenCount", "candidatesTokenCount", "totalTokenCount", "thoughtsTokenCount"}
                    and type(value) is int and value >= 0}
                # Thought signatures and provider metadata are not needed.
            if response.status_code != 200:
                try:
                    error = response.json().get("error", {})
                    if error.get("status") in {"INVALID_ARGUMENT", "UNAUTHENTICATED", "PERMISSION_DENIED",
                                               "NOT_FOUND", "RESOURCE_EXHAUSTED", "UNAVAILABLE"}:
                        call["google_status"] = error["status"]
                    message = str(error.get("message", ""))
                    if len(data["evidence"]) == 1 and data["evidence"][0]["excerpt"] == FIXTURE:
                        # This branch is ONLY the fixed fictional probe. Redact
                        # the header secret even if Google echoes it in an error.
                        secret = kwargs["headers"]["x-goog-api-key"]
                        safe = message.replace(secret, "[REDACTED]")
                        safe = re.sub(r"AIza[A-Za-z0-9_-]{20,}", "[REDACTED]", safe)
                        safe = re.sub(r"https?://\S+", "[URL]", safe)
                        call["probe_error_summary"] = safe[:1000]
                    if "responseFormat" in message and "Unknown" in message:
                        call["diagnostic"] = "response_format_field_rejected"
                    for detail in error.get("details", []):
                        if detail.get("reason") in {"API_KEY_INVALID", "API_KEY_SERVICE_BLOCKED",
                                                   "API_KEY_IP_ADDRESS_BLOCKED", "BILLING_DISABLED", "SERVICE_DISABLED"}:
                            call["reason"] = detail["reason"]
                except (TypeError, ValueError, AttributeError):
                    pass
            return response
        except requests.RequestException as error:
            call["network_error"] = type(error).__name__
            raise
        finally:
            call["seconds"] = round(time.monotonic() - started, 3)


def traced_factory(factory, trace):
    """Observe the real service without changing its ranking or context."""
    def build():
        started = time.monotonic()
        service = factory()
        trace["initialisation"] = {"seconds": round(time.monotonic() - started, 3),
            "corpus_sha256": service.corpus.raw_sha256,
            "record_counts": dict(Counter(r["source_type"] for r in service.corpus.records)),
            "pinecone_snapshot_verified": service.mode == "pinecone"}
        if service.jina is not None:
            encode = service.jina.encode
            def observed_encode(texts, task):
                before, started = service.jina.requests, time.monotonic()
                vectors = encode(texts, task)
                trace.setdefault("embedding", []).append({"model": service.jina.model, "task": task,
                    "input": list(texts), "shape": list(vectors.shape), "vectors": vectors.tolist(),
                    "api_requests": service.jina.requests - before,
                    "seconds": round(time.monotonic() - started, 3)})
                return vectors
            service.jina.encode = observed_encode
        if service.pinecone is not None:
            search = service.pinecone.search
            def observed_search(vector, plan, top_k=10):
                started = time.monotonic()
                matches = search(vector, plan, top_k)
                trace["vector_search"] = {"plan": plan, "namespaces": namespaces_for(plan),
                    "top_k_per_namespace": top_k, "seconds": round(time.monotonic() - started, 3),
                    "matches": [{"chunk_id": r["chunk_id"], "document_id": r["document_id"],
                        "source_type": r["source_type"], "pages": r["pages"], "headings": r.get("headings", []),
                        "score": score} for r, score in matches]}
                return matches
            service.pinecone.search = observed_search
        retrieve = service.retrieve
        def observed_retrieve(question, topics, as_of, plan):
            trace["retrieval_input"] = {"question": question, "topic_ids": topics, "as_of": as_of, "plan": plan}
            packet = retrieve(question, topics, as_of, plan)
            trace["retrieval_packet_before_generation"] = copy.deepcopy(packet)
            return packet
        service.retrieve = observed_retrieve
        return service
    return build


def run(args):
    load_dotenv(ROOT / ".env", override=False)
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    mode = args.retriever or os.environ.get("GST_RETRIEVER", "bm25")
    session = BoundedSession(trace=args.trace)
    result = {"status": "blocked", "model": model, "retriever": mode, "key_present": bool(key),
              "firm_content_sent": False, "live_calls": session.calls, "checks": {},
              "scope": "Bounded live transport and temporary ASGI workflow; not legal accuracy or a browser/HTTP smoke."}
    if args.trace:
        result["trace"] = {"gemini_calls": session.trace,
            "ingestion": "Existing parsed/chunked/indexed corpus reused; PDF parsing and passage indexing not rerun.",
            "unimplemented_stages": ["NeMo Guardrails", "question classification", "conversational rewriting", "reranking"]}
    if not key:
        result["reason"] = "gemini_key_missing"
        return result
    scratch = ROOT / "tmp"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gemini-live-", dir=scratch) as directory:
        root = Path(directory).resolve()
        if not root.is_relative_to(scratch.resolve()):
            raise ValueError("Test workspace escaped scratch directory")
        settings = Settings(root, root / "test.sqlite3", secrets.token_urlsafe(48), retriever=mode,
                            worker_enabled=False, upload_worker_enabled=False, notification_sync_enabled=False,
                            pinecone_index=os.environ.get("PINECONE_INDEX_NAME", "gstrag-jina-v1"),
                            generation="gemini", gemini_key=key, gemini_model=model, gemini_allow_firm_content=False)
        provider = GeminiClient(settings, session=session)
        result["stage"] = "transport_probe"
        probe = {"question": "For this technical smoke test, summarise the fictional training bundle in the supplied note. This is not actual GST law.",
                 "as_of": None, "topic_ids": [], "current_law_verified": False,
                 "evidence": [{"citation_id": "S1", "source_type": "icai_book", "excerpt": FIXTURE, "truncated_for_budget": False}]}
        print('Starting one fictional-evidence Gemini probe.', flush=True)
        try:
            raw, usage = provider.generate(probe)
            answer = validate_answer(raw, {"S1": probe["evidence"][0]})
            result["checks"]["live_transport_and_schema_valid"] = True
            result["probe"] = {"answer_status": answer.status, "usage": usage}
            if args.trace:
                result["trace"]["validated_probe"] = answer.model_dump()
        except GenerationError as error:
            result["reason"] = str(error)
            result["checks"]["live_transport_and_schema_valid"] = False
            return result
        if not args.allow_public_corpus:
            result["status"] = "passed"
            result["scope"] = "Fictional-evidence transport/validator probe only; no actual corpus read or exported."
            return result

        corpus_file = ROOT / "data/app/corpus.json"
        original = corpus_file.read_bytes()
        before = hashlib.sha256(original).hexdigest()
        write_json(root / "data/app/corpus.json", json.loads(original))
        result["stage"] = "plus_private_draft"
        store = Store(settings.db_path)
        password = secrets.token_urlsafe(24)
        hashed = PASSWORDS.hash(password)
        store.create_user("live-smoke-admin", hashed, "pro", "admin", bootstrap=True)
        store.create_user("live-smoke-plus", hashed, "plus")
        app = create_app(settings, store, drafter=DraftingService(settings, provider))
        if args.trace:
            app.state.worker.service_factory = traced_factory(app.state.worker.service_factory, result["trace"])
        print('Testing Plus-only retrieval and private drafting with temporary accounts.', flush=True)
        with TestClient(app) as client:
            def auth(name):
                response = client.post("/auth/token", json={"username": name, "password": password})
                response.raise_for_status()
                return {"Authorization": "Bearer " + response.json()["access_token"]}

            admin, user = auth("live-smoke-admin"), auth("live-smoke-plus")
            submitted = client.post("/queries", headers=user, json={
                "question": "Explain the conceptual distinction between composite supply and mixed supply using only the loaded book. Do not determine a transaction's rate or liability."})
            submitted.raise_for_status()
            query_id = submitted.json()["id"]
            result["checks"]["question_only_submission_accepted"] = submitted.status_code == 202
            started = time.monotonic()
            app.state.worker.run_once()
            result["pipeline_seconds"] = round(time.monotonic() - started, 3)
            public = client.get("/queries/" + query_id, headers=user).json()
            private = client.get("/admin/queries/" + query_id, headers=admin).json()
            if args.trace:
                result["trace"]["submission_response"] = submitted.json()
                result["trace"]["public_result"] = public
                result["trace"]["private_result"] = private
            packet = private["packet"] or {}
            evidence = packet.get("citations", [])
            result["checks"].update({
                "retrieved_real_evidence": bool(evidence) and packet.get("retriever") == mode,
                "plus_excludes_firm_evidence": bool(evidence) and all(c["source_type"] != "firm_book" for c in evidence),
                "live_structured_result_saved": bool(packet.get("generated_answer")),
                "public_result_respects_delivery_policy": (public["status"] == "approved"
                    and public["approval_kind"] == "automatic" and bool(public["answer"])
                    if packet.get("delivery", {}).get("action") == "automatic" else
                    public["status"] == "pending_review" and public["answer"] is None and public["citations"] == [])
                    and "packet" not in public and "draft_text" not in public,
                "review_endpoint_admin_only": client.get("/admin/queries/" + query_id, headers=user).status_code == 403,
                "no_current_law_claim": packet.get("current_law_verified") is False,
                "no_invented_date_or_topic": public["as_of"] is None and public["topic_ids"] == [],
                "real_corpus_unchanged": hashlib.sha256(corpus_file.read_bytes()).hexdigest() == before,
            })
            result["pipeline"] = {"generation": packet.get("generation"), "evidence_count": len(evidence),
                "source_types": sorted({c["source_type"] for c in evidence}), "context_tokens": packet.get("context_tokens"),
                "answer_status": packet.get("generated_answer", {}).get("status"), "draft_created": bool(private["draft_text"]),
                "usage": packet.get("generation_details", {}).get("usage", {}),
                "review_reasons": packet.get("review_reasons", []),
                "delivery": packet.get("delivery"), "quality_check": packet.get("quality_check"),
                "unapproved_draft_for_local_review": private["draft_text"]}
        result["status"] = "passed" if all(result["checks"].values()) else "failed"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retriever", choices=["bm25", "pinecone"])
    parser.add_argument("--allow-public-corpus", action="store_true",
                        help="Explicit permission to send retrieved ICAI/notification excerpts to Google; never firm content.")
    parser.add_argument("--trace", action="store_true",
                        help="Save exact inputs, answer text and intermediate outputs in the ignored local report; never headers/tokens.")
    args = parser.parse_args()
    try:
        result = run(args)
    except Exception as error:
        result = {"status": "blocked", "reason": "smoke_harness_error", "error_type": type(error).__name__}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination = ROOT / "data/app/generation" / ("live_smoke_" + stamp + ".json")
    write_json(destination, result)
    summary = {k: v for k, v in result.items() if k not in {"pipeline", "trace"}}
    if "pipeline" in result:
        summary["pipeline"] = {k: v for k, v in result["pipeline"].items() if k != "unapproved_draft_for_local_review"}
    print(json.dumps(summary, indent=2))
    print("Report:", destination.relative_to(ROOT).as_posix())
    raise SystemExit(0 if result["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
