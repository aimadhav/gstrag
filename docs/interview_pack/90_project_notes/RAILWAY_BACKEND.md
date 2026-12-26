# Railway persistent backend

Prepared 5 November 2026. Files only: no Railway connection, deployment, payment,
secret upload, corpus upload or account creation has occurred. Docker CLI exists;
the Docker daemon is unavailable on this machine. **Linux build, image size,
runtime memory and production boot remain unverified.**

## One backend connection

Connect one Railway account/project/environment and create **one backend service**
from this repository's root Dockerfile. Attach **one persistent volume at
`/storage`**. Set `GST_STORAGE_ROOT=/storage`, so the SQLite database is
`/storage/data/app/gstrag.sqlite3`. Do not mount at `/storage/data` while setting
the root to `/storage`, and do not point this service at the local demo database.
Volume attachment and private service variables are dashboard/CLI provisioning;
`railway.json` does not create them. Keep one replica, one region, one Uvicorn
process and the existing in-process queue owners. No separate worker service,
cron service, database service or second volume is required.

Railway provides `PORT`; the launcher binds `0.0.0.0:$PORT`, uses one worker and
executes Uvicorn directly for signal handling. There is no pre-deploy command;
volumes are available at runtime, not at image-build/pre-deploy time. The image
runs as root to match Railway's default volume ownership. Startup checks the
mount, explicit JWT secret, reviewed nonempty corpus, registered PDF paths and
checksums, and cached tokenizer **before constructing the API**. Missing private
provisioning causes exit 1, not an empty healthy backend. SQLite schema creation
by the existing application is allowed after preflight; no users are created.

The existing `/health` is a process/configuration healthcheck. It does not prove
Gemini/Pinecone/Jina access, successful retrieval or a working customer login.
Publication changes after boot still require normal application review gates.
Volume-backed redeploys can have downtime; do not enable overlapping replicas.

## Required before first deployment

1. Finish the single Railway account/project/environment connection. The main
   task owns that connection and the already-approved Vercel scope.
2. **CPU lock blocker cleared by the main task.** The verified lock contains
   194 packages, torch 2.15.0 / 2.15.0+cpu and torchvision 0.29.2 / 0.29.2+cpu
   platform variants, all from `https://download.pytorch.org/whl/cpu`, with no
   NVIDIA or Triton packages. `python deploy/check_lock.py` passes. The main task
   added direct torch/torchvision dependencies so the existing uv sources apply;
   this deployment-file task did not edit `pyproject.toml` or `uv.lock`. Keep
   the guard and `uv sync --locked`; Linux wheel installation remains untested.
3. Build on Linux/Docker with sufficient local disk, inspect the resulting image
   size and dependencies, and measure peak runtime memory during retrieval,
   authentication and representative PDF parsing. No trial-fit claim is made.
   Resolve base-image digests before a release requiring byte-level image
   reproducibility. Version tags and apt packages can change; `uv --locked` pins
   application dependencies and `deploy/assets.json` pins model commits.
4. Attach the one volume, privately supply the variables below and privately
   provision the reviewed corpus and registered PDFs with checksums. Do not copy
   the complete local `data/` directory or the local SQLite databases.
5. Run the read-only preflight, explicitly bootstrap a fresh administrator, and
   verify login, authorized retrieval, persistence after restart, review/upload
   behavior and private backup/restore before public frontend ingress is enabled.
6. The main task must configure the external Vercel gateway to the final Railway
   HTTPS origin (`GST_BACKEND_URL`) and verify `/api/*` forwarding. This task does
   not edit the gateway, frontend, auth, API, `vercel.json` or internal bindings.
   The Railway API uses `/health`, `/auth/token`, etc. without an `/api` prefix;
   the gateway must strip `/api` once. Same-origin browser ingress avoids needing
   a new CORS implementation. A Railway service URL alone does not wire the UI.

## Private variables and capabilities

| Variable | Value / action |
| --- | --- |
| `GST_STORAGE_ROOT` | `/storage` (also the attached volume mount path) |
| `GST_JWT_SECRET` | Fresh private random secret, at least 32 bytes; retain across restarts |
| `GST_RETRIEVER` | Default `bm25`; `hybrid` additionally needs private Jina/Pinecone keys and a correctly indexed corpus |
| `GST_GENERATION` | Default `gemini`; privately supply `GEMINI_API_KEY` for drafting (missing key is not working generation) |
| `GEMINI_MODEL` | Explicitly verify chosen model access before enabling drafting |
| `GEMINI_ALLOW_FIRM_CONTENT` | Leave `false` unless the existing explicit data-use consent is met |
| `GST_RERANKER` | Default `off`; `jina` needs private `JINA_API_KEY` |
| `GST_NEMO_ENABLED`, `GST_LANGFUSE_ENABLED` | Default `true`; assurance extras are installed. Langfuse also needs its private keys/base URL to export metadata |
| `GST_UPLOAD_WORKER_ENABLED` | Default `false`; enable only after explicit parser-asset provisioning and PDF parsing memory validation |
| `GST_NOTIFICATION_SYNC_ENABLED` | Default `false`; enable only with a separate private sync secret and validation |

The full base Docling/Transformers/CPU-PyTorch dependencies remain installed;
disabled parsing does not make their image footprint disappear. The build uses
`uv sync --locked --extra assurance` and retains NeMo/Langfuse integration with
their existing status/failure behavior. Existing identifier masking and core
review behavior remain as implemented. No provider keys are required for BM25
retrieval/manual review; missing keys do not establish working generation or
tracing. For the intended configured experience, explicitly set
`GST_RETRIEVER=hybrid`, `GST_RERANKER=jina`, `GST_GENERATION=gemini` and supply
private Jina/Pinecone/Gemini variables after the connection is ready.

## Private corpus and first account

The existing local corpus (149 + 5 PDFs, supplied task inventory) is untracked
private material. It is deliberately excluded from Docker context and the image.
It must not become committed files, frontend/public assets, or a public archive.
Through an approved private transfer channel, stage only the authorized
`data/app/corpus.json` and its referenced `data/sources/...pdf` paths beneath the
volume root. Preserve relative paths, IDs, access-plan metadata and checksums.
Additional reviewed publication/ingestion artifacts and registries require a
separate selective migration plan if history must be preserved. Do not silently
import staging directories, firm excerpts beyond consent, demo users, questions,
conversations, answers, JWT key files, `.env` or local customer databases.

With the volume mounted and private variables supplied, run inside the service:

```sh
python /app/deploy/start.py --check
python -m gst_rag.manage init-admin --username YOUR_ADMIN_NAME
```

The first command is read-only and does not start the API or database. The second
is a deliberate operator action with hidden password prompts; use an interactive
TTY, never put a password in arguments, environment examples, chat or logs. It
creates a fresh schema/admin only when explicitly invoked. Normal startup never
runs `init-admin`, fixture launchers, local demo seeders or corpus preparation.
An empty account database cannot support login until this step is completed.

## Trial limits and build verification

Railway currently lists Trial limits of **4 GB image, 1 GB RAM and 0.5 GB volume**.
These are constraints, not proof this application fits. CPU torch, Docling and
model assets may exceed the image limit. Concurrent query/upload processing,
large corpus indexes and Argon2 verification may exceed RAM. PDFs, corpus JSON,
SQLite/WAL files, ingestion staging, publication history and filesystem overhead
must all fit the volume with operating headroom. Measure the selected private
provisioning set before transfer; 154 PDFs alone do not establish its size.
If limits fail, stop and obtain an explicit plan/resource decision. No upgrade
or paid deployment is authorized by these files.

Once Docker is available, these are **operator
commands, not commands already run**:

```sh
docker build --platform linux/amd64 -t gstrag-backend:railway .
docker image inspect gstrag-backend:railway --format '{{.Size}}'
# Use an already privately provisioned named volume and private env file.
docker run --rm --mount source=gstrag-private,target=/storage \
  --env-file /private/path/backend.env gstrag-backend:railway \
  python /app/deploy/start.py --check
docker run --name gstrag-backend-check --memory=1g -p 127.0.0.1:8000:8000 \
  --mount source=gstrag-private,target=/storage \
  --env-file /private/path/backend.env gstrag-backend:railway
```

Check `/health`, then run representative authorized flows and inspect
`docker stats`; a healthcheck alone is not a memory benchmark. Stop the test
container before any other process uses that volume. Arrange private,
application-consistent backups (SQLite backup API or stopped service), include
corpus/registries/PDFs, test restore and retain the JWT variable. Never copy only
a live `.sqlite3` file while ignoring WAL state.

By default, only public tokenizer configuration/tokenizer files are downloaded
at build time, using the pinned commit without Hub credentials. **No Docling
model weights are downloaded by default.** Private corpus PDFs remain separate.
For an explicitly selected parsing-capable image, build with
`--build-arg DOWNLOAD_DOCLING_ASSETS=true`; this additionally downloads pinned
Heron layout and TableFormer assets, can substantially enlarge the image, and
requires a new image-size/RAM check before enabling the upload worker or sync.
Assets live under `/opt/assets` in the image, not on the small data volume.
Runtime Hub access is offline. OCR/VLM/enrichment assets are not included; the
existing upload path uses `ocr=False`. Pin/model compatibility and a Linux PDF
conversion remain untested. NeMo's own integration startup/configuration must
also be verified in the offline image; no additional model-download success is
implied by installing the assurance extras.

## Local validation

```powershell
.venv/Scripts/python.exe -m unittest discover -s deploy -p test_runtime.py -v
.venv/Scripts/python.exe deploy/check_lock.py
```

The second check passes on the main task's corrected CPU lock.
Launcher checks use temporary synthetic metadata, do not start providers and do
not touch the local customer database. No Docker build was attempted after the
daemon check failed. No successful Linux/container boot is claimed.

Preparation results: **10 launcher/preflight tests passed**, including real
corpus path/checksum validation against synthetic files, read-only preflight,
modified-PDF rejection before database creation, secret-safe error output, and
single-worker/assigned-port execution. Python syntax and both JSON files parsed
successfully; scoped whitespace validation passed. The CPU lock check passes on
the corrected 194-package CPU lock. This is not an API/container boot test.

References: [Railway config](https://docs.railway.com/config-as-code/reference),
[volume lifecycle and permissions](https://docs.railway.com/volumes),
[trial resources](https://docs.railway.com/pricing/plans),
[uv Docker/locked installs](https://docs.astral.sh/uv/guides/integration/docker/),
[Docling offline assets](https://docling-project.github.io/docling/usage/advanced_options/).
