# Bharat GST — interview study pack

Prepared from the local repository on **20 November 2026**. This is an explanation of the project that exists, its recorded experiments, and sensible next steps. It is not a claim that every possible interview question is covered or that the application is a verified GST adviser.

## Read this first

The strongest project story is: **I built and investigated an evidence-based application, found real failures in parsing, context construction and generation, and added explicit boundaries for privacy, source access and answer delivery.** The small benchmark, incomplete notification corpus and unfinished hosting are part of the honest story.

The project has a working locally exercised application. Combined BM25/vector search, RRF and reranking are implemented. Vercel and persistent-backend deployment files are prepared; the recorded state does **not** establish a live public deployment. No new provider calls, application regression run or cloud deployment were performed just to write this pack.

## File-by-file route

| Read | File | What you should be able to explain afterward |
|---|---|---|
| 1 | [Project story and truthful status](01_PROJECT_STORY_AND_STATUS.md) | What you built, who uses it, what is demonstrated and what is unfinished |
| 2 | [Architecture and every main flow](02_ARCHITECTURE_AND_END_TO_END_FLOWS.md) | Walk from PDF to answer, user to admin, and update to publication |
| 3 | [PDF ingestion and chunking](03_PDF_INGESTION_AND_CHUNKING.md) | Why Docling, the three chunkers, parents, tables and structural repairs |
| 4 | [Retrieval, hybrid search and reranking](04_RETRIEVAL_HYBRID_AND_RERANKING.md) | Embeddings, BM25, Pinecone, RRF, reranking and budgets |
| 5 | [Benchmarks and measured results](05_BENCHMARKS_AND_MEASURED_RESULTS.md) | Read the actual numbers without claiming chatbot accuracy |
| 6 | [Experiments and bug stories](06_EXPERIMENT_HISTORY_AND_BUG_STORIES.md) | Explain symptoms, root causes, code changes and evidence |
| 7 | [Gemini, prompts and grounding](07_GEMINI_PROMPTS_AND_GROUNDING.md) | Why HTTP success is not answer quality; layered validation |
| 8 | [Privacy, authentication and access](08_PRIVACY_AUTH_AND_ACCESS_CONTROL.md) | PAN/GSTIN masking, plans, namespaces, private PDFs and downgrades |
| 9 | [Human review and memory](09_HUMAN_REVIEW_AND_CONVERSATION_MEMORY.md) | Exceptional review, clarification, follow-ups and history boundaries |
| 10 | [NeMo, RAGAS and Langfuse](10_NEMO_RAGAS_AND_LANGFUSE.md) | What each tool actually does here and what remains unverified |
| 11 | [Backend, database and jobs](11_BACKEND_DATABASE_AND_ASYNC_JOBS.md) | Transactions, revisions, idempotency, imports and recovery |
| 12 | [Frontend and full-stack flow](12_FRONTEND_AND_FULL_STACK_FLOW.md) | React state, polling, admin screens and public/private responses |
| 13 | [Hosting and operations](13_HOSTING_OPERATIONS_AND_DEPLOYMENT.md) | Vercel routing, persistent storage, gateway limits and deployment blockers |
| 14 | [Tradeoff decision book](14_TRADEOFFS_AND_ALTERNATIVES.md) | Why one choice over another, and when you would change it |
| 15 | [Failure and design scenarios](15_INTERVIEW_SCENARIOS_AND_FAILURE_DRILLS.md) | Diagnose unfamiliar situations instead of reciting definitions |
| 16 | [Cross-topic interview questions](16_INTERVIEW_QUESTIONS_AND_FOLLOWUPS.md) | Give short answers and survive deeper follow-up questions |
| 17 | [Future improvements and capstone gaps](17_ROADMAP_AND_CAPSTONE_GAPS.md) | Prioritize next work with a measurable acceptance criterion |
| 18 | [Revision, demo and resume guide](18_REVISION_DEMO_AND_RESUME.md) | Prepare a demo, a whiteboard explanation and credible resume bullets |
| 19 | [Glossary and code map](19_GLOSSARY_CODE_MAP_AND_COMMANDS.md) | Find the implementation behind a term or claim |
| 20 | [Evidence and reading index](20_EVIDENCE_AND_OFFICIAL_REFERENCES.md) | Check provenance, dates and original reports |
| 21 | [RAG study notes with Bharat GST annotations](21_RAG_STUDY_NOTES_WITH_BHARAT_GST.md#part-vi--how-bharat-gst-applies-these-rag-notes) | Map general RAG concepts to this project's implementation, experiments, and gaps |

## How to study

**Two-hour preparation:** read 01, 02, the measured-results table in 05, 14, and the demo in 18. Practise five scenarios from 15 aloud.

**Deep preparation:** follow files 03–13 with the corresponding code open. For each topic, answer: what problem, what implementation, what evidence, what limitation, what would change the decision?

**AI/GenAI role:** emphasize 03–10, then 15–17. **Backend role:** emphasize 02, 08, 09, 11, 13 and concurrency scenarios. **Full-stack role:** emphasize 01, 02, 08, 11–13 and the demo. These are different views of the same project, not three different implementations.

Do not memorize every sentence. Draw the system, trace one example, explain one bug, and defend one tradeoff. That produces better answers than a list of tool names.

## Labels used throughout

- **Implemented:** code exists. This alone says nothing about a real provider or cloud run.
- **Offline tested:** deterministic/local tests exercised behavior, often using fake providers.
- **Live observed:** a recorded actual provider/browser request worked or failed under described conditions.
- **Measured:** a stated metric with a specific dataset, denominator and snapshot.
- **Prepared/pending:** implementation or configuration exists, but the required real-world verification remains.
- **Proposed:** a future option, not a completed feature or experiment.

Past test totals overlap. Do not add 480 backend tests, 15 hybrid tests and 13 gateway tests and call that a new verified total. The latest documented full run predates some focused additions.

## Historical notes are included

[90_project_notes](90_project_notes/README.md) contains copies of the original project reports. They intentionally preserve the sequence of work. A sentence such as “Gemini has not been live tested” can be true in an early report and obsolete now. Use this curated pack and the latest code for current behavior; use the archive for what happened then.

The source repository is **C:/Users/madha/Documents/ChatGPT/gstrag**. This study folder does not contain the application, private PDFs, user database, API keys, cached embeddings or raw model transcripts. Code paths in these notes are relative to that repository unless an absolute link is provided.

When future code changes, update the status, relevant chapter and results ledger together. Keep dated old measurements as old measurements.
