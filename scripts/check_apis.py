"""Bharat GST synthetic API smoke checks. Never print keys, raw responses or user data."""
import argparse
import math
import os
import time
from urllib.parse import urlsplit

import requests
from gst_rag.auth import Settings
from gst_rag.guardrails import NemoGuard, LIGHTNING_MODEL, NVIDIA_POLICY_ENDPOINT
from gst_rag.notification_feed import OfficialClient, SOURCES, parse_listing
from gst_rag.service import Corpus
from gst_rag.vector_store import DIMENSION, Jina, PineconeStore, Snapshot, NAMESPACES

QUESTION = "What is GST?"
class Failure(Exception):
    pass


def require(ok, message="unexpected response"):
    if not ok:
        raise Failure(message)


def request(url, body=None, **kw):
    response = requests.request("GET" if body is None else "POST", url, json=body,
                                allow_redirects=False, timeout=(5, 30), **kw)
    if response.status_code == 400 and "generativelanguage.googleapis.com" in url:
        error=response.json().get("error",{})
        msg=error.get("message","").lower()
        reason=next((x for x in ("api key expired","api key not valid","api key","thinking","responseformat","schema","mime","token","invalid json","model") if x in msg),"invalid request")
        raise Failure("HTTP 400 ("+reason+")")
    require(response.status_code == 200, f"HTTP {response.status_code}")
    return response.json()


def bearer(key):
    return {"Authorization": "Bearer " + key}


def embedding():
    r = request("https://api.jina.ai/v1/embeddings",
                dict(model=Jina.model, input=[QUESTION], task="retrieval.query",
                     normalized=True, embedding_type="float", truncate=False),
                headers=bearer(os.environ["JINA_API_KEY"]))
    v = r["data"][0]["embedding"]
    require(len(v) == DIMENSION and all(math.isfinite(x) for x in v) and any(v))
    return f"{len(v)} dimensions"


def rerank(s):
    r = request("https://api.jina.ai/v1/rerank",
                dict(model=s.reranker_model, query=QUESTION, top_n=1, return_documents=False,
                     documents=["GST stands for Goods and Services Tax.", "A city park."]),
                headers=bearer(os.environ["JINA_API_KEY"]))
    require(r["results"][0]["index"] == 0 and math.isfinite(r["results"][0]["relevance_score"]))
    return "ranked relevant passage first"


def pinecone(s, full):
    store = PineconeStore(Snapshot(Corpus(s.root).bundle), s.pinecone_index)
    try:
        store.connect()
        if full:
            return str(store.verify_records())
        hits = store.search([1.0] + [0.0] * (DIMENSION - 1), "pro", top_k=1)
        require({x["source_type"] for x, _ in hits} == set(NAMESPACES), "missing namespace hit")
        return "3 namespace samples matched local metadata"
    except RuntimeError as e:
        if str(e).startswith("Pinecone HTTP "):
            raise Failure("HTTP " + str(int(str(e).split()[2].rstrip(";")))) from None
        raise
    finally:
        store.session.close()


def gemini(s):
    cfg = {"maxOutputTokens": 256, "responseFormat": {"text": {"mimeType": "APPLICATION_JSON",
           "schema": {"type": "object", "properties": {"ok": {"type":"boolean"}}, "required":["ok"]}}}}
    if s.gemini_model.startswith("gemini-3"):
        cfg["thinkingConfig"] = {"thinkingLevel":"LOW"}
    r = request("https://generativelanguage.googleapis.com/v1beta/models/" + s.gemini_model + ":generateContent",
                {"contents":[{"parts":[{"text":"Return JSON with ok set to true."}]}],"generationConfig":cfg},
                headers={"x-goog-api-key":s.gemini_key})
    import json
    require(json.loads(r["candidates"][0]["content"]["parts"][-1]["text"])["ok"] is True)
    return "structured generation"


def nvidia(s):
    r = request(NVIDIA_POLICY_ENDPOINT, dict(model=LIGHTNING_MODEL, temperature=0, max_tokens=64,
                stream=False, chat_template_kwargs={"enable_thinking":False},
                messages=[{"role":"user","content":"Reply with exactly OK"}]), headers=bearer(s.nvidia_api_key))
    require(r["choices"][0]["message"]["content"].strip().upper()=="OK")
    return "judge model responded"


def guard(s, shadow):
    g = NemoGuard(True, nvidia_key=s.nvidia_api_key, nvidia_model=s.nemo_nvidia_model)
    v = g._nvidia_verdict(QUESTION) if shadow else g._lightning_verdict(QUESTION)
    require(v["status"] == "clear", "HTTP "+str(v["http_status"]) if "http_status" in v else v.get("reason","blocked"))
    return "allowed synthetic GST question"


def langfuse():
    base = os.environ["LANGFUSE_BASE_URL"].rstrip("/")
    u = urlsplit(base)
    require(u.scheme=="https" or (u.scheme=="http" and u.hostname in {"localhost","127.0.0.1"}), "unsafe base URL")
    r = request(base+"/api/public/projects", auth=(os.environ["LANGFUSE_PUBLIC_KEY"],os.environ["LANGFUSE_SECRET_KEY"]))
    require(isinstance(r.get("data"),list) and r["data"])
    return "project access"


def feed(name):
    c = OfficialClient()
    try:
        url, series = SOURCES[name]
        body, final = c.get(url,"html")
        rows, _ = parse_listing(body.decode("utf-8-sig"),final,series)
        require(rows,"empty listing")
        return f"{len(rows)} listing rows"
    finally:
        c.close()


def backend():
    r = request("http://127.0.0.1:8000/health")
    require(r["status"]=="ok" and "retriever" in r)
    return "local backend"


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline",action="store_true")
    ap.add_argument("--full-pinecone",action="store_true")
    args=ap.parse_args()
    s=Settings.local()
    failed=0
    limited=set()
    def check(name, fn, keys=(), enabled=True, group=None):
        nonlocal failed
        start=time.monotonic()
        if not enabled:
            print(f"SKIP {name}: disabled")
            return
        group=group or name
        if group in limited:
            print(f"SKIP {name}: provider rate limited")
            return
        missing=[key for key in keys if not os.getenv(key,"").strip()]
        try:
            require(not missing, "missing "+", ".join(missing))
            if args.offline:
                print(f"CONFIG {name}: no request made")
                return
            msg=fn()
        except Exception as exc:
            failed+=1
            msg=str(exc) if isinstance(exc,Failure) else type(exc).__name__
            if msg=="HTTP 429":
                limited.add(group)
            print(f"FAIL {name}: {msg} ({time.monotonic()-start:.1f}s)")
        else:
            print(f"PASS {name}: {msg} ({time.monotonic()-start:.1f}s)")
    check("FastAPI",backend)
    check("Jina embeddings",embedding,["JINA_API_KEY"],group="jina")
    check("Jina reranking",lambda:rerank(s),["JINA_API_KEY"],s.reranker=="jina","jina")
    check("Pinecone",lambda:pinecone(s,args.full_pinecone),["PINECONE_API_KEY"])
    check("Gemini",lambda:gemini(s),["GEMINI_API_KEY"],s.generation=="gemini")
    check("NVIDIA judge",lambda:nvidia(s),["NVIDIA_API_KEY"],group="nvidia")
    check("NeMo Lightning API",lambda:guard(s,False),["NVIDIA_API_KEY"],s.nemo_enabled and s.nemo_lightning_primary,"nvidia")
    check("NeMo shadow API",lambda:guard(s,True),["NVIDIA_API_KEY"],s.nemo_enabled and s.nemo_nvidia_shadow,"nvidia")
    check("Langfuse",langfuse,["LANGFUSE_PUBLIC_KEY","LANGFUSE_SECRET_KEY","LANGFUSE_BASE_URL"],s.langfuse_enabled)
    for name in SOURCES:
        check("GST Council "+name,lambda:feed(name))
    print(f"{failed} failed. Disabled services are skipped.")
    return int(bool(failed))


if __name__=="__main__":
    raise SystemExit(main())
