# Privacy, authentication and access control

JWT authentication gives the server a signed identity. Current database role and plan determine what the caller may do. Namespace selection follows the plan on the server. All firm-book content stays Pro-only. Authorization is checked at multiple stages because time can pass between enqueue, retrieval, generation and release.

A Pro user may read an old approved answer after downgrading within retention. A new Plus request cannot replay that restricted answer or hidden evidence into its model input. A pending Pro draft cannot be newly released under stale Pro entitlement. The public response exposes source/page metadata, while admin PDF endpoints enforce their own authorization.

The local masking pass recognizes supported PAN/GSTIN-style patterns plus supported Aadhaar, email and Indian-mobile formats. It handles specified normalization and separator variants. It runs before new question storage and again at covered provider boundaries, including reused history, sanitized evidence and evaluation adapters. These are format-based protections with false positive/negative possibilities. The original PDFs and prior storage are outside the scope of a new-question masking pass. Firm excerpts have a separate generation opt-in.

**Interview drill.** Draw every place sensitive text could cross a boundary. Include question storage, query embeddings, rerank request, generation/grounding, displayed output, and traces. Explain which boundary owns the control and what a transport fixture should assert. See [privacy and assurance](90_project_notes/BACKEND_14_ASSURANCE_AND_PRIVACY.md) and [API foundation](90_project_notes/BACKEND_01_FASTAPI_SQLITE.md).

## Practice questions

### Q045 How do PAN and GSTIN avoid reaching Gemini?

**Answer.** Supported identifier formats are recognized and masked locally before a new question is persisted. The same masking is applied to legacy history and outbound text boundaries for embeddings, reranking, drafting, grounding and evaluation. For example, synthetic tax identifiers become typed redaction placeholders, not reversible tokens. The model does not decide whether to redact after receiving the number. Tests inspect fake transport payloads and verify that the original supported identifiers are absent.

**If pressed.** Which provider would still receive the number if masking happened only immediately before Gemini?

### Q046 Is this a complete PII detector?

**Answer.** No. It recognizes supported PAN/GSTIN forms and common Aadhaar, email and Indian-mobile patterns, including several separators and Unicode variations. It is not a universal recognizer for names, addresses, bank details, encodings or all obfuscations, and pattern matches can be false positives. Original PDFs and older stored content were not bulk-rewritten. I would extend coverage using a threat model and labelled examples, not promise zero sensitive-data leakage from a regex suite.

**If pressed.** Why can an identifier detector be intentionally broader than an identity validator?

### Q047 Why mask again at provider adapters?

**Answer.** A request can reach an adapter through a script or evaluator rather than the main HTTP flow. Rechecking outbound question, history and excerpt text provides defense in depth at that boundary. The sanitized excerpts are also the ones used for quote validation, avoiding a mismatch between what the model saw and what the validator checks. Internal source identities must remain stable. A future expansion should test both privacy leakage and accidental corruption of useful evidence.

**If pressed.** How do you prove that no raw identifier entered a mocked embedding request or its cache input?

### Q048 Why metadata-only observability?

**Answer.** Full prompts and excerpts help debugging but export private content to another system with its own access and retention policies. This implementation traces stage names, opaque IDs, plan, timings, statuses and usage; it excludes question, history, excerpts and answer bodies. A sanitizer is an additional boundary. That means some wording failures need local inspection. Consent, sampling, masking and a retention policy would be required before adding richer remote diagnostic content.

**If pressed.** Does masking a PAN authorize exporting a proprietary book excerpt?

### Q049 What does NeMo do in this application?

**Answer.** The actual NeMo runtime loads packaged Colang/YAML policies and executes registered local Python actions for input and output checks. The rules cover explicit bypass/private-information requests, some obvious off-domain patterns, recognized identifiers and forbidden links. There is no moderation model call on every question. This is a policy-execution integration, not a trained universal jailbreak detector. Rule coverage is limited by the patterns and tests I authored. [R4]

**If pressed.** Why not use plain Python rules if those rules make the actual decisions?

### Q050 Why add NeMo instead of claiming regex checks are enough?

**Answer.** The project explicitly includes NeMo to organize input/output policies at clear pipeline boundaries and demonstrate execution and failure handling. Plain Python would be simpler if those policies were all that was required. NeMo does not make the same rules intrinsically more accurate. A model-based safety layer would be a separate evaluated addition. I would defend the integration's organization and tests while being honest about its dependency and maintenance cost.

**If pressed.** How would you measure whether model moderation adds enough coverage to justify its latency?

### Q051 Does every uncertain answer require an admin?

**Answer.** No. Ordinary supported explanations can be released after the required source/quality checks. Missing facts can produce a clarification; ordinary unsupported evidence can produce a safe message. Source conflicts, explicit/confirmed opinion, consequential advice and failed required checks remain private exceptions. Some tentative model flags are rechecked rather than treated as permanent holds. This is server routing, not a user-selectable bypass, and its false holds and false releases still need a broader benchmark.

**If pressed.** Why are refusal, clarification and human review three different outcomes?

### Q052 What if NeMo is unavailable or blocks an otherwise valid answer?

**Answer.** A configured unavailable input guard keeps the request private; a blocked input gets a fixed safe response before evidence retrieval. A blocked/unavailable output overrides an otherwise automatic route. The local safe-response path should not wait for cloud-index initialization, which a background regression now checks. Unavailable telemetry is different: it must not block answer delivery. These failure policies depend on each component's authority, not a blanket "always fail open" rule.

**If pressed.** Could an overly broad rule create a denial of service for legitimate questions?

### Q053 How does authentication work?

**Answer.** Accounts are admin-created, passwords use the configured Argon2 password hasher, and login returns a short-lived signed JWT. The token identifies the account; the backend checks signature, issuer, audience and expiry, then looks up the current user. The default lifetime is 30 minutes. A JWT is signed, not encrypted, so it should not carry secrets. Public signup, SSO, refresh-token rotation and a production abuse/rate-limit system are not implemented.

**If pressed.** How is rejecting an unknown username made less obviously different from rejecting a wrong password?

### Q054 Why not trust the plan inside the JWT?

**Answer.** A signed token can remain valid after an admin downgrades or disables the account. The token's plan is a snapshot, so current database role/plan controls new access. The worker rechecks at claim time, before optional generation and at final commit. If entitlement changes during work, the stale result is discarded/requeued rather than released. That is a deliberate extra database dependency in return for clearer revocation behavior.

**If pressed.** Which race would remain if you checked the plan only at HTTP request time?

### Q055 What happens to earlier Pro answers after downgrade?

**Answer.** The agreed product policy keeps already released answers readable within their retention window. New retrieval uses Plus access. When constructing model history, a prior answer relying on firm-book citations is excluded after downgrade, while earlier user questions can remain topic/fact context. This balances historical readability and new-source restrictions; it is not retroactive revocation of every fact the user has already seen. Old answer visibility is a product decision, not a JWT bug.

**If pressed.** What extra taint policy would you need if users pasted old proprietary answers into new questions?

### Q056 How do you prevent one user from reading another conversation?

**Answer.** Researcher query/list access is owner-bound, and a follow-up parent must belong to that user and remain live. Admin routes check the current role. Source PDFs are admin-only; public citations expose names/pages without download links or private excerpts. Strict request models reject extra delivery/namespace fields. These controls are backed by API tests. They do not protect against a malicious trusted administrator, an exposed server secret, or an XSS compromise of an active user session.

**If pressed.** Why is guessing an opaque UUID not the security boundary?
