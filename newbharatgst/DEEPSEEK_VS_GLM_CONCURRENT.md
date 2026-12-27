# DeepSeek versus GLM — same concurrent Reddit questions

Five users submitted the same five paraphrased Reddit questions together. Three accounts were Plus and two were Pro. Each worker-count run used a newly started Uvicorn/FastAPI server and temporary accounts/database. Startup readiness preceded submissions. Actual Jina, NVIDIA and answer-model requests were used. Gemini stayed configured as backup. No production conversations or vector indexes were changed.

These are small observational runs at different times. Query embeddings are cached in the DeepSeek runs, transport/provider load varies, extra guardrail instrumentation adds overhead, and model outcomes can change which stages execute. Differences are not a controlled causal estimate of model quality or speed. Baseline GLM attempts all timed out, so GLM-labelled generation durations include timeout plus Gemini fallback. The client polls results every 100 ms; this measures API-to-terminal-result rather than browser paint/SSE delivery.

The [historical GLM report](LIVE_CONCURRENT_REDDIT.md) retains its original complete nested trace tables. The [guardrail explanation](INPUT_GUARDRAIL_EXPLAINED.md) describes the new input subspans, cold/warm split and safe log samples.

## Five users with 2 workers

Burst elapsed changed from 38.722 s to 21.228 s. Observed burst elapsed difference 45.2% lower; outcome/cache/provider differences prevent a pure model-speed inference. Startup was 21.604 s versus 19.517 s and is excluded from the burst.

| Case | GLM path total s | DeepSeek total s | GLM outcome | DeepSeek outcome |
|---|---:|---:|---|---|
| composition (plus) | 33.139 | 6.116 | pending_review | clarification_required |
| advance (pro) | 23.471 | 21.218 | approved | approved |
| reverse_charge (plus) | 37.150 | 9.942 | pending_review | pending_review |
| inverted_refund (pro) | 38.677 | 14.079 | pending_review | pending_review |
| capital_refund (plus) | 32.897 | 13.571 | approved | clarification_required |

### composition

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1naw3oi/)

My sweets and namkeen shop has annual turnover around Rs 35 lakh and is registered under composition. I pay GST on materials without input credit and mostly sell to walk-in customers. Can I cancel registration, or should I stay registered?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.091 | 0.117 |
| Queue wait | 23.369 | 0.116 |
| Input guardrail | 0.816 | 1.034 |
| BM25 | 0.016 | 0.015 |
| Query embedding/cache | 4.328 | 0.016 |
| Exact local vector search | 0.016 | 0.031 |
| RRF | 0.000 | 0.016 |
| Jina rerank | 1.031 | 2.468 |
| Retrieval inclusive | 5.438 | 2.656 |
| Draft inclusive of capacity/fallback | 1.765 | 2.062 |
| Semantic verification | 1.453 | not called |
| Model capacity wait | 0.001 | 0.000 |
| NVIDIA guard HTTP | 0.786 | 0.658 |
| Evidence packing | 0.054 | 0.093 |
| Output guardrail | 0.039 | 0.029 |
| Result persistence | 0.070 | 0.023 |
| Worker inclusive | 9.547 | 5.828 |
| Submit to terminal result | 33.139 | 6.116 |

DeepSeek review reasons none.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| worker.query | root | 5851.78 | 7.43 |  |
| nemo.input | guard.input | 1020.30 | 9.16 |  |
| guard.input | worker.query | 1033.58 | 13.28 |  |
| nemo.status_import | nemo.input | 0.10 | 0.10 |  |
| nemo.lock_wait | nemo.input | 0.11 | 0.11 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.12 | 0.12 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 1004.17 | 26.76 |  |
| nemo.event_loop_run.input | nemo.input | 1010.79 | 6.50 |  |
| nemo.pii_mask | nemo.check_async.input | 0.22 | 0.22 |  |
| nemo.input_policy_action | nemo.check_async.input | 977.19 | 0.44 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 657.63 | 657.63 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 666.33 | 8.12 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 973.43 | 307.10 |  |
| nemo.lightning_input | nemo.input_policy_action | 976.75 | 3.32 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.22 | 0.22 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.58 | 0.36 |  |
| nemo.interpret_result | nemo.input | 0.14 | 0.14 |  |
| db.conversation_context | worker.query | 2.21 | 2.21 |  |
| retrieval.internal.route_question | worker.query | 0.58 | 0.58 |  |
| retrieval.total | worker.query | 2663.21 | 39.90 |  |
| bm25.search | retrieval.total | 12.83 | 1.84 |  |
| bm25.tokenize_score | bm25.search | 10.99 | 10.99 |  |
| jina.embed | retrieval.total | 10.28 | 1.28 |  |
| embedding.cache_and_encode | jina.embed | 9.00 | 9.00 |  |
| vector.normalize_score_sort_hydrate | local.search | 24.20 | 3.20 |  |
| local.search | retrieval.total | 25.84 | 1.64 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 1.12 | 1.12 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 8.52 | 1.65 |  |
| vector.cosine_scores | vector.namespace.icai_books | 2.46 | 2.46 |  |
| vector.sort_select | vector.namespace.icai_books | 4.06 | 4.06 |  |
| vector.hydrate | vector.namespace.icai_books | 0.35 | 0.35 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.43 | 0.43 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 10.28 | 6.02 |  |
| vector.sort_select | vector.namespace.notifications | 1.91 | 1.91 |  |
| vector.hydrate | vector.namespace.notifications | 1.92 | 1.92 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 1.08 | 1.08 |  |
| retrieval.fusion | retrieval.total | 2.23 | 2.23 |  |
| jina.rerank | retrieval.total | 2479.61 | 35.20 |  |
| http.jina.rerank | jina.rerank | 2444.22 | 2444.22 | 200 |
| response.json_decode | jina.rerank | 0.19 | 0.19 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 10.30 | 10.30 |  |
| retrieval.pack_evidence | retrieval.total | 92.52 | 3.33 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 52.26 | 52.26 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 26.63 | 26.63 |  |
| db.job_current | worker.query | 17.64 | 17.64 |  |
| generation_and_verification | worker.query | 2074.24 | 10.05 |  |
| indierouter.draft | generation_and_verification | 2063.61 | 15.87 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 2047.74 | 5.74 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.22 | 0.22 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 2041.63 | 2041.63 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.15 | 0.15 |  |
| answer.validate_answer | generation_and_verification | 0.58 | 0.58 |  |
| nemo.status_import | nemo.output | 0.09 | 0.09 |  |
| nemo.output | guard.output | 29.14 | 1.59 |  |
| guard.output | worker.query | 29.42 | 0.28 |  |
| nemo.lock_wait | nemo.output | 0.44 | 0.44 |  |
| nemo.event_loop_run.output | nemo.output | 26.85 | 2.35 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.13 | 0.13 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 24.37 | 24.37 |  |
| nemo.interpret_result | nemo.output | 0.17 | 0.17 |  |
| db.finish | store.finish | 23.01 | 22.75 |  |
| store.finish | worker.query | 23.38 | 0.37 |  |
| answer.validate_answer | db.finish | 0.26 | 0.26 |  |
| gst.delivery | worker.query | 0.09 | 0.09 |  |

### advance

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1aguzmb/)

I am a freelancer receiving an advance for services before completing the project or issuing the final invoice. When does GST become payable on the advance, and what document should I issue?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.107 | 0.181 |
| Queue wait | 0.095 | 13.542 |
| Input guardrail | 1.001 | 0.578 |
| BM25 | 0.031 | 0.015 |
| Query embedding/cache | 0.891 | 0.000 |
| Exact local vector search | 0.031 | 0.016 |
| RRF | 0.000 | 0.000 |
| Jina rerank | 1.172 | 0.844 |
| Retrieval inclusive | 2.250 | 1.031 |
| Draft inclusive of capacity/fallback | 18.562 | 4.985 |
| Semantic verification | 1.344 | 0.906 |
| Model capacity wait | 0.001 | 0.001 |
| NVIDIA guard HTTP | 0.814 | 0.559 |
| Evidence packing | 0.119 | 0.163 |
| Output guardrail | 0.017 | 0.035 |
| Result persistence | 0.047 | 0.022 |
| Worker inclusive | 23.204 | 7.563 |
| Submit to terminal result | 23.471 | 21.218 |

DeepSeek review reasons none.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| nemo.input | guard.input | 578.30 | 0.42 |  |
| guard.input | worker.query | 578.49 | 0.19 |  |
| worker.query | root | 7588.57 | 2.56 |  |
| nemo.status_import | nemo.input | 0.06 | 0.06 |  |
| nemo.lock_wait | nemo.input | 0.05 | 0.05 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.08 | 0.08 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 577.16 | 14.33 |  |
| nemo.event_loop_run.input | nemo.input | 577.71 | 0.47 |  |
| nemo.pii_mask | nemo.check_async.input | 0.22 | 0.22 |  |
| nemo.lightning_input | nemo.input_policy_action | 562.36 | 0.45 |  |
| nemo.input_policy_action | nemo.check_async.input | 562.61 | 0.25 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 558.99 | 558.99 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 561.46 | 2.13 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 561.91 | 0.45 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.11 | 0.11 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.34 | 0.23 |  |
| nemo.interpret_result | nemo.input | 0.06 | 0.06 |  |
| db.conversation_context | worker.query | 0.64 | 0.64 |  |
| retrieval.internal.route_question | worker.query | 0.09 | 0.09 |  |
| retrieval.total | worker.query | 1042.99 | 10.74 |  |
| bm25.tokenize_score | bm25.search | 18.10 | 18.10 |  |
| bm25.search | retrieval.total | 20.41 | 2.31 |  |
| embedding.cache_and_encode | jina.embed | 1.99 | 1.99 |  |
| jina.embed | retrieval.total | 2.35 | 0.36 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.16 | 0.16 |  |
| vector.cosine_scores | vector.namespace.icai_books | 0.84 | 0.84 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 1.83 | 0.53 |  |
| vector.normalize_score_sort_hydrate | local.search | 8.30 | 0.63 |  |
| local.search | retrieval.total | 8.50 | 0.20 |  |
| vector.sort_select | vector.namespace.icai_books | 0.21 | 0.21 |  |
| vector.hydrate | vector.namespace.icai_books | 0.25 | 0.25 |  |
| vector.cosine_scores | vector.namespace.firm_books | 1.60 | 1.60 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 3.22 | 0.66 |  |
| vector.sort_select | vector.namespace.firm_books | 0.64 | 0.64 |  |
| vector.hydrate | vector.namespace.firm_books | 0.32 | 0.32 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.34 | 0.34 |  |
| vector.sort_select | vector.namespace.notifications | 0.16 | 0.16 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 2.31 | 0.65 |  |
| vector.hydrate | vector.namespace.notifications | 1.16 | 1.16 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.15 | 0.15 |  |
| retrieval.fusion | retrieval.total | 0.46 | 0.46 |  |
| jina.rerank | retrieval.total | 837.26 | 27.05 |  |
| http.jina.rerank | jina.rerank | 810.05 | 810.05 | 200 |
| response.json_decode | jina.rerank | 0.16 | 0.16 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 5.00 | 5.00 |  |
| retrieval.pack_evidence | retrieval.total | 163.27 | 0.97 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 145.85 | 145.85 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 11.45 | 11.45 |  |
| db.job_current | worker.query | 4.62 | 4.62 |  |
| generation_and_verification | worker.query | 5902.90 | 8.92 |  |
| indierouter.draft | generation_and_verification | 4983.26 | 2.90 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 4980.36 | 7.22 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.83 | 0.83 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 4972.11 | 4972.11 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.20 | 0.20 |  |
| answer.validate_answer | generation_and_verification | 1.62 | 1.62 |  |
| answer.render_answer | generation_and_verification | 0.21 | 0.21 |  |
| answer.risk_reasons | generation_and_verification | 0.49 | 0.49 |  |
| answer.claims_for_check | generation_and_verification | 0.16 | 0.16 |  |
| indierouter.grounding | generation_and_verification | 900.81 | 2.02 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.grounding | 898.79 | 7.18 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.26 | 0.26 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 891.10 | 891.10 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.25 | 0.25 |  |
| answer.checked_verdict | generation_and_verification | 0.42 | 0.42 |  |
| answer.risk_reasons | generation_and_verification | 7.01 | 7.01 |  |
| guard.output | worker.query | 34.61 | 0.37 |  |
| nemo.status_import | nemo.output | 0.13 | 0.13 |  |
| nemo.lock_wait | nemo.output | 0.12 | 0.12 |  |
| nemo.event_loop_run.output | nemo.output | 33.08 | 1.25 |  |
| nemo.output | guard.output | 34.24 | 0.81 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.21 | 0.21 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 31.62 | 31.62 |  |
| nemo.interpret_result | nemo.output | 0.10 | 0.10 |  |
| db.finish | store.finish | 21.20 | 19.43 |  |
| store.finish | worker.query | 21.57 | 0.37 |  |
| answer.validate_answer | db.finish | 1.60 | 1.60 |  |
| answer.render_answer | db.finish | 0.17 | 0.17 |  |
| gst.delivery | worker.query | 0.10 | 0.10 |  |

### reverse_charge

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/17wk53i/)

I paid GST to a supplier, but the purchase invoice wrongly marks the supply as liable to reverse charge and the liability appears in my return. Do I also need to pay reverse-charge GST, and how should I correct this?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.138 | 0.074 |
| Queue wait | 33.013 | 0.108 |
| Input guardrail | 0.549 | 0.704 |
| BM25 | 0.032 | 0.016 |
| Query embedding/cache | 0.703 | 0.031 |
| Exact local vector search | 0.015 | 0.016 |
| RRF | 0.000 | 0.000 |
| Jina rerank | 1.157 | 6.782 |
| Retrieval inclusive | 2.016 | 6.953 |
| Draft inclusive of capacity/fallback | 1.375 | 1.750 |
| Semantic verification | not called | not called |
| Model capacity wait | 0.000 | 0.001 |
| NVIDIA guard HTTP | 0.493 | 0.667 |
| Evidence packing | 0.116 | 0.074 |
| Output guardrail | not called | not called |
| Result persistence | 0.049 | 0.014 |
| Worker inclusive | 3.984 | 9.750 |
| Submit to terminal result | 37.150 | 9.942 |

DeepSeek review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `model_requires_human_resolution`, `documentary_support_incomplete`, `explicit_admin_approval_required`, `generation_insufficient_evidence`.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| worker.query | root | 9771.59 | 8.95 |  |
| nemo.status_import | nemo.input | 0.13 | 0.13 |  |
| nemo.lock_wait | nemo.input | 0.12 | 0.12 |  |
| nemo.input | guard.input | 703.36 | 2.75 |  |
| guard.input | worker.query | 703.67 | 0.31 |  |
| nemo.event_loop_run.input | nemo.input | 700.20 | 4.14 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.17 | 0.17 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 695.89 | 23.74 |  |
| nemo.pii_mask | nemo.check_async.input | 0.30 | 0.30 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 670.86 | 1.32 |  |
| nemo.lightning_input | nemo.input_policy_action | 671.35 | 0.49 |  |
| nemo.input_policy_action | nemo.check_async.input | 671.85 | 0.50 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 666.51 | 666.51 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 669.54 | 2.65 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.14 | 0.14 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.38 | 0.24 |  |
| nemo.interpret_result | nemo.input | 0.16 | 0.16 |  |
| db.conversation_context | worker.query | 316.21 | 316.21 |  |
| retrieval.internal.route_question | worker.query | 20.03 | 20.03 |  |
| retrieval.total | worker.query | 6944.32 | 15.95 |  |
| bm25.search | retrieval.total | 19.58 | 6.29 |  |
| bm25.tokenize_score | bm25.search | 13.29 | 13.29 |  |
| jina.embed | retrieval.total | 24.61 | 2.26 |  |
| embedding.cache_and_encode | jina.embed | 22.35 | 22.35 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.92 | 0.92 |  |
| vector.normalize_score_sort_hydrate | local.search | 26.92 | 4.72 |  |
| local.search | retrieval.total | 28.62 | 1.70 |  |
| vector.cosine_scores | vector.namespace.icai_books | 4.21 | 4.21 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 10.56 | 2.44 |  |
| vector.sort_select | vector.namespace.icai_books | 3.51 | 3.51 |  |
| vector.hydrate | vector.namespace.icai_books | 0.40 | 0.40 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.37 | 0.37 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 8.59 | 1.71 |  |
| vector.sort_select | vector.namespace.notifications | 3.22 | 3.22 |  |
| vector.hydrate | vector.namespace.notifications | 3.29 | 3.29 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 2.13 | 2.13 |  |
| retrieval.fusion | retrieval.total | 1.06 | 1.06 |  |
| jina.rerank | retrieval.total | 6780.08 | 33.82 |  |
| http.jina.rerank | jina.rerank | 6746.10 | 6746.10 | 200 |
| response.json_decode | jina.rerank | 0.16 | 0.16 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 5.83 | 5.83 |  |
| retrieval.pack_evidence | retrieval.total | 74.42 | 2.46 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 47.29 | 47.29 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 18.84 | 18.84 |  |
| db.job_current | worker.query | 6.85 | 6.85 |  |
| generation_and_verification | worker.query | 1757.03 | 11.02 |  |
| indierouter.draft | generation_and_verification | 1745.75 | 2.47 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 1743.28 | 8.24 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.60 | 0.60 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 1734.25 | 1734.25 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.19 | 0.19 |  |
| answer.validate_answer | generation_and_verification | 0.26 | 0.26 |  |
| db.finish | store.finish | 13.83 | 13.83 |  |
| store.finish | worker.query | 14.41 | 0.58 |  |
| gst.delivery | worker.query | 0.12 | 0.12 |  |

### inverted_refund

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1hn631l/)

I run an online garment business with 5% output GST and pay 18% GST on Meta and Google advertising. Input credit from advertising keeps accumulating. Can the unused input-service credit be refunded under the inverted duty structure?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.184 | 0.144 |
| Queue wait | 32.803 | 6.013 |
| Input guardrail | 0.678 | 0.536 |
| BM25 | 0.063 | 0.047 |
| Query embedding/cache | 0.812 | 0.016 |
| Exact local vector search | 0.063 | 0.015 |
| RRF | 0.000 | 0.000 |
| Jina rerank | 0.890 | 1.047 |
| Retrieval inclusive | 1.969 | 1.234 |
| Draft inclusive of capacity/fallback | 2.984 | 6.156 |
| Semantic verification | not called | not called |
| Model capacity wait | 0.000 | 0.001 |
| NVIDIA guard HTTP | 0.646 | 0.502 |
| Evidence packing | 0.133 | 0.118 |
| Output guardrail | 0.056 | 0.018 |
| Result persistence | 0.057 | 0.017 |
| Worker inclusive | 5.750 | 7.985 |
| Submit to terminal result | 38.677 | 14.079 |

DeepSeek review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `source_conflict`, `uncertain`, `firm_source_attribution_required`, `explicit_admin_approval_required`, `generation_validated_private_draft`.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| worker.query | root | 7999.44 | 3.32 |  |
| nemo.status_import | nemo.input | 0.10 | 0.10 |  |
| nemo.lock_wait | nemo.input | 0.09 | 0.09 |  |
| nemo.event_loop_run.input | nemo.input | 533.55 | 2.71 |  |
| nemo.input | guard.input | 535.76 | 1.87 |  |
| guard.input | worker.query | 536.04 | 0.28 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.16 | 0.16 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 530.68 | 23.74 |  |
| nemo.pii_mask | nemo.check_async.input | 0.26 | 0.26 |  |
| nemo.lightning_input | nemo.input_policy_action | 506.29 | 0.81 |  |
| nemo.input_policy_action | nemo.check_async.input | 506.68 | 0.39 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 501.70 | 501.70 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 505.01 | 2.90 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 505.48 | 0.47 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.14 | 0.14 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.41 | 0.27 |  |
| nemo.interpret_result | nemo.input | 0.15 | 0.15 |  |
| db.conversation_context | worker.query | 1.29 | 1.29 |  |
| retrieval.internal.route_question | worker.query | 0.16 | 0.16 |  |
| retrieval.total | worker.query | 1250.69 | 16.13 |  |
| bm25.tokenize_score | bm25.search | 38.45 | 38.45 |  |
| bm25.search | retrieval.total | 47.25 | 8.80 |  |
| jina.embed | retrieval.total | 8.46 | 1.58 |  |
| embedding.cache_and_encode | jina.embed | 6.88 | 6.88 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.18 | 0.18 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 2.54 | 0.63 |  |
| vector.normalize_score_sort_hydrate | local.search | 17.13 | 1.36 |  |
| local.search | retrieval.total | 17.43 | 0.30 |  |
| vector.cosine_scores | vector.namespace.icai_books | 1.35 | 1.35 |  |
| vector.sort_select | vector.namespace.icai_books | 0.24 | 0.24 |  |
| vector.hydrate | vector.namespace.icai_books | 0.32 | 0.32 |  |
| vector.cosine_scores | vector.namespace.firm_books | 5.46 | 5.46 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 6.82 | 0.66 |  |
| vector.sort_select | vector.namespace.firm_books | 0.40 | 0.40 |  |
| vector.hydrate | vector.namespace.firm_books | 0.30 | 0.30 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.37 | 0.37 |  |
| vector.sort_select | vector.namespace.notifications | 0.16 | 0.16 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 6.02 | 2.75 |  |
| vector.hydrate | vector.namespace.notifications | 2.74 | 2.74 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.21 | 0.21 |  |
| retrieval.fusion | retrieval.total | 0.88 | 0.88 |  |
| jina.rerank | retrieval.total | 1042.79 | 22.49 |  |
| http.jina.rerank | jina.rerank | 1020.14 | 1020.14 | 200 |
| response.json_decode | jina.rerank | 0.16 | 0.16 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 7.08 | 7.08 |  |
| retrieval.pack_evidence | retrieval.total | 117.75 | 3.66 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 78.90 | 78.90 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 28.11 | 28.11 |  |
| db.job_current | worker.query | 17.74 | 17.74 |  |
| generation_and_verification | worker.query | 6155.75 | 8.34 |  |
| indierouter.draft | generation_and_verification | 6144.15 | 3.77 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 6140.38 | 7.35 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.56 | 0.56 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 6132.27 | 6132.27 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.20 | 0.20 |  |
| answer.validate_answer | generation_and_verification | 1.89 | 1.89 |  |
| answer.render_answer | generation_and_verification | 0.13 | 0.13 |  |
| answer.risk_reasons | generation_and_verification | 1.24 | 1.24 |  |
| guard.output | worker.query | 17.86 | 0.15 |  |
| nemo.status_import | nemo.output | 0.06 | 0.06 |  |
| nemo.lock_wait | nemo.output | 0.05 | 0.05 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.08 | 0.08 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 16.38 | 16.38 |  |
| nemo.event_loop_run.output | nemo.output | 17.00 | 0.54 |  |
| nemo.output | guard.output | 17.71 | 0.53 |  |
| nemo.interpret_result | nemo.output | 0.07 | 0.07 |  |
| db.finish | store.finish | 16.25 | 16.25 |  |
| store.finish | worker.query | 16.51 | 0.26 |  |
| gst.delivery | worker.query | 0.08 | 0.08 |  |

### capital_refund

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1t2gov8/)

I export services to foreign clients, have no Indian customers, and bought a laptop and office chair for work. Can I get a cash refund of the GST input credit on those purchases?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.074 | 0.121 |
| Queue wait | 0.129 | 9.900 |
| Input guardrail | 0.525 | 0.523 |
| BM25 | 0.016 | 0.016 |
| Query embedding/cache | 0.969 | 0.016 |
| Exact local vector search | 0.031 | 0.015 |
| RRF | 0.000 | 0.000 |
| Jina rerank | 6.609 | 1.094 |
| Retrieval inclusive | 7.734 | 1.204 |
| Draft inclusive of capacity/fallback | 22.828 | 1.843 |
| Semantic verification | 1.469 | not called |
| Model capacity wait | 0.001 | 0.006 |
| NVIDIA guard HTTP | 0.500 | 0.491 |
| Evidence packing | 0.088 | 0.061 |
| Output guardrail | 0.026 | 0.017 |
| Result persistence | 0.036 | 0.017 |
| Worker inclusive | 32.625 | 3.578 |
| Submit to terminal result | 32.897 | 13.571 |

DeepSeek review reasons none.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| nemo.status_import | nemo.input | 0.16 | 0.16 |  |
| nemo.input | guard.input | 522.36 | 1.25 |  |
| guard.input | worker.query | 522.65 | 0.29 |  |
| worker.query | root | 3598.36 | 2.51 |  |
| nemo.lock_wait | nemo.input | 0.14 | 0.14 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.10 | 0.10 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 516.29 | 20.39 |  |
| nemo.event_loop_run.input | nemo.input | 520.69 | 4.30 |  |
| nemo.pii_mask | nemo.check_async.input | 0.41 | 0.41 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 494.62 | 0.47 |  |
| nemo.lightning_input | nemo.input_policy_action | 494.98 | 0.36 |  |
| nemo.input_policy_action | nemo.check_async.input | 495.49 | 0.51 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 490.77 | 490.77 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 494.15 | 2.96 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.14 | 0.14 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.42 | 0.28 |  |
| nemo.interpret_result | nemo.input | 0.12 | 0.12 |  |
| db.conversation_context | worker.query | 0.83 | 0.83 |  |
| retrieval.internal.route_question | worker.query | 0.24 | 0.24 |  |
| retrieval.total | worker.query | 1196.48 | 10.03 |  |
| bm25.tokenize_score | bm25.search | 13.11 | 13.11 |  |
| bm25.search | retrieval.total | 15.00 | 1.89 |  |
| embedding.cache_and_encode | jina.embed | 10.59 | 10.59 |  |
| jina.embed | retrieval.total | 11.13 | 0.54 |  |
| local.search | retrieval.total | 7.69 | 0.35 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.35 | 0.35 |  |
| vector.normalize_score_sort_hydrate | local.search | 7.34 | 0.87 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 3.31 | 1.71 |  |
| vector.cosine_scores | vector.namespace.icai_books | 1.05 | 1.05 |  |
| vector.sort_select | vector.namespace.icai_books | 0.22 | 0.22 |  |
| vector.hydrate | vector.namespace.icai_books | 0.33 | 0.33 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.49 | 0.49 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 2.67 | 0.64 |  |
| vector.sort_select | vector.namespace.notifications | 0.17 | 0.17 |  |
| vector.hydrate | vector.namespace.notifications | 1.37 | 1.37 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.14 | 0.14 |  |
| retrieval.fusion | retrieval.total | 0.45 | 0.45 |  |
| jina.rerank | retrieval.total | 1090.73 | 28.67 |  |
| http.jina.rerank | jina.rerank | 1061.85 | 1061.85 | 200 |
| response.json_decode | jina.rerank | 0.21 | 0.21 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 7.35 | 7.35 |  |
| retrieval.pack_evidence | retrieval.total | 61.45 | 0.85 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 39.12 | 39.12 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 14.13 | 14.13 |  |
| db.job_current | worker.query | 6.13 | 6.13 |  |
| generation_and_verification | worker.query | 1834.67 | 4.98 |  |
| indierouter.draft | generation_and_verification | 1829.54 | 3.01 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 1826.53 | 8.72 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 5.69 | 5.69 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 1812.00 | 1812.00 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.12 | 0.12 |  |
| answer.validate_answer | generation_and_verification | 0.15 | 0.15 |  |
| nemo.status_import | nemo.output | 0.06 | 0.06 |  |
| nemo.lock_wait | nemo.output | 0.05 | 0.05 |  |
| nemo.output | guard.output | 17.15 | 0.65 |  |
| guard.output | worker.query | 17.38 | 0.23 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.07 | 0.07 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 15.47 | 15.47 |  |
| nemo.event_loop_run.output | nemo.output | 16.25 | 0.71 |  |
| nemo.interpret_result | nemo.output | 0.14 | 0.14 |  |
| db.finish | store.finish | 16.85 | 16.51 |  |
| store.finish | worker.query | 17.26 | 0.41 |  |
| answer.validate_answer | db.finish | 0.34 | 0.34 |  |
| gst.delivery | worker.query | 0.21 | 0.21 |  |
## Five users with 4 workers

Burst elapsed changed from 29.193 s to 15.646 s. Observed burst elapsed difference 46.4% lower; outcome/cache/provider differences prevent a pure model-speed inference. Startup was 42.308 s versus 24.711 s and is excluded from the burst.

| Case | GLM path total s | DeepSeek total s | GLM outcome | DeepSeek outcome |
|---|---:|---:|---|---|
| composition (plus) | 27.562 | 13.512 | pending_review | clarification_required |
| advance (pro) | 29.178 | 12.812 | approved | approved |
| reverse_charge (plus) | 20.439 | 12.400 | pending_review | clarification_required |
| inverted_refund (pro) | 25.489 | 10.432 | pending_review | pending_review |
| capital_refund (plus) | 16.091 | 15.627 | approved | clarification_required |

### composition

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1naw3oi/)

My sweets and namkeen shop has annual turnover around Rs 35 lakh and is registered under composition. I pay GST on materials without input credit and mostly sell to walk-in customers. Can I cancel registration, or should I stay registered?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.092 | 0.248 |
| Queue wait | 0.108 | 10.333 |
| Input guardrail | 0.691 | 0.683 |
| BM25 | 0.016 | 0.000 |
| Query embedding/cache | 0.000 | 0.000 |
| Exact local vector search | 0.141 | 0.015 |
| RRF | 0.000 | 0.000 |
| Jina rerank | 1.500 | 1.094 |
| Retrieval inclusive | 1.782 | 1.187 |
| Draft inclusive of capacity/fallback | 21.672 | 1.109 |
| Semantic verification | 3.063 | not called |
| Model capacity wait | 1.017 | 0.000 |
| NVIDIA guard HTTP | 0.658 | 0.661 |
| Evidence packing | 0.116 | 0.053 |
| Output guardrail | 0.024 | 0.019 |
| Result persistence | 0.016 | 0.043 |
| Worker inclusive | 27.313 | 3.016 |
| Submit to terminal result | 27.562 | 13.512 |

DeepSeek review reasons none.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| nemo.status_import | nemo.input | 0.06 | 0.06 |  |
| nemo.input | guard.input | 682.73 | 0.41 |  |
| guard.input | worker.query | 682.87 | 0.14 |  |
| worker.query | root | 3066.39 | 4.18 |  |
| nemo.lock_wait | nemo.input | 0.06 | 0.06 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.05 | 0.05 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 681.41 | 12.49 |  |
| nemo.event_loop_run.input | nemo.input | 682.15 | 0.69 |  |
| nemo.pii_mask | nemo.check_async.input | 0.25 | 0.25 |  |
| nemo.lightning_input | nemo.input_policy_action | 668.27 | 2.57 |  |
| nemo.input_policy_action | nemo.check_async.input | 668.67 | 0.40 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 660.56 | 660.56 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 664.29 | 3.25 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 665.70 | 1.41 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.12 | 0.12 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.48 | 0.36 |  |
| nemo.interpret_result | nemo.input | 0.05 | 0.05 |  |
| db.conversation_context | worker.query | 0.80 | 0.80 |  |
| retrieval.internal.route_question | worker.query | 0.08 | 0.08 |  |
| retrieval.total | worker.query | 1192.96 | 22.09 |  |
| bm25.tokenize_score | bm25.search | 6.46 | 6.46 |  |
| bm25.search | retrieval.total | 7.24 | 0.78 |  |
| embedding.cache_and_encode | jina.embed | 3.58 | 3.58 |  |
| jina.embed | retrieval.total | 3.87 | 0.29 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.39 | 0.39 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 1.45 | 0.45 |  |
| vector.normalize_score_sort_hydrate | local.search | 5.30 | 0.35 |  |
| local.search | retrieval.total | 5.53 | 0.23 |  |
| vector.cosine_scores | vector.namespace.icai_books | 0.44 | 0.44 |  |
| vector.sort_select | vector.namespace.icai_books | 0.18 | 0.18 |  |
| vector.hydrate | vector.namespace.icai_books | 0.38 | 0.38 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.56 | 0.56 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 2.95 | 0.63 |  |
| vector.sort_select | vector.namespace.notifications | 0.09 | 0.09 |  |
| vector.hydrate | vector.namespace.notifications | 1.67 | 1.67 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.16 | 0.16 |  |
| retrieval.fusion | retrieval.total | 0.29 | 0.29 |  |
| jina.rerank | retrieval.total | 1100.96 | 16.27 |  |
| http.jina.rerank | jina.rerank | 1084.15 | 1084.15 | 200 |
| response.json_decode | jina.rerank | 0.54 | 0.54 |  |
| retrieval.pack_evidence | retrieval.total | 52.98 | 4.58 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 5.22 | 5.22 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 33.13 | 33.13 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 10.05 | 10.05 |  |
| db.job_current | worker.query | 5.93 | 5.93 |  |
| generation_and_verification | worker.query | 1117.98 | 3.69 |  |
| indierouter.draft | generation_and_verification | 1114.13 | 1.49 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 1112.64 | 3.35 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.08 | 0.08 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 1109.07 | 1109.07 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.14 | 0.14 |  |
| answer.validate_answer | generation_and_verification | 0.16 | 0.16 |  |
| nemo.status_import | nemo.output | 0.07 | 0.07 |  |
| nemo.lock_wait | nemo.output | 0.07 | 0.07 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.08 | 0.08 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 17.17 | 17.17 |  |
| nemo.event_loop_run.output | nemo.output | 17.79 | 0.54 |  |
| nemo.output | guard.output | 18.55 | 0.52 |  |
| guard.output | worker.query | 18.76 | 0.21 |  |
| nemo.interpret_result | nemo.output | 0.10 | 0.10 |  |
| db.finish | store.finish | 42.50 | 42.30 |  |
| store.finish | worker.query | 42.77 | 0.27 |  |
| answer.validate_answer | db.finish | 0.20 | 0.20 |  |
| gst.delivery | worker.query | 0.06 | 0.06 |  |

### advance

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1aguzmb/)

I am a freelancer receiving an advance for services before completing the project or issuing the final invoice. When does GST become payable on the advance, and what document should I issue?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.130 | 0.156 |
| Queue wait | 0.122 | 0.119 |
| Input guardrail | 0.748 | 1.203 |
| BM25 | 0.078 | 0.062 |
| Query embedding/cache | 0.062 | 0.063 |
| Exact local vector search | 0.047 | 0.031 |
| RRF | 0.000 | 0.000 |
| Jina rerank | 6.063 | 1.672 |
| Retrieval inclusive | 6.421 | 2.093 |
| Draft inclusive of capacity/fallback | 19.953 | 7.735 |
| Semantic verification | 1.765 | 1.421 |
| Model capacity wait | 11.948 | 0.001 |
| NVIDIA guard HTTP | 0.690 | 1.152 |
| Evidence packing | 0.163 | 0.260 |
| Output guardrail | 0.029 | 0.014 |
| Result persistence | 0.029 | 0.021 |
| Worker inclusive | 28.969 | 12.562 |
| Submit to terminal result | 29.178 | 12.812 |

DeepSeek review reasons none.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| nemo.input | guard.input | 1201.92 | 2.88 |  |
| guard.input | worker.query | 1203.34 | 1.42 |  |
| worker.query | root | 12581.86 | 35.69 |  |
| nemo.status_import | nemo.input | 0.31 | 0.31 |  |
| nemo.lock_wait | nemo.input | 0.12 | 0.12 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.93 | 0.93 |  |
| nemo.event_loop_run.input | nemo.input | 1197.05 | 4.90 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 1191.22 | 20.37 |  |
| nemo.pii_mask | nemo.check_async.input | 0.50 | 0.50 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 1151.73 | 1151.73 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 1164.71 | 5.39 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 1166.02 | 1.31 |  |
| nemo.lightning_input | nemo.input_policy_action | 1169.00 | 2.98 |  |
| nemo.input_policy_action | nemo.check_async.input | 1170.35 | 1.35 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 7.59 | 4.81 |  |
| response.json_decode | nemo.nvidia_response_decode | 2.78 | 2.78 |  |
| nemo.interpret_result | nemo.input | 1.56 | 1.56 |  |
| db.conversation_context | worker.query | 5.00 | 5.00 |  |
| retrieval.internal.route_question | worker.query | 3.34 | 3.34 |  |
| retrieval.total | worker.query | 2096.61 | 17.49 |  |
| bm25.search | retrieval.total | 50.61 | 14.77 |  |
| bm25.tokenize_score | bm25.search | 35.84 | 35.84 |  |
| jina.embed | retrieval.total | 69.13 | 6.94 |  |
| embedding.cache_and_encode | jina.embed | 62.19 | 62.19 |  |
| local.search | retrieval.total | 23.81 | 0.68 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 3.09 | 3.09 |  |
| vector.normalize_score_sort_hydrate | local.search | 23.13 | 1.57 |  |
| vector.cosine_scores | vector.namespace.icai_books | 1.54 | 1.54 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 7.33 | 2.96 |  |
| vector.sort_select | vector.namespace.icai_books | 2.21 | 2.21 |  |
| vector.hydrate | vector.namespace.icai_books | 0.62 | 0.62 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 5.37 | 2.80 |  |
| vector.cosine_scores | vector.namespace.firm_books | 0.93 | 0.93 |  |
| vector.sort_select | vector.namespace.firm_books | 0.90 | 0.90 |  |
| vector.hydrate | vector.namespace.firm_books | 0.74 | 0.74 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 5.57 | 1.29 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.36 | 0.36 |  |
| vector.sort_select | vector.namespace.notifications | 2.29 | 2.29 |  |
| vector.hydrate | vector.namespace.notifications | 1.63 | 1.63 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.20 | 0.20 |  |
| retrieval.fusion | retrieval.total | 0.37 | 0.37 |  |
| jina.rerank | retrieval.total | 1675.21 | 14.96 |  |
| http.jina.rerank | jina.rerank | 1660.16 | 1660.16 | 200 |
| response.json_decode | jina.rerank | 0.09 | 0.09 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 7.31 | 7.31 |  |
| retrieval.pack_evidence | retrieval.total | 259.99 | 1.43 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 235.59 | 235.59 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 15.66 | 15.66 |  |
| db.job_current | worker.query | 37.36 | 37.36 |  |
| generation_and_verification | worker.query | 9164.92 | 12.38 |  |
| indierouter.draft | generation_and_verification | 5095.99 | 16.51 | GenerationError |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 5079.48 | 5.90 | GenerationError |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.20 | 0.20 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 5073.38 | 5073.38 | ConnectTimeout |
| gemini.draft | generation_and_verification | 2637.75 | 3.48 |  |
| model.GeminiClient.construct_send_parse | gemini.draft | 2634.27 | 6.01 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 1.14 | 1.14 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 2626.97 | 2626.97 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.15 | 0.15 |  |
| answer.validate_answer | generation_and_verification | 0.72 | 0.72 |  |
| answer.render_answer | generation_and_verification | 0.19 | 0.19 |  |
| answer.risk_reasons | generation_and_verification | 0.21 | 0.21 |  |
| answer.claims_for_check | generation_and_verification | 0.05 | 0.05 |  |
| gemini.grounding | generation_and_verification | 1417.28 | 2.25 |  |
| model.GeminiClient.construct_send_parse | gemini.grounding | 1415.03 | 3.84 |  |
| provider.capacity_wait | model.GeminiClient.construct_send_parse | 0.13 | 0.13 |  |
| http.gemini.generate | model.GeminiClient.construct_send_parse | 1410.95 | 1410.95 | 200 |
| response.json_decode | model.GeminiClient.construct_send_parse | 0.11 | 0.11 |  |
| answer.checked_verdict | generation_and_verification | 0.19 | 0.19 |  |
| answer.risk_reasons | generation_and_verification | 0.16 | 0.16 |  |
| nemo.output | guard.output | 14.31 | 1.07 |  |
| guard.output | worker.query | 14.42 | 0.11 |  |
| nemo.status_import | nemo.output | 0.05 | 0.05 |  |
| nemo.lock_wait | nemo.output | 0.05 | 0.05 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.12 | 0.12 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 11.69 | 11.69 |  |
| nemo.event_loop_run.output | nemo.output | 13.08 | 1.27 |  |
| nemo.interpret_result | nemo.output | 0.06 | 0.06 |  |
| db.finish | store.finish | 20.86 | 20.31 |  |
| store.finish | worker.query | 21.09 | 0.23 |  |
| answer.validate_answer | db.finish | 0.47 | 0.47 |  |
| answer.render_answer | db.finish | 0.08 | 0.08 |  |
| gst.delivery | worker.query | 0.09 | 0.09 |  |

### reverse_charge

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/17wk53i/)

I paid GST to a supplier, but the purchase invoice wrongly marks the supply as liable to reverse charge and the liability appears in my return. Do I also need to pay reverse-charge GST, and how should I correct this?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.102 | 0.127 |
| Queue wait | 16.049 | 0.090 |
| Input guardrail | 1.516 | 1.069 |
| BM25 | 0.016 | 0.078 |
| Query embedding/cache | 0.000 | 0.000 |
| Exact local vector search | 0.015 | 0.062 |
| RRF | 0.000 | 0.000 |
| Jina rerank | 1.063 | 4.797 |
| Retrieval inclusive | 1.188 | 5.000 |
| Draft inclusive of capacity/fallback | 1.485 | 5.938 |
| Semantic verification | not called | not called |
| Model capacity wait | 0.001 | 3.995 |
| NVIDIA guard HTTP | 1.477 | 0.995 |
| Evidence packing | 0.103 | 0.055 |
| Output guardrail | not called | 0.048 |
| Result persistence | 0.024 | 0.058 |
| Worker inclusive | 4.250 | 12.125 |
| Submit to terminal result | 20.439 | 12.400 |

DeepSeek review reasons none.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| worker.query | root | 12185.56 | 31.87 |  |
| nemo.status_import | nemo.input | 0.07 | 0.07 |  |
| nemo.lock_wait | nemo.input | 0.07 | 0.07 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.06 | 0.06 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 1064.01 | 43.12 |  |
| nemo.event_loop_run.input | nemo.input | 1067.09 | 3.02 |  |
| nemo.input | guard.input | 1068.28 | 0.90 |  |
| guard.input | worker.query | 1068.63 | 0.35 |  |
| nemo.pii_mask | nemo.check_async.input | 0.81 | 0.81 |  |
| nemo.input_policy_action | nemo.check_async.input | 1020.08 | 0.38 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 994.53 | 994.53 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 1017.42 | 22.00 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 1019.22 | 1.80 |  |
| nemo.lightning_input | nemo.input_policy_action | 1019.70 | 0.48 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.31 | 0.31 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.89 | 0.58 |  |
| nemo.interpret_result | nemo.input | 0.15 | 0.15 |  |
| db.conversation_context | worker.query | 9.87 | 9.87 |  |
| retrieval.internal.route_question | worker.query | 5.79 | 5.79 |  |
| retrieval.total | worker.query | 5014.81 | 20.68 |  |
| bm25.search | retrieval.total | 68.96 | 11.76 |  |
| bm25.tokenize_score | bm25.search | 57.20 | 57.20 |  |
| jina.embed | retrieval.total | 9.86 | 1.59 |  |
| embedding.cache_and_encode | jina.embed | 8.27 | 8.27 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.81 | 0.81 |  |
| vector.normalize_score_sort_hydrate | local.search | 50.90 | 3.87 |  |
| local.search | retrieval.total | 52.21 | 1.31 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 21.91 | 6.92 |  |
| vector.cosine_scores | vector.namespace.icai_books | 8.81 | 8.81 |  |
| vector.sort_select | vector.namespace.icai_books | 2.68 | 2.68 |  |
| vector.hydrate | vector.namespace.icai_books | 3.50 | 3.50 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 23.21 | 17.85 |  |
| vector.cosine_scores | vector.namespace.notifications | 1.37 | 1.37 |  |
| vector.sort_select | vector.namespace.notifications | 1.95 | 1.95 |  |
| vector.hydrate | vector.namespace.notifications | 2.04 | 2.04 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 1.10 | 1.10 |  |
| retrieval.fusion | retrieval.total | 1.68 | 1.68 |  |
| jina.rerank | retrieval.total | 4806.36 | 2035.22 |  |
| http.jina.rerank | jina.rerank | 1537.25 | 1537.25 | 429 |
| http.jina.rerank | jina.rerank | 1233.69 | 1233.69 | 200 |
| response.json_decode | jina.rerank | 0.20 | 0.20 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 6.88 | 6.88 |  |
| retrieval.pack_evidence | retrieval.total | 55.06 | 1.12 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 33.29 | 33.29 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 13.77 | 13.77 |  |
| db.job_current | worker.query | 11.04 | 11.04 |  |
| generation_and_verification | worker.query | 5937.71 | 5.85 |  |
| indierouter.draft | generation_and_verification | 5925.60 | 3.15 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 5922.45 | 10.01 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 3994.60 | 3994.60 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 1917.30 | 1917.30 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.54 | 0.54 |  |
| answer.validate_answer | generation_and_verification | 6.26 | 6.26 |  |
| nemo.status_import | nemo.output | 0.07 | 0.07 |  |
| nemo.lock_wait | nemo.output | 0.08 | 0.08 |  |
| nemo.output | guard.output | 47.42 | 1.04 |  |
| guard.output | worker.query | 47.84 | 0.42 |  |
| nemo.event_loop_run.output | nemo.output | 45.73 | 30.94 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.46 | 0.46 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 14.33 | 14.33 |  |
| nemo.interpret_result | nemo.output | 0.50 | 0.50 |  |
| db.finish | store.finish | 57.39 | 57.17 |  |
| store.finish | worker.query | 57.86 | 0.47 |  |
| answer.validate_answer | db.finish | 0.22 | 0.22 |  |
| gst.delivery | worker.query | 0.14 | 0.14 |  |

### inverted_refund

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1hn631l/)

I run an online garment business with 5% output GST and pay 18% GST on Meta and Google advertising. Input credit from advertising keeps accumulating. Can the unused input-service credit be refunded under the inverted duty structure?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.150 | 0.179 |
| Queue wait | 0.099 | 0.218 |
| Input guardrail | 1.388 | 0.914 |
| BM25 | 0.047 | 0.062 |
| Query embedding/cache | 0.000 | 0.016 |
| Exact local vector search | 0.016 | 0.140 |
| RRF | 0.015 | 0.016 |
| Jina rerank | 3.688 | 1.797 |
| Retrieval inclusive | 3.906 | 2.203 |
| Draft inclusive of capacity/fallback | 19.953 | 6.718 |
| Semantic verification | not called | not called |
| Model capacity wait | 2.420 | 0.000 |
| NVIDIA guard HTTP | 1.346 | 0.867 |
| Evidence packing | 0.116 | 0.157 |
| Output guardrail | 0.019 | 0.034 |
| Result persistence | 0.011 | 0.023 |
| Worker inclusive | 25.297 | 10.031 |
| Submit to terminal result | 25.489 | 10.432 |

DeepSeek review reasons `transaction_date_not_provided_applicability_requires_review`, `whole_chunks_only_notification_candidates_reserved`, `notification_candidates_not_in_model_context_admin_scope_review_required`, `topic_not_provided_notification_scope_requires_review`, `source_conflict`, `uncertain`, `firm_source_attribution_required`, `explicit_admin_approval_required`, `generation_validated_private_draft`.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| nemo.input | guard.input | 913.69 | 1.40 |  |
| guard.input | worker.query | 913.98 | 0.29 |  |
| worker.query | root | 10060.48 | 27.07 |  |
| nemo.status_import | nemo.input | 0.25 | 0.25 |  |
| nemo.lock_wait | nemo.input | 0.10 | 0.10 |  |
| nemo.event_loop_run.input | nemo.input | 911.79 | 17.91 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.10 | 0.10 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 893.78 | 21.57 |  |
| nemo.pii_mask | nemo.check_async.input | 0.17 | 0.17 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 867.10 | 867.10 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 870.47 | 3.08 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 871.21 | 0.74 |  |
| nemo.lightning_input | nemo.input_policy_action | 871.62 | 0.41 |  |
| nemo.input_policy_action | nemo.check_async.input | 872.04 | 0.42 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.10 | 0.10 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 0.29 | 0.19 |  |
| nemo.interpret_result | nemo.input | 0.15 | 0.15 |  |
| db.conversation_context | worker.query | 16.74 | 16.74 |  |
| retrieval.internal.route_question | worker.query | 6.68 | 6.68 |  |
| retrieval.total | worker.query | 2204.40 | 35.18 |  |
| bm25.search | retrieval.total | 72.93 | 21.57 |  |
| bm25.tokenize_score | bm25.search | 51.36 | 51.36 |  |
| jina.embed | retrieval.total | 11.88 | 2.09 |  |
| embedding.cache_and_encode | jina.embed | 9.79 | 9.79 |  |
| vector.normalize_score_sort_hydrate | local.search | 101.04 | 11.92 |  |
| local.search | retrieval.total | 124.57 | 23.53 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.42 | 0.42 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 16.35 | 5.89 |  |
| vector.cosine_scores | vector.namespace.icai_books | 4.38 | 4.38 |  |
| vector.sort_select | vector.namespace.icai_books | 3.77 | 3.77 |  |
| vector.hydrate | vector.namespace.icai_books | 2.31 | 2.31 |  |
| vector.namespace.firm_books | vector.normalize_score_sort_hydrate | 23.93 | 15.72 |  |
| vector.cosine_scores | vector.namespace.firm_books | 2.70 | 2.70 |  |
| vector.sort_select | vector.namespace.firm_books | 3.26 | 3.26 |  |
| vector.hydrate | vector.namespace.firm_books | 2.25 | 2.25 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 41.38 | 33.85 |  |
| vector.cosine_scores | vector.namespace.notifications | 1.34 | 1.34 |  |
| vector.sort_select | vector.namespace.notifications | 2.55 | 2.55 |  |
| vector.hydrate | vector.namespace.notifications | 3.64 | 3.64 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 7.04 | 7.04 |  |
| retrieval.fusion | retrieval.total | 9.13 | 9.13 |  |
| jina.rerank | retrieval.total | 1793.53 | 24.06 |  |
| http.jina.rerank | jina.rerank | 1769.38 | 1769.38 | 200 |
| response.json_decode | jina.rerank | 0.09 | 0.09 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 3.07 | 3.07 |  |
| retrieval.pack_evidence | retrieval.total | 157.18 | 0.60 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 54.96 | 54.96 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 98.55 | 98.55 |  |
| db.job_current | worker.query | 93.11 | 93.11 |  |
| generation_and_verification | worker.query | 6741.06 | 9.20 |  |
| indierouter.draft | generation_and_verification | 6727.07 | 29.44 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 6697.63 | 17.59 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.24 | 0.24 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 6679.57 | 6679.57 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.23 | 0.23 |  |
| answer.validate_answer | generation_and_verification | 2.93 | 2.93 |  |
| answer.render_answer | generation_and_verification | 0.82 | 0.82 |  |
| answer.risk_reasons | generation_and_verification | 1.04 | 1.04 |  |
| nemo.status_import | nemo.output | 0.05 | 0.05 |  |
| nemo.lock_wait | nemo.output | 0.05 | 0.05 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.05 | 0.05 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 31.33 | 31.33 |  |
| nemo.event_loop_run.output | nemo.output | 32.50 | 1.12 |  |
| nemo.output | guard.output | 33.67 | 0.83 |  |
| guard.output | worker.query | 33.98 | 0.31 |  |
| nemo.interpret_result | nemo.output | 0.24 | 0.24 |  |
| db.finish | store.finish | 22.70 | 22.70 |  |
| store.finish | worker.query | 23.30 | 0.60 |  |
| gst.delivery | worker.query | 0.16 | 0.16 |  |

### capital_refund

[Original Reddit post](https://www.reddit.com/r/IndiaTax/comments/1t2gov8/)

I export services to foreign clients, have no Indian customers, and bought a laptop and office chair for work. Can I get a cash refund of the GST input credit on those purchases?

| Stage | GLM path s | DeepSeek path s |
|---|---:|---:|
| API submission | 0.151 | 0.135 |
| Queue wait | 0.155 | 0.172 |
| Input guardrail | 0.716 | 1.887 |
| BM25 | 0.063 | 0.016 |
| Query embedding/cache | 0.078 | 0.016 |
| Exact local vector search | 0.094 | 0.000 |
| RRF | 0.000 | 0.015 |
| Jina rerank | 1.438 | 1.641 |
| Retrieval inclusive | 1.796 | 1.766 |
| Draft inclusive of capacity/fallback | 7.766 | 10.422 |
| Semantic verification | 5.453 | 1.140 |
| Model capacity wait | 0.004 | 4.710 |
| NVIDIA guard HTTP | 0.662 | 1.833 |
| Evidence packing | 0.100 | 0.083 |
| Output guardrail | 0.026 | 0.023 |
| Result persistence | 0.019 | 0.021 |
| Worker inclusive | 15.844 | 15.313 |
| Submit to terminal result | 16.091 | 15.627 |

DeepSeek review reasons none.

| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |
|---|---|---:|---:|---|
| worker.query | root | 15325.94 | 3.16 |  |
| nemo.status_import | nemo.input | 0.16 | 0.16 |  |
| nemo.input | guard.input | 1886.77 | 1.39 |  |
| guard.input | worker.query | 1887.18 | 0.41 |  |
| nemo.lock_wait | nemo.input | 0.23 | 0.23 |  |
| nemo.event_loop_run.input | nemo.input | 1884.74 | 5.12 |  |
| guard.internal._load | nemo.event_loop_run.input | 0.78 | 0.78 |  |
| nemo.check_async.input | nemo.event_loop_run.input | 1878.84 | 32.59 |  |
| nemo.pii_mask | nemo.check_async.input | 0.23 | 0.23 |  |
| nemo.input_policy_action | nemo.check_async.input | 1846.02 | 0.43 |  |
| http.nvidia.guard | guard.internal._nvidia_request | 1833.30 | 1833.30 | 200 |
| guard.internal._nvidia_request | guard.internal._lightning_verdict | 1844.51 | 7.82 |  |
| guard.internal._lightning_verdict | nemo.lightning_input | 1845.17 | 0.66 |  |
| nemo.lightning_input | nemo.input_policy_action | 1845.59 | 0.42 |  |
| nemo.nvidia_response_decode | guard.internal._nvidia_request | 3.39 | 2.57 |  |
| response.json_decode | nemo.nvidia_response_decode | 0.82 | 0.82 |  |
| nemo.interpret_result | nemo.input | 0.25 | 0.25 |  |
| db.conversation_context | worker.query | 5.99 | 5.99 |  |
| retrieval.internal.route_question | worker.query | 0.22 | 0.22 |  |
| retrieval.total | worker.query | 1784.81 | 11.30 |  |
| bm25.search | retrieval.total | 15.35 | 2.50 |  |
| bm25.tokenize_score | bm25.search | 12.85 | 12.85 |  |
| jina.embed | retrieval.total | 14.74 | 2.63 |  |
| embedding.cache_and_encode | jina.embed | 12.11 | 12.11 |  |
| vector.normalize_score_sort_hydrate | local.search | 10.72 | 1.66 |  |
| local.search | retrieval.total | 11.48 | 0.76 |  |
| vector.normalize_query | vector.normalize_score_sort_hydrate | 0.48 | 0.48 |  |
| vector.cosine_scores | vector.namespace.icai_books | 1.19 | 1.19 |  |
| vector.namespace.icai_books | vector.normalize_score_sort_hydrate | 3.41 | 1.33 |  |
| vector.sort_select | vector.namespace.icai_books | 0.33 | 0.33 |  |
| vector.hydrate | vector.namespace.icai_books | 0.56 | 0.56 |  |
| vector.cosine_scores | vector.namespace.notifications | 0.42 | 0.42 |  |
| vector.namespace.notifications | vector.normalize_score_sort_hydrate | 4.79 | 1.40 |  |
| vector.sort_select | vector.namespace.notifications | 0.39 | 0.39 |  |
| vector.hydrate | vector.namespace.notifications | 2.58 | 2.58 |  |
| vector.merge_sort | vector.normalize_score_sort_hydrate | 0.38 | 0.38 |  |
| retrieval.fusion | retrieval.total | 0.72 | 0.72 |  |
| jina.rerank | retrieval.total | 1648.24 | 37.92 |  |
| http.jina.rerank | jina.rerank | 1610.16 | 1610.16 | 200 |
| response.json_decode | jina.rerank | 0.16 | 0.16 |  |
| retrieval.internal.notification_context | retrieval.pack_evidence | 5.96 | 5.96 |  |
| retrieval.pack_evidence | retrieval.total | 82.98 | 1.12 |  |
| retrieval.internal.focused_books | retrieval.pack_evidence | 46.05 | 46.05 |  |
| retrieval.internal.update_context | retrieval.pack_evidence | 29.85 | 29.85 |  |
| db.job_current | worker.query | 14.73 | 14.73 |  |
| generation_and_verification | worker.query | 11585.17 | 9.70 |  |
| indierouter.draft | generation_and_verification | 10424.90 | 3.91 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.draft | 10420.99 | 7.21 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 4709.63 | 4709.63 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 5704.03 | 5704.03 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.12 | 0.12 |  |
| answer.validate_answer | generation_and_verification | 0.81 | 0.81 |  |
| answer.render_answer | generation_and_verification | 0.09 | 0.09 |  |
| answer.risk_reasons | generation_and_verification | 0.23 | 0.23 |  |
| answer.claims_for_check | generation_and_verification | 0.06 | 0.06 |  |
| indierouter.grounding | generation_and_verification | 1148.77 | 1.33 |  |
| model.IndieRouterClient.construct_send_parse | indierouter.grounding | 1147.44 | 5.08 |  |
| provider.capacity_wait | model.IndieRouterClient.construct_send_parse | 0.15 | 0.15 |  |
| http.deepseek.chat | model.IndieRouterClient.construct_send_parse | 1142.00 | 1142.00 | 200 |
| response.json_decode | model.IndieRouterClient.construct_send_parse | 0.21 | 0.21 |  |
| answer.checked_verdict | generation_and_verification | 0.24 | 0.24 |  |
| answer.risk_reasons | generation_and_verification | 0.37 | 0.37 |  |
| nemo.status_import | nemo.output | 0.08 | 0.08 |  |
| nemo.lock_wait | nemo.output | 0.07 | 0.07 |  |
| nemo.output | guard.output | 23.14 | 0.74 |  |
| guard.output | worker.query | 23.39 | 0.25 |  |
| guard.internal._load | nemo.event_loop_run.output | 0.12 | 0.12 |  |
| nemo.check_async.output | nemo.event_loop_run.output | 21.19 | 21.19 |  |
| nemo.event_loop_run.output | nemo.output | 22.11 | 0.80 |  |
| nemo.interpret_result | nemo.output | 0.14 | 0.14 |  |
| db.finish | store.finish | 20.73 | 20.73 |  |
| store.finish | worker.query | 21.15 | 0.42 |  |
| gst.delivery | worker.query | 0.14 | 0.14 |  |

## Observed outcomes and transport

The successful DeepSeek two-worker burst took 21.228 seconds versus 38.722 seconds for the GLM path, a 45.2% lower elapsed burst. It produced one approved answer, two clarification requests and two reviews, compared with two approvals and three reviews previously. All six DeepSeek HTTP calls returned 200; Gemini was not called.

The successful DeepSeek four-worker retry took 15.646 seconds versus 29.193 seconds, a 46.4% lower elapsed burst. It produced one approved answer, three clarification requests and one review. Five DeepSeek HTTP calls returned 200; one DeepSeek connection timeout led to two successful Gemini calls. One Jina rerank HTTP 429 was retried successfully. These outcome and transport differences limit a pure model-speed claim. The same approved Pro advances case had worker duration 23.204 to 7.563 seconds with two slots and 28.969 to 12.562 seconds with four; its total waiting time also depends on nondeterministic admission order.

No successful full answer in these runs reached the five-second target. Faster clarification is a different outcome. Cache state and model-choice differences remain confounders.

## Preserved failed four-worker attempt

The first DeepSeek four-worker attempt is retained in `tmp/deepseek_reddit_4.json` and its JSONL log. It drained in 0.798 seconds because every NVIDIA input guard call failed with ConnectionError and all queries went to review before retrieval or generation. This is an availability failure, not a speed improvement. If a retry artifact exists, the four-worker comparison above uses it and retains the failed attempt separately.

## Measurement limitations

No answer correctness score is inferred from latency or a released status. Clarification/refusal/review outcomes are not verified full answers. CPU, peak RAM, browser paint, hosted SSE buffering, token-level timing and provider-private compute are not measured. Payload/answer text remains in temporary local artifacts and is omitted from this report. Historical GLM data has fewer guardrail subspans, so missing old substage measurements are unavailable rather than zero.
