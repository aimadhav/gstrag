# Frontend routing for Vercel Services

Deployment is configured by the repository's **root** `vercel.json`, maintained with the FastAPI entrypoint. There is no separate `frontend/vercel.json`, external-backend proxy deployment, or static-only deployment script. Do not deploy until the user has reviewed and confirmed the final service names, public paths and bindings in the root configuration.

The expected frontend service is named `frontend`, uses `root: "frontend"`, `framework: "vite"`, `buildCommand: "npm run build:vercel"`, and `outputDirectory: "dist"`. The expected backend service is `app`, rooted at the repository root with framework `fastapi`. These names remain subject to the requested confirmation.

Place the SPA fallback inside that frontend service's `rewrites`: `[{ "source": "/(.*)", "destination": "/index.html" }]`. The root catch-all only selects the frontend service; its internal fallback handles reloads of paths such as `/app/`. API requests are selected into the backend first and must never use that frontend fallback.

`npm run build:vercel` uses Vite mode `vercel`. It builds root-relative `/assets/...` URLs and the browser API client uses `/api` for all requests, including login, health, research, administration and authenticated PDF fetching. The root public rewrite for `/api/:path*` must target `app` before the catch-all targets `frontend`.

Vercel [preserves the original request path when routing to a service](https://vercel.com/docs/services/routing): `/api/health` reaches the backend as `/api/health`. The backend entrypoint therefore needs the `/api` mount; `destination.path` alone does not strip the public prefix for application code. API 404/401 responses must remain backend responses rather than falling through to frontend HTML.

Outside Vercel mode, the Vite development proxy strips `/api` before forwarding to the local API at `GST_API_TARGET` (default `http://127.0.0.1:8000`). In Vercel mode, this proxy is disabled: Services ingress routes `/api` directly to the backend with the original prefix, without contacting the ordinary local API on port 8000. The normal `npm run build` keeps the existing FastAPI self-hosted behavior: assets under `/app/` and API requests at root paths such as `/health`. Build modes should not be mixed: use the Vercel build for the Vercel service and the normal build for local FastAPI static hosting. For a local hosted-style preview, use `npm run preview -- --mode vercel`; this preview serves static files only and does not create a backend proxy.

The frontend service's `devCommand` is `npm run dev:vercel`. In this mode, the Vite server honors Vercel's injected `PORT`; without one, it uses 5174 to avoid the normal development server on 5173. In ordinary development mode, the existing fixed port 5173 is preserved.

No internal service binding is needed for this frontend. The caller is the user's browser making a public same-origin `/api` request, rather than server code in the frontend service. Vite emits static files and cannot consume a server-runtime binding URL. Do not inline a generated binding URL into a `VITE_*` variable. If server-side service calls are added later, declare the [binding](https://vercel.com/docs/services/bindings) on that calling service and read its generated environment variable only at runtime.

The main deployment work owns upload exclusions, backend configuration, private credentials, SQLite/corpus durability and worker lifecycle. This frontend change does not provision or verify persistent storage. Vercel supports Python, containers and Daemons; the existing filesystem data and worker architecture still need an explicit persistence plan before the full application can be described as hosted and functional.

When the backend responds with HTTP 503 and `hosting_storage_unconfigured`, the frontend explains that the hosted workspace is awaiting persistent storage and that sign-in/live research require completion of hosting setup. This is an unavailable live backend, not a successful retrieval demo. Choosing and migrating storage remains subject to the user's decision.

## Validation

```powershell
cd frontend
npm test -- tests/api.test.ts tests/deployment.test.ts tests/hosting.test.tsx
npm run build:vercel
# Separate verification of existing self-hosting behavior:
npm run build -- --outDir=../output/selfhost-build-check
```

Check `dist/index.html` for `/assets/` paths after the Vercel build, and the self-hosting output for `/app/assets/`. After an authorized real deployment, verify `/api/health` returns real backend JSON, `/api/me` returns 401 when signed out, real login/research works, and backend state survives a restart. A functioning sample preview alone is not evidence that live retrieval works.

The focused API suite was verified using an isolated Node 24.22.2 runtime. Node 22.11 on PATH cannot initialize the current jsdom/undici test dependencies; use a current supported Node LTS for tests. Both build modes completed and their HTML asset paths were checked locally.
