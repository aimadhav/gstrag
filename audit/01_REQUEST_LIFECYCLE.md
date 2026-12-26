# Request lifecycle and function map

Line numbers refer to the current checkout and can shift when code changes.

## Process startup before a user request

`create_app` in `src/gst_rag/api.py:66–105` configures structured timing, calls `Settings.local()` when no settings object is injected, constructs the SQLite `Store`, `DraftingService`, telemetry object, worker and guard objects, upload/publication objects and notification sync worker, then computes a dummy Argon2 hash used to avoid a fast path for unknown users. This is process initialization, outside `api.request` and `worker.query` spans. The FastAPI lifespan at `api.py:86–99` starts configured background workers. `Worker.start` performs an input-rail warmup with primary and shadow network checks disabled before polling. There is no startup span that separately times Settings loading, schema creation, object construction, Argon2, rail warmup, or upload/sync worker setup.

## Browser to queue

| Order | Function and source | Work and I/O | Execution |
|---|---|---|---|
| 1 | `ChatComposer.submit` / submit handler in `frontend/src/App.tsx` around lines 119–123 | Reads the typed question, includes `parent_query_id` for a follow-up, calls the API client. Browser CPU only before fetch. | UI event, synchronous setup followed by an awaited network request. |
| 2 | `ApiClient.submit` and `ApiClient.request` in `frontend/src/api.ts` around lines 68–93 and 135 | Serializes JSON, adds in-memory bearer token, `fetch`es `/queries`, records browser-side fetch duration/status/request and query IDs. Does not log body or credentials. | One HTTP POST. The timer ends when `fetch` yields a `Response`, before `response.json()` completes and well before the caller renders the answer. |
| 3 | FastAPI `request_timing` middleware in `src/gst_rag/api.py:107–120` | Creates an API trace ID, times `call_next`, adds `X-Request-ID` and `X-Query-ID`. | Async HTTP middleware. This API span ends after the 202 response. |
| 4 | `current_user` dependency in `src/gst_rag/api.py:136–146` and `submit` at `:232–239` | Verifies bearer JWT, resolves current user/plan, validates the `Question` schema, masks sensitive identifiers, inserts a queued job, wakes the worker. | FastAPI request path. SQLite work is synchronous in the route. |
| 5 | `Store.enqueue` in `src/gst_rag/store.py:91–105` | Writes the queue row and its retrieval-time user/plan snapshot and conversation parent. | SQLite transaction. The question is persisted after supported PII masking. |

The web request does not wait for RAG generation. It returns a queued response with HTTP 202. The API trace ID and worker trace ID are currently separate. `request.state.query_id` links the API log to a query ID, but the request middleware's random trace ID is not propagated into the worker thread.

## Worker and decision flow

| Order | Function and source | What it does | Network/CPU/database |
|---|---|---|---|
| 6 | `Worker.start` / loop, `service.py:374–394` | Starts one daemon worker thread, recovers interrupted processing and polls/wakes for jobs. Calls a non-primary warm-up guard check at startup. | Thread and SQLite recovery. Poll wait is 250 ms when idle. |
| 7 | `Worker.run_once`, `service.py:264–286` | Calls `Store.claim`, sanitizes queued data, correlates the job ID, opens `worker.query`, and calls `_run_job`. | SQLite claim, worker-thread CPU. Worker span wraps nested operations. |
| 8 | `Worker._run_job`, `service.py:288–373` | Runs input guardrail first. Refuses or routes unavailable guardrails before retrieval. Returns local greeting/clarification early when applicable. Lazily creates or refreshes retrieval service. Gets bounded conversation context and classifies follow-up locally. Retrieves, invokes drafter, runs output check, computes review reasons, persists result. | Mixed local CPU, SQLite, and provider HTTP calls. Mostly sequential in this worker. |
| 9 | `NemoGuard.check`, `guardrails.py:223–264` | Runs NeMo input/output policy. Input rail masks IDs and calls local policy plus, if configured as primary, NVIDIA Lightning. Output policy checks the answer locally in the recorded mode. | NeMo Python runtime and possible NVIDIA HTTP. A lock serializes guard checks on this object. |
| 10 | `RetrievalService.__init__`, `service.py:61–82` | Loads corpus, tokenizer, BM25 indexes for Plus and Pro, Jina adapter, reranker and Pinecone connection as configured. | File read, CPU/index construction, one Pinecone describe request. Cold only per service creation. |
| 11 | `Store.conversation_context`, `store.py:133–155`, then `route_question`, `conversation.py:20+` | Loads parent-linked context and decides whether the current question is standalone, a topic shift, a follow-up, or clarification. Context is supplied separately to the answer prompt. | SQLite read and local text processing. No required rewrite LLM. |
| 12 | `RetrievalService.retrieve`, `service.py:102–255` | Redacts query, applies server plan permissions, runs lexical and dense search, fuses ranks, checks notification applicability, reranks books, packs evidence and creates citation metadata. | CPU and sequential HTTP operations in this worker. |
| 13 | `GroundedDrafter.draft`, `generation.py:401–...` | Applies risk/eligibility gates, asks the configured primary model for structured answer, validates citations/quotes/schema and may call grounding verifier. Provider fallback occurs for allowed availability/invalid/incomplete failures. | Model HTTP requests, local parsing and validation. Draft and verify are sequential. |
| 14 | Output guard in `_run_job`, then `Store.finish`, `service.py:353–365` and `store.py:182+` | Checks delivered text, converts a failed/unavailable check to review, persists final packet/status. | Local policy and SQLite transaction. |
| 15 | Query polling and rendering in `frontend/src/App.tsx` around lines 288–301 and `api.ts` query methods | Polls query state every 2 seconds while queued/processing, every 5 seconds while review is pending, otherwise every 15 seconds. React updates and renders the released public answer. | Repeated GET requests and browser rendering. |

## Decision points

- Authentication and subscription are server-authoritative. The browser does not choose Pinecone namespaces.
- The worker uses the plan snapshot associated with the queued job. `namespaces_for(plan)` in `vector_store.py` determines eligible vector namespaces, and candidate records are checked against the active local corpus before use.
- Follow-up context is selected by parent linkage and route decision. It is not automatically concatenated to the retrieval query. The selected context can be sent to answer generation to resolve references.
- Notification applicability is a separate retrieval/check lane. Missing date/topic or unresolved effective-date conflict can add review reasons.
- `risk_reasons`, local citation/quote checks and the verifier feed server-side delivery selection. Penalty topics alone are not the entire review policy. Review occurs on the implemented exceptional conditions and policy failures.
- A pending answer draft is kept private. User-facing query serialization exposes queued/processing, approved, clarification, refusal, or pending-review states according to `public_query` in `api.py:43–55`.

## Review policy as implemented

`GroundedDrafter.draft` in `generation.py:413–541` validates permitted evidence and citations, validates the structured answer, computes `risk_reasons`, and invokes the quality verifier only if no non-recheckable risk already routes the answer away from automatic delivery. The verifier is a grounding/answer-quality check, not a legal approval authority. The server, not the model, chooses delivery.

Important fixed reason codes include `claim_support_uncertain`, `documentary_support_incomplete`, `answer_relevance_uncertain`, `critical_context_missing`, `source_conflict`, `firm_opinion`, `citation_support_incomplete`, `supporting_evidence_truncated`, `notification_applicability_requires_review`, `answer_evidence_gap`, `history_used_as_evidence`, `quality_check_unavailable`, `retrieval_unavailable`, and guardrail failure codes. Other codes are produced by exact quote, schema and policy validation in `generation.py` and `quality.py`. The exact per-query set is persisted in the private packet for admin use.

The verifier prompt explicitly says a subject such as penalties or liability is not itself a reason to penalize an answer. A sourced, supported low-risk explanation can pass. Missing documentary support, conflicts, uncertain notification applicability, high-risk compliance action, firm opinion, invalid citations or unavailable verification can route to review or clarification according to the code. The review percentage cannot be computed from source code or the few latency samples in this audit. It requires a defined query cohort and persisted outcome counts.

## Async and timing caveats

The API request span measures enqueue response latency, while `worker.query` measures background work. They are different spans and currently have no shared trace parent. The front end records each API fetch duration, but not time to first useful verified rendered content. For a user-visible latency number, join submit timestamp, enqueue ID, worker completion status, polling response and React render timestamp. None of the existing traces does that end to end.

