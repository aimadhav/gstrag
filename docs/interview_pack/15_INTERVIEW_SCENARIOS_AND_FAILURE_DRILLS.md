# Interview scenarios and failure drills

For each scenario first name the invariant at risk. Then identify the stage, what evidence you would inspect, and the test that would prevent recurrence.

| Scenario | Reasoning and response |
|---|---|
| Correct rule is absent from retrieval | Inspect parsed source and then candidate lists. Missing from parse means ingestion defect. In candidates but absent from final context means compaction/ranking. Build a labelled regression at the failing stage |
| An exception spans two PDF pages | Preserve source item/page references, reconstruct condition plus continuation, and audit by visual comparison. Measure whether both pieces survive the context budget |
| A recurring publisher header creates new sections | Inspect position and repetition alongside heading labels. Test expected item-to-parent membership, including a true heading near the page top |
| Exact identifier missed by dense search | Compare BM25, dense and fused candidate ranks for the same plan and snapshot. Check the reference rescues evidence rather than simply adding noise |
| Strong dense hit is from a retired edition | Validate against active canonical records and the expected index snapshot. Keep the old PDF identity only where historical citations need it |
| New notification has later issue date but future effect | Separate issue date from effective date, check supplied transaction facts and amendments. Ask for missing facts or hold unresolved applicability |
| Two government sources appear to conflict | Compare scope, conditions, applicability and explicit amendment links. Keep uncertainty private where required and never invent a precedence rule |
| User includes supported GSTIN in a follow-up | Assert the value is absent after persistence and in captured provider payloads, including derived search text and history. Keep the facts needed to interpret the question |
| User loses Pro while generation runs | Recheck current permissions before release. Discard/reprocess incompatible output. Historical release and new evidence use separate policies |
| Quote exists but conclusion flips “only if” | Local quote existence passes. The claim-support judge or reviewer must catch the logical difference. Add a paired contradiction fixture |
| Good answer stays in review | Read reason codes and trace the exact rule, grounding result or incomplete citation. Fix documented false-positive patterns and measure false releases |
| Two admins approve a stale draft | Use revision checks and an atomic state change. The second client refreshes state on conflict |
| Worker dies after Gemini responds | Interrupted work can be recovered, with possible duplicate provider cost. Confirm one persisted release and account for retry cost |
| Notification scheduler retries after lost response | Reuse the same run key, verify the durable record, and check dedupe of already known source versions |
| Jina reranker times out | Keep validated initial order and record fallback. A missing dense branch follows the retriever failure policy |
| API submits successfully but UI feels slow | Separate queue wait, first-run startup, external requests and client polling delay. Report cold/warm timings and p95 from a real sample |
| A 5 MB upload works locally but fails hosted | Identify gateway byte cap and matching UI enforcement. Consider a controlled direct-to-storage flow later |
| Vercel returns 503 | Check configured upstream and backend process/storage preflight before chasing model credentials |
| New corpus hash appears in telemetry | Verify activation and index alignment. Run the fixed evaluation again to detect quality change |
| 100 demo users arrive together | Measure arrival rate and serialized worker service time. Bound admission/provider concurrency and test durable claims before adding worker replicas |

**Whiteboard exercise.** For the rule-plus-exception scenario draw PDF → chunk → candidate → packed excerpt → claim → public response. Mark which checks see the original source, which see text only, and which are able to block release. Change one assumption at a time, such as source missing, effective date unknown, or user downgraded. Use [recorded failures](06_EXPERIMENT_HISTORY_AND_BUG_STORIES.md) for past-tense examples.
