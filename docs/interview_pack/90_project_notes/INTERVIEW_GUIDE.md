# Bharat GST Interview Guide

<!-- page: cover | FIELD GUIDE | Bharat GST | Architecture decisions and interview preparation -->

A practical guide for GenAI, AI and ML, backend, and full stack interviews.

104 core questions with probing follow ups, decision comparisons, actual failure stories, evaluation results, and future experiments.

Prepared 1 November 2026. Implementation evidence is a local snapshot; the latest saved assurance checks are from 28 October. This document does not claim that all tests or provider calls were rerun today.

Use this guide to understand and explain the work. It is not a script for claiming experience, legal expertise, production traffic, or benchmark results that you do not have.

<!-- page: contents | START HERE | How to use this guide | Read for the role and rehearse the reasoning -->

## Choose a preparation route

| Time or role | Read first | Practice next |
|---|---|---|
| 20 minutes | Pitch, system map, evidence ledger, final revision sheet | Explain one decision and one failure without notes |
| GenAI or AI and ML | Parsing through citations; evaluation and RAGAS | Chunking experiment, grounding limits, fair ablations |
| Backend | Access control, workers, database, publication | Downgrade race, restart recovery, deployment boundaries |
| Full stack | User flow, frontend, authentication, admin review | Polling, stale revisions, safe rendering and state transitions |
| System design | Decision tables, failure matrix, scaling and roadmap | Design a migration with measurable acceptance criteria |

## Answer in four moves

State the decision. Explain the constraint that made it reasonable. Give actual evidence or a concrete example. Finish with a limitation and the condition that would make you change it. Avoid listing libraries without explaining their jobs.

> Say: "SQLite keeps this single-host demo simple and durable. I would add Postgres and a broker when measured write contention or multiple workers justify the operational cost. That migration is untested."

## Navigation

Use the clickable index below. PDF bookmarks expose all individual chapters. Each core question includes an "If pressed" prompt. Proposals and observed failures are labelled separately.

<!-- index -->

<!-- page: status | EVIDENCE AND SCOPE | What exists and what is unproven | Keep this distinction clear in every answer -->

| Area | Implemented or observed | Boundary to disclose |
|---|---|---|
| Documents | One 45-page firm chapter, a ten-page ICAI topic slice, four clauses from three historical notifications | Not a complete GST library or amendment history |
| Ingestion | Docling, repaired structure, hybrid chunks, source/page provenance, Jina embeddings and Pinecone | Audited layouts have specific reviewed repairs; arbitrary PDFs can fail |
| Chat | Plan-filtered retrieval, book reranking, Gemini drafting and separate grounding, citations, bounded follow ups | No measured general legal-answer accuracy or complete current-law assurance |
| User and admin | Manual Plus/Pro, private drafts, asynchronous decisions, upload/replacement, all-conversation visibility | Single-host application, not a proven distributed service |
| Assurance | Real NeMo local policies, supported-identifier masking, RAGAS runner, Langfuse SDK integration | NeMo actions are deterministic; RAGAS domain benchmark and Langfuse cloud visibility remain unverified |
| Operations | Durable import jobs and opt-in GitHub schedule code | Hosted schedule and public deployment are not verified |

## Evidence you can quote with its scope

- Last saved full backend suite: 458 passing tests. A later focused assurance run passed 10 tests, including a new startup test; do not add those to 458 as if they were all unique.
- Frontend: 95 tests passed and the production build passed in the saved assurance milestone.
- Two recent ordinary live requests, a concept question and a referential follow up, each took about 11 seconds. These are observations, not p95 or an SLA.
- RAGAS live smoke: one fictional example, not a GST golden set. Langfuse used an in-memory SDK exporter in tests; cloud credentials are still pending.

## Do not claim

No 100 percent chatbot accuracy, universal hybrid superiority, guaranteed PII detection, comprehensive legal freshness, distributed exactly-once delivery, production compliance certification, or completed capstone rubric. The project is an AI-assisted engineering project; demonstrate your understanding rather than claiming every line was handwritten.

<!-- page: pitch | PRESENT THE PROJECT | Your opening explanation | Adapt the detail to the interviewer -->

## A 30 second introduction

"Bharat GST is a document-backed GST research assistant. I used Docling to preserve document structure, Jina and Pinecone to retrieve permitted evidence, and Gemini to produce structured answers with citations. The backend enforces Plus/Pro access and keeps exceptional answers private for admin review. I also added identifier masking, NeMo policies, an offline RAGAS evaluator and optional Langfuse tracing. The main lesson was that retrieval, source freshness and answer correctness need separate checks."

## A 90 second explanation

"I started with an actual book chapter and inspected the parsed output before choosing a chunker. I compared fixed, hierarchical and hybrid chunks using source-span labels and a fixed context budget. Hybrid looked promising on development questions, but the held-out coverage was a tie, so I kept that limitation in the results.

"The app separates document ingestion from questions. Admin uploads are staged, inspected and activated as versioned sources. A question is persisted, masked locally, checked by NeMo and processed by a worker. The current database plan controls Pinecone namespaces. Jina reranks book candidates, while notifications use a separate metadata lane because similarity does not prove legal applicability.

"Gemini drafts against fresh evidence. Local validation checks schema, source IDs and supporting quotations; another model pass checks claim support and relevance. Ordinary supported replies can appear automatically. Conflicts and other exceptional cases stay private for asynchronous review. Follow ups use a bounded history, not earlier answers as legal authority.

"The app works locally, but I have not proved broad GST accuracy, a complete amendment chain or production-scale performance. My next priorities are combined keyword/vector retrieval and a stronger answer and adversarial benchmark."

## Tailor one sentence

- AI and ML: emphasize experimental control, source-level labels, held-out discipline and failure analysis.
- Backend: emphasize persisted state, current-plan authorization, optimistic revisions and crash recovery limits.
- Full stack: emphasize the real API flow, safe pending states, read-only released answers and polling.

## If asked why the project matters

It demonstrates engineering around evidence, access and uncertainty in a concrete domain. The interesting work is deciding what can be answered from available documents and preventing a plausible-looking unsupported answer from being treated as verified law.

<!-- page: architecture | SYSTEM MAP | Two pipelines and one trust boundary | Generation is only one stage -->

<!-- architecture -->

## Ingestion publishes evidence

Only an admin uploads or replaces a PDF. The source is hashed and parsed, chunks remain private while reviewed, and activation switches the active corpus. Jina supplies vectors; Pinecone holds vectors and identifying metadata, while registered source text/PDFs remain locally controlled. Old PDF identities can support historical citations after replacement.

## Chat consumes permitted evidence

The API masks recognized identifiers before storing a question. A worker checks local policies, retrieves using the current account plan, assembles complete context, drafts and validates. It commits the result only after state and access checks. The browser cannot choose namespaces or expose an unapproved draft.

## Three different assurance roles

NeMo executes local input/output policy flows. The Gemini grounding pass helps route the current reply. RAGAS measures development answers in an explicit separate command. Langfuse is an optional metadata trace sink. None independently establishes legal correctness.

> Important: the configured live retrieval is dense Pinecone search plus reranking. Docling HybridChunker does not mean BM25 and dense retrieval have been fused. The notification lane also does not prove that all later amendments have been found.

<!-- page: code-map | WALK THE CODE | Where to show your implementation | These are repository paths not hypothetical services -->

| File or module | What to explain | Useful probe |
|---|---|---|
| ingestion.py, structure.py, chunking.py | Parsing, reviewed structural repair, chunks and provenance | Which repairs depend on a known PDF? |
| benchmark.py and experiment reports | Label matching, cosine baseline, context budgets and freeze | Why is finding an item ID insufficient? |
| vector_store.py | Namespaces, snapshot fingerprints, metadata validation and local hydration | What if an old vector points to new text? |
| service.py | Retrieval, separate notification lane and the persistent worker | Where does a question stop before a provider call? |
| generation.py, quality.py | Structured draft, quote checks, verifier and routing | Which check can reject a plausible answer? |
| privacy.py, guardrails.py, rails/ | Local masking and actual NeMo policy execution | Why is this not universal PII detection? |
| store.py, auth.py, api.py | SQLite transitions, JWT identity, current-plan checks and protected responses | What happens during a downgrade race? |
| uploads.py, notification_publication.py | Private staging, reviewed activation and replacement | How do old citations survive replacement? |
| notification_feed.py, notification_sync.py, sync_jobs.py | Bounded official imports and durable jobs | Why is download not publication? |
| telemetry.py, evaluation.py | Metadata-only traces and off-path RAGAS | Which data is never exported to tracing? |
| frontend/src/App.tsx and api.ts | Chat, admin review, owner-visible history and API polling | Where are tokens and drafts kept? |

## A useful code demonstration

Trace one request from POST /queries to Store.enqueue(), Worker.run_once(), RetrievalService.retrieve(), DraftingService.draft() and Store.finish(). Then show public_query() versus admin_query(). This proves that draft privacy is enforced in backend response construction, not just by hiding a React element.

## Source of truth

Older reports intentionally preserve past milestones and failures. For current assurance behavior use BACKEND_14; for conversation/reranking use BACKEND_13. Do not quote an old "Gemini is mock-only" paragraph as the current state. This guide reconciles those snapshots but does not make old experiments newly representative.

<!-- page: results | MEASUREMENTS | Numbers you can defend | Always name the denominator and the experiment -->

| Observation | Recorded result | Correct interpretation |
|---|---|---|
| Firm chapter development, 18 answerable questions | Recall at 5: fixed 97.22%, hierarchical 87.50%, hybrid 100% | Development retrieval evidence, not generated answer accuracy |
| Frozen held-out, nine answerable questions | All three: complete context 9/9; MRR@10 fixed .8889, hierarchical .9444, hybrid .8704 | Coverage tie; hybrid did not win every metric. One unsupported question was excluded |
| Hosted versus local dense development comparison | Top-10 sets matched 12/12, order 10/12; strict numerical parity failed | Evidence preservation without claiming identical scores or ranks |
| Two live application questions | About 11.31 s and 11.24 s | Concept/follow-up observations, not a latency distribution |
| Lightweight tokenizer comparison | IDs and offsets matched on 151 samples | Corpus-specific parity, not equivalence on all possible strings |
| Fictional RAGAS live smoke | Faithfulness 1.0; relevancy .87819; precision about 1.0; 4 judge calls, 3,164 tokens | Integration proof on one invented case, not GST quality |

## Read one latency breakdown correctly

The 11.31-second conceptual request had embedding 3.141 s, vector search .875 s and reranking .812 s inside retrieval total 4.844 s. Drafting took 3.718 s and grounding 1.938 s. Worker total was 10.610 s; queue was .069 s. Client elapsed also includes polling and HTTP overhead. Do not add retrieval total to all its internal stages.

## Do not manufacture an improvement percentage

An earlier cold request was about 85 seconds without stage instrumentation. A separate one-run tokenizer comparison observed 1.141 s for the lightweight loader versus 116.844 s for the Transformers path under changing machine load. Different questions, caches and load prevent a controlled speedup claim. Explain the removed heavy import and measured stage timings instead.

Source reports: EXPERIMENT_02_REPAIRS, BACKEND_02, BACKEND_13 and BACKEND_14. Their raw source-bearing artifacts are local and ignored by Git. No API key, private excerpt or user conversation is needed in an interview slide.

<!-- page: decisions-rag | DECISION TABLE | Retrieval and model choices | Why these choices fit this project -->

| Choice | Why use it here | What it costs or cannot do | When to choose the alternative |
|---|---|---|---|
| Docling over plain text extraction | Structured elements and page/item provenance suit legal headings and tables | More parsing dependencies; structural errors still require audit | Plain extraction for clean linear text; OCR/visual systems for demonstrated layout gaps |
| Hybrid chunks over fixed windows | Preserve structure while controlling token size; good development results | Not universally best; held-out coverage tied | Fixed windows for a simple baseline; hierarchical elements when small precise units matter |
| Dense retrieval over keyword-only | Finds semantic paraphrases across the small corpus | Can miss exact legal identifiers; no fused keyword lane yet | Add BM25 and RRF when labelled exact-term misses justify it |
| Jina hosted embeddings over local BGE or another API | Existing task-aware embedding workflow and reproducible cached experiments | Network, quotas, privacy and model-version dependence | Local embeddings for offline/privacy constraints after comparative evaluation |
| Pinecone over local cosine or pgvector | Demonstrates managed vector retrieval and source partitions | Unnecessary for 149 records on pure scale grounds; adds a service and network | Local cosine for controlled experiments; pgvector when relational operations and SQL ownership dominate |
| Jina reranker over vector order alone | Reorders authorized candidate text against the question | Extra request; cannot rescue missing candidates; no measured quality gain yet | Disable if gains do not justify latency; self-host after cost/privacy benchmarking |
| Gemini over another generator | Configured provider and verified structured integration; observed model behavior guided the default | No claim of best accuracy or cheapest service | Compare alternatives on identical evidence, acceptance checks, latency and cost |

## A strong answer acknowledges a cheaper baseline

"At this corpus size I could serve exact local cosine search. Pinecone is a deliberate integration choice, not a capacity requirement. I separated the local baseline from hosted behavior so I could identify which differences came from retrieval infrastructure."

<!-- page: decisions-app | DECISION TABLE | Backend and assurance choices | Complexity must pay for itself -->

| Choice | Why use it here | Tradeoff | Change it when |
|---|---|---|---|
| FastAPI and one application | Typed request validation, a small explicit service boundary | Does not make blocking model work magically concurrent | Independent scaling, ownership or deployment requirements appear |
| SQLite over Postgres | Durable local state with few moving parts | Ordinary WAL still has one writer; single-host design | Write contention, multi-instance operation and managed backup requirements justify migration [R2] |
| Persisted worker over Celery/Redis | 202 responses and restart recovery without another server | One query owner; head-of-line blocking; repeated external calls after crashes | Multiple workers, leases, cancellation and retry isolation become necessary |
| Polling over SSE/WebSockets | Simple async review and refresh logic | Poll overhead and up to a poll interval of display delay | Token streaming or frequent live updates demonstrate a user benefit |
| Current DB plan over JWT plan alone | Downgrades affect new work immediately | Extra DB reads and a clear user-store dependency | A larger authorization service offers equivalent revocation semantics |
| Explicit stages over LangGraph | Linear inspectable workflow with limited branching | More custom state code as orchestration grows | Tool loops, checkpoints and complex graphs justify a framework |
| Local NeMo policies over a moderation model on every turn | Policy organization and low warm overhead | Rules miss subtle attacks; no trained safety classifier | A labelled red-team evaluation supports adding model moderation |
| Off-path RAGAS over per-turn evaluation | Avoids paying several judge calls on the user path | No automatic quality trend today | Sampled background evaluation and a stable budget are ready |
| Metadata-only Langfuse over full prompt traces | Less sensitive content exported | Harder to debug exact model wording remotely | A consented, redacted diagnostic sample is justified |

## What is a simplification and what is a gap?

Using Pinecone instead of pgvector is a tool substitution. Not combining sparse and dense retrieval is a missing capability. Using custom orchestration instead of LangGraph is a design choice; lacking a measured long-conversation summary policy is a separate gap. Explain the capability before naming the vendor.

<!-- page: qa-product | QUESTIONS 001 TO 004 | Product and scope | Explain the boundary before the technology -->

### Q001 What problem does Bharat GST solve?

**Answer.** It helps a researcher locate and understand evidence in maintained GST documents. It combines a source-backed answer with access restrictions and an escalation path when the answer needs judgment. The important constraint is that the system must not turn a plausible summary into a claim of verified current law. Its present scope is a small audited corpus, not all GST topics. I would demonstrate an answerable concept and an unanswerable case to make that boundary visible.

**If pressed.** Which user action became easier, and what user benefit have you not measured?

### Q002 Why build a regulated-domain project rather than a generic chatbot?

**Answer.** The domain makes requirements concrete: editions and effective dates matter, source permissions differ, and incorrect conclusions can be consequential. That forces explicit engineering decisions about evidence, private drafts and escalation. It does not make the system legally compliant merely because it has guardrails. The project demonstrates those controls and their limitations; it does not claim independent professional validation or real business outcomes.

**If pressed.** Which controls would still be useful in a nonlegal assistant?

### Q003 Why Plus and Pro instead of unrestricted retrieval?

**Answer.** The source policy distinguishes common ICAI/notification material from the firm book. Plus can retrieve only the former; Pro adds the latter, including its opinions. Subscription plans are manually assigned, without payment processing. Namespaces and metadata make the source partition explicit, but backend authorization chooses the partition. A UI dropdown is not an authorization boundary, and an admin's source classification remains a trusted human decision.

**If pressed.** Could a malicious or careless admin misclassify a newly uploaded source?

### Q004 What exactly is complete?

**Answer.** The local application connects ingestion controls, permitted retrieval/reranking, structured Gemini answers, bounded follow ups and asynchronous review. NeMo policies and supported-identifier masking run in the application; RAGAS runs separately; Langfuse instrumentation awaits cloud verification. The notification history, independent answer benchmark, large red-team suite, provider prompt-cache strategy and hosted rollout remain incomplete. I can defend implemented controls without claiming that the production capstone has been passed.

**If pressed.** Distinguish a missing capability from a different provider or framework.

Code anchors: api.py, auth.py, service.py. Evidence: BACKEND_13, BACKEND_14 and PLAN_AND_CAPSTONE_COMPARISON.

<!-- page: qa-rag | QUESTIONS 005 TO 008 | RAG fundamentals | Separate evidence retrieval from reasoning -->

### Q005 Why RAG instead of asking Gemini directly?

**Answer.** RAG selects evidence from the maintained corpus, makes citations inspectable and applies plan restrictions before generation. It also lets source updates be published without retraining the generator. It introduces its own failure points: the parser may lose an exception, retrieval may miss it, or the generator may misuse it. RAG narrows the evidence boundary; it does not guarantee that the answer is correct or up to date.

**If pressed.** Can an answer be fluent and wrong even when every cited document exists?

### Q006 Why not fine tune the model on the book?

**Answer.** This project needs changing sources, page references and plan-specific evidence access. Fine tuning alone does not provide reliable document-level revocation or citation provenance. It could later help a stable formatting or classification task, but I would evaluate that separately. Retrieval is the simpler mechanism for evidence selection here. I have not trained a domain model and would not claim that fine tuning inherently eliminates hallucinations or makes source permissions safe.

**If pressed.** What measurable behavior would justify fine tuning in a future version?

### Q007 How would you diagnose a wrong answer?

**Answer.** Check the original PDF, then the parse, chunks, permitted candidate set, ranked results, packed context, draft and final route in that order. If the exception is missing from the parse, changing the prompt cannot restore it. If it is in candidates but not context, inspect ranking and packing. If it is present and the answer ignores it, inspect generation and verification. Change the stage that lost information, then add a targeted regression.

**If pressed.** Give an example where adding more context made an answer worse.

### Q008 What is the difference between faithfulness and correctness?

**Answer.** Faithfulness asks whether the answer follows the supplied context. Correctness asks whether it gives the right answer to the actual question under the applicable facts and law. A summary can faithfully repeat an outdated book and still be wrong for a transaction. A response can also quote real text while reaching an unsupported conclusion. That is why source validation, grounding, completeness and legal freshness are different concerns, not interchangeable accuracy scores.

**If pressed.** What does a high RAGAS faithfulness score fail to establish?

Code anchors: service.py, generation.py, quality.py, evaluation.py. Reference: RAGAS faithfulness [R5].

<!-- page: qa-parsing | QUESTIONS 009 TO 012 | Parsing and source audits | Treat extraction as a fallible transformation -->

### Q009 Why Docling over pdfplumber or a plain extractor?

**Answer.** I needed element structure, heading context, tables and source/page provenance, not only a text string. Docling supplied a useful representation for those needs. Plain extraction is simpler for clean linear documents and can be a diagnostic baseline, but it was not the agreed main pipeline. Docling still made errors: repeated headers became headings and an image-only diagram needed a source-bound reviewed transcription. Tool capability is not proof of correct extraction on every page. [R1]

**If pressed.** How would you choose between OCR, text extraction and visual retrieval for a new PDF?

### Q010 What actual parsing failures did you repair?

**Answer.** The audits found ambiguous numbering, running headers, a reading-order problem, footnote ownership issues and a missing diagram. Repairs used conservative furniture detection and a reviewed outline/transcription bound to source and parse checksums. I checked ownership of actual source references rather than trusting a cleaner-looking Markdown export. The ICAI audit checked 98 canonical references. These are reviewed repairs for known layouts, not a universal automatic hierarchy detector.

**If pressed.** How do you prevent a repair for one edition from silently modifying another edition?

### Q011 How do you handle tables and multi-page elements?

**Answer.** Preserve a coherent source element and its page/item anchors, then inspect whether serialization retains conditions and qualifiers. A notification insertion may continue over a page boundary; splitting only by page can separate the rule from its conditions. Conversely, a split chunk can inherit a broad page span from one multi-page element. I expose that provenance honestly and do not claim word-level page localization that the implementation has not established.

**If pressed.** Why can joining two table cells change the meaning of a purported quotation?

### Q012 Why not extract case title, facts, issue, ruling and firm opinion into a schema?

**Answer.** The accepted scope preserves case discussions in source order without forcing that schema. Legal discussions can mix facts, commentary and quoted rulings, and a field extractor could omit qualifications while appearing more structured. Headings and source provenance are sufficient for this version. A case schema would be a separate extraction task with labels, completeness checks and review, not something to add because those labels look useful in an architecture diagram.

**If pressed.** When would explicit case structuring provide enough retrieval or UX benefit to justify it?

Code anchors: ingestion.py, structure.py and reviewed repair scripts. Evidence: EXPERIMENT_02 and EXPERIMENT_04.

<!-- page: qa-chunks | QUESTIONS 013 TO 016 | Chunking choices | Explain the experiment rather than a universal winner -->

### Q013 Which chunking methods did you compare?

**Answer.** Fixed-size windows were the baseline. Hierarchical chunks followed document structure. Docling hybrid chunks combined structure with token-aware splitting and compatible merging. The comparison held source content, tokenizer, heading prefixes, embedding model and retrieval settings consistent. It measured labelled evidence in both top-K results and the final context budget. Hybrid chunking here is not embedding-distance semantic splitting, and it is not hybrid keyword/vector search. [R1]

**If pressed.** What would an embedding-similarity splitter add, and what might it accidentally separate?

### Q014 Why use roughly 512-token chunks and a 2,048-token context budget?

**Answer.** They are controlled engineering settings for a small experiment and manageable evidence payloads, not proven optimal constants. Smaller passages can improve specificity but separate conditions; larger ones can dilute matches and crowd out other evidence. The live app packs complete book chunks under its retrieved-context budget and may skip a chunk that will not fit. Total model input also includes instructions, the question and history, so 2,048 is not the model's full context window.

**If pressed.** How would you compare 256, 512 and 1,024 tokens without giving one method more total evidence?

### Q015 Did hybrid chunking win?

**Answer.** It was the provisional candidate based on development coverage, not a universal winner. On 18 answerable development questions it achieved full evidence recall at five, versus 97.22 percent for fixed windows and 87.50 for hierarchical chunks. On the frozen nine answerable held-out questions, all methods had complete context evidence. Hierarchical had the highest recorded MRR@10. I would report that tie and ranking difference instead of saying hybrid achieved perfect chatbot accuracy.

**If pressed.** Why was the unsupported held-out question excluded from retrieval recall?

### Q016 When would you prefer a different chunker?

**Answer.** Use fixed windows as a cheap baseline or when source structure is unreliable. Prefer hierarchical units when small precise elements and their provenance are already coherent. Consider semantic boundaries when topic shifts are poorly expressed by headings, but validate that exceptions stay attached. I would choose using evidence completeness, ranking, context consumption and latency on a new labelled set. The right answer depends on document layout and query distribution, not the chunker's name.

**If pressed.** Why should chunk count alone never decide the winner?

Code anchors: chunking.py, benchmark.py. Evidence: EXPERIMENT_01 and EXPERIMENT_02_REPAIRS.

<!-- page: qa-context | QUESTIONS 017 TO 020 | Parent context and packing | More text can reduce useful evidence -->

### Q017 What is parent-child retrieval and do you use it?

**Answer.** The idea is to retrieve a specific child and optionally attach its broader section context. I evaluated child-only, neighbouring and parent expansion separately from chunking. The initial hybrid child-only context already covered the labelled evidence; parent expansion did not demonstrate a coverage improvement. The live chat uses complete hybrid chunks, not a general dynamic parent-expansion policy. Parent structures remain useful source metadata and an experiment, rather than an inflated production claim.

**If pressed.** Show a question for which the parent contains a condition missing from the child.

### Q018 What happens when a parent is too big?

**Answer.** The experimental expansion policy includes the full parent only if it fits; otherwise it keeps the matching child. Taking only the beginning of a parent could remove the very passage that caused the retrieval hit. A selective window around the child would be a reasonable future experiment, but it needs boundary tests for definitions and exceptions. The current application instead prefers complete candidate book chunks within the fixed context budget.

**If pressed.** How would you avoid showing the same parent several times for multiple child hits?

### Q019 Why can neighbouring-context expansion hurt?

**Answer.** Every neighbouring element consumes budget, whether or not it supports the question. It may displace a second required passage from another section. Some development results showed this loss, so I did not assume that more surrounding text is always better. Deduplication and section boundaries help, but the meaningful measure is whether all required evidence survives packing. A token-efficient collection of children can outperform a larger but less complete context.

**If pressed.** What would you measure besides recall@10 to expose this problem?

### Q020 Why did token counting need a regression test?

**Answer.** One diagnostic exceeded the context cap by one token after a prefix was cut using offsets from the full passage. The prefix tokenized differently when encoded alone. The repair counted the actual emitted prefix and moved the cut back until it fit. Later application packing also avoided cutting book chunks mid-definition. The lesson is to validate the representation actually sent to the generator, not only an intermediate token count.

**If pressed.** Why can chunk-prefix metadata consume a material part of a small context budget?

Code anchors: benchmark.py assemble_context(), notifications.py update_context(), token_budget.py.

<!-- page: qa-embeddings | QUESTIONS 021 TO 024 | Embeddings and similarity | Keep model task and version part of the contract -->

### Q021 Why Jina embeddings rather than another hosted or local model?

**Answer.** Jina was the selected provider and became the consistent representation used in the controlled experiments and application. Its task-specific query/passage workflow was made explicit, with a 1,024-dimensional vector contract in the Pinecone adapter. I have not benchmarked it against OpenAI, BGE or every alternative. A local model may better fit privacy or offline constraints; a hosted API reduces model-serving work but adds network, quota and source-permission considerations.

**If pressed.** Which experiment would justify changing the embedding model rather than the chunker?

### Q022 Why cosine similarity, and what does normalization do?

**Answer.** Cosine compares vector direction. For vectors a and b it is dot(a,b) divided by their norms; after nonzero L2 normalization, their dot product equals cosine similarity. The local baseline uses normalized exact ranking so hosted search can be compared against a clear reference. Normalization does not make scores probabilities or guarantee semantic relevance. Mixing incompatible embedding models, tasks or dimensions invalidates that comparison even if both return numeric arrays.

**If pressed.** What should happen if the provider returns a zero vector or a nonfinite value?

### Q023 Why cache embeddings and what belongs in the key?

**Answer.** Reusing unchanged embeddings avoids repeated API work in experiments and indexing. The key includes model, task and text, so the same words under different tasks do not silently share vectors. Text is masked before new outbound embedding work. A model replacement or privacy transformation can invalidate assumptions behind an old cache; older caches were not bulk-rewritten. Caching saves repeated computation but can hide cold-path costs in a benchmark if that is not reported.

**If pressed.** Why is an embedding cache unrelated to a provider's discounted prompt cache?

### Q024 What if the embedding model changes behind the same name?

**Answer.** The current snapshot binds the declared model, dimension, task and corpus content, but it cannot prove a hosted provider never changes behavior under an unchanged identifier. A migration should create versioned vectors, test parity/quality, verify fetch-back and switch the active snapshot after review. Do not mix old passages and new query vectors casually. I would preserve a local baseline and evaluate a new version before activation rather than treating the model name as a complete reproducibility guarantee.

**If pressed.** How would you roll back if a new embedding version reduced exact-reference recall?

Code anchors: benchmark.py Jina, vector_store.py DIMENSION/Snapshot, scripts/index_pinecone.py.

<!-- page: qa-index | QUESTIONS 025 TO 028 | Pinecone and source identity | A search result is an untrusted reference until validated -->

### Q025 Why Pinecone at this small scale?

**Answer.** Exact local cosine search is sufficient for 149 records and was useful in the experiment. Pinecone demonstrates managed vector search, source namespaces and an application integration with explicit metadata checks. It is not justified by a large-data requirement in this demo. It also introduces a service dependency, network latency and operational costs. I would choose local search for offline experiments or pgvector if an existing relational platform made vector operations easier to own.

**If pressed.** Which requirements would make pgvector preferable without changing the user-visible behavior?

### Q026 Do namespaces enforce Plus and Pro?

**Answer.** Namespaces partition records, but the backend enforces the user's entitlement. Plus searches ICAI and notification namespaces; Pro adds the firm-book namespace. The current database plan determines the allowed set before search, hydration, reranking and generation. Returned IDs and metadata are checked against the local source snapshot. A researcher cannot pass an extra namespace in the request. Namespaces are source partitions in this design, not separate accounts or cryptographic access control. [R3]

**If pressed.** Why is filtering unauthorized results only after reranking too late?

### Q027 What does the corpus fingerprint protect against?

**Answer.** An old vector must not be silently attached to replacement source text with the same convenient chunk label. The snapshot fingerprint binds source bundle, declared embedding setup and schema; vector IDs also bind the snapshot and chunk identity. Query filters and local validation reject mismatches before hydration. This helps prevent stale vectors, wrong source types and unknown IDs from becoming citations. It does not prove that all required documents were published or that legal content is current.

**If pressed.** Why should metadata validation still run when the vector service is trusted infrastructure?

### Q028 Did hosted search match exact local search?

**Answer.** The recorded development comparison matched the top-ten sets in 12 of 12 cases, but order matched in 10 of 12 and strict numeric score parity failed. Complete evidence remained available on the seven labelled notification-related cases. I describe that as evidence preservation on the tested set, not identical computation or general parity. Approximate retrieval, score representation and tie behavior are reasons to inspect differences, not reasons to silently weaken the comparison until it passes.

**If pressed.** What extra evaluation would be needed before claiming a latency or recall advantage?

Code anchors: vector_store.py search()/verify_records(), service.py. Evidence: BACKEND_02_PINECONE.

<!-- page: qa-rerank | QUESTIONS 029 TO 032 | Reranking and missing hybrid search | Reordering cannot recover an unseen passage -->

### Q029 What does reranking add after vector retrieval?

**Answer.** Vector retrieval produces candidates efficiently; the reranker compares the question with the candidate text to improve ordering. The current app reranks only already-permitted book candidates and keeps notification checking separate. It caps the book input at 24 and retains up to eight; actual namespace limits can produce fewer candidates. It does not search the whole corpus again or prove answer confidence. I have verified the integration, not a measured relevance gain.

**If pressed.** What happens if the correct exception never entered the candidate set?

### Q030 How does reranking fail safely?

**Answer.** The adapter validates result count, unique in-range indexes and finite scores. Its cache key binds model, question, ordered texts and requested count, and cached indexes map to the current permitted candidates. Failure falls back to the prior vector order with private audit metadata. This preserves answer availability without exposing another plan's saved records. It does not excuse missing evidence; downstream grounding and routing still decide whether a substantive reply can be released.

**If pressed.** Why are invalid indexes more serious than a merely disappointing relevance score?

### Q031 Why not refuse whenever the top reranker score is low?

**Answer.** A reranker score is not automatically a calibrated probability of having a correct answer. Thresholds can vary across models, query types and candidate sets, and a high score cannot establish current law. The current system uses source/quality checks and risk routing rather than a made-up score cutoff. A future abstention threshold should be calibrated on labelled answerable and unanswerable cases, measuring false answers and unnecessary refusals separately.

**If pressed.** Which errors become more common as you raise the refusal threshold?

### Q032 What is missing from hybrid search and how would you add it?

**Answer.** The live app does not fuse BM25 and dense results. A proposed next step is to search both permitted candidate sets, deduplicate by canonical source identity and combine ranks with reciprocal rank fusion before reranking. RRF sums 1 divided by k plus rank across lists, avoiding direct comparison of incompatible score scales. Its k, candidate budgets and final context budget must be controlled. I would measure exact legal-identifier queries as well as paraphrases.

**If pressed.** How could equal top-K lists still give an unfair latency or context comparison?

Code anchors: rerank.py and service.py. Combined keyword/vector search and calibrated abstention are proposed, not implemented.

<!-- page: qa-generation | QUESTIONS 033 TO 036 | Gemini and structured generation | Prompting is one control among several -->

### Q033 Why structured output instead of free text?

**Answer.** The model returns claim sections, source IDs, exact support quotes, limitations, flags and clarification state. A strict local model then validates the response and the server renders the public text. That makes unknown fields, invalid citations and inconsistent statuses rejectable before release. Structured output does not establish semantic truth: a well-formed claim can still misuse a real quote. A separate grounding pass and exceptional review address part of that remaining risk.

**If pressed.** Why not let the model supply PDF URLs and page numbers directly?

### Q034 What was wrong with the Gemini schema?

**Answer.** A simple request succeeded while the application's nested constrained schema failed. The diagnosis isolated nested maxItems combinations in the provider grammar. The fix simplified that wire schema while preserving the full local Pydantic limits and source checks. That separated provider decoding constraints from application validation rather than deleting validation to make the request work. The saved real retrieval smoke then passed the workflow checks under the configured default model.

**If pressed.** How would you tell schema rejection apart from an invalid API key or quota failure?

### Q035 Why keep the configured 3.5 model instead of the tested 3.7 variant?

**Answer.** The decision followed observed integration behavior rather than a general quality ranking. The configured 3.5 default produced a validated real-evidence draft. The tested 3.7 variant accepted the simplified schema on a fictional probe but was very slow and timed out on real evidence. That is a dated observation on this account, not a universal comparison or a current model-availability claim. A provider change needs repeated checks with the same evidence and acceptance criteria.

**If pressed.** Why would changing several prompt, model and retrieval settings together weaken the conclusion?

### Q036 Is a better prompt enough to cover edge cases?

**Answer.** No. Prompt revisions helped some synthetic quote cases, but could not recover a definition cut out of context or establish missing notification coverage. An earlier experiment passed 16 of 18 observations while only one of three real-book responses met its strict contract. Later handling of cosmetic markers and distinct same-source spans repaired specific false rejections. I would distinguish context, schema and model behavior, then test each change rather than claiming a long prompt solved hallucinations.

**If pressed.** When would server-defined evidence spans be safer than asking a model to copy long quotations?

Code anchors: generation.py and quality.py. Evidence: BACKEND_08 through BACKEND_11.

<!-- page: qa-citations | QUESTIONS 037 TO 040 | Citations and grounded release | Provenance and entailment are different tests -->

### Q037 How do citations get their PDF and page references?

**Answer.** The server assigns source IDs to retrieved passages and retains document identity, source type, source references and pages. The model can cite only those IDs and quote their content. The server resolves approved references into source names and page spans; admin-only routes supply protected PDFs. This avoids trusting model-generated paths or links. Page provenance can remain a multi-page span inherited from an element, so I do not claim word-level page attribution.

**If pressed.** How do source references that restart in each PDF avoid colliding?

### Q038 What does exact-quote validation catch and miss?

**Answer.** It catches invented source IDs, wrong-section source types and support quotations that do not exist in the supplied excerpt under the allowed normalization. It cannot prove that the claim follows from the quote, that an omitted exception does not apply, or that a newer notification is absent. Multiple distinct quotes from one source are allowed; identical source/normalized-quote duplicates are rejected. A real quote attached to a wrong conclusion is precisely why entailment needs a separate check.

**If pressed.** Give a quote that mentions a topic but fails to support the conclusion attached to it.

### Q039 Why normalize cosmetic bullets but not substantive text?

**Answer.** A model sometimes replaced a checkbox-style marker with a visually similar glyph, causing a false rejection without changing the words. The repair only normalizes a narrow set of line-start markers alongside established Unicode/whitespace handling. It preserves figures, dates, negation and table punctuation. Flattening two Markdown cells into a claimed contiguous sentence still fails. The boundary is intentional: formatting tolerance must not become permission to rewrite legal support.

**If pressed.** Which regression would prove that changing a rate or removing "not" still fails?

### Q040 Can the grounding model approve a wrong answer?

**Answer.** Yes. The verifier is a fallible model, and using the same model family can create correlated errors. It checks support for every expected claim ID, relevance, missing facts, conflicts and opinion use, but that is not independent legal review. The server still enforces schema, citation, access and hard-risk rules. A golden set with source-reviewed correctness labels and targeted adversarial cases is needed to measure false releases, not just successful model calls.

**If pressed.** Why is replacing a missing verifier response with a default "pass" unacceptable?

Code anchors: validate_answer(), normalized_quote(), checked_verdict(), Store.finish().

<!-- page: qa-notifications | QUESTIONS 041 TO 044 | Notifications and legal freshness | Similarity is not an amendment engine -->

### Q041 Why have a separate notification lane?

**Answer.** A later amendment can be legally important without appearing in the most similar top-K book passages. The app separately considers reviewed notification metadata, effective dates, topics and links before packing context. In the small development experiment, date controls excluded future-effective material that ordinary retrieval included in several scenarios. This demonstrates date-selection behavior on loaded records, not a complete legal update engine or a finding that the current corpus represents today's law.

**If pressed.** Could a semantically close notification still be irrelevant to the user's transaction?

### Q042 What happens when a transaction date is missing?

**Answer.** Null stays unknown; the system does not silently substitute today. Pure conceptual answers can still be supported without a transaction date, while transaction applicability may need clarification. The UI no longer forces users through a calendar or topic dropdown. Unknown nonconceptual scope can broaden notification candidates. These are explicit heuristics with review/clarification limits, not a guaranteed legal question classifier.

**If pressed.** Why would requiring a date for every definition create unnecessary friction and review holds?

### Q043 Do you automatically know which notification overrides a book?

**Answer.** Not comprehensively. The implementation has reviewed links, selected effective-date metadata and conflict checks for a small historical corpus. It cannot prove that every amendment, exception, corrigendum or relevant series is present. Book edition dates, issue dates and effective dates are distinct. I would escalate unresolved applicability rather than equating "latest retrieved document" with controlling law. Completing this part needs broader source coverage, explicit amendment relationships and domain review.

**If pressed.** What is the difference between detecting an update and verifying legal precedence?

### Q044 Why can conceptual context omit some notifications?

**Answer.** Reserving every broadly scoped clause once crowded a definition out of the token budget. Clear conceptual questions can omit unrelated clauses from model context while retaining considered/omitted identities in the private audit. Positive topic/reference signals still select matching material. That improves usable evidence but creates a scope risk: omission is not proof that no amendment applies. This heuristic needs independent questions and false-omission evaluation before stronger claims are justified.

**If pressed.** How would you design a test containing a subtle but relevant amendment the heuristic might miss?

Code anchors: notifications.py and service.py. Evidence: EXPERIMENT_05, BACKEND_10 and BACKEND_13.

<!-- page: qa-privacy | QUESTIONS 045 TO 048 | Privacy before provider calls | Mask locally before transmission has already happened -->

### Q045 How do PAN and GSTIN avoid reaching Gemini?

**Answer.** Supported identifier formats are recognized and masked locally before a new question is persisted. The same masking is applied to legacy history and outbound text boundaries for embeddings, reranking, drafting, grounding and evaluation. For example, synthetic tax identifiers become typed redaction placeholders, not reversible tokens. The model does not decide whether to redact after receiving the number. Tests inspect fake transport payloads and verify that the original supported identifiers are absent.

**If pressed.** Which provider would still receive the number if masking happened only immediately before Gemini?

### Q046 Is this a complete PII detector?

**Answer.** No. It recognizes supported PAN/GSTIN forms and common Aadhaar, email and Indian-mobile patterns, including several separators and Unicode variations. It is not a universal recognizer for names, addresses, bank details, encodings or all obfuscations, and pattern matches can be false positives. Original PDFs and older stored content were not bulk-rewritten. I would extend coverage using a threat model and labelled examples, not promise zero sensitive-data leakage from a regex suite.

**If pressed.** Why can an identifier detector be intentionally broader than an identity validator?

### Q047 Why mask again at provider adapters?

**Answer.** A request can reach an adapter through a script or evaluator rather than the main HTTP flow. Rechecking outbound question, history and excerpt text provides defense in depth at that boundary. The sanitized excerpts are also the ones used for quote validation, avoiding a mismatch between what the model saw and what the validator checks. Internal source identities must remain stable. A future expansion should test both privacy leakage and accidental corruption of useful evidence.

**If pressed.** How do you prove that no raw identifier entered a mocked embedding request or its cache input?

### Q048 Why metadata-only observability?

**Answer.** Full prompts and excerpts help debugging but export private content to another system with its own access and retention policies. This implementation traces stage names, opaque IDs, plan, timings, statuses and usage; it excludes question, history, excerpts and answer bodies. A sanitizer is an additional boundary. That means some wording failures need local inspection. Consent, sampling, masking and a retention policy would be required before adding richer remote diagnostic content.

**If pressed.** Does masking a PAN authorize exporting a proprietary book excerpt?

Code anchors: privacy.py, provider adapters and telemetry.py. Evidence: test_privacy.py and BACKEND_14.

<!-- page: qa-guardrails | QUESTIONS 049 TO 052 | NeMo and safety routing | State what the policy engine actually does -->

### Q049 What does NeMo do in this application?

**Answer.** The actual NeMo runtime loads packaged Colang/YAML policies and executes registered local Python actions for input and output checks. The rules cover explicit bypass/private-information requests, some obvious off-domain patterns, recognized identifiers and forbidden links. There is no moderation model call on every question. This is a policy-execution integration, not a trained universal jailbreak detector. Rule coverage is limited by the patterns and tests I authored. [R4]

**If pressed.** Why not use plain Python rules if those rules make the actual decisions?

### Q050 Why add NeMo instead of claiming regex checks are enough?

**Answer.** The project explicitly includes NeMo to organize input/output policies at clear pipeline boundaries and demonstrate execution and failure handling. Plain Python would be simpler if those policies were all that was required. NeMo does not make the same rules intrinsically more accurate. A model-based safety layer would be a separate evaluated addition. I would defend the integration's organization and tests while being honest about its dependency and maintenance cost.

**If pressed.** How would you measure whether model moderation adds enough coverage to justify its latency?

### Q051 Does every uncertain answer require an admin?

**Answer.** No. Ordinary supported explanations can be released after the required source/quality checks. Missing facts can produce a clarification; ordinary unsupported evidence can produce a safe message. Source conflicts, explicit/confirmed opinion, consequential advice and failed required checks remain private exceptions. Some tentative model flags are rechecked rather than treated as permanent holds. This is server routing, not a user-selectable bypass, and its false holds and false releases still need a broader benchmark.

**If pressed.** Why are refusal, clarification and human review three different outcomes?

### Q052 What if NeMo is unavailable or blocks an otherwise valid answer?

**Answer.** A configured unavailable input guard keeps the request private; a blocked input gets a fixed safe response before evidence retrieval. A blocked/unavailable output overrides an otherwise automatic route. The local safe-response path should not wait for cloud-index initialization, which a background regression now checks. Unavailable telemetry is different: it must not block answer delivery. These failure policies depend on each component's authority, not a blanket "always fail open" rule.

**If pressed.** Could an overly broad rule create a denial of service for legitimate questions?

Code anchors: guardrails.py, rails/, Worker._run_job(), quality.py and Store.finish().

<!-- page: qa-auth | QUESTIONS 053 TO 056 | Authentication and authorization | Current authority is more important than an old token claim -->

### Q053 How does authentication work?

**Answer.** Accounts are admin-created, passwords use the configured Argon2 password hasher, and login returns a short-lived signed JWT. The token identifies the account; the backend checks signature, issuer, audience and expiry, then looks up the current user. The default lifetime is 30 minutes. A JWT is signed, not encrypted, so it should not carry secrets. Public signup, SSO, refresh-token rotation and a production abuse/rate-limit system are not implemented.

**If pressed.** How is rejecting an unknown username made less obviously different from rejecting a wrong password?

### Q054 Why not trust the plan inside the JWT?

**Answer.** A signed token can remain valid after an admin downgrades or disables the account. The token's plan is a snapshot, so current database role/plan controls new access. The worker rechecks at claim time, before optional generation and at final commit. If entitlement changes during work, the stale result is discarded/requeued rather than released. That is a deliberate extra database dependency in return for clearer revocation behavior.

**If pressed.** Which race would remain if you checked the plan only at HTTP request time?

### Q055 What happens to earlier Pro answers after downgrade?

**Answer.** The agreed product policy keeps already released answers readable within their retention window. New retrieval uses Plus access. When constructing model history, a prior answer relying on firm-book citations is excluded after downgrade, while earlier user questions can remain topic/fact context. This balances historical readability and new-source restrictions; it is not retroactive revocation of every fact the user has already seen. Old answer visibility is a product decision, not a JWT bug.

**If pressed.** What extra taint policy would you need if users pasted old proprietary answers into new questions?

### Q056 How do you prevent one user from reading another conversation?

**Answer.** Researcher query/list access is owner-bound, and a follow-up parent must belong to that user and remain live. Admin routes check the current role. Source PDFs are admin-only; public citations expose names/pages without download links or private excerpts. Strict request models reject extra delivery/namespace fields. These controls are backed by API tests. They do not protect against a malicious trusted administrator, an exposed server secret, or an XSS compromise of an active user session.

**If pressed.** Why is guessing an opaque UUID not the security boundary?

Code anchors: auth.py, api.py current_user()/admin(), Store.enqueue()/job_current()/finish().

<!-- page: qa-worker | QUESTIONS 057 TO 060 | Asynchronous workers | Persistence is not the same as exactly once -->

### Q057 What happens after the browser submits a question?

**Answer.** The API validates and masks it, persists a queued row and returns HTTP 202 with a query ID. A local worker claims work, applies the input policy, retrieves, drafts and checks, then commits an allowed outcome. The frontend polls for state changes. A persisted row survives a browser disconnect and can be recovered after restart. It is an explicit asynchronous workflow, not a synchronous request held open until an admin is available.

**If pressed.** Why does returning 202 not imply that the answer has passed any quality check yet?

### Q058 Why a SQLite worker instead of Celery and Redis?

**Answer.** The demo has one query owner and modest traffic, so a database-backed queue is easier to run and inspect than a broker plus several services. It still gives persistent states and short transactional claims. The cost is serialized question processing, limited cancellation/retry controls and head-of-line blocking on a slow provider. I would introduce broker-backed workers or leases only when measured concurrency and operational requirements justify them. The current system is not distributed exactly-once processing.

**If pressed.** What state must move atomically when several workers compete for the same job?

### Q059 What happens if the worker crashes after a model call?

**Answer.** Interrupted processing is requeued on restart. If the external call completed before a database commit, recovery may call the provider again. State/revision checks prevent stale publication, but cannot undo provider billing or guarantee one external execution. A scaled design needs leases, idempotency where supported, persisted attempt metadata and a considered retry policy. Claiming exactly once just because one SQLite row exists would hide the difference between computation and committed delivery.

**If pressed.** What if a review decision or plan change occurs while a retried job is finishing?

### Q060 Why not retry or switch models automatically after every error?

**Answer.** Blind retries increase latency and cost and can repeat a privacy- or schema-related failure. The generation adapter uses fixed safe error codes and keeps failed work private; no secondary model failover is implemented. Reranking has a narrower vector-order fallback because its failure need not invalidate the evidence boundary. Future transport retries should be bounded, distinguish transient status codes, respect provider guidance and avoid silently changing the answer model or acceptance contract.

**If pressed.** How does a read timeout differ from an end-to-end request deadline?

Code anchors: Worker, Store.claim()/recover_processing(), GeminiClient._complete() and rerank.py.

<!-- page: qa-database | QUESTIONS 061 TO 064 | Database and review state | Short transactions protect a long-running workflow -->

### Q061 Why SQLite and what does WAL buy you?

**Answer.** SQLite keeps local setup small while making accounts, questions and review events durable. WAL lets readers and a writer coexist more effectively, but ordinary SQLite still permits only one writer at a time. Short transactions are essential, and network/model requests must not hold a write transaction open. The intended deployment is one host with persistent local storage. Multi-instance write traffic is a reason to consider Postgres, not a reason to claim SQLite is automatically unsuitable for every deployed app. [R2]

**If pressed.** Why is sharing the database file across network filesystems not the proposed scaling strategy?

### Q062 How do you prevent two admins overwriting one another?

**Answer.** Review actions include the revision the admin inspected. The database transaction checks that revision and pending status before saving or deciding; a stale action receives a conflict. The UI also pauses refresh around unsaved editor text and in-progress actions. The database check is authoritative even if a browser is stale. It does not merge simultaneous edits; the user needs to refresh and reconcile them explicitly.

**If pressed.** Why must the revision check and update occur within the same transaction?

### Q063 What are the states and what does approved mean?

**Answer.** The database records queued, processing, pending_review, clarification_required, approved, refused and expiry-related behavior. Both automatic and human-released answers can use approved as a storage state, so approval_kind distinguishes them. The UI labels an automatic answer "Answer ready" rather than inventing an admin approval. Public projection hides draft/evidence fields for unreleased results. A source publication decision is a separate workflow from approval of a specific answer.

**If pressed.** Why should a source passing ingestion review not automatically approve every future answer citing it?

### Q064 How does 30-day retention work and what is still operational work?

**Answer.** Expiry checks prevent old questions/answers from being served, and released answers receive the configured retention period. A purge command exists with a dry-run default; automatically scheduling verified deletion is a separate operational task. Source PDFs are retained as maintained/historical evidence rather than deleted with each answer. That is an application policy, not proof of statutory compliance. A production rollout would also need documented backup retention, restore tests, access to archived sources and deletion behavior across logs/caches.

**If pressed.** Why is copying only a live SQLite database file a poor substitute for a consistent backup procedure?

Code anchors: store.py schema and revision checks; manage.py purge-expired; api.py public_query().

<!-- page: qa-history | QUESTIONS 065 TO 068 | Follow ups and memory | Context helps interpretation without becoming legal authority -->

### Q065 How can a follow up understand "the first type"?

**Answer.** A parent ID keeps the thread connected. The worker adds up to three earlier user questions to the retrieval query and supplies bounded earlier turns to drafting and grounding. A recorded follow up asking for an example of the first type used the preceding composite-versus-mixed discussion and answered automatically. This is direct context reuse, not a separate LLM query rewriter. Fresh retrieved evidence is still required for the new legal claims.

**If pressed.** Why did storing only parent_query_id fail to provide meaningful conversational understanding?

### Q066 What are the history limits?

**Answer.** The implementation follows at most three ancestors. User text is capped at 600 characters, permitted earlier answer text at 800, and clarification prompts at 500. These caps bound prompt growth but can lose details; unlimited follow-up creation does not mean unlimited model memory. Older facts may need restating. A rolling summary would be a future evaluated feature with provenance and correction rules, not a free replacement for exact conversation state.

**If pressed.** What failure occurs if an important transaction date falls outside the retained/truncated context?

### Q067 Why not treat the previous assistant answer as another source?

**Answer.** A previous answer can be wrong, outdated or based on now-inaccessible material. Promoting it into evidence compounds errors and creates a path around source permissions. Earlier turns are only topic/fact context; the prompt explicitly requires fresh excerpt support. Old source markers are stripped because S1 in one retrieval packet is not S1 in the next. That policy reduces risk but still needs tests for long-thread ambiguity and prompt injection.

**If pressed.** Could a user-stated fact be useful context without being proof of a legal rule?

### Q068 How would you improve retrieval for complex follow ups?

**Answer.** A proposed rewriter could produce a standalone question from recent turns, preserving dates, entities and unresolved alternatives. It should be judged against labelled follow-up intents and compared with the present concatenation baseline. Costs include another model call, latency, mistaken assumptions and leakage from old Pro answers. If I added a summary, I would separate user facts from generated conclusions and reapply current permissions before using either.

**If pressed.** How would you detect that a rewrite silently changed "before" to "after" an effective date?

Code anchors: Store.conversation_context(), Worker._run_job(), generation.py context instructions.

<!-- page: qa-frontend | QUESTIONS 069 TO 072 | React and the API contract | Protect private states in the backend and the interface -->

### Q069 How does the frontend reach the full pipeline?

**Answer.** The real API client signs in, submits a question, polls query states and renders the released result or safe message. During development Vite proxies /api to FastAPI; the built interface can be served by the backend. Sample preview uses an isolated sample client with no real provider requests. I distinguish those modes in demonstrations so a polished fixture does not get presented as proof that real retrieval and generation worked.

**If pressed.** Which backend state proves that a model-generated draft is still private?

### Q070 Why polling rather than streaming or WebSockets?

**Answer.** The user flow includes asynchronous review, so periodic state refresh is sufficient and simpler to recover. The current client polls more frequently during queued/processing states, less often during review, and least often when idle. It trades extra requests and display delay for simplicity. Streaming is not implemented, and raw-token streaming would require a privacy/validation design so an unapproved draft is not shown before output checks complete.

**If pressed.** Would time to first token be an honest latency metric if the final answer still waits for validation?

### Q071 How do tokens and generated text avoid obvious browser hazards?

**Answer.** The client holds its JWT in memory rather than persistent web storage, so refresh signs the user out. Answers render as escaped text, not model-supplied executable HTML. Public citations are plain source/page references; admin PDFs require protected routes. These choices reduce certain exposures but do not make XSS impossible or supply a complete production security model. Browser hardening, CSP, HTTPS/session design and abuse controls remain deployment considerations.

**If pressed.** Why does keeping a token out of localStorage not protect an already compromised active page?

### Q072 Why were conversations missing from the admin screen?

**Answer.** The inbox fetched pending reviews only, which made completed and other-state messages seem absent. An explicit all-conversation scope now fetches all pages and groups messages by thread and researcher. Completed answers are read-only and use released answer text rather than a stale draft. That solved visibility for the demo. At larger history sizes, fetching every page into one view should become server-side conversation pagination/search rather than an unlimited browser collection.

**If pressed.** How do you keep background refresh from discarding unsaved draft text?

Code anchors: frontend/src/api.ts, App.tsx ReviewDesk/QueryCard/Workspace, api.py response projections.

<!-- page: qa-publication | QUESTIONS 073 TO 076 | Uploads publication and scheduled imports | Downloaded is not trusted and trusted is not active -->

### Q073 What does the PDF upload flow validate?

**Answer.** An admin reserves an upload by digest and size, transfers bounded PDF bytes and lets a worker parse privately. The workflow checks media/size/digest and PDF constraints before source review. Book chunks with bad provenance or oversize content cannot simply be approved. It does not apply known chapter repairs blindly to arbitrary PDFs. The source type drives plan restrictions; relabelling an already registered exact PDF is not a way to change its access class.

**If pressed.** Why is a .pdf filename or browser MIME type alone insufficient validation?

### Q074 Why version a replacement instead of overwriting the old PDF?

**Answer.** A historical answer can cite a page in the old version. Reusing its identity for a new file would make that citation misleading. Replacement prepares a new snapshot, retires old chunks from new retrieval only after verification/activation, and preserves archived PDF identities for historical admin inspection. This adds storage and review work. It distinguishes retaining evidence from granting new retrieval access, and still needs operational backup and release verification on a real hosted deployment.

**If pressed.** What happens if the active corpus changes between preparation and activation?

### Q075 What does the government importer actually cover?

**Answer.** The adapter scans bounded official Central Tax and Central Tax Rate listings, validates allowed URLs, versions changed downloads and stages parsed material privately. It is deliberately partial; it does not cover every central series or state notification. HTTP success alone is not "no updates": ambiguous listings or incomplete scans must be reported. Metadata, operative clauses and legal relationships still need review before active retrieval. A staged PDF is not automatically a verified change in law.

**If pressed.** How do hashes help distinguish an unchanged download from a revised document at the same URL?

### Q076 Why use GitHub scheduling and what can fail?

**Answer.** GitHub is the trigger, not the durable storage or parser host. A dedicated secret enqueues a persistent backend job and polls its status with a stable request key. Separate repository/backend opt-ins prevent accidental activation; secret-bearing runs are restricted to the trusted default branch. Scheduling can be delayed, and a client timeout does not cancel the backend job. The hosted workflow has not been enabled and verified end to end. [R8]

**If pressed.** Why should an import credential be unable to publish sources or read proprietary books?

Code anchors: uploads.py, notification_publication.py, sync_jobs.py and .github/workflows/notification-sync.yml.

<!-- page: qa-metrics | QUESTIONS 077 TO 080 | Retrieval and answer metrics | Choose metrics that match the question you are answering -->

### Q077 What metrics matter for retrieval?

**Answer.** Precision@K measures how much of the returned set is relevant; recall asks whether required evidence was found. MRR emphasizes the first useful hit, while nDCG accounts for ranked graded relevance. In this experiment, source-span evidence groups and complete-context coverage were especially important because a missing exception can invalidate an answer. The code reports its exact evidence metrics; I do not claim that every standard metric or graded label set has already been implemented.

**If pressed.** Why can excellent MRR coexist with missing a second required exception?

### Q078 How did you stop source IDs from inflating recall?

**Answer.** Labels bind document identity, source item references and short required quotes. A retrieved chunk must actually contain the labelled support, not merely share an item ID with a larger source element. If multiple independent evidence groups are required, they all matter for complete coverage. This is stricter than asking an LLM whether a result seems relevant. The labels are source-audited development evidence, not independently authored expert legal ground truth.

**If pressed.** How could a split table produce two chunks with the same source reference but different useful content?

### Q079 What should an answer benchmark measure?

**Answer.** Correctness, citation support, missed qualifications, unsupported assertions, relevance and appropriate refusal/clarification all need attention. For this application I would also count unnecessary admin holds and unsafe automatic releases. A balanced set must include unanswerable questions, conflicting dates, access exclusions and follow-up ambiguity. The existing small retrieval sets do not constitute that full benchmark. I would preserve separate development and held-out data and report denominators by category.

**If pressed.** Why does excluding every refusal make an assistant look better than it is?

### Q080 How would you prove that reranking or hybrid search helped?

**Answer.** Freeze the permitted sources, labelled questions and context budget. Compare dense-only, dense plus rerank, and sparse/dense fusion plus rerank on the same cases, measuring candidate recall, packed-context completeness, ranking, latency and actual answer behavior. Report both gains and regressions, with warm/cold cache conditions. Do not reuse the already-scored held-out set for repeated tuning. The current integration has not yet demonstrated a measured reranking quality gain.

**If pressed.** What is the difference between a targeted regression set and an independent final evaluation set?

Code anchors: benchmark.py, scripts/benchmark_pinecone.py and source-audited label builders.

<!-- page: qa-ragas | QUESTIONS 081 TO 084 | RAGAS evaluation | A running evaluator is not a passed domain benchmark -->

### Q081 Which RAGAS metrics run and why?

**Answer.** The modern runner uses faithfulness, answer relevancy and reference-free context precision. Faithfulness checks support for decomposed claims. Relevancy generates questions from the response and compares embeddings. Reference-free precision judges whether the ordered supplied contexts help explain that response. These views are useful but can miss a wrong premise, missing legal update or necessary facts. They do not replace an independently labelled correctness/citation benchmark. [R5-R7]

**If pressed.** Why does reference-free context precision not measure recall against missing ground truth?

### Q082 Why run RAGAS outside the chat path?

**Answer.** Several judge and embedding calls per answer would make ordinary chat slower and more expensive. The fictional live smoke made four Gemini calls and took about 71 seconds across metric stages, so it runs explicitly rather than delaying every reply. The current application grounding pass is a different per-reply check. A future sampled background evaluator could support trends after budgets, permissions, queue isolation and a stable labelled set are in place.

**If pressed.** How would you sample rare high-risk failures without evaluating every easy greeting?

### Q083 What do your RAGAS scores establish?

**Answer.** The live smoke scored one fictional software example: faithfulness 1.0, relevancy about .87819 and context precision about 1.0. It established that the actual metrics, Gemini adapter and Jina embeddings worked together. It did not evaluate GST knowledge or the capstone's 200 expert-labelled questions. External evaluation of stored book answers was blocked by automatic approval review and was not run; I used a separate fictional fixture and documented that limitation.

**If pressed.** Why must source-export permission remain distinct from whether an API key technically works?

### Q084 How does the evaluator handle failures and unapproved answers?

**Answer.** The export selects released substantive application answers and includes all supplied context, not only cited passages. Unreleased states are skipped; invalid/over-budget cases and provider/metric failures are explicit. Failed metrics are not silently replaced with zero or hidden in a mean. Inputs and judge calls are masked, and RAGAS analytics are disabled. Sharing the generator's model family can still produce correlated judging errors, so independent human labels and alternate judges are future validation work.

**If pressed.** How would you interpret a high average if half of the hard cases failed to score?

Code anchors: evaluation.py, scripts/evaluate_ragas.py, tests/test_ragas_evaluation.py. References: R5-R7.

<!-- page: qa-observability | QUESTIONS 085 TO 088 | Tracing cost and performance | Measure the stage before optimizing the architecture -->

### Q085 What does Langfuse record and what is pending?

**Answer.** The integration creates a root question trace and stage observations for guardrails, embedding/search/reranking, Gemini drafting/grounding and delivery. It records safe metadata and Gemini usage, with body content excluded. The real SDK exported nested observations to an in-memory exporter in tests. Cloud credentials, authentication and dashboard visibility remain pending, so I do not claim an operational remote dashboard. Dollar costs depend on accurate model pricing, not merely the presence of token counts. [R9]

**If pressed.** Why should a tracing outage not turn an otherwise valid answer into an admin case?

### Q086 What caused the slow first question?

**Answer.** A query-time tokenizer path imported heavyweight Transformers dependencies. The repair loaded the cached tokenizer JSON directly and compared IDs/offsets on 151 corpus/question samples. Later startup also made local refusals wait for cloud-index verification; retrieval now initializes after input checks when actually needed. These isolate two avoidable delays. They do not eliminate provider latency or the one-worker queue, and the recorded 11-second replies are not a controlled p95 benchmark.

**If pressed.** What does a warm-cache demo hide about cold startup and external service readiness?

### Q087 How would you calculate cost and p95 honestly?

**Answer.** Record attempts, model versions, usage categories, cache reads/writes where available, embedding/rerank calls and retries. Multiply by the applicable verified prices and include failed calls when billable. For latency, collect a defined workload distribution and report queue time, end-to-end user-visible latency and stage durations; p95 is a percentile over requests, not one fast example. The project currently lacks that aggregate cost/p95 report and has no measured provider prompt-cache savings.

**If pressed.** Why can stage p95 values not simply be added to obtain end-to-end p95?

### Q088 What is drift and why are source hashes not enough?

**Answer.** A source hash tells you bytes changed. Quality drift is a measured change in retrieval or answer behavior over time, which can happen without new source bytes when models or traffic change. A future dashboard should retain dataset/version fingerprints and compare retrieval coverage, citation support, refusal patterns and latency on stable slices. Alert thresholds need an operational response and enough evidence to distinguish noise. No weekly quality trend or drift dashboard is implemented today.

**If pressed.** Would an index that matches every source hash necessarily contain all legally required sources?

Code anchors: telemetry.py, token_budget.py, service.py timings; BACKEND_13 and BACKEND_14.

<!-- page: qa-tests | QUESTIONS 089 TO 092 | Testing and reproducibility | Passing tests must be described at the correct level -->

### Q089 What tests prove the application works?

**Answer.** Unit tests check contracts such as source policy, quote matching and malformed responses. Integration tests exercise API, worker and SQLite transitions with controlled providers. Actual NeMo runtime and RAGAS calculations are tested, and Langfuse SDK export is exercised in memory. Saved live checks cover selected provider/application paths. The last full suite recorded 458 backend tests and 95 frontend tests, plus a later focused assurance check. None of those counts is a domain-accuracy percentage.

**If pressed.** Which important defect can mocked provider tests miss even when all workflow assertions pass?

### Q090 How did you protect the held-out experiment?

**Answer.** The freeze recorded hashes for sources, parse, chunks, labels, tokenizer, implementation and settings before scoring. The command refuses altered inputs or an existing held-out result. I reported the coverage tie rather than modifying settings after seeing it. The source-audited labels still limit independence, so the freeze is experimental discipline rather than proof of representative legal coverage. Future improvements need fresh evaluation data, not repeated optimization against that same small held-out set.

**If pressed.** Why is a source-audited assistant-authored label not the same as an independent expert annotation?

### Q091 What privacy or access test would you demonstrate first?

**Answer.** Use synthetic identifiers and fake transports to inspect exactly what would leave for Gemini, Jina and reranking. Then show an API test where a stale Pro token uses the downgraded current plan, and a plan change during work prevents release. Also show that pending public responses contain no draft/PDF details even if the frontend were malicious. These tests target boundaries, not merely the implementation's own helper return values.

**If pressed.** Why should tests avoid real customer PAN/GSTIN values even when they are meant to test redaction?

### Q092 How do you handle a flaky test instead of hiding it?

**Answer.** Preserve the failure, isolate it and decide whether the cause is a product race, resource contention or an invalid test assumption. Earlier frontend runs hit worker-startup timeouts under competing workloads; a controlled one-worker rerun passed. An intermittent upload-readiness failure was followed by an isolated upload suite and a passing full run. That history does not prove flakiness is solved forever. I would not remove the assertion or quote only the green rerun without context.

**If pressed.** What extra logging would identify readiness failure without printing raw provider errors or secrets?

Code anchors: tests/, freeze_experiment.py and recorded reports. Current historical counts are scoped, not additive.

<!-- page: qa-scale | QUESTIONS 093 TO 096 | Deployment and scaling | Describe a migration path not imaginary production traffic -->

### Q093 What must change before public hosting?

**Answer.** Choose persistent storage and secret management, serve over HTTPS, verify backups/restores, configure abuse controls and monitor worker health. Confirm source permissions for the actual deployment and external processing. Exercise upload, publication, a question, review and downgrade on the hosted instance, then one manual import trigger before enabling a schedule. This has not been demonstrated as a hosted production release. A public URL alone would not establish safe operations or current-law coverage.

**If pressed.** What breaks if SQLite, registered PDFs and snapshots live only on ephemeral disk?

### Q094 How would you handle 100 simultaneous users?

**Answer.** I would first measure arrivals, queueing and provider limits rather than promise a capacity number. The one-worker design serializes questions, so more API processes alone do not safely add throughput. A migration could use Postgres job claims, leases/heartbeats, bounded workers, separate ingestion and query capacity, and provider-aware concurrency limits. It needs crash and duplicate-delivery tests plus a controlled load test. No such capacity or migration is currently verified.

**If pressed.** How do you keep a slow PDF parse from starving interactive answer work?

### Q095 How would you publish or roll back a retrieval change?

**Answer.** Build and verify a versioned candidate snapshot, replay a fixed evaluation and switch only after explicit checks. Preserve old source identities and the previous active configuration for rollback. A larger deployment might shadow traffic or canary a small cohort with agreed error/quality gates. Our source activation controls are not a general canary deployment system, and no automated canary rollback is implemented. Schema, vector model and corpus versions must be compatible during any switch.

**If pressed.** What if a new prompt looks faster but increases unsupported automatic releases?

### Q096 What should happen during a provider outage?

**Answer.** Preserve the user's persisted state and return safe pending/exception behavior rather than fabricate an answer from memory. Reranker failure can use validated vector order; retrieval or required grounding failure cannot silently become a confident answer. Tracing failure should not block delivery. A future production design may add bounded retries, circuit breakers and a separately evaluated backup model, but this version does not implement complete failover or an availability SLA.

**If pressed.** How would you prevent retries from multiplying cost during a long outage?

Code anchors: store.py, service.py, source publication controls and deployment limitations in BACKEND_14.

<!-- page: qa-future | QUESTIONS 097 TO 100 | Future changes and their tradeoffs | Every addition needs a failure target and a test -->

### Q097 Which feature should you add next and why?

**Answer.** A stronger fixed evaluation set should guide the next retrieval change. Combined BM25/dense search is a reasonable candidate for exact provision and notification-number misses, but it should be compared against dense-only and dense-plus-rerank at equal budgets. Another provider or framework is lower value if it does not address a measured failure. I would prioritize correctness evidence and adversarial boundaries alongside the feature rather than add several libraries and claim a more complete system.

**If pressed.** What result would make you decide not to enable hybrid search by default?

### Q098 Would automatic chunk summaries or query expansion help?

**Answer.** They might improve discoverability or recall, but both can introduce generated assumptions. A chunk summary is a derived retrieval aid, not canonical evidence; retain original provenance and hydrate the original passage for generation. Multi-query or HyDE adds calls and can shift intent or amplify access mistakes. I would test these separately on known failures, track latency/cost and keep current access filters ahead of every search. Neither capability is implemented in live chat today.

**If pressed.** How would you detect that a synthetic query retrieves a related but legally different provision?

### Q099 Would ColPali, a moderation model or a larger model solve the gaps?

**Answer.** Each targets a different problem. Visual retrieval may help image-heavy evidence not represented in text. A trained safety classifier may catch attacks missed by explicit rules. A larger generator may improve some reasoning but cannot infer a missing amendment reliably or repair permissions. These additions need labelled cases and cost/latency comparisons. They are not substitutes for fixing parse omissions, corpus coverage or a flawed validation contract. None should be described as already running here.

**If pressed.** Which gap cannot be fixed merely by increasing model size?

### Q100 What would it take to meet the supplied capstone literally?

**Answer.** Beyond the local app, the rubric needs a 200-question expert-labelled answer/citation evaluation, a scored 50-prompt red-team suite, measured cost/cache/p95 reporting and a live longitudinal drift view. It also describes capabilities still missing here, including hybrid fusion, provider prompt-cache management and jurisdiction-aware filtering. NeMo, RAGAS and Langfuse code are present but do not by themselves satisfy the measured outcomes. I would disclose the reduced resume scope rather than assign an invented completion percentage.

**If pressed.** Which requirements are exercised only by synthetic tests rather than real domain evaluation?

Code anchors: PLAN_AND_CAPSTONE_COMPARISON, evaluation.py and proposed experiments in this guide.

<!-- page: qa-ownership | QUESTIONS 101 TO 104 | Ownership and behavioral questions | Explain decisions in your own words -->

### Q101 Did you build this yourself or use AI assistance?

**Answer.** Development was AI-assisted. I should claim ownership only of decisions and code I have reviewed and can explain, not say every line was handwritten or every legal label independently expert-reviewed. The strongest demonstration is to trace a request, predict a failure and show the test or boundary that handles it. Use this answer only after actually studying those paths. If a section is unfamiliar, say what you would inspect instead of inventing experience.

**If pressed.** Can you make a small safe change and identify the relevant tests without an assistant?

### Q102 Tell me about a decision that did not produce the expected improvement.

**Answer.** Parent expansion did not improve coverage on the initial hybrid cases, while naive neighbouring context sometimes displaced useful evidence. The held-out chunking comparison also tied on coverage instead of proving a clear hybrid winner. I kept the simpler live policy and preserved those results. That is a better engineering outcome than hiding the tie. The next experiment needs harder fresh questions that specifically require cross-element conditions, with an equal context budget.

**If pressed.** What would count as evidence that your preferred design should be replaced?

### Q103 Describe your debugging process using one real failure.

**Answer.** A successful basic Gemini request did not prove the application schema would work. The application failed on structured generation. I separated account connectivity from the wire schema, identified the problematic nested constraints and retained strict local validation while simplifying the provider grammar. Then I checked an actual retrieval-to-draft workflow and preserved later quotation failures too. My explanation should identify the trigger, isolation step, code change and verification, without treating one passing request as general reliability.

**If pressed.** What exactly would you have missed if you stopped after receiving HTTP 200?

### Q104 What is the biggest remaining weakness and how would you improve it?

**Answer.** Evidence of broad answer quality is still weak, and the corpus cannot establish comprehensive current law. I would create a fresh source-grounded answer set with qualified review, test answerable/unanswerable/conflicting cases, measure false releases and holds, and expand reviewed notification relationships. In parallel I would benchmark hybrid retrieval and add cost/drift reporting. This is a practical path from a working demo to stronger evidence, not a promise that a dashboard or larger model makes legal answers trustworthy.

**If pressed.** What would you refuse to put on your resume until that work is complete?

Rehearsal rule: state the result, your evidence, the limit and the next test. Never memorize a number without its denominator.

<!-- page: failures-one | ACTUAL FAILURES | Extraction and context failures | Three stories grounded in saved experiments -->

## F01 A plausible heading tree had the wrong parents

**Trigger and symptom.** Firm-book numbering and ICAI single-number headings behaved differently; repeated page furniture could appear as meaningful headings. A readable export hid incorrect section ownership and qualification placement.

**Why it happened.** Generic parser labels and a narrow numbering helper were being treated as a correct hierarchy. Reading order, footnote placement and image-only content also needed inspection.

**Change and proof.** Consolidate numbering logic, filter conservative repeated furniture, and apply a reviewed outline/supplement bound to source and parse checksums. Check actual reference ownership and retained content, not only parent names. The ICAI repair checked 98 canonical references and preserved firm-book content. Unknown documents still require review.

**Interview point.** Better downstream models do not repair missing or misowned source evidence reliably. A reviewed repair is useful when its source dependence is explicit. Evidence: EXPERIMENT_02 and EXPERIMENT_04.

## F02 A budgeted context exceeded its limit by one token

**Trigger and symptom.** A prefix cut from a larger tokenized passage retokenized differently when emitted alone and exceeded the cap.

**Change and proof.** Recount the actual prefix and move the boundary until it fits. Preserve the failing diagnostic and a deterministic regression. Later whole-book-chunk packing also prevents a definition being truncated mid-condition.

**Interview point.** Validate the final representation, not only the calculation that produced it. Token budgets refer to a tokenizer and serialized text, not approximate word counts. Evidence: EXPERIMENT_05.

## F03 Unrelated notifications crowded out the definition

**Trigger and symptom.** Broad notification reservation consumed a small context budget before a complete conceptual definition could fit.

**Change and proof.** Pack complete book chunks; for clearly conceptual questions, select notifications with explicit signals and retain omitted candidates in the private audit. Regression tests check full definitions and selection behavior.

**Remaining failure.** The scope heuristic can miss a relevant amendment. The fix improves selected context, not legal completeness. Evidence: BACKEND_09 and BACKEND_10.

<!-- page: failures-two | ACTUAL FAILURES | Provider and integration failures | Do not turn one repair into a universal success story -->

## F04 A basic Gemini call worked but structured generation failed

The application wire schema's nested constraints were rejected even though an elementary API probe succeeded. Simplifying the provider grammar while keeping strict local Pydantic validation fixed the observed schema failure. Later real-evidence requests still exposed quote issues; the 3.7 comparison still timed out. Explain each result separately. HTTP 200 means a request completed, not that the content passed the application contract. Evidence: BACKEND_08 through BACKEND_11.

## F05 Source quotation validation was too brittle in specific cases

The model flattened table cells, repeated a citation ID for distinct support spans, and changed a decorative bullet. The correct responses differed: keep rejecting substantively altered table quotes, permit distinct source/quote pairs, and narrowly normalize cosmetic line-start markers. Duplicate identical pairs and changed figures still fail. Regression tests establish those boundaries; there is no claim that arbitrary paraphrases count as exact support.

## F06 The interface looked functional while the queue over-escalated

A parent ID did not actually give the model history, the admin inbox only listed pending rows, and tentative opinion flags or missing dates over-blocked ordinary concepts. The fixes added bounded context, all-state admin visibility and a separate grounding/routing lane. A book's source type is not automatically an opinion label. These repairs improve workflow, but a larger labelled set is needed to measure false holds and false releases. Evidence: BACKEND_12 and BACKEND_13.

## F07 Startup and dependency problems changed the diagnosis

Heavy tokenizer imports slowed cold questions. Local policies also waited behind cloud-index startup until retrieval became lazy after the guard. Separately, RAGAS 0.4.3 imported a module removed by langchain-community 0.4.2; pinning a compatible 0.3 series resolved that observed import failure. Describe this as dependency compatibility, not "Gemini was down." Tests must cover actual installed adapters as well as mock contracts. Evidence: BACKEND_13 and BACKEND_14.

## F08 Tests failed under competing resource load

A frontend worker-startup timeout and an intermittent upload-readiness failure were preserved and investigated. The isolated upload suite, subsequent full backend run and reused-worker frontend run passed. Those reruns bound the evidence; they do not prove no race can recur. A future failure should retain safe readiness diagnostics and a reproducible trigger instead of disabling the assertion.

<!-- page: failure-matrix | FAILURE PLAYBOOK | What can still fail | These are risk scenarios not all observed incidents -->

| Failure mode | Current response or limit | What you would test or add next |
|---|---|---|
| Required exception never parsed | No retrieval/prompt can guarantee recovery | PDF-to-element completeness checks and reviewed visual/OCR path |
| Right evidence absent from candidates | Reranking cannot recover it | Keyword/dense fusion ablation and labelled exact-reference misses |
| Correct candidate skipped during packing | Whole chunks may consume too much budget | Budgeted coverage tests; selective context policy with provenance |
| Real quote supports the wrong conclusion | Local quote check alone can pass | Claim-level correctness labels and independent judgment |
| A newer notification is absent | Current-law verification remains false | Expand coverage and explicit amendment chains; expert review |
| Model/verifier unavailable | Private exception; no fabricated substantive answer | Bounded retries, deadlines and provider-aware backpressure |
| Reranker unavailable | Retain validated vector order with audit status | Track fallback frequency and quality delta |
| Supported identifier is obfuscated beyond detector coverage | Pattern masking may miss it | Labelled privacy red team, broader recognizers, conservative export policy |
| Prior context truncates an essential fact | Clarification or an incomplete/wrong inference is possible | Long-thread labelled tests and provenance-aware summaries |
| Worker crashes after provider success | Recovery can repeat the external call | Attempt ledger, leases and idempotency where supported |
| Document is wrongly classified by an admin | Trusted metadata can grant the wrong source scope | Independent source review and least-privilege publication controls |
| Hosted disk or index snapshot is lost/stale | No proven hosted restore process | Persistent volumes, consistent backups, fetch-back and restore drills |

## Diagnostic order

Confirm real/sample mode, identity, plan and query state. Inspect the source/snapshot. Find the first stage that lost evidence or failed. Reproduce with a synthetic case and add a regression at that boundary. Do not share keys or private packets, infer legal truth from valid schema, or infer freshness from a matching hash.

<!-- page: roadmap | FUTURE WORK | Add capabilities in a defensible order | Proposed work must not be presented as deployed -->

| Priority | Addition | Why it earns its complexity | Acceptance evidence |
|---|---|---|---|
| 1 | Fresh answer and source labels | Current evidence is mostly small retrieval/workflow checks | Balanced answerable, unanswerable, conflict, access and follow-up categories; qualified review |
| 2 | BM25 plus dense fusion then reranking | Addresses exact-reference misses without replacing the stack | Paired comparison at equal permitted sources and context budgets; category regressions reported |
| 3 | Scored adversarial suite | Explicit policies are not broad safety evidence | Attack categories, expected outcomes, severity, leakage and false-refusal rates |
| 4 | Real notification release demonstration | Staging alone does not show the final user evidence path | One authorized official source from discovery through review, activation and retrieval |
| 5 | Langfuse cloud verification and cost report | Enables operational diagnostics and real resource accounting | Synthetic trace visible remotely; privacy check; verified model prices; measured per-request costs |
| 6 | Hosted persistent demo and import trigger | Makes the project repeatably demonstrable | Restore/access checks, hosted user/admin smoke, one manual trigger, then enabled schedule |
| 7 | Sampled quality/drift evaluation | Detects regressions after source/model/prompt changes | Versioned baseline, trends, meaningful alerts and a response/runbook |

## What the supplied capstone additionally expects

Its literal rubric calls for 200 expert-labelled Q/A pairs with citations, a 50-prompt red-team suite, cost/cache/p95 reporting and a live drift trend. This project has not passed those outcomes. RAGAS and Langfuse being importable does not satisfy them, and no numerical capstone score is justified.

## What can remain a justified resume simplification

No payment system, Kubernetes, microservice split, self-hosted 70B model or arbitrary jurisdiction expansion is needed to explain the current work. Add visual retrieval for demonstrated visual-evidence misses, model moderation for measured attack gaps, and long-term summaries for tested conversation failures. A better demo comes from verified behavior and honest experiments, not a maximum tool count.

<!-- page: experiment-plan | FUTURE EXPERIMENTS | How to decide one option is better | A concrete protocol for the next version -->

## Retrieval ablation

Freeze a new development set and reserve a distinct final set. Use canonical source spans as required evidence, include legal-identifier and paraphrase slices, and keep source permissions/date inputs fixed. Compare dense-only, dense-plus-rerank and BM25/dense fusion-plus-rerank. Record candidate recall, packed-context completeness, first useful rank, relevance grading where available, fallback frequency and latency. Report results by slice and cache condition, not only an overall mean.

## Generation and safety evaluation

Evaluate response relevance, correctness, evidence support, missed exceptions and scope/effective-date claims. Score safe refusals, useful clarifications, unnecessary review and unsafe automatic releases separately. Include malicious source text, instructions to bypass review, fabricated citations, cross-plan requests, obfuscated identifiers and long-thread ambiguity. Label expected behavior before examining output. Keep withheld drafts out of public examples.

## Prompt caching and cost

First measure repeated stable-prefix tokens, supported provider caching behavior and actual traffic reuse. Static policy text may repeat while retrieved contexts and questions vary. Only implement cache management if the expected savings justify complexity. Record cache-hit/read/write usage and billed costs; do not copy the capstone's advertised hit rate or discount into your results. Invalidate on prompt/model/evidence-policy version changes.

## Scaling migration experiment

Create a reproducible arrival/load profile, including slow-provider and admin-review cases. Observe queue growth and single-writer contention. A proposed Postgres/broker design must pass duplicate-claim, lease-expiry, worker-crash, downgrade-during-work and stale-admin-decision tests before a throughput claim. Keep the baseline deployment available for rollback and test backup/restore with registered source identities.

## Decide in advance what would make you reject the change

Examples: fusion improves exact-reference recall but harms exception coverage; a model improves fluency but increases unsupported releases; summaries shorten prompts but lose transaction facts; extra moderation blocks too many ordinary questions; caching yields negligible reuse. No gain is free, and a measured regression should be a result rather than an embarrassment to hide.

<!-- page: demo | PRACTICE SESSION | Run a clear demo and answer challenges | Five minutes of evidence beats a feature tour -->

## A five-minute demonstration plan

| Minute | Demonstration | What to explain |
|---|---|---|
| 0 to 1 | State the corpus and open the real user flow | Distinguish sample UI from authenticated provider-backed behavior |
| 1 to 2 | Ask a conceptual question, then a referential follow up | Fresh citations, bounded history and current-law limitations |
| 2 to 3 | Show a synthetic blocked request or a pre-recorded failure | Local masking/policy before providers; never use real identifiers |
| 3 to 4 | Open admin all-conversation visibility and a pending exception | Private draft, read-only released text, revisioned decisions |
| 4 to 5 | Show the evidence ledger and one failing-then-passing regression | Explain what was measured, what tied and what remains pending |

Prepare a recorded local walkthrough and saved synthetic results in case a live provider is unavailable. Label recordings and fixtures accurately. A healthy endpoint reports configuration/readiness; it is not proof that every external service or legal answer is correct. Do not silently replace a failed live demo with a sample preview and imply continuity.

## Resume wording you can defend

"Built an AI-assisted GST document research application with Docling ingestion, Jina/Pinecone retrieval and reranking, evidence-bound Gemini responses, server-enforced source permissions, local identifier masking and asynchronous exceptional review. Added executable NeMo policies, an off-path RAGAS evaluator and metadata-only Langfuse instrumentation."

If adding a metric, state its actual denominator and scope: complete source-labelled evidence on 9/9 answerable held-out questions from one chapter, with all three chunkers tied. Do not write "100% accurate GST chatbot" or "production-grade compliance."

## Rehearsal scoring

Give yourself one point each for explaining: the choice; the constraint; the code path; the test/measurement; the failure/limit; and the condition for switching approaches. If you cannot explain a code anchor, study it before using the first-person answer. Practice Q015, Q038, Q054, Q059, Q083 and Q104 without looking at the guide.

<!-- page: quick-sheet | LAST MINUTE REVISION | Definitions formulas and traps | Keep the distinctions not just the vocabulary -->

| Term | Meaning you should be able to explain |
|---|---|
| Cosine | dot(a,b)/(norm(a) norm(b)); equals dot product after nonzero L2 normalization |
| Precision and recall | Precision: relevant returned / returned. Recall: required relevant found / required relevant; define the evidence unit |
| MRR | Mean reciprocal rank of the first useful hit; does not require all necessary evidence |
| nDCG | Discounted graded relevance normalized by the ideal ranking; needs meaningful relevance labels |
| RRF | Sum 1/(k + rank) across result lists; k is a rank-fusion constant to choose and evaluate |
| Faithfulness | Support for answer claims within supplied context; not legal truth or freshness [R5] |
| Answer relevancy | RAGAS reconstructs questions and compares embeddings; it is not an expert correctness label [R6] |
| Reference-free context precision | Context usefulness relative to the response, not recall against absent ground truth [R7] |
| p95 | A request-distribution percentile; one fast request and summed stage p95s do not establish it |
| Snapshot fingerprint | Binds source/embedding/schema identities; not a complete legal-coverage claim |
| Optimistic revision | Reject an edit based on stale state; not automatic merging or a distributed lock |
| Idempotency | Repeating an operation preserves its intended committed effect; does not guarantee only one provider charge |

## The seven traps

- HybridChunker is not hybrid search. Parent context is not conversation memory.
- A source quote can be real while its attached conclusion is unsupported.
- Current database authorization beats a stale JWT plan; UI choices do not grant source access.
- History is context, not fresh legal evidence. A prior S1 marker belongs to its old packet.
- A hash detects changed bytes; it cannot prove all amendments were found.
- RAGAS scores from one fictional example are not GST accuracy; tests are not expert answer labels.
- Langfuse SDK integration is not a verified cloud dashboard. NeMo policies are not a universal safety classifier.

Remember the useful numbers: 149 active records in the recorded corpus; 2,048 retrieved-context tokens; up to three ancestor exchanges; 458 last full backend tests and 95 frontend tests; about 11 seconds for two observed ordinary requests. Always qualify their date and scope.

<!-- page: local-evidence | REFERENCES AND REPRODUCTION | Local evidence you should inspect | Historical reports are not interchangeable snapshots -->

| Evidence document | Why it matters |
|---|---|
| docs/EXPERIMENT_02_REPAIRS.md | Fixed/hierarchical/hybrid comparison, parent experiments, freeze and held-out tie |
| docs/EXPERIMENT_04_STRUCTURE_REPAIR.md | ICAI page furniture, reviewed outline, ownership and preservation checks |
| docs/EXPERIMENT_05_NOTIFICATIONS.md | Selected notification clauses, date boundaries and token-budget defect |
| docs/BACKEND_02_PINECONE.md | Hosted/local comparison, numerical parity failure and source-policy validation |
| docs/BACKEND_07_PDF_UPLOADS.md | Private uploads, provenance review and replacement publication |
| docs/BACKEND_08_GEMINI_LIVE_CHECK.md | Schema diagnosis, accepted default and failed model comparison |
| docs/BACKEND_10_PROMPT_CONTEXT_EVAL.md | Preserved 16/18 development observations and real-book failures |
| docs/BACKEND_13_RERANKING_AND_CONVERSATIONS.md | Actual follow-up wiring, all-conversation admin visibility and timing breakdown |
| docs/BACKEND_14_ASSURANCE_AND_PRIVACY.md | Masking, executable NeMo, RAGAS synthetic smoke, Langfuse memory export and limits |

## Reproduce without inventing new evidence

```text
uv sync --locked --extra assurance
.venv/Scripts/python.exe -m unittest discover -s tests -q
scripts/frontend.ps1 -Action test
scripts/frontend.ps1 -Action build
scripts/start-local.ps1
```

Inspect settings before running. These commands verify software behavior; they were not rerun while writing the PDF. Startup can contact configured services when needed. Never publish local credentials or source-bearing artifacts.

```text
.venv/Scripts/python.exe scripts/evaluate_ragas.py --dataset tests/fixtures/ragas_synthetic.json --run --limit 1 --strictness 1 --output output/ragas/smoke.json
```

The last command makes external Gemini/Jina calls on the fictional fixture. Evaluate real source content only under applicable permission and processing approvals. An earlier stored-answer evaluation was rejected by automatic approval review; the synthetic run is not a workaround using those same private excerpts.

<!-- page: official-references | REFERENCES AND REPRODUCTION | Official references and final boundaries | Check behavior against the versions you actually run -->

The following primary references were consulted on 1 November 2026 for the relevant technical concepts. Provider offerings, pricing and library APIs can change. The guide's measured project results come from the local evidence on the previous page, not from vendor marketing.

- **R1 Docling chunking.** Hierarchical structure and tokenizer-aware hybrid chunking. https://docling-project.github.io/docling/concepts/chunking/
- **R2 SQLite WAL.** Read/write concurrency and deployment constraints. https://www.sqlite.org/wal.html
- **R3 Pinecone namespaces.** Namespace organization and multitenancy examples. Our three namespaces are source partitions chosen by backend policy. https://docs.pinecone.io/guides/index-data/implement-multitenancy
- **R4 NeMo checking API.** Input/output rails without normal answer generation. https://docs.nvidia.com/nemo/guardrails/run-guardrailed-inference/using-python-apis/check-messages
- **R5 RAGAS faithfulness.** Claim support against context and its measurement. https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/
- **R6 RAGAS answer relevancy.** Generated questions and embedding comparisons. https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/answer_relevance/
- **R7 RAGAS metric catalogue.** Distinct metric requirements and interpretations. https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/
- **R8 GitHub scheduled events.** Trigger behavior, default-branch requirements and timing caveats. https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
- **R9 Langfuse instrumentation.** Observation contexts, nested stages and usage recording. https://langfuse.com/docs/observability/sdk/instrumentation

## Version context

The saved assurance setup resolved NeMo 0.24.1, RAGAS 0.4.3, Langfuse 5.0.4 and a compatible langchain-community 0.3.31. The project default generator ID is gemini-3.5-flash-lite and reranker ID is jina-reranker-v3.5 in the inspected settings. These are repository configuration and recorded observations, not a claim that those are globally newest, universally best or available on every account.

## What this guide cannot guarantee

No finite question bank covers every interviewer. The 104 questions and follow ups cover the project's main engineering decisions and known limits. Strong preparation means being able to reason from a new constraint, inspect unfamiliar code honestly and design a fair test, rather than memorize every paragraph. Revisit this guide whenever the implementation or evidence changes.
