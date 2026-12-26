# Conversation routing and vector retrieval experiment

## Scope

Current-first routing is implemented in `src/gst_rag/conversation.py` and called by the worker. Pinecone remains the serving backend. The local vector implementations are benchmark-only. Gemini, NeMo, reranking, verification, BM25 and corpus hashing were unchanged.

## Routing

- A self-contained question is searched independently, including a new topic.
- An explicit reference or elliptical question uses the nearest user question as context.
- Multiple plausible topics or unresolved references can trigger a clarification.
- Explicit replacements and a small set of named fact corrections replace the old value when it appears unambiguously.
- No rewriting model is called. Conversation history remains separate from documentary evidence.

This is a conservative rule-based prototype. Unusual phrasing, multiple entities, implicit topic switches and complex corrections can still be misclassified. Asking for a named topic allows the next turn to resolve the ambiguity. Historical answers remain subject to existing authorization checks.

## Eight-case replay

The isolated Pro SQLite worker replay used the eight previously pending questions and their recorded prior user questions. Prior assistant answers were not seeded. Each variant ran through the configured live guard, retrieval, generation and release policy. Legacy ran first for each case, so cache warmth, provider variation and network conditions can affect latency and outcomes. A 503 occurred in one legacy generation and one legacy verification. No quota response was observed.

| Question | Legacy outcome / seconds | Current-first outcome / seconds | Current-first evidence |
|---|---|---|---|
| Composition interstate purchases | Review / 20.82 | Approved / 11.30 | Composition chapter pp. 14–15, mixed with unrelated e-commerce excerpts |
| Services advances | Review / 6.72 | Approved / 17.05 | Time of supply and advances, chapter 40 pp. 17–18 |
| Transaction value | Review / 5.27 | Review / 12.09 | Section 15, chapter 12 pp. 6–9 |
| Reverse charge | Review / 7.54 | Review / 9.48 | Reverse-charge overview, chapter 40 pp. 42–43 |
| GST TDS | Provider error / 5.24 | Approved / 9.93 | ICAI TDS chapter pp. 2–24 |
| Exporter ITC refund | Verification unavailable / 8.32 | Approved / 13.51 | Refund chapter pp. 52–53 and 70 |
| GSTR-1 | Review / 4.15 | Approved / 7.77 | ICAI Returns p. 15 |
| GST audit | Review / 4.19 | Approved / 46.70 | Assessment and Audit, chapter 40 p. 3 |

Automatic approvals were 0/8 and 6/8. These are release-policy outcomes, not verified accuracy. The transaction-value draft failed claim support. The reverse-charge draft failed claim support and evidence completeness and had an evidence-gap flag. The legacy exporter case was refused after the verification provider failed.

The manual exploratory evidence rubric in `outputs/conversation_replay_assessment.json` records support for 1/23 listed requirements with legacy routing and 23/23 with current-first routing. These are post-hoc judgments on packed passages, not frozen benchmark recall. The criteria cover core points and do not establish full legal or temporal correctness. In particular, review the reverse-charge qualification, ITC statement in the advance answer, and ancillary statements in the TDS and refund answers. A formal independent correctness score was not established.

Legacy median elapsed time was 6.00 s and current-first 11.69 s. More drafts reached verification in the current-first run, and one Pinecone timeout produced a 33.92 s search. This comparison cannot isolate routing latency from provider behavior. Full evidence IDs, pages, timings and reason codes are in `outputs/conversation_replay.json`.

## Vector comparison

The active local corpus contains 2,807 records, each with an existing 1,024-dimensional Jina vector in the cache after the same privacy masking used at embedding time. The active snapshot has 637 ICAI, 1,880 firm and 290 notification records. Pinecone's unfiltered index statistics show 8,943 vectors across those namespaces, including older corpus versions. Retrieval filters by active corpus ID and model.

Float32 vectors alone use 11,497,472 bytes (10.97 MiB). Keeping both the original matrix and namespace matrices or FAISS indexes duplicates vector storage. The benchmark process measured roughly 265 MiB RSS at the recorded measurement point, including JSON caches, Python and both local index variants. Peak RSS was not sampled. A separate process measured about 31 MiB baseline, 46 MiB after corpus parsing, 201 MiB with the JSON vector cache and 212 MiB after building a matrix. A compact persisted float32 file could avoid retaining the JSON cache in a serving process.

Twenty independently authored queries were embedded once and reused identically across methods. Twelve were used for remote comparisons. No frozen held-out questions were used. Local search times include per-namespace top-40 selection and ID construction. Remote timings include metadata validation and HTTP. Results below are from the second run, which reused persistent connections per thread and namespace.

| Plan | Method | p50 ms | p95 ms |
|---|---|---:|---:|
| Plus | Sequential Pinecone | 5,527 | 15,107 |
| Plus | Parallel Pinecone | 4,267 | 13,408 |
| Plus | NumPy exact IP | 1.89 | 6.21 |
| Plus | FAISS IndexFlatIP | 1.79 | 5.18 |
| Pro | Sequential Pinecone | 3,585 | 14,338 |
| Pro | Parallel Pinecone | 660 | 7,100 |
| Pro | NumPy exact IP | 2.95 | 6.72 |
| Pro | FAISS IndexFlatIP | 2.51 | 7.47 |

The first run was also highly variable. These are small-sample search-only results, excluding embedding, generation and verification. Sequential and parallel use identical query vectors, but are not a controlled provider load test.

NumPy and FAISS matched all 100 plan/namespace/query comparisons, with maximum common-score difference about 1.2e-7. Pinecone differed by one item at the top-40 boundary in two distinct namespace/query pairs. Fetching the actual stored vectors showed zero normalized L2 difference for the four boundary vectors. Their local scores differed by about 0.000175 and 0.0000022 respectively. This is consistent with approximate search near a tie, though provider internals are unobserved. Local exact search can change downstream rankings.

Warm Pro local concurrency with one BLAS/FAISS thread per operation used 20 requests. NumPy p50/p95 was 0.98/1.41 ms at one worker, 3.14/4.57 ms at five, and 3.60/4.78 ms at ten. FAISS was 1.05/1.41, 2.94/4.45 and 2.97/5.57 ms respectively. Process CPU times and wall times are recorded in the JSON. Matrix construction was 8.37 ms and FAISS construction 11.76 ms, after about 5.15 s of snapshot/cache loading in that run. These measurements exclude other application components.

Four publication directories had modification times between November 20 and December 19. Directory timestamps are an imperfect proxy for update frequency. Any serving design needs versioned snapshots, atomic activation, access filtering, metadata checks and an independent notification lane. Publication currently verifies remote vectors before activation, so changing storage requires a coordinated publication design.

## Pinecone latency investigation

The index is serverless AWS us-east-1, on-demand, cosine, 1,024 dimensions. A direct network probe measured DNS 6.8 ms, TCP 238 ms and TLS 541 ms in the second run. These are separate probe timings, not attribution of each HTTP request. A further six-query probe measured fresh/persistent p50 of 1,529/506 ms for ICAI, 1,581/609 ms for firm and 1,926/765 ms for notifications. One request timed out and succeeded on retry. Results are in `outputs/pinecone_latency_probe.json`.

The notification namespace averaged approximately 21.5 KB per response. In the second benchmark its p50 was 1.76 s and p95 10.49 s with zero retries. A separate four-request persistent-session probe took 2.90, 1.79, 0.88 and 0.75 s. This shows connection reuse can help, with substantial remaining variance. One ICAI retry occurred in the benchmark. Pinecone supplied no Server-Timing header in the probe, so provider compute versus network and queueing cannot be separated. No evidence establishes notification data size as the cause.

## Recommendation

Keep Pinecone as baseline. Seek approval for a separate shadow-serving trial of exact NumPy search using immutable, compact float32 snapshots. It is simple and fast at this size. FAISS is a reasonable alternative if corpus growth or measured concurrency warrants it. No approximate index is justified by these measurements.

Before switching, test full-pipeline evidence parity, Plus/Pro isolation, notification coverage and publication/rollback behavior on a new development set. Independently evaluate the six approved answers for correctness and run a fresh held-out evaluation only after freezing the design. Keep the release policy unchanged.

## Reproduction

Run `python scripts/replay_conversation_routes.py` with configured live services for the isolated replay. It stops on Gemini 429. The script does not write the application database.

Run `python scripts/benchmark_vector_backends.py` with NumPy, optional `faiss-cpu`, Jina and Pinecone configured. Set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` for comparable local results. The script writes a local report and a query-vector cache. Reports contain private firm excerpts and should remain local.
