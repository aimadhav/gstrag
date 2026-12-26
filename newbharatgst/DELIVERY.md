# Frontend query status delivery

## Implemented

Changes are limited to `frontend/src/api.ts`, `frontend/src/types.ts`, `frontend/src/App.tsx`, `frontend/tests/stream.test.ts`, this document, and the subsequently authorized semantic selector correction in `frontend/tests/ui.test.tsx`. Existing backend and other working-tree changes were preserved. No commit, push, deployment, production data changes, or dependency changes were performed.

`Client.watchQueries(callback, onError?)` is optional. `ApiClient` uses fetch against the fixed `/events/queries` route with an Authorization bearer header, omitted credentials, disabled caching, and AbortController cancellation. Tokens stay in memory and never enter URLs. Logout and a new login stop existing subscriptions.

The parser handles fragmented UTF-8, LF/CRLF/CR lines, comments/heartbeats, multiline data, multiple events per chunk, and incomplete frames. Only complete `queries` events are dispatched. Payloads are checked and projected onto public query/citation fields; private packet/draft fields are discarded and unapproved answers/citations are suppressed. Event IDs are connection-local on the current backend; reconnect obtains a fresh snapshot rather than replaying a previous connection's sequence.

EOF, transport failures, invalid payloads and temporary server errors trigger reconnect delays of 1, 2, 4, 8, then at most 15 seconds. A valid snapshot resets the delay. A current-session 401 expires the login; 403/404/405 stop streaming and leave polling available. Responses from stopped/previous sessions cannot update the subscriber or expire a later login.

The workspace subscribes when supported. After a valid snapshot, queued/review polling slows to 15 seconds; on stream failure the existing 2/5/15-second polling schedule resumes. Clients without streaming retain their existing polling. Poll responses that predate a newer stream event or submitted query cannot overwrite the new state. The stream's newest-100-row snapshot is merged with older paginated history; full polling reconciles history. Unmount unsubscribes and guards late callbacks.

## Runtime timing

Browser User Timing entries are available through DevTools or `performance.getEntriesByType('measure')`:

- `bharatgst.submit.start`: submission begins, before the API call.
- `bharatgst.query.<id>.submit.start`: query-specific start, attributed to the original submission timestamp once the API supplies its ID.
- `bharatgst.query.<id>.approved.commit`: a React effect observes committed workspace state containing the approved query.
- `bharatgst.query.<id>.submit_to_approved.commit`: elapsed time from this session's submission to that commit observation; emitted once per submitted query.

These entries contain query IDs and timing values, not questions, answers, credentials or source content. The approved commit observation does not establish when the browser painted, whether the user viewed the answer, or backend generation latency in isolation. Historic approved queries have no new submission measurement. No browser-paint timing or latency guarantee is claimed.

## Validation

The existing installed dependencies were used with the bundled Node runtime, because the default system Node 22.11 is below the package's declared minimum.

- TypeScript `tsc --noEmit`: passed after the timing changes.
- Focused Vitest `tests/stream.test.ts`: **16 passed**. Coverage includes bearer-only auth, byte fragmentation and UTF-8, comments/heartbeat, multiline frames, private field stripping, incomplete/malformed payloads, reconnect/backoff, HTTP auth/fallback statuses, logout and stale-login cleanup, normal App sign-in for Plus and Pro, public-only released answers, lack of admin/PDF access, polling cadence/fallback, stale-poll protection, retained older history, and commit timing marks.
- Vitest `tests/ui.test.tsx --maxWorkers=1 --testTimeout=15000 --reporter=dot`: **28 passed** after scoping the pending-review assertion to the heading within the live status region. No application behavior changed for this selector correction.
- Production and Vercel-mode builds: both passed after the timing changes (`vite build` and `vite build --mode vercel`, preceded by successful TypeScript checking).
- Full frontend suite (`vitest run --maxWorkers=1 --testTimeout=15000 --reporter=dot`): **116 passed, 4 failed** in the completed serial run. This run loaded the older UI assertion before its correction; the subsequent isolated UI run passed all 28 tests. All initial timeout failures cleared in the serial run. The three remaining known failures are ambiguous text selectors in `tests/redesign.test.tsx` (lines 74, 117 and 128), outside the granted file ownership. The full-suite checkpoint is not green.

The first parallel full-suite attempt reported 109 passed and 10 failures: five default 5-second timeouts in admin/upload tests, four existing ambiguous text selectors matching both the pending badge and heading, and one incorrect selector in the new history test. The new selector was fixed. The focused suite then passed all 16 tests. The duplicate badge/heading text is also present in `HEAD:frontend/src/App.tsx`. The authorized UI test assertion was corrected semantically; production UI behavior was preserved.

Commands were run from `frontend/` using the bundled executable:

```powershell
$gstNode = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies/node/bin/node.exe'
& $gstNode node_modules/typescript/bin/tsc --noEmit
& $gstNode node_modules/vite/bin/vite.js build
& $gstNode node_modules/vite/bin/vite.js build --mode vercel
& $gstNode node_modules/vitest/vitest.mjs run tests/stream.test.ts
& $gstNode node_modules/vitest/vitest.mjs run --maxWorkers=1 --testTimeout=15000 --reporter=dot
& $gstNode node_modules/vitest/vitest.mjs run tests/ui.test.tsx --maxWorkers=1 --testTimeout=15000 --reporter=dot
```

## Verification limits

The Plus/Pro entry tests run the actual App sign-in/workspace components using synthetic client responses. They verify frontend delivery and visibility behavior; they do not prove server-side plan/corpus authorization. The transport tests exercise ApiClient using controlled fetch streams. No real backend/browser round trip, hosting proxy buffering, provider call, production account, browser paint, or end-to-end latency target was verified in this frontend assignment.
