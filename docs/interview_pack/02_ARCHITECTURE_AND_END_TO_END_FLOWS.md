# 02 — Architecture and end-to-end flows

Snapshot: **20 November 2026**. A logical diagram describes responsibilities; it does not mean every box is a deployed microservice.

## The application in one picture

```mermaid
flowchart TD
  U[React user and admin UI] --> A[FastAPI authentication and endpoints]
  A --> S[(SQLite users queries reviews jobs)]
  S --> W[One backend query worker]
  W --> P[Local privacy masking and NeMo input policies]
  P --> R[Plan-filtered retrieval]
  B[BM25 permitted books] --> R
  V[Jina embedding and Pinecone candidates] --> R
  R --> F[RRF and optional Jina reranking]
  N[Reviewed notification metadata and date checks] --> C[Budgeted evidence context]
  F --> C
  C --> G[Gemini structured draft]
  G --> Q[Citations quotes grounding output policies risk]
  Q --> D{Server delivery decision}
  D --> X[Automatic answer clarification or safe response]
  D --> H[Private admin review]
  H --> X
  X --> S
  S --> U
```

The diagram is conceptual. Privacy masking is repeated at sensitive boundaries, not only at a single input box. The worker can short-circuit greetings or blocked inputs before cloud retrieval. BM25 and dense candidate branches currently run sequentially inside the worker.

## Three different stores

| Store | Contents | Why it exists |
|---|---|---|
| Local/private filesystem | PDFs, parsed artifacts, corpus snapshots, staged uploads, caches | Original evidence and reproducible source versions |
| SQLite | Users, plans, questions, states, private packets/drafts, review events and job registries | Durable application state and transitions |
| Pinecone | Searchable vectors plus identifying metadata in source namespaces | Hosted similarity retrieval |

Pinecone is not the user database or the canonical PDF store. The application hydrates hits from the active local corpus and rejects mismatches. A vector can be similar and still be stale, unauthorized or unusable.

## Flow A — A PDF becomes searchable

1. Admin identifies the source as ICAI book, firm book or notification. A replacement also identifies the previous document.
2. The upload is reserved with expected size and checksum. Binary transfer must match the reservation and pass validation.
3. A background parse creates private Docling artifacts. It preserves source element references and PDF-page provenance.
4. Chunk construction groups text using the chosen structure/token policy. A new layout is not silently given a chapter-specific repair from another PDF.
5. An admin reviews the original source and parsed structure. Notification identity, dates and operative clauses need anchored metadata review.
6. A publication snapshot is prepared. Index/verification steps confirm the matching records and retrieval mode.
7. Activation changes the active corpus under version checks. The worker rebuilds retrieval state when its snapshot changes.
8. Replacement retires old retrieval content while preserving historical PDF identities needed for old citations.

**Crucial distinction:** uploaded, parsed, reviewed, indexed and active are different states. Downloading a PDF does not mean a customer can rely on it.

## Flow B — A normal user asks a question

1. React sends the question to an authenticated endpoint. There is no client-selected trusted namespace list.
2. The API resolves the authenticated account and its current plan. It checks ownership of any parent message.
3. Supported sensitive identifiers are masked before new question persistence. The API stores a queued request and returns a query ID rather than keeping a browser connection open through all work.
4. The worker claims the job, reconstructs allowed bounded conversation context, and applies local policies.
5. For the hybrid mode, BM25 searches permitted books; Jina embeds the masked retrieval question and Pinecone searches permitted namespaces. Canonical hydration and access checks precede fusion/reranking.
6. RRF combines candidate ranks; Jina can rerank the bounded pool. A separate notification lane considers reviewed metadata and supplied date/topic information.
7. The context packer chooses complete book evidence under a token budget and records omissions. Irrelevant volume is not automatically better context.
8. Gemini receives system instructions, the masked question/context and identified evidence. It returns a structured draft or an appropriate non-answer outcome.
9. Local structure/citation/quote checks, a separate grounding pass, output rails and risk policy determine the result.
10. The store rechecks relevant state/access before release. React polls and renders only the public representation.

There is no guarantee that every question reaches step 8. Unsupported input, missing keys, a provider outage or a policy refusal may stop earlier.

## Flow C — The exceptional review lane

A valid private draft is not necessarily publishable. Source conflict, explicit opinion, high-consequence language, a failed quality check or another retained review reason can leave it pending. The customer sees a status message, not the draft or private packet.

Admin reads the evidence, edits a draft if necessary, then makes an explicit decision: approve, edit and approve, refuse or request clarification. Revision checks reject stale edits. Approval must use valid citation choices and compatible current access. The public answer records how it was released; an automatic answer should not be mislabelled as a human approval.

This is asynchronous: a user does not need to stay online until the admin finishes. The initial plan sent much more work to review. The later policy intentionally lets routine supported answers through.

## Flow D — Follow-up and downgrade

Suppose a Pro user asks a question that used the firm book and then asks “What about that exception?” The parent ID identifies the conversation, and bounded earlier exchanges provide referents/facts. Earlier answer prose is not promoted to legal evidence: the new turn retrieves evidence again.

If the user is downgraded, the old approved answer remains viewable within retention, but new Plus retrieval and model context must not reuse restricted Pro evidence. The database plan is checked again; an old JWT is not an entitlement snapshot for future work. This explains why “show history” and “use history as model input” need separate policies.

## Flow E — Scheduled notification discovery

```text
GitHub schedule/manual trigger
  -> narrowly authenticated job request with idempotency key
  -> durable backend import job
  -> bounded official listing discovery and versioned PDF download
  -> private Docling staging
  -> admin metadata/source review
  -> publication preparation, index verification, activation
  -> newly active material available for later questions
```

The GitHub runner acts as a trigger, not the persistent database. A completed import means staging completed; it does not certify legal freshness or automatically approve a source. The schedule is opt-in and has not been demonstrated as a live hosted feed.

## Flow F — Intended hosted routing

```text
Browser /                   -> Vercel frontend service (Vite files)
Browser /api/...             -> Vercel app service (lean FastAPI gateway)
Gateway runtime backend URL -> Railway Python service (planned persistent /storage)
Railway backend             -> Jina / Pinecone / Gemini; optional Langfuse metadata
```

The gateway strips `/api` once. The frontend uses the same public origin. Provider secrets live on the persistent backend. A static browser is not a server-side Vercel service-binding caller; the gateway's external backend URL is explicit runtime configuration. No live hosted deployment is claimed.

## Boundaries an interviewer may challenge

**“Where does trust begin?”** Authentication identifies the caller; current database state controls permissions. PDFs and user/model text are untrusted content. Evidence is usable only when it belongs to the active permitted corpus and passes relevant checks.

**“Who chooses whether an answer is public?”** Server code and persisted transitions. Gemini supplies draft content and quality signals, not a publish command.

**“Which component understands current GST law?”** None is proven to do so comprehensively. Reviewed metadata handles the included sample; incomplete amendment history and unresolved applicability remain material limits.

**“What is the critical path?”** Queue wait, retrieval initialization, query embedding, vector search, reranking, context preparation, generation, grounding and final storage. Parsing is normally ingestion work, not work repeated on every question.

**“Why not one database for everything?”** It could be a future simplification, but the current separation gives each component a clear responsibility. Consolidation would need a migration plan and retrieval parity checks, not just a vendor swap.

Source trail: `src/gst_rag/api.py`, `service.py`, `store.py`, `models.py`, `notification_publication.py`, `sync_jobs.py`, `uploads.py`, `hosting/gateway/app.py`, `vercel.json`.
