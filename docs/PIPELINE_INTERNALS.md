# Nested workflow reference

This reference covers the question-serving path. Line numbers refer to the current checkout. The call lists below are extracted from function bodies and include conditional branches. Their order is source order, not a guarantee that every call runs.

## How to read the pipeline

React Composer.submit calls client.submit. The API enqueues a query. Worker.run_once claims it and calls _run_job. Input guardrails run first. RetrievalService.retrieve selects permitted evidence. DraftingService.draft calls Gemini and validates evidence references. Quality checks and output guardrails influence delivery. Store.finish rechecks the decision before publishing. React refreshes the query status.

## Decision details

The server uses the account plan for source permissions. Missing dates and topics are recorded as scope notes and can require further checks. A validated draft with passing quality checks and no remaining blocking risks may be released automatically. Missing user facts can produce a clarification request. Conflicts, unsupported citations, unavailable checks or unresolved risks can result in pending review. Store.finish revalidates the policy and access before release. Review drafts remain private.

## Network calls

vector_store.JinaEmbedder._embed sends embedding requests to Jina. PineconeStore.request performs index requests used by search. JinaReranker.rerank sends candidate passages to Jina. GeminiClient._complete sends generation and verification requests to Google. NemoGuard.check can invoke configured guardrails. Timings in WORKFLOW_LATENCY.md cover the measured run.

## What the nested calls do

### Browser and API

Composer.submit prevents the form default, rejects blank input, sets busy state and calls client.submit. The client sends a POST to /queries with the question and optional parent ID. The API authenticates the bearer token through current_user and uses the stored user plan. Store.enqueue writes the queued job and links its conversation. public_query removes private draft and evidence fields from the response. React updates the conversation and polls for changes.

### Worker and retrieval

Worker.run_once calls Store.claim to atomically take one queued job. It sanitizes the job and wraps _run_job in telemetry. _run_job calls NemoGuard.check for input screening, then checks smalltalk_reply for local greetings. It constructs RetrievalService if the corpus has changed or the service is cold. Store.conversation_context loads permitted prior turns. Follow-up questions are prefixed with recent user questions for retrieval.

RetrievalService.retrieve filters records by plan. BM25.scores ranks lexical matches using precomputed term statistics. JinaEmbedder.encode prepares query vectors and _embed calls the Jina embeddings endpoint. PineconeStore.search uses request to query permitted namespaces and hydrates results against the local snapshot. reciprocal_rank_fusion combines rankings. JinaReranker.rerank sends candidates to Jina and orders them by relevance. focused_books selects supporting passages. check_updates examines applicable notification records. notification_context and update_context assemble the permitted context within the token budget.

### Generation and decisions

DraftingService.draft checks configuration, plan permissions, citation IDs, context budget and firm-content opt-in. GeminiClient.generate calls _complete to POST the prompt and evidence to Google. _complete parses candidate JSON and usage metadata. validate_answer checks the answer schema and exact evidence quotes. render_answer formats the draft. risk_reasons checks source coverage, conflicts, opinions and applicable scope. GeminiClient.verify may call _complete again for a structured quality verdict. checked_verdict validates the verdict against the claims. The draft may request missing user facts or be routed for review. Worker._run_job calls NemoGuard.check for output screening and Store.finish to persist the outcome.

Store.finish checks the job revision and current plan, validates citations and rechecks the automatic release policy. Approved answers receive public citations. Pending review keeps the draft private. Store.decide handles an admin decision and records a review event. React displays the resulting status on the next poll.

### Guardrails and network latency

NemoGuard.check initializes or reuses the configured rails runtime and runs input or output checks. Configured remote guardrails can make additional HTTP requests. Jina embedding, Pinecone search and Jina reranking are separate network operations. Gemini generation and optional verification each require a network request. The existing retrieval timer includes embedding, search and reranking. The worker timer includes additional checks and initialization. Missing timers cannot be interpreted as zero cost.

The generated reference below enumerates nested calls and their source lines. Some entries are ingestion, administration or helper functions used only on specific branches. Check the source for branch conditions.

## Function internals

### api.py

- **public_query** (line 42)
  - Calls `json.loads`, `messages.get`, `timestamp`.
  - Inputs row.
- **create_app** (line 65)
  - Calls `Settings.local`, `Store`, `DraftingService`, `Telemetry`, `Worker`, `RetrievalService`, `NemoGuard`, `Publications`, `Uploads`, `UploadWorker`, `SyncJobs`, `SyncWorker`, `import_notifications`, `PASSWORDS.hash`, `HTTPBearer`, `sync_worker.start`, `worker.start`, `upload_worker.start`, `worker.close`, `sync_worker.close`, `upload_worker.close`, `FastAPI`, `app.exception_handler`, `JSONResponse`, `exc.errors`, `Depends`, `ValueError`, `store.user`, `token_user_id`, `HTTPException`, `secrets.compare_digest`, `credentials.credentials.encode`, `settings.notification_sync_secret.encode`, `app.post`, `Header`, `sync_jobs.enqueue`, `sync_worker.wake.set`, `app.get`, `sync_jobs.get`, `sync_jobs.list`, `drafter.configuration_status`, `PASSWORDS.verify`, `body.password.get_secret_value`, `issue_token`, `Query`, `notification_catalog`, `corpus`, `store.create_user`, `store.users`, `app.patch`, `store.set_plan`, `worker.guard.mask_input`, `store.enqueue`, `body.as_of.isoformat`, `dict.fromkeys`, `worker.wake_event.set`, `public_query`, `store.queries`, `store.query`, `admin_query`, `app.put`, `store.draft`, `store.decide`, `store.requeue`, `Corpus`, `r.get`, `corpus().sources.values`, `uploads.list`, `uploads.reserve`, `uploads.get`, `request.headers.get('content-type', '').split(';')[0].lower`, `request.headers.get('content-type', '').split`, `request.headers.get`, `bytearray`, `request.stream`, `chunks.extend`, `run_in_threadpool`, `bytes`, `upload_worker.wake.set`, `uploads.detail`, `publications.pdf`, `FileResponse`, `uploads.retry`, `uploads.review_book`, `corpus().pdf_path`, `publications.list_sources`, `publications.detail`, `publications.review`, `publications.reject`, `publications.active`, `publications.list_publications`, `publications.prepare`, `publications.activate`, `(frontend / 'index.html').is_file`, `app.mount`, `StaticFiles`.
  - Inputs settings, store, service_factory, drafter, publications, sync_runner, upload_parser.

### service.py

- **Corpus.__init__** (line 27)
  - Calls `root.resolve`, `(self.root / 'data/app/corpus.json').read_bytes`, `hashlib.sha256(raw).hexdigest`, `hashlib.sha256`, `json.loads`, `ValueError`.
  - Inputs root, bundle.
- **Corpus.pdf_path** (line 44)
  - Calls `self.sources.get`, `StateError`, `(self.root / source['pdf_path']).resolve`, `path.is_relative_to`, `(self.root / 'data/sources').resolve`, `path.suffix.lower`, `path.is_file`, `hashlib.sha256(path.read_bytes()).hexdigest`, `hashlib.sha256`, `path.read_bytes`.
  - Inputs document_id.
- **RetrievalService.__init__** (line 59)
  - Calls `Corpus`, `load_budget_tokenizer`, `threading.Lock`, `JinaReranker`, `allowed`, `BM25`, `app_jina`, `PineconeStore`, `Snapshot`, `time.monotonic`, `stage`, `self.pinecone.connect`, `log.info`.
  - Inputs settings.
- **RetrievalService.is_current** (line 82) — A publication is an atomic file replacement; refresh between jobs.
  - Calls `(self.corpus.root / 'data/app/corpus.json').read_bytes`, `hashlib.sha256(raw).hexdigest`, `hashlib.sha256`.
  - Inputs .
- **RetrievalService.trace_passages** (line 87) — One stable ID per passage, with a short preview for large candidate lists.
  - Calls `record.get`, `mask_trace_io`, `self.corpus.sources.get`, `result.append`, `source.get`.
  - Inputs records.
- **RetrievalService.retrieve** (line 100)
  - Calls `ValueError`, `redact_sensitive`, `time.monotonic`, `allowed`, `stage`, `keyword_index.scores`, `keyword_candidates`, `bm25_terms`, `zip`, `self.trace_passages`, `hit.update`, `span.detail`, `self.jina.encode`, `namespaces_for`, `self.pinecone.search`, `(passages @ query).tolist`, `BM25(permitted).scores`, `BM25`, `canonical.get`, `dense.append`, `reciprocal_rank_fusion`, `check_updates`, `self.reranker.rerank`, `span.update`, `reranking.get`, `scores.get`, `notification_context`, `focused_books`, `update_context`, `reasons.append`, `citations.append`, `record.get`, `sanitize_payload`.
  - Inputs question, topics, as_of, plan.
- **Worker.__init__** (line 254)
  - Calls `Telemetry`, `threading.Event`.
  - Inputs store, service_factory, drafter, guard, telemetry.
- **Worker.run_once** (line 262)
  - Calls `self.store.claim`, `sanitize_payload`, `self.telemetry.trace`, `self._run_job`, `self.store.query`, `json.loads`, `span.update`, `packet.get`.
  - Inputs .
- **Worker._run_job** (line 286)
  - Calls `json.loads`, `time.monotonic`, `self.guard.check`, `packet['delivery'].update`, `self.store.finish`, `smalltalk_reply`, `getattr(self.service, 'is_current', lambda: True)`, `stage`, `self.service_factory`, `self.store.conversation_context`, `job.get`, `' | '.join`, `self.service.retrieve`, `log.error`, `packet.setdefault`, `reasons.append`, `self.store.job_current`, `self.drafter.draft`, `packet.setdefault('review_reasons', []).append`, `packet.get('delivery', {}).get`, `packet.get`, `packet.setdefault('timings', {}).update`, `time.time`, `span.detail`.
  - Inputs job.
- **Worker.start** (line 363)
  - Calls `self.store.recover_processing`, `self.guard.check`, `self.stop_event.is_set`, `self.run_once`, `self.wake_event.wait`, `self.wake_event.clear`, `threading.Thread`, `self.thread.start`.
  - Inputs .
- **Worker.close** (line 384)
  - Calls `self.stop_event.set`, `self.wake_event.set`, `self.thread.join`, `self.telemetry.close`, `callable`, `self.guard.close`.
  - Inputs .

### generation.py

- **gemini_response_schema** (line 120) — Keep the wire grammar small; the full Pydantic model validates output.
  - Calls `simplify`, `node.items`, `GeneratedAnswer.model_json_schema`.
  - Inputs .
- **GeminiClient.__init__** (line 141)
  - Calls `requests.Session`.
  - Inputs settings, session.
- **GeminiClient.generate** (line 145)
  - Calls `stage`, `span.detail`, `self._complete`, `gemini_response_schema`, `span.update`, `self._usage`, `self._trace_result`.
  - Inputs data.
- **GeminiClient.verify** (line 153)
  - Calls `stage`, `span.detail`, `self._complete`, `QualityVerdict.model_json_schema`, `span.update`, `self._usage`, `self._trace_result`.
  - Inputs data.
- **GeminiClient._trace_result** (line 162)
  - Calls `schema.model_validate(result).model_dump`, `schema.model_validate`, `span.detail`.
  - Inputs span, result, schema.
- **GeminiClient._usage** (line 171)
  - Calls `usage.get`.
  - Inputs usage.
- **GeminiClient._complete** (line 175)
  - Calls `GenerationError`, `sanitize_payload`, `json.dumps`, `self.settings.gemini_model.startswith`, `self.session.post`, `response.json`, `payload.get('promptFeedback', {}).get`, `payload.get`, `r.get`, `candidate.get`, `part.get`, `''.join`, `json.loads`, `payload.get('usageMetadata', {}).items`.
  - Inputs data, prompt, schema.
- **normalized_quote** (line 227)
  - Calls `unicodedata.normalize`, `re.sub`, `' '.join`, `text.split`.
  - Inputs text.
- **checked_text** (line 236)
  - Calls `validate_public_text`, `GenerationError`, `re.search`.
  - Inputs text.
- **validate_answer** (line 245)
  - Calls `GeneratedAnswer.model_validate`, `GenerationError`, `checked_text`, `citations.get`, `normalized_quote`, `seen.add`.
  - Inputs raw, citations.
- **render_answer** (line 279)
  - Calls `' '.join`, `dict.fromkeys`, `sections.append`, `'\n'.join`, `'\n\n'.join`.
  - Inputs result.
- **DraftingService.__init__** (line 292)
  - Calls `GeminiClient`.
  - Inputs settings, provider.
- **DraftingService.configuration_status** (line 296)
  - Calls no other functions.
  - Inputs .
- **DraftingService.draft** (line 301)
  - Calls `sanitize_payload`, `copy.deepcopy`, `packet.setdefault`, `packet.pop`, `self.configuration_status`, `GenerationError`, `packet.get`, `re.fullmatch`, `allowed`, `source.get('excerpt', '').strip`, `source.get`, `json.loads`, `c.get`, `job.get`, `json.dumps`, `time.monotonic`, `self.provider.generate`, `validate_answer`, `result.model_dump`, `reasons.extend`, `reasons.append`, `render_answer`, `risk_reasons`, `callable`, `self.provider.verify`, `claims_for_check`, `checked_verdict`, `dict.fromkeys`, `quality.get('verdict', {}).get`, `quality.get`, `quality['verdict'].get`, `checked_text`, `packet['delivery'].update`, `reasons.clear`.
  - Inputs job, packet.

### quality.py

- **smalltalk_reply** (line 60)
  - Calls `re.sub('[^\\w\\s]', '', question.casefold()).strip`, `re.sub`, `question.casefold`.
  - Inputs question.
- **claims_for_check** (line 69)
  - Calls `answer.get`.
  - Inputs answer.
- **checked_verdict** (line 75) — Return fixed reason codes; never trust a model-selected release flag.
  - Calls `QualityVerdict.model_validate`, `claims_for_check`, `reasons.append`.
  - Inputs answer, raw.
- **risk_reasons** (line 99)
  - Calls `packet.get`, `answer.get`, `checked_verdict`, `quality.get`, `quality.get('verdict', {}).get`, `reasons.remove`, `claims_for_check`, `reasons.append`, `source.get`, `' '.join`, `re.search`, `dict.fromkeys`.
  - Inputs question, packet.

### vector_store.py

- **namespaces_for** (line 31)
  - Calls `ValueError`.
  - Inputs plan.
- **digest** (line 37)
  - Calls `hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest`, `hashlib.sha256`, `json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode`, `json.dumps`.
  - Inputs value.
- **app_jina** (line 41)
  - Calls `_AppJina`, `Path`.
  - Inputs root.
- **_AppJina.__init__** (line 48)
  - Calls `(directory / 'jina_cache.json').exists`, `super().__init__`, `super`, `directory.mkdir`, `closing`, `sqlite3.connect`, `db.execute`.
  - Inputs data.
- **_AppJina.encode** (line 57)
  - Calls `redact_sensitive`, `hashlib.sha256(json.dumps([self.model, task, text], ensure_ascii=False).encode()).hexdigest`, `hashlib.sha256`, `json.dumps([self.model, task, text], ensure_ascii=False).encode`, `json.dumps`, `zip`, `closing`, `sqlite3.connect`, `db.execute('SELECT vector FROM embeddings WHERE key = ?', (key,)).fetchone`, `db.execute`, `json.loads`, `self._embed`, `self._normalized`, `db.executemany`, `self.cache.update`.
  - Inputs texts, task.
- **_AppJina._normalized** (line 85)
  - Calls `np.array`, `ValueError`, `np.linalg.norm`, `np.isfinite(array).all`, `np.isfinite`, `(norms == 0).any`.
  - Inputs vectors.
- **_AppJina._embed** (line 98)
  - Calls `time.perf_counter`, `requests.post`, `RuntimeError`, `response.json`, `ValueError`, `payload.get('usage', {}).get`, `payload.get`.
  - Inputs inputs, task.
- **Snapshot.__init__** (line 117)
  - Calls `digest`, `ValueError`, `chunks.add`, `self.namespaces.add`, `self.vector_id`.
  - Inputs bundle.
- **Snapshot.vector_id** (line 134)
  - Calls `digest`.
  - Inputs record.
- **Snapshot.metadata** (line 137)
  - Calls `digest`.
  - Inputs record.
- **PineconeStore.__init__** (line 146)
  - Calls `re.fullmatch`, `ValueError`, `os.environ.get`, `requests.Session`.
  - Inputs snapshot, name, key, session.
- **PineconeStore.request** (line 157)
  - Calls `ValueError`, `path.startswith`, `path.strip`, `time.monotonic`, `self.session.request`, `log.warning`, `RuntimeError`, `time.sleep`, `response.json`, `payload.get`, `usage.get`.
  - Inputs method, path, body, params, data, missing_ok.
- **PineconeStore.describe** (line 201)
  - Calls `self.request`.
  - Inputs missing_ok.
- **PineconeStore.create** (line 204)
  - Calls `self.request`.
  - Inputs .
- **PineconeStore.connect** (line 211)
  - Calls `self.describe`, `info.get`, `info.get('tags', {}).get`, `ValueError`, `info.get('status', {}).get`, `urlsplit`, `re.fullmatch`, `host.endswith`.
  - Inputs .
- **PineconeStore.vector** (line 228)
  - Calls `math.isfinite`, `ValueError`.
  - Inputs values.
- **PineconeStore.upsert** (line 234)
  - Calls `ValueError`, `NAMESPACES.values`, `zip`, `batches[NAMESPACES[record['source_type']]].append`, `self.snapshot.vector_id`, `self.vector`, `self.snapshot.metadata`, `batches.items`, `self.request`, `result.get`.
  - Inputs embeddings.
- **PineconeStore.search** (line 250) — Return sorted union of top_k PER allowed namespace, hydrated locally.
  - Calls `namespaces_for`, `ValueError`, `self.vector`, `self.request`, `result.get`, `log.error`, `self.snapshot.by_id.get`, `match.get`, `allowed`, `self.snapshot.metadata`, `math.isfinite`, `seen.add`, `found.append`.
  - Inputs query_vector, plan, top_k.
- **PineconeStore.verify_records** (line 282) — Fetch every expected vector, not just eventually-consistent counts.
  - Calls `NAMESPACES.values`, `self.snapshot.by_id.items`, `expected[NAMESPACES[record['source_type']]].append`, `zip`, `expected.items`, `self.request`, `result.get`, `ValueError`, `row.get`, `self.snapshot.metadata`, `self.vector`, `abs`.
  - Inputs embeddings.

### rerank.py

- **RerankFailure.__init__** (line 15)
  - Calls `super().__init__`, `super`.
  - Inputs code.
- **JinaReranker.__init__** (line 21)
  - Calls `os.environ.get`, `requests.Session`, `OrderedDict`.
  - Inputs model, key, session.
- **JinaReranker.rerank** (line 27)
  - Calls `redact_sensitive`, `RuntimeError`, `hashlib.sha256(json.dumps([self.model, question, documents, top_n], ensure_ascii=False).encode()).hexdigest`, `hashlib.sha256`, `json.dumps([self.model, question, documents, top_n], ensure_ascii=False).encode`, `json.dumps`, `time.monotonic`, `self.cache.pop`, `self.session.post`, `RerankFailure`, `getattr(response, 'headers', {}).get`, `retry.isdigit`, `time.sleep`, `response.json().get`, `response.json`, `r.get`, `math.isfinite`, `ValueError`, `self.cache.popitem`.
  - Inputs question, records, top_n.

### guardrails.py

- **input_block_reason** (line 37)
  - Calls `text.strip`, `INJECTION.search`, `OFF_DOMAIN.search`, `GST_TOPIC.search`.
  - Inputs text.
- **input_allowed** (line 47)
  - Calls `input_block_reason`.
  - Inputs text.
- **output_block_reason** (line 51)
  - Calls `text.strip`, `redact_sensitive`, `re.search`.
  - Inputs text.
- **output_allowed** (line 61)
  - Calls `output_block_reason`.
  - Inputs text.
- **NemoGuard.__init__** (line 66)
  - Calls `threading.Lock`, `ContextVar`.
  - Inputs enabled.
- **NemoGuard.mask_input** (line 78) — Run the NeMo masking policy at intake without loading the rail runtime.
  - Calls `redact_sensitive`.
  - Inputs text.
- **NemoGuard._nvidia_request** (line 82)
  - Calls `requests.post`, `response.json`.
  - Inputs endpoint, body.
- **NemoGuard._nvidia_verdict** (line 101)
  - Calls `mask_trace_io`, `self._nvidia_request`, `self._content_safety_verdict`, `payload.get`, `math.isfinite`.
  - Inputs text.
- **NemoGuard._lightning_verdict** (line 128)
  - Calls `self._nvidia_request`, `mask_trace_io`, `_LIGHTNING_VERDICT.fullmatch`, `choice.get`, `match[1].upper`.
  - Inputs text.
- **NemoGuard._lightning_allowed** (line 152)
  - Calls `stage`, `self._lightning_verdict`, `input_allowed`, `decision.update`, `span.update`, `span.detail`.
  - Inputs text, decision.
- **NemoGuard._content_safety_verdict** (line 169)
  - Calls `_USER_SAFETY.findall`, `choice.get`, `matches[0].casefold`.
  - Inputs payload.
- **NemoGuard._shadow_check** (line 180)
  - Calls `time.monotonic`, `stage`, `self._nvidia_verdict`, `span.update`, `span.detail`.
  - Inputs text, local_status.
- **NemoGuard._load** (line 191)
  - Calls `RailsConfig.from_path`, `Path(__file__).with_name`, `Path`, `LLMRails`, `action`, `self.mask_input`, `context.get`, `self._input_decision.get`, `text.strip`, `self._lightning_allowed`, `input_allowed`, `output_allowed`, `(context or {}).get`, `self.rails.register_action`.
  - Inputs .
- **NemoGuard.check** (line 222)
  - Calls `time.monotonic`, `stage`, `asyncio.new_event_loop`, `self._load`, `self._input_decision.set`, `self.rails.check_async`, `self._input_decision.reset`, `self.loop.run_until_complete`, `run`, `self.mask_input`, `(decision or {}).get`, `span.update`, `rule`, `span.detail`, `self._shadow_check`.
  - Inputs direction, text.
- **NemoGuard.close** (line 265)
  - Calls `self.loop.close`.
  - Inputs .

### store.py

- **StateError.__init__** (line 11)
  - Calls `super().__init__`, `super`.
  - Inputs status, code.
- **Store.__init__** (line 19)
  - Calls `path.parent.mkdir`, `self.connection`, `db.executescript`.
  - Inputs path, clock.
- **Store.connection** (line 52)
  - Calls `sqlite3.connect`, `db.execute`, `db.close`.
  - Inputs .
- **Store.user** (line 62)
  - Calls `self.connection`, `db.execute('SELECT * FROM users WHERE id=?' if user_id else 'SELECT * FROM users WHERE username=?', (user_id or username,)).fetchone`, `db.execute`.
  - Inputs user_id, username.
- **Store.users** (line 68)
  - Calls `self.connection`, `db.execute`.
  - Inputs .
- **Store.create_user** (line 72)
  - Calls `self.connection`, `db.execute`, `db.execute("SELECT 1 FROM users WHERE role='admin' LIMIT 1").fetchone`, `StateError`, `uuid4`, `self.clock`, `self.user`.
  - Inputs username, password_hash, plan, role, bootstrap.
- **Store.set_plan** (line 85)
  - Calls `self.connection`, `db.execute`, `StateError`, `self.user`.
  - Inputs user_id, plan.
- **Store.enqueue** (line 91)
  - Calls `redact_sensitive`, `self.clock`, `uuid4`, `self.connection`, `db.execute('SELECT * FROM queries WHERE id=? AND user_id=?', (parent_id, user_id)).fetchone`, `db.execute`, `self._live`, `json.dumps`, `self.query`.
  - Inputs user_id, question, as_of, topics, parent_id.
- **Store._live** (line 106)
  - Calls `StateError`, `self.clock`.
  - Inputs row.
- **Store.query** (line 112)
  - Calls `self.connection`, `db.execute('SELECT q.*,u.username FROM queries q JOIN users u ON u.id=q.user_id WHERE q.id=?' + (' AND q.user_id=?' if user_id else ''), (query_id, user_id) if user_id else (query_id,)).fetchone`, `db.execute`, `self._live`.
  - Inputs query_id, user_id.
- **Store.queries** (line 119)
  - Calls `self.clock`, `terms.append`, `args.append`, `self.connection`, `db.execute`, `' AND '.join`.
  - Inputs user_id, conversation_id, review_only, limit, offset.
- **Store.conversation_context** (line 133) — Bounded ancestor turns, owner/expiry checked; old Pro answers excluded after downgrade.
  - Calls `self.connection`, `seen.add`, `db.execute('SELECT question,answer_text,citations,status,parent_query_id,public_message FROM queries WHERE id=? AND user_id=? AND expires_at>?', (parent_id, user_id, self.clock())).fetchone`, `db.execute`, `self.clock`, `json.loads`, `c.get`, `turns.append`, `re.sub`, `groups.append`, `sanitize_payload`, `reversed`.
  - Inputs parent_id, user_id, plan.
- **Store.recover_processing** (line 157)
  - Calls `self.connection`, `db.execute`.
  - Inputs .
- **Store.claim** (line 162)
  - Calls `self.connection`, `db.execute`, `db.execute("SELECT q.*,u.plan AS current_plan FROM queries q JOIN users u ON u.id=q.user_id\n                WHERE q.status='queued' AND q.expires_at>? AND u.active=1 ORDER BY q.created_at,q.id LIMIT 1", (self.clock(),)).fetchone`, `self.clock`.
  - Inputs .
- **Store.job_current** (line 173) — Recheck access before an optional external generation call.
  - Calls `self.connection`, `db.execute('SELECT q.*,u.plan AS current_plan,u.active FROM queries q\n                JOIN users u ON u.id=q.user_id WHERE q.id=?', (job['id'],)).fetchone`, `db.execute`, `self.clock`.
  - Inputs job.
- **Store.finish** (line 182)
  - Calls `self.connection`, `db.execute`, `db.execute('SELECT q.*,u.plan AS current_plan,u.active FROM queries q JOIN users u ON u.id=q.user_id WHERE q.id=?', (job['id'],)).fetchone`, `self.clock`, `packet.get('delivery', {}).get`, `packet.get`, `packet['delivery'].get`, `smalltalk_reply`, `generated.get`, `validate_answer`, `QualityVerdict.model_validate`, `ValueError`, `text.strip`, `validate_public_text`, `json.dumps`, `quality.get`, `risk_reasons`, `checked_verdict`, `render_answer`, `dict.fromkeys`, `allowed`, `c.get`, `packet.setdefault('review_reasons', []).append`, `packet.setdefault`, `packet['delivery'].update`.
  - Inputs job, packet, draft_text.
- **Store._review_row** (line 273)
  - Calls `db.execute('SELECT q.*,u.plan AS current_plan FROM queries q JOIN users u ON u.id=q.user_id WHERE q.id=?', (query_id,)).fetchone`, `db.execute`, `self._live`, `StateError`.
  - Inputs db, query_id, revision.
- **Store.draft** (line 280)
  - Calls `self.connection`, `db.execute`, `self._review_row`, `self.clock`, `self._event`, `self.query`.
  - Inputs query_id, revision, text, actor_id.
- **Store._event** (line 288)
  - Calls `db.execute`, `self.clock`, `json.dumps`.
  - Inputs db, query_id, actor_id, action, details.
- **Store.decide** (line 292)
  - Calls `self.connection`, `db.execute`, `self._review_row`, `StateError`, `json.loads`, `packet.get`, `dict.fromkeys`, `available.get`, `allowed`, `citations.append`, `re.findall`, `validate_public_text`, `self.clock`, `json.dumps`, `self._event`, `self.query`.
  - Inputs query_id, revision, action, text, citation_ids, actor_id.
- **Store.requeue** (line 332)
  - Calls `self.connection`, `db.execute`, `db.execute('SELECT * FROM queries WHERE id=?', (query_id,)).fetchone`, `self._live`, `StateError`, `self.clock`, `self._event`, `self.query`.
  - Inputs query_id, revision, actor_id.
- **Store.purge** (line 344)
  - Calls `self.connection`, `db.execute('SELECT count(*) FROM queries WHERE expires_at<=?', (self.clock(),)).fetchone`, `db.execute`, `self.clock`.
  - Inputs apply.
- **validate_public_text** (line 352)
  - Calls `re.search`, `StateError`.
  - Inputs text.

### notifications.py

- **notification_key** (line 19)
  - Calls `re.fullmatch`, `ValueError`.
  - Inputs number.
- **explicit_references** (line 26) — Series is mandatory: Central Tax and Central Tax (Rate) are different.
  - Calls `references`.
  - Inputs text.
- **english_date** (line 31)
  - Calls `'|'.join`, `re.findall`, `ValueError`, `date(int(year), MONTHS[month.lower()], 1 if day.lower() == 'first' else int(re.match('\\d+', day)[0])).isoformat`, `date`, `month.lower`, `day.lower`, `re.match`.
  - Inputs text.
- **source_items** (line 40)
  - Calls `DoclingDocument.load_from_json`, `doc.iterate_items`, `item.export_to_markdown`, `text.strip`, `' | '.join`, `cell.strip`, `line.strip().strip('|').split`, `line.strip().strip`, `line.strip`, `text.splitlines`, `re.fullmatch`, `'\n'.join`.
  - Inputs directory.
- **reviewed_records** (line 62) — Fail on stale anchors; retain full selected clause/table, not a summary.
  - Calls `read_json`, `review.get`, `hashlib.sha256((directory / 'docling.json').read_bytes()).hexdigest`, `hashlib.sha256`, `(directory / 'docling.json').read_bytes`, `ValueError`, `source_items`, `review['anchors'].values`, `items.get`, `normalize`, `notification_key`, `explicit_references`, `english_date`, `seen.add`, `'\n\n'.join`, `dict.fromkeys`, `tokenizer.encode`, `records.append`.
  - Inputs directory, review_path, tokenizer.
- **book_links** (line 119) — Explicit-number candidate links only, not evidence of legal precedence.
  - Calls `by_key.setdefault`, `explicit_references`.
  - Inputs book_records, notification_records.
- **check_updates** (line 131) — Mandatory separate notification lane: independent of book top-K ranking.
  - Calls `ValueError`, `allowed`, `date.fromisoformat`, `eligible.sort`.
  - Inputs records, topic_ids, as_of, plan, links.
- **public_status** (line 159) — No source passages, draft conclusions, internal links, or PDF URLs leak.
  - Calls no other functions.
  - Inputs check.
- **related_amendments** (line 166) — Follow amendment targets within the already authorised, date-filtered set.
  - Calls `defaultdict`, `meta.get`, `children[meta['amends']].add`, `children.get`, `pending.pop`, `pending.append`, `related.add`.
  - Inputs candidates, keys.
- **notification_context** (line 183) — Small context-routing heuristic, NEVER a legal applicability decision.
  - Calls `question.casefold`, `re.search`, `re.escape`, `r['notification']['topic_id'].replace`, `terms.get`, `explicit_references`, `gazette_numbers`, `key.partition`, `number.split`, `keys.add`, `keys.copy`, `keys.update`, `check.get`, `link.get`, `related_amendments`, `matched_topics.update`, `r['notification']['key'].partition`, `order.get`, `series.add`, `next`, `iter`, `r['notification']['key'].startswith`.
  - Inputs check, question, topic_ids, ranked_books, ranked_notifications.
- **update_context** (line 268) — Reserve complete required notification clauses before book context.
  - Calls `ValueError`, `allowed`, `sum`, `tokenizer.encode`, `hashlib.sha256(text.encode()).hexdigest`, `hashlib.sha256`, `text.encode`, `context.append`, `record.get`, `seen.add`, `assemble_context`.
  - Inputs check, ranked_books, tokenizer, budget, plan.
- **qualified_group_covered** (line 304) — Docling refs restart at #/texts/0 in every PDF: match document identity too.
  - Calls `normalize`, `r.get`.
  - Inputs group, records.

### evidence_focus.py

- **_terms** (line 7)
  - Calls `re.findall`, `text.lower`, `'a an and are as at be by do does for from gst how i if in is it of on or should that the this to what when which with'.split`.
  - Inputs text.
- **companion_clauses** (line 12) — Join explanations back to provisions and examples in the leading chapters.
  - Calls `question.lower`, `_terms`, `re.search`, `terms.update`, `expansion.split`, `Counter`, `re.findall`, `dates.append`, `datetime.strptime`, `' '.join(r['headings']).lower`, `' '.join`, `r['text'].lower`, `heading.split('concept of ')[-1].strip`, `heading.split`, `re.match`, `re.sub`, `(date - timedelta(days=1)).strftime`, `timedelta`, `date.strftime`, `candidates.values`.
  - Inputs question, books, pool.
- **focused_books** (line 141)
  - Calls `re.search`, `question.lower`, `companion_clauses`, `_terms`, `unique.values`, `(reranking or {}).get`, `next`, `headings[-1].split`, `{r['chunk_id']: r for r in [books[0], *same, *books[1:]]}.values`.
  - Inputs question, books, pool, selection, reranking.

### benchmark.py

- **normalize** (line 19)
  - Calls `unicodedata.normalize('NFKC', text).lower`, `unicodedata.normalize`, `' '.join`, `text.translate(str.maketrans({'‘': "'", '’': "'", '“': '"', '”': '"'})).split`, `text.translate`, `str.maketrans`.
  - Inputs text.
- **allowed** (line 24)
  - Calls `record.get`.
  - Inputs record, plan.
- **group_covered** (line 29) — Exact quote evidence, restricted to matching original Docling items.
  - Calls `normalize`, `record.get`.
  - Inputs group, records.
- **evidence_recall** (line 45)
  - Calls `sum`, `group_covered`.
  - Inputs groups, records.
- **verify_heldout_freeze** (line 49) — A small local guard against scoring before freeze or retuning afterward.
  - Calls `path.exists`, `ValueError`, `read_json`, `hashlib.sha256(args.questions.read_bytes()).hexdigest`, `hashlib.sha256`, `args.questions.read_bytes`, `freeze['artifact_sha256'].items`, `hashlib.sha256((args.directory / name).read_bytes()).hexdigest`, `(args.directory / name).read_bytes`, `__import__('pathlib').Path`, `__import__`, `freeze.get('code_sha256', {}).items`, `freeze.get`, `hashlib.sha256((code_directory / name).read_bytes()).hexdigest`, `(code_directory / name).read_bytes`, `args.directory.glob`.
  - Inputs args, report.
- **bm25_terms** (line 75)
  - Calls `re.findall`, `normalize`.
  - Inputs text.
- **BM25.__init__** (line 80)
  - Calls `Counter`, `re.findall`, `normalize`, `sum`, `f.values`, `math.log`, `df.items`.
  - Inputs records.
- **BM25.scores** (line 87)
  - Calls `bm25_terms`, `zip`, `freq.get`, `self.idf.get`, `values.append`.
  - Inputs question.
- **Jina.__init__** (line 104)
  - Calls `load_dotenv`, `os.environ.get`, `ValueError`, `read_json`, `self.cache_path.exists`.
  - Inputs directory.
- **Jina.encode** (line 116)
  - Calls `redact_sensitive`, `hashlib.sha256(json.dumps([self.model, task, text], ensure_ascii=False).encode()).hexdigest`, `hashlib.sha256`, `json.dumps([self.model, task, text], ensure_ascii=False).encode`, `json.dumps`, `dict.fromkeys`, `zip`, `time.perf_counter`, `requests.post`, `RuntimeError`, `response.json`, `ValueError`, `self.cache.update`, `payload.get('usage', {}).get`, `payload.get`, `write_json`, `np.array`, `np.linalg.norm`, `np.isfinite(array).all`, `np.isfinite`, `(norms == 0).any`.
  - Inputs texts, task.
- **assemble_context** (line 151)
  - Calls `ValueError`, `allowed`, `record.get`, `contextualize`, `hashlib.sha256(text.encode()).hexdigest`, `hashlib.sha256`, `text.encode`, `tokenizer`, `tokenizer.encode`, `context.append`, `seen.add`, `sum`, `add`, `seen_parent_ids.add`.
  - Inputs hits, units, parents, tokenizer, budget, mode, plan.
- **run_benchmark** (line 212)
  - Calls `read_json`, `questions_file.get`, `ValueError`, `re.fullmatch`, `verify_heldout_freeze`, `AutoTokenizer.from_pretrained`, `group_covered`, `Jina`, `jina.encode`, `hashlib.sha256(args.questions.read_bytes()).hexdigest`, `hashlib.sha256`, `args.questions.read_bytes`, `json.loads`, `(args.directory / f'chunks_{variant}.jsonl').read_text(encoding='utf-8').splitlines`, `(args.directory / f'chunks_{variant}.jsonl').read_text`, `allowed`, `BM25`, `time.perf_counter`, `(dense_vectors @ query_vectors[index]).tolist`, `ranker.scores`, `assemble_context`, `next`, `evidence_recall`, `rows.append`, `zip`, `sum`, `average`, `write_json`, `output['variants'].items`.
  - Inputs args.

### token_budget.py

- **BudgetTokenizer.__init__** (line 7)
  - Calls `Tokenizer.from_file`, `self.tokenizer.no_truncation`, `self.tokenizer.no_padding`.
  - Inputs path.
- **BudgetTokenizer.encode** (line 12)
  - Calls `self.tokenizer.encode`.
  - Inputs text, add_special_tokens.
- **BudgetTokenizer.__call__** (line 15)
  - Calls `self.tokenizer.encode`.
  - Inputs text, add_special_tokens, return_offsets_mapping.
- **load_budget_tokenizer** (line 20)
  - Calls `try_to_load_from_cache`, `ValueError`, `BudgetTokenizer`.
  - Inputs .

### privacy.py

- **_identifier** (line 10)
  - Calls `re.compile`, `_SEP.join`.
  - Inputs parts.
- **redact_sensitive** (line 20)
  - Calls `TypeError`, `unicodedata.normalize`, `pattern.sub`.
  - Inputs text.
- **sanitize_payload** (line 33) — Mask text values recursively; never inspect/log credentials in headers.
  - Calls `redact_sensitive`, `sanitize_payload`, `value.items`.
  - Inputs value.
- **require_sanitized** (line 46)
  - Calls `sanitize_payload`, `ValueError`.
  - Inputs value.

### models.py

- **Credentials.canonical_username** (line 22)
  - Calls `field_validator`, `value.lower`.
  - Inputs cls, value.
- **NotificationClause.check_evidence** (line 131)
  - Calls `model_validator`, `ValueError`.
  - Inputs .
- **UploadReservation.check_series_number** (line 180)
  - Calls `model_validator`, `ValueError`.
  - Inputs .
- **BookReview.approval_checks** (line 195)
  - Calls `model_validator`, `ValueError`.
  - Inputs .

## React references

Composer.submit sends the request. Client.submit and Client.request handle HTTP and authentication. QueryPair renders the answer or status. StateBadge labels delivery state. The polling effect in App refreshes queries while work is pending. The animated LoaderCircle appears for queued and processing states.
