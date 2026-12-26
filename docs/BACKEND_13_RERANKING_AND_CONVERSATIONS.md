# Reranking, conversations and exceptional review

Implemented and checked locally on 27 October 2026. This supersedes the routing and inbox limitations in BACKEND_12; earlier reports describe their own snapshots.

## Beginner explanation: what was wrong?

Imagine asking a librarian about composite supply. Our vector search found a shelf of related passages, but we used their similarity order directly. We now ask a reranker to read the question alongside each candidate and put the most relevant ones first. An embedding finds candidates cheaply; a reranker compares the actual question/passage pair more closely. Neither step proves an answer is correct.

There were three other independent bugs or limitations:

| Before | After | Main code |
|---|---|---|
| No reranker after vector search | Jina reranks permitted book candidates before context packing | `rerank.py`, `service.py` |
| Admin endpoint returned pending reviews only | All-conversation scope includes answered, queued, processing, clarification, refused and pending messages | `api.py`, `store.py`, `App.tsx` |
| A follow-up had a parent ID but the model never saw earlier turns | Retrieval gets earlier user questions; drafting and checking get bounded prior turns | `store.py`, `service.py`, `generation.py` |
| Routine uncertainty and missing facts could fill the admin queue | Grounded answers are automatic; missing facts ask the user; ordinary evidence failures return a safe message | `quality.py`, `generation.py`, `store.py` |
| First query imported Transformers and its heavyweight dependencies for token counting | Load the same cached tokenizer JSON through `tokenizers`; prewarm retrieval in the worker | `token_budget.py`, `service.py` |
| No recorded breakdown of response time | Admin can inspect embedding, search, rerank, generation, grounding, queue and worker timings | `service.py`, `generation.py`, `App.tsx` |

For example, after “Explain how composite supply differs from mixed supply”, the follow-up “Give me one simple example of the first type” now carries the earlier topic into retrieval and generation. It does not treat the previous answer as a legal source: the new answer still needs fresh retrieved citations.

## Actual retrieval flow

```text
Current database plan + question + up to three earlier user questions
  -> Jina question embedding
  -> Pinecone search in allowed namespaces
  -> separate book candidates from notification checking
  -> Jina reranker: at most 24 permitted book candidates, keep up to 8
  -> reserve selected notification clauses and pack complete book chunks
  -> Gemini structured draft
  -> local schema / source / quote checks
  -> separate Gemini claim-grounding pass for potentially automatic answers
  -> server routing and final transactional access check
```

The Pinecone adapter currently requests up to ten hits per allowed namespace, so the 24-candidate cap is an upper bound, not a promise that every query has 24 candidates. Notifications keep their own existing applicability/context selection; the reranker cannot discard a required notification. Reranking does not complete the amendment chain or establish current law.

`GST_RERANKER=jina` is the local-config default; `GST_RERANKER=off` disables it. `JINA_RERANKER_MODEL=jina-reranker-v3.5` and the existing `JINA_API_KEY` configure the provider. The request has a five-second connect and eight-second read timeout. A failed or malformed response preserves vector order and records `fallback` privately. This is best-effort relevance improvement, not a hard total-duration guarantee.

The 64-entry in-memory LRU cache is keyed by model, question, ordered passage texts and requested count. Cached indexes are applied only to the current permitted candidates, never to saved records from another user's plan. No reranking score is used as an approval-confidence threshold. Provider contract: [Jina reranker](https://jina.ai/reranker/).

## What needs a person now?

| Result | User experience |
|---|---|
| Supported routine explanation; source validation and grounding pass; no hard risk | Answer ready automatically |
| Ordinary essential facts missing | Clarification question; user replies in the same conversation |
| Ordinary no-evidence, insufficient-evidence or failed support/relevance result | Safe message without the unverified draft |
| Conflict, explicit/confirmed firm opinion, penalties, deadlines, liability or consequential compliance advice | Private admin review |
| Invalid citations/schema, truncated cited support, failed grounding service or retrieval/generation service failure | Private exception for admin investigation/reprocessing |
| Exact greeting or thanks | Fixed local reply, no retrieval or Gemini call |

Tentative draft flags such as uncertainty can be rechecked; they do not automatically become permanent manual holds. Explicit author opinion and actual conflicts remain protected. A number or percentage alone no longer makes an otherwise supported explanation high risk. This is a small explicit heuristic plus a model grounding check, not a trained legal-risk classifier, calibrated confidence model or implemented NeMo deployment.

Safe clarification/refusal is not publication of an answer. The store checks canonical clarification text or fixed refusal text and never releases the private draft in those routes. Automatic substantive answers still require validated source-backed claims, full verifier coverage, current policy and plan checks. Old pending messages are preserved; this change does not retroactively approve them.

## Conversation and admin details

Users can keep adding follow-ups. Each new model request includes at most three ancestor question/reply pairs: user messages are capped at 600 characters, permitted prior answers at 800, and clarification prompts at 500. This bounds context growth; it is not unlimited model memory or a summarization system. Older details may need restating. Earlier source markers are removed because citation IDs belong to the new retrieval packet.

Ownership, expiry and current plan apply before constructing that history. A previously approved Pro answer stays visible after downgrade, but its firm-book answer text is excluded from subsequent Plus model context. Earlier user questions can still supply topic/fact context. A clarification prompt is retained so a short reply such as “yes” has a referent.

Admin starts in **All conversations**, groups messages by conversation, displays researcher usernames, supports search/status/evidence filters and fetches all API pages. **Needs admin review** remains a separate scope. The default API `/admin/reviews` still returns pending messages for existing clients; `?scope=all` requests all active messages. Retention remains 30 days.

Completed replies are read-only; approved content comes from the released answer, including admin edits, rather than an obsolete draft. Review actions only appear for pending cases. Refresh runs every five seconds and pauses while edits or actions are in progress. Researcher polling is two seconds during processing, five seconds during review, and fifteen seconds otherwise. This remains HTTP polling, not token streaming or WebSockets.

After a development hot update, reload the browser and sign in once: React can preserve an instance of the old API client even after the new scope selector appears.

## Measured local results

The actual five-case check went through the running Vite `/api` proxy, real local logins, Jina, Pinecone and Gemini. No admin approved any of these fresh drafts.

| Case | Observed result | Elapsed |
|---|---|---:|
| `Hello!` | Automatic local greeting | 1.02 s |
| Composite-versus-mixed conceptual question | Automatic answer; grounding passed | 11.31 s |
| “Give me one simple example of the first type” | Automatic answer; two prior turns supplied; grounding passed | 11.24 s |
| Two unspecified items sold together | Conditional explanation with explicit missing-facts limitation; no transaction classification | 10.28 s |
| Penalty for incorrect classification | Pending admin review; insufficient evidence hidden | 6.31 s |

The vague-items case did **not** request clarification in this live sample: it explained the supported criteria and disclosed the missing facts. Do not claim every ambiguous question produces a clarification. Separate synthetic tests exercise actual automatic clarification and safe refusal routes.

The conceptual answer's worker breakdown was embedding **3.141 s**, Pinecone **0.875 s**, reranking **0.812 s**, generation **3.718 s**, grounding **1.938 s**, queue **0.069 s**, and worker total **10.610 s**. Its retrieval total was **4.844 s**; stage subtotals are nested, so do not add retrieval total to its component stages. Client elapsed includes polling and request overhead. The follow-up rerank took **0.500 s**.

An earlier cold query took about 85 seconds without stage instrumentation. A separate one-run local comparison loaded the lightweight tokenizer in **1.141 s**, while importing/loading the original Transformers path took **116.844 s**. Token IDs and offsets matched for **151 samples**: all 149 active corpus records and two questions. These are single-machine observations under changing load, not a controlled speedup benchmark or production latency promise. The new lightweight module avoids the expensive Transformers import in chat retrieval; ingestion can still use its existing libraries.

Admin's all-message endpoint returned **15/15 active database messages**, versus **9 pending**. Browser inspection showed **13 conversations / 15 messages**, the follow-up grouped with its first question, and an automatic released answer marked **READ ONLY**. Customer results contained no admin PDF URLs. PDFs remain admin-only.

Local evidence: `tmp/chat-flow-live-results.json`, `tmp/chat-flow-live-log.txt`, and `output/browser-flow/admin-all-conversations.png` (ignored, not committed). These are workflow observations; no reranker relevance improvement or legal-answer accuracy score has been established by this small check. A fixed, labelled query set comparing vector-only versus reranked retrieval is still needed before claiming a measured ranking gain.

## Verification and interview answer

The complete backend suite passed **434 tests** in 148.235 seconds, and **95 frontend tests** passed with one worker; the production build passed. After the final no-evidence routing and display-text refinements, **28 focused routing tests** and **68 generation tests** passed again. Coverage includes corrupt rerank indexes/scores, exact cache reuse, current-candidate mapping, Plus isolation, mandatory notifications, provider fallback, history ownership/expiry/downgrade, clarification memory, all-status pagination, read-only released content and preserving unsaved edits.

An honest interview explanation:

> I separate candidate retrieval, reranking, grounding and delivery. Pinecone finds passages within the user's allowed namespaces, then Jina reranks book candidates. Notifications retain a separate amendment-check path. The server validates citations and asks Gemini to check every claim before releasing ordinary answers. Exceptional cases stay private for an admin. Follow-ups carry a bounded context window without promoting old answers to legal evidence. I measured the slow stages and removed heavyweight tokenizer startup from chat. Live conceptual and follow-up requests took about eleven seconds on my machine; I have not yet measured ranking gains on a frozen evaluation set.
