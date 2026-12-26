# Rebuild execution log

## Stage 1

Read the supplied senior review. Created a four-stage plan and local rollback checkpoint `3608877b`. Launched five real parallel agents with separate file ownership for local vectors, provider resilience, worker concurrency, frontend SSE and review acceptance. GitHub branch push initially failed on connection to github.com port 443.

## Stage 2

Integrating optional exact local search and a bounded worker pool. Queue admission is bounded atomically inside the enqueue transaction, globally and per user. Existing finish-time entitlement validation is retained. Corpus snapshot freshness uses filesystem identity/version metadata instead of hashing the full corpus every query. Corpus load checks that its file did not change during read. This requires controlled atomic corpus publication.

## Stage 3

Integrating authenticated fetch SSE with heartbeat and token/user revalidation. Events contain only public query serialization. Added transport-failure circuit breaking to primary routing, preserving provider safety rejection behavior. Provider deadlines and finer profiling still require verification before claiming a full latency target.

## Verification so far

Used the actual unittest suite after discovering that pytest is absent. Existing API 39, generation 50, vector store 31 and IndieRouter 3 tests passed at their respective intermediate checkpoints. Final integration test results supersede these intermediate results. Tests use temporary synthetic data and do not establish legal accuracy or live-provider latency.

## Stage 4 integration and release checks

The pre-rebuild checkpoint `3608877b`, backend checkpoint `e1ee7bda` and frontend checkpoint `6f5b157f` were pushed to `origin/rebuild/newbharatgst` after initial network failures. Main remains unchanged. All 120 frontend tests and TypeScript plus both Vite build modes pass. Existing API 39 tests, generation 50 tests, local/cache adapter 51 tests, worker 18 tests, model resilience 22 tests, assurance 18 tests and new integration 7 tests have passing focused runs.

The broad initial backend run exposed a pre-existing Windows long-path atomic-write defect and an upload-worker startup/idle-lock race. A sixth agent traced these against the rollback baseline. Fixes preserve source review policy. The final focused ingestion/publication/upload/sync/catalogue suite passed 157 tests. New local publication-mode smoke tests are being retained in the permanent suite. Whole-repository final discovery is running against the integrated tree.

Real-corpus local service initialization and a two-plan live API smoke were run. Plus produced an approved answer with no review reasons but an 18.641-second worker duration. Pro retrieved permitted firm evidence and correctly stopped at its existing export opt-in. The five-second verified-answer target remains unmet. See MEASUREMENTS.md for boundaries and exact limitations.

Local runtime configuration now enables hybrid_local retrieval, two workers and preload. Credentials and firm-export flags were preserved. Production deployment was not performed. One OS process owns each SQLite queue; the rebuild adds a file lock to prevent accidental competing owners. Horizontal replica scaling requires a separate durable ownership/queue design.

Final focused ingestion checks passed 161 tests, plus six targeted race/path checks and the two permanent local-mode publication checks. The existing startup script now allows a configurable 120-second readiness wait for cold preload. Its PowerShell syntax check passed. Outstanding queue limits are configurable through GST_MAX_PENDING_QUERIES and GST_MAX_PENDING_PER_USER, validated at settings construction. Their seven-test integration recheck passed.

## Final regression outcome

Full backend discovery completed successfully with **613 tests passed** in **276.688 seconds** using `.venv/Scripts/python.exe -m unittest discover -s tests -q`. The separate post-settings-change integration run passed seven tests. Full frontend suite passed **120 tests across eight files**, with TypeScript and production/Vercel builds passing. PowerShell startup syntax and documentation-relative-link checks passed.

Implementation and regression validation for the four planned stages are checkpointed. Performance acceptance is still open because the live Plus worker took 18.641 seconds. Pro generation requires a permitted export configuration. Multi-replica queue ownership, true hard cancellation, hosted SSE buffering/paint measurements and broader answer-quality evaluation remain explicitly deferred gates. The project is not claimed to meet those acceptance criteria.
