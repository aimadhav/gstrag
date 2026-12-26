# Guardrail and retrieval trace

## Input guardrail

The path is `Worker._run_job` → `NemoGuard.check('input', ...)` → `RailsConfig.from_path` / `LLMRails` → registered `gst_mask_identifiers` and `gst_input_allowed` actions. The implementation is in `src/gst_rag/service.py:288–315` and `src/gst_rag/guardrails.py:192–264`.

When Lightning is the configured primary, `gst_input_allowed` calls `_lightning_allowed`, which calls `_lightning_verdict`, which calls `_nvidia_request`. That request is synchronous `requests.post`, with `stream=false`, temperature 0 and `max_tokens=64`, using `NVIDIA_POLICY_ENDPOINT`. It sends the PII-masked string, the GST input policy, and a strict ALLOW/BLOCK instruction. HTTP timeout is `(2, 3)` seconds. The application accepts only a complete exact `ALLOW` or `BLOCK` output. Otherwise it applies local `input_allowed` as the fallback decision. The exact effective model identifier and endpoint value are configured constants and should be rechecked against the current source/config before a run.

The source-defined guard prompt is visible in `guardrails.py` (`GST_INPUT_POLICY`) and the NeMo flow is visible in `src/gst_rag/rails/policy.co`. NeMo adds runtime/Colang orchestration around the action. The app does not expose a provider-rendered internal prompt or token usage for the NeMo framework path. No such hidden prompt should be claimed as captured.

### Measured sample

In `outputs/request_timing_sample.jsonl`:

| Span | Duration |
|---|---:|
| `guard.input` inclusive | 4,338.37 ms |
| `nemo.input` inclusive | 4,337.83 ms |
| `nemo.lightning_input` inclusive | 618.16 ms |
| `http.nvidia.guard` | 613.55 ms |
| `nemo.input` minus nested Lightning span | 3,719.67 ms |

That difference is an inclusive/exclusive arithmetic estimate for this nesting. It combines all uninstrumented NeMo and local orchestration. `guardrails.py:223–242` does not time imports, config parsing, LLMRails construction, action registration, async run scheduling or `check_async` separately. There is no evidence identifying which of those dominates. The warmup in `Worker.start` may load Rails before a queued query, but the trace does not prove warm/cold status for every captured run.

## Retrieval initialization

`RetrievalService.__init__` at `src/gst_rag/service.py:61–82` constructs the `Corpus`, loads the budget tokenizer, creates the listwise reranker client, builds plan-specific BM25 indexes when hybrid retrieval is enabled, creates the Jina embedding adapter, and connects to Pinecone. The constructor is wrapped by `retrieval.initialize` in `service.py:318–320`.

The local work is specific. `Corpus.__init__` reads `data/app/corpus.json`, hashes the raw bytes, parses JSON, stores records and notification links, builds a document-source lookup and checks source-type / plan consistency (`service.py:29–43`). `load_budget_tokenizer` loads the tokenizer used by the evidence budget. BM25 is built twice, with plan-specific book records. `_AppJina` loads its legacy JSON seed cache, creates/opens the local SQLite embedding cache and consults it when query vectors are requested (`vector_store.py:42–83`). The query embedding request is made only for cache misses. The Jina reranker constructor creates its HTTP session and in-memory LRU; it does not call Jina until `rerank` (`rerank.py:22–28`). Pinecone connection performs an index describe and validates dimension, metric, ownership tag, readiness and host before data-plane searches (`vector_store.py:203–228`).

The logged work has one child, `pinecone.connect`, which wraps `PineconeStore.connect` and its describe request (`vector_store.py:203–228`). The remainder is not separated into corpus file read, JSON parsing, hashing, lookup maps, tokenizer load, BM25 build, client construction or Python imports. One sample measured 6,258.20 ms total and 1,691.69 ms for describe/connect. The unexplained remainder is 4,566.51 ms. Another sample measured 6,339.62 ms total and 1,244.81 ms connect, leaving 5,094.81 ms unaccounted inside construction. These are cold-path observations from separate runs, not a stable warm average.

On later jobs in the same worker, `is_current()` hashes the active corpus file. If unchanged, the service/index objects are reused. The current code does not emit a distinct `retrieval.is_current` span, so hash/read duration is included in worker time outside the explicit initialize span.

## Query construction and permissions

`route_question(question, history)` runs after the queue is claimed. Standalone and topic-switch questions use the current question for retrieval. Short/context-dependent follow-ups can resolve an antecedent using bounded parent-linked history. Ambiguous references return a clarification before retrieval. The history is kept separate from retrieval evidence and is passed as context to the drafter. See `src/gst_rag/conversation.py` and `service.py:318–328`.

`RetrievalService.retrieve(question, topics, as_of, plan)` redacts supported sensitive identifiers, then selects permitted records based on the server plan. The app uses BM25 for permitted book passages, Jina query embeddings, Pinecone dense retrieval, reciprocal-rank fusion, a distinct notification applicability check, Jina reranking on book candidates and evidence packing. In the Pinecone-backed hybrid path, namespace requests use `namespaces_for(plan)`. Plus permits ICAI and notifications. Pro permits those and firm books. Notifications remain in their independently checked lane.

## Search stages and recorded timings

The concrete code path is `RetrievalService.retrieve` in `service.py:102–255`, `keyword_candidates` and `reciprocal_rank_fusion` in `hybrid.py`, `JinaClient.encode` in `vector_store.py`, `PineconeStore.search` in `vector_store.py:252–283`, `JinaReranker.rerank` in `rerank.py`, notification checks in `notifications.py`, and `notification_context` / packing helpers in `token_budget.py` and `notifications.py`.

| Stage | Sample trace | Other recorded trace | What is actually measured |
|---|---:|---:|---|
| BM25 | 3.04 ms | 48.98 ms | Local call duration, no per-tokenization/index/hydration spans |
| Jina query embedding | 607.68 ms | 190.19 ms | HTTP wrapped as one span plus local encode/cache behavior; exact network phases unavailable |
| Pinecone ICAI namespace | 6,700.34 ms | 1,855.19 ms | One namespace wrapper around one HTTP query in these samples |
| Pinecone notifications namespace | 525.00 ms | 644.55 ms | One namespace wrapper around one HTTP query in these samples |
| Pinecone query pair | 7,229.75 ms | 2,502.54 ms | Outer search span; namespace calls are its children and run sequentially in the current method |
| RRF | 0.69 ms | 0.41 ms | Local fusion call |
| Jina rerank | 1,205.87 ms | Not present in retry trace | Outer rerank wrapper; HTTP child in sample was 1,178.20 ms |
| Evidence packing | 47.43 ms | 31.16 ms | Whole pack span, not tokenization/dedupe sub-operations |
| Retrieval total | 9,105.15 ms | 4,316.84 ms | Inclusive of retrieval child spans |

These timings vary substantially. A single 6.70-second call cannot establish a consistent Pinecone problem. In the same 40-second sample, dense search was serial and the slow ICAI request dominated. The retry diagnostic’s ICAI request was 1.85 seconds. Client-visible HTTP duration alone cannot say whether the cause was DNS, connection establishment, server queue, index work, result transfer or client parsing.

## Candidate and evidence visibility

With `capture_stage_io` enabled, Langfuse stage details can include query text and masked passage previews, candidate IDs/scores, reranker input/output, and evidence metadata. The ordinary JSON timing log records no candidate IDs or passage text. Reranker and pack events appear in timing logs only as durations and safe metadata. Therefore the checked timing files cannot show the exact evidence sent to Gemini/GLM. The retrieval code and any separately persisted private query packet are the source for an evidence-level replay. Avoid publishing those private excerpts in a public audit artifact.

