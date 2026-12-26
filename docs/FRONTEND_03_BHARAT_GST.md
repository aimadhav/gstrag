# Bharat GST: frontend redesign and published notifications

Implemented 25 October 2026, using the user's reference screenshots. The project-facing name is now **Bharat GST**, including the masthead, login, browser title, frontend package name and API title. Existing Python imports, database paths and API routes are intentionally unchanged.

## Explain it to a beginner

The reference supplied the look, not a promise that every button in that picture exists in our project. We kept the useful layout: a left navigation, large question box, simple starting points and notification sidebar. We did not add pretend rate calculators, ITC/HSN tools, saved bookmarks, user attachments or a public source library.

Clicking a starting point fills the question box; it does **not** send a question or invent an answer. The researcher writes their question and relevant facts in plain English, then explicitly sends it. The latest simplification below removes the calendar and topic dropdown. Existing asynchronous review, source permissions, follow-ups and approved-answer history remain in place.

New notifications appear after the admin publishes their reviewed source to the active corpus. Downloaded, parsed and even source-approved PDFs remain private until that separate activation. This screen is not a live government feed or a complete/current-law guarantee.

## Working screens and design

- Blue-and-ivory masthead, serif research headline, restrained tricolour illustration, responsive navigation and consistent admin styling.
- Reference headline: “Clear GST answers / for a stronger Bharat.” The description deliberately promises document-backed answers and human review, not guaranteed accuracy or up-to-date law.
- Four question starters: explain a provision, understand a transaction, interpret a notification and ask a follow-up with supplied context.
- Notification rail, searchable catalogue, refresh and “Ask about this” action. The question is prefilled for explicit submission; notification issue/effective dates are never silently used as the transaction date.
- Existing history opens prior approved answers. Fresh entry opens the question landing page instead of automatically showing an old sample answer.
- Admin uploads, answer review, source review, publication, imports, library and manual plans retain their existing workflows. No endpoint permissions were weakened for visual convenience.
- The recruiter popup remains the deliberately unfinished outline requested earlier.
- Independent-project / non-government-affiliation disclosure is visible on the research landing page.

The existing React components/layout rules are retained. `revamp.css` centralizes the new theme and responsive shell; `ResearchHome.tsx` contains the new hero, starters and catalogue presentation. No UI framework, image service dependency, external font request or hosted deployment was added.

## How the notification catalogue works

```text
Admin review -> prepare -> verify/index -> activate existing corpus snapshot
  -> authenticated GET /notifications
  -> deduplicate active notification identities, validate dates, sort by issue date
  -> sidebar / searchable catalogue
  -> researcher optionally asks a question about one
  -> existing private retrieval/draft/admin approval flow
```

`src/gst_rag/public_notifications.py` deliberately projects just four fields: `key`, `title`, `issued_on`, `effective_from`. Titles are derived from the notification identity, not an arbitrary source filename. Books, archived sources and explicitly ineligible records are excluded. The endpoint never reads staging and never exposes paths, PDF links, excerpts, source references, reviewer IDs or private book text.

Both current Plus and Pro accounts have access; the endpoint uses the existing current-database authentication check. Query pagination is bounded to 100 items; the frontend follows pages. Multiple clauses of the same notification become one catalogue row. Conflicting dates fail closed rather than guessing which version is correct.

The UI refreshes the catalogue every 30 seconds and also has a manual refresh. Empty and failed states remain distinct: a failed API request does not generate sample announcements. Preview data is explicitly labelled synthetic and makes no API calls.

## Verification and boundaries

- **369 Python tests pass**: nine new tests cover authentication, safe projections, equal plan access, empty data, deduplication/order, archive/ineligible filtering, isolation from staging, activation refresh, conflicting/malformed metadata and pagination.
- **76 frontend tests pass**: eight new UI tests plus one client-pagination test. Prior answer/follow-up tests now explicitly open the sample conversation because the new default is the landing page. No privacy/approval assertions were removed.
- Production TypeScript/Vite build passes; the generated hero is included as a versioned static asset.
- Browser checks cover the reference-style desktop home, notification search/prefill, retained history, researcher navigation and admin review/upload controls. Mobile home/navigation were checked at 390×844; no horizontal document overflow was observed. The temporary viewport override is reset after QA.
- A disposable real FastAPI/auth/SQLite fixture confirms actual Plus login and that an imported-but-unpublished notification is absent from the researcher catalogue. The browser's native date-picker automation could not reliably set the date, so this run does **not** claim a completed real-browser question-submission smoke. Existing question/review API and component tests still pass.
- The actual local corpus contains three catalogue entries. Its checksum remains `83a8245e8a93738c900655e55db0a96abb57d1e7e7b416c83d14a7e105b5fec3`. No real PDF, source review, index or answer was changed.
- No live Gemini/Jina/Pinecone verification, legal audit, hosted schedule enablement, Git push or public deployment was performed in this milestone.

Preview locally with `./scripts/frontend.ps1 dev`. Choose **Preview workspace** or **Admin preview**; real login needs the backend. For API integration use the disposable fixture documented in the previous admin guide. Owned preview/fixture servers are stopped after verification; restart the command to reload the app later.

## Hero artwork provenance

Generated with the **built-in image-generation tool**, using the supplied cropped hero as a style/composition reference. The selected PNG is saved in the repository at `frontend/src/assets/bharat-gst-hero.png`; it is a project asset, not a dependency on an external or temporary path. HTML contains the real headline/description. The artwork is decorative and hidden from assistive technology; it does not convey additional legal claims.

Final generation prompt:

> Use case: ads-marketing. Asset type: actual decorative website hero background for Bharat GST, not a screenshot or UI mockup. Image 1 is a composition/style reference only. Recreate closely its elegant ivory background, warm softly lit sandstone Ashoka Lion Capital sculpture on a pedestal at the RIGHT, flowing saffron, white and green ribbons behind it, and a very faint Indian government-building architectural skyline near the base. Wide 3:1 landscape composition. Keep the LEFT 60 percent completely empty near-white (#fcfcfd), fading subtly into the detailed artwork on the right, for real HTML text to be overlaid separately. Sculpture in rightmost quarter, entirely visible including pedestal, no cropping. Pale cream and gold light; refined realistic sculptural illustration matching reference, not a flat line drawing. No UI controls, no title, no branding, no body text, no watermark. Do not include the reference headline or any promotional copy in the image. The stone pedestal may have ornamental carving but no readable letters. The application is an independent research project, not a government website.

Local proof screenshots are saved under `output/bharat-gst/`. They show synthetic preview data, not production GST advice.

## Interview explanation

“I used the design reference for layout, but connected only working capabilities. The update feed is a small authenticated projection of the active corpus, not a scraper exposed to customers. Publication remains separate from downloading or approving a source. Tests verify that staged PDFs and proprietary book content cannot leak through the catalogue. The visual redesign doesn't change who can see evidence or who must approve an answer.”

## Follow-up: closer to the reference, less bland

The first version had too much empty space, a quiet headline and artwork that felt separate from the page. This pass changes the composition, not the RAG pipeline.

| Before | After |
| --- | --- |
| Wide navigation and an extra desktop breadcrumb row | Slimmer sidebar; fresh desktop home goes straight to the hero |
| Low-impact headline and restrained image | Heavier navy serif headline; larger tricolour artwork blended into the canvas |
| Taller, sparse question area | Compact composer with the same accessible date/topic inputs and explicit send action |
| Sparse research sidebar | Published workspace updates, three working shortcuts and compact workspace information |
| Long navigation label wrapping on desktop | Visible “History” label, retaining the accessible name “Conversation history” |

The monochrome masthead motif reuses the existing decorative image through CSS cropping; no new image generation, external font or service was added in this pass. `revamp.css` controls the proportions and responsive layout. `ResearchHome.tsx` adds notification-search, history and new-question shortcuts; `App.tsx` connects them to existing navigation/reset handlers. No fake calculators or customer PDF links were introduced.

Verification for this follow-up:

- **79 frontend tests pass**, including three added tests for the new shortcuts. Production TypeScript/Vite build and `git diff --check` pass.
- Browser preview checks confirm notification filtering and explicit question prefill, retained approved-answer history, a new-question reset, mobile drawer operation, and the admin-review screen remaining accessible.
- Desktop widths 1280 and 1024 and mobile width 390 were inspected. At 1024 and 390, measured document scroll width equals client width: no horizontal page overflow.
- Local proof images: `output/bharat-gst/reference-polish-desktop.png` and `output/bharat-gst/reference-polish-mobile.png`. These show labelled synthetic preview data, not live answers.
- This follow-up changes frontend presentation and tests only. The earlier 369-test Python result above is historical; the backend suite was not rerun for this CSS/navigation pass. No live model/index calls, publication, Git push or deployment occurred.

## Latest simplification: just ask a question

At the user's request, the researcher calendar and “General GST” dropdown are removed from both fresh questions and follow-ups. The composer now contains the question, human-review indicator and send button. Admin source-review date/topic metadata remains: those fields describe the PDF, not a customer's question.

### Beginner explanation and example

Before, even “What is composite supply?” required a transaction date and one of three hard-coded topic labels. The sample preview silently supplied `2023-03-01`. Those controls made a simple demonstration feel like a specialist form. Simply hiding them would not fix it: the worker previously refused retrieval when either field was missing.

Now a fresh question sends only:

```json
{"question": "What is composite supply?"}
```

A follow-up adds only `parent_query_id`. It does not silently inherit an old transaction date or topic. No current date, sample date or “General GST” default is invented. The API's existing optional fields store missing structured context as `as_of: null` and `topic_ids: []`.

### Code and retrieval behavior

- `App.tsx`: removed the two inputs, their state/defaults and their submit payload fields. `revamp.css` keeps the review indicator left and send button right; removed control-specific styling.
- `types.ts` reflects the already-optional API request fields. `sample.ts` stores explicit null/empty values for preview rows. Admin-only `TOPICS` labels are preserved in `helpers.ts`.
- `service.py`: missing context no longer stops the worker before retrieval. No topic filter means the loaded corpus's permitted notification topics are considered. Without a structured date, notifications are **unverified candidates for human review**, not proven applicable amendments. Book retrieval, Plus/Pro source restrictions, mandatory notification-context reservation and the 2,048-token budget remain. Exceeding the mandatory notification budget still produces a review-required empty context, not truncated clauses.
- Admin review flags identify the missing date and unfiltered notification scope. Explicit API date/topic requests retain the previous dated notification checks, including future-effective exclusions.
- `generation.py`: the private drafting prompt explicitly forbids treating a missing date as today or broad candidates as applicable law. A supported conceptual explanation can be drafted; transaction-specific uncertainty requires clarification. Nothing is automatically published.

This is deliberately a small-corpus resume-project approach, not an automatic date extractor or question classifier. A date typed in the question stays plain text; the model/admin must resolve its relevance. A larger notification corpus would need evaluated relevance routing rather than reserving every unfiltered candidate.

### Checks for this simplification

- **372 Python tests and 82 frontend tests pass**, plus the production build and `git diff --check`.
- Added/updated checks cover question-only API submission, optional request serialization, no hidden/inherited date/topic defaults, notification candidate inclusion, future-date filtering when a date is provided, plan isolation, private generation and withheld public evidence/drafts.
- Browser preview verified both a new question and a follow-up submit without the removed fields. These are clearly labelled in-memory sample submissions, not live Gemini answers. Proof: `output/bharat-gst/simple-composer-desktop.png`.
- No live provider calls, real corpus edits, source publications, Git push or deployment were performed.

Interview explanation: “I removed unnecessary form fields without replacing them with fake defaults. Missing dates remain unknown. Retrieval supplies review candidates, not a current-law determination, and the admin can ask for facts when applicability matters.”

## Latest UI refinement: sidebar demo controls

Removed the full-width sample-preview strip and its role selector. **Demo controls** near the bottom of the sidebar now opens a dismissible dialog containing the existing Plus/Pro/Admin preview switcher. On mobile, open navigation first. **Exit preview** stays beside the sidebar profile. A small non-interactive **Demo** badge and sidebar sample-data note keep preview mode identifiable without another header row.

Switching still creates a fresh isolated in-memory `SampleClient`; the dialog warns that sample edits reset. No real identity, JWT, plan or permission is changed. Authenticated non-preview sessions never render the demo controls. The separate synthetic API-integration fixture notice is unchanged.

`App.tsx` relocates the controls and reuses the accessible `Modal`; `revamp.css` styles the sidebar entry, badge and dialog. **85 frontend tests and the production build pass**. Added checks cover hidden-by-default switching, dialog dismissal, admin/back switching without network calls and absence of the controls in non-preview sessions. Browser checks exercised all three roles and the 390px mobile drawer/dialog; the header starts at y=0 and there is no horizontal page overflow. Backend code is unchanged in this refinement; the previous 372-test Python result remains the latest backend run.

Screenshot: `output/bharat-gst/sidebar-demo-controls.png`. The already-running local dev server is left running as requested for browser inspection; no push or deployment occurred.

## Conversation-screen reference refinement

The second chat reference influenced the conversation screen, not the established home page. A selected conversation now uses the first question as its compact header, with **Back to history** navigation, right-aligned blue question bubbles, a full-width reading area without the home page's updates rail, cleaner answer cards and a sticky follow-up composer.

Approved source names/types/pages appear in non-clickable reference cards. **Copy approved answer** copies only the released answer and its public references; clipboard failure is reported instead of pretending success. Pending/malformed responses still expose neither drafts, source cards nor copy controls. The renderer still treats answer text as text, not HTML.

Three static follow-up ideas prefill and focus the existing composer, preserve `parent_query_id`, and never auto-send. They are generic UI prompts, not generated relevance recommendations or a claim that conversational rewriting is implemented. They are shown only when the latest response is approved. No thumbs-up/down persistence, attachment upload, rate calculator, model selector or customer PDF “View” link was added.

Implementation is confined to `App.tsx`, `revamp.css` and frontend tests. **89 frontend tests and the production build pass**. Browser checks cover the approved/pending layouts, back navigation, mobile prefill and 390px no-horizontal-overflow measurement. Clipboard success/failure is verified with browser-API mocks in component tests, not by overwriting the user's actual clipboard. The earlier 372-test Python result is unchanged; no backend code changed here. Proof: `output/bharat-gst/conversation-reference-desktop.png`, showing labelled sample content rather than tax advice.

The existing user-requested development server remains running; changes are local and unpushed.

## Typography refinement: working screens, not the home page

The working screens previously mixed small, pale Segoe UI labels with thin serif headings. A dedicated `typography.css` now applies a consistent **Manrope variable** type system to conversations, history, notifications and admin pages: heavier navy headings, darker body copy, clearer labels and source names, larger metadata, and tabular dashboard numbers. History rows also have clearer card boundaries.

The selectors explicitly exclude `.research-landing`; the shared brand/sidebar are unchanged. Browser inspection confirms the home headline still uses Georgia at weight 600, while working-page headings/body use Manrope and the font has loaded. This is presentation only: no routes, retrieval, approval or source-access behavior changed.

`@fontsource-variable/manrope` is locked as a frontend dependency and imported in `main.tsx`. Vite serves the WOFF2 assets from the application itself, with `font-display: swap` and system fallbacks; no Google Fonts request is added. The matching SIL Open Font License is distributed as `frontend/public/assets/manrope-OFL.txt` and copied into the built assets.

Verification: **89 frontend tests and the production build pass**. Desktop history, notifications and admin review were visually checked; the 390px admin overview has matching document/client widths with no horizontal overflow. The previous 372-test Python result remains the latest backend verification; no Python changed. Proof screenshots: `output/bharat-gst/typography-history.png` and `output/bharat-gst/typography-admin-review.png`. The existing dev server remains running, with no push or deployment.
