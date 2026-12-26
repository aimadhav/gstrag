# Gemini, prompts and grounding

A model response must clear several distinct stages. Transport confirms the API returned a response. Provider schema controls the rough shape. Strict local parsing checks the contract. Citation validation checks source identity, type and quote occurrence. Grounding checks whether cited evidence supports the claims. Delivery evaluates remaining risk and current authorization.

The basic Gemini request worked. The real structured request initially failed HTTP 400 because the provider rejected the nested schema shape. Separating the provider schema from the stricter local validator fixed that request class without weakening local checks. Subsequent live tests still surfaced quote flattening, duplicate citations and a changed glyph. The tested 3.7 variant accepted the corrected schema but timed out on the real-evidence request. Describe these as historical observations.

A fictional source says “The exception applies only when A and B are present.” A draft claims it applies whenever A is present and quotes the exact sentence. The citation and quote can pass while the claimed rule fails support. Ask how the second pass checks every claim and how the server handles failed or unavailable checks. Gemini uses the evidence packet, and citations resolve from backend metadata instead of model-generated PDF URLs.

Notification applicability also needs effective dates and supporting conditions. A date can be irrelevant to a definition and essential to a transaction question. The API can request clarification without a dedicated upfront multi-choice classifier. See [the Gemini repair](90_project_notes/BACKEND_08_GEMINI_LIVE_CHECK.md), [failed live trace](90_project_notes/BACKEND_09_PIPELINE_TRACE.md) and [context and prompt evaluation](90_project_notes/BACKEND_10_PROMPT_CONTEXT_EVAL.md).

## Practice questions

### Q033 Why structured output instead of free text?

**Answer.** The model returns claim sections, source IDs, exact support quotes, limitations, flags and clarification state. A strict local model then validates the response and the server renders the public text. That makes unknown fields, invalid citations and inconsistent statuses rejectable before release. Structured output does not establish semantic truth: a well-formed claim can still misuse a real quote. A separate grounding pass and exceptional review address part of that remaining risk.

**If pressed.** Why not let the model supply PDF URLs and page numbers directly?

### Q034 What was wrong with the Gemini schema?

**Answer.** A simple request succeeded while the application's nested constrained schema failed. The diagnosis isolated nested maxItems combinations in the provider grammar. The fix simplified that wire schema while preserving the full local Pydantic limits and source checks. That separated provider decoding constraints from application validation rather than deleting validation to make the request work. The saved real retrieval smoke then passed the workflow checks under the configured default model.

**If pressed.** How would you tell schema rejection apart from an invalid API key or quota failure?

### Q035 Why keep the configured 3.5 model instead of the tested 3.7 variant?

**Answer.** The decision followed observed integration behavior rather than a general quality ranking. The configured 3.5 default produced a validated real-evidence draft. The tested 3.7 variant accepted the simplified schema on a fictional probe but was very slow and timed out on real evidence. That is a dated observation on this account, not a universal comparison or a current model-availability claim. A provider change needs repeated checks with the same evidence and acceptance criteria.

**If pressed.** Why would changing several prompt, model and retrieval settings together weaken the conclusion?

### Q036 Is a better prompt enough to cover edge cases?

**Answer.** No. Prompt revisions helped some synthetic quote cases, but could not recover a definition cut out of context or establish missing notification coverage. An earlier experiment passed 16 of 18 observations while only one of three real-book responses met its strict contract. Later handling of cosmetic markers and distinct same-source spans repaired specific false rejections. I would distinguish context, schema and model behavior, then test each change rather than claiming a long prompt solved hallucinations.

**If pressed.** When would server-defined evidence spans be safer than asking a model to copy long quotations?

### Q037 How do citations get their PDF and page references?

**Answer.** The server assigns source IDs to retrieved passages and retains document identity, source type, source references and pages. The model can cite only those IDs and quote their content. The server resolves approved references into source names and page spans; admin-only routes supply protected PDFs. This avoids trusting model-generated paths or links. Page provenance can remain a multi-page span inherited from an element, so I do not claim word-level page attribution.

**If pressed.** How do source references that restart in each PDF avoid colliding?

### Q038 What does exact-quote validation catch and miss?

**Answer.** It catches invented source IDs, wrong-section source types and support quotations that do not exist in the supplied excerpt under the allowed normalization. It cannot prove that the claim follows from the quote, that an omitted exception does not apply, or that a newer notification is absent. Multiple distinct quotes from one source are allowed; identical source/normalized-quote duplicates are rejected. A real quote attached to a wrong conclusion is precisely why entailment needs a separate check.

**If pressed.** Give a quote that mentions a topic but fails to support the conclusion attached to it.

### Q039 Why normalize cosmetic bullets but not substantive text?

**Answer.** A model sometimes replaced a checkbox-style marker with a visually similar glyph, causing a false rejection without changing the words. The repair only normalizes a narrow set of line-start markers alongside established Unicode/whitespace handling. It preserves figures, dates, negation and table punctuation. Flattening two Markdown cells into a claimed contiguous sentence still fails. The boundary is intentional: formatting tolerance must not become permission to rewrite legal support.

**If pressed.** Which regression would prove that changing a rate or removing "not" still fails?

### Q040 Can the grounding model approve a wrong answer?

**Answer.** Yes. The verifier is a fallible model, and using the same model family can create correlated errors. It checks support for every expected claim ID, relevance, missing facts, conflicts and opinion use, but that is not independent legal review. The server still enforces schema, citation, access and hard-risk rules. A golden set with source-reviewed correctness labels and targeted adversarial cases is needed to measure false releases, not just successful model calls.

**If pressed.** Why is replacing a missing verifier response with a default "pass" unacceptable?

### Q041 Why have a separate notification lane?

**Answer.** A later amendment can be legally important without appearing in the most similar top-K book passages. The app separately considers reviewed notification metadata, effective dates, topics and links before packing context. In the small development experiment, date controls excluded future-effective material that ordinary retrieval included in several scenarios. This demonstrates date-selection behavior on loaded records, not a complete legal update engine or a finding that the current corpus represents today's law.

**If pressed.** Could a semantically close notification still be irrelevant to the user's transaction?

### Q042 What happens when a transaction date is missing?

**Answer.** Null stays unknown; the system does not silently substitute today. Pure conceptual answers can still be supported without a transaction date, while transaction applicability may need clarification. The UI no longer forces users through a calendar or topic dropdown. Unknown nonconceptual scope can broaden notification candidates. These are explicit heuristics with review/clarification limits, not a guaranteed legal question classifier.

**If pressed.** Why would requiring a date for every definition create unnecessary friction and review holds?

### Q043 Do you automatically know which notification overrides a book?

**Answer.** Not comprehensively. The implementation has reviewed links, selected effective-date metadata and conflict checks for a small historical corpus. It cannot prove that every amendment, exception, corrigendum or relevant series is present. Book edition dates, issue dates and effective dates are distinct. I would escalate unresolved applicability rather than equating "latest retrieved document" with controlling law. Completing this part needs broader source coverage, explicit amendment relationships and domain review.

**If pressed.** What is the difference between detecting an update and verifying legal precedence?

### Q044 Why can conceptual context omit some notifications?

**Answer.** Reserving every broadly scoped clause once crowded a definition out of the token budget. Clear conceptual questions can omit unrelated clauses from model context while retaining considered/omitted identities in the private audit. Positive topic/reference signals still select matching material. That improves usable evidence but creates a scope risk: omission is not proof that no amendment applies. This heuristic needs independent questions and false-omission evaluation before stronger claims are justified.

**If pressed.** How would you design a test containing a subtle but relevant amendment the heuristic might miss?
