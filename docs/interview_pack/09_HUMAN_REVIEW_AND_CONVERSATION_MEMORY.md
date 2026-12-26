# Human review and conversation memory

The original system held drafts for review by default. The updated policy routes routine supported answers through structured validation, a separate grounding check, local output checks and final permission checks. Missing user facts can lead to clarification. Ordinary insufficient evidence can produce a safe result. Retained warning reasons can hold a draft for a private decision, including unresolved conflicts or high-consequence advice.

Customer polling sees a public status. Admin can inspect the packet and draft, save edits, approve with valid citations, refuse, request clarification or reprocess. Revision checks prevent stale writes. Approval is an explicit transition and records the release type. A user may close a tab and return later because the result is persisted.

A standalone request like “What about its exception?” needs the earlier referent. The worker uses up to three ancestor exchanges under ownership, retention and current plan. Context helps interpret the question. New legal claims still need newly retrieved evidence. Long threads can lose an old referent. A future fact summary would need privacy and plan-aware provenance, plus tests for topic switches and contradictory facts.

**Policy tuning.** Measure false releases separately from false holds. A false hold delays a routine answer and loads the inbox. A false release is more serious when it offers unsupported compliance action. Compare rates on a fixed scenario set before loosening rules. See [selective review](90_project_notes/BACKEND_12_SELECTIVE_REVIEW.md) and [follow-up and latency findings](90_project_notes/BACKEND_13_RERANKING_AND_CONVERSATIONS.md).

## Practice questions

### Q065 How can a follow up understand "the first type"?

**Answer.** A parent ID keeps the thread connected. The worker adds up to three earlier user questions to the retrieval query and supplies bounded earlier turns to drafting and grounding. A recorded follow up asking for an example of the first type used the preceding composite-versus-mixed discussion and answered automatically. This is direct context reuse, not a separate LLM query rewriter. Fresh retrieved evidence is still required for the new legal claims.

**If pressed.** Why did storing only parent_query_id fail to provide meaningful conversational understanding?

### Q066 What are the history limits?

**Answer.** The implementation follows at most three ancestors. User text is capped at 600 characters, permitted earlier answer text at 800, and clarification prompts at 500. These caps bound prompt growth but can lose details; unlimited follow-up creation does not mean unlimited model memory. Older facts may need restating. A rolling summary would be a future evaluated feature with provenance and correction rules, not a free replacement for exact conversation state.

**If pressed.** What failure occurs if an important transaction date falls outside the retained/truncated context?

### Q067 Why not treat the previous assistant answer as another source?

**Answer.** A previous answer can be wrong, outdated or based on now-inaccessible material. Promoting it into evidence compounds errors and creates a path around source permissions. Earlier turns are only topic/fact context; the prompt explicitly requires fresh excerpt support. Old source markers are stripped because S1 in one retrieval packet is not S1 in the next. That policy reduces risk but still needs tests for long-thread ambiguity and prompt injection.

**If pressed.** Could a user-stated fact be useful context without being proof of a legal rule?

### Q068 How would you improve retrieval for complex follow ups?

**Answer.** A proposed rewriter could produce a standalone question from recent turns, preserving dates, entities and unresolved alternatives. It should be judged against labelled follow-up intents and compared with the present concatenation baseline. Costs include another model call, latency, mistaken assumptions and leakage from old Pro answers. If I added a summary, I would separate user facts from generated conclusions and reapply current permissions before using either.

**If pressed.** How would you detect that a rewrite silently changed "before" to "after" an effective date?
