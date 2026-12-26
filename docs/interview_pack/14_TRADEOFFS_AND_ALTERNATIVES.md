# Tradeoffs and alternatives

| Choice | Why it works here | When I would choose differently |
|---|---|---|
| RAG over fine-tuning | Sources change, and answers need traceable evidence and plan restrictions | Fine-tune for a repeated output style or classification task with a fixed labelled set, while retaining evidence retrieval |
| Docling over plain extraction | Source structure, tables and pages matter to citations | Use simpler extraction for consistently clean documents if provenance and quality checks pass |
| Token-aware hybrid chunks | Retains structural context with a bound in the tested configuration | Use fixed windows as a cheap baseline. Consider embedding-driven splits only after measuring boundary failures |
| Child context over unconditional parent expansion | Tested child coverage was already strong under a fixed budget | Add measured selective expansion when rules and exceptions repeatedly fail to fit together |
| Local exact cosine for experiments, Pinecone for the app | Exact search isolates embedding/chunk effects. Hosted search demonstrates managed vector retrieval | Choose a persistent local index or pgvector if consolidation, control or cost wins for the actual workload |
| RRF over adding raw scores | BM25 and dense scores have incompatible scales | Consider learned/weighted fusion only if development data supports better results across query types |
| Reranker over expanding top-K blindly | Reranking concentrates candidate evidence into the context budget | Turn it off if controlled runs show little gain for its added time/cost |
| Explicit Python orchestration over LangGraph | Small bounded pipeline with a clear state model | Introduce graph orchestration when branching and resumable flows become hard to maintain |
| SQLite and one worker over Postgres and queue services | Durable local demo with few dependencies | Migrate when concurrent writes, shared workers and horizontal scale are measured needs |
| Polling over streaming text | Results wait for validation, and asynchronous review may take longer than a browser connection | Add SSE for state updates if polling becomes costly. Stream approved content only after checks |
| Structured candidate plus quote and judge checks | Provides distinct failure points and traceable citations | Consider backend-owned quote spans or separately assessed judges if input noise persists |
| Narrow local rails and masking | Low-latency, inspectable checks for supported patterns | Add specialist detection against a scored representative dataset; retain hard access controls |
| Metadata-only traces | Diagnoses timings and stage counts while limiting content export | Add tightly scoped private investigation tools if anonymous traces cannot support incident diagnosis |
| GitHub schedule + durable job | Lightweight trigger with persisted work and explicit publication | Shift to a managed scheduler if timing guarantees or operations warrant it |
| Persistent backend plus Vercel ingress | Reuses the application's store and worker contract | Move to a single container host for simpler routing, or migrate state to managed services before scaling functions |

Practice follow-ups. For each row give one drawback of your own choice, one trigger that changes the decision, and one measurement that would settle it. A small project benefits from fewer moving parts, while the capstone expects measured evidence about quality, cost and drift. See [the original comparison](90_project_notes/PLAN_AND_CAPSTONE_COMPARISON.md).
