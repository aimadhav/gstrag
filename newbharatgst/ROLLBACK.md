# Recovery checkpoints

The pre-rebuild application is committed locally as `3608877b` on `rebuild/newbharatgst`. The earlier repository HEAD was `1a8c9e39`. The baseline includes the previously uncommitted implementation, tests and audit documentation. Private data, credentials, vectors, PDFs and generated outputs are excluded from Git.

For a clean rollback without deleting current work, run `git worktree add ../gstrag-baseline 3608877b`. Use separately configured storage or stop the current process before starting a rollback worker. Two queue owners must never share the same SQLite database. Do not use reset --hard to discard the rebuild.

Runtime switches retain the original retrieval backend. `GST_RETRIEVER=hybrid` selects Pinecone, while `GST_RETRIEVER=hybrid_local` selects exact local vectors. `GST_WORKER_CONCURRENCY=1` retains one worker and `GST_RETRIEVAL_PRELOAD=false` disables preload. Existing provider and release policy settings remain available. A database backup and separate storage root are required before a live rollback because source rollback does not undo persisted data changes.

The first GitHub push attempts failed with a connection error to github.com port 443. A later retry succeeded. The baseline, backend checkpoint and frontend checkpoint are now on `origin/rebuild/newbharatgst`. Main was not rewritten.

The next backend checkpoint is `e1ee7bda`. Local `.env` now selects `GST_RETRIEVER=hybrid_local`, `GST_WORKER_CONCURRENCY=2`, and `GST_RETRIEVAL_PRELOAD=true`. To restore the prior local runtime selection, set `GST_RETRIEVER=hybrid`, `GST_WORKER_CONCURRENCY=1`, and `GST_RETRIEVAL_PRELOAD=false`, then restart the backend. Credential fields were preserved. The source checkpoint and this runtime configuration rollback are separate actions.

Frontend event delivery and measured smoke results are checkpointed at `6f5b157f`. Use `git worktree add ../gstrag-frontend-checkpoint 6f5b157f` for a separate checkout without discarding later work.
