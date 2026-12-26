# Glossary, code map and commands

| Term | Short meaning | Where to look |
|---|---|---|
| Provenance | Document, source item and PDF-page origin | `src/gst_rag/ingestion.py`, `chunking.py`, `structure.py` |
| Embedding | A numeric representation for similarity search | `benchmark.py`, `vector_store.py` |
| BM25 | Keyword ranking based on matching terms, rarity and length | `benchmark.py`, `service.py` |
| RRF | Fusion by inverse rank contribution across lists | `hybrid.py`, `tests/test_hybrid.py` |
| Rerank | Compare a question and each candidate again to improve ordering | `rerank.py`, `service.py` |
| Context budget | Maximum selected evidence size under the configured tokenizer | `token_budget.py`, `service.py` |
| Applicability | Whether a dated reviewed clause relates to the question facts | `notifications.py`, `notification_publication.py` |
| Grounding | Evidence support for generated claims | `generation.py`, `quality.py` |
| Public projection | The API fields a customer may receive | `api.py`, `models.py` |
| Idempotency | Retried operation with the same key reuses the intended result | `sync_jobs.py`, `scripts/trigger_notification_sync.py` |
| Revision | Version of a row used to reject stale writes | `store.py` |
| Drift | Changes in quality over time, measured on comparable inputs | `evaluation.py` supplies metrics. A longitudinal monitor is future work |
| Namespace | Partition of vectors queried by the backend | `vector_store.py`, `service.py` |

The individual Python filenames in the table are in `src/gst_rag/` unless prefixed elsewhere.

From the source repository, examples using its existing local environment:

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p test_hybrid.py -v
.venv/Scripts/python.exe -m unittest discover -s tests -p test_privacy.py -v
.venv/Scripts/python.exe -m unittest discover -s tests -p test_hosted_gateway.py -v
.venv/Scripts/python.exe scripts/verify_structure_repair.py --require-retrieval
```

The structure verification script expects existing local experiment artifacts. Check the root README before starting services or rerunning data/provider workflows. In `frontend/`, use `npm test` and `npm run build:vercel` with installed dependencies and a suitable Node version. Offline tests and type checks are the fastest reproducible interview evidence. Live tests depend on keys, data and consent for the specific providers.
