# Bharat GST workflow and latency

## Frontend test results

Ten Pro questions from the completed frontend test, matched to SQLite worker records. Most were conversational follow-ups. Browser timings were incomplete due to automation timeouts and polling. These values measure backend submission to stored result, excluding browser rendering and polling. A subsequent spinner test was interrupted after submitting its first question.

Question | Status | Total s | Init s | Embedding s | Vector search s | Rerank s | Generation s | Quality s
---|---|---:|---:|---:|---:|---:|---:|---:
What is composite supply? | approved | 31.12 | 9.12 | 1.47 | 11.75 | 1.33 | 2.77 | 4.22
How is mixed supply taxed? | approved | 9.01 | 0 | 0.8 | 1.05 | 0.8 | 3.17 | 1.33
Can a composition dealer buy goods interstate? | pending_review | 10.14 | 0 | 3.34 | 3.69 | 0.89 | 0.97 | —
When is GST payable on an advance for services? | pending_review | 5.83 | 0 | 0.69 | 1.19 | 1.14 | — | —
What is transaction value under GST? | pending_review | 11.56 | 0 | 1.38 | 4.53 | 1.12 | 2.31 | —
When is reverse charge applicable? | pending_review | 13.4 | 0 | 1.66 | 3.66 | 1.27 | 4.39 | —
How does GST TDS work? | pending_review | 6.21 | 0 | 0.98 | 1.34 | 1.0 | — | —
When can an exporter claim an ITC refund? | pending_review | 15.36 | 0 | 0.8 | 1.23 | 1.05 | 4.89 | 5.01
What is GSTR-1 used for? | pending_review | 5.49 | 0 | 0.83 | 1.19 | 1.14 | 1.05 | —
What happens during a GST audit? | pending_review | 10.79 | 0 | 1.72 | 4.69 | 0.95 | 2.14 | —

## Function sequence

1. React Composer.submit in frontend/src/App.tsx calls client.submit in api.ts, which POSTs /queries. The backend creates a queued SQLite record.
2. Worker.run_once claims the record and invokes Worker._run_job in service.py. guard.check checks input. Blocked or unavailable input takes the safe refusal or review path. Local small talk can finish immediately.
3. _run_job initializes RetrievalService if needed, reads store.conversation_context, and calls RetrievalService.retrieve with the server-side plan. Earlier questions supply topic context.
4. retrieve runs in-memory BM25, Jina embedding via vector_store.py, Pinecone search, reciprocal rank fusion and JinaReranker.rerank in rerank.py. It selects permitted evidence and checks notifications. Retrieval time includes these component timings.
5. _run_job calls DraftingService.draft in generation.py. It calls GeminiClient.generate and _complete, which sends a blocking HTTP request to Gemini. validate_answer checks quote and citation structure. The quality verification call uses the provider again when required.
6. quality.py risk_reasons and checked_verdict determine whether supported answers can be automatic. Missing user facts can trigger clarification. Unresolved conflicts, invalid evidence or failed checks can require review. _run_job also checks output guardrails.
7. Store.finish revalidates the delivery decision and saves approved, clarification, refused or pending_review. The public API returns permitted fields only.
8. React polls query history every two seconds while queued or processing, five seconds during review and fifteen seconds otherwise. The new animated indicator appears during queued and processing states.

## Latency interpretation

The first backend request included 9.12 seconds of initialization. Warm requests in this sample often took 5–15 seconds. Vector search and remote model calls dominate. Quality checks ran only on some requests. Missing timing fields indicate unrecorded or skipped stages. Output guardrail and browser polling costs are not separately measured.

## Five-second target

The target remains unverified. Prewarm retrieval, reuse connections, measure guardrails and verification separately, and deliver status events over SSE to remove polling delay. Benchmark warm p95 and complete answer latency separately. Preserve source validation and plan permissions.