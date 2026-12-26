# Experiment status and next measurements

## Experiments already present in this checkout

The following are pre-existing artifacts in the checkout. They are distinguished from the new read-only probe and local repeat documented below.

### Pinecone request probe

`outputs/pinecone_latency_probe.json` has 36 calls, 12 per namespace, with fresh and persistent connection modes. It reports an independent network probe, response sizes, header timings and one notification read-timeout followed by a retry. No provider `Server-Timing` values were returned. The report in [Evidence, networking and visibility gaps](05_EVIDENCE_AND_VISIBILITY_GAPS.md) includes a namespace summary.

I reran the read-only probe as `tmp/audit_pinecone_probe.json`. It completed 36 search requests, all HTTP 200 and no retries. It reports the same index region. With six observations per namespace/mode, current p50 values were 2.25–2.53 seconds for fresh sessions and 0.50–0.55 seconds for persistent sessions. Small sample and fixed run ordering prevent treating the difference as a controlled causal estimate. The complete current p50/p95/mean/min/max table is in the evidence report.

### Local vector benchmark

`outputs/vector_backend_benchmark.json` compares sequential Pinecone, parallel Pinecone, exact NumPy and FAISS IndexFlatIP for Plus and Pro using the same indexed vectors and query vectors. The saved benchmark records 20 local search samples per plan/method and 12 Pinecone samples per plan/mode.

| Plan | Backend | p50 | p95 | Mean | Samples |
|---|---|---:|---:|---:|---:|
| Plus | Sequential Pinecone | 5,527 ms | 15,107 ms | 6,785 ms | 12 |
| Plus | Parallel Pinecone | 4,267 ms | 13,408 ms | 5,753 ms | 12 |
| Plus | Exact NumPy | 1.89 ms | 6.21 ms | 2.45 ms | 20 |
| Plus | FAISS FlatIP | 1.79 ms | 5.18 ms | 2.26 ms | 20 |
| Pro | Sequential Pinecone | 3,585 ms | 14,338 ms | 5,525 ms | 12 |
| Pro | Parallel Pinecone | 660 ms | 7,100 ms | 1,925 ms | 12 |
| Pro | Exact NumPy | 2.95 ms | 6.72 ms | 3.64 ms | 20 |
| Pro | FAISS FlatIP | 2.51 ms | 7.47 ms | 3.55 ms | 20 |

The index snapshot has 2,807 vectors total: 637 ICAI, 1,880 firm and 290 notifications. Dimension is 1,024. Raw float32 storage is 11,497,472 bytes, about 11.5 MB. Benchmark process RSS is about 277.7 MB, which includes the Python/runtime and loaded data. Local matrix construction was 8.37 ms and FAISS construction 11.76 ms, while broader snapshot/cache initialization was 5,154.53 ms. This shows that local vector dot products are cheap at this corpus size but does not show that cold application startup is already cheap.

That earlier report contains 120 HTTP observations across namespaces and modes. Its HTTP p50/p95/mean were ICAI 1,245/10,646/2,543 ms, firm 525/1,862/1,137 ms, and notifications 1,759/10,488/3,027 ms. The tail values are high and are based on the benchmark’s small sample counts. These are end-to-end client observations. They do not isolate remote index service time.

I independently repeated the exact NumPy path against the local vector cache using the same 20 saved, varied query vectors, three passes each, and per-namespace top-40 search. This required no network. Across 60 searches per namespace, measured p50/p95/mean were ICAI 0.499/0.584/0.585 ms, firm 0.917/1.702/1.098 ms, and notifications 0.100/0.123/0.099 ms. The process RSS was 224.74 MB at measurement time. This repeat validates that local scoring remains sub-millisecond to low-millisecond for these matrices on this machine. It does not measure whole-query latency or isolate startup memory from Python and loaded corpus costs.

I attempted to rerun the complete NumPy/FAISS/Pinecone benchmark, but this environment’s virtualenv has no `faiss` module. The script stopped at import before Jina or Pinecone calls. The saved 120-request benchmark remains the evidence for the earlier FAISS and remote comparison. The new NumPy-only repeat does not substitute for FAISS verification.

For 40-result namespace parity, the saved report includes 88 Plus and 132 Pro comparison records. FAISS had identical IDs in the recorded comparisons and maximum score deltas near 1.2e-7. Pinecone comparisons had two observations with one boundary item differing, with up to 0.000543 score delta; investigate tie/near-tie order and float precision before asserting perfect identity. This is retrieval parity only. It does not demonstrate better answer correctness. No production replacement is made by this audit.

### Saved full workflow samples

- `outputs/request_timing_sample.jsonl` contains one deeply nested worker timing sample with a GLM draft error, Gemini fallback and GLM grounding success.
- `outputs/glm_budget_diagnostic.jsonl` contains one GLM draft connection timeout, a Gemini fallback and a successful GLM grounding call.
- `outputs/glm_retry_diagnostic.jsonl` contains one HTTP-200 GLM draft truncated at 4,096 output tokens, Gemini fallback and a successful GLM grounding call.
- `outputs/glm_latency.json` contains three earlier approved GLM runs. Their total times are 47.396 s, 31.332 s and 23.947 s. First run includes 10.343 s initialization and 16.969 s retrieval. Later runs show about 3.0 s and 2.05 s retrieval, but 13.515–17.812 s generation and 4.953–9.438 s quality verification. This is a three-case sample, not a percentile study.

## Experiment matrix requested by the brief

| Experiment | Status in saved artifacts | What is missing |
|---|---|---|
| One cold worker | Several traces contain initialization, but no controlled cold label or reset protocol | A deterministic fresh process, one plan, explicit cold marker and matching timestamps |
| Ten same-question warm requests | Not established by these listed trace samples | Ten complete uncached/identified runs, without conflating semantic cache hits |
| Ten different-question warm requests | Not established | Ten varied queries with same process and candidate/prompt characteristics recorded |
| Plus and Pro full path | Retrieval benchmark has both plans; full query benchmark is not a balanced Plus/Pro sample | Equivalent authorized accounts, controlled questions and verified status/results |
| Contextual follow-up | Conversation replay artifacts exist, but no timing matrix integrated into this audit | Per-step route decision and user-visible latency capture |
| Notification/amendment query | Notification namespace timings and retrieval checks exist | One controlled end-to-end run with evidence IDs, date and effective-date decision recorded |
| Generation fallback | Yes, in both GLM diagnostic traces and timing sample | Consistent per-attempt prompt/response metadata for every call |
| Human review | Policy code and prior examples exist | Controlled test with explicit trigger code, queue time, reviewer action and user display timestamp |
| Browser-to-first-useful-answer | Not measured end-to-end | Shared trace/query ID and UI render mark after approved answer is parsed |

## Recommended execution protocol

1. Use an isolated local database and existing corpus snapshot so query history does not pollute user data. Never edit the active Pinecone index or publish corpus changes.
2. Record Git revision, safe model IDs, plan, corpus hash, region, start time, cache state and process ID. Do not record API keys.
3. Run one clean cold process separately for Plus and Pro. Keep cold initialization separate from warm samples.
4. Run ten repeated queries and ten semantically varied queries per plan. Tag exact repeat/cache hit separately. If testing semantic cache, use an independent explicit cache-on/off pair.
5. Capture provider-reported usage and finish reason, status/error code, request/response byte counts and HTTP attempt/backoff spans. Do not log full prompts by default.
6. Add browser marks for submit, 202 received, first queued state, first approved answer payload received and React render. Do not call TTFB “first token” for non-streaming requests.
7. Report per-stage n, median, p95 with small-sample warning, mean, minimum and maximum. Keep question/model/plan cohorts separate. For nested spans, report inclusive and exclusive durations without summing parent and child.
8. Keep evaluation answers separate from retrieval ranking metrics. Do not claim answer accuracy improved from vector rank parity.

The current instrumentation does not yet record enough detail to execute this protocol without adding spans/metadata. The source code and saved artifacts support the partial conclusions above. The next engineering change should be instrumentation-only and privacy-bounded, followed by a controlled run. This audit does not implement those changes or replace Pinecone.

