# 01 — Project story and truthful status

Snapshot: **20 November 2026**. Start with the problem and behavior, then name the tools.

## Thirty-second explanation

“Bharat GST is a source-based GST research assistant with a React interface and a Python backend. It searches an audited sample of ICAI material, a firm book and government notifications, then asks Gemini to draft an answer with traceable evidence. Access depends on the user's current plan. Ordinary supported answers can be released automatically, while exceptional cases stay private for admin review. I also built document ingestion, evaluated chunking strategies, added hybrid retrieval and documented the failures and limitations.”

## Two-minute explanation

“My main challenge was making the evidence trustworthy before generating text. The PDFs have tables, headings, exceptions and repeated page headers. I used Docling, compared fixed, hierarchical and token-aware hybrid chunks, and checked retrieval against original source spans. A full source audit exposed bad labels and structural errors, so I repaired them and preserved before/after artifacts.

“For retrieval, the current application can combine BM25 with Jina/Pinecone vector search using reciprocal rank fusion, then rerank the permitted candidates. Notifications have a separate applicability lane because similarity alone cannot handle effective dates. Gemini returns structured claims; the server validates source references and quotes and runs a separate grounding check before selecting the delivery path.

“I added current-database plan checks, private PDF access, identifier masking before covered external requests, bounded conversation context and asynchronous admin review. The working scope is a small locally exercised corpus and application. I have not established complete GST coverage, broad legal-answer accuracy or a live hosted rollout.”

## What the product is for

The user asks a GST question, sees a supported answer or an honest next state, and can continue the conversation. An admin maintains the document corpus, manages plans and handles difficult answers. This is a learning and interview project demonstrating an integrated RAG system. It is not an autonomous filing, payment, rate-certification or legal-advice service.

The loaded sample described in the reports is a **45-page firm-book chapter**, **10 selected ICAI pages** within a larger chapter, and **four reviewed clauses from three historical notifications**. The hosted vector sample contains **149 records**. Those are different units: pages, clauses and vectors should never be presented as interchangeable counts.

## Requirements that actually survived implementation

| Decision | Meaning in the project |
|---|---|
| Plus and Pro assigned manually | No payment/subscription checkout is required to demonstrate authorization |
| Plus = ICAI + notifications | New retrieval never uses firm-book evidence for Plus |
| Pro adds the firm book | Law, explanation and opinion from that book all stay Pro-only |
| Admin-only source uploads | Users cannot inject a private PDF into the shared corpus |
| Source/page references for users | Actual PDF download links remain admin-only |
| Follow-ups supported | Thread length can grow, but the model receives bounded context |
| Old approved answers survive downgrade | Retained history can be viewed; restricted evidence cannot be reused for a new Plus answer |
| Thirty-day answers | Retention/expiry exists; purge scheduling is a separate operation |
| Exceptional human review | The later user decision superseded the early blanket-review design |
| No forced case schema | Case discussion stays in source order rather than being rewritten into invented fields |
| Simple question composer | Calendar/topic selectors were removed; missing information is not fabricated |
| Central notifications first | State feeds and complete central-series coverage are not implemented |

## Current capability ledger

| Area | What exists | What must not be implied |
|---|---|---|
| Ingestion | Docling conversion, provenance, audited repairs, admin upload/staging/replacement | Every unknown layout or diagram is correctly understood |
| Retrieval | BM25, local dense, Pinecone, RRF hybrid modes, Jina reranking | Hybrid/reranking produced a measured general quality improvement |
| Generation | Live exercised Gemini adapter, structured output, local validators and grounding | Successful HTTP means correct GST advice |
| Access | Authentication, current-plan enforcement, ownership checks, private PDFs | Namespace names alone provide authorization |
| Privacy | Supported identifier masking at storage and covered provider boundaries | Perfect detection of every personal detail or past-data removal |
| Review | Private drafts, automatic release rules, admin edit/approve/refuse/clarify | A human has reviewed every answer or all reviewers are domain experts |
| Conversations | Persistent threads and three ancestor exchanges where permitted | Unlimited model memory or a general conversation summarizer |
| Notifications | Partial official discovery, versioned downloads, reviewed source publication | Complete/latest law or automatic resolution of all amendment chains |
| Assurance | NeMo local policies, RAGAS runner, Langfuse metadata adapter | Expert RAGAS accuracy, cloud trace visibility or a complete red-team evaluation |
| Frontend | User/admin workflows, real API and separate sample preview | A polished preview is proof of a live backend |
| Hosting | Vercel multi-service gateway/frontend files and Railway backend preparation | A public deployment, durable hosted data or proven container resource fit |

## What makes this more than an API wrapper?

The engineering work sits around the model: reconstructing source structure, checking evidence spans, enforcing plan isolation, handling temporal source metadata, distinguishing draft storage from public answers, surviving model/provider errors, and keeping experiments reproducible. The model is one component inside those constraints.

Do not argue that using many libraries makes a project advanced. Show a failure that a direct “PDF text → prompt” implementation would mishandle and explain the exact boundary that stops it.

## Questions about personal contribution

**“Did you build every line yourself?”** Be accurate about AI assistance. A defensible answer is: “I used an AI coding assistant during implementation and review. I directed the requirements, worked through the design changes and learned the implementation. I can trace the source-access flow, explain the benchmark and reproduce the important checks.” Only claim parts you can actually explain without reading generated answers.

**“What was the hardest part?”** Choose a real story: the ICAI structure repair; distinguishing model transport success from grounded output; follow-up context leakage after downgrade; or stateful deployment constraints. Explain one deeply instead of listing all four.

**“Why GST?”** The domain forces useful engineering questions about exceptions, effective dates, source provenance and different access levels. It also reveals the limit of retrieval: relevant text does not by itself establish current law.

**“What are you proudest of?”** A strong answer is identifying and reporting failures rather than hiding them: the held-out tie, the strict Pinecone score mismatch, the real-book prompt failures and the unfinished deployment. These make the successful claims more credible.

**“Is it production-ready?”** “No. The local workflow is implemented and exercised, but broader expert evaluation, complete source coverage, deployment verification, operational monitoring and load testing remain. I deliberately scoped it as a resume project.”

## Three claims you can defend

1. “I compared chunking methods under shared parsing/tokenizer conditions and used source-span evidence labels.” Explain the small, source-close dataset and the held-out tie.
2. “I enforce access throughout retrieval and delivery.” Explain current DB plans, candidate filtering, private storage and downgrade-safe reuse.
3. “I debugged the whole pipeline.” Explain a parser defect, a context-budget defect and a generation-contract defect as different failure classes.

Source trail: [original brief](90_project_notes/PROJECT_BRIEF.md), [capstone comparison](90_project_notes/PLAN_AND_CAPSTONE_COMPARISON.md), [latest hybrid report](90_project_notes/BACKEND_15_HYBRID_RETRIEVAL.md), [hosting state](90_project_notes/VERCEL_SERVICES.md).
