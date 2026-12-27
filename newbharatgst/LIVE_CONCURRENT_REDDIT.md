# Live concurrent Reddit-question benchmark

## Main findings

- Two worker slots completed the five-user burst in 38.722 seconds. Four slots completed it in 29.193 seconds. Startup was measured separately at 21.604 and 42.308 seconds.
- Both runs produced two approved answers and three review cases. The Pro advances question produced an approved answer, demonstrating that the explicitly authorized firm export configuration now permits full generation.
- All six GLM HTTP attempts across the two batches timed out before an HTTP response. Two-worker mode had two read timeouts. Four-worker mode had two read and two connection timeouts. Gemini handled the subsequent draft/verification calls. There is no evidence of an authentication rejection from GLM because no HTTP status was returned.
- Four-worker mode reached approximately 11.95 seconds of provider-capacity waiting for one query. Four workers share two GLM and two Gemini transport slots. More workers cannot remove that bounded provider-capacity wait.
- Local vector search was about 15–141 ms per query in the instrumented batches. It was much smaller than model transport/fallback waits. Jina reranking varied from about 0.89 to 6.61 seconds.
- Four-worker mode received one Jina rerank HTTP 429, then succeeded via its configured retry. No Gemini 429 was recorded. No further live batches were launched after this observation.
- Composition went to review for missing facts/documentary support and uncertain relevance. The wrongly marked RCM invoice returned insufficient evidence. The advertising refund answer flagged a source conflict and skipped automatic release. These review outcomes do not count as verified answer successes.
- The fixed run order warms query embeddings for the second batch. Provider transport was variable. The 24.6% lower burst time cannot be attributed solely to changing worker count. No under-five-second verified response was demonstrated.
- The load client made 1,216 result-poll GET requests in the two-worker batch and 885 in the four-worker batch. Its 100 ms polling is deliberately more frequent than the normal UI fallback and does not exercise the SSE client. That extra local request load and instrumentation can affect timings. CPU utilization, peak RAM, browser paint and hosted proxy buffering were not captured.

Five independently signed-in users submit at a barrier through real HTTP to Uvicorn/FastAPI. The normal background pool, real retrieval and configured external providers process the questions. Accounts and query state are temporary. No production user data or Pinecone vectors are changed. Questions are paraphrases of real Reddit posts. Reddit answers are not ground truth.

Measurements include instrumentation overhead. Startup is recorded separately, and requests begin after application readiness. Result detection uses a 100 ms HTTP poll in this load client. This is an API-to-result benchmark, not browser rendering or SSE delivery timing. The first batch can populate query embedding and reranker caches used by the later batch. Five samples per worker configuration are descriptive, insufficient for stable production percentiles.

## Five users, 2 worker slots

Startup took 21.604 seconds. The simultaneous burst drained in 38.722 seconds.

| Question | Plan | HTTP submit ms | Queue seconds | Worker seconds | Submit to result seconds | Outcome |
|---|---|---:|---:|---:|---:|---|
| composition | plus | 90.85 | 23.369 | 9.547 | 33.139 | pending_review |
| advance | pro | 107.20 | 0.095 | 23.204 | 23.471 | approved |
| reverse_charge | plus | 138.14 | 33.013 | 3.984 | 37.150 | pending_review |
| inverted_refund | pro | 184.23 | 32.803 | 5.75 | 38.677 | pending_review |
| capital_refund | plus | 73.87 | 0.129 | 32.625 | 32.897 | approved |

### Major stage comparison in seconds

| Question | Input guard | Retrieval | Draft including fallback | Verification | Output guard | Persistence |
|---|---:|---:|---:|---:|---:|---:|
| composition | 0.816 | 5.438 | 1.765 | 1.453 | 0.039 | 0.070 |
| advance | 1.001 | 2.25 | 18.562 | 1.344 | 0.017 | 0.047 |
| reverse_charge | 0.549 | 2.016 | 1.375 | not called | not called | 0.049 |
| inverted_refund | 0.678 | 1.969 | 2.984 | not called | 0.056 | 0.057 |
| capital_refund | 0.525 | 7.734 | 22.828 | 1.469 | 0.026 | 0.036 |

### Timed operations across the burst

Statistics count actual invocations. For example, a namespace operation or provider call can execute several times per question. Skipped verification is absent, rather than counted as a zero-duration success. Percentiles are small-sample estimates.

| Operation | Calls | Mean ms | p50 ms | p95 ms | Min ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|
| answer.checked_verdict | 3 | 0.41 | 0.32 | 0.64 | 0.23 | 0.67 |
| answer.claims_for_check | 3 | 0.34 | 0.31 | 0.48 | 0.21 | 0.50 |
| answer.render_answer | 6 | 0.24 | 0.24 | 0.35 | 0.14 | 0.35 |
| answer.risk_reasons | 7 | 0.81 | 0.78 | 1.70 | 0.24 | 1.87 |
| answer.validate_answer | 7 | 1.26 | 1.51 | 2.07 | 0.27 | 2.11 |
| bm25.search | 5 | 29.50 | 19.23 | 61.12 | 15.63 | 69.71 |
| bm25.tokenize_score | 5 | 24.71 | 14.25 | 52.67 | 13.65 | 60.60 |
| db.conversation_context | 5 | 5.27 | 6.05 | 8.53 | 1.19 | 9.08 |
| db.finish | 5 | 51.24 | 48.73 | 66.00 | 35.58 | 68.44 |
| db.job_current | 5 | 21.64 | 14.80 | 39.26 | 7.05 | 39.37 |
| embedding.cache_and_encode | 5 | 1536.93 | 893.93 | 3658.36 | 701.61 | 4328.58 |
| embedding.remote_and_decode | 5 | 1492.24 | 880.00 | 3600.38 | 668.99 | 4265.74 |
| gemini.draft | 5 | 3308.47 | 2969.72 | 6315.54 | 1374.60 | 7046.03 |
| gemini.grounding | 3 | 1418.82 | 1456.99 | 1459.56 | 1339.63 | 1459.85 |
| generation_and_verification | 5 | 10365.41 | 3226.98 | 23426.62 | 1385.36 | 24302.62 |
| gst.delivery | 5 | 0.14 | 0.13 | 0.20 | 0.08 | 0.21 |
| guard.input | 5 | 713.83 | 678.07 | 964.30 | 524.68 | 1001.35 |
| guard.internal._lightning_verdict | 5 | 654.75 | 651.29 | 814.35 | 502.60 | 820.46 |
| guard.internal._load | 9 | 0.15 | 0.16 | 0.19 | 0.08 | 0.20 |
| guard.internal._nvidia_request | 5 | 651.63 | 649.98 | 813.53 | 497.08 | 819.58 |
| guard.output | 4 | 34.56 | 32.59 | 53.83 | 16.67 | 56.39 |
| http.gemini.generate | 8 | 2585.29 | 1600.16 | 5755.07 | 1333.03 | 7032.90 |
| http.glm.chat | 2 | 15467.72 | 15467.72 | 15742.86 | 15162.01 | 15773.43 |
| http.jina.embed | 5 | 1486.22 | 877.06 | 3594.89 | 662.40 | 4259.79 |
| http.jina.rerank | 5 | 2125.72 | 1063.48 | 5478.73 | 842.14 | 6561.78 |
| http.nvidia.guard | 5 | 647.60 | 645.93 | 808.26 | 492.80 | 813.95 |
| indierouter.draft | 2 | 15481.05 | 15481.05 | 15754.96 | 15176.71 | 15785.39 |
| jina.embed | 5 | 1537.62 | 894.28 | 3658.90 | 702.74 | 4329.11 |
| jina.rerank | 5 | 2166.46 | 1143.02 | 5515.59 | 886.34 | 6603.10 |
| local.search | 5 | 28.49 | 22.45 | 55.92 | 9.00 | 63.11 |
| model.GeminiClient.construct_send_parse | 8 | 2595.00 | 1606.94 | 5764.30 | 1337.67 | 7042.65 |
| model.IndieRouterClient.construct_send_parse | 2 | 15474.02 | 15474.02 | 15750.83 | 15166.46 | 15781.59 |
| nemo.input | 5 | 712.63 | 676.77 | 963.63 | 524.15 | 1000.74 |
| nemo.lightning_input | 5 | 655.33 | 651.94 | 815.26 | 502.96 | 821.53 |
| nemo.output | 4 | 32.77 | 29.50 | 52.38 | 16.39 | 55.70 |
| provider.capacity_wait | 10 | 0.31 | 0.29 | 0.53 | 0.08 | 0.57 |
| response.json_decode | 23 | 0.82 | 0.25 | 0.82 | 0.10 | 11.66 |
| retrieval.fusion | 5 | 0.80 | 0.99 | 1.06 | 0.31 | 1.07 |
| retrieval.internal.focused_books | 5 | 70.23 | 78.47 | 98.06 | 32.63 | 100.61 |
| retrieval.internal.notification_context | 5 | 7.44 | 8.01 | 9.14 | 4.07 | 9.21 |
| retrieval.internal.route_question | 5 | 0.78 | 0.29 | 1.70 | 0.19 | 1.78 |
| retrieval.internal.update_context | 5 | 21.75 | 22.11 | 33.04 | 8.32 | 34.29 |
| retrieval.pack_evidence | 5 | 102.00 | 116.23 | 130.55 | 53.65 | 133.48 |
| retrieval.total | 5 | 3884.74 | 2241.38 | 7272.36 | 1978.90 | 7727.29 |
| store.finish | 5 | 51.91 | 49.23 | 67.11 | 36.26 | 69.65 |
| vector.cosine_scores | 12 | 4.14 | 0.90 | 15.47 | 0.22 | 26.03 |
| vector.hydrate | 12 | 1.48 | 1.11 | 4.11 | 0.35 | 5.70 |
| vector.merge_sort | 5 | 1.10 | 0.66 | 3.12 | 0.14 | 3.70 |
| vector.namespace.firm_books | 2 | 10.03 | 10.03 | 10.37 | 9.65 | 10.41 |
| vector.namespace.icai_books | 5 | 11.60 | 9.00 | 26.02 | 2.51 | 29.02 |
| vector.namespace.notifications | 5 | 6.78 | 6.63 | 9.76 | 3.71 | 9.97 |
| vector.normalize_query | 5 | 0.68 | 0.35 | 1.72 | 0.26 | 2.04 |
| vector.normalize_score_sort_hydrate | 5 | 28.02 | 22.21 | 55.34 | 8.49 | 62.53 |
| vector.sort_select | 12 | 1.68 | 0.79 | 4.83 | 0.27 | 5.32 |
| worker.query | 5 | 15076.66 | 9622.87 | 30783.21 | 4033.93 | 32665.86 |

### composition — plus

[Original post](https://www.reddit.com/r/IndiaTax/comments/1naw3oi/)

My sweets and namkeen shop has annual turnover around Rs 35 lakh and is registered under composition. I pay GST on materials without input credit and mostly sell to walk-in customers. Can I cancel registration, or should I stay registered?

Outcome `pending_review`, generation `validated_private_draft`, semantic check `failed`. Source categories icai_book. Query ID `50b14a97-53cb-4d37-877b-991a558c48f0`.

Review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `uncertain`, `documentary_support_incomplete`, `answer_relevance_uncertain`, `critical_context_missing`, `explicit_admin_approval_required`, `generation_validated_private_draft`.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| worker.query | root | 9622.87 | 4.41 |  |
| guard.internal._load | nemo.input | 0.14 | 0.14 |  |
| nemo.input | guard.input | 815.17 | 24.83 |  |
| guard.input | worker.query | 816.11 | 0.94 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 785.52 | 785.52 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 789.31 | 3.55 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 789.90 | 0.59 |  |
| nemo.lightning_input | nemo.input | 790.20 | 0.30 |  |
| response.json_decode | guard.internal._nvidia_request | 0.24 | 0.24 |  |
| db.conversation_context | worker.query | 6.31 | 6.31 |  |
| retrieval.internal.route_question | worker.query | 0.29 | 0.29 |  |
| retrieval.total | worker.query | 5452.65 | 10.68 |  |
| bm25.tokenize_score | bm25.search | 13.65 | 13.65 |  |
| bm25.search | retrieval.total | 15.63 | 1.98 |  |
| embedding.cache_and_encode | jina.embed | 4328.58 | 62.84 |  |
| jina.embed | retrieval.total | 4329.11 | 0.53 |  |
| embedding.remote_and_decode | embedding.cache_and_encode | 4265.74 | 5.60 |  |
| http.jina.embed | embedding.remote_and_decode | 4259.79 | 4259.79 | 200 |
| response.json_decode | embedding.remote_and_decode | 0.35 | 0.35 |  |
| local.search | retrieval.total | 9.00 | 0.51 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.32 | 0.32 |  |
| vector.cosine_scores | vector.namespace.icai_books | 0.79 | 0.79 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 2.51 | 1.01 |  |
| vector.normalize_score_sort_hydrate | local.search | 8.49 | 0.84 |  |
| vector.sort_select | vector.namespace.icai_books | 0.28 | 0.28 |  |
| vector.hydrate | vector.namespace.icai_books | 0.43 | 0.43 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 4.68 | 1.35 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.50 | 0.50 |  |
| vector.sort_select | vector.namespace.notifications | 0.83 | 0.83 |  |
| vector.hydrate | vector.namespace.notifications | 2.00 | 2.00 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.14 | 0.14 |  |
| retrieval.fusion | retrieval.total | 0.31 | 0.31 |  |
| jina.rerank | retrieval.total | 1034.27 | 19.51 |  |
| http.jina.rerank | jina.rerank | 1014.65 | 1014.65 | 200 |
| response.json_decode | jina.rerank | 0.11 | 0.11 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 4.07 | 4.07 |  |
| retrieval.pack_evidence | retrieval.total | 53.65 | 0.97 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 32.63 | 32.63 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 15.98 | 15.98 |  |
| db.job_current | worker.query | 7.05 | 7.05 |  |
| generation_and_verification | worker.query | 3226.98 | 5.80 |  |
| gemini.draft | generation_and_verification | 1758.44 | 2.28 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 1756.16 | 4.68 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.11 | 0.11 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1750.55 | 1750.55 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.82 | 0.82 |  |
| answer.validate_answer | generation_and_verification | 0.72 | 0.72 |  |
| answer.render_answer | generation_and_verification | 0.14 | 0.14 |  |
| answer.risk_reasons | generation_and_verification | 0.81 | 0.81 |  |
| answer.claims_for_check | generation_and_verification | 0.31 | 0.31 |  |
| gemini.grounding | generation_and_verification | 1459.85 | 2.13 |  |
| model.GeminiClient.construct_send_parse | gemini.grounding | 1457.72 | 7.26 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.48 | 0.48 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1449.78 | 1449.78 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.20 | 0.20 |  |
| answer.checked_verdict | generation_and_verification | 0.67 | 0.67 |  |
| answer.risk_reasons | generation_and_verification | 0.24 | 0.24 |  |
| nemo.output | guard.output | 33.59 | 33.47 |  |
| guard.output | worker.query | 39.30 | 5.71 |  |
| guard.internal._load | nemo.output | 0.12 | 0.12 |  |
| store.finish | worker.query | 69.65 | 1.21 |  |
| db.finish | store.finish | 68.44 | 68.44 |  |
| gst.delivery | worker.query | 0.12 | 0.12 |  |

Public message This query needs admin review before an answer can be shown.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### advance — pro

[Original post](https://www.reddit.com/r/IndiaTax/comments/1aguzmb/)

I am a freelancer receiving an advance for services before completing the project or issuing the final invoice. When does GST become payable on the advance, and what document should I issue?

Outcome `approved`, generation `validated_private_draft`, semantic check `passed`. Source categories firm_book. Query ID `c01727ca-3882-4c1a-b9ff-c0ba65effbd3`.

Review reasons none.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| nemo.input | guard.input | 1000.74 | 179.05 |  |
| guard.input | worker.query | 1001.35 | 0.61 |  |
| worker.query | root | 23252.60 | 4.40 |  |
| guard.internal._load | nemo.input | 0.16 | 0.16 |  |
| nemo.lightning_input | nemo.input | 821.53 | 1.07 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 813.95 | 813.95 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 819.58 | 5.43 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 820.46 | 0.88 |  |
| response.json_decode | guard.internal._nvidia_request | 0.20 | 0.20 |  |
| db.conversation_context | worker.query | 9.08 | 9.08 |  |
| retrieval.internal.route_question | worker.query | 1.40 | 1.40 |  |
| retrieval.total | worker.query | 2241.38 | 12.51 |  |
| bm25.search | retrieval.total | 26.77 | 5.80 |  |
| bm25.tokenize_score | bm25.search | 20.97 | 20.97 |  |
| embedding.cache_and_encode | jina.embed | 893.93 | 13.93 |  |
| jina.embed | retrieval.total | 894.28 | 0.35 |  |
| http.jina.embed | embedding.remote_and_decode | 877.06 | 877.06 | 200 |
| embedding.remote_and_decode | embedding.cache_and_encode | 880.00 | 2.60 |  |
| response.json_decode | embedding.remote_and_decode | 0.34 | 0.34 |  |
| local.search | retrieval.total | 22.45 | 0.24 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.26 | 0.26 |  |
| vector.cosine_scores | vector.namespace.icai_books | 0.80 | 0.80 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 3.46 | 0.98 |  |
| vector.normalize_score_sort_hydrate | local.search | 22.21 | 4.19 |  |
| vector.sort_select | vector.namespace.icai_books | 0.54 | 0.54 |  |
| vector.hydrate | vector.namespace.icai_books | 1.14 | 1.14 |  |
| vector.cosine_scores | vector.namespace.firm_books | 1.55 | 1.55 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 10.41 | 3.19 |  |
| vector.sort_select | vector.namespace.firm_books | 5.32 | 5.32 |  |
| vector.hydrate | vector.namespace.firm_books | 0.35 | 0.35 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.22 | 0.22 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 3.71 | 1.55 |  |
| vector.sort_select | vector.namespace.notifications | 0.75 | 0.75 |  |
| vector.hydrate | vector.namespace.notifications | 1.19 | 1.19 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.18 | 0.18 |  |
| retrieval.fusion | retrieval.total | 0.99 | 0.99 |  |
| jina.rerank | retrieval.total | 1165.56 | 18.80 |  |
| http.jina.rerank | jina.rerank | 1146.54 | 1146.54 | 200 |
| response.json_decode | jina.rerank | 0.22 | 0.22 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 8.85 | 8.85 |  |
| retrieval.pack_evidence | retrieval.total | 118.82 | 1.04 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 100.61 | 100.61 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 8.32 | 8.32 |  |
| db.job_current | worker.query | 8.17 | 8.17 |  |
| generation_and_verification | worker.query | 19922.60 | 7.68 |  |
| indierouter.draft | generation_and_verification | 15176.71 | 10.25 | GenerationError |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 15166.46 | 4.28 | GenerationError |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.17 | 0.17 |  |
| http.glm.chat | model.IndieRouterClient.construct_send_parse | 15162.01 | 15162.01 | ReadTimeout |
| gemini.draft | generation_and_verification | 3393.56 | 3.33 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 3390.23 | 7.12 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.57 | 0.57 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 3381.95 | 3381.95 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.59 | 0.59 |  |
| answer.validate_answer | generation_and_verification | 1.98 | 1.98 |  |
| answer.render_answer | generation_and_verification | 0.19 | 0.19 |  |
| answer.risk_reasons | generation_and_verification | 1.87 | 1.87 |  |
| answer.claims_for_check | generation_and_verification | 0.50 | 0.50 |  |
| gemini.grounding | generation_and_verification | 1339.63 | 1.96 |  |
| model.GeminiClient.construct_send_parse | gemini.grounding | 1337.67 | 4.44 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.08 | 0.08 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1333.03 | 1333.03 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.12 | 0.12 |  |
| answer.checked_verdict | generation_and_verification | 0.23 | 0.23 |  |
| answer.risk_reasons | generation_and_verification | 0.25 | 0.25 |  |
| nemo.output | guard.output | 16.39 | 16.31 |  |
| guard.output | worker.query | 16.67 | 0.28 |  |
| guard.internal._load | nemo.output | 0.08 | 0.08 |  |
| db.finish | store.finish | 47.23 | 46.43 |  |
| store.finish | worker.query | 47.47 | 0.24 |  |
| answer.validate_answer | db.finish | 0.65 | 0.65 |  |
| answer.render_answer | db.finish | 0.15 | 0.15 |  |
| gst.delivery | worker.query | 0.08 | 0.08 |  |

A released answer was received. Its text is retained only in the local temporary metric artifact; this report records latency and outcome without publishing source-derived answer text.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### reverse_charge — plus

[Original post](https://www.reddit.com/r/IndiaTax/comments/17wk53i/)

I paid GST to a supplier, but the purchase invoice wrongly marks the supply as liable to reverse charge and the liability appears in my return. Do I also need to pay reverse-charge GST, and how should I correct this?

Outcome `pending_review`, generation `insufficient_evidence`, semantic check `None`. Source categories icai_book. Query ID `f31ebd2d-bf1c-4185-b13d-69349983a3c7`.

Review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `uncertain`, `model_requires_human_resolution`, `documentary_support_incomplete`, `explicit_admin_approval_required`, `generation_insufficient_evidence`.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| nemo.input | guard.input | 546.34 | 36.12 |  |
| guard.input | worker.query | 548.95 | 2.61 |  |
| worker.query | root | 4033.93 | 5.65 |  |
| guard.internal._load | nemo.input | 0.20 | 0.20 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 509.51 | 12.43 |  |
| nemo.lightning_input | nemo.input | 510.02 | 0.51 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 492.80 | 492.80 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 497.08 | 4.12 |  |
| response.json_decode | guard.internal._nvidia_request | 0.16 | 0.16 |  |
| db.conversation_context | worker.query | 6.05 | 6.05 |  |
| retrieval.internal.route_question | worker.query | 0.23 | 0.23 |  |
| retrieval.total | worker.query | 2023.50 | 20.91 |  |
| bm25.search | retrieval.total | 19.23 | 4.98 |  |
| bm25.tokenize_score | bm25.search | 14.25 | 14.25 |  |
| embedding.cache_and_encode | jina.embed | 701.61 | 32.62 |  |
| jina.embed | retrieval.total | 702.74 | 1.13 |  |
| http.jina.embed | embedding.remote_and_decode | 662.40 | 662.40 | 200 |
| embedding.remote_and_decode | embedding.cache_and_encode | 668.99 | 5.81 |  |
| response.json_decode | embedding.remote_and_decode | 0.78 | 0.78 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.35 | 0.35 |  |
| vector.normalize_score_sort_hydrate | local.search | 20.29 | 1.38 |  |
| local.search | retrieval.total | 20.75 | 0.46 |  |
| vector.cosine_scores | vector.namespace.icai_books | 5.82 | 5.82 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 9.00 | 2.20 |  |
| vector.sort_select | vector.namespace.icai_books | 0.45 | 0.45 |  |
| vector.hydrate | vector.namespace.icai_books | 0.53 | 0.53 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.53 | 0.53 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 8.90 | 2.40 |  |
| vector.sort_select | vector.namespace.notifications | 0.27 | 0.27 |  |
| vector.hydrate | vector.namespace.notifications | 5.70 | 5.70 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.66 | 0.66 |  |
| retrieval.fusion | retrieval.total | 0.62 | 0.62 |  |
| jina.rerank | retrieval.total | 1143.02 | 67.88 |  |
| http.jina.rerank | jina.rerank | 1063.48 | 1063.48 | 200 |
| response.json_decode | jina.rerank | 11.66 | 11.66 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 9.21 | 9.21 |  |
| retrieval.pack_evidence | retrieval.total | 116.23 | 6.44 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 78.47 | 78.47 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 22.11 | 22.11 |  |
| db.job_current | worker.query | 14.80 | 14.80 |  |
| generation_and_verification | worker.query | 1385.36 | 10.49 |  |
| gemini.draft | generation_and_verification | 1374.60 | 2.93 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 1371.67 | 7.61 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.35 | 0.35 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1363.52 | 1363.52 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.19 | 0.19 |  |
| answer.validate_answer | generation_and_verification | 0.27 | 0.27 |  |
| store.finish | worker.query | 49.23 | 0.50 |  |
| db.finish | store.finish | 48.73 | 48.73 |  |
| gst.delivery | worker.query | 0.16 | 0.16 |  |

Public message This query needs admin review before an answer can be shown.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### inverted_refund — pro

[Original post](https://www.reddit.com/r/IndiaTax/comments/1hn631l/)

I run an online garment business with 5% output GST and pay 18% GST on Meta and Google advertising. Input credit from advertising keeps accumulating. Can the unused input-service credit be refunded under the inverted duty structure?

Outcome `pending_review`, generation `validated_private_draft`, semantic check `None`. Source categories firm_book, icai_book. Query ID `77c49104-81d2-42df-af85-3c263461903e`.

Review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `source_conflict`, `firm_source_attribution_required`, `explicit_admin_approval_required`, `generation_validated_private_draft`.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| guard.input | worker.query | 678.07 | 1.30 |  |
| worker.query | root | 5808.04 | 7.84 |  |
| guard.internal._load | nemo.input | 0.18 | 0.18 |  |
| nemo.input | guard.input | 676.77 | 24.65 |  |
| nemo.lightning_input | nemo.input | 651.94 | 0.65 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 645.93 | 645.93 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 649.98 | 3.85 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 651.29 | 1.31 |  |
| response.json_decode | guard.internal._nvidia_request | 0.20 | 0.20 |  |
| db.conversation_context | worker.query | 1.19 | 1.19 |  |
| retrieval.internal.route_question | worker.query | 0.19 | 0.19 |  |
| retrieval.total | worker.query | 1978.90 | 41.31 |  |
| bm25.search | retrieval.total | 69.71 | 9.11 |  |
| bm25.tokenize_score | bm25.search | 60.60 | 60.60 |  |
| embedding.cache_and_encode | jina.embed | 783.06 | 75.53 |  |
| jina.embed | retrieval.total | 783.88 | 0.82 |  |
| http.jina.embed | embedding.remote_and_decode | 696.55 | 696.55 | 200 |
| embedding.remote_and_decode | embedding.cache_and_encode | 707.53 | 10.20 |  |
| response.json_decode | embedding.remote_and_decode | 0.78 | 0.78 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.45 | 0.45 |  |
| vector.normalize_score_sort_hydrate | local.search | 62.53 | 9.74 |  |
| local.search | retrieval.total | 63.11 | 0.58 |  |
| vector.cosine_scores | vector.namespace.icai_books | 26.03 | 26.03 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 29.02 | 1.17 |  |
| vector.sort_select | vector.namespace.icai_books | 1.31 | 1.31 |  |
| vector.hydrate | vector.namespace.icai_books | 0.51 | 0.51 |  |
| vector.cosine_scores | vector.namespace.firm_books | 6.83 | 6.83 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 9.65 | 1.11 |  |
| vector.sort_select | vector.namespace.firm_books | 0.62 | 0.62 |  |
| vector.hydrate | vector.namespace.firm_books | 1.09 | 1.09 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 9.97 | 3.53 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.79 | 0.79 |  |
| vector.sort_select | vector.namespace.notifications | 4.20 | 4.20 |  |
| vector.hydrate | vector.namespace.notifications | 1.45 | 1.45 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 3.70 | 3.70 |  |
| retrieval.fusion | retrieval.total | 1.07 | 1.07 |  |
| jina.rerank | retrieval.total | 886.34 | 43.99 |  |
| http.jina.rerank | jina.rerank | 842.14 | 842.14 | 200 |
| response.json_decode | jina.rerank | 0.21 | 0.21 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 8.01 | 8.01 |  |
| retrieval.pack_evidence | retrieval.total | 133.48 | 3.34 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 87.84 | 87.84 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 34.29 | 34.29 |  |
| db.job_current | worker.query | 38.82 | 38.82 |  |
| generation_and_verification | worker.query | 2989.47 | 16.54 |  |
| gemini.draft | generation_and_verification | 2969.72 | 18.88 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 2950.84 | 21.53 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.44 | 0.44 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 2928.62 | 2928.62 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.25 | 0.25 |  |
| answer.validate_answer | generation_and_verification | 1.57 | 1.57 |  |
| answer.render_answer | generation_and_verification | 0.34 | 0.34 |  |
| answer.risk_reasons | generation_and_verification | 1.30 | 1.30 |  |
| nemo.output | guard.output | 55.70 | 55.52 |  |
| guard.output | worker.query | 56.39 | 0.69 |  |
| guard.internal._load | nemo.output | 0.18 | 0.18 |  |
| db.finish | store.finish | 56.24 | 56.24 |  |
| store.finish | worker.query | 56.96 | 0.72 |  |
| gst.delivery | worker.query | 0.21 | 0.21 |  |

Public message This query needs admin review before an answer can be shown.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### capital_refund — plus

[Original post](https://www.reddit.com/r/IndiaTax/comments/1t2gov8/)

I export services to foreign clients, have no Indian customers, and bought a laptop and office chair for work. Can I get a cash refund of the GST input credit on those purchases?

Outcome `approved`, generation `validated_private_draft`, semantic check `passed`. Source categories icai_book. Query ID `c1082eb8-a45b-41f6-af7c-47570079432e`.

Review reasons none.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| worker.query | root | 32665.86 | 4.12 |  |
| guard.internal._load | nemo.input | 0.10 | 0.10 |  |
| nemo.input | guard.input | 524.15 | 21.09 |  |
| guard.input | worker.query | 524.68 | 0.53 |  |
| nemo.lightning_input | nemo.input | 502.96 | 0.36 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 499.82 | 499.82 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 502.21 | 2.29 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 502.60 | 0.39 |  |
| response.json_decode | guard.internal._nvidia_request | 0.10 | 0.10 |  |
| db.conversation_context | worker.query | 3.74 | 3.74 |  |
| retrieval.internal.route_question | worker.query | 1.78 | 1.78 |  |
| retrieval.total | worker.query | 7727.29 | 14.01 |  |
| bm25.search | retrieval.total | 16.15 | 2.05 |  |
| bm25.tokenize_score | bm25.search | 14.10 | 14.10 |  |
| jina.embed | retrieval.total | 978.08 | 0.60 |  |
| embedding.cache_and_encode | jina.embed | 977.48 | 38.55 |  |
| http.jina.embed | embedding.remote_and_decode | 935.29 | 935.29 | 200 |
| embedding.remote_and_decode | embedding.cache_and_encode | 938.93 | 3.32 |  |
| response.json_decode | embedding.remote_and_decode | 0.32 | 0.32 |  |
| local.search | retrieval.total | 27.15 | 0.55 |  |
| vector.normalize_score_sort_hydrate | local.search | 26.60 | 3.12 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 2.04 | 2.04 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 14.01 | 4.27 |  |
| vector.cosine_scores | vector.namespace.icai_books | 4.78 | 4.78 |  |
| vector.sort_select | vector.namespace.icai_books | 4.43 | 4.43 |  |
| vector.hydrate | vector.namespace.icai_books | 0.53 | 0.53 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.99 | 0.99 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 6.63 | 1.67 |  |
| vector.sort_select | vector.namespace.notifications | 1.16 | 1.16 |  |
| vector.hydrate | vector.namespace.notifications | 2.81 | 2.81 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.80 | 0.80 |  |
| retrieval.fusion | retrieval.total | 1.00 | 1.00 |  |
| jina.rerank | retrieval.total | 6603.10 | 41.05 |  |
| http.jina.rerank | jina.rerank | 6561.78 | 6561.78 | 200 |
| response.json_decode | jina.rerank | 0.27 | 0.27 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 7.08 | 7.08 |  |
| retrieval.pack_evidence | retrieval.total | 87.80 | 1.08 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 51.60 | 51.60 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 28.04 | 28.04 |  |
| db.job_current | worker.query | 39.37 | 39.37 |  |
| generation_and_verification | worker.query | 24302.62 | 10.64 |  |
| indierouter.draft | generation_and_verification | 15785.39 | 3.80 | GenerationError |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 15781.59 | 7.92 | GenerationError |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.24 | 0.24 |  |
| http.glm.chat | model.IndieRouterClient.construct_send_parse | 15773.43 | 15773.43 | ReadTimeout |
| gemini.draft | generation_and_verification | 7046.03 | 3.38 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 7042.65 | 9.15 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.23 | 0.23 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 7032.90 | 7032.90 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.37 | 0.37 |  |
| answer.validate_answer | generation_and_verification | 1.51 | 1.51 |  |
| answer.render_answer | generation_and_verification | 0.30 | 0.30 |  |
| answer.risk_reasons | generation_and_verification | 0.78 | 0.78 |  |
| answer.claims_for_check | generation_and_verification | 0.21 | 0.21 |  |
| gemini.grounding | generation_and_verification | 1456.99 | 3.96 |  |
| model.GeminiClient.construct_send_parse | gemini.grounding | 1453.03 | 10.34 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.46 | 0.46 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1441.95 | 1441.95 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.28 | 0.28 |  |
| answer.checked_verdict | generation_and_verification | 0.32 | 0.32 |  |
| answer.risk_reasons | generation_and_verification | 0.45 | 0.45 |  |
| nemo.output | guard.output | 25.41 | 25.24 |  |
| guard.output | worker.query | 25.87 | 0.46 |  |
| guard.internal._load | nemo.output | 0.17 | 0.17 |  |
| db.finish | store.finish | 35.58 | 33.12 |  |
| store.finish | worker.query | 36.26 | 0.68 |  |
| answer.validate_answer | db.finish | 2.11 | 2.11 |  |
| answer.render_answer | db.finish | 0.35 | 0.35 |  |
| gst.delivery | worker.query | 0.13 | 0.13 |  |

A released answer was received. Its text is retained only in the local temporary metric artifact; this report records latency and outcome without publishing source-derived answer text.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.

## Five users, 4 worker slots

Startup took 42.308 seconds. The simultaneous burst drained in 29.193 seconds.

| Question | Plan | HTTP submit ms | Queue seconds | Worker seconds | Submit to result seconds | Outcome |
|---|---|---:|---:|---:|---:|---|
| composition | plus | 91.63 | 0.108 | 27.313 | 27.562 | pending_review |
| advance | pro | 130.49 | 0.122 | 28.969 | 29.178 | approved |
| reverse_charge | plus | 101.73 | 16.049 | 4.25 | 20.439 | pending_review |
| inverted_refund | pro | 149.80 | 0.099 | 25.297 | 25.489 | pending_review |
| capital_refund | plus | 150.87 | 0.155 | 15.844 | 16.091 | approved |

### Major stage comparison in seconds

| Question | Input guard | Retrieval | Draft including fallback | Verification | Output guard | Persistence |
|---|---:|---:|---:|---:|---:|---:|
| composition | 0.691 | 1.782 | 21.672 | 3.063 | 0.024 | 0.016 |
| advance | 0.748 | 6.421 | 19.953 | 1.765 | 0.029 | 0.029 |
| reverse_charge | 1.516 | 1.188 | 1.485 | not called | not called | 0.024 |
| inverted_refund | 1.388 | 3.906 | 19.953 | not called | 0.019 | 0.011 |
| capital_refund | 0.716 | 1.796 | 7.766 | 5.453 | 0.026 | 0.019 |

### Timed operations across the burst

Statistics count actual invocations. For example, a namespace operation or provider call can execute several times per question. Skipped verification is absent, rather than counted as a zero-duration success. Percentiles are small-sample estimates.

| Operation | Calls | Mean ms | p50 ms | p95 ms | Min ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|
| answer.checked_verdict | 3 | 0.22 | 0.22 | 0.23 | 0.22 | 0.23 |
| answer.claims_for_check | 3 | 0.11 | 0.11 | 0.14 | 0.07 | 0.14 |
| answer.render_answer | 6 | 0.20 | 0.16 | 0.35 | 0.11 | 0.39 |
| answer.risk_reasons | 7 | 0.42 | 0.38 | 0.71 | 0.18 | 0.83 |
| answer.validate_answer | 7 | 1.02 | 1.09 | 1.66 | 0.37 | 1.70 |
| bm25.search | 5 | 39.44 | 48.40 | 64.13 | 12.25 | 66.58 |
| bm25.tokenize_score | 5 | 26.27 | 32.84 | 40.10 | 9.77 | 40.82 |
| db.conversation_context | 5 | 5.40 | 5.22 | 9.15 | 1.94 | 9.53 |
| db.finish | 5 | 18.96 | 18.08 | 27.65 | 10.88 | 28.61 |
| db.job_current | 5 | 23.30 | 17.77 | 45.63 | 9.90 | 49.75 |
| embedding.cache_and_encode | 5 | 29.08 | 10.03 | 64.56 | 4.85 | 66.05 |
| gemini.draft | 5 | 3298.12 | 3343.70 | 5039.68 | 1480.19 | 5399.10 |
| gemini.grounding | 3 | 3423.03 | 3056.16 | 5220.09 | 1752.41 | 5460.53 |
| generation_and_verification | 5 | 16234.39 | 19963.71 | 24141.69 | 1491.24 | 24746.54 |
| gst.delivery | 5 | 0.23 | 0.16 | 0.52 | 0.07 | 0.60 |
| guard.input | 5 | 1011.71 | 747.60 | 1490.50 | 691.24 | 1516.24 |
| guard.internal._lightning_verdict | 5 | 973.58 | 702.22 | 1456.72 | 661.71 | 1482.86 |
| guard.internal._load | 9 | 0.28 | 0.13 | 0.99 | 0.08 | 1.56 |
| guard.internal._nvidia_request | 5 | 971.80 | 699.57 | 1454.66 | 661.21 | 1480.59 |
| guard.output | 4 | 24.31 | 24.86 | 28.18 | 18.99 | 28.54 |
| http.gemini.generate | 8 | 3161.53 | 2811.21 | 5426.66 | 1467.01 | 5449.97 |
| http.glm.chat | 4 | 10057.58 | 9501.93 | 15866.62 | 5014.90 | 16211.54 |
| http.jina.rerank | 6 | 1920.03 | 1206.90 | 4865.18 | 826.31 | 6011.84 |
| http.nvidia.guard | 5 | 966.35 | 689.79 | 1450.55 | 657.72 | 1476.68 |
| indierouter.draft | 4 | 13587.49 | 16315.43 | 16573.42 | 5106.79 | 16612.31 |
| jina.embed | 5 | 31.20 | 10.54 | 68.44 | 5.21 | 69.40 |
| jina.rerank | 5 | 2749.30 | 1494.09 | 5589.85 | 1049.62 | 6063.84 |
| local.search | 5 | 60.65 | 41.52 | 122.50 | 12.94 | 127.29 |
| model.GeminiClient.construct_send_parse | 8 | 3341.50 | 3197.70 | 5433.68 | 1475.82 | 5455.48 |
| model.IndieRouterClient.construct_send_parse | 4 | 13568.25 | 16281.46 | 16567.64 | 5102.70 | 16607.37 |
| nemo.input | 5 | 1006.35 | 746.60 | 1488.61 | 688.89 | 1514.75 |
| nemo.lightning_input | 5 | 979.66 | 722.02 | 1458.95 | 662.37 | 1484.76 |
| nemo.output | 4 | 23.81 | 24.45 | 27.33 | 18.73 | 27.61 |
| provider.capacity_wait | 12 | 1282.38 | 1.73 | 6544.50 | 0.18 | 11586.69 |
| response.json_decode | 18 | 0.40 | 0.18 | 1.28 | 0.13 | 3.13 |
| retrieval.fusion | 5 | 1.15 | 0.72 | 2.69 | 0.44 | 3.11 |
| retrieval.internal.focused_books | 5 | 77.26 | 69.96 | 118.54 | 55.62 | 130.24 |
| retrieval.internal.notification_context | 5 | 6.85 | 6.38 | 9.57 | 3.96 | 9.99 |
| retrieval.internal.route_question | 5 | 0.56 | 0.82 | 0.85 | 0.13 | 0.86 |
| retrieval.internal.update_context | 5 | 30.56 | 26.52 | 43.01 | 21.70 | 45.48 |
| retrieval.pack_evidence | 5 | 119.42 | 115.61 | 153.33 | 99.87 | 162.75 |
| retrieval.total | 5 | 3026.77 | 1807.31 | 5923.76 | 1203.47 | 6427.64 |
| store.finish | 5 | 19.74 | 18.54 | 28.12 | 11.13 | 29.05 |
| vector.cosine_scores | 12 | 3.47 | 0.78 | 15.60 | 0.27 | 30.76 |
| vector.hydrate | 12 | 3.48 | 1.23 | 12.71 | 0.25 | 22.17 |
| vector.merge_sort | 5 | 0.63 | 0.24 | 1.75 | 0.19 | 2.07 |
| vector.namespace.firm_books | 2 | 5.49 | 5.49 | 5.78 | 5.17 | 5.81 |
| vector.namespace.icai_books | 5 | 12.95 | 4.69 | 38.54 | 1.62 | 45.51 |
| vector.namespace.notifications | 5 | 32.18 | 5.96 | 73.84 | 5.25 | 75.10 |
| vector.normalize_query | 5 | 4.27 | 0.69 | 11.74 | 0.22 | 12.87 |
| vector.normalize_score_sort_hydrate | 5 | 56.94 | 41.20 | 119.03 | 12.10 | 126.98 |
| vector.sort_select | 12 | 3.24 | 0.90 | 14.80 | 0.14 | 23.84 |
| worker.query | 5 | 20347.76 | 25307.73 | 28651.93 | 4270.35 | 28984.22 |

### composition — plus

[Original post](https://www.reddit.com/r/IndiaTax/comments/1naw3oi/)

My sweets and namkeen shop has annual turnover around Rs 35 lakh and is registered under composition. I pay GST on materials without input credit and mostly sell to walk-in customers. Can I cancel registration, or should I stay registered?

Outcome `pending_review`, generation `validated_private_draft`, semantic check `failed`. Source categories icai_book. Query ID `406eef4f-90e1-407d-a8e4-afb07b20b7d5`.

Review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `uncertain`, `documentary_support_incomplete`, `answer_relevance_uncertain`, `critical_context_missing`, `explicit_admin_approval_required`, `generation_validated_private_draft`.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| guard.internal._load | nemo.input | 0.13 | 0.13 |  |
| nemo.input | guard.input | 688.89 | 26.39 |  |
| guard.input | worker.query | 691.24 | 2.35 |  |
| worker.query | root | 27322.79 | 5.26 |  |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 661.21 | 3.36 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 661.71 | 0.50 |  |
| nemo.lightning_input | nemo.input | 662.37 | 0.66 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 657.72 | 657.72 | 200 |
| response.json_decode | guard.internal._nvidia_request | 0.13 | 0.13 |  |
| db.conversation_context | worker.query | 2.69 | 2.69 |  |
| retrieval.internal.route_question | worker.query | 0.86 | 0.86 |  |
| retrieval.total | worker.query | 1787.20 | 23.56 |  |
| bm25.search | retrieval.total | 15.63 | 4.95 |  |
| bm25.tokenize_score | bm25.search | 10.68 | 10.68 |  |
| embedding.cache_and_encode | jina.embed | 10.03 | 10.03 |  |
| jina.embed | retrieval.total | 10.54 | 0.51 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 7.24 | 7.24 |  |
| vector.normalize_score_sort_hydrate | local.search | 126.98 | 5.21 |  |
| local.search | retrieval.total | 127.29 | 0.31 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 45.51 | 6.26 |  |
| vector.cosine_scores | vector.namespace.icai_books | 30.76 | 30.76 |  |
| vector.sort_select | vector.namespace.icai_books | 7.40 | 7.40 |  |
| vector.hydrate | vector.namespace.icai_books | 1.09 | 1.09 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 68.78 | 44.84 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.81 | 0.81 |  |
| vector.sort_select | vector.namespace.notifications | 0.96 | 0.96 |  |
| vector.hydrate | vector.namespace.notifications | 22.17 | 22.17 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.24 | 0.24 |  |
| retrieval.fusion | retrieval.total | 0.44 | 0.44 |  |
| jina.rerank | retrieval.total | 1494.09 | 68.61 |  |
| http.jina.rerank | jina.rerank | 1425.18 | 1425.18 | 200 |
| response.json_decode | jina.rerank | 0.30 | 0.30 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 9.99 | 9.99 |  |
| retrieval.pack_evidence | retrieval.total | 115.65 | 4.56 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 55.62 | 55.62 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 45.48 | 45.48 |  |
| db.job_current | worker.query | 49.75 | 49.75 |  |
| generation_and_verification | worker.query | 24746.54 | 11.07 |  |
| indierouter.draft | generation_and_verification | 16277.81 | 57.40 | GenerationError |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 16220.41 | 7.08 | GenerationError |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 1.79 | 1.79 |  |
| http.glm.chat | model.IndieRouterClient.construct_send_parse | 16211.54 | 16211.54 | ReadTimeout |
| gemini.draft | generation_and_verification | 5399.10 | 5.91 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 5393.19 | 7.20 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 1.68 | 1.68 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 5383.36 | 5383.36 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.95 | 0.95 |  |
| answer.validate_answer | generation_and_verification | 1.10 | 1.10 |  |
| answer.render_answer | generation_and_verification | 0.15 | 0.15 |  |
| answer.risk_reasons | generation_and_verification | 0.34 | 0.34 |  |
| answer.claims_for_check | generation_and_verification | 0.14 | 0.14 |  |
| gemini.grounding | generation_and_verification | 3056.16 | 1.91 |  |
| model.GeminiClient.construct_send_parse | gemini.grounding | 3054.25 | 6.74 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 1013.17 | 1013.17 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 2034.14 | 2034.14 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.20 | 0.20 |  |
| answer.checked_verdict | generation_and_verification | 0.23 | 0.23 |  |
| answer.risk_reasons | generation_and_verification | 0.44 | 0.44 |  |
| guard.internal._load | nemo.output | 0.10 | 0.10 |  |
| nemo.output | guard.output | 23.16 | 23.06 |  |
| guard.output | worker.query | 23.58 | 0.42 |  |
| store.finish | worker.query | 15.56 | 2.15 |  |
| db.finish | store.finish | 13.41 | 13.41 |  |
| gst.delivery | worker.query | 0.11 | 0.11 |  |

Public message This query needs admin review before an answer can be shown.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### advance — pro

[Original post](https://www.reddit.com/r/IndiaTax/comments/1aguzmb/)

I am a freelancer receiving an advance for services before completing the project or issuing the final invoice. When does GST become payable on the advance, and what document should I issue?

Outcome `approved`, generation `validated_private_draft`, semantic check `passed`. Source categories firm_book. Query ID `b2a3eece-f3fb-40c4-be6a-a38b5ad95235`.

Review reasons none.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| guard.input | worker.query | 747.60 | 1.00 |  |
| worker.query | root | 28984.22 | 10.57 |  |
| guard.internal._load | nemo.input | 1.56 | 1.56 |  |
| nemo.input | guard.input | 746.60 | 23.02 |  |
| nemo.lightning_input | nemo.input | 722.02 | 19.80 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 689.79 | 689.79 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 699.57 | 6.65 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 702.22 | 2.65 |  |
| response.json_decode | guard.internal._nvidia_request | 3.13 | 3.13 |  |
| db.conversation_context | worker.query | 7.61 | 7.61 |  |
| retrieval.internal.route_question | worker.query | 0.82 | 0.82 |  |
| retrieval.total | worker.query | 6427.64 | 39.84 |  |
| bm25.search | retrieval.total | 54.35 | 17.12 |  |
| bm25.tokenize_score | bm25.search | 37.23 | 37.23 |  |
| jina.embed | retrieval.total | 64.62 | 6.00 |  |
| embedding.cache_and_encode | jina.embed | 58.62 | 58.62 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 12.87 | 12.87 |  |
| vector.normalize_score_sort_hydrate | local.search | 41.20 | 6.33 |  |
| local.search | retrieval.total | 41.52 | 0.32 |  |
| vector.cosine_scores | vector.namespace.icai_books | 0.74 | 0.74 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 10.68 | 6.04 |  |
| vector.sort_select | vector.namespace.icai_books | 0.22 | 0.22 |  |
| vector.hydrate | vector.namespace.icai_books | 3.68 | 3.68 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 5.17 | 1.38 |  |
| vector.cosine_scores | vector.namespace.firm_books | 1.40 | 1.40 |  |
| vector.sort_select | vector.namespace.firm_books | 2.14 | 2.14 |  |
| vector.hydrate | vector.namespace.firm_books | 0.25 | 0.25 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.27 | 0.27 |  |
| vector.sort_select | vector.namespace.notifications | 0.14 | 0.14 |  |
| vector.hydrate | vector.namespace.notifications | 4.97 | 4.97 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 5.96 | 0.58 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.19 | 0.19 |  |
| retrieval.fusion | retrieval.total | 0.72 | 0.72 |  |
| jina.rerank | retrieval.total | 6063.84 | 51.82 |  |
| http.jina.rerank | jina.rerank | 6011.84 | 6011.84 | 200 |
| response.json_decode | jina.rerank | 0.18 | 0.18 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 3.96 | 3.96 |  |
| retrieval.pack_evidence | retrieval.total | 162.75 | 2.57 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 130.24 | 130.24 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 25.98 | 25.98 |  |
| db.job_current | worker.query | 9.92 | 9.92 |  |
| generation_and_verification | worker.query | 21722.31 | 10.80 |  |
| indierouter.draft | generation_and_verification | 16612.31 | 4.94 | GenerationError |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 16607.37 | 5.78 | GenerationError |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 11586.69 | 11586.69 |  |
| http.glm.chat | model.IndieRouterClient.construct_send_parse | 5014.90 | 5014.90 | ConnectTimeout |
| gemini.draft | generation_and_verification | 3343.70 | 2.55 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 3341.15 | 7.06 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 360.97 | 360.97 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 2972.81 | 2972.81 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.31 | 0.31 |  |
| answer.validate_answer | generation_and_verification | 1.56 | 1.56 |  |
| answer.render_answer | generation_and_verification | 0.39 | 0.39 |  |
| answer.risk_reasons | generation_and_verification | 0.43 | 0.43 |  |
| answer.claims_for_check | generation_and_verification | 0.11 | 0.11 |  |
| gemini.grounding | generation_and_verification | 1752.41 | 2.73 |  |
| model.GeminiClient.construct_send_parse | gemini.grounding | 1749.68 | 5.80 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.18 | 0.18 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1743.52 | 1743.52 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.18 | 0.18 |  |
| answer.checked_verdict | generation_and_verification | 0.22 | 0.22 |  |
| answer.risk_reasons | generation_and_verification | 0.38 | 0.38 |  |
| guard.internal._load | nemo.output | 0.14 | 0.14 |  |
| nemo.output | guard.output | 27.61 | 27.47 |  |
| guard.output | worker.query | 28.54 | 0.93 |  |
| db.finish | store.finish | 28.61 | 27.66 |  |
| store.finish | worker.query | 29.05 | 0.44 |  |
| answer.validate_answer | db.finish | 0.70 | 0.70 |  |
| answer.render_answer | db.finish | 0.25 | 0.25 |  |
| gst.delivery | worker.query | 0.16 | 0.16 |  |

A released answer was received. Its text is retained only in the local temporary metric artifact; this report records latency and outcome without publishing source-derived answer text.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### reverse_charge — plus

[Original post](https://www.reddit.com/r/IndiaTax/comments/17wk53i/)

I paid GST to a supplier, but the purchase invoice wrongly marks the supply as liable to reverse charge and the liability appears in my return. Do I also need to pay reverse-charge GST, and how should I correct this?

Outcome `pending_review`, generation `insufficient_evidence`, semantic check `None`. Source categories icai_book. Query ID `d9ecb750-08fc-4fd6-a6e9-2fb64e3e1405`.

Review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `uncertain`, `model_requires_human_resolution`, `documentary_support_incomplete`, `explicit_admin_approval_required`, `generation_insufficient_evidence`.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| guard.input | worker.query | 1516.24 | 1.49 |  |
| worker.query | root | 4270.35 | 3.50 |  |
| guard.internal._load | nemo.input | 0.14 | 0.14 |  |
| nemo.input | guard.input | 1514.75 | 29.85 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 1482.86 | 2.27 |  |
| nemo.lightning_input | nemo.input | 1484.76 | 1.90 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 1476.68 | 1476.68 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 1480.59 | 3.75 |  |
| response.json_decode | guard.internal._nvidia_request | 0.16 | 0.16 |  |
| db.conversation_context | worker.query | 1.94 | 1.94 |  |
| retrieval.internal.route_question | worker.query | 0.19 | 0.19 |  |
| retrieval.total | worker.query | 1203.47 | 18.20 |  |
| bm25.search | retrieval.total | 12.25 | 2.48 |  |
| bm25.tokenize_score | bm25.search | 9.77 | 9.77 |  |
| jina.embed | retrieval.total | 6.23 | 0.39 |  |
| embedding.cache_and_encode | jina.embed | 5.84 | 5.84 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.31 | 0.31 |  |
| vector.normalize_score_sort_hydrate | local.search | 12.10 | 3.89 |  |
| local.search | retrieval.total | 12.94 | 0.84 |  |
| vector.cosine_scores | vector.namespace.icai_books | 0.64 | 0.64 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 1.62 | 0.53 |  |
| vector.sort_select | vector.namespace.icai_books | 0.17 | 0.17 |  |
| vector.hydrate | vector.namespace.icai_books | 0.28 | 0.28 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.47 | 0.47 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 5.81 | 3.29 |  |
| vector.sort_select | vector.namespace.notifications | 0.50 | 0.50 |  |
| vector.hydrate | vector.namespace.notifications | 1.55 | 1.55 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.47 | 0.47 |  |
| retrieval.fusion | retrieval.total | 1.00 | 1.00 |  |
| jina.rerank | retrieval.total | 1049.62 | 35.40 |  |
| http.jina.rerank | jina.rerank | 1014.01 | 1014.01 | 200 |
| response.json_decode | jina.rerank | 0.21 | 0.21 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 7.90 | 7.90 |  |
| retrieval.pack_evidence | retrieval.total | 103.23 | 1.91 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 71.72 | 71.72 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 21.70 | 21.70 |  |
| db.job_current | worker.query | 29.16 | 29.16 |  |
| generation_and_verification | worker.query | 1491.24 | 10.68 |  |
| gemini.draft | generation_and_verification | 1480.19 | 4.37 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 1475.82 | 7.62 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 1.01 | 1.01 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1467.01 | 1467.01 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.18 | 0.18 |  |
| answer.validate_answer | generation_and_verification | 0.37 | 0.37 |  |
| store.finish | worker.query | 24.42 | 0.59 |  |
| db.finish | store.finish | 23.83 | 23.83 |  |
| gst.delivery | worker.query | 0.19 | 0.19 |  |

Public message This query needs admin review before an answer can be shown.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### inverted_refund — pro

[Original post](https://www.reddit.com/r/IndiaTax/comments/1hn631l/)

I run an online garment business with 5% output GST and pay 18% GST on Meta and Google advertising. Input credit from advertising keeps accumulating. Can the unused input-service credit be refunded under the inverted duty structure?

Outcome `pending_review`, generation `validated_private_draft`, semantic check `None`. Source categories firm_book, icai_book. Query ID `eaa68bbb-b3aa-4ed2-a41b-4d6517ffcb28`.

Review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `source_conflict`, `firm_source_attribution_required`, `explicit_admin_approval_required`, `generation_validated_private_draft`.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| worker.query | root | 25307.73 | 2.81 |  |
| guard.internal._load | nemo.input | 0.11 | 0.11 |  |
| nemo.input | guard.input | 1384.06 | 28.23 |  |
| guard.input | worker.query | 1387.54 | 3.48 |  |
| nemo.lightning_input | nemo.input | 1355.72 | 3.54 |  |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 1350.95 | 4.74 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 1352.18 | 1.23 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 1346.02 | 1346.02 | 200 |
| response.json_decode | guard.internal._nvidia_request | 0.19 | 0.19 |  |
| db.conversation_context | worker.query | 5.22 | 5.22 |  |
| retrieval.internal.route_question | worker.query | 0.13 | 0.13 |  |
| retrieval.total | worker.query | 3908.23 | 23.86 |  |
| bm25.search | retrieval.total | 48.40 | 7.58 |  |
| bm25.tokenize_score | bm25.search | 40.82 | 40.82 |  |
| embedding.cache_and_encode | jina.embed | 4.85 | 4.85 |  |
| jina.embed | retrieval.total | 5.21 | 0.36 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.22 | 0.22 |  |
| vector.normalize_score_sort_hydrate | local.search | 17.20 | 1.04 |  |
| local.search | retrieval.total | 18.13 | 0.93 |  |
| vector.cosine_scores | vector.namespace.icai_books | 1.66 | 1.66 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 4.69 | 1.22 |  |
| vector.sort_select | vector.namespace.icai_books | 1.48 | 1.48 |  |
| vector.hydrate | vector.namespace.icai_books | 0.33 | 0.33 |  |
| vector.cosine_scores | vector.namespace.firm_books | 3.20 | 3.20 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 5.81 | 0.79 |  |
| vector.sort_select | vector.namespace.firm_books | 0.84 | 0.84 |  |
| vector.hydrate | vector.namespace.firm_books | 0.98 | 0.98 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.36 | 0.36 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 5.25 | 2.56 |  |
| vector.sort_select | vector.namespace.notifications | 0.97 | 0.97 |  |
| vector.hydrate | vector.namespace.notifications | 1.36 | 1.36 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.19 | 0.19 |  |
| retrieval.fusion | retrieval.total | 3.11 | 3.11 |  |
| jina.rerank | retrieval.total | 3693.91 | 2024.37 |  |
| http.jina.rerank | jina.rerank | 826.31 | 826.31 | 429 |
| http.jina.rerank | jina.rerank | 843.03 | 843.03 | 200 |
| response.json_decode | jina.rerank | 0.20 | 0.20 |  |
| retrieval.pack_evidence | retrieval.total | 115.61 | 6.52 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 6.01 | 6.01 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 69.96 | 69.96 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 33.12 | 33.12 |  |
| db.job_current | worker.query | 9.90 | 9.90 |  |
| generation_and_verification | worker.query | 19963.71 | 7.78 |  |
| indierouter.draft | generation_and_verification | 16353.05 | 10.54 | GenerationError |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 16342.51 | 11.38 | GenerationError |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 2419.08 | 2419.08 |  |
| http.glm.chat | model.IndieRouterClient.construct_send_parse | 13912.05 | 13912.05 | ReadTimeout |
| gemini.draft | generation_and_verification | 3601.99 | 2.49 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 3599.50 | 7.06 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.46 | 0.46 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 3591.83 | 3591.83 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.15 | 0.15 |  |
| answer.validate_answer | generation_and_verification | 0.60 | 0.60 |  |
| answer.render_answer | generation_and_verification | 0.11 | 0.11 |  |
| answer.risk_reasons | generation_and_verification | 0.18 | 0.18 |  |
| guard.internal._load | nemo.output | 0.08 | 0.08 |  |
| nemo.output | guard.output | 18.73 | 18.65 |  |
| guard.output | worker.query | 18.99 | 0.26 |  |
| db.finish | store.finish | 10.88 | 10.88 |  |
| store.finish | worker.query | 11.13 | 0.25 |  |
| gst.delivery | worker.query | 0.07 | 0.07 |  |

Public message This query needs admin review before an answer can be shown.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.


### capital_refund — plus

[Original post](https://www.reddit.com/r/IndiaTax/comments/1t2gov8/)

I export services to foreign clients, have no Indian customers, and bought a laptop and office chair for work. Can I get a cash refund of the GST input credit on those purchases?

Outcome `approved`, generation `validated_private_draft`, semantic check `passed`. Source categories icai_book. Query ID `2b87d672-4b9b-4c3f-982d-8eb260094c58`.

Review reasons none.

| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |
|---|---|---:|---:|---|
| guard.input | worker.query | 715.94 | 18.48 |  |
| worker.query | root | 15853.73 | 8.93 |  |
| nemo.input | guard.input | 697.46 | 23.93 |  |
| guard.internal._load | nemo.input | 0.10 | 0.10 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 661.55 | 661.55 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 666.67 | 4.97 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 668.94 | 2.27 |  |
| nemo.lightning_input | nemo.input | 673.43 | 4.49 |  |
| response.json_decode | guard.internal._nvidia_request | 0.15 | 0.15 |  |
| db.conversation_context | worker.query | 9.53 | 9.53 |  |
| retrieval.internal.route_question | worker.query | 0.82 | 0.82 |  |
| retrieval.total | worker.query | 1807.31 | 22.62 |  |
| bm25.search | retrieval.total | 66.58 | 33.74 |  |
| bm25.tokenize_score | bm25.search | 32.84 | 32.84 |  |
| jina.embed | retrieval.total | 69.40 | 3.35 |  |
| embedding.cache_and_encode | jina.embed | 66.05 | 66.05 |  |
| local.search | retrieval.total | 103.36 | 16.13 |  |
| vector.normalize_score_sort_hydrate | local.search | 87.23 | 7.13 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.69 | 0.69 |  |
| vector.cosine_scores | vector.namespace.icai_books | 0.98 | 0.98 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 2.24 | 0.70 |  |
| vector.sort_select | vector.namespace.icai_books | 0.23 | 0.23 |  |
| vector.hydrate | vector.namespace.icai_books | 0.33 | 0.33 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 75.10 | 46.20 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.35 | 0.35 |  |
| vector.sort_select | vector.namespace.notifications | 23.84 | 23.84 |  |
| vector.hydrate | vector.namespace.notifications | 4.71 | 4.71 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 2.07 | 2.07 |  |
| retrieval.fusion | retrieval.total | 0.46 | 0.46 |  |
| jina.rerank | retrieval.total | 1445.02 | 45.04 |  |
| http.jina.rerank | jina.rerank | 1399.79 | 1399.79 | 200 |
| response.json_decode | jina.rerank | 0.19 | 0.19 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 6.38 | 6.38 |  |
| retrieval.pack_evidence | retrieval.total | 99.87 | 8.21 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 58.76 | 58.76 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 26.52 | 26.52 |  |
| db.job_current | worker.query | 17.77 | 17.77 |  |
| generation_and_verification | worker.query | 13248.14 | 11.90 |  |
| indierouter.draft | generation_and_verification | 5106.79 | 4.09 | GenerationError |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 5102.70 | 9.69 | GenerationError |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 1.19 | 1.19 |  |
| http.glm.chat | model.IndieRouterClient.construct_send_parse | 5091.82 | 5091.82 | ConnectTimeout |
| gemini.draft | generation_and_verification | 2665.62 | 2.68 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 2662.94 | 11.15 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 2.00 | 2.00 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 2649.61 | 2649.61 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.18 | 0.18 |  |
| answer.validate_answer | generation_and_verification | 1.70 | 1.70 |  |
| answer.render_answer | generation_and_verification | 0.13 | 0.13 |  |
| answer.risk_reasons | generation_and_verification | 0.83 | 0.83 |  |
| answer.claims_for_check | generation_and_verification | 0.07 | 0.07 |  |
| gemini.grounding | generation_and_verification | 5460.53 | 5.05 |  |
| model.GeminiClient.construct_send_parse | gemini.grounding | 5455.48 | 5.02 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.34 | 0.34 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 5449.97 | 5449.97 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.15 | 0.15 |  |
| answer.checked_verdict | generation_and_verification | 0.22 | 0.22 |  |
| answer.risk_reasons | generation_and_verification | 0.35 | 0.35 |  |
| guard.internal._load | nemo.output | 0.13 | 0.13 |  |
| nemo.output | guard.output | 25.75 | 25.62 |  |
| guard.output | worker.query | 26.15 | 0.40 |  |
| store.finish | worker.query | 18.54 | 0.46 |  |
| db.finish | store.finish | 18.08 | 16.81 |  |
| answer.validate_answer | db.finish | 1.09 | 1.09 |  |
| answer.render_answer | db.finish | 0.18 | 0.18 |  |
| gst.delivery | worker.query | 0.60 | 0.60 |  |

A released answer was received. Its text is retained only in the local temporary metric artifact; this report records latency and outcome without publishing source-derived answer text.

The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.

## Coverage limits

The harness adds nested spans for SQL access, conversation routing, notification selection, BM25 scoring, embedding cache/remote decode, local namespace scoring/sorting/hydration, model capacity wait, HTTP request/response JSON decoding, answer schema/quote validation, risk checking and persistence. Framework internal methods, SQLite lock/commit internals, tokenizer internals, per-request DNS/TCP/TLS and provider-private processing remain unattributed. No fabricated values are supplied for those operations. A failed, refused, clarifying or reviewed result is a terminal outcome, not a successful verified answer.
