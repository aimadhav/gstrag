# Exact pipeline rerun: what was sent and what came back

Later experiment: [prompt and context changes](BACKEND_10_PROMPT_CONTEXT_EVAL.md) address the issues found here and record 16/18 development passes, with remaining real-book failures. The trace below is preserved unchanged as the earlier failed run.

27 October 2026, 10:59 UTC. **This rerun failed: Gemini returned HTTP 200, but the answer failed exact-quotation validation.** The earlier 10/10 result remains a historical passing run, not proof of repeatable generation.

The complete local walkthrough is [PIPELINE_OUTPUTS.md](<C:/Users/madha/Documents/ChatGPT/gstrag/output/pipeline_trace_20261027T105919/PIPELINE_OUTPUTS.md>). It includes every evidence excerpt, all ranking results, the exact model response, individual quote checks and the customer API output. These generated source-bearing artifacts are ignored by Git.

## Question used

```text
Explain the conceptual distinction between composite supply and mixed supply using only the loaded book. Do not determine a transaction's rate or liability.
```

| Stage | Actual result |
| --- | --- |
| Existing ingestion | Reused 149 indexed records: 15 ICAI, 130 firm, four notification clauses; no PDF reprocessing/reindexing |
| Submission and permissions | HTTP 202; temporary Plus user; date null, topics empty |
| Jina query embedding | One live request; `jina-embeddings-v3`, `retrieval.query`; one 1,024-dimensional vector; 1.844 s |
| Pinecone search | Only `icai_books` and `notifications`; 14 matches returned; 0.750 s |
| Top vector match | ICAI mixed-supply chunk, PDF pages 77–78, similarity 0.622805; not a confidence probability |
| Notification handling | All four loaded clauses reserved because date/topic were missing; no applicability or current-law verification established |
| Context | Eight excerpts, 2,048 tokenizer tokens; four notification clauses plus four ICAI chunks; last definition truncated |
| Gemini transport | `gemini-3.5-flash-lite`; HTTP 200; 3.125 s; JSON draft with four book claims |
| Local validation | Schema accepted; three quote checks passed, S7 quote failed: `generated_quote_not_in_evidence` |
| Private storage | No accepted generated answer and no draft text; evidence/failure retained for admin |
| Customer output | `pending_review`, `answer: null`, `citations: []` |
| Overall | Nine of ten smoke checks passed; overall test **failed** |

## What exactly went to Google?

Two bounded calls were made. The first used a fixed fictional training-bundle note to check transport/schema, labelled `icai_book` only to exercise the source schema. It was not a real ICAI excerpt. That probe returned HTTP 200 in 3.063 seconds and passed validation.

The real call sent the application system instruction, output schema and JSON containing the question, unknown date/topic, `current_law_verified: false` and these evidence items:

| Citation | Content | PDF pages, retained locally | Truncated |
| --- | --- | --- | --- |
| S1 | Notification 24/2018: renewable-energy conditional allocation | 1, 2, 4 | No |
| S2 | Notification 8/2021: renewable-energy entry insertion/allocation | 1, 2, 3, 6 | No |
| S3 | Notification 8/2021: old entry omission | 1, 6 | No |
| S4 | Notification 3/2023: pencil-sharpener entries | 1 | No |
| S5 | ICAI mixed-supply definition and examples | 77, 78 | No |
| S6 | ICAI mixed-supply tax-liability explanation/example | 78, 79 | No |
| S7 | ICAI Section 8 table | 70 | No |
| S8 | ICAI composite-supply definition, ending at “one of” | 71, 72 | **Yes** |

Each outgoing evidence object contained `citation_id`, `source_type`, `excerpt`, and `truncated_for_budget`. Google did not receive PDF files, source filenames/pages/paths, user identity, login credentials, the embedding vector or chat history. Source/page metadata above stayed on the backend for citations. No firm-book excerpts were exported.

Exact outgoing [request body](<C:/Users/madha/Documents/ChatGPT/gstrag/output/pipeline_trace_20261027T105919/gemini_request.json>), decoded [question/evidence JSON](<C:/Users/madha/Documents/ChatGPT/gstrag/output/pipeline_trace_20261027T105919/gemini_input.json>), and [unapproved model output](<C:/Users/madha/Documents/ChatGPT/gstrag/output/pipeline_trace_20261027T105919/gemini_output_UNAPPROVED.json>) are available locally. Opaque thought signatures and headers were not recorded. Token usage for the rejected real-evidence response was not retained by this trace version; it must not be inferred from the earlier passing run.

## What did the model produce?

It produced four book claims: a mixed-supply definition, a rule for distinguishing it from composite supply, a composite-supply definition, and a summary of the Section 8 treatment. `latest_notification` and `practical_effect` were empty. It noted that the composite-supply excerpt was truncated and did not assess a specific transaction.

These were **raw unapproved model statements**, not an accepted answer. The exact JSON and evidence quotations are in the linked output artifact.

## Why did validation fail?

S7 is a Markdown table with pipe delimiters between cells. Gemini flattened the table into prose and presented that prose as a verbatim quotation. The validator normalizes Unicode and whitespace, but not Markdown table syntax, so that purported quote is not a contiguous match in S7. The other three quotations passed. [The individual comparisons](<C:/Users/madha/Documents/ChatGPT/gstrag/output/pipeline_trace_20261027T105919/quote_checks.json>) show this directly.

This does not establish that the fourth claim is false. It establishes that its supporting quote violates the application's exact-quote contract. The validator correctly blocked it under that contract; no check was relaxed to produce a passing result.

There is also an upstream relevance/budget problem: broad notification reservation included solar-energy and pencil-sharpener material for a conceptual question, leaving too little space to finish the relevant book definition. The retrieval path currently uses child context, without parent expansion or reranking. A passing transport request does not resolve those issues.

## What was changed to inspect it?

Only `scripts/live_gemini_smoke.py`: an opt-in `--trace` captures exact request bodies, model answer text, the query vector, ranked matches, pre-generation evidence, validation result and temporary user/admin outputs. It never copies authentication headers or token responses. Observation wrappers return the original retriever results without modifying ranking or packing. Production generation/validation behavior was not changed in this rerun.

```powershell
./.venv/Scripts/python.exe scripts/live_gemini_smoke.py --allow-public-corpus --trace
```

The raw run is `data/app/generation/live_smoke_20261027T105919193775Z.json`. Temporary accounts/database were removed after the run. The real corpus checksum remained unchanged; no real user, index, source or answer was modified/published. The existing 377-test regression belongs to the preceding repair; no new full application-suite run is claimed for this diagnostic-only change.

NeMo, model question classification, conversational rewriting and reranking were not executed. Human approval was not performed. This is a temporary ASGI workflow, not browser/TCP, deployment or legal-accuracy verification.

Next engineering work: improve notification relevance and preserve complete definitions during packing, then make quotation generation reliable for tables while retaining source verification. Evaluate repeated runs rather than reporting a single passing smoke as reliability.
