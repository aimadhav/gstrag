# Real local browser flow with Gemini

Later policy change: [selective review](BACKEND_12_SELECTIVE_REVIEW.md) now permits automatic routine answers after quality checks. The walkthrough and browser results below preserve the earlier blanket-review behavior; the initial tests are not proof of the new automatic lane.

27 October 2026. **The core researcher → retrieval → Gemini → admin review → approved customer message flow is running locally and was exercised in the actual browser.** This is not a claim that every feature in the initial project plan is complete.

## Open it

- Frontend: <http://127.0.0.1:5173/>
- API/docs: <http://127.0.0.1:8000/docs>
- Local logins: `data/app/local-logins.json` — usernames `admin`, `plus.user`, `pro.user`, each with a generated password.

Use **Sign in to workspace** for the real API. **Preview workspace** and **Admin preview** remain isolated sample data. Passwords are in the ignored local file, never committed or embedded in the frontend. Three local developer accounts were explicitly provisioned for this setup; there is no public sign-up or authentication bypass.

```powershell
# From the repository root. Reuses running services and existing local logins.
.\scripts\start-local.ps1
```

The launcher uses the existing Python/Node environments, creates local accounts only for an empty account store, starts hidden loopback-only server processes, checks readiness and writes logs/PIDs under `data/app/runtime/`. It preserves existing accounts and does not reset passwords or manually changed plans. On an existing installation without the local credential file, use the admin account already configured. It does not install dependencies, upload PDFs, create an index, approve content or deploy anything.

## What the user and admin do

1. Sign in as `plus.user` or `pro.user` and ask a question.
2. The browser sends `POST /queries` through Vite's `/api` proxy and receives HTTP 202. The current database plan controls source access.
3. The persistent background worker embeds the question with Jina, queries allowed Pinecone namespaces, selects complete source chunks and checks notification candidates.
4. Gemini 3.5 Flash-Lite drafts from those excerpts. The backend checks structure, source identities and normalized quotations, then saves the result privately.
5. The researcher sees a pending status. No model draft, excerpts or PDF URLs are exposed.
6. Sign in as `admin` in another browser tab. Open **Review inbox**, then **Refresh inbox** after processing completes.
7. Inspect the private draft, source excerpts, notification scope warnings and registered PDFs. Select citations and approve, edit and approve, ask for clarification, or refuse.
8. Approval requires the explicit confirmation dialog. The researcher polls every five seconds and then sees the approved answer and source/page references.

Follow-up messages use the same conversation and fresh retrieval under the current plan. Automatic contextual question rewriting is still deferred: include the relevant topic/facts in a follow-up. Prior answers are not replayed as source evidence. NeMo and a full model question classifier are also still outside this implemented core flow.

## What changed to remove the observed blockers?

`generated_duplicate_citation` previously rejected any second quotation from a source within the same claim. It now rejects only the **same citation + same normalized quote pair repeated**. Two different supporting quotations from one source are valid; the rendered answer displays that source marker once. Evidence-count and length limits still apply.

Checkbox-style bullets `U+F071`, `U+2751`, `U+2752`, `U+25A1` and `U+2610` are normalized only when they occur as list markers at the start of a line, optionally after a hyphen/asterisk. This addresses the observed visual glyph substitution. Wording, negation, numbers, dates, percentages and Markdown table delimiters are preserved. A changed legal condition still fails the quote check. This is an intentional evidence-contract revision, superseding the exact-glyph/unique-source rule in the preceding experiment.

The prompt was aligned with that revised contract. Local startup/account provisioning was added in `src/gst_rag/local_demo.py` and `scripts/start-local.ps1`. In this workspace, `GEMINI_ALLOW_FIRM_CONTENT=true` was set using the user's existing permission to export firm excerpts. The sample `.env.example` still defaults to false for new installations; the launcher does not silently grant this permission.

## Actual browser and HTTP evidence

Four new model generations were triggered from the real React UI. All four finished as `validated_private_draft` using `gemini-3.5-flash-lite`:

| Browser request | Current result | Actual source types |
| --- | --- | --- |
| Plus conceptual composite/mixed-supply question | Pending admin review | ICAI only |
| Pro firm-book discussion | Pending admin review | Firm book only; opinion review flagged |
| Explicitly labelled software-workflow heading test | Edited and approved as a non-tax test message | ICAI + notification evidence retrieved; only ICAI citations selected for release |
| Follow-up to the software test | Pending admin review, same conversation and parent link | ICAI + notifications |

The software-test message was deliberately edited to describe the workflow and the presence of document headings. **No GST research conclusion was approved or published by this test.** The actual research drafts remain ready for the user/admin to inspect.

The live check through `http://127.0.0.1:5173/api` passed **14/14 checks**: health/proxy connectivity, all completed model results validated, hidden pending drafts, Plus/Pro separation, edited approval and public citations, follow-up linkage, owner isolation, denied researcher review access, denied researcher PDF download and successful admin PDF download. The exact metadata is in ignored `data/app/generation/browser_flow_check.json`; it contains no passwords or JWTs. Model token usage is retained there, not a cost estimate or accuracy score.

Browser proof: [approved software-test message](<C:/Users/madha/Documents/ChatGPT/gstrag/output/browser-flow/approved-software-check.png>). A previous locator wait expected an “edited and approved” label; the product currently renders the generic **Approved by admin** badge. The actual API state was `approval_kind: edit_and_approve` and the edited message appeared correctly. That locator mismatch was not a publication failure.

The in-app browser's first visible-tab attachment timed out; a background tab attached successfully and was used for real UI interactions. A restricted shell could not connect to host loopback services; verification in the normal host network context returned HTTP 200 from the frontend, backend and proxy. These runtime limitations did not require changing app authentication or network exposure.

## Regression and replay results

- **394 offline backend tests passed in 185.277 seconds**, including local account provisioning/idempotence, distinct quotes from the same source, repeated identical evidence rejection and preserved rejection of altered wording/numbers/dates.
- Existing **90 frontend tests and build** belong to the preceding UI milestone; no frontend source changed in this startup/integration task, so they were not rerun.
- Replaying the 18 saved outputs from the preceding prompt experiment under the revised evidence contract passed **18/18**. This is **offline replay**, not 18 fresh model calls, a held-out benchmark or legal-answer accuracy. Report: `data/app/generation/evidence_contract_replay.json`.
- The four fresh browser-triggered model calls are separate live observations. Mandatory source review and explicit approval remain intact.

The server processes remain running on the user's computer. Local credentials, the SQLite database, logs, runtime PIDs and source-bearing reports stay ignored by Git.
