# Latency evidence and GLM failure analysis

## One recorded end-to-end worker sample

Source `outputs/request_timing_sample.jsonl`, trace ID `7ad22cdb-8f39-4351-9d34-129c27973ab1`. Durations below are worker-side spans. Parent spans include their nested children, so rows must not be added together as though they were disjoint.

| Phase | Inclusive time | Important children |
|---|---:|---|
| Worker query | 40,296.56 ms | Whole background job |
| Input guard | 4,338.37 ms | NeMo 4,337.83 ms, NVIDIA request 613.55 ms |
| Retrieval initialization | 6,258.20 ms | Pinecone connect 1,691.69 ms |
| Retrieval | 9,105.15 ms | BM25 3.04 ms, Jina embed 607.68 ms, Pinecone search 7,229.75 ms, rerank 1,205.87 ms, packing 47.43 ms |
| Draft and grounding | 20,524.15 ms | GLM draft 9,192.27 ms then Gemini fallback 5,630.77 ms then GLM grounding 5,692.21 ms |
| Output guard | 24.85 ms | NeMo output 24.41 ms |
| Store finish | 27.60 ms | SQLite persistence span |

This run was not all warm. It includes cold service initialization. Browser queue time and poll-to-display are not in this worker total. Small local stages are dwarfed by remote calls and cold setup in this one sample. No mean, p50 or p95 is reported from one observation.

## Why the GLM requests failed

### Captured connection timeout

`outputs/glm_budget_diagnostic.jsonl` shows GLM draft HTTP elapsed 6,079.93 ms and exception `ConnectTimeout`, followed by application reason `provider_unavailable`. No HTTP status was recorded because no response arrived. Gemini draft succeeded with HTTP 200 in 2,460.97 ms. GLM grounding later succeeded with HTTP 200 in 3,658.28 ms, reported `finish_reason=stop`, 2,245 prompt tokens and 1,424 completion tokens. This proves connectivity was intermittent in the capture. The failed draft did not receive output tokens, so output-token budget did not cause that timeout.

### Captured output truncation

`outputs/glm_retry_diagnostic.jsonl` shows draft HTTP 200 after 11,036.36 ms. Provider metadata reports `finish_reason=length`, `max_output_tokens=4096`, prompt 2,475, completion 4,096, total 6,571. The adapter maps a non-`stop` finish to `provider_response_incomplete`; fallback then called Gemini, which returned HTTP 200 in 4,488.91 ms. GLM grounding later returned HTTP 200 after 12,142.31 ms, `finish_reason=stop`, with 2,249 prompt tokens and 2,886 completion tokens. That draft failure is directly consistent with the output-token cap, not with absent Gemini budget.

### Original 9.18-second event

The audit brief cites a GLM draft duration of 9,192.27 ms and `GenerationError`. The old timing sample confirms HTTP 200 but has no `glm.response_metadata` event or error code. The event cannot distinguish truncated output, invalid JSON, schema/response validation failure, or another mapped provider error. The later truncation sample is evidence that truncation can happen, not proof that it caused the original event.

### Direct 1,024-token diagnostic

The supplied audit brief also describes a separate GLM HTTP 200 response with 1,024 completion tokens, 1,024 reasoning tokens, null visible content and `finish_reason=length` in approximately 2.78 seconds. That is again an incomplete response, but it is a separate diagnostic from the 4,096-token application request. Different request parameters or provider behavior may explain the cap difference. Preserve the exact raw response fixture if available before claiming a causal link.

## Connection and session observations

The GLM and Gemini adapters create a `requests.Session` per client instance and pass explicit connect/read timeouts. Pinecone uses a stored session. The NVIDIA guard uses top-level `requests.post` and does not explicitly share a session. A session object does not prove that a particular request reused a connection. The timing records contain no DNS/TCP/TLS lifecycle or connection reuse evidence. A connect timeout is not proof that DNS alone, the TCP peer, TLS, a proxy or provider-side behavior was responsible.

Pinecone read requests have application retry logic for transient failures, capped at three attempts with measured backoff spans. The cited slow ICAI and notification traces have one recorded HTTP query each and no retry/backoff event. Therefore retry backoff did not account for those observed 6.70-second / 0.52-second durations.

## Immediate interpretation

- The app’s `max_tokens=4096` is a real generation ceiling. The provider’s large advertised context window does not remove this completion cap.
- A completion cap truncation can trigger Gemini fallback because the adapter classifies incomplete responses as fallback-eligible.
- A connection timeout can also trigger Gemini fallback.
- The current adapter is non-streaming, so no true time-to-first-visible-token is measured. HTTP request duration is not model inference duration.
- The user’s “no context limit” observation does not negate per-request output limits, endpoint transport failures, application evidence budget, or structured-output overhead.

