# Evidence-based review in Bharat GST

## Current policy (selective-review-v4)

A penalty, deadline, rate or liability question can pass the same checks as a definition. The backend no longer uses keywords in the question or answer to force review.

| Situation | Outcome |
| --- | --- |
| All claims supported, complete answer, valid citations and permitted sources, all checks pass | Automatic answer |
| Only a user-supplied transaction fact is missing | Ask for clarification |
| Evidence supports the penalty amount but the requested deadline is missing | Private review |
| No evidence, invalid quotation, truncated support, conflicting dates or reliance on author opinion | Private review |
| Configured verifier temporarily unavailable | Withhold the draft and ask the user to retry |

The verifier returns a required `evidence_complete` boolean alongside individual claim checks. A true claim can still leave a multi-part question unanswered. The verifier sees the requested date and is instructed to flag missing proof of current applicability. The corpus does not certify current law. Both model calls use Gemini and can share mistakes. The backend independently checks citations, access, schema and claim coverage before release.

For evaluation, count final delivery actions by policy version. Audit automatic releases for unsupported or incomplete answers and measure unnecessary escalations separately. Keep v3 historical rows separate from v4. The synthetic API tests exercise routing with controlled provider replies and do not measure live accuracy.

Design references include [AWS human review conditions](https://docs.aws.amazon.com/en_en/sagemaker/latest/dg/a2i-create-flow-definition.html) and [FDA clinical decision support review criteria](https://www.fda.gov/medical-devices/digital-health-center-excellence/step-6-software-function-intended-provide-clinical-decision-support). The latter is an analogy for making evidence and limitations inspectable.

## Historical implementation notes (superseded)

# Selective review: routine answers can appear automatically

27 October 2026. The user's revised policy replaces blanket admin approval. Routine, supported answers can be released automatically; low-quality, uncertain or higher-risk outcomes remain private for admin review. The backend was restarted with this policy and the frontend wording was updated.

## Flow

```text
Question → permitted retrieval → Gemini draft → schema and citation checks
  → server risk checks
      → risky/uncertain: admin queue
      → routine candidate: separate Gemini grounding check
          → all checks pass: automatic answer with citations
          → failed/unavailable/unclear: admin queue
```

The second check is a separate prompt/call to the same Gemini model, not an independent provider, calibrated probability or guarantee of legal correctness. It checks every identified claim against its cited excerpts, answer relevance, essential missing context, conflicts and reliance on firm opinion. Missing a claim ID, duplicate/unknown IDs, malformed output or transport failure all prevent automatic release.

## Automatic lane

The answer must have passed schema, quote/source and access checks and contain no uncertainty/conflict/opinion/compliance flags. Its cited support must be complete. The grounding check must confirm every claim, relevance and sufficient context, with no conflict or firm opinion reliance.

A missing transaction date is not by itself a reason to hold a conceptual definition. The answer stays explicitly limited to the supplied excerpts; it does not claim current-law verification. Firm-book content is not automatically an opinion: a supported law/explanation may qualify if it passes the same checks and contains no opinion reliance.

The final database transaction rechecks account activity/current plan, validates the generated object again, checks the quality verdict and risk policy, rebuilds the answer and exposes only source names/types/pages. A changed plan requeues the job rather than releasing old-plan content. PDF links and private excerpts remain admin-only.

The existing stored status `approved` represents a released answer. `approval_kind: automatic` distinguishes this route from `approve` and `edit_and_approve`. The customer UI labels it **Answer ready**, never **Approved by admin**. The private delivery record identifies `actor: system`, the policy version and release timestamp. It does not invent a human approval event.

## Review lane

Review is retained for:

- Invalid/missing citations, failed generation, insufficient evidence, truncated cited support or malformed output.
- Unsupported claims, irrelevant answers, missing essential context, failed/unavailable grounding checks.
- Conflicting sources/effective dates, model uncertainty and reliance on firm opinion.
- Penalties, filing/deadline/compliance/liability questions, calculations, transaction applicability and sensitive rate conclusions.
- Answers relying on notification applicability: the current corpus has an incomplete amendment chain, so this remains a manual check.

The question-risk matcher excludes a narrow negative instruction such as “Do not determine a transaction's rate or liability” when evaluating a conceptual question. It still catches a positive question such as “What is the penalty? Do not guess.” These rules are a small documented heuristic, not a full classifier. Only the server chooses the route; extra client fields requesting automatic delivery are rejected.

Routine answers do not enter the admin inbox. New questions use the revised policy. Existing pending questions are not silently batch-published; an admin can explicitly reprocess one with current access and the current policy.

## Implementation

- `quality.py`: explicit risk rules, strict boolean claim-grounding schema and coverage checks.
- `generation.py`: separate drafting and verification calls; private quality metadata and delivery decision.
- `store.py`: final transaction/access recheck and safe automatic publication with public-only citations.
- `api.py`: automatic response message without claiming human approval.
- Frontend: conditional **Answer ready** badge, selective-review composer/home/help wording and matching history badges.

No numerical model confidence score is used as a release threshold. Quotes existing in a PDF do not prove claim entailment; the additional model check reduces risk but remains fallible. NeMo and a full intent classifier are not being claimed as implemented here.

## Verification and present limit

**413 backend tests passed** in 157.070 seconds. **92 frontend tests passed** with one worker and a 15-second test budget. The production build passed after correcting a TypeScript-only test option. New tests cover automatic routine answers, high-risk review, unsupported/missing/duplicate claim checks, verifier failures, Pro law versus opinion, client attempts to force release and a plan change during the grounding check. Existing manual-approval/privacy tests remain intact.

The running backend was safely restarted after confirming it was idle and identifying its exact owned Python processes. Accounts, queries, source PDFs and prior manual decisions were preserved.

Fresh browser verification of the automatic lane is **not yet complete**. The attempted admin reprocess click was not executed: automatic approval review hit an account usage limit. It did not classify the action as unsafe. No API or alternate UI input was used to bypass that failed check. The user then requested the Windows computer-use skill; it found no desktop browser window showing the local app and explicitly prohibits automating the ChatGPT desktop UI that currently hosts the in-app browser. A manual Brave check was requested so a read-only computer-use inspection can proceed.

This limitation does not negate the passing mocked tests, but those tests must not be described as a fresh live automatic-release result. The previous browser-flow report under the old blanket-review policy remains historical.
