# Evidence and official references

| Claim family | Read the original record |
|---|---|
| Source selection, rights scope and PDF pages | [Source catalogue](90_project_notes/SOURCE_CATALOG.md), [source audit](90_project_notes/SOURCE_AUDIT.md) |
| Chunking changes and held-out results | [Initial experiment](90_project_notes/EXPERIMENT_01.md), [frozen firm experiment](90_project_notes/EXPERIMENT_02_REPAIRS.md), [ICAI before/after](90_project_notes/EXPERIMENT_04_STRUCTURE_REPAIR.md) |
| Notice selection and update handling | [Experiment](90_project_notes/EXPERIMENT_05_NOTIFICATIONS.md), [import](90_project_notes/BACKEND_04_NOTIFICATION_SYNC.md), [publication](90_project_notes/BACKEND_05_SOURCE_PUBLICATION.md), [schedule](90_project_notes/BACKEND_06_HOSTED_SYNC.md) |
| Similarity, reranking and RRF | [Pinecone](90_project_notes/BACKEND_02_PINECONE.md), [reranking](90_project_notes/BACKEND_13_RERANKING_AND_CONVERSATIONS.md), [RRF](90_project_notes/BACKEND_15_HYBRID_RETRIEVAL.md) |
| Live provider and output failures | [Schema repair](90_project_notes/BACKEND_08_GEMINI_LIVE_CHECK.md), [rerun trace](90_project_notes/BACKEND_09_PIPELINE_TRACE.md), [prompt/context evaluation](90_project_notes/BACKEND_10_PROMPT_CONTEXT_EVAL.md) |
| Browser workflows and review | [Local live flow](90_project_notes/BACKEND_11_LOCAL_BROWSER_FLOW.md), [selective review](90_project_notes/BACKEND_12_SELECTIVE_REVIEW.md), [conversation improvements](90_project_notes/BACKEND_13_RERANKING_AND_CONVERSATIONS.md) |
| Privacy and assurance | [Privacy, NeMo, RAGAS and Langfuse](90_project_notes/BACKEND_14_ASSURANCE_AND_PRIVACY.md) |
| Hosting | [Vercel routing and verification](90_project_notes/VERCEL_SERVICES.md), [Railway preparation](90_project_notes/RAILWAY_BACKEND.md) |
| Milestone history and rubric | [Original project brief](90_project_notes/PROJECT_BRIEF.md), [rubric comparison](90_project_notes/PLAN_AND_CAPSTONE_COMPARISON.md) |

Use vendor documentation for general concepts and the actual code/reports for Bharat GST behavior.

- Docling's chunking concepts explain hierarchy and token-aware splitting and merging. [Docling chunking](https://docling-project.github.io/docling/concepts/chunking/)
- Pinecone's documentation explains targeting a namespace for search, while Bharat GST code determines which caller gets which namespaces. [Pinecone namespaces and multitenancy](https://docs.pinecone.io/guides/data/implement-multitenancy)
- RAGAS documents the evaluation metrics. The project's fixture and scripts show which metrics were run here. [RAGAS metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/)
- Vercel documents independent builds and rewrite routing in multi-service projects. [Vercel Services](https://vercel.com/docs/services)

When two reports differ, identify their milestone dates. For implementation questions use the current code. For test totals and live behavior quote the run's exact limits. An early guide uses future tense for hybrid search because it predates the November implementation.
