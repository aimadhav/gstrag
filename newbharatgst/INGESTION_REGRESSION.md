# Ingestion regression investigation

Investigated `tmp/rebuild-full-tests.log` against checkpoint `3608877b`
(`Preserve Bharat GST pre-rebuild implementation checkpoint`). No providers,
live source downloads, production data, commits, pushes, or deployments were used.
All HTTP exercised here is synthetic transport or FastAPI TestClient traffic.

## Findings

The recorded run has 581 tests, 7 failures, and 63 errors. These are not 70
independent defects:

| Group | Recorded result | Root cause / attribution |
| --- | --- | --- |
| Notification publication | 39 errors | Fixture download fails before a version is inserted; `list_sources()[0]` then raises `IndexError`. Pre-existing Windows path bug. |
| Uploads | 22 errors | Inherits the publication fixture and fails in its parent setup, before testing uploads. Same pre-existing path bug. |
| Notification sync | 4 failures, 2 errors | Atomic staging write fails; staged count stays zero and stage path stays null. Same pre-existing path bug. |
| Sync jobs | 1 failure | Synthetic importer staging fails and truthfully returns `completed_with_errors`. Same path bug. |
| Public notifications | 1 failure | Rebuild snapshot check compared the entire stat result, including atime; reading can change atime and raise `registered_corpus_unavailable`. The main thread independently fixed this using inode, size, and mtime_ns. This investigation did not edit `service.py`. |
| Generation | 1 failure | Transport timeout expectation `(5, 120)` versus rebuild behavior `(5, 60.0)`. Outside the authorized ingestion source scope; left to the main thread. |

### Why valid staging fixtures fail

Windows sandbox `TemporaryDirectory` roots are long. `atomic_write` appends
`.<32-character UUID>.tmp` to the destination filename. A reproduced PDF target
was 234 characters, while its temporary filename reached 271 characters.
Windows raised `FileNotFoundError` at `temporary.open("xb")` even though the
parent existed. See `tmp/ingestion-path-trace.log`.

For publication setup, `Registry.add_version` consequently reports
`download_failed:FileNotFoundError`; there is no version to list. The injected
publication parser is not the cause. For the shallower sync fixture, PDF storage
succeeds but the deeper staged JSON temporary file fails with
`parse_failed:FileNotFoundError`. This also explains the retry/recovery and
queue/importer failures without invoking real parsing or a provider.

The staging/publication/upload modules and original tests were unchanged from
the checkpoint when inspected. An exported checkpoint under
`tmp/ingestion-baseline` reproduces the selected staging failure plus publication
and inherited upload errors using the default sandbox temp root. The exact same
three checkpoint tests pass with TEMP and TMP set to the checkout's shorter
`tmp` directory. This establishes a pre-existing source bug exposed by this
test environment, rather than a rebuild change to staging policy.

## Changes

Source changes are confined to `src/gst_rag/notification_sync.py` and
`src/gst_rag/uploads.py`.
`atomic_write` now uses Windows extended absolute paths, including UNC handling,
for its existing mkdir/write/fsync/replace/cleanup operations. The atomic-write
algorithm and source review/access policy are unchanged. Other platforms retain
their original path handling.

Added a long-path create/replace/cleanup regression to
`tests/test_notification_sync.py`. No fixture content or review requirements were
weakened. Publication source did not need changes.

### Upload startup race exposed after fixing fixture setup

The first full focused run after the path fix (`tmp/ingestion-regression-fixed.log`)
had two errors. One was cleanup in the initial version of the new long-path test:
the test created overlong directory names and ordinary TemporaryDirectory cleanup
could not remove them. The current test uses a long filename and explicit
extended-path cleanup; the corrected selected test passes.

The other was `test_declared_size_and_media_type_are_enforced`: reservation returned
409 and the test's subsequent `["id"]` lookup failed. UploadWorker signaled ready
before recovery acquired the shared mutation lock; its idle `process_one` also
acquired that lock with no work. This was a real pre-existing startup contention
race, previously masked by parent fixture failures. The unchanged test passed on
an isolated retry (`tmp/ingestion-upload-rerun.log`), confirming the intermittent
behavior.

Uploads now signals ready after recovery and checks for pending work before taking
the shared mutation lock. Queued work is still rechecked and claimed under that
lock. New tests deterministically hold startup recovery and verify readiness stays
false, and hold the shared lock while confirming an idle poll needs no mutation
lock. This preserves importer/publication mutual exclusion for actual mutations.
Both new worker tests fail against the exported checkpoint (one premature-ready
assertion failure, one `sync_already_running` error), confirming baseline source
bugs independently of the rebuild. Evidence: `tmp/ingestion-baseline-worker-races.log`.

## Local publication modes

The rebuild already adds `local` and `hybrid_local` to the shared RETRIEVERS set,
and `hybrid_local` to HYBRID_MODES. Publication uses those shared sets, so it
accepts both modes, builds the hybrid plan-specific lexical checks, verifies
embeddings, and does not construct a Pinecone store. Activation requires the
same verified mode.

Two synthetic unittest checks now live in `tests/test_notification_publication.py`:
prepare, index with a fake encoder that persists the expected passage cache,
activate, then connect the real LocalVectorStore. Plus receives only ICAI and
notifications; Pro also receives firm content. No additional publication source
support was needed for this flow.

The initial temporary smoke checks also passed; the permanent tests are
`PublicationTests.test_cached_local_publication_preserves_plan_access` and
`PublicationTests.test_cached_hybrid_local_publication_preserves_plan_access`.

Limitation: publication records checksum-protected `embeddings.json`; local
retrieval reads the separate Jina passage cache. Activation does not independently
reconnect LocalVectorStore, so later cache corruption/removal is detected by
retrieval initialization rather than publication activation. Real provider
embedding generation and live deployment were not verified.

## Verification

All commands use `.venv/Scripts/python.exe`, offline Hugging Face mode, and
synthetic inputs. Main-thread changes, including the snapshot fix, were present
during the passing rebuild checks.

| Run | Result | Evidence |
| --- | --- | --- |
| Rebuild before ingestion fix, default temp | 156 tests: 5 failures, 63 errors | `tmp/ingestion-regression-before.log` |
| Rebuild before ingestion fix, short workspace TEMP/TMP | 156 tests pass | `tmp/ingestion-regression-short-temp.log` |
| Checkpoint, default temp, selected sync/publication/upload | 3 tests: 1 failure, 2 errors | `tmp/ingestion-baseline-default-temp.log` |
| Checkpoint, short workspace TEMP/TMP, same selection | 3 tests pass | `tmp/ingestion-baseline-short-temp.log` |
| Fixed source, default temp, selected sync/publication/upload plus long-path regression | 4 tests pass | `tmp/ingestion-regression-selected.log` |
| Local and hybrid_local publication/cache/access smoke | 2 tests pass | `tmp/ingestion-regression-local.log` |
| Path fix and corrected long-path test, default temp, full focused suite before worker race fix | 157 tests pass | `tmp/ingestion-regression-final.log` |
| Final targeted path/worker/API/permanent local publication regressions | 6 tests pass | `tmp/ingestion-regression-current-selected.log` |
| Permanent local publication tests with self-contained cache fixtures | 2 tests pass | `tmp/ingestion-regression-permanent-local.log` |
| New worker regressions against checkpoint | Expected 1 failure, 1 error | `tmp/ingestion-baseline-worker-races.log` |
| Final source, default sandbox temp, all five focused modules with retained regressions | 161 tests pass in 204.397s | `tmp/ingestion-regression-current.log` |

Implementation is frozen for the main thread's final full-suite run. The final
focused run exited 0 with no failures or errors. Source was not changed after
that run began; the permanent local tests' cache helper was made self-contained
and independently revalidated (2/2 pass). No remaining ingestion root bug was
observed in these checks. The separate main-thread snapshot fix remains intact.

Focused suite command (default sandbox temp root):

```powershell
$env:PYTHONPATH='src;tests'
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.venv/Scripts/python.exe -m unittest test_notification_sync test_notification_publication test_uploads test_sync_jobs test_public_notifications -q
```

This suite covers authenticated admin review/preparation/activation, upload
validation and source policy, private staging and retry/recovery, queue/importer
behavior, public notification projections, and Plus/Pro access checks. It does
not constitute a rerun of all 581 tests or a frontend/browser integration run.
