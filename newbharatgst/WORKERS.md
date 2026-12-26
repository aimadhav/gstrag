# Bounded query workers

`gst_rag.worker_pool.WorkerPool` composes the existing query `Worker` without
changing retrieval, review, release, or subscription policy. Integration in the
application is owned separately; adding this module alone does not enable it.

```python
pool = WorkerPool(
    store, service_factory, drafter_factory, guard_factory, telemetry_factory,
    concurrency=2, preload=False,
)
pool.start()
if not pool.wait_ready(timeout=60):
    pool.close()
    raise RuntimeError('query workers failed startup preparation')
# After the API has masked and enqueued a question:
pool.wake_event.set()
# During application shutdown:
pool.close()
```

Each zero-argument factory must return a fresh instance for its slot. A drafter
or guard factory may return `None` to disable that component. A telemetry factory
may return `None` to use Worker's disabled telemetry. Never return a shared
provider, guard runtime, retrieval service, or telemetry instance from these
factories. Immutable retrieval snapshots may be shared by the retrieval layer.

The pool creates exactly `concurrency` background threads on the first `start`;
repeated calls do nothing. It creates no per-query threads. Each slot exclusively
owns its dependencies and processes one query at a time. Manual `run_once()` also
reserves one of those same slots, so it cannot exceed pool capacity. It creates
no thread and returns `False` when saturated, closed, or no job was claimed.

Recovery runs once, before background threads launch or before the first manual
`run_once`, whichever comes first. Child `Worker.start()` is never called.
Dependencies are created lazily on the first use of each slot. Enabled guards
warm up with shadow/primary network checks disabled before the slot claims work.
With `preload=True`, each slot also attempts to initialize its retrieval service
before claiming work. Startup is asynchronous; `start()` is not a readiness
barrier. `wait_ready(timeout=60)` waits for every slot's preparation attempt and
returns a boolean. It returns `False` on timeout, close, factory failure, failed
guard warmup (including an unavailable/blocked result), or failed preload. With
`preload=False`, it does not certify retrieval initialization. A failed warmup
keeps the existing per-request fail-closed guard checks; a failed preload leaves
initialization to the normal Worker review/error path, but readiness stays false
even if a later lazy initialization succeeds.

The application lifespan should call `start()`, then
`await asyncio.to_thread(pool.wait_ready)` before yielding to accept requests,
and treat `False` as startup failure. Close the pool on that failure. Health
handlers can call `pool.wait_ready(timeout=0)` for a nonblocking startup-readiness
snapshot. This is not an ongoing remote-provider health probe. A readiness waiter
is awakened by shutdown and returns `False`. API lifecycle and health wiring are
owned by the main integration change.

API submission can use `pool.guard.mask_input(text)` with the existing intake
contract. This calls the stateless NeMo masking policy without borrowing a busy
guard or initializing providers. `pool.guard.status` summarizes initialized slot
guards (`not_loaded` before initialization, `mixed` when their statuses differ).
The facade is not a guard runtime and does not expose `check()`.

Closing is terminal and idempotent. Claims are serialized with the closing flag:
once shutdown begins, neither background nor manual calls can claim another job.
Already claimed jobs finish through the existing access and revision rechecks.
Shutdown waits for active work (including manual calls and initialization), then
closes owned resources exactly once. It does not close a provider while a job
is using it. Call `close()` from the lifecycle owner, outside a pool job; calling
it from a job raises `RuntimeError` to avoid a self-join deadlock. Concurrent
external closers wait for the same cleanup to complete. There is no forced
cancellation or shutdown deadline: provider calls need finite timeouts, since a
stuck call can delay shutdown. Queue admission limits remain the API's concern.

## Process boundary

This is a **one-process architecture**. Run one application/queue owner per
SQLite store, with one pool in that process. SQLite serializes concurrent slot
claims. There are **no multi-replica claim leases yet**, no owner heartbeat, and
no distributed stale-job recovery. Starting a second pool/process against the
same database can recover another owner's live processing rows and duplicate
provider work. Do not use multiple Uvicorn workers or overlapping application
instances against this queue. Multi-replica deployment requires durable claim
leases and explicit ownership/recovery semantics first.

## Offline verification

From the repository root, using the existing environment:

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p test_worker_pool.py -v
```

Tests use synthetic dependencies and temporary SQLite stores. They cover bounded
parallel acquisition, unique claims, isolated dependencies, recovery, warmup and
preload ordering, initialization/shutdown races, draining without backlog claims,
partial factory failure, readiness success/failure/timeout/shutdown, and plan
changes during retrieval. A test-only adapter
exercises the pool through the existing API submit/read/admin review entry points,
including Plus/Pro evidence, intake masking, draft privacy, owner isolation, and
Pro downgrade. These checks do not verify live provider performance or production
deployment behavior.
