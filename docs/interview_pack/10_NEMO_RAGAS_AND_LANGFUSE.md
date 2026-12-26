# NeMo, RAGAS and Langfuse

| Tool | Role | Evidence |
|---|---|---|
| NeMo Guardrails | Executes custom local input/output policies | Local rules and fixtures exercise explicit boundary cases |
| RAGAS | Runs explicit off-path evaluation with masked Gemini/Jina adapters | Three metrics and one fictional live smoke |
| Langfuse | Records private-safe stage metadata, counts, timing and usage | SDK export tested in memory. Cloud visibility awaits configured credentials |

Input policies can stop obvious bypass/off-domain patterns before expensive retrieval. Output policies can block recognized sensitive values and unwanted links. Rule coverage is limited. Neither policy substitutes for entitlement and evidence checks.

Faithfulness measures support from supplied context. Answer relevancy checks whether the answer addresses the question. Reference-free context precision evaluates whether useful passages are positioned early relative to the response. A faithful answer can be wrong about current law if the context is outdated. A relevant answer can still be unfaithful. Expert correctness and claim-level citation scoring need separate labels and review.

Use trace stage names and durations to distinguish queueing from Gemini latency. Record counts and usage without question, excerpt, history or answer bodies. Trace export failure should be isolated from answer release. Source hashes identify a changed corpus. A drift alert needs repeated comparable measurements against a baseline. See [the implementation and limitations](90_project_notes/BACKEND_14_ASSURANCE_AND_PRIVACY.md).

## Practice questions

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
