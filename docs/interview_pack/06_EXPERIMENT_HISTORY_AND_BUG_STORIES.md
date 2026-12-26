# Experiment history and debugging stories

Use a five-part answer in interviews. Describe the symptom, competing causes, the evidence that isolated the defect, the change, and what the verification covered.

| Symptom | Diagnosis and change | Verification to cite |
|---|---|---|
| Initial prototype cut across document structure | Archived pdfplumber experiment and restarted Docling-first | Raw conversion, rendered-page audit and three controlled chunk variants |
| Two numbered subsections inherited the wrong parent | Terminal-dot numbering was missed. Shared one numbering helper between heading restoration and parent selection | Regression plus rebuilt source membership |
| A diagram was invisible to search | Image-only text was absent. Added source-reviewed transcription bound to the original picture and PDF | Provenance check and targeted retrieval question |
| ICAI hierarchy looked plausible but assigned material to the wrong sections | Running headers, ambiguous local integers, reading order and footnote ownership needed different treatment | Reviewed outline bound to the source, 98 canonical references checked, firm-book content unchanged |
| Context exceeded the cap by one token | Token offsets from the full passage did not guarantee the same tokenization for a standalone prefix | Recounted the actual prefix and backed it off until it fit |
| Successful HTTP call still produced a hidden draft | Provider output changed table formatting and earlier prompt context could truncate a definition | Separate transport, evidence and release checks, complete-chunk packing, limited formatting normalization |
| Routine questions piled up in admin | Blanket review and overly broad risk routing | Selective policy and recorded local automatic concept/follow-up plus private penalty example |
| Follow-up read like an isolated question | Parent ID grouped UI rows but did not carry referents into processing | Bounded ancestor context with plan-aware reuse |
| First question slow | Tokenizer initialization overhead was on the query path | Lean token counting and parity check across 151 samples |
| Admin missed conversations | Review-only response could hide other states | All-conversation listing and recorded comparison to SQLite |
| Vercel CLI service detection succeeded but local startup failed | Windows builder symlink EPERM | Both services detected, local multi-service boot remains unverified |

For bug stories, describe counterfactuals. A better prompt can change how Gemini formats a quotation, while app validation still needs to reject changed meaning. A running header looks like a real heading if you inspect text alone, so check layout position and repetition. A provider search result can be correct by rank and still fail the context-budget metric. Relevant originals are in [the evidence index](20_EVIDENCE_AND_OFFICIAL_REFERENCES.md).

## Practice questions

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
