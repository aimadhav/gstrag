# Executive findings and scope

## Scope

The audit brief asks for an end-to-end execution trace, exact prompt capture, token accounting, internal NeMo and retrieval timings, external HTTP decomposition, and cold/warm Plus and Pro experiments. The checkout contains useful nested timing events and prior live samples, but it does not yet contain instrumentation for every requested dimension. This report separates measured facts from source-derived behavior and unknowns.

No architecture or answer-release policy was changed. The frozen evaluation set was not used as a tuning target. No GLM, Gemini or Jina model calls were made while writing these reports. One additional read-only Pinecone probe was run, and one local NumPy experiment used vectors already on disk.

## Main conclusions

1. **The previous GLM errors do not all have the same cause.** One captured request failed before an HTTP response with `ConnectTimeout` and fell back to Gemini. A later captured request received HTTP 200, reported `finish_reason=length`, and used all 4,096 configured completion tokens. The adapter correctly rejected that incomplete response and fell back. A separate diagnostic supplied in the audit brief reported a 1,024-token response with null visible content and `finish_reason=length`. Token limits explain those incomplete responses, but not a connection timeout.
2. **The original 9.18-second GLM draft event is inconclusive on cause.** Its earlier trace recorded HTTP 200 and an application `GenerationError`, but not finish reason, usage, body, parser result, or exception code. Later evidence demonstrates two possible causes. It cannot retroactively identify which one occurred in that original event.
3. **The sample query was slow across several independent stages.** One recorded worker run took 40.30 seconds. It included 4.34 seconds in input guardrails, 6.26 seconds of cold retrieval initialization, 9.11 seconds retrieval, 20.52 seconds draft plus verification, and about 0.03 seconds persistence. The outer timings include nested child spans. These are one-run observations, not p50/p95 estimates.
4. **The 6.70-second ICAI Pinecone call has no demonstrated provider-side explanation.** A second trace recorded the same namespace at 1.90 seconds, while notification queries were 0.52–0.64 seconds in the recorded samples. The client records end-to-end `requests` duration, not DNS, TCP, TLS, queueing, provider compute, or body download separately. Calling the 6.70 seconds “network latency” or “Pinecone inference time” would exceed the evidence.
5. **The 3.72-second unexplained portion of NeMo is confirmed only arithmetically.** In the sample, `nemo.input` was 4,337.83 ms and its timed NVIDIA child was 618.16 ms. The difference is 3,719.67 ms. It is not yet attributed to a specific internal operation. Rails loading, config parsing, Python imports, event-loop execution and other framework work are not individually timed.
6. **The pipeline is asynchronous at the user API boundary.** The browser posts a question, FastAPI validates and queues it, then returns HTTP 202. A worker thread performs guardrails, retrieval, generation, checks, and persistence. The React app polls. Existing server spans do not join the browser request trace to the worker trace, and no browser render or first useful answer timestamp is captured.
7. **The current instrumentation is useful for stage comparisons and insufficient for a complete forensic audit.** `request_timing.py` logs start/end events, parent span IDs, durations, status codes and exception class. It does not log absolute timestamps, exclusive durations, source/function names, payload sizes, retries as nested events in all clients, or the sensitive data flow needed to reproduce each exact request.

## What this is not

This is not a claim of production p95, customer-wide latency, semantic correctness, or provider processing time. Existing captures are a few diagnostic samples and cannot stand in for a statistically meaningful benchmark. Current local settings and live-service state can change after this audit.

## Evidence table

| Finding | Evidence | Confidence |
|---|---|---|
| Request queue and worker are separate phases | `api.py` submit route, `service.py` worker, frontend polling | High, source-confirmed |
| GLM ConnectTimeout occurred on one draft | `outputs/glm_budget_diagnostic.jsonl` | High, event-recorded |
| GLM output-cap truncation occurred on another draft | `outputs/glm_retry_diagnostic.jsonl`, usage and finish reason | High, provider metadata recorded |
| 6.70-second ICAI request is variable across samples | `outputs/request_timing_sample.jsonl` and `outputs/glm_retry_diagnostic.jsonl` | High for those samples only |
| NeMo's remaining 3.72 seconds has a specific cause | No sub-operation instrumentation | Unknown |
| Exact rendered model requests can be reconstructed from traces | Payloads intentionally absent from timing logs | No |
| p50/p95 and cold/warm effects are known | No required sample matrix was captured | No |

