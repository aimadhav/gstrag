# Synchronous model resilience integration contract

`gst_rag.model_resilience` provides standalone, standard-library-only primitives.
This slice does not wire clients, send model requests, retry, select a fallback,
or change access, evidence, privacy, safety, or review policy.

## Circuit breaker

Create a long-lived `CircuitBreaker(failure_threshold=3, recovery_timeout=30.0)`
per provider failure domain, shared across request threads. `run(call)` invokes a
zero-argument synchronous callable once and returns its result unchanged.
Counted exceptions propagate unchanged. Successful calls reset consecutive
failures; excluded exceptions neither increment nor reset them. Concurrent
completions are ordered by the state lock, rather than invocation start time.

After the threshold, calls raise `CircuitOpen` without invoking the callable.
After cooldown, the first caller becomes the sole half-open probe; other callers
are rejected until it completes. Probe success closes the circuit. Any probe
exception (including an excluded exception or cancellation) reopens it with a
fresh cooldown because recovery was not established. Older in-flight successes
and failures cannot change a newer circuit epoch; their own results still reach
their callers. No automatic cancellation of in-flight calls occurs.

The optional `is_failure(exception)` predicate defaults to counting every
`Exception`. Integration must supply a fast, pure classifier for provider
availability errors when wrapping existing `GenerationError` clients. Preserve
the existing fixed error-code policy; safety refusals, authorization failures,
evidence/validation errors and local queue timeouts must not become permission
to retry or switch providers. `BaseException`-only cancellations do not count.
A classifier bug propagates its own exception, while releasing probe ownership;
the classifier must not throw in normal operation.

`state` is a thread-safe observational snapshot (`closed`, `open`, `half_open`).
An elapsed cooldown leaves the snapshot open until an actual caller probes.
Positive integer thresholds and finite nonnegative cooldowns are required. A
zero cooldown still permits only one probe at a time.

## Provider concurrency and deadlines

Create one long-lived `ProviderConcurrency(max_concurrency=N)` for each provider
capacity pool. Both `run(call, deadline=...)` and `with slot(deadline=...):` hold a
bounded semaphore until synchronous work exits, including exceptional exits and
cancellation. Sharing a gate across draft and verification operations is needed
if they use the same capacity pool. These are process-local limits; multiple
workers each have their own capacity and breaker state.

Deadlines are finite absolute `time.monotonic()` values, never wall-clock times
or durations. Compute the request deadline once and reuse the remaining budget
across queue admission and subsequent operations. An expired deadline raises
`ConcurrencyTimeout` without invoking the callable. A slot acquired at/after the
deadline is released and rejected. Waits recompute the remaining budget and cap
individual semaphore waits at `threading.TIMEOUT_MAX`.

The deadline bounds **admission**, not synchronous execution. A running callable
cannot be interrupted by this primitive and holds its slot until it returns.
Client integration must also set transport timeouts from the remaining budget;
HTTP connect/read timeouts alone may not enforce a total wall-clock deadline.
Do not spawn detached work or release a slot while its provider call still runs.
The semaphore bounds active calls, not the number of waiting request threads;
server admission limits remain the caller's responsibility. No FIFO guarantee
is made. Injected clocks must be monotonic, finite and shared with deadline
creation; fake clocks do not advance the operating system's semaphore timer.

## Composition for the main integrator

```python
import time
from gst_rag.model_resilience import CircuitBreaker, ProviderConcurrency

# Instantiate at the provider/service lifetime, not inside each request.
breaker = CircuitBreaker(
    failure_threshold=3,
    recovery_timeout=30.0,
    is_failure=is_existing_availability_error,
)
gate = ProviderConcurrency(max_concurrency=4)

# Inside the already-authorized request flow, with a precomputed deadline:
def invoke():
    remaining = deadline - time.monotonic()
    # Existing client adapter enforces remaining transport budget and preserves
    # the current privacy, safety and response-validation behavior.
    return existing_client_call_with_timeout(remaining)

result = gate.run(lambda: breaker.run(invoke), deadline=deadline)
```

The example uses application-defined placeholders. Taking a slot before breaker
admission prevents queue expiry from counting as a provider failure and prevents
a half-open probe from being reserved while waiting for capacity. The breaker
is checked after queueing; an already-open circuit may therefore wait for a slot
before rejection. Avoid a separate state check as a correctness decision: it is
only a snapshot. Map `CircuitOpen` and `ConcurrencyTimeout` explicitly to the
existing controlled availability response at the integration boundary. These
exceptions grant no new fallback eligibility; retain the existing fallback and
Plus/Pro authorization rules. Validate the response and apply every existing
policy regardless of circuit state. Do not interpret successful transport as
successful evidence validation.

This slice intentionally leaves `generation.py` integration to the main worker.
No Plus/Pro behavior or live-provider behavior is exercised by these unit tests.

## Offline verification

From the checkout root in PowerShell:

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_model_resilience.py -v
```

Tests use injected clocks for circuit cooldown and deadline boundaries, synthetic
callables for error propagation, and real threads with bounded waits for probe
exclusion, stale completions, semaphore saturation and release. No pytest,
credentials, network calls, or provider SDKs are required.
