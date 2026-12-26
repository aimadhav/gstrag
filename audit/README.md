# Bharat GST forensic audit

This folder records what the checked-out application does, what the available traces measured, and what remains unmeasured. It is an observability audit. No provider, retrieval architecture, release rule, or production setting was changed for these notes.

## Read in this order

1. [Executive findings and scope](00_EXECUTIVE_FINDINGS.md)
2. [Request lifecycle and function map](01_REQUEST_LIFECYCLE.md)
3. [Guardrail and retrieval trace](02_GUARDRAILS_AND_RETRIEVAL.md)
4. [Prompt and model-call audit](03_PROMPTS_AND_MODEL_CALLS.md)
5. [Latency evidence and GLM failure analysis](04_LATENCY_AND_FAILURES.md)
6. [Network, evidence, and security visibility](05_EVIDENCE_AND_VISIBILITY_GAPS.md)
7. [Experiment status and measurement plan](06_EXPERIMENT_STATUS.md)

## Evidence sources

- Current source files and tests in this checkout, with line references in each report.
- `outputs/request_timing_sample.jsonl`
- `outputs/glm_budget_diagnostic.jsonl`
- `outputs/glm_retry_diagnostic.jsonl`
- `outputs/glm_latency.json`
- `outputs/pinecone_latency_probe.json`
- Existing runtime notes under `docs/`

The local timing JSONL files record event durations and limited status metadata. They do not contain the full rendered prompt, raw model response, exact per-call request body, token attribution, DNS/TLS spans, or UI paint timestamps. The reports call out those limits rather than filling them with guesses. No credential values or full customer/source text are copied into this folder.
