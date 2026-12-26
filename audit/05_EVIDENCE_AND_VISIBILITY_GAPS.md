# Evidence, networking, persistence and visibility gaps

## Pinecone call anatomy

`PineconeStore.request` in `src/gst_rag/vector_store.py:158–201` uses a persistent `requests.Session`, applies bounded retry behavior to eligible idempotent reads, and wraps each HTTP call in `http.pinecone.<operation>`. A query payload is assembled in `PineconeStore.search` (`:252–283`) with namespace, query vector, top-K and metadata options. Response JSON is parsed and document IDs are hydrated and validated against the active snapshot. The regular timing event currently records duration/status/error class, not payload bytes, response bytes, connection state, response headers, candidate IDs or scores.

The saved `outputs/pinecone_latency_probe.json` provides more evidence than the regular trace. It includes 36 namespace request observations, split between fresh and persistent request modes, with six observations per namespace in each mode. It records elapsed time, response-header time, bytes, HTTP status and attempt/backoff details. Provider `Server-Timing` is absent in the saved responses. It also includes one separate standalone network probe with DNS 6.78 ms, TCP 238.33 ms and TLS 541.25 ms. These measurements are not tied to each request and cannot be subtracted from HTTP duration to infer provider compute.

A new read-only probe was run during this audit and wrote `tmp/audit_pinecone_probe.json`. The current process reports region `us-east-1`, and all 36 query attempts returned HTTP 200 without retry. The standalone DNS/TCP/TLS probe was 9.65/323.81/1,838.24 ms. This large TLS observation belongs to the standalone connection probe, not any individual query. Six calls per namespace/mode are too few for stable p95 claims.

| Mode | Namespace | n | p50 | p95 | Mean | Min–max |
|---|---|---:|---:|---:|---:|---:|
| Fresh | ICAI | 6 | 2,530 ms | 7,847 ms | 3,968 ms | 1,514–7,866 ms |
| Fresh | Firm | 6 | 2,250 ms | 8,359 ms | 3,723 ms | 1,529–9,342 ms |
| Fresh | Notifications | 6 | 2,515 ms | 6,424 ms | 3,335 ms | 1,527–6,896 ms |
| Persistent | ICAI | 6 | 510 ms | 1,307 ms | 688 ms | 287–1,455 ms |
| Persistent | Firm | 6 | 547 ms | 1,507 ms | 712 ms | 260–1,795 ms |
| Persistent | Notifications | 6 | 502 ms | 589 ms | 449 ms | 266–613 ms |

The script always runs all fresh-mode requests before persistent-mode requests. Run order, process-level warm-up and small sample size are confounders. The lower persistent-mode timings are consistent with connection reuse reducing client transport overhead, but this experiment does not isolate that as the sole cause.

| Namespace | Requests | p50 | p95 | Mean | Min–max | Calls with retry |
|---|---:|---:|---:|---:|---:|---:|
| `icai_books` | 12 | 1,449 ms | 1,842 ms | 1,163 ms | 489–1,974 ms | 0 |
| `firm_books` | 12 | 1,522 ms | 3,247 ms | 1,492 ms | 480–5,171 ms | 0 |
| `notifications` | 12 | 1,496 ms | 7,117 ms | 2,274 ms | 465–7,796 ms | 1 |

In the earlier probe, the notification retry had a read timeout at approximately 5,293 ms, then a 500 ms backoff, followed by a successful attempt around 2,004 ms. Attempt durations total about 7,296 ms, and the wall total including backoff is about 7,796 ms. It proves a retry can produce a long notification query. It does not show that the distinct 6,700 ms ICAI sample retried. The observed `icai_books` maximum in that 36-request probe was 1,974 ms, while a separate end-to-end trace recorded 6,700 ms. These datasets differ in run conditions and timing capture. The reason for the outlier remains unproven.

Pinecone index metadata in the separate vector benchmark reports AWS serverless, `us-east-1`, dimension 1,024, cosine metric and on-demand read capacity in ready state. The local application knows the index host. The saved per-query probe does not show provider-side compute or a response `Server-Timing` header. The Python Requests-level total generally includes all transport, waiting, response download and some client work. There is no per-request DNS/TCP/TLS or response-body timing in the existing production-shaped trace.

## What the evidence contains

- Request timing JSONL contains event name, trace/span/parent IDs, duration, optional HTTP status and exception class. It contains no absolute start/end timestamps, file/function metadata, request/response byte size, output content, retry attempt field or per-span exclusive time.
- Pinecone’s separate probe has status, elapsed time, header timing, returned byte count and retries. Provider timing is `None` for the captured requests.
- Vector benchmark stores per-query latency and parity details. Its benchmark format is richer than the runtime timing logger.
- Existing Langfuse integration is a separate optional path. Stage I/O capture is controlled by configuration and can contain sanitized question/evidence fields. It must not be treated as universally on just because the package is integrated.
- The runtime API’s `X-Request-ID` identifies the enqueue/poll HTTP request. The worker uses the query ID as a separate correlation ID. This is sufficient to associate some records by query ID but not a propagated trace tree.

## Evidence and citation packing

The production packer uses an application evidence budget of 2,048 tokens. The budget applies to packed evidence, not the full model context window and not the model’s output cap. The generation prompt and Pydantic schema also consume input tokens. `token_budget.py` can measure pack decisions with its tokenizer, but the JSONL sample does not report final question/history/evidence/schema token subtotals or the exact serialized model request size.

For an exact per-query audit, a protected replay fixture would need to retain the sanitized route result, authorized candidate IDs, plan, effective date, final notification selection, rerank order, packed evidence, citation IDs, prompt/schema hashes and provider usage. The fixture must exclude secrets and must be access-controlled because passages and questions may be confidential.

## Persistence and delivery

`Store.finish` persists the private packet, generated draft and delivery state. `public_query` and `admin_query` separate user-visible output from admin-only review details. The worker trace includes `store.finish` duration. There are no child spans for SQLite connection acquisition, transaction begin/commit, row serialization or lock wait. The sample has about 28 ms in the outer store span. This is small in that run, not a general database benchmark.

The user-visible path adds queue wait plus 2-second polling while queued/processing and the delay until the browser receives and renders the completed response. The worker writes queue time into its packet using mixed wall and monotonic clocks. Existing browser logging only covers individual fetch duration. It cannot establish the first useful verified rendered answer time without a correlation-aware UI measurement.

## Security and sensitive text

At intake, `submit` calls `worker.guard.mask_input` before enqueue. Provider adapters also call `sanitize_payload` before sending. The NVIDIA guard masks before its remote call. Timing logs intentionally avoid request bodies, URL query strings and credentials. These controls reduce sensitive-identifier exposure in normal calls and traces, but do not make the audit logs a complete forensic record of outbound text. Verify the exact PII patterns in `privacy.py` and tests before treating masking as universal coverage for every identifier format.

