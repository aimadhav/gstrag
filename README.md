# Bharat GST

**A document-backed research assistant for Indian Goods and Services Tax.** Bharat GST searches tax books, checks dated government notifications, and gives reviewers the exact PDF pages behind a proposed answer.

[Try the demo](#try-the-demo) · [Architecture](#architecture) · [Benchmarks](#benchmarks) · [Run locally](#run-locally)

> **What changes if the same transaction happens one day later?**
>
> In the [renewable-energy benchmark](docs/EXPERIMENT_05_NOTIFICATIONS.md), a notification issued on 30 September 2021 took effect on 1 October. A search can return the same passages for both dates. Bharat GST checks the effective date separately and keeps the full two-page condition together when it applies.

## Try the demo

With Node.js 22.12+ installed, run these commands from the repository root. The preview uses sample data and needs no API keys.

```bash
cd frontend
npm ci
npm run dev
```

Open [localhost:5173](http://127.0.0.1:5173/). Choose **Preview workspace** to explore a research conversation, then **Admin preview** to inspect the evidence and review controls behind a response.

## Architecture

```mermaid
flowchart TD
    A[React + TypeScript] --> B[FastAPI · authenticated question]
    B --> C[SQLite queue · background worker]
    C --> D[Check current account permissions]
    D --> E[Search permitted book passages]
    D --> F[Check notification topic and effective date]
    E --> G[Assemble evidence within token budget]
    F --> G
    G --> H[Gemini draft and citation checks]
    G --> I[Manual drafting]
    H --> J[Private review workspace]
    I --> J
    J --> K[Approved answer, clarification or refusal]
```

### Who can see which sources?

The backend resolves the account's current plan before every retrieval. A downgrade preserves earlier answers during the 30-day retention window while restricting new follow-ups to the remaining sources.

| Pinecone namespace | Contents | Plus | Pro |
| --- | --- | :---: | :---: |
| `icai_books` | ICAI study material | ✓ | ✓ |
| `notifications` | Reviewed government notifications | ✓ | ✓ |
| `firm_books` | Proprietary commentary and opinions | — | ✓ |

The [retrieval layer](src/gst_rag/vector_store.py) checks returned IDs against the permitted local corpus. Reviewers can open protected PDF pages. Readers receive source and page references with the approved answer.

### How does new material enter the index?

1. **Discover.** An opt-in [daily GitHub Actions job](.github/workflows/notification-sync.yml) requests an authenticated import from selected GST Council listings. A stable request ID prevents duplicate jobs on retries. Administrators can also upload or replace PDFs.
2. **Parse.** The worker identifies document versions by SHA-256 and stages Docling output with page provenance. Reviewed outlines keep running headers and standalone numbers from splitting a section incorrectly.
3. **Publish.** An administrator reviews the staged material. The [publication workflow](docs/BACKEND_05_SOURCE_PUBLICATION.md) verifies the candidate index before activating it. Replaced PDFs remain available for historical citations.

The [scheduler](docs/BACKEND_06_HOSTED_SYNC.md) requires configuration on both GitHub and the backend. The sample covers selected historical provisions from three central notifications. Coverage of subsequent amendments and state notifications is incomplete.

## Benchmarks

**Can the model see every passage it needs, including the exception?** The [chunking experiment](docs/EXPERIMENT_02_REPAIRS.md) labels evidence by source span so the same questions can score three different ways of splitting a 45-page chapter.

| Chunking method | Mean evidence Recall@5 · 18 development questions | Complete context · 9 held-out questions | Held-out MRR@10 |
| --- | ---: | ---: | ---: |
| Fixed windows | 97.22% | 9/9 | 0.8889 |
| Hierarchical | 87.50% | 9/9 | **0.9444** |
| Hybrid | **100%** | 9/9 | 0.8704 |

Hybrid chunking led hierarchical chunking by **12.5 percentage points** on development Recall@5. All three methods supplied complete evidence on the nine answerable held-out questions. Hierarchical chunking ranked the first relevant result highest on average. These metrics measure evidence retrieval. Generated answers require a separate correctness evaluation.

| Engineering check | Observed result |
| --- | --- |
| [PDF structure repair](docs/EXPERIMENT_04_STRUCTURE_REPAIR.md) | **98/98** audited ICAI references mapped to the expected parent section after repair. |
| [Date-sensitive retrieval](docs/EXPERIMENT_05_NOTIFICATIONS.md) | **12/12** expected date and status outcomes with supplied topics and dates. All **7/7** evidence-labelled cases retained the required passages. |
| [Pinecone vs. local cosine search](docs/BACKEND_02_PINECONE.md) | The same ten results appeared for **12/12** queries. Their exact order matched on **10/12**. |

## Run locally

### Parse a PDF you have permission to use

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run from the repository root with a fresh output directory. The first run downloads Docling models. Add `--ocr` to the parse command for scanned pages.

```bash
uv sync --locked --python 3.12
uv run gst-rag parse "your-book.pdf" --source-type firm_book --output data/processed/my_document
uv run gst-rag chunk data/processed/my_document
```

To compare chunkers on your own questions, follow the [source labelling and benchmark protocol](docs/EXPERIMENT_01.md). The original books, extracted text, labels and embeddings stay outside Git.

### Start the authenticated workspace

The API expects a prepared corpus and registered PDFs. The [corpus preparation script](scripts/prepare_api_corpus.py) uses project-specific book and notification artifacts. A fresh clone can run the preview and PDF pipeline independently. Once those corpus inputs are available, run the following from the repository root.

```bash
uv run python scripts/prepare_api_corpus.py
uv run python -m gst_rag.manage init-admin --username admin
uv run uvicorn gst_rag.api:create_app --factory --host 127.0.0.1 --port 8000
```

Use a single server process for the SQLite worker. Open the [API docs](http://127.0.0.1:8000/docs) or sign in through the React app. See the [account and review guide](docs/BACKEND_01_FASTAPI_SQLITE.md) for the first user setup.

The default retrieval mode is local BM25. Configure [Jina and Pinecone](docs/BACKEND_02_PINECONE.md) for dense search or [Gemini](docs/BACKEND_03_GEMINI_DRAFTS.md) for structured drafts using [.env.example](.env.example). Manual drafting remains available without a generation key.

### Run the test suites

After installing the Python and frontend dependencies, run from the repository root.

```bash
uv run python -m unittest discover -s tests -v
npm --prefix frontend test
```

## Development snapshot

The published version supports BM25, local Jina cosine search and Pinecone as separate retrieval modes. A newer local build combines BM25 and Pinecone using reciprocal rank fusion, then reranks the merged passages with Jina. This is a separate experiment from the **hybrid chunking** benchmark above.

The local build also adds identifier masking before external requests, NeMo Guardrails, selective human review, offline RAGAS evaluation and optional Langfuse tracing. These additions are pending publication.
