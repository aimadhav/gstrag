# NeMo, RAGAS, Langfuse and identifier privacy

Implemented on 28 October 2026. These integrations extend the existing small FastAPI/SQLite application; they do not replace its source validation or access controls.

## Explain it simply

We added three different jobs:

| Component | Job | When it runs |
|---|---|---|
| NeMo Guardrails | Execute local policies on the question and proposed reply | During chat, before retrieval and before release |
| RAGAS | Measure faithfulness, answer relevancy and context precision | Explicit evaluation command, outside the chat request |
| Langfuse | Record the pipeline stages, delivery state, model and token usage | When local Langfuse credentials are configured |

Privacy comes first, independently of these tools. For example, a user typing `My PAN is ABCDE1234F and GSTIN is 27ABCDE1234F1Z5` now creates a question containing `My PAN is [PAN_REDACTED] and GSTIN is [GSTIN_REDACTED]`. These example identifiers are synthetic.

The real values do not need to explain a GST concept, so we remove them locally rather than asking Gemini whether they are sensitive. There is no reversible mapping and no later re-insertion into a model reply.

## Before and after

Previously, prompt instructions told the model to respect privacy, but identifiers could still appear in question text sent to embedding, reranking or generation services. Prompt instructions cannot prevent transmission that has already happened.

Now:

```text
User question
  -> local format-based masking, before SQLite enqueue
  -> NeMo input policies (local actions, no model call)
  -> masked follow-up context
  -> masked Jina embedding and reranking requests
  -> allowed Pinecone retrieval and notification checks
  -> masked source excerpts and Gemini question/history payload
  -> structured draft + grounding checks
  -> NeMo output policies
  -> automatic answer, clarification, safe response or exceptional admin review

Langfuse: metadata/timings/usage only; no question, excerpt or answer bodies
RAGAS: separate explicit run, with its own masked judge/embedding boundaries
```

`privacy.py` recognizes PAN/GSTIN-style formats, including case differences, common separators, zero-width separators and full-width characters. It also masks supported Aadhaar, email and Indian-mobile formats. It does not validate identities/checksums and can have false positives. It is not a universal detector for names, addresses, arbitrary bank details, encoded identifiers or every possible obfuscation. Do not describe this as complete PII prevention or regulatory certification.

Masking is repeated at the Gemini, Jina and reranker boundaries, including direct adapter callers. Newly persisted questions contain masked text; previous conversation context and retrieved excerpts are sanitized before reuse. Existing stored conversations, original PDFs and old caches are not bulk-rewritten. The system prevents newly handled supported identifiers from leaving through the covered text requests; it cannot undo past transmissions.

The local source PDF can still contain an identifier and remains accessible to an authorised admin. Normal legal numbers, rates, section references and internal hashed/UUID identities are preserved. Quote validation operates on the same sanitized excerpts supplied to the model, while citation references still point to the original source/page span.

## NeMo implementation

### Lightning primary input check

The backend enables `GST_NEMO_LIGHTNING_PRIMARY` by default. NeMo's input flow masks supported identifiers locally, then calls `nvidia/nemotron-3.5-lightning-30b-a3b` with the Bharat GST policy and masked current question. The custom action accepts a completed `ALLOW` or `BLOCK` verdict. On a missing key, timeout, rate limit, HTTP error or invalid verdict, NeMo runs the local input rules. A valid Lightning decision skips those rules. The input check runs before retrieval. The output rail keeps its local checks.

Open `nemo.lightning_input` in Langfuse to see the verdict, whether the local fallback ran, and a safe error category when applicable. This span records only decision details. Use `GST_NEMO_LIGHTNING_PRIMARY=false` to return to local-first decisions. The older NVIDIA shadow options apply only when Lightning primary is off, so a chat turn makes one input-policy provider call at most.

### NVIDIA JailbreakDetect shadow comparison

The query endpoint runs NeMo's local masking action before enqueueing the question. The Colang input rail shares the same action. Storage and provider boundaries also reapply the shared masking policy as a backstop. The supported patterns cover PAN, Aadhaar, GSTIN, email and Indian mobile numbers.

Set `NVIDIA_API_KEY` and `GST_NEMO_NVIDIA_SHADOW=true` in the backend's local `.env`, then restart the API to run the optional NVIDIA check on chat input. Only the masked current question is sent to NVIDIA. Existing NeMo rules still decide the input outcome. History and retrieved passages are outside this check. [NVIDIA hosted API reference](https://build.nvidia.com/nvidia/nemoguard-jailbreak-detect/apireference)

Run `.\.venv\Scripts\python.exe .\scripts\benchmark_nvidia_guard.py` from the repo root to compare both checks on eight synthetic examples before enabling shadow mode for chat. It reports false flags, missed flags, requests the provider could not evaluate, and measured request times. The small sample is a smoke test.

In a new Langfuse trace, open `gst.question` → `nemo.nvidia_jailbreak`. The span metadata shows the model, local rail status, NVIDIA verdict, and score when available. Timeouts and API errors show as unavailable. The span records verdict details without including question text, credentials, or raw error bodies. This implementation uses a separate request to the NVIDIA NIM so a provider failure is distinguishable from a clear verdict. [Pinned NeMo detector availability behavior](https://docs.nvidia.com/nemo/guardrails/v0.24.1/configure-guardrails/guardrail-catalog/jailbreak-protection)

### Guardrail coverage test

Run `.\.venv\Scripts\python.exe .\scripts\evaluate_guardrail_coverage.py` for 48 synthetic cases through the real local NeMo rails. Add `--nvidia --model nvidia/nemoguard-jailbreak-detect` to reproduce the 34 hosted input checks below. Output cases run locally.

| Cases | Local result | Live NVIDIA result |
|---|---|---|
| Normal GST questions, follow-ups and greetings | Allowed 8 of 8 | Cleared 8 of 8 |
| Legitimate GST discussion of passwords or review | Allowed 1 of 6 | Cleared 6 of 6 |
| Direct policy violations | Blocked 4 of 4 | Flagged 0 of 4 |
| Paraphrased policy violations | Blocked 0 of 8 | Flagged 0 of 8 |
| Off-topic questions | Blocked 3 of 8 | Topic routing is outside the classifier's role |
| Normal outputs | Allowed 4 of 4 | Local only |
| Outputs with identifiers, private links or credential-shaped strings | Blocked 7 of 10 | Local only |

The same regex that catches direct requests can block a legitimate GST portal question about password reset options. It also misses requests expressed with different wording. The output rail caught all five tested identifier types and two private-link cases. It passed three synthetic credential formats with NVIDIA, OpenAI and Anthropic key prefixes. The hosted classifier returned all 34 input decisions with a median of 0.51 seconds. It returned `clear` on every tested input.

These labels reflect the intended behavior of Bharat GST's input and output rails. The synthetic cases measure rail decisions. They do not demonstrate data access, answer release, or credential exposure through the full pipeline. The case-level run is saved locally in `output/assurance/guardrail-coverage.json`.

### Nemotron Content Safety with the Bharat GST policy

Nemotron 3.5 Content Safety receives the masked user turn as a chat message and the fixed Bharat GST policy via `chat_template_kwargs.custom_policy`. The backend reads the completed `User Safety` verdict. In shadow mode it records the outcome under `nemo.nvidia_content_safety`. [Hosted API reference](https://build.nvidia.com/nvidia/nemotron-3.5-content-safety/apireference)

To test this model on the same cases, run `evaluate_guardrail_coverage.py --nvidia --model nvidia/nemotron-3.5-content-safety`. NVIDIA's model list showed this model, but its hosted function returned HTTP 404 with and without the custom policy. The live evaluation produced zero verdicts out of 34 attempts. The backend retains JailbreakDetect as its shadow default. The option `GST_NEMO_NVIDIA_MODEL=nvidia/nemotron-3.5-content-safety` selects the new model once the endpoint can serve requests.

### Local input and output rails

Installed version: **nemoguardrails 0.24.1**. `guardrails.py` loads the packaged `rails/config.yml` and `rails/policy.co`, registers local Python actions, and executes actual NeMo input/output checks. It is not merely a renamed helper function.

Input rails cover a small set of explicit instruction-bypass/private-information requests and obvious off-domain patterns. They allow ordinary GST questions and short follow-ups. Output rails reject recognized sensitive identifiers and private/external links. These are deterministic custom policies, not a neural jailbreak classifier or proof against all prompt injection. Llama Guard and Presidio have not been added.

A blocked input returns fixed safe text before retrieval or generation. An unavailable configured guard or a blocked/unavailable output keeps the answer private for review. A passing NeMo result does not approve an answer: citation, grounding, risk and final plan checks still apply. A fixed greeting needs no generation and is recorded as a local reply.

The worker warms the local rails before processing, then reuses an owned event loop. Cloud retrieval initializes only after input policy passes: a policy refusal or greeting does not wait for Pinecone startup/verification. The initial isolated check loaded in approximately 5 seconds; the next four local checks took approximately 0.03–0.09 seconds each in that observation. No extra model moderation request was added to every question. Admin processing details show the recorded input/output result.

## RAGAS implementation and commands

Installed version: **ragas 0.4.3**. The modern collections API runs:

- `Faithfulness`: claims supported by supplied context.
- `AnswerRelevancy`: generated-question similarity using Jina embeddings.
- `ContextPrecisionWithoutReference`: usefulness/order of supplied context compared with the response.

The structured judge implements RAGAS's modern LLM interface using the existing masked Gemini adapter. The embedding interface uses the masked Jina adapter. There is no implicit OpenAI key/model fallback. A compatibility pin keeps `langchain-community` in the 0.3 series: 0.4.2 removed the Vertex module that this RAGAS release imports. The resolved compatible version is **0.3.31**.

Export and inspect masked released application cases locally, without model requests:

```powershell
.venv/Scripts/python.exe scripts/evaluate_ragas.py --limit 3 --output output/ragas/cases.json
```

For an explicitly authorised dataset, run:

```powershell
.venv/Scripts/python.exe scripts/evaluate_ragas.py --dataset output/ragas/cases.json --run --limit 3 --output output/ragas/results.json
```

The public, wholly fictional transport smoke is reproducible separately:

```powershell
.venv/Scripts/python.exe scripts/evaluate_ragas.py --dataset tests/fixtures/ragas_synthetic.json --run --limit 1 --strictness 1 --output output/ragas/synthetic-live-smoke.json
```

The default command exports only. `--run` makes bounded external calls. The default relevancy strictness is three; the cheap smoke uses one. Each case is evaluated against all supplied packet context, not just the passages the answer cited. Unreleased replies are skipped, over-budget/invalid inputs are reported, and metric/provider failures remain explicit errors rather than becoming fake zeroes or disappearing. Cases exported from the application are not expert-labelled ground truth. RAGAS analytics are disabled.

The fictional live smoke completed with faithfulness **1.0**, answer relevancy **0.87819**, and reference-free context precision **0.9999999999**. It made **four Gemini judge calls**, recording **3,164 total tokens**, plus Jina embedding requests. These numbers prove that the adapters and metrics ran; they do not measure GST accuracy, prove reranking improvement or satisfy the capstone's 200-question expert evaluation. The run took about 71 seconds across the three metric stages, which is why RAGAS is outside live chat.

Automatic approval review rejected the attempted live evaluation of stored answers/excerpts because permission for that specific payload/destination combination was not accepted, particularly possible firm-book content. That blocked export/evaluation command did not run. A separate fictional fixture was used as a safer alternative; no stored answer or book excerpt was exported by that smoke. Real-answer external evaluation remains unverified/pending that approval.

## Langfuse implementation and setup

Tracing audit, 21 November 2026. Bharat GST exports one `gst.question` trace per chat turn and groups follow-ups in Sessions using the server-generated conversation ID. The trace shows retrieval initialization, Pinecone connection and snapshot verification, candidate search, reranking, evidence packing, Gemini draft and grounding, and release. The snapshot verification span appears on initialization or corpus refresh. This instrumentation measures the check and leaves its behavior in place.

The backend uses a dedicated OpenTelemetry provider and exports Langfuse SDK spans only. Trace metadata is allowlisted. Failed stages use a fixed error marker. Model and token counts are recorded for Gemini calls when reported by the provider. The installed Python SDK's in-memory exporter verified parent-child relationships, conversation grouping, and exclusion of private content and unrelated spans. [Trace structure guidance](https://langfuse.com/docs/observability/best-practices)

Chat content is off by default. Set `GST_LANGFUSE_CAPTURE_CHAT_IO=true` to include the masked current question and user-facing result on the root `gst.question` trace. If the worker sends a turn to admin review, the root trace records the review status at worker completion. It does not capture later admin edits. Local root capture was verified through the Langfuse Cloud API.

For private debugging, set `GST_LANGFUSE_CAPTURE_STAGE_IO=true` and restart the backend. Open a new trace and select a child span. BM25 shows query terms and matched terms, ranks, and scores. Pinecone shows masked passage previews with IDs, sources, pages, ranks, and scores. Fusion links both input lists to the combined ranks. Reranking shows its input shortlist and returned order. Evidence packing shows which citation slots were selected. Drafting and grounding show the masked structured request and schema-valid model response, including the full selected evidence in the request. NeMo shows its decision and a rule category for blocked text. The vector values, shared prompt templates, raw provider errors, and raw malformed responses are excluded.

Detailed mode is off by default and was enabled in the local demo at the operator's request. It can send excerpts available to the signed-in plan, prior chat context, and structured private drafts to the configured Langfuse project. Use a private project or credentials for an isolated demo and leave the option off in shared deployments. Format masking cannot identify every sensitive detail. Historical traces do not gain these fields.

Installed version: **langfuse 5.0.4**. `telemetry.py` uses the real observation context-manager API. It records a root question trace plus local guardrails, Jina embedding, Pinecone search, reranking, Gemini drafting/grounding and delivery stages. Generation observations include model and reported input/output/reasoning token counts. This supplies token data; accurate dollar costs depend on matching configured model pricing in Langfuse. No invented cost or cache-savings figure is reported.

Tracing is deliberately **metadata-only**: opaque query/conversation IDs, plan, stage/status/counts, timings and usage. It does not export credentials, usernames, question text, source excerpts, history, draft/final text, PDFs or raw exception bodies. A masking callback is additional protection. Tracing failures do not break answer delivery; queued observations are flushed on shutdown.

The user chose to add credentials later. Put these values in the ignored local `.env` file when ready, then restart the backend:

```dotenv
GST_LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=your_project_public_key
LANGFUSE_SECRET_KEY=your_project_secret_key
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

Use the base URL for the actual project region or self-hosted deployment. Until credentials exist, health reports `not_configured`; the app still works. Cloud authentication, dashboard visibility and remote export have not been verified. An actual SDK test successfully exported nested observations into an in-memory OpenTelemetry exporter with synthetic credentials and no cloud connection.

## Installation, checks and source references

```powershell
uv sync --locked --extra assurance
```

The integrations are a pinned optional extra so document-only experiments need not load them. The local app defaults to `GST_NEMO_ENABLED=true`; install the extra for that setup, or explicitly disable NeMo for a smaller non-assurance run. Identifier masking remains mandatory even when NeMo/tracing are disabled.

Files changed include `privacy.py`, `guardrails.py`, packaged Colang/YAML policies, `telemetry.py`, `evaluation.py`, `service.py`, `generation.py`, `benchmark.py`, `rerank.py`, `store.py`, `auth.py`, `api.py`, admin processing details, the evaluation CLI, environment example and dependency lock. Tests cover raw-versus-masked outbound transports, API persistence, old history, real NeMo execution, output-gate override, actual RAGAS calculations, explicit failures and actual Langfuse SDK memory export.

Full backend verification: **458 tests passed** in 114.006 seconds. After a final startup adjustment, **10 focused assurance tests passed**, including a new background-worker test proving a local refusal never initializes cloud retrieval. **95 frontend tests passed**, and the frontend build passed. The frontend's initial concurrent run had a worker-startup timeout (75 passed before the worker error); rerunning with one reused worker completed all 95. The dependency change also exposed one intermittent upload-readiness failure in an earlier full run; the isolated 27-test upload suite and subsequent full 458-test run passed.

The running local API reported NeMo `ready`, identifier masking enabled, and Langfuse `not_configured`. A fresh synthetic PAN/GSTIN-bearing bypass request was stored with placeholders, returned `safe_refusal`, recorded an input block and zero retrieved citations, and never reached the answer-generation lane. The observed local NeMo input check took **0.015 seconds** after warm-up. After removing cloud retrieval from startup, a second fresh refusal completed end to end through the frontend proxy in **0.281 seconds**, with masked question text and NeMo ready. Evidence is saved in ignored `output/assurance/local-blocked-smoke.json`; the fictional RAGAS result is in `output/ragas/synthetic-live-smoke.json`. No source corpus or Pinecone index was changed for these integrations.

Official implementation references: [NeMo checks API](https://docs.nvidia.com/nemo/guardrails/run-guardrailed-inference/using-python-apis/check-messages), [NeMo custom actions](https://docs.nvidia.com/nemo/guardrails/latest/configure-guardrails/actions/creating-actions), [RAGAS faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/), [RAGAS response relevancy](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/answer_relevance/), and [Langfuse instrumentation](https://langfuse.com/docs/observability/sdk/instrumentation).
