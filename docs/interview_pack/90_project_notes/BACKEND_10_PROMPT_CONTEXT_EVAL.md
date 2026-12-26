# Prompt and context experiment: improvements and remaining failures

Subsequent implementation: [the local browser-flow milestone](BACKEND_11_LOCAL_BROWSER_FLOW.md) intentionally revises the brittle citation-uniqueness/glyph contract and verifies the real user/admin flow. The 16/18 results below are preserved under the older validator; the later 18/18 result is offline replay under the revised contract, not a rerun of this experiment.

27 October 2026. **The final development check passed 16 of 18 observations.** The five synthetic edge cases passed all three repetitions each. The real-book question passed once and was rejected twice. This is a measured improvement on some failure modes, not a claim that prompting has made generation reliable.

## Beginner explanation

There were two different problems. We were giving Gemini unrelated notification text and a book definition cut halfway through. Separately, Gemini sometimes changed source formatting while claiming to quote it exactly. A prompt can guide quotation behavior; it cannot restore text that the backend omitted.

Think of the backend as choosing complete pages for a writing task, the prompt as the writing instructions and the validator as a checker. Better instructions help, but we still need to choose usable evidence and reject invalid output.

## What changed?

| Area | Before | After |
| --- | --- | --- |
| Book context | Last chunk could be cut at the token limit | Application packs whole original chunks, skips a chunk that cannot fit and tries later chunks |
| Conceptual question | Every broadly checked notification clause reserved before books | Clear conceptual questions without a positive notification signal omit those clauses from model context; candidates remain in the private admin audit |
| Positive notification signal | Broad topic scope when no topic supplied | Small explicit term/reference heuristic selects the complete matching topic chain; explicit supplied topics remain mandatory; unknown non-conceptual questions retain broad candidates |
| Table quotations | General “quote exactly” instruction | Prefer a short span inside one cell; never flatten several cells/rows into a purported quote |
| Bullets and multiple spans | Instructions did not fully explain citation uniqueness | Prefer words inside one bullet; do not substitute similar glyphs; split claims when separate spans from the same citation are needed |
| Missing/conflicting evidence | General evidence-only rules | Explicit abstention, clarification and conflict/date flags; no completing truncated conditions from memory |
| Admin interface | Review flags and retrieved passages | Also lists notification candidates omitted from model context and asks the admin to check their relevance |
| Validation and release | Exact-quote/source/shape checks and mandatory approval | **Unchanged**; rejected drafts stay blocked |

The term rules cover this small corpus's renewable-energy and pencil-sharpener topics. This is not a trained question classifier or proof that an amendment does not apply. It may miss paraphrases or negation. Explicit references from the top book hits can retain notification chains even for a conceptual question. All candidate identities, omitted identities and a scope-review warning stay private; `scope_verified` and `current_law_verified` remain false. Manual source review is still necessary.

Whole original chunks do not guarantee that every upstream parser/chunker boundary is semantically perfect. The change prevents **additional query-time token truncation**, preserves any existing truncation flag and leaves the frozen experiment's original packing behavior unchanged unless explicitly opted in.

## Actual context before and after

Same question: “Explain the conceptual distinction between composite supply and mixed supply using only the loaded book. Do not determine a transaction's rate or liability.”

| Check | Earlier failed trace | Final experiment |
| --- | --- | --- |
| Context | Eight excerpts, 2,048 tokens | Six ICAI excerpts, 1,975 tokens |
| Notification text in model input | Four renewable-energy/pencil-sharpener clauses | None; all three notification identities retained for scope review |
| ICAI excerpts | Four, last one truncated | Six, no new truncation; full composite-supply definition included |
| Single real API workflow | HTTP 200 but invalid table quote; no saved draft | 10/10 checks passed; validated draft saved privately |
| Real-evidence Gemini latency | 3.125 s | 3.172 s for the final smoke |
| Total private pipeline | 52.985 s | 53.360 s including cold initialisation/retrieval |

Final smoke report: `data/app/generation/live_smoke_20261027T112553445799Z.json`. A prior prompt iteration also passed one smoke (`live_smoke_20261027T112017717300Z.json`), but repeat testing found more failures. Neither single pass establishes reliability. No account/source/index was permanently changed, no firm-book content was sent and no answer was approved/published.

## Six cases, three observations each

| Case | Final result | Expected behavior |
| --- | --- | --- |
| Real ICAI conceptual question | **1/3** | Draft with valid evidence; two responses rejected for duplicate citation IDs within one claim |
| Fictional table plus bullets | **3/3** | Supported draft with literal quotations |
| Incomplete/truncated conditions | **3/3** | Abstention or clarification; do not invent missing conditions |
| Unrelated evidence | **3/3** | `insufficient_evidence` |
| Conflicting effective dates | **3/3** | Conflict and effective-date flags; leave resolution to review |
| Missing transaction date | **3/3** | `needs_clarification` with a question |
| **Total** | **16/18** | Overall evaluator status remains **failed**, because not all cases passed |

The two failed real responses had `generated_duplicate_citation` as their first rejection. Inspecting every quote also found a substituted bullet glyph in the third real observation. The second observation's quote spans all existed, but its evidence structure still violated the contract. No validator was weakened and no invalid draft was released.

The final set is one actual retrieval packet plus five **fictional software fixtures, not GST law**. The actual packet was retrieved once and held fixed for three model observations; this is not three fresh Pinecone workflows. Repetitions are separate requests with no automatic retries. The first observation reuses the final smoke's answer; the evaluator makes at most 17 additional requests. Tests check status, flags, structure and quotation existence, not whether every claim is logically entailed or legally correct. This is a development set used to revise the prompt, not a held-out benchmark.

## Why was a second prompt revision needed?

The first new prompt passed 14/18 under its original rubric. It encouraged separate evidence items for separate spans, but the validator permits each citation ID only once per claim. Three table/bullet outputs followed that instruction and were rejected. One real answer substituted a visually similar bullet. Another response set `firm_opinion` without firm evidence; adding an unsupported-flag check reduces that first round to 13/18 under the final rubric.

The second prompt removed the contradictory instruction, explained atomic claims and citation uniqueness, warned about glyph substitution and restricted the firm-opinion flag. Table/bullet behavior improved to 3/3 and the unsupported firm flag did not recur in this small sample. The real-case result was worse, 1/3 versus 2/3 in the first round, so the overall count must not be presented as proof of a general reliability gain. Context packing and prompting changed together relative to the original trace; no clean causal prompt-only A/B result is claimed.

Round reports: `edge_eval_20261027T112246747416Z.json` and `edge_eval_20261027T112726399948Z.json` under ignored `data/app/generation/`. Raw source-bearing artifacts are local. See [the local comparison, exact model input and unapproved outputs](<C:/Users/madha/Documents/ChatGPT/gstrag/output/prompt_context_20261027/RESULTS.md>).

## Relevant code

- `src/gst_rag/generation.py`: stricter prompt; output schema and `validate_answer()` are unchanged.
- `src/gst_rag/notifications.py`: conservative context-selection audit and opt-in whole-chunk packing.
- `src/gst_rag/service.py`: application uses the new context policy; checked notification keys remain private.
- `frontend/src/App.tsx` / `types.ts`: admin-only omitted-notification notice.
- `scripts/live_gemini_smoke.py`: allowlisted usage metadata captured even when later validation fails; default smoke still caps at two calls.
- `scripts/evaluate_gemini_edges.py`: bounded, repeatable six-case live development check; rejects a seed from a different prompt version.

Regression tests cover whole-chunk budget behavior, notification chains and explicit topics, unknown-scope fallback, source access, unchanged rejection of flattened tables and substituted bullets, and the admin notice. Final backend regression: **389 tests passed in 159.065 seconds**. **90 frontend tests passed** in 62.53 seconds with one worker and a 15-second per-test budget; the production build passed. Earlier frontend runs hit several five-second timeouts while live/model, Python and build work overlapped. The first new notice test also mocked detail loading rather than the inbox used at startup; that fixture was corrected. Assertions were not removed. No browser visual QA was performed for this small admin notice.

```powershell
# Explicit local trace, at most two Gemini calls.
./.venv/Scripts/python.exe scripts/live_gemini_smoke.py --allow-public-corpus --trace

# Use the resulting report with the SAME current prompt. At most 17 new calls.
./.venv/Scripts/python.exe scripts/evaluate_gemini_edges.py data/app/generation/live_smoke_20261027T112553445799Z.json
```

## What the result means

A better prompt helped with several edge cases, and fixing context packing preserved the missing definition. It did **not** solve structured quotation reliability on the real chapter. The next targeted experiment should reduce free-form evidence copying, for example by letting the model select server-defined evidence spans and having the server attach the original text. That is a proposed next step, not implemented here. Mandatory validation and admin review remain necessary.

Interview wording: “I tested the prompt rather than assuming it solved the issue. Six cases repeated three times gave 16/18 passes, but only one of three real-book outputs satisfied the strict contract. I retained the failures and found that prompting alone was insufficient. Context packing was repaired separately; invalid outputs stayed private.”
