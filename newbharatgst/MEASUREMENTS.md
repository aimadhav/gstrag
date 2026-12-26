# Rebuild measurements

## Real corpus initialization

The integrated `RetrievalService` with `hybrid_local` loaded the actual 2,807-vector corpus in 11,802.7 ms in the smoke run. It reported `snapshot_current=True` and used `LocalVectorStore`. This was a cold construction, not a user query. Startup readiness moves this cost before accepting requests when preload is enabled. Each worker slot owns its retrieval service, so memory and startup cost increase with slot count.

## Exact local retrieval

See [the paired adapter benchmark](LOCAL_VECTORS.md). Twenty distinct saved query vectors, three repetitions and top-40 per authorized namespace yielded Plus p50/p95 6.291/10.033 ms and Pro 13.051/23.901 ms after result-copy optimization. The selected records and scores matched the earlier implementation exactly. This includes detached result records and validation behavior. Bare matrix multiplication measurements are lower and must not be presented as full adapter latency.

The target below 10 ms p95 is not achieved for the full Pro adapter. Full RAG includes embedding, reranking, notification selection, draft generation, semantic verification and delivery. No five-second verified-answer claim is supported by these retrieval measurements.

## Validation boundaries

New integration tests exercise real API factory selection, isolated Plus/Pro request queues, private draft suppression, SSE public serialization, admission limits, provider circuit behavior, model-budget expiry, process ownership, and snapshot access-time stability. Synthetic provider tests prove control flow and boundaries, not GST answer correctness.

The first full backend discovery ran 581 tests and reported 7 failures and 63 errors. The timeout compatibility assertion and snapshot access-time bug were corrected. The ingestion investigation found Windows atomic-write path length and upload-worker startup/idle-lock defects and added regression coverage. Final discovery passed all **613 tests** in **276.688 seconds**. The frontend suite passed all **120 tests**. These results establish regression success, not a full latency or answer-accuracy claim.

## Remaining measurement gates

Live generation and verifier latency, browser paint time, hosting proxy SSE behavior, event fanout under load, security-classifier failure parity and independently labeled answer-quality regression remain required. The model budget controls admission and sets remaining connect/read timeouts; synchronous transport does not provide hard wall-clock cancellation. Circuit breakers are local to provider clients, while provider concurrency gates are shared within one process.

## Live isolated API smoke

`newbharatgst/live_smoke.py` ran through actual login, HTTP submit, pool worker and result GET using temporary accounts and a temporary SQLite database. It used the actual local corpus and configured remote providers. It did not publish or modify the Pinecone index. Raw metric output is local in `tmp/rebuild-live-smoke.json`.

Plus returned `approved` with `validated_private_draft`, no review reasons and ICAI evidence. Worker time was 18.641 seconds. Retrieval was 7.797 seconds, including rerank 6.922 seconds. Generation was 7.157 seconds and verification 1.562 seconds. Local vector adapter was 0.390 seconds during this heavily loaded end-to-end run. These figures differ from the isolated adapter benchmark because boundaries and machine load differ.

Submit-to-result time was 61.224 seconds. Of that, 42.443 seconds occurred before the worker query span, including first-slot guard warmup and retrieval preload in manual `run_once`. This is not a normal already-ready production request, nor a browser render metric. Lifespan preload/readiness is intended to pay setup before accepting requests. The measurement proves cold readiness is substantial and must be included in startup capacity planning.

Pro returned `pending_review` in 4.222 seconds with both ICAI and firm evidence retrieved. Generation was blocked by `firm_content_requires_privacy_opt_in` from the existing provider export configuration. It did not perform Pro draft generation. This verifies that configuration gate, not a successful Pro answer. No privacy flag was enabled to force a passing result.

The full live result does not meet the five-second target. Backend/API regression success is independent of that target. The next latency experiments need repeated ready-state questions and a measured evaluation of reranker/provider settings before reducing verification work or changing model prompts.

## Synthetic queue burst

A 20-job isolated SQLite queue burst used a synthetic 100 ms I/O wait inside retrieval and no model calls. It exercised the real WorkerPool and claim/finish path. One slot finished in 4.389 seconds with peak active retrieval 1. Two slots finished in 1.959 seconds with peak 2. Four slots finished in 1.227 seconds with observed peak 3. All 20 jobs completed in every run. This demonstrates bounded overlapping I/O and improved burst drain time on this machine. It is not a prediction of provider throughput, rate-limit capacity or live answer latency. The saved metrics are `tmp/rebuild-queue-load.json`.
