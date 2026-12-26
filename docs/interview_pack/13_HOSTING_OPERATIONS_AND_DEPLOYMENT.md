# Hosting, operations and deployment

The prepared design uses two Vercel services. The Vite frontend serves assets and routes. The lean FastAPI gateway handles `/api` and `/api/*`, strips the prefix once and forwards to a configured Railway HTTPS origin. The browser uses same-origin requests. The external origin is runtime configuration. A static browser and external Railway host do not participate in Vercel internal service bindings.

The Railway design keeps a single Python backend with a persistent `/storage` volume. The disk holds the SQLite data, corpus, PDFs and job state that must survive restart. The launcher preflights the mount, explicit JWT secret, registered source checksums and tokenizer. The gateway starts no application database and returns 503 when the upstream is unconfigured. Hosted uploads are capped at 4,000,000 bytes. Self-hosted uploads retain the 25 MiB limit.

The Vercel project was created. The deployment record still has no live public URL. Railway setup, Linux image build, resource-fit measurement, private corpus provisioning, production boot and live end-to-end verification remain pending. Both frontend build modes and focused gateway/launcher tests passed. The Windows builder hit a symlink permissions error during local Vercel startup.

For a first release, build and measure the image, provision a volume and fresh admin, verify restart durability and real provider auth, attach the gateway, then exercise login, plan filtering, review and a manual notification import before enabling the schedule. A health response alone covers process/configuration rather than a real generation round trip. See [Vercel configuration](90_project_notes/VERCEL_SERVICES.md) and [Railway backend](90_project_notes/RAILWAY_BACKEND.md).

## Practice questions

### Q093 What must change before public hosting?

**Answer.** Build and boot the persistent backend on Railway with a private corpus, provider settings and mounted storage. The prepared Vercel frontend and FastAPI gateway route public browser requests through /api to that backend. Verify login, authorized retrieval, review and durability after restart before enabling scheduled import. The Vercel project exists and end-to-end hosted deployment is pending.

**If pressed.** Why does the gateway have no service binding, and what state must survive a redeploy?

### Q094 How would you handle 100 simultaneous users?

**Answer.** I would first measure arrivals, queueing and provider limits rather than promise a capacity number. The one-worker design serializes questions, so more API processes alone do not safely add throughput. A migration could use Postgres job claims, leases/heartbeats, bounded workers, separate ingestion and query capacity, and provider-aware concurrency limits. It needs crash and duplicate-delivery tests plus a controlled load test. No such capacity or migration is currently verified.

**If pressed.** How do you keep a slow PDF parse from starving interactive answer work?

### Q095 How would you publish or roll back a retrieval change?

**Answer.** Build and verify a versioned candidate snapshot, replay a fixed evaluation and switch only after explicit checks. Preserve old source identities and the previous active configuration for rollback. A larger deployment might shadow traffic or canary a small cohort with agreed error/quality gates. Our source activation controls are not a general canary deployment system, and no automated canary rollback is implemented. Schema, vector model and corpus versions must be compatible during any switch.

**If pressed.** What if a new prompt looks faster but increases unsupported automatic releases?

### Q096 What should happen during a provider outage?

**Answer.** Preserve the user's persisted state and return safe pending/exception behavior rather than fabricate an answer from memory. Reranker failure can use validated initial retrieval order; retrieval or required grounding failure cannot silently become a confident answer. Tracing failure should not block delivery. A future production design may add bounded retries, circuit breakers and a separately evaluated backup model, but this version does not implement complete failover or an availability SLA.

**If pressed.** How would you prevent retries from multiplying cost during a long outage?
