# Local exact vector retrieval

`LocalVectorStore(snapshot, root)` implements the `PineconeStore` search contract
using existing Jina passage cache entries and exact NumPy cosine similarity.
This slice exposes an adapter; runtime settings and service routing are unchanged.

```python
import json
from pathlib import Path
from gst_rag.local_vectors import LocalVectorStore
from gst_rag.vector_store import Snapshot

root = Path(r"C:\Users\madha\Documents\ChatGPT\gstrag")
snapshot = Snapshot(json.loads((root / "data/app/corpus.json").read_text(encoding="utf-8")))
store = LocalVectorStore(snapshot, root)
info = store.connect()
# query_vector is a separately supplied 1024-dimensional retrieval.query embedding.
matches = store.search(query_vector, plan="plus", top_k=10)
```

`connect()` needs neither an API key nor network access, never calls an encoder,
and never creates or writes cache files. It returns readiness, corpus identity,
dimension, cosine metric, and namespace counts. Search before successful connect
raises `ValueError`.

Cache selection follows `app_jina`: use `data/app/cache/jina_cache.json` when it
exists, otherwise `data/processed/notification_experiment_v01/jina_cache.json`.
Only missing keys are read from `data/app/cache/jina_cache.sqlite3`, opened with
`mode=ro`, from the existing `embeddings(key, vector)` table. JSON wins duplicate
keys. A present app seed shadows the legacy seed. Cache keys are the historical
SHA-256 of `json.dumps([Jina.model, "retrieval.passage", redact_sensitive(text)],
ensure_ascii=False)`, including its default spaces. Query-task and other-model
entries cannot fill document-vector misses.

All active snapshot passages must exist, including firm passages even for Plus.
Missing entries, unreadable required caches, wrong dimensions, nonfinite values,
and zero vectors fail closed before any matrix becomes searchable. An empty
snapshot is valid and returns no matches. A failed connect can be retried after
the local cache is repaired. Cache preparation remains a separate existing
workflow; this adapter does not fetch missing embeddings.

Document and supplied query vectors are normalized, then scored as float32 dot
products. Scaling during normalization handles extreme finite magnitudes.
Results are `(full_record, float_score)` pairs, matching Pinecone hydration and
cosine semantics within float32 rounding; remote scores need not be bit-identical.
`namespaces_for(plan)` controls every call: Plus searches ICAI and notifications;
Pro also searches firm books. Each namespace contributes at most `top_k`, then
the union sorts by descending score and ascending `chunk_id`. The same tie rule
applies at each namespace cutoff. `top_k` must be an integer from 1 through 100.
Records retain the Snapshot fields and metadata contract; returned records are
detached copies, so callers cannot mutate later results.

Hydration uses a copy plan prepared during connect. Each hit gets a new dictionary
and new nested lists/dictionaries, including empty containers. Only immutable
scalar values are reused. This avoids `deepcopy` dispatch for every scalar while
preserving isolation across calls and across records that originally shared a
mutable value. Tuple or other unusual fields retain a `deepcopy` fallback. No
record fields are omitted to reduce latency or downstream token budgets.

## Reload and concurrency

Construction captures a deep copy of the supplied Snapshot, including its corpus
identity and record metadata. Successful connect publishes bytes-backed immutable
matrices; repeated connects do not reread cache files. The `snapshot` property
also returns a detached copy. Cache or corpus edits do not affect that instance.
To reload after publication, construct a new Snapshot from the new corpus, create
and connect a new store, and only then replace the serving reference between
requests. Failed replacement construction leaves the old instance usable. Do not
mutate an active instance or connect concurrently with its initial startup;
connected instances support concurrent read-only searches without cache locks.

## Memory and cost

For N passages of dimension 1024, retained matrices require `N * 1024 * 4` bytes
(4096 bytes per passage, about 39.1 MiB for 10,000 passages), split across disjoint
namespaces. The adapter also retains one copied snapshot and per-namespace record
references. There is no retained second all-corpus matrix. Startup memory is higher:
JSON parsing materializes the selected seed, cached Python vectors remain until
connect completes, and bytes-backed matrix construction briefly copies each
namespace matrix. Allow headroom above raw matrix size. A reload temporarily keeps
both stores alive; release the old store after its in-flight requests complete.
Copy plans add small Python objects for mutable containers and their child paths;
they reference the existing private snapshot rather than duplicating its text.

Search costs O(N_allowed * 1024) for scoring, O(sum(n_ns log n_ns)) for stable
namespace sorting, plus score/order arrays and copies of returned records. It
performs exact exhaustive retrieval, with no approximate index or disk reads
after connect. It does not retain query vectors or query results.

## Offline validation

From the checkout root, using the existing virtual environment:

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p test_local_vectors.py -v
```

Tests cover cosine parity against a simulated Pinecone adapter response, per-
namespace limits and cutoff ties, Plus/Pro/downgrade behavior, JSON/SQLite cache
selection, legacy keys and redaction, malformed and incomplete caches, dimension
and finite validation, snapshot/result isolation, and reload behavior. No live
Pinecone comparison or service/UI integration is implied by these offline tests.

## Measured hydration optimization

Run the paired benchmark against the actual corpus and the existing 20 saved
query vectors (no providers, keys, cache writes, or report files required):

```powershell
.venv/Scripts/python.exe tests/test_local_vectors.py --benchmark
```

It requires `tmp/vector_benchmark_queries.npz` containing `vectors` with at least
20 rows of dimension 1024. It first checks equality of complete records and exact
scores between the original deepcopy search and the optimized adapter for both
plans, warming the paths. It then alternates method order over three repetitions
of 20 vectors, using top-40 per namespace and the same connected store. Timing
covers the search call, including normalization, scoring, sorting and hydration;
result disposal occurs outside the timer. Percentiles use 60 calls per method/plan.

Measured in this checkout with 637 ICAI, 1880 firm, and 290 notification passages:

| Plan | Original p50 / p95 | Optimized p50 / p95 |
| --- | --- | --- |
| Plus | 20.234 / 40.885 ms | 6.291 / 10.033 ms |
| Pro | 41.019 / 59.635 ms | 13.051 / 23.901 ms |

Snapshot read, construction and complete validated connect took 9.740 seconds in
that run. An earlier unpaired baseline under different machine load took 20.220
seconds to load and measured Plus 34.908 / 58.505 ms and Pro 40.728 / 63.785 ms.
Use the paired comparison to assess the optimization; startup differences across
runs are not evidence of a load-time improvement. Tests were not run concurrently
with the paired timing loop. Other shared-machine activity was uncontrolled.

A separate baseline cProfile run of 20 Pro calls attributed about 91% of cumulative
search time to deepcopy. Profiled absolute timings include instrumentation
overhead and are not mixed into the table. The optimized median improvement is
about 3.2x for Plus and 3.1x for Pro. Remaining costs include exact scoring and
copying all mutable result containers. This is an adapter benchmark, not a UI,
generation, reranking, or network latency measurement.
