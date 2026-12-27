# Backend cleanup and source size

## Removed code

- Removed the unreferenced `privacy.require_sanitized` helper. Actual `redact_sensitive` and recursive `sanitize_payload` controls remain in use.
- Removed unused `sqlite3` import from uploads.
- Removed unused local NumPy import from the offline run_benchmark function.

No maintained API route, provider baseline, ingestion flow, admin feature, CLI command or evaluation entry point was removed. Framework callbacks such as FastAPI handlers, Docling serializer hooks, HTMLParser handlers and RAGAS async adapters remain active even without direct Python call references. The unrelated dirty evaluation script and local outputs were preserved.

## Counts after cleanup

| Boundary | Python files | Physical lines | Code lines | Source bytes |
|---|---:|---:|---:|---:|
| serving admin dependency modules | 34 | 7111 | 6042 | 380970 |
| full backend package | 41 | 7472 | 6345 | 400144 |
| operator and evaluation modules | 7 | 361 | 303 | 19174 |
| optional hosting entrypoints | 2 | 219 | 166 | 8800 |

Physical lines include blanks/comments/docstrings. Code lines exclude blank, comment-only and docstring-only tokens. Executable prompt/schema string literals count as code. Static module reachability includes conditional/lazy imports and whole shared modules, not dynamic per-request executed-line coverage. Tests/docs/scripts/frontend/data/dependencies excluded.

The serving/admin dependency files are a subset of the full backend package. Do not add those rows together. The full package adds operator/evaluation modules. Optional hosting entrypoints are outside the package. NeMo rail configuration/Colang files are additional non-Python source. Installed environments, models, documents and vectors are excluded from the source-size figures. Byte counts reflect local line endings.

## Per-file package inventory

| File | Physical lines | Code lines | Bytes |
|---|---:|---:|---:|
| src/gst_rag/__init__.py | 1 | 0 | 52 |
| src/gst_rag/api.py | 438 | 365 | 23994 |
| src/gst_rag/auth.py | 151 | 137 | 8958 |
| src/gst_rag/benchmark.py | 288 | 246 | 15828 |
| src/gst_rag/chunking.py | 303 | 249 | 17106 |
| src/gst_rag/cli.py | 50 | 44 | 2986 |
| src/gst_rag/conversation.py | 81 | 68 | 5414 |
| src/gst_rag/deadlines.py | 25 | 19 | 666 |
| src/gst_rag/evaluation.py | 112 | 92 | 5360 |
| src/gst_rag/evidence_focus.py | 191 | 175 | 10793 |
| src/gst_rag/experiment_history.py | 11 | 6 | 533 |
| src/gst_rag/generation.py | 581 | 488 | 34092 |
| src/gst_rag/guardrails.py | 296 | 265 | 14350 |
| src/gst_rag/hybrid.py | 56 | 42 | 2593 |
| src/gst_rag/ingestion.py | 90 | 75 | 4574 |
| src/gst_rag/judge.py | 100 | 90 | 6111 |
| src/gst_rag/local_demo.py | 51 | 42 | 2435 |
| src/gst_rag/local_vectors.py | 169 | 127 | 7691 |
| src/gst_rag/manage.py | 36 | 29 | 1697 |
| src/gst_rag/model_resilience.py | 138 | 99 | 5137 |
| src/gst_rag/models.py | 198 | 148 | 6442 |
| src/gst_rag/notification_feed.py | 320 | 276 | 15184 |
| src/gst_rag/notification_identity.py | 55 | 47 | 2525 |
| src/gst_rag/notification_publication.py | 562 | 507 | 34866 |
| src/gst_rag/notification_sync.py | 333 | 280 | 17561 |
| src/gst_rag/notifications.py | 310 | 246 | 19675 |
| src/gst_rag/privacy.py | 43 | 30 | 2036 |
| src/gst_rag/process_owner.py | 41 | 36 | 1300 |
| src/gst_rag/public_notifications.py | 31 | 27 | 1398 |
| src/gst_rag/quality.py | 133 | 118 | 7727 |
| src/gst_rag/request_timing.py | 73 | 62 | 2459 |
| src/gst_rag/rerank.py | 74 | 67 | 3624 |
| src/gst_rag/service.py | 416 | 380 | 25755 |
| src/gst_rag/store.py | 366 | 333 | 23302 |
| src/gst_rag/structure.py | 110 | 85 | 5821 |
| src/gst_rag/sync_jobs.py | 179 | 151 | 7715 |
| src/gst_rag/telemetry.py | 181 | 161 | 7429 |
| src/gst_rag/token_budget.py | 24 | 17 | 1000 |
| src/gst_rag/uploads.py | 309 | 268 | 19104 |
| src/gst_rag/vector_store.py | 309 | 258 | 16308 |
| src/gst_rag/worker_pool.py | 237 | 190 | 8543 |

Reproduce using `python newbharatgst/backend_inventory.py`. Machine-readable inventory is written to `tmp/backend_inventory.json`.
