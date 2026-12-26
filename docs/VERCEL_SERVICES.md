# Vercel Services setup

Prepared 4 November, updated 5 November 2026. Vercel project **bharat-gst** exists in the user's authorized workspace and uses Node 24. **No deployment is live.** Railway account access is pending. The selected approach keeps persistent Python/SQLite work on Railway and hosts the frontend plus a lean API gateway as two Vercel services.

## Current layout

The repository-root `vercel.json` is the source of truth. It defines:

| Service | Root/framework | Public ingress | Calls another service? |
| --- | --- | --- | --- |
| `app` | `hosting/gateway` / FastAPI, entrypoint `app:app` | `/api` and `/api/*` | External Railway HTTPS backend via runtime `GST_BACKEND_URL` |
| `frontend` | `frontend` / Vite | All remaining paths, including `/` and assets | No server-side caller; browser uses `/api/*` |

Rewrites are ordered API first, frontend catch-all last. Build/dev/output settings belong to their services, not the root. Vercel preserves `/api`; the gateway strips that prefix exactly once when forwarding to Railway. Its independent FastAPI/HTTPX dependencies exclude Docling and SQLite initialization. Existing `gst_rag.api:create_app` self-hosting remains unchanged. The earlier root `app.py` remains a local ingress fixture; it is no longer the Vercel service root.

The Vite `vercel` build mode uses asset base `/` and browser API base `/api`. The ordinary build retains assets under `/app/` and the previous FastAPI API paths. Vercel development mode honors its assigned `PORT` and disables the standalone `/api` development proxy; public Vercel routing owns that path.

## Bindings: none required by the existing code

The static frontend has no server-side API caller; browser `fetch('/api/...')` uses public ingress. The gateway calls an external Railway backend, not another Vercel service, so `GST_BACKEND_URL` is explicit runtime configuration rather than a Vercel binding. It is not embedded in the browser build.

Consequently the final configuration currently has **zero bindings and zero internal-only services**. API endpoints remain protected by the existing application authentication and admin authorization. Publicly routable does not mean anonymously authorized. `/internal/notification-sync` endpoints, if enabled later, still require their dedicated application secret.

If a future server function genuinely calls another service, add the binding on that calling service, with all four fields (`type`, `service`, `format`, `env`), and consume that injected URL only at runtime. Do not manually set its environment variable. Do not add an unused binding simply to satisfy a configuration example.

## Why the gateway returns 503 until Railway is ready

The existing backend stores accounts, conversations, reviews, source registries, locks, corpus JSON, uploaded PDFs and staging files on local disk. A single background query-worker owner manages the SQLite queue. The local `data/` directory and tokenizer/model caches are not in the repository.

Vercel Functions and container services do not provide this application's persistent single-owner filesystem arrangement. A temporary directory or a startup environment flag cannot establish durability. Daemons do not add persistent shared SQLite storage. The 25 MiB admin upload allowance also exceeds the documented standard Function request payload limit.

The gateway never constructs the stateful API. Until runtime `GST_BACKEND_URL` contains a valid HTTPS backend URL, it responds:

```json
{"status":"unavailable","error":"hosting_storage_unconfigured"}
```

This has HTTP 503 and `Cache-Control: no-store`, including at `/api/health`. Once configured, the gateway forwards methods, queries, bearer authentication and idempotency headers to the validated HTTPS origin. It streams PDFs, filters cookies/hop headers, disables redirect following and returns safe 502 transport errors. No local database or provider keys are needed on Vercel.

Hosted uploads are capped at **4,000,000 bytes**. The Vercel-mode admin UI and API client advertise/enforce 4 MB; standalone self-hosting retains 25 MiB. Larger hosted uploads need a separate direct upload arrangement.

Hosting work:

1. **Selected: Railway persistent backend.** `Dockerfile`, `railway.json` and `deploy/` prepare one backend with one `/storage` volume. See `RAILWAY_BACKEND.md`. Railway connection, Linux build, private corpus/secrets provisioning, administrator setup and live verification are pending. No paid plan was activated.
2. An all-Vercel stateful backend would require SQL/file/queue migration, which is not part of this split-host deployment.

Docling/Transformers remain project dependencies, so lazy imports alone do not remove their Linux installation footprint. Do not assume successful local builds prove the complete Python bundle fits the cloud runtime.

## Verified agent setup

- Fetched `https://vercel.com/get-started.md` and consulted the Services, routing and binding references.
- Installed Vercel CLI **65.11.0** globally. The CLI `whoami` check reported logged out; MCP OAuth is a separate authentication path.
- Installed the official Vercel guidance plugin for **Codex only, user scope**, through the official installer. It requests a client reload to expose newly installed guidance commands; no restart was forced during this task.
- Added user-wide MCP endpoint `https://mcp.vercel.com` using `codex mcp add vercel --url ...`; OAuth completed successfully. Authenticated `list_teams` succeeded with an empty team list, and documentation search succeeded. No team, project, billing choice or scope was invented.
- Subsequent project access returned workspace 403 until the user approved the correct workspace consent link. The authenticated project listing then succeeded. Created project `bharat-gst` (`prj_qa478tiz4PbPg2evLN8oaWoBmWiF`) in the verified default workspace, selected Node 24, and stored the returned IDs in ignored `.vercel/project.json`. No deployment exists yet.
- No cloud secrets, source files or PDFs were uploaded. `.vercelignore` explicitly excludes `.env*`, `data`, documents, generated reports and local environments/dependencies. `.vercel/` project metadata is Git-ignored.

## Validation

- Hybrid retrieval and publication correctness are documented in `BACKEND_15_HYBRID_RETRIEVAL.md`; one actual Jina/Pinecone/RRF/rerank request succeeded.
- The ingress contract tests verify preserved `/api` routing, child startup/shutdown, authorization status preservation, no local database construction on cloud and truthful 503 responses.
- Frontend tests cover production API bases, Vercel assets/ports, disabled development proxy and the hosted-storage error. Both Vercel and existing self-hosted frontend builds passed.
- Ran `vercel dev --local --listen 127.0.0.1:3100 --yes` with Node 24 and isolated storage. It detected **app [FastAPI]** and **frontend [Vite]**, then failed while installing CLI builders with Windows **EPERM creating symlinks** in its `builders-vlt` cache. The services did not finish starting. This is a local CLI/platform validation limit; no successful Vercel end-to-end run or cloud build is claimed.
- Final regression verification on 5 November: **480 backend tests passed**, **103 frontend tests passed**, TypeScript checking passed, and both frontend build modes passed. The regular local launcher found a different application on port 8000 and deliberately left it running; it did not reload that service as Bharat GST.
- Split-host follow-up: **13 offline gateway tests** and **10 launcher/lock contract tests** passed. The affected frontend API/upload/deployment suites passed **36 tests**, including rejecting an oversized hosted upload before any reservation. These results overlap earlier suites. The regenerated CPU lock was checked, but its Linux installation, Docker image and memory usage remain unverified until a backend build can run.

`GST_STORAGE_ROOT` belongs to the persistent backend; use `/storage` for its Railway volume. It is not needed in the lean Vercel gateway. Set the gateway's `GST_BACKEND_URL` only after the actual Railway HTTPS origin is available. Provider keys and JWT signing secrets belong only to the backend.

Reproduce local routing after resolving the Windows builder issue, on an unused port:

```powershell
# Without GST_BACKEND_URL the gateway returns an expected safe 503.
# Set that variable to the real HTTPS backend once it exists.
vercel dev --local --listen 127.0.0.1:3100 --yes
```

Use Node 22.12+ (the bundled Node 24 works). The lean gateway starts no local worker or database. Its contract tests require no Vercel account or real upstream:

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p test_hosted_gateway.py -v
```

## Current handoff

The service names, public routing and zero-binding layout were shown for review; the user then instructed deployment. Names and public paths remain the same. The API service now uses the lean gateway root. Railway connection is the remaining user action; no further general permission or architecture approval is needed. Deployment and live verification continue once that account is connected.

Official references: [setup](https://vercel.com/get-started.md), [services](https://vercel.com/docs/services), [routing](https://vercel.com/docs/services/routing), [bindings](https://vercel.com/docs/services/bindings), [container storage](https://vercel.com/i/can-you-run-docker-compose-on-vercel), [daemon limits](https://vercel.com/docs/daemons/limits), [function limits](https://vercel.com/docs/functions/limitations).
