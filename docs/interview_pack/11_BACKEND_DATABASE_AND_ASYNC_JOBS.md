# Backend, database and asynchronous jobs

FastAPI exposes the public and admin APIs. SQLite stores app state and worker jobs. Disk retains source artifacts. The question route returns HTTP 202 with a persisted row. Claim and finalization use state checks in short transactions. Model calls happen outside those writes. Restart recovery can requeue interrupted work, which can repeat an external call. This is a single-worker design with no exactly-once provider guarantee.

| Boundary | Interface or invariant |
|---|---|
| Submit/result | `POST /queries` and owner-scoped `GET /queries/{query_id}` |
| Review | `GET /admin/reviews`; draft, decision and reprocess under `/admin/queries/{query_id}` |
| Upload | Admin reserves and sends checksum-bound binary PDF through `/admin/uploads` routes |
| Scheduled import | `/internal/notification-sync/jobs` uses dedicated auth and an idempotency key |
| Publication | Prepare, verify and explicitly activate a matching snapshot after source review |

Question claims and source import deduplication are different mechanisms. A repeated scheduler request can use the same key. A new import can still discover the same already stored PDF version and deduplicate by version/hash. A staging failure or stale publication base must not silently alter the active corpus. The GitHub runner merely initiates and polls work on the durable host.

For scaling, explain queue delay, short lock duration, independent provider limits and how a worker lease would be reclaimed. WAL supports concurrent readers with short writes, while writers remain serialized. Add indexes, measure queue time, and consider managed SQL/queue infrastructure once workload warrants it. See [SQLite](90_project_notes/BACKEND_01_FASTAPI_SQLITE.md), [scheduled jobs](90_project_notes/BACKEND_06_HOSTED_SYNC.md), [PDF uploads](90_project_notes/BACKEND_07_PDF_UPLOADS.md) and [controlled publication](90_project_notes/BACKEND_05_SOURCE_PUBLICATION.md).

## Practice questions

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
