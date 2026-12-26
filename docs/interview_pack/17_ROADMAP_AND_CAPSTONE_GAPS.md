# Roadmap and capstone gaps

| Priority | Work | How I would tell it worked |
|---|---|---|
| 1 | Create a fresh 30–50 case pilot with independently checked source references and expected decision paths | Per-slice evidence and claim-level scoring, explicit held-out split and disagreements recorded |
| 2 | Ablate BM25, dense, RRF, and RRF plus reranker | Same corpus and context budget. Improvement in complete evidence with a reported latency/cost tradeoff |
| 3 | Expand reviewed notification coverage and applicability metadata | Replay old/new/future effective dates, incomplete chains and conflicting sources. Known missing scope is surfaced |
| 4 | Track wrong releases and unnecessary holds | Scored cases cover supported answers, clarification, safe responses and exceptional review with severity |
| 5 | Verify intended hosting and one real staging cycle | Restart keeps test state, authenticated retrieval works, one source stages privately and reviewed activation passes |
| 6 | Monitor enough to diagnose changes | Metadata traces verified in cloud, cold/warm p95 and cost reported, periodic quality checks on a versioned evaluation |
| 7 | Complete recruiter walkthrough | Two demo journeys, one failure story, one reproducible command and links to evidence |

The literal capstone calls for a larger expert-labelled set, a scored adversarial set, cost/latency and cache evidence, drift monitoring and an operational deployment. The app has meaningful architecture overlap. No weighted score follows from the installed libraries or test totals.

Items genuinely absent include a visual retrieval index such as ColPali, a general provider prompt-caching strategy, broad prompt-safety scoring, a deployed quality-drift dashboard, the full expert dataset, and a dedicated classifier with selectable clarification choices. LangGraph and alternative LLM/vector providers are architecture substitutions or course-specific tooling. Explain them separately from missing behavior.

If a hiring manager asks what you would cut, keep provenance, source restrictions, evidence eval and safe release first. Defer provider abstraction, visual retrieval, payments and complex orchestration until a concrete user or test failure makes the investment useful. See [the detailed capstone rubric](90_project_notes/PLAN_AND_CAPSTONE_COMPARISON.md).

## Practice questions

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
