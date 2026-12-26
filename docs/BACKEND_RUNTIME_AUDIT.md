# Bharat GST backend runtime audit

Reviewed the working tree, effective local configuration, and active corpus on 21 November 2026. The local health probes did not establish that either server was listening from this session. “Configured” means the next local launch selects the feature. Provider and browser verification below refers to recorded runs unless indicated otherwise.

## What the working application uses

| Area | Code | Role and status |
|---|---|---|
| HTTP entry point and schemas | `api.py`, `models.py`, `auth.py` | FastAPI over Uvicorn. Argon2 password verification, signed JWT identity, current DB roles and Plus/Pro entitlement, admin route checks, separate public and private response fields. |
| Application state and chat jobs | `store.py`, `service.py` | SQLite stores users, questions, private drafts, review events, and released answers. A single background thread processes queued chats. The API returns 202 and the UI polls. Three ancestor exchanges can contribute bounded conversation context. Queries expire after 30 days. The maintenance command performs physical cleanup when run. |
| Evidence and artifact storage | `service.py`, `vector_store.py` | The local active corpus JSON and registered PDFs are authoritative. Pinecone stores vectors and identifying metadata. The backend checks remote results against that snapshot and hydrates the evidence locally. |
| Retrieval and fusion | `benchmark.py`, `hybrid.py`, `vector_store.py`, `service.py` | Configured as `hybrid`. BM25 ranks permitted book text. Jina embeds queries and Pinecone searches allowed namespaces. RRF with `k=60` combines ranks into up to 24 book candidates. Parts of the module called `benchmark.py` are real runtime dependencies, including BM25, access helpers, and the Jina adapter. |
| Reranking and prompt packing | `rerank.py`, `token_budget.py`, `notifications.py` | Jina v3.5 listwise reranker sees actual candidate text and returns up to eight. On reranker failure, initial order survives. A cached Jina tokenizer determines the 2,048-token evidence budget. The reviewed-notification lane considers topic and date separately from book ranking. |
| Draft and release | `generation.py`, `quality.py`, `store.py` | Gemini 3.5 Flash Lite is configured. It produces structured claims with supporting quotes. Local validation checks source IDs, source types and quote text. A separate Gemini grounding pass is part of the routine automatic-release path when eligible. Risk and entitlement checks decide release, clarification, safe response, or private admin review. High-risk drafts can bypass the automated grounding check and go to review. |
| Privacy and local policies | `privacy.py`, `guardrails.py`, `rails/` | Supported identifier masking protects new questions and covered external payloads. NeMo executes local input and output policies. The local flag is on. Privacy masking and permissions are separate from NeMo. The local Gemini setting permits firm passages for authorized Pro retrieval. Keep that permission scoped to the local setup when preparing a public demo. |
| Published notification catalogue | `public_notifications.py`, `api.py` | Signed-in users can see metadata projected from notifications already in the active snapshot. This route does not check government sites on each request. |

The active corpus contains **1,899 records**: **1,880** from the eight firm-book chapters, **15 ICAI** and **4** notification clauses. The previous Chapter 7 PDF is archived for historical citation access. The last recorded live refund check retrieved Chapter 33 for Pro and no firm material for Plus. Jina, Pinecone and Gemini keys are present locally. The refund check was retrieval-only.

## Source administration, maintenance and scheduled imports

| Area | Code | Role and status |
|---|---|---|
| Admin PDF ingestion | `uploads.py`, `ingestion.py`, `chunking.py`, `structure.py` | Validates bounded PDF bytes and SHA-256, runs Docling on CPU, creates private chunks and retains original provenance. The upload worker is enabled locally. The app accepts PDFs. The eight Word files went through a separate local Word-to-PDF step. The batch's exact split repair and diagram carry-forward were operator work, so new PDFs can still require manual repairs. |
| Review and publication | `notification_publication.py`, `uploads.py`, `vector_store.py` | Operator/admin approves source metadata, prepares a snapshot, runs embedding and index verification, then activates. Despite its filename the publication module handles books too. Admin-only PDF routes authorize viewing. The eight-book publication was verified against the real Pinecone index and activated locally. |
| Official notification discovery | `notification_feed.py`, `notification_sync.py` | Allowlisted fetcher, bounded discovery and versioned downloads for selected GST Council Central Tax and Central Tax (Rate) listings. Uses Docling for private staging when configured. Coverage is partial. |
| Hosted scheduler | `sync_jobs.py`, `scripts/trigger_notification_sync.py`, `.github/workflows/notification-sync.yml` | GitHub triggers an authenticated, idempotent job on the reachable backend. Scheduled for 01:47 UTC / 07:17 IST, with a manual dispatch option. Backend flag is off locally and the sync secret is absent. The workflow exists on disk and in Git. No enabled hosted schedule or real hosted run was established. Review and publication remain explicit. |
| Management and local setup | `manage.py`, `local_demo.py`, `scripts/start-local.ps1` | Bootstrap admin, create local demo accounts, run local services, and explicitly purge expired query artifacts. These are operator tools. A hosted demo should have separate accounts and state. |

Docling, Transformers, CPU Torch and the parser models belong to the ingestion workload. PDF structure validation uses pypdf. Query-time token counting uses a cached tokenizer file through `tokenizers`; it does not invoke Docling or run Torch model inference on each question. The current package and Dockerfile still install ingestion dependencies, so disabling a worker alone does not make the image small. Splitting runtime dependencies is a packaging change to test if free-tier fit matters.

## Implemented but optional, offline or historical

- **Langfuse** (`telemetry.py`): metadata-only instrumentation is in the app. The local flag is on, but required credentials are missing, so no cloud trace export is active. Answer delivery is designed to continue if tracing fails.
- **RAGAS** (`evaluation.py`, `scripts/evaluate_ragas.py`): explicit offline evaluation for faithfulness, answer relevancy, and reference-free context precision. Prior smoke used fictional data. It is outside the serving path.
- **Alternative retrieval modes** (`hybrid.py`, `service.py`): BM25-only, local Jina cosine, Pinecone-only and `hybrid_jina` exist for comparisons or alternative runs. They are not the selected chat configuration.
- **Chunking experiments** (`cli.py`, `chunking.py`, `benchmark.py`, `experiment_history.py`): fixed, hierarchical and Docling hybrid variants, parent/neighbour expansion, frozen evaluations. Parent expansion is not the chat packing policy. Preserve these as project evidence.
- **Operator scripts** under `scripts/`: source preparation, audit, embedding/index setup, benchmarking, diagnostics, live smokes, fixture runners and guide generation. These execute only when called. The archived pdfplumber prototype has no current runtime entry point.
- **Concepts absent from application**: LangChain/LangGraph orchestration, ColBERT, RAPTOR, multi-query fan-out, a semantic router, iterative multi-hop retrieval, calibrated relevance thresholds, Redis/Celery, and automated legal-truth verification. Transitive dependency presence does not establish application use.

## What is needed for each demo

| Demo | Needs | Can be left out |
|---|---|---|
| **Static portfolio preview** | The already-built React bundle and a static host. Existing preview uses local fixtures and can show both researcher and admin flows. | Python backend, accounts, provider keys, SQLite, Pinecone, staging, and all workers. |
| **Static preview with a real notification list** | A new, small discovery-only export that publishes official metadata JSON, plus a frontend consumer. The existing allowlisted fetcher can be reused. | PDF download, Docling, embeddings, Pinecone mutation, Gemini and admin publishing for this display-only feed. This feature does not exist yet. |
| **Live chat with prepared sources** | One running FastAPI worker, private corpus + registered PDFs, cached tokenizer, SQLite, real account/JWT config, and Jina/Pinecone/Gemini for the full pipeline. Add a separate demonstration corpus and set query limits for an unrestricted public link. | Scheduled import, uploads, RAGAS and Langfuse. Keep NeMo and privacy/access boundaries for the full demonstration. |
| **Full hosted admin and notification ingestion** | Persistent backend volume, parser dependencies and model assets, enabled workers, authenticated scheduler and tested publication path. Use one backend instance under the current design. | Separate broker or database server at the current scale. A Vercel gateway is only needed if using the prepared same-origin split. |

## Deployment and next priorities

1. **Choose the demo scope before packaging.** The root `vercel.json` selects the Vite frontend and `hosting/gateway` FastAPI service. The gateway forwards `/api/*` to `GST_BACKEND_URL` and is stateless. Root `app.py` is the earlier local ingress fixture, not the configured Vercel backend. The Railway Dockerfile, container preflight, and persistent volume configuration are prepared. A Linux image build and a live hosted rollout were not established. The current Git checkout has substantial changes beyond the tracked commit, including deployment files. An import from Git alone does not include the complete working tree.
2. **Separate serving from ingestion if free-tier fit is the goal.** Measure a minimal live chat container and cold starts. Validate the actual checkout, persistent storage and provider budgets before promising always-on service. Current retrieval initialization fetches every expected vector when a new retrieval service starts, including after a snapshot change. That is a real cold-start cost as the corpus grows. Keep full verification at publication and assess a cheaper serving readiness path separately.
3. **Put a public query budget in place before anonymous live chat.** Existing schemas and retrieval bounds constrain a request. They do not provide per-user or per-IP admission limits, a daily provider spend cap, or capacity guarantees. Use a separate demo corpus and state.
4. **Treat cron as a separate feature.** Deploy and smoke-test the backend, set the dedicated secret and URL, dispatch one real staging run, then enable the schedule. Confirm the worker has the Docling assets. The Dockerfile defaults disable uploads and scheduled notification ingestion and select BM25 with reranking off, so add explicit settings for the feature set being demonstrated.
5. **Preserve measurement scope.** The live sample checks and frozen chunking experiments show how different stages work. A fresh labelled BM25/dense/RRF/reranked comparison and broader grounded-answer evaluation remain necessary to quantify quality gains. A full GST coverage claim is outside the current corpus.

Provider credentials and the private corpus contents are deliberately absent from this report. Paths in the tables are relative to `src/gst_rag/` unless otherwise shown.

Audit verification: 28 focused hybrid retrieval, reranking, and masking tests passed. This audit did not generate live answers or replay the scheduled importer.
