# Combined keyword and vector retrieval

Implemented 4 November 2026. Earlier experiment reports and the 1 November interview PDF describe the old snapshot; this document records the new behavior.

## Before and after

Before, the API selected either BM25, local Jina cosine similarity, or Pinecone vector similarity. A useful exact section reference missed by dense search could never reach the reranker.

Now `GST_RETRIEVER=hybrid` runs BM25 and Pinecone for the same masked question and current server-side plan. Their book candidates are deduplicated and combined with reciprocal rank fusion (RRF). The fused pool then enters the existing Jina reranker, notification-aware context packer, Gemini generator and quality/review checks. `hybrid_jina` uses the same fusion with local Jina cosine search.

```text
Masked question + server-side plan
  |-- BM25 over permitted books -> up to 24 positive-overlap hits
  |-- Jina query embedding -> permitted Pinecone namespaces -> top 24 book hits
  -> RRF union -> top 24 unique books -> optional Jina reranker -> top 10
  -> separate mandatory notification/applicability check + 2048-token context
  -> existing Gemini, citation validation, privacy and delivery policy
```

The branches run sequentially within the existing single worker. "Combined" means both participate in the result, not concurrent provider requests. Local BM25 scoring is cheap for this small corpus; no extra embedding or model is needed for it.

## Explain it simply

A question asks about "section 99 specialreference". Keyword search finds the exact phrase. Vector search finds a passage about a related concept but misses the exact reference. Previously only one list survived, depending on the selected retrieval mode. Now both passages can reach the reranker. A synthetic integration test demonstrates exactly this rescue; it does not claim that a real section 99 provision exists or that overall GST accuracy improved.

## Why RRF rather than adding BM25 and cosine scores?

The two scores use different scales. A BM25 score of 8 and a cosine score of 0.8 are not comparable measures of correctness. RRF uses positions instead:

```text
RRF(chunk) = sum over matching branches of 1 / (60 + rank)
rank starts at 1; a missing branch contributes 0.
```

A chunk ranked second in both lists scores `2/62 = 0.032258...`. A chunk ranked first in only one list scores `1/61 = 0.016393...`. This rewards agreement without fitting score normalization. The constant 60 and equal branch weights are conventional starting choices, not measured optimal settings for GST. RRF scores are ranking values, not confidence percentages.

Duplicate IDs within a branch get one vote. Equal scores break by best branch rank and then chunk ID so the output is reproducible. Keyword chunks with zero overlap do not receive arbitrary votes. An empty keyword branch is recorded and the dense ordering remains available.

## Bounds and access controls

- Separate Plus and Pro BM25 indexes are built when a service snapshot is initialized. Plus statistics and candidates contain no firm-book text.
- Hybrid Pinecone queries request 24 matches per permitted namespace. Notifications are removed from the book lane, then the global dense book pool is capped at 24. This gives a maximum 48 distinct book candidates before fusion and 24 after fusion.
- The original Pinecone-only mode retains its 10 matches per namespace. `hybrid_jina` scores local permitted vectors and likewise caps its book branch at 24.
- Both branches use the same active local corpus. Dense candidates must exactly match an allowed canonical local record before fusion/reranking. Unknown plans, disallowed hits and changed text are rejected.
- Future-date and mandatory notification handling remain separate from similarity ranking, so a low notification relevance score cannot silently remove a required update.
- Query masking occurs before both searches. Existing embedding/reranking/Gemini masking remains in place. The private packet includes branch ranks, chunk IDs, RRF scores, candidate counts and keyword/fusion timings; the public query response does not expose this packet.
- A corpus publication changes the snapshot digest. The worker rebuilds the service and its BM25 indexes between jobs, preventing indexes from being reused after source replacement.

## Enable it

In the ignored root `.env`:

```dotenv
GST_RETRIEVER=hybrid
GST_RERANKER=jina
```

Keep `JINA_API_KEY` and `PINECONE_API_KEY` only on the backend. The existing compatible Pinecone index and corpus fingerprint must pass startup verification. No re-embedding is needed merely to turn on RRF. Restart the backend after changing settings. `GST_RETRIEVER=hybrid_jina` needs Jina but no Pinecone key; `bm25` remains available for local keyword-only diagnostics.

For a newly prepared publication, use `--mode hybrid` with the existing operator-only publication index command; activation requires the same verified mode and index name. Hosted vector verification is performed during both indexing and activation. `hybrid_jina` verifies its local embedding artifact. Changing the query mode does not approve a source or publish an answer.

## Failures and tradeoffs

If the dense provider or snapshot verification fails, retrieval fails closed through the existing private exception path. It does not silently call keyword-only output "hybrid". A reranker outage preserves the fused order with the existing fallback audit. No new broad human-review trigger is added.

RRF cannot retrieve an unparsed exception, establish legal truth, or prove freshness of an incomplete notification corpus. Two correlated irrelevant hits can receive a high fusion score. Common words can make lexical matches noisy. The final 24-candidate cap can still exclude a useful singleton; the context budget can exclude a relevant fused chunk. These require evaluation, not a claim that hybrid is always better.

BM25 indexes are in process, one per plan. This is appropriate for the current small corpus. A much larger corpus would justify a persistent keyword index or a database/search engine; do not add that infrastructure solely to demonstrate RRF.

## Validation and an honest next benchmark

`tests/test_hybrid.py` covers the formula, agreement, duplicates, ties, caps, zero-overlap and empty branches; it also exercises actual service fusion, exact-reference rescue into reranking, Plus/Pro isolation, canonical hydration, masked questions, mandatory/future notifications, local dense mode and provider failure behavior. Publication tests cover both hybrid variants, mode matching and missing hosted vectors before activation. These use synthetic provider fixtures and no external accounts.

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p test_hybrid.py -v
.venv/Scripts/python.exe -m unittest discover -s tests -p test_notification_publication.py -q
```

Do not reuse the already-inspected held-out set as a fresh final evaluation. Build a new development set with exact references, paraphrases, exceptions, no-answer cases and both plans. Compare keyword-only, dense-only, RRF and RRF-plus-reranker at equal final candidate/context budgets. Measure evidence recall, rank of first useful evidence, packed-context completeness, answer support, latency and provider usage. Select the next policy on development evidence, then evaluate once on a new reserved final set. No retrieval-quality uplift is claimed from the synthetic rescue test alone.

## Interview answer

"I added a keyword branch because dense embeddings can miss exact statutory references. I merge BM25 and vector candidates using equal-weight reciprocal rank fusion, then rerank the union. I filter access before ranking, preserve notification checks independently, and retain branch-level ranks for diagnosis. I tested a dense-miss rescue and privacy boundaries; I still need a fresh labelled ablation before claiming an accuracy improvement."

Code: `src/gst_rag/hybrid.py`, `service.py`, `auth.py`, and `notification_publication.py`.

## Recorded checks on 4 November

- The full backend suite passed 475 tests before the later snapshot-refresh and Vercel-entrypoint tests were added. The isolated hybrid suite subsequently passed all 15 tests, including lexical index rebuilding after replacement. The new ingress tests passed 2/2. These counts overlap; do not add them as independent coverage.
- Independent read-only review found no concrete retrieval defects; 91 focused retrieval/publication/vector tests passed during that review.
- One live Plus retrieval passed with the configured Jina/Pinecone providers: 15 lexical and 15 dense book candidates, 15 distinct fused candidates, Jina reranking 15 to 8, and 6 packed ICAI citations using 1,975 context tokens. Retrieval took 2.969 seconds (embedding 1.750, hosted search 0.641, reranking 0.547). This is one warm/example request, not p95 or a quality benchmark. No Gemini answer was generated or published by this smoke check.
- The ignored local `.env` now selects `GST_RETRIEVER=hybrid`. Restart a previously running backend to load it. The private smoke summary is `data/app/hybrid_smoke.json`; it contains IDs/counts/ranks, not source excerpts.

Final regression verification on 5 November 2026: **480 backend tests passed in 103.658 seconds; all 103 frontend tests passed; TypeScript and both Vercel/self-hosted frontend builds passed.** The attempted normal local launcher left port 8000 untouched because it belongs to another application. The live hybrid retrieval check above ran directly against the service, not through that unrelated HTTP server.
