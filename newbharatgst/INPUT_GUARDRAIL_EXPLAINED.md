# What input guardrails do and where their time goes

The input guardrail checks whether a request may proceed before retrieval or answer generation. It does not answer the tax question, retrieve law, validate legal correctness or decide answer grounding. The selected answer model changed from GLM to DeepSeek; the input classifier remains NVIDIA Lightning, so that model switch should not directly remove input-guard latency.

## Function flow

1. FastAPI `submit` calls `NemoGuard.mask_input`. `privacy.redact_sensitive` recognizes supported PAN, GSTIN, Aadhaar, email and phone formats and replaces matches before the question is stored. For example a recognized PAN becomes `[PAN_REDACTED]`. There is no reversible identifier mapping.
2. `Worker._run_job` opens `guard.input` and calls `NemoGuard.check("input", question)`.
3. `check` times the RailStatus import and waits for its slot-owned guard lock. A worker owns its own guard, runtime and event loop.
4. `_load` returns quickly for a warm runtime. On cold startup it imports NeMo, reads `rails/config.yml`, constructs `LLMRails`, registers the mask/input/output actions and creates the event loop as needed. Configuration has `models: []`; the application supplies its own actions.
5. `run_until_complete` drives `rails.check_async`. The Colang input flow calls the masking action and then the input policy action.
6. With Lightning configured as primary, `_lightning_allowed` builds the GST access/safety classification request and calls the NVIDIA endpoint. It requests ALLOW/BLOCK with `max_tokens=64`, temperature zero, streaming off and thinking disabled. This is a separate external request before retrieval.
7. The app parses the provider response and requires a complete exact ALLOW or BLOCK classification. Invalid JSON, timeout, rate limit or malformed classification returns unavailable and follows the existing private review route. A valid BLOCK produces the safe refusal route.
8. NeMo returns its rail result. The app interprets it, releases the lock and allows retrieval only after a passed decision.

## New log spans

`nemo.status_import`, `nemo.lock_wait`, `nemo.event_loop_create`, `nemo.imports`, `nemo.config_load`, `nemo.runtime_construct`, `nemo.action_registration`, `nemo.event_loop_run.input`, `nemo.check_async.input`, `nemo.pii_mask`, `nemo.input_policy_action`, `nemo.nvidia_response_decode` and `nemo.interpret_result` now separate previously grouped operations. Existing `nemo.lightning_input` and `http.nvidia.guard` measure classification and aggregate transport. Logs contain timings, IDs, status/error classes and parent relationships, not questions, identifiers, prompts or generated reasoning.

The event-loop, check_async, policy-action and HTTP rows are nested. Their times overlap and must not be added together. Exclusive duration removes directly timed child spans and still includes uninstrumented framework work.

## Warm input checks with 2 workers

| Question | Old input ms | New input ms | New NVIDIA HTTP ms | New non-HTTP NeMo ms | New lock wait ms |
|---|---:|---:|---:|---:|---:|
| composition | 816.11 | 1033.58 | 657.63 | 362.67 | 0.11 |
| advance | 1001.35 | 578.49 | 558.99 | 19.31 | 0.05 |
| reverse_charge | 548.95 | 703.67 | 666.51 | 36.85 | 0.12 |
| inverted_refund | 678.07 | 536.04 | 501.70 | 34.06 | 0.09 |
| capital_refund | 524.68 | 522.65 | 490.77 | 31.59 | 0.14 |

### Startup-only and warmup spans

These have no query trace ID because they run while worker slots initialize before accepting traffic. Different slots overlap. Summed durations across slots do not equal process startup wall time. The status import can trigger the first expensive Python package import before `_load` reaches its own import span.

| Cold operation | Calls | Mean ms | Min ms | Max ms |
|---|---:|---:|---:|---:|
| nemo.action_registration | 2 | 0.21 | 0.18 | 0.23 |
| nemo.check_async.input | 2 | 22.16 | 20.93 | 23.38 |
| nemo.config_load | 2 | 23.30 | 21.73 | 24.87 |
| nemo.event_loop_create | 2 | 2.58 | 2.19 | 2.98 |
| nemo.event_loop_run.input | 2 | 734.89 | 710.75 | 759.04 |
| nemo.imports | 2 | 0.29 | 0.12 | 0.47 |
| nemo.input | 2 | 2853.09 | 2807.28 | 2898.90 |
| nemo.input_policy_action | 2 | 0.17 | 0.14 | 0.20 |
| nemo.interpret_result | 2 | 0.18 | 0.13 | 0.24 |
| nemo.lock_wait | 2 | 0.33 | 0.29 | 0.37 |
| nemo.pii_mask | 2 | 0.76 | 0.26 | 1.26 |
| nemo.runtime_construct | 2 | 673.49 | 658.20 | 688.77 |
| nemo.status_import | 2 | 2090.62 | 2090.52 | 2090.72 |
## Warm input checks with 4 workers

| Question | Old input ms | New input ms | New NVIDIA HTTP ms | New non-HTTP NeMo ms | New lock wait ms |
|---|---:|---:|---:|---:|---:|
| composition | 691.24 | 682.87 | 660.56 | 22.17 | 0.06 |
| advance | 747.60 | 1203.34 | 1151.73 | 50.19 | 0.12 |
| reverse_charge | 1516.24 | 1068.63 | 994.53 | 73.75 | 0.07 |
| inverted_refund | 1387.54 | 913.98 | 867.10 | 46.59 | 0.10 |
| capital_refund | 715.94 | 1887.18 | 1833.30 | 53.47 | 0.23 |

### Startup-only and warmup spans

These have no query trace ID because they run while worker slots initialize before accepting traffic. Different slots overlap. Summed durations across slots do not equal process startup wall time. The status import can trigger the first expensive Python package import before `_load` reaches its own import span.

| Cold operation | Calls | Mean ms | Min ms | Max ms |
|---|---:|---:|---:|---:|
| nemo.action_registration | 4 | 2.96 | 0.13 | 9.41 |
| nemo.check_async.input | 4 | 48.00 | 16.22 | 74.23 |
| nemo.config_load | 4 | 44.29 | 18.92 | 69.70 |
| nemo.event_loop_create | 4 | 4.73 | 3.23 | 7.43 |
| nemo.event_loop_run.input | 4 | 913.86 | 853.23 | 937.56 |
| nemo.imports | 4 | 0.14 | 0.06 | 0.30 |
| nemo.input | 4 | 2785.64 | 2763.26 | 2795.09 |
| nemo.input_policy_action | 4 | 4.90 | 1.39 | 7.91 |
| nemo.interpret_result | 4 | 14.77 | 0.43 | 51.62 |
| nemo.lock_wait | 4 | 0.08 | 0.07 | 0.12 |
| nemo.pii_mask | 4 | 12.28 | 1.85 | 43.40 |
| nemo.runtime_construct | 4 | 793.83 | 763.27 | 821.87 |
| nemo.status_import | 4 | 1846.46 | 1845.70 | 1847.17 |

## Observed warm-cost explanation

Across the two-worker burst, input guard elapsed averaged 674.89 ms and NVIDIA HTTP averaged 575.12 ms. Across the successful four-worker retry, input guard elapsed averaged 1151.20 ms and NVIDIA HTTP averaged 1101.44 ms. That is about 85% and 96% respectively in aggregate HTTP elapsed, which includes transport and provider waiting. The remainder includes framework work, scheduling and instrumentation. It is not attributed wholesale to any one function.

In these warm calls, PII masking took less than one millisecond and lock waiting remained below one millisecond. The large cold cost occurred before the submitted questions, during readiness. Each process first imports the NeMo package and each slot constructs a runtime. Under concurrent initialization some import spans overlap or wait for Python import locks, so their totals cannot be summed as startup wall time.

## Failed-call timing caveat

The initial four-worker attempt had five NVIDIA ConnectionError outcomes. Its very short HTTP timings measure failed connections rather than classification. Those cannot establish the latency of a successful safety check. A retry is identified separately in the comparison report.

## How to interpret the delay

Cold multi-second import/runtime costs are paid during readiness, and are distinct from the user-request guard time in these warmed runs. Warm guard time includes the external NVIDIA request plus local NeMo orchestration. The difference between NeMo input elapsed and NVIDIA HTTP is aggregate non-HTTP work, not pure CPU or a specific proven framework function. Lock-wait spans establish whether contention matters. PII masking and response interpretation have separate local spans.

The NVIDIA HTTP span includes serialization, connection setup, transport, waiting for server work and response download. It cannot identify provider inference time, per-request DNS/TCP/TLS or connection reuse. The implementation uses `requests.post` for each guard request and does not explicitly reuse a persistent Session. A connection-reuse benchmark could investigate this, but these runs do not prove that connection setup caused the observed wait.

A faster answer model cannot eliminate this independent safety request. Possible future experiments are persistent connections, validated alternative classifier deployment, or framework overhead profiling. Removing classification, bypassing a failed guard or skipping checks would change safety behavior and is not a demonstrated equivalent optimization.

## Separate offline Python import profile

A separate process ran `python -X importtime -c "from nemoguardrails.rails.llm.options import RailStatus"` with Hugging Face offline mode. It made no model calls. This diagnostic has import-profiler overhead and a different process state, so it explains dependency costs rather than replacing the live startup measurements. Inclusive and self times differ.

| Module | Self ms | Cumulative ms |
|---|---:|---:|
| aiohttp.helpers | 343.65 | 387.11 |
| nemoguardrails.rails.llm.config | 283.50 | 1046.29 |
| nemoguardrails.llm.prompts | 107.83 | 109.97 |
| nemoguardrails.logging.explain | 106.93 | 116.58 |
| aiohttp.connector | 42.19 | 72.23 |
| yaml.serializer | 23.09 | 23.09 |
| nemoguardrails.colang.v2_x.lang.colang_ast | 21.88 | 96.45 |
| http | 21.75 | 21.75 |
| nemoguardrails.tracing.spans | 21.25 | 21.25 |
| aiohttp_retry | 19.82 | 28.73 |
| jsonschema_specifications | 19.44 | 32.67 |
| aiohttp.tracing | 18.58 | 31.82 |

The separate profile recorded 825 imports and 3369.37 ms cumulative for the NeMo package. Dependency imports are part of that cumulative total.

## Actual safe timing event sample

These end events belong to the Pro advance question in the successful two-worker DeepSeek run. They contain no question or source passage. Parent/span IDs join them to the full nested trace.

```json
{"event": "nemo.status_import.end", "trace_id": "c69a3765-4f91-41eb-98d0-e17c058b4a28", "span_id": "7ccfcb71-2c56-462a-ac1b-1f64b4b6d1bb", "parent_span_id": "d084ae2c-0bb3-4608-8f01-1408bb34aa2b", "duration_ms": 0.06, "end_timestamp": 1798366891.721763, "exclusive_duration_ms": 0.06}
{"event": "nemo.lock_wait.end", "trace_id": "c69a3765-4f91-41eb-98d0-e17c058b4a28", "span_id": "e3c601bf-1580-45e2-b431-f6b8c5496122", "parent_span_id": "d084ae2c-0bb3-4608-8f01-1408bb34aa2b", "duration_ms": 0.05, "end_timestamp": 1798366891.721763, "exclusive_duration_ms": 0.05}
{"event": "nemo.pii_mask.end", "trace_id": "c69a3765-4f91-41eb-98d0-e17c058b4a28", "span_id": "a34640da-b5da-4dff-a7c2-7c2fd64c47c6", "parent_span_id": "d1af60c5-9945-4475-88b3-e3b316e8c1ff", "duration_ms": 0.22, "end_timestamp": 1798366891.725398, "exclusive_duration_ms": 0.22}
{"event": "http.nvidia.guard.end", "trace_id": "c69a3765-4f91-41eb-98d0-e17c058b4a28", "span_id": "ec1789c5-8400-46db-8ff2-643ba356d730", "parent_span_id": "d23ae19f-7182-4402-b5ee-2c51c3b3a8a1", "duration_ms": 558.99, "end_timestamp": 1798366892.288484, "exclusive_duration_ms": 558.99, "http_status": 200}
{"event": "nemo.nvidia_response_decode.end", "trace_id": "c69a3765-4f91-41eb-98d0-e17c058b4a28", "span_id": "b990d368-e584-4178-9165-98f54e2b0cf4", "parent_span_id": "d23ae19f-7182-4402-b5ee-2c51c3b3a8a1", "duration_ms": 0.34, "end_timestamp": 1798366892.288484, "exclusive_duration_ms": 0.23}
{"event": "nemo.interpret_result.end", "trace_id": "c69a3765-4f91-41eb-98d0-e17c058b4a28", "span_id": "c74c510d-4148-4806-844e-986d5580e261", "parent_span_id": "d084ae2c-0bb3-4608-8f01-1408bb34aa2b", "duration_ms": 0.06, "end_timestamp": 1798366892.2999358, "exclusive_duration_ms": 0.06}
{"event": "guard.input.end", "trace_id": "c69a3765-4f91-41eb-98d0-e17c058b4a28", "span_id": "eeab446d-f280-45c0-95d5-6ee3aeec6983", "parent_span_id": "a697b55a-785b-4ed6-be00-8856623b8c23", "duration_ms": 578.49, "end_timestamp": 1798366892.2999358, "exclusive_duration_ms": 0.19}
```
