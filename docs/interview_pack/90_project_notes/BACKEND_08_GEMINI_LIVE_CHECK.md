# Gemini integration: schema repair and live verification

Subsequent work: [the prompt/context experiment](BACKEND_10_PROMPT_CONTEXT_EVAL.md) fixes the observed definition truncation and measures six cases three times. Final result 16/18, with two real-book outputs still blocked. This guide preserves the earlier schema repair and model-availability findings.

**Later repeat, 10:59 UTC:** Gemini 3.5 returned HTTP 200, but its table-derived quote failed `generated_quote_not_in_evidence`; the new smoke failed overall. The exact [stage-by-stage trace](BACKEND_09_PIPELINE_TRACE.md) records the payload, output and context-packing problem. The passing workflow below is one earlier observation, not repeatable-quality proof.

## Latest implementation — 27 October 2026

**The corrected adapter passed the real Pinecone-to-Gemini private-draft workflow with Gemini 3.5: 10/10 checks.** Gemini 3.7 accepted the corrected structured probe, but the real-evidence call timed out. The application therefore keeps the live-verified `gemini-3.5-flash-lite` default; explicit `GEMINI_MODEL=gemini-3.7-flash` remains supported, without automatic fallback. The real `.env` and key were not edited. The earlier HTTP 400 findings below are preserved as historical evidence.

### Beginner explanation and before/after

The user's “Say API WORKING” request asks for a sentence. Our application also sends a form describing a structured answer with claims, supporting quotations, limitations and review flags. A working sentence request proves basic generation access; it does not test that extra form or the retrieval workflow.

| Area | Before | After |
| --- | --- | --- |
| Model selection | `gemini-3.5-flash-lite` default | Same default after live verification; explicit 3.7 override tested separately |
| Schema sent to Google | Full Pydantic schema, including nested `maxItems` | A separate copy without `maxItems`, reducing decoding complexity |
| Local validation | Strict claim/evidence limits and exact-quote checks | The same strict limits and checks; oversized responses still fail |
| Gemini 3 thinking | Model default | `LOW`, to reduce latency for evidence summarisation |
| Read timeout | 45 seconds | 120 seconds for the asynchronous draft worker; no automatic retries |
| Text plus `thoughtSignature` | Text already parsed, signature ignored | Regression coverage confirms the opaque signature is not treated as answer content |
| Publication | Explicit admin approval | Still explicit admin approval |

For example, the original form permits five claims per section and six quotations per claim. Google's schema compiler rejected that combination in controlled probes. `gemini_response_schema()` now omits those upper bounds only from the request. If Gemini returns six claims or seven quotations for one claim, `validate_answer()` still rejects it using the original model. The application never treats JSON formatting as proof of legal accuracy.

Code changes: `src/gst_rag/generation.py` (wire schema, prompt limits, thinking and timeout); `tests/test_generation.py` (schema separation, oversized output, signature, thinking and explicit 3.7 override regressions). `auth.py` and `.env.example` retain the original model default after the comparison. The live-smoke script follows that default; the diagnostic script retains the original schema to reproduce the earlier failure. API keys were never part of the correction.

### Availability checks during the repair

Three corrected Gemini 3.7 structured probes timed out: approximately 45.3 seconds, 46.1 seconds with low thinking, and 120.5 seconds with the longer read window. Reports: `live_smoke_20261027T102435805469Z.json`, `live_smoke_20261027T104035769365Z.json` and `live_smoke_20261027T104348973714Z.json` under ignored `data/app/generation/`.

The exact plain-text request also timed out in Python (20 seconds) and PowerShell (30 seconds). A subsequent same-key, same-body comparison returned HTTP 200 for Gemini 3.5 in 1.08 seconds and HTTP 503 for Gemini 3.7 in 3.23 seconds. This is evidence of a provider/model availability issue during this test window, separate from the earlier reproducible schema rejection. A timeout does not prove that Google accepted the schema. No silent model fallback was added to the application.

Offline regression: the first **377-test** run passed in 135.929 seconds. After increasing the read timeout, all **45 generation tests** passed again. After restoring the verified 3.5 default and checking the explicit 3.7 override, the **final full regression passed all 377 tests in 64.572 seconds** (`tmp/gemini-regression-final.txt`). Those tests mock the provider; live results are recorded separately below. No frontend code changed during this repair and its tests were not rerun.

### Successful live comparison: corrected adapter with Gemini 3.5

A process-only `GEMINI_MODEL=gemini-3.5-flash-lite` comparison passed **10/10 checks** against the real configured Pinecone retriever. This was an explicit comparison, not an automatic fallback and not an `.env` edit.

| Check | Observed result |
| --- | --- |
| Fictional structured probe | HTTP 200 in 2.390 seconds; full local validation accepted |
| Question submitted through FastAPI | HTTP 202 with no date/topic fields |
| Actual retrieved evidence | Eight ICAI/notification excerpts; 2,048 context tokens |
| Real-evidence generation | HTTP 200 in 2.359 seconds; `validated_private_draft` saved |
| Public user result | Pending review, no answer or citations exposed |
| Review endpoint | Researcher receives HTTP 403; temporary admin can inspect |
| Source access | No firm-book evidence sent; Plus permissions enforced |
| Missing context and current law | No invented date/topic; current-law verification remains false |
| Real data | Original corpus hash unchanged; no index writes, approvals or permanent accounts |

Report: `data/app/generation/live_smoke_20261027T104649524437Z.json`. Total retrieval/private-API pipeline time was **70.563 seconds**, including retrieval initialisation; this must not be reported as model latency. The two Gemini calls reported 4,182 total tokens combined. The temporary ASGI workflow is not a browser/TCP smoke, a legal-accuracy benchmark, a notification completeness check, or a verified deployment. The unapproved draft is retained only in the ignored local report for admin inspection and is not reproduced as a user answer here.

### Final Gemini 3.7 comparison: schema accepted, pipeline failed

Report: `data/app/generation/live_smoke_20261027T105024250162Z.json`.

- Fictional structured probe: HTTP 200 after **117.781 seconds**, accepted by the unchanged local validator; 818 reported total tokens.
- Actual Pinecone retrieval: eight allowed ICAI/notification excerpts, 2,048 context tokens.
- Real-evidence model call: **ReadTimeout after 120.016 seconds**; no private model draft saved. Overall smoke **failed**, despite nine other checks passing.
- The user remained pending with no answer/citations. Admin-only review, Plus access and the unchanged corpus hash still passed.

This confirms the corrected schema is accepted by Gemini 3.7 on this key, but does not establish usable 3.7 performance or a successful 3.7 real-answer workflow. Its intermittent HTTP 503 and long waits are not repaired by weakening citation validation. The application keeps the verified 3.5 default rather than silently retrying or switching models during a user's request. No further provider calls were made after this comparison.

### Reproduce the live check

```powershell
# Uses GEMINI_MODEL if set, otherwise the application's default.
./.venv/Scripts/python.exe scripts/live_gemini_smoke.py --allow-public-corpus

# Optional explicit 3.7 comparison; process-only variable, not an .env edit.
$env:GEMINI_MODEL='gemini-3.7-flash'
./.venv/Scripts/python.exe scripts/live_gemini_smoke.py --allow-public-corpus
Remove-Item Env:GEMINI_MODEL
```

Each invocation caps generation at two requests, stops if the fictional probe fails, uses temporary accounts/database, never approves the result and never sends firm-book content. The command requires configured retrieval credentials. Keep API keys in the ignored local `.env`; no key belongs in the command or report. Restart the backend to load changed code or configuration. Interface preview remains sample data; use an authenticated API session for real drafts.

Interview wording: “A simple Gemini request worked, but our nested structured schema was rejected. I isolated that with controlled requests, separated the provider schema from strict local validation and verified the repaired adapter against actual Pinecone retrieval. Gemini 3.5 produced a private draft and passed all ten workflow checks. Gemini 3.7 accepted the schema but timed out on real evidence, so I kept the verified default and documented the limitation. This is a workflow smoke, not a claim of legal-answer accuracy.”

---

## Historical failed smoke and diagnosis

Tested 27 October 2026. **This is a failed integration check, not successful live answer generation.** The configured key was read locally and never printed or committed. The user authorized sending corpus excerpts, but the test stopped at a fictional-text probe; no actual ICAI, notification or firm-book excerpts were sent.

**Follow-up diagnosis at that stage:** the failure was isolated to the nested `maxItems` combination in the provider schema. Modified fictional test requests succeeded and passed the unchanged local validator. At the time of the following report, the adapter had not yet been fixed; see the latest implementation above for subsequent changes.

## Findings

| Check | Observed result |
| --- | --- |
| Local configuration | Key present; `GST_GENERATION=gemini`; model `gemini-3.5-flash-lite`; configured retriever `pinecone` |
| Model metadata request | HTTP **200**; model advertises `generateContent`, `countTokens`, `createCachedContent`, `batchGenerateContent` |
| First actual generation attempt | HTTP **400**, Google status `INVALID_ARGUMENT` |
| Second actual generation attempt | Same HTTP **400**; redacted error summary: “Request contains an invalid argument.” |
| Validated live draft | **None** |
| Real retrieval/private API workflow | **Not reached**; the probe gates this stage |
| External exports | Only fixed fictional software-test text and the application's system instruction |
| Production mutation | No users, answers, indexes, environment settings or real corpus changed |

An earlier restricted-runner attempt failed with a network `ConnectionError` before reaching Google. Network-authorized execution then produced the two HTTP 400 results above. There were two actual generation requests and one read-only model-metadata request. No token-usage figures were returned, so token cost and answer latency are not established.

The successful metadata response establishes that this key can access this model's metadata. It does **not** prove a generation quota, successful generation, answer quality or factual accuracy. The generic 400 response does not identify the exact invalid argument; a particular schema field should not be blamed without another controlled experiment.

## Beginner explanation

The key is like an access card. Google let us inspect the selected model, so the card is not simply missing. But the actual answer request was rejected before the model wrote anything. Adding a key was therefore not enough to make the chat produce real drafts.

The application currently turns every non-200 provider response into the safe private code `provider_unavailable`. This protects provider details from customers but does not distinguish an invalid request from an outage. The new smoke harness records sanitized HTTP/error codes for development. It does not weaken that public/private boundary or change the production adapter.

## What was added

`scripts/live_gemini_smoke.py` is an explicit live-test command, never part of automatic unit-test discovery:

```powershell
# One fictional-text provider/schema check; no actual corpus is read/exported.
./.venv/Scripts/python.exe scripts/live_gemini_smoke.py

# Requires explicit source-export permission. The second stage runs only if
# the first passes. Uses temporary ASGI accounts/SQLite, Plus-only retrieval,
# no firm-content export, no index writes, and no answer approval.
./.venv/Scripts/python.exe scripts/live_gemini_smoke.py --allow-public-corpus
```

The existing configured retriever is used by the optional second stage. `--retriever bm25` can isolate drafting without Jina/Pinecone requests. Each invocation is capped at two generation requests and stops after the first provider failure. No automated retries or model fallback are added. Do not repeatedly rerun failed live calls; isolate the request problem first.

The harness never outputs request headers, keys, raw completions or source excerpts. Only the fixed fictional probe may record a length-limited, key/URL-redacted provider error summary. A validated real draft, if a future test succeeds, is saved only in the ignored local report for review, never published in the application.

## Evidence and next step

Ignored local reports:

- `data/app/generation/live_smoke_20261027T095832945436Z.json`: network-restricted attempt.
- `data/app/generation/live_smoke_20261027T095852034683Z.json`: first actual HTTP 400.
- `data/app/generation/live_smoke_20261027T100139163645Z.json`: second actual HTTP 400 and sanitized summary.

The real corpus still has SHA-256 `83a8245e8a93738c900655e55db0a96abb57d1e7e7b416c83d14a7e105b5fec3`. Temporary probe directories were cleaned up. Restricted Windows unit-test runs also encountered temporary-directory/SQLite permissions and a stalled retry; those environmental attempts must not be reported as passing regressions.

The subsequent network-mocked regression run outside that restricted sandbox **passed all 372 Python tests in 74.245 seconds**. That result does not override the failed live generation check. No frontend code changed in this task; the frontend suite was not rerun.

Next: isolate a minimal accepted generation request from the existing schema-bearing payload, identify the rejected setting, then fix the adapter with a regression test and rerun the private workflow. No production adapter fix or key/model change was performed in this testing task.

Google's current [generateContent request reference](https://ai.google.dev/api/generate-content) documents `generationConfig.responseFormat` and its text schema. The [structured-output guide](https://ai.google.dev/gemini-api/docs/structured-output) is useful context, but documentation compatibility is not a substitute for a passing live request.

Interview wording: “I ran a bounded live check and found a gap the mocks had not exposed: model metadata access succeeded, but generation returned HTTP 400. I preserved the failure report and kept source exports and answer publication gated instead of claiming the integration worked.”

## Follow-up diagnosis: nested array-bound complexity

The user then asked to determine what was wrong. `scripts/diagnose_gemini_request.py` captures the exact application request without sending it, then performs bounded A/B requests with fixed fictional text. It changes diagnostic payloads only, not production code or settings.

### Live evidence

| Payload variant, same configured key/model/prompt/evidence | Result |
| --- | --- |
| Same request without structured output | HTTP 200 |
| Same response-format envelope with a simple JSON schema | HTTP 200 |
| Original complete application schema | HTTP 400 `INVALID_ARGUMENT` |
| Original schema with references inlined | HTTP 400 |
| Inlined schema without string constraints | HTTP 400 |
| Inlined schema without `additionalProperties` | HTTP 400 |
| Original schema with only `maxItems` removed | HTTP 200; strict local validator accepted draft |
| Original schema with all `maxItems` capped at 2 | HTTP 200; strict local validator accepted draft |
| Original schema, **only `Claim.evidence.maxItems` changed from 6 to 2** | **HTTP 200; strict local validator accepted draft** |
| Original schema, only the three top-level claim arrays capped at 2 | HTTP 200; strict local validator accepted draft |

This rules out the missing-key explanation and shows that `responseFormat` itself, schema references, and JSON output are not inherently broken. The original **combination** of nested array bounds is the trigger, not a universal rule that Gemini permits only two items. Lowering either the inner or outer bounds works in these probes.

### Explain it to a beginner

The app sends Google a form describing every allowed shape of its answer. It allows up to five claims in each of three sections, with up to six supporting quotations per claim. Nested upper bounds make that form much more complicated than it appears. Google rejects the form before it writes an answer.

In the diagnostic copy, changing just the inner allowance from six pieces of evidence to two made the same request work. We did **not** loosen the server's validator: all four successful full-schema variants were still checked against the original Pydantic model and quotation rules.

Google's [structured-output limitations](https://ai.google.dev/gemini-api/docs/structured-output#limitations) explicitly describe HTTP 400 rejection from excessive schema branching, especially nested `maxItems`. This documentation and the controlled bounds-only comparisons support a schema-complexity diagnosis. Google did not expose its internal state count or precise rejection threshold, so neither is claimed here.

### Relevant code and proposed correction — not implemented yet

- `src/gst_rag/generation.py:66`: `Claim.evidence` emits `maxItems: 6`.
- Lines 71–75: the three claim lists and other lists add outer bounds.
- Line 94: the full Pydantic schema is sent directly to Google.
- Lines 101–102: all non-200 responses become `provider_unavailable`, obscuring an invalid request behind an outage-like code. That is a diagnostic limitation, not the rejection's cause.

The next implementation should separate a provider-friendly generation schema from the unchanged strict local validator. Reduce or omit the nested bounds in the wire schema while retaining server-side size, source-access, exact-quote and approval checks. Do not delete validation or change models/keys merely to hide the problem. The mocked transport tests never ran Google's schema compiler, which is why they passed despite the live rejection.

### Scope and reproducibility

Two diagnostic batches made ten generation requests total (six then four), all with fixed fictional evidence. Six succeeded and four were rejected. Successful responses reported 4,398 total tokens including 1,380 candidate tokens; no monetary-cost claim is made. Each successful full-schema variant produced a draft accepted by the existing local validation function. None was published or represented as legal advice.

```powershell
# Up to six requests: isolate the envelope, original schema and reference/string rules.
./.venv/Scripts/python.exe scripts/diagnose_gemini_request.py

# Up to six requests, four used here: change only array-bound controls.
./.venv/Scripts/python.exe scripts/diagnose_gemini_request.py --array-bounds
```

Reports: `data/app/generation/request_diagnosis_20261027T100953839839Z.json` and `data/app/generation/request_diagnosis_20261027T101208900277Z.json`. No real corpus export, Jina/Pinecone request, approval, model/configuration change or production adapter change occurred. The real corpus checksum is unchanged. The prior 372-test offline result remains the latest full regression run; this diagnostic-only turn did not rerun the application suite.
