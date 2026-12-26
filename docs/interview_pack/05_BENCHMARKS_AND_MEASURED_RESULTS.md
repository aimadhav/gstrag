# Benchmarks and measured results

Keep three evaluations separate. Retrieval asks whether all required source evidence enters context. Generation asks whether the released answer follows from that evidence. Workflow tests ask whether application behavior follows the contract under controlled inputs. A citation ID can resolve correctly while the conclusion misreads the cited exception.

| Run | Recorded result | Scope |
|---|---|---|
| Repaired firm-book development | Recall@5 of 97.22% fixed, 87.50% hierarchical and 100% hybrid on 18 answerable questions | Evidence-group recall under the source labels |
| Frozen firm-book held-out | All three covered all nine answerable questions | Coverage tie on a small source-close split. One unsupported question excluded |
| ICAI 13 answerable development questions | Complete packed evidence after repair was 9 fixed, 13 hierarchical and 13 hybrid | Before repair the counts were 10, 12 and 13 respectively |
| Historical notification sample | 12/12 provided date/status scenarios; 7/7 complete evidence cases | Reviewed clauses and supplied topic/date metadata |
| Pinecone comparison | Local and hosted top-10 sets matched on 12/12 development queries. Order matched 10/12 | Strict numerical score parity failed |
| Gemini repeated development evaluation | 16/18 overall passed. Real-book responses passed 1/3 | A strict evidence-contract test with synthetic cases included |
| Hybrid smoke | 2.969 seconds for one Plus retrieval. 15 lexical hits, 15 dense hits, union 15 | Single observed provider run with no final answer generated |
| November regression record | 480 backend and 103 frontend tests passed | Dated suites. Later focused counts overlap |

A fair experiment fixes source snapshot, labels, permitted sources, embedding model, final context budget and scoring policy. Label evidence by document, source item and span because chunk IDs differ across methods. For two required evidence groups with one found, group recall is 1/2 and complete evidence is false. MRR rewards an early first useful match. nDCG rewards high-ranking graded relevance. Under a tight context budget, two top-scoring but overlapping passages can crowd out the second evidence group.

For the next experiment use fresh labels for paraphrases, exact identifiers, exceptions, dated updates, unsupported questions and cross-plan negatives. Freeze once for final scoring. Report per-slice misses and p50/p95 along with cost and sample sizes. Measure reranking as its own change. Compare release precision and review load per routing category. See [the frozen experiment](90_project_notes/EXPERIMENT_02_REPAIRS.md), [ICAI comparison](90_project_notes/EXPERIMENT_04_STRUCTURE_REPAIR.md) and [Gemini development evaluation](90_project_notes/BACKEND_10_PROMPT_CONTEXT_EVAL.md).

## Practice questions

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
