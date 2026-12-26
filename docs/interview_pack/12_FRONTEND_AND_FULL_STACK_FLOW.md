# Frontend and full-stack flow

The customer sees question and follow-up flows, history, answer status, source/page references, and a catalogue of published notification metadata. Admin screens handle account plans, conversation review, source review, uploads and publication. The preview uses labelled sample data. Its role controls are separate from authenticated account entitlements. The Recruiter popup is still an outline.

Follow the client network flow from `POST /auth/token` through `/me`, a 202 query submission and read polling. The normal UI sends a plain question. The server schema accepts an optional date and bounded topic IDs, and missing values stay unknown. No customer upload control or fake rate-finder is part of the intended product. A customer should never receive hidden draft text merely because the UI chooses not to render it.

A live-network demo should include both an ordinary question and a private-review case. For a broken demo, distinguish an origin/proxy error, authentication error, accepted pending job, stale UI response and provider failure. Show authenticated API state before attributing a blank screen to Gemini. See [React setup](90_project_notes/FRONTEND_01_REACT.md), [admin workspace](90_project_notes/FRONTEND_02_ADMIN_WORKSPACE.md) and [Bharat GST redesign](90_project_notes/FRONTEND_03_BHARAT_GST.md).

## Practice questions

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
