# Cross-topic interview questions and follow-ups

Each prompt below has a short answer and a deeper follow-up. Rehearse with the answer hidden. For implementation detail, open the corresponding chapter from the start page. For hard numerical claims, use the results chapter. The question bank derives from the existing interview guide and includes updates for RRF and the prepared hosting layout.

## Practice questions

### Q001 What problem does Bharat GST solve?

**Answer.** It helps a researcher locate and understand evidence in maintained GST documents. It combines a source-backed answer with access restrictions and an escalation path when the answer needs judgment. The important constraint is that the system must not turn a plausible summary into a claim of verified current law. Its present scope is a small audited corpus, not all GST topics. I would demonstrate an answerable concept and an unanswerable case to make that boundary visible.

**If pressed.** Which user action became easier, and what user benefit have you not measured?

### Q002 Why build a regulated-domain project rather than a generic chatbot?

**Answer.** The domain makes requirements concrete: editions and effective dates matter, source permissions differ, and incorrect conclusions can be consequential. That forces explicit engineering decisions about evidence, private drafts and escalation. It does not make the system legally compliant merely because it has guardrails. The project demonstrates those controls and their limitations; it does not claim independent professional validation or real business outcomes.

**If pressed.** Which controls would still be useful in a nonlegal assistant?

### Q003 Why Plus and Pro instead of unrestricted retrieval?

**Answer.** The source policy distinguishes common ICAI/notification material from the firm book. Plus can retrieve only the former; Pro adds the latter, including its opinions. Subscription plans are manually assigned, without payment processing. Namespaces and metadata make the source partition explicit, but backend authorization chooses the partition. A UI dropdown is not an authorization boundary, and an admin's source classification remains a trusted human decision.

**If pressed.** Could a malicious or careless admin misclassify a newly uploaded source?

### Q004 What exactly is complete?

**Answer.** The local application connects ingestion controls, permitted retrieval/reranking, structured Gemini answers, bounded follow ups and asynchronous review. NeMo policies and supported-identifier masking run in the application; RAGAS runs separately; Langfuse instrumentation awaits cloud verification. The notification history, independent answer benchmark, large red-team suite, provider prompt-cache strategy and hosted rollout remain incomplete. I can defend implemented controls without claiming that the production capstone has been passed.

**If pressed.** Distinguish a missing capability from a different provider or framework.

### Q005 Why RAG instead of asking Gemini directly?

**Answer.** RAG selects evidence from the maintained corpus, makes citations inspectable and applies plan restrictions before generation. It also lets source updates be published without retraining the generator. It introduces its own failure points: the parser may lose an exception, retrieval may miss it, or the generator may misuse it. RAG narrows the evidence boundary; it does not guarantee that the answer is correct or up to date.

**If pressed.** Can an answer be fluent and wrong even when every cited document exists?

### Q006 Why not fine tune the model on the book?

**Answer.** This project needs changing sources, page references and plan-specific evidence access. Fine tuning alone does not provide reliable document-level revocation or citation provenance. It could later help a stable formatting or classification task, but I would evaluate that separately. Retrieval is the simpler mechanism for evidence selection here. I have not trained a domain model and would not claim that fine tuning inherently eliminates hallucinations or makes source permissions safe.

**If pressed.** What measurable behavior would justify fine tuning in a future version?

### Q007 How would you diagnose a wrong answer?

**Answer.** Check the original PDF, then the parse, chunks, permitted candidate set, ranked results, packed context, draft and final route in that order. If the exception is missing from the parse, changing the prompt cannot restore it. If it is in candidates but not context, inspect ranking and packing. If it is present and the answer ignores it, inspect generation and verification. Change the stage that lost information, then add a targeted regression.

**If pressed.** Give an example where adding more context made an answer worse.

### Q008 What is the difference between faithfulness and correctness?

**Answer.** Faithfulness asks whether the answer follows the supplied context. Correctness asks whether it gives the right answer to the actual question under the applicable facts and law. A summary can faithfully repeat an outdated book and still be wrong for a transaction. A response can also quote real text while reaching an unsupported conclusion. That is why source validation, grounding, completeness and legal freshness are different concerns, not interchangeable accuracy scores.

**If pressed.** What does a high RAGAS faithfulness score fail to establish?

### Q009 Why Docling over pdfplumber or a plain extractor?

**Answer.** I needed element structure, heading context, tables and source/page provenance, not only a text string. Docling supplied a useful representation for those needs. Plain extraction is simpler for clean linear documents and can be a diagnostic baseline, but it was not the agreed main pipeline. Docling still made errors: repeated headers became headings and an image-only diagram needed a source-bound reviewed transcription. Tool capability is not proof of correct extraction on every page. [R1]

**If pressed.** How would you choose between OCR, text extraction and visual retrieval for a new PDF?

### Q010 What actual parsing failures did you repair?

**Answer.** The audits found ambiguous numbering, running headers, a reading-order problem, footnote ownership issues and a missing diagram. Repairs used conservative furniture detection and a reviewed outline/transcription bound to source and parse checksums. I checked ownership of actual source references rather than trusting a cleaner-looking Markdown export. The ICAI audit checked 98 canonical references. These are reviewed repairs for known layouts, not a universal automatic hierarchy detector.

**If pressed.** How do you prevent a repair for one edition from silently modifying another edition?

### Q011 How do you handle tables and multi-page elements?

**Answer.** Preserve a coherent source element and its page/item anchors, then inspect whether serialization retains conditions and qualifiers. A notification insertion may continue over a page boundary; splitting only by page can separate the rule from its conditions. Conversely, a split chunk can inherit a broad page span from one multi-page element. I expose that provenance honestly and do not claim word-level page localization that the implementation has not established.

**If pressed.** Why can joining two table cells change the meaning of a purported quotation?

### Q012 Why not extract case title, facts, issue, ruling and firm opinion into a schema?

**Answer.** The accepted scope preserves case discussions in source order without forcing that schema. Legal discussions can mix facts, commentary and quoted rulings, and a field extractor could omit qualifications while appearing more structured. Headings and source provenance are sufficient for this version. A case schema would be a separate extraction task with labels, completeness checks and review, not something to add because those labels look useful in an architecture diagram.

**If pressed.** When would explicit case structuring provide enough retrieval or UX benefit to justify it?

### Q013 Which chunking methods did you compare?

**Answer.** Fixed-size windows were the baseline. Hierarchical chunks followed document structure. Docling hybrid chunks combined structure with token-aware splitting and compatible merging. The comparison held source content, tokenizer, heading prefixes, embedding model and retrieval settings consistent. It measured labelled evidence in both top-K results and the final context budget. Hybrid chunking here is not embedding-distance semantic splitting, and it is not hybrid keyword/vector search. [R1]

**If pressed.** What would an embedding-similarity splitter add, and what might it accidentally separate?

### Q014 Why use roughly 512-token chunks and a 2,048-token context budget?

**Answer.** They are controlled engineering settings for a small experiment and manageable evidence payloads, not proven optimal constants. Smaller passages can improve specificity but separate conditions; larger ones can dilute matches and crowd out other evidence. The live app packs complete book chunks under its retrieved-context budget and may skip a chunk that will not fit. Total model input also includes instructions, the question and history, so 2,048 is not the model's full context window.

**If pressed.** How would you compare 256, 512 and 1,024 tokens without giving one method more total evidence?

### Q015 Did hybrid chunking win?

**Answer.** It was the provisional candidate based on development coverage, not a universal winner. On 18 answerable development questions it achieved full evidence recall at five, versus 97.22 percent for fixed windows and 87.50 for hierarchical chunks. On the frozen nine answerable held-out questions, all methods had complete context evidence. Hierarchical had the highest recorded MRR@10. I would report that tie and ranking difference instead of saying hybrid achieved perfect chatbot accuracy.

**If pressed.** Why was the unsupported held-out question excluded from retrieval recall?

### Q016 When would you prefer a different chunker?

**Answer.** Use fixed windows as a cheap baseline or when source structure is unreliable. Prefer hierarchical units when small precise elements and their provenance are already coherent. Consider semantic boundaries when topic shifts are poorly expressed by headings, but validate that exceptions stay attached. I would choose using evidence completeness, ranking, context consumption and latency on a new labelled set. The right answer depends on document layout and query distribution, not the chunker's name.

**If pressed.** Why should chunk count alone never decide the winner?

### Q017 What is parent-child retrieval and do you use it?

**Answer.** The idea is to retrieve a specific child and optionally attach its broader section context. I evaluated child-only, neighbouring and parent expansion separately from chunking. The initial hybrid child-only context already covered the labelled evidence; parent expansion did not demonstrate a coverage improvement. The live chat uses complete hybrid chunks, not a general dynamic parent-expansion policy. Parent structures remain useful source metadata and an experiment, rather than an inflated production claim.

**If pressed.** Show a question for which the parent contains a condition missing from the child.

### Q018 What happens when a parent is too big?

**Answer.** The experimental expansion policy includes the full parent only if it fits; otherwise it keeps the matching child. Taking only the beginning of a parent could remove the very passage that caused the retrieval hit. A selective window around the child would be a reasonable future experiment, but it needs boundary tests for definitions and exceptions. The current application instead prefers complete candidate book chunks within the fixed context budget.

**If pressed.** How would you avoid showing the same parent several times for multiple child hits?

### Q019 Why can neighbouring-context expansion hurt?

**Answer.** Every neighbouring element consumes budget, whether or not it supports the question. It may displace a second required passage from another section. Some development results showed this loss, so I did not assume that more surrounding text is always better. Deduplication and section boundaries help, but the meaningful measure is whether all required evidence survives packing. A token-efficient collection of children can outperform a larger but less complete context.

**If pressed.** What would you measure besides recall@10 to expose this problem?

### Q020 Why did token counting need a regression test?

**Answer.** One diagnostic exceeded the context cap by one token after a prefix was cut using offsets from the full passage. The prefix tokenized differently when encoded alone. The repair counted the actual emitted prefix and moved the cut back until it fit. Later application packing also avoided cutting book chunks mid-definition. The lesson is to validate the representation actually sent to the generator, not only an intermediate token count.

**If pressed.** Why can chunk-prefix metadata consume a material part of a small context budget?

### Q021 Why Jina embeddings rather than another hosted or local model?

**Answer.** Jina was the selected provider and became the consistent representation used in the controlled experiments and application. Its task-specific query/passage workflow was made explicit, with a 1,024-dimensional vector contract in the Pinecone adapter. I have not benchmarked it against OpenAI, BGE or every alternative. A local model may better fit privacy or offline constraints; a hosted API reduces model-serving work but adds network, quota and source-permission considerations.

**If pressed.** Which experiment would justify changing the embedding model rather than the chunker?

### Q022 Why cosine similarity, and what does normalization do?

**Answer.** Cosine compares vector direction. For vectors a and b it is dot(a,b) divided by their norms; after nonzero L2 normalization, their dot product equals cosine similarity. The local baseline uses normalized exact ranking so hosted search can be compared against a clear reference. Normalization does not make scores probabilities or guarantee semantic relevance. Mixing incompatible embedding models, tasks or dimensions invalidates that comparison even if both return numeric arrays.

**If pressed.** What should happen if the provider returns a zero vector or a nonfinite value?

### Q023 Why cache embeddings and what belongs in the key?

**Answer.** Reusing unchanged embeddings avoids repeated API work in experiments and indexing. The key includes model, task and text, so the same words under different tasks do not silently share vectors. Text is masked before new outbound embedding work. A model replacement or privacy transformation can invalidate assumptions behind an old cache; older caches were not bulk-rewritten. Caching saves repeated computation but can hide cold-path costs in a benchmark if that is not reported.

**If pressed.** Why is an embedding cache unrelated to a provider's discounted prompt cache?

### Q024 What if the embedding model changes behind the same name?

**Answer.** The current snapshot binds the declared model, dimension, task and corpus content, but it cannot prove a hosted provider never changes behavior under an unchanged identifier. A migration should create versioned vectors, test parity/quality, verify fetch-back and switch the active snapshot after review. Do not mix old passages and new query vectors casually. I would preserve a local baseline and evaluate a new version before activation rather than treating the model name as a complete reproducibility guarantee.

**If pressed.** How would you roll back if a new embedding version reduced exact-reference recall?

### Q025 Why Pinecone at this small scale?

**Answer.** Exact local cosine search is sufficient for 149 records and was useful in the experiment. Pinecone demonstrates managed vector search, source namespaces and an application integration with explicit metadata checks. It is not justified by a large-data requirement in this demo. It also introduces a service dependency, network latency and operational costs. I would choose local search for offline experiments or pgvector if an existing relational platform made vector operations easier to own.

**If pressed.** Which requirements would make pgvector preferable without changing the user-visible behavior?

### Q026 Do namespaces enforce Plus and Pro?

**Answer.** Namespaces partition records, but the backend enforces the user's entitlement. Plus searches ICAI and notification namespaces; Pro adds the firm-book namespace. The current database plan determines the allowed set before search, hydration, reranking and generation. Returned IDs and metadata are checked against the local source snapshot. A researcher cannot pass an extra namespace in the request. Namespaces are source partitions in this design, not separate accounts or cryptographic access control. [R3]

**If pressed.** Why is filtering unauthorized results only after reranking too late?

### Q027 What does the corpus fingerprint protect against?

**Answer.** An old vector must not be silently attached to replacement source text with the same convenient chunk label. The snapshot fingerprint binds source bundle, declared embedding setup and schema; vector IDs also bind the snapshot and chunk identity. Query filters and local validation reject mismatches before hydration. This helps prevent stale vectors, wrong source types and unknown IDs from becoming citations. It does not prove that all required documents were published or that legal content is current.

**If pressed.** Why should metadata validation still run when the vector service is trusted infrastructure?

### Q028 Did hosted search match exact local search?

**Answer.** The recorded development comparison matched the top-ten sets in 12 of 12 cases, but order matched in 10 of 12 and strict numeric score parity failed. Complete evidence remained available on the seven labelled notification-related cases. I describe that as evidence preservation on the tested set, not identical computation or general parity. Approximate retrieval, score representation and tie behavior are reasons to inspect differences, not reasons to silently weaken the comparison until it passes.

**If pressed.** What extra evaluation would be needed before claiming a latency or recall advantage?

### Q029 What does reranking add after vector retrieval?

**Answer.** Vector retrieval produces candidates efficiently; the reranker compares the question with the candidate text to improve ordering. The current app reranks only already-permitted book candidates and keeps notification checking separate. It caps the book input at 24 and retains up to eight; actual namespace limits can produce fewer candidates. It does not search the whole corpus again or prove answer confidence. I have verified the integration, not a measured relevance gain.

**If pressed.** What happens if the correct exception never entered the candidate set?

### Q030 How does reranking fail safely?

**Answer.** The adapter validates result count, unique in-range indexes and finite scores. Its cache key binds model, question, ordered texts and requested count, and cached indexes map to the current permitted candidates. Failure falls back to the prior vector order with private audit metadata. This preserves answer availability without exposing another plan's saved records. It does not excuse missing evidence; downstream grounding and routing still decide whether a substantive reply can be released.

**If pressed.** Why are invalid indexes more serious than a merely disappointing relevance score?

### Q031 Why not refuse whenever the top reranker score is low?

**Answer.** A reranker score is not automatically a calibrated probability of having a correct answer. Thresholds can vary across models, query types and candidate sets, and a high score cannot establish current law. The current system uses source/quality checks and risk routing rather than a made-up score cutoff. A future abstention threshold should be calibrated on labelled answerable and unanswerable cases, measuring false answers and unnecessary refusals separately.

**If pressed.** Which errors become more common as you raise the refusal threshold?

### Q032 How does the application implement hybrid retrieval?

**Answer.** It searches permitted books with BM25 and local or hosted dense search, then merges ranks with RRF. A candidate receives 1/(60 + rank) per branch that found it. The fused candidate set can pass through Jina reranking, followed by context packing with an independent notification check. The exact-reference test and one live provider smoke demonstrate execution. A fresh labelled comparison would establish any quality gain.

**If pressed.** Which budgets would you hold fixed during an ablation?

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

### Q057 What happens after the browser submits a question?

**Answer.** The API validates and masks it, persists a queued row and returns HTTP 202 with a query ID. A local worker claims work, applies the input policy, retrieves, drafts and checks, then commits an allowed outcome. The frontend polls for state changes. A persisted row survives a browser disconnect and can be recovered after restart. It is an explicit asynchronous workflow, not a synchronous request held open until an admin is available.

**If pressed.** Why does returning 202 not imply that the answer has passed any quality check yet?

### Q058 Why a SQLite worker instead of Celery and Redis?

**Answer.** The demo has one query owner and modest traffic, so a database-backed queue is easier to run and inspect than a broker plus several services. It still gives persistent states and short transactional claims. The cost is serialized question processing, limited cancellation/retry controls and head-of-line blocking on a slow provider. I would introduce broker-backed workers or leases only when measured concurrency and operational requirements justify them. The current system is not distributed exactly-once processing.

**If pressed.** What state must move atomically when several workers compete for the same job?

### Q059 What happens if the worker crashes after a model call?

**Answer.** Interrupted processing is requeued on restart. If the external call completed before a database commit, recovery may call the provider again. State/revision checks prevent stale publication, but cannot undo provider billing or guarantee one external execution. A scaled design needs leases, idempotency where supported, persisted attempt metadata and a considered retry policy. Claiming exactly once just because one SQLite row exists would hide the difference between computation and committed delivery.

**If pressed.** What if a review decision or plan change occurs while a retried job is finishing?

### Q060 Why not retry or switch models automatically after every error?

**Answer.** Blind retries increase latency and cost and can repeat a privacy- or schema-related failure. The generation adapter uses fixed safe error codes and keeps failed work private; no secondary model failover is implemented. Reranking has a narrower vector-order fallback because its failure need not invalidate the evidence boundary. Future transport retries should be bounded, distinguish transient status codes, respect provider guidance and avoid silently changing the answer model or acceptance contract.

**If pressed.** How does a read timeout differ from an end-to-end request deadline?

### Q061 Why SQLite and what does WAL buy you?

**Answer.** SQLite keeps local setup small while making accounts, questions and review events durable. WAL lets readers and a writer coexist more effectively, but ordinary SQLite still permits only one writer at a time. Short transactions are essential, and network/model requests must not hold a write transaction open. The intended deployment is one host with persistent local storage. Multi-instance write traffic is a reason to consider Postgres, not a reason to claim SQLite is automatically unsuitable for every deployed app. [R2]

**If pressed.** Why is sharing the database file across network filesystems not the proposed scaling strategy?

### Q062 How do you prevent two admins overwriting one another?

**Answer.** Review actions include the revision the admin inspected. The database transaction checks that revision and pending status before saving or deciding; a stale action receives a conflict. The UI also pauses refresh around unsaved editor text and in-progress actions. The database check is authoritative even if a browser is stale. It does not merge simultaneous edits; the user needs to refresh and reconcile them explicitly.

**If pressed.** Why must the revision check and update occur within the same transaction?

### Q063 What are the states and what does approved mean?

**Answer.** The database records queued, processing, pending_review, clarification_required, approved, refused and expiry-related behavior. Both automatic and human-released answers can use approved as a storage state, so approval_kind distinguishes them. The UI labels an automatic answer "Answer ready" rather than inventing an admin approval. Public projection hides draft/evidence fields for unreleased results. A source publication decision is a separate workflow from approval of a specific answer.

**If pressed.** Why should a source passing ingestion review not automatically approve every future answer citing it?

### Q064 How does 30-day retention work and what is still operational work?

**Answer.** Expiry checks prevent old questions/answers from being served, and released answers receive the configured retention period. A purge command exists with a dry-run default; automatically scheduling verified deletion is a separate operational task. Source PDFs are retained as maintained/historical evidence rather than deleted with each answer. That is an application policy, not proof of statutory compliance. A production rollout would also need documented backup retention, restore tests, access to archived sources and deletion behavior across logs/caches.

**If pressed.** Why is copying only a live SQLite database file a poor substitute for a consistent backup procedure?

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

### Q069 How does the frontend reach the full pipeline?

**Answer.** The real API client signs in, submits a question, polls query states and renders the released result or safe message. During development Vite proxies /api to FastAPI; the built interface can be served by the backend. Sample preview uses an isolated sample client with no real provider requests. I distinguish those modes in demonstrations so a polished fixture does not get presented as proof that real retrieval and generation worked.

**If pressed.** Which backend state proves that a model-generated draft is still private?

### Q070 Why polling rather than streaming or WebSockets?

**Answer.** The user flow includes asynchronous review, so periodic state refresh is sufficient and simpler to recover. The current client polls more frequently during queued/processing states, less often during review, and least often when idle. It trades extra requests and display delay for simplicity. Streaming is not implemented, and raw-token streaming would require a privacy/validation design so an unapproved draft is not shown before output checks complete.

**If pressed.** Would time to first token be an honest latency metric if the final answer still waits for validation?

### Q071 How do tokens and generated text avoid obvious browser hazards?

**Answer.** The client holds its JWT in memory rather than persistent web storage, so refresh signs the user out. Answers render as escaped text, not model-supplied executable HTML. Public citations are plain source/page references; admin PDFs require protected routes. These choices reduce certain exposures but do not make XSS impossible or supply a complete production security model. Browser hardening, CSP, HTTPS/session design and abuse controls remain deployment considerations.

**If pressed.** Why does keeping a token out of localStorage not protect an already compromised active page?

### Q072 Why were conversations missing from the admin screen?

**Answer.** The inbox fetched pending reviews only, which made completed and other-state messages seem absent. An explicit all-conversation scope now fetches all pages and groups messages by thread and researcher. Completed answers are read-only and use released answer text rather than a stale draft. That solved visibility for the demo. At larger history sizes, fetching every page into one view should become server-side conversation pagination/search rather than an unlimited browser collection.

**If pressed.** How do you keep background refresh from discarding unsaved draft text?

### Q073 What does the PDF upload flow validate?

**Answer.** An admin reserves an upload by digest and size, transfers bounded PDF bytes and lets a worker parse privately. The workflow checks media/size/digest and PDF constraints before source review. Book chunks with bad provenance or oversize content cannot simply be approved. It does not apply known chapter repairs blindly to arbitrary PDFs. The source type drives plan restrictions; relabelling an already registered exact PDF is not a way to change its access class.

**If pressed.** Why is a .pdf filename or browser MIME type alone insufficient validation?

### Q074 Why version a replacement instead of overwriting the old PDF?

**Answer.** A historical answer can cite a page in the old version. Reusing its identity for a new file would make that citation misleading. Replacement prepares a new snapshot, retires old chunks from new retrieval only after verification/activation, and preserves archived PDF identities for historical admin inspection. This adds storage and review work. It distinguishes retaining evidence from granting new retrieval access, and still needs operational backup and release verification on a real hosted deployment.

**If pressed.** What happens if the active corpus changes between preparation and activation?

### Q075 What does the government importer actually cover?

**Answer.** The adapter scans bounded official Central Tax and Central Tax Rate listings, validates allowed URLs, versions changed downloads and stages parsed material privately. It is deliberately partial; it does not cover every central series or state notification. HTTP success alone is not "no updates": ambiguous listings or incomplete scans must be reported. Metadata, operative clauses and legal relationships still need review before active retrieval. A staged PDF is not automatically a verified change in law.

**If pressed.** How do hashes help distinguish an unchanged download from a revised document at the same URL?

### Q076 Why use GitHub scheduling and what can fail?

**Answer.** GitHub is the trigger, not the durable storage or parser host. A dedicated secret enqueues a persistent backend job and polls its status with a stable request key. Separate repository/backend opt-ins prevent accidental activation; secret-bearing runs are restricted to the trusted default branch. Scheduling can be delayed, and a client timeout does not cancel the backend job. The hosted workflow has not been enabled and verified end to end. [R8]

**If pressed.** Why should an import credential be unable to publish sources or read proprietary books?

### Q077 What metrics matter for retrieval?

**Answer.** Precision@K measures how much of the returned set is relevant; recall asks whether required evidence was found. MRR emphasizes the first useful hit, while nDCG accounts for ranked graded relevance. In this experiment, source-span evidence groups and complete-context coverage were especially important because a missing exception can invalidate an answer. The code reports its exact evidence metrics; I do not claim that every standard metric or graded label set has already been implemented.

**If pressed.** Why can excellent MRR coexist with missing a second required exception?

### Q078 How did you stop source IDs from inflating recall?

**Answer.** Labels bind document identity, source item references and short required quotes. A retrieved chunk must actually contain the labelled support, not merely share an item ID with a larger source element. If multiple independent evidence groups are required, they all matter for complete coverage. This is stricter than asking an LLM whether a result seems relevant. The labels are source-audited development evidence, not independently authored expert legal ground truth.

**If pressed.** How could a split table produce two chunks with the same source reference but different useful content?

### Q079 What should an answer benchmark measure?

**Answer.** Correctness, citation support, missed qualifications, unsupported assertions, relevance and appropriate refusal/clarification all need attention. For this application I would also count unnecessary admin holds and unsafe automatic releases. A balanced set must include unanswerable questions, conflicting dates, access exclusions and follow-up ambiguity. The existing small retrieval sets do not constitute that full benchmark. I would preserve separate development and held-out data and report denominators by category.

**If pressed.** Why does excluding every refusal make an assistant look better than it is?

### Q080 How would you prove that reranking or hybrid search helped?

**Answer.** Freeze the permitted sources, labelled questions and context budget. Compare dense-only, dense plus rerank, and sparse/dense fusion plus rerank on the same cases, measuring candidate recall, packed-context completeness, ranking, latency and actual answer behavior. Report both gains and regressions, with warm/cold cache conditions. Do not reuse the already-scored held-out set for repeated tuning. The current integration has not yet demonstrated a measured reranking quality gain.

**If pressed.** What is the difference between a targeted regression set and an independent final evaluation set?

### Q081 Which RAGAS metrics run and why?

**Answer.** The modern runner uses faithfulness, answer relevancy and reference-free context precision. Faithfulness checks support for decomposed claims. Relevancy generates questions from the response and compares embeddings. Reference-free precision judges whether the ordered supplied contexts help explain that response. These views are useful but can miss a wrong premise, missing legal update or necessary facts. They do not replace an independently labelled correctness/citation benchmark. [R5-R7]

**If pressed.** Why does reference-free context precision not measure recall against missing ground truth?

### Q082 Why run RAGAS outside the chat path?

**Answer.** Several judge and embedding calls per answer would make ordinary chat slower and more expensive. The fictional live smoke made four Gemini calls and took about 71 seconds across metric stages, so it runs explicitly rather than delaying every reply. The current application grounding pass is a different per-reply check. A future sampled background evaluator could support trends after budgets, permissions, queue isolation and a stable labelled set are in place.

**If pressed.** How would you sample rare high-risk failures without evaluating every easy greeting?

### Q083 What do your RAGAS scores establish?

**Answer.** The live smoke scored one fictional software example: faithfulness 1.0, relevancy about .87819 and context precision about 1.0. It established that the actual metrics, Gemini adapter and Jina embeddings worked together. It did not evaluate GST knowledge or the capstone's 200 expert-labelled questions. External evaluation of stored book answers was blocked by automatic approval review and was not run; I used a separate fictional fixture and documented that limitation.

**If pressed.** Why must source-export permission remain distinct from whether an API key technically works?

### Q084 How does the evaluator handle failures and unapproved answers?

**Answer.** The export selects released substantive application answers and includes all supplied context, not only cited passages. Unreleased states are skipped; invalid/over-budget cases and provider/metric failures are explicit. Failed metrics are not silently replaced with zero or hidden in a mean. Inputs and judge calls are masked, and RAGAS analytics are disabled. Sharing the generator's model family can still produce correlated judging errors, so independent human labels and alternate judges are future validation work.

**If pressed.** How would you interpret a high average if half of the hard cases failed to score?

### Q085 What does Langfuse record and what is pending?

**Answer.** The integration creates a root question trace and stage observations for guardrails, embedding/search/reranking, Gemini drafting/grounding and delivery. It records safe metadata and Gemini usage, with body content excluded. The real SDK exported nested observations to an in-memory exporter in tests. Cloud credentials, authentication and dashboard visibility remain pending, so I do not claim an operational remote dashboard. Dollar costs depend on accurate model pricing, not merely the presence of token counts. [R9]

**If pressed.** Why should a tracing outage not turn an otherwise valid answer into an admin case?

### Q086 What caused the slow first question?

**Answer.** A query-time tokenizer path imported heavyweight Transformers dependencies. The repair loaded the cached tokenizer JSON directly and compared IDs/offsets on 151 corpus/question samples. Later startup also made local refusals wait for cloud-index verification; retrieval now initializes after input checks when actually needed. These isolate two avoidable delays. They do not eliminate provider latency or the one-worker queue, and the recorded 11-second replies are not a controlled p95 benchmark.

**If pressed.** What does a warm-cache demo hide about cold startup and external service readiness?

### Q087 How would you calculate cost and p95 honestly?

**Answer.** Record attempts, model versions, usage categories, cache reads/writes where available, embedding/rerank calls and retries. Multiply by the applicable verified prices and include failed calls when billable. For latency, collect a defined workload distribution and report queue time, end-to-end user-visible latency and stage durations; p95 is a percentile over requests, not one fast example. The project currently lacks that aggregate cost/p95 report and has no measured provider prompt-cache savings.

**If pressed.** Why can stage p95 values not simply be added to obtain end-to-end p95?

### Q088 What is drift and why are source hashes not enough?

**Answer.** A source hash tells you bytes changed. Quality drift is a measured change in retrieval or answer behavior over time, which can happen without new source bytes when models or traffic change. A future dashboard should retain dataset/version fingerprints and compare retrieval coverage, citation support, refusal patterns and latency on stable slices. Alert thresholds need an operational response and enough evidence to distinguish noise. No weekly quality trend or drift dashboard is implemented today.

**If pressed.** Would an index that matches every source hash necessarily contain all legally required sources?

### Q089 What tests prove the application works?

**Answer.** Unit tests check contracts such as source policy, quote matching and malformed responses. Integration tests exercise API, worker and SQLite transitions with controlled providers. Actual NeMo runtime and RAGAS calculations are tested, and Langfuse SDK export is exercised in memory. Saved live checks cover selected provider/application paths. The last full suite recorded 458 backend tests and 95 frontend tests, plus a later focused assurance check. None of those counts is a domain-accuracy percentage.

**If pressed.** Which important defect can mocked provider tests miss even when all workflow assertions pass?

### Q090 How did you protect the held-out experiment?

**Answer.** The freeze recorded hashes for sources, parse, chunks, labels, tokenizer, implementation and settings before scoring. The command refuses altered inputs or an existing held-out result. I reported the coverage tie rather than modifying settings after seeing it. The source-audited labels still limit independence, so the freeze is experimental discipline rather than proof of representative legal coverage. Future improvements need fresh evaluation data, not repeated optimization against that same small held-out set.

**If pressed.** Why is a source-audited assistant-authored label not the same as an independent expert annotation?

### Q091 What privacy or access test would you demonstrate first?

**Answer.** Use synthetic identifiers and fake transports to inspect exactly what would leave for Gemini, Jina and reranking. Then show an API test where a stale Pro token uses the downgraded current plan, and a plan change during work prevents release. Also show that pending public responses contain no draft/PDF details even if the frontend were malicious. These tests target boundaries, not merely the implementation's own helper return values.

**If pressed.** Why should tests avoid real customer PAN/GSTIN values even when they are meant to test redaction?

### Q092 How do you handle a flaky test instead of hiding it?

**Answer.** Preserve the failure, isolate it and decide whether the cause is a product race, resource contention or an invalid test assumption. Earlier frontend runs hit worker-startup timeouts under competing workloads; a controlled one-worker rerun passed. An intermittent upload-readiness failure was followed by an isolated upload suite and a passing full run. That history does not prove flakiness is solved forever. I would not remove the assertion or quote only the green rerun without context.

**If pressed.** What extra logging would identify readiness failure without printing raw provider errors or secrets?

### Q093 What must change before public hosting?

**Answer.** Build and boot the persistent backend on Railway with a private corpus, provider settings and mounted storage. The prepared Vercel frontend and FastAPI gateway route public browser requests through /api to that backend. Verify login, authorized retrieval, review and durability after restart before enabling scheduled import. The Vercel project exists and end-to-end hosted deployment is pending.

**If pressed.** Why does the gateway have no service binding, and what state must survive a redeploy?

### Q094 How would you handle 100 simultaneous users?

**Answer.** I would first measure arrivals, queueing and provider limits rather than promise a capacity number. The one-worker design serializes questions, so more API processes alone do not safely add throughput. A migration could use Postgres job claims, leases/heartbeats, bounded workers, separate ingestion and query capacity, and provider-aware concurrency limits. It needs crash and duplicate-delivery tests plus a controlled load test. No such capacity or migration is currently verified.

**If pressed.** How do you keep a slow PDF parse from starving interactive answer work?

### Q095 How would you publish or roll back a retrieval change?

**Answer.** Build and verify a versioned candidate snapshot, replay a fixed evaluation and switch only after explicit checks. Preserve old source identities and the previous active configuration for rollback. A larger deployment might shadow traffic or canary a small cohort with agreed error/quality gates. Our source activation controls are not a general canary deployment system, and no automated canary rollback is implemented. Schema, vector model and corpus versions must be compatible during any switch.

**If pressed.** What if a new prompt looks faster but increases unsupported automatic releases?

### Q096 What should happen during a provider outage?

**Answer.** Preserve the user's persisted state and return safe pending/exception behavior rather than fabricate an answer from memory. Reranker failure can use validated initial retrieval order; retrieval or required grounding failure cannot silently become a confident answer. Tracing failure should not block delivery. A future production design may add bounded retries, circuit breakers and a separately evaluated backup model, but this version does not implement complete failover or an availability SLA.

**If pressed.** How would you prevent retries from multiplying cost during a long outage?

### Q097 Which feature should you add next and why?

**Answer.** A stronger fixed evaluation set should guide the next retrieval change. Combined BM25/dense search is a reasonable candidate for exact provision and notification-number misses, but it should be compared against dense-only and dense-plus-rerank at equal budgets. Another provider or framework is lower value if it does not address a measured failure. I would prioritize correctness evidence and adversarial boundaries alongside the feature rather than add several libraries and claim a more complete system.

**If pressed.** What result would make you decide not to enable hybrid search by default?

### Q098 Would automatic chunk summaries or query expansion help?

**Answer.** They might improve discoverability or recall, but both can introduce generated assumptions. A chunk summary is a derived retrieval aid, not canonical evidence; retain original provenance and hydrate the original passage for generation. Multi-query or HyDE adds calls and can shift intent or amplify access mistakes. I would test these separately on known failures, track latency/cost and keep current access filters ahead of every search. Neither capability is implemented in live chat today.

**If pressed.** How would you detect that a synthetic query retrieves a related but legally different provision?

### Q099 Would ColPali, a moderation model or a larger model solve the gaps?

**Answer.** Each targets a different problem. Visual retrieval may help image-heavy evidence not represented in text. A trained safety classifier may catch attacks missed by explicit rules. A larger generator may improve some reasoning but cannot infer a missing amendment reliably or repair permissions. These additions need labelled cases and cost/latency comparisons. They are not substitutes for fixing parse omissions, corpus coverage or a flawed validation contract. None should be described as already running here.

**If pressed.** Which gap cannot be fixed merely by increasing model size?

### Q100 What would it take to meet the supplied capstone literally?

**Answer.** Beyond the local app, the rubric needs a 200-question expert-labelled answer/citation evaluation, a scored 50-prompt red-team suite, measured cost/cache/p95 reporting and a live longitudinal drift view. It also describes capabilities still missing here, including hybrid fusion, provider prompt-cache management and jurisdiction-aware filtering. NeMo, RAGAS and Langfuse code are present but do not by themselves satisfy the measured outcomes. I would disclose the reduced resume scope rather than assign an invented completion percentage.

**If pressed.** Which requirements are exercised only by synthetic tests rather than real domain evaluation?

### Q101 Did you build this yourself or use AI assistance?

**Answer.** Development was AI-assisted. I should claim ownership only of decisions and code I have reviewed and can explain, not say every line was handwritten or every legal label independently expert-reviewed. The strongest demonstration is to trace a request, predict a failure and show the test or boundary that handles it. Use this answer only after actually studying those paths. If a section is unfamiliar, say what you would inspect instead of inventing experience.

**If pressed.** Can you make a small safe change and identify the relevant tests without an assistant?

### Q102 Tell me about a decision that did not produce the expected improvement.

**Answer.** Parent expansion did not improve coverage on the initial hybrid cases, while naive neighbouring context sometimes displaced useful evidence. The held-out chunking comparison also tied on coverage instead of proving a clear hybrid winner. I kept the simpler live policy and preserved those results. That is a better engineering outcome than hiding the tie. The next experiment needs harder fresh questions that specifically require cross-element conditions, with an equal context budget.

**If pressed.** What would count as evidence that your preferred design should be replaced?

### Q103 Describe your debugging process using one real failure.

**Answer.** A successful basic Gemini request did not prove the application schema would work. The application failed on structured generation. I separated account connectivity from the wire schema, identified the problematic nested constraints and retained strict local validation while simplifying the provider grammar. Then I checked an actual retrieval-to-draft workflow and preserved later quotation failures too. My explanation should identify the trigger, isolation step, code change and verification, without treating one passing request as general reliability.

**If pressed.** What exactly would you have missed if you stopped after receiving HTTP 200?

### Q104 What is the biggest remaining weakness and how would you improve it?

**Answer.** Evidence of broad answer quality is still weak, and the corpus cannot establish comprehensive current law. I would create a fresh source-grounded answer set with qualified review, test answerable/unanswerable/conflicting cases, measure false releases and holds, and expand reviewed notification relationships. In parallel I would benchmark hybrid retrieval and add cost/drift reporting. This is a practical path from a working demo to stronger evidence, not a promise that a dashboard or larger model makes legal answers trustworthy.

**If pressed.** What would you refuse to put on your resume until that work is complete?

Rehearsal rule: state the result, your evidence, the limit and the next test. Never memorize a number without its denominator.
