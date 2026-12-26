# Bharat GST: original plan versus capstone

Status reviewed on 28 October 2026. This comparison uses the user's original corrected GST plan, subsequent scope decisions, the supplied “Capstone 08 — Production RAG Chatbot for a Regulated Vertical” text, current implementation and recorded experiments. It evaluates that supplied rubric; it does not independently verify its vendor examples, model names or advertised performance figures.

Updated after the assurance/privacy implementation: NeMo now runs custom local policies; RAGAS and Langfuse adapters exist. Their actual verification scope is detailed in [Backend 14](BACKEND_14_ASSURANCE_AND_PRIVACY.md). The large expert benchmark, cloud dashboard and drift-monitoring requirements remain incomplete.

## Overall position

The project has a working local GST RAG application and most of its intended user/admin workflow. It does not yet establish reliable coverage of GST law or satisfy the supplied production capstone's evidence requirements. Passing application tests and a few successful live answers are different from passing a labelled answer-quality benchmark.

The current corpus is deliberately small: a 45-page firm-book chapter, the ten-page ICAI composite/mixed-supply topic, and four selected clauses from three historical notifications. It is not the complete ICAI collection, complete firm book or comprehensive notification history.

## Comparison with the original GST plan

| Original requirement | Current implementation | Assessment |
|---|---|---|
| Plus sees ICAI and notifications; Pro additionally sees the firm book and its opinions | Namespaces, protected endpoints, current database-plan checks and final release checks; old Pro answers remain visible after downgrade, but are excluded from new Plus evidence | Implemented for the loaded corpus |
| Only admin uploads/replaces PDFs | Binary upload, hashed storage, background parsing, staged source review and explicit publication/replacement; original source identities retained for historical references | Implemented; upload/release browser testing used synthetic sources |
| Docling → structure → chunks → metadata → Jina → Pinecone | Audited book/notification parsing, source/page provenance, embeddings and hosted retrieval | Implemented on the sample; new layouts still require inspection |
| Section-aware semantic splitting plus parent-child context | Fixed, hierarchical and Docling hybrid chunking were compared; child, neighbour and parent expansion were evaluated. The live app uses complete hybrid book chunks under a budget | Different/simplified: no embedding-driven semantic splitter or general dynamic parent-expansion policy in live chat |
| Keep definitions, conditions, exceptions, examples, cases and tables coherent | Source audits and specific structural repairs; complete-chunk context packing | Partially validated on the audited layouts; not a universal preservation guarantee |
| Notifications carry identity, dates, affected provisions and operative changes | Reviewed clauses, source anchors, topic/date metadata and explicit book-notification links | Implemented for selected reviewed clauses; not fully automatic legal extraction |
| Always determine whether later notifications modify/override the book | Separate notification-check lane, reviewed links, effective-date checks, unresolved outcomes, and private audit of omitted candidates | Major remaining gap: partial corpus and amendment chains; no verified complete/current-law determination |
| NeMo input/output checks | Actual NeMo custom local input/output policies plus source/quality checks; mandatory supported-identifier masking | Implemented small policy set; not a universal jailbreak detector |
| Gemini identifies question type and offers clarification choices before retrieval | Missing-fact clarification can be returned; no dedicated initial classifier or selectable clarification-options flow | Partial |
| Grounded Gemini answer with book explanation, notification and practical effect | Structured claims, validated quotes/citation IDs/types, rendered answer sections and server-controlled delivery | Implemented; successful workflow does not prove claim entailment or legal correctness |
| Exact PDF/page references; PDF links admin-only | Source/page citations in answers and protected PDF access in admin | Implemented at chunk/source-page span level; independently scored claim-level citation correctness remains unmeasured |
| Asynchronous admin review with no draft exposed | Private queue/evidence, edit/save/approve/refuse/clarify, revision checks, all-conversation admin view | Implemented |
| Review only exceptional cases under the user's later change | Supported routine answers are automatic; missing facts can ask the user; ordinary insufficient evidence gives a safe response; conflicts/opinions/high-consequence cases remain private | Implemented routing; false holds and false releases need broader evaluation |
| Follow-ups, manual plans, English and 30-day answer retention | Persistent threads; three ancestor exchanges in model context; manual Plus/Pro assignment; expiry and purge command | Implemented core behavior; unlimited thread length is not unlimited model memory; purge scheduling remains an operational task |
| Scheduled central-government notification imports, added later | Bounded official-source discovery, download/versioning, private staging, persistent job worker and opt-in GitHub Actions trigger | Built but not hosted/enabled end to end; current adapter covers selected Central Tax/Rate listings, not all central series |
| Recruiter explanation, added later | Placeholder popup plus detailed Markdown implementation/interview reports | Popup content and final demo packaging remain |

Important accepted scope changes: no forced case facts/issue/ruling schema; no user uploads; no customer PDF links; no calendar/topic selector; simple asynchronous review rather than synchronous admin blocking. These are deliberate decisions, not missing features.

The principal gap against the original legal-update promise is the notification coverage/precedence problem. A notification feed and a relevance matcher alone cannot prove that a book's position is still current.

## Comparison with the supplied capstone architecture

| Capstone capability | Bharat GST today | What is missing or different |
|---|---|---|
| Regulated domain with source-based answers | Indian GST, cited ICAI/firm/notification passages | Broader source coverage and independent answer evaluation |
| High-fidelity parsing; visual retrieval | Docling, inspected tables/layouts and source-bound repairs | No ColPali visual index/retrieval; not required for the current text-focused scope |
| Chunk roles, summaries and jurisdiction tags | Source types, plan restrictions, headings/provenance and reviewed notification metadata | No general summary enrichment or jurisdiction-policy implementation; one domain/jurisdiction does not demonstrate cross-jurisdiction isolation |
| Dense and BM25 retrieval combined with reciprocal rank fusion | Added 4 November: `hybrid` combines BM25 and Pinecone, and `hybrid_jina` combines BM25 and local dense search, using RRF before reranking | Implemented; correctness/privacy tests and one live retrieval smoke pass. Fresh labelled quality ablation remains pending. See `BACKEND_15_HYBRID_RETRIEVAL.md` |
| Reranking | Jina reranker on permitted book candidates, notification lane preserved | Ranking gains have not yet been benchmarked |
| Conversational orchestration | Explicit FastAPI/SQLite worker and bounded prior turns | No LangGraph framework or 10k-token summary buffer; basic multi-turn capability exists without those tools |
| Evidence-bound synthesis | Gemini structured drafts, quote checks and separate grounding pass | Uses Gemini instead of Claude; this is a provider substitution, not a missing synthesis stage |
| Managed vector database | Pinecone namespaces | Uses Pinecone instead of pgvector/Qdrant; no need to replace it just to match brand names |
| Provider prompt caching | Stable system instructions; separate rerank-result LRU and existing embedding caching | No implemented/measured provider prompt-cache strategy, hit rate or savings; those other caches do not satisfy this item |
| Layered input/output safety | Authentication/access control, NeMo local policies, identifier masking, draft privacy, citation validation and Gemini grounding | No Llama Guard or Presidio; coverage is not a full scored red-team suite |
| Langfuse traces and annotation queue | Metadata-only SDK tracing plus local admin review; real SDK export tested in memory | Cloud credentials/dashboard visibility pending; no Langfuse annotation workflow |
| Phoenix drift monitoring | Corpus hashes, version-bound review and publication checks | No longitudinal retrieval-quality/faithfulness trend, drift dashboard or quality-drop alert |
| 200 expert-labelled answer/citation questions plus RAGAS | Smaller source-audited experiments plus modern RAGAS metric runner; fictional live smoke verified | No 200-question end-to-end expert-labelled golden set or GST answer-quality results |
| 50 adversarial prompts | Access/downgrade/injection-related validation and synthetic regression checks | No frozen, severity-scored 50-prompt adversarial evaluation |
| Cost/latency report and deployed service | Local stage timings and successful live questions; approximately 11 seconds for two recent ordinary requests | No p95 distribution, dollars per answer, measured caching savings, hosted rollout or enabled production schedule |

“HybridChunker” refers to how passages are formed. “Hybrid search” refers to combining sparse keyword and dense vector retrieval. Having the first does not imply having the second.

Likewise, checking whether a quote exists in a source is not a scored citation-correctness result, a Gemini grounding pass is not RAGAS evaluation, and source-hash change detection is not retrieval-quality drift monitoring.

## Comparison with the actual weighted capstone rubric

| Rubric weight | Criterion | Evidence available | Why this is not passed yet |
|---:|---|---|---|
| 25 | RAGAS faithfulness and answer relevance | Source experiments, Gemini checks and actual RAGAS fictional smoke | No required expert golden set or GST-domain RAGAS results |
| 20 | Citation correctness | Source/page provenance, source-ID/type checks, quote validation | No independently judged correctness fraction across the answer benchmark |
| 20 | Guardrail coverage | Server-side permissions, private drafts and exceptional-review routing | No required layered guardrail coverage or scored adversarial suite |
| 20 | Cost/latency engineering | Timings and a diagnosed/repaired expensive tokenizer startup | No measured p95, cost per query or provider prompt-cache hit/savings report |
| 15 | Drift monitoring dashboard | Source snapshots/version integrity | No live dashboard, weekly trend or quality-drop alert |

No numeric capstone score or percentage-complete claim is justified from the present evidence. Implementation overlap is meaningful, but these weights assess measured outcomes, not the number of libraries installed. The capstone's demo numbers are not our results.

## Smallest useful completion path for this resume project

1. Freeze a manageable source-grounded evaluation set, initially 30–50 questions. Keep development and final reporting sets separate; disclose that this is smaller than the capstone's 200 expert-labelled questions.
2. Compare dense-only, dense plus reranking, and dense+BM25 fusion plus reranking using the same allowed sources, queries and context budgets. Measure required-evidence recall, MRR/nDCG, context precision and latency before claiming an improvement.
3. Evaluate final answers for correctness, citation support, missed exceptions, unsafe assertions, clarification/refusal behavior and unnecessary review. Add a compact adversarial set covering source injection, off-domain questions, fake citations and Plus/Pro leakage. Expand to the capstone counts only if pursuing its literal rubric.
4. Add one lightweight trace/cost view, then rerun the frozen evaluation after a controlled source update to demonstrate freshness regression detection. Full Langfuse/Phoenix operations can remain optional for the resume scope; they would still be needed or explicitly substituted for literal capstone compliance.
5. Demonstrate one real notification through discovery, source review, indexing and retrieval. Deploy on persistent storage, exercise one manual hosted sync, then enable the chosen schedule.
6. Complete the recruiter popup, remove obsolete current-status claims in older docs, prepare a short demo and push the reviewed implementation.

NeMo, ColPali, LangGraph, another vector database and a second LLM are not all mandatory additions for an impressive small project. Use a feature when it addresses a demonstrated gap; list exact substitutions and omissions honestly when comparing against the supplied course.

Current implementation evidence: [reranking/conversation report](BACKEND_13_RERANKING_AND_CONVERSATIONS.md), [chunking and frozen retrieval experiments](EXPERIMENT_02_REPAIRS.md), [notification experiment](EXPERIMENT_05_NOTIFICATIONS.md), [PDF upload/replacement](BACKEND_07_PDF_UPLOADS.md), and [hosted-sync implementation](BACKEND_06_HOSTED_SYNC.md).
