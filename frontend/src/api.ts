import type { AdminQuery, Client, Decision, Health, Plan, Query, Question, Source, User,
  IncomingSource, SourceDetail, SourceReview, SourceDecision, CorpusStatus, Publication, SyncJob, SyncStatus,
  UploadedSource, UploadDetail, UploadSpec, BookDecision, PublishedNotification } from './types';

export class ApiError extends Error {
  constructor(public status: number, public code: string) { super(code); }
}

// Keep the progress boundary public even if a server accidentally includes private fields.
function publicStreamRows(value: unknown): Query[] {
  if (!Array.isArray(value)) throw new Error('invalid_query_stream_rows');
  return value.map((row) => {
    if (!row || typeof row !== 'object' ||
        !['id', 'conversation_id', 'question', 'status', 'message', 'created_at', 'expires_at'].every(key => typeof row[key] === 'string') ||
        ![row.parent_query_id, row.as_of, row.answer, row.approval_kind].every(item => item === null || typeof item === 'string') ||
        !Array.isArray(row.topic_ids) || !row.topic_ids.every((item: unknown) => typeof item === 'string') || !Array.isArray(row.citations)) {
      throw new Error('invalid_query_stream_rows');
    }
    const approved = row.status === 'approved';
    const citations = approved ? row.citations.map((citation: Query['citations'][number]) => {
      if (!citation || typeof citation.citation_id !== 'string' || typeof citation.source_name !== 'string' ||
          !['icai_book', 'firm_book', 'notification'].includes(citation.source_type) ||
          !Array.isArray(citation.pages) || !citation.pages.every(page => Number.isInteger(page) && page > 0)) throw new Error('invalid_query_stream_citations');
      return { citation_id: citation.citation_id, source_name: citation.source_name, source_type: citation.source_type, pages: citation.pages };
    }) : [];
    return { id: row.id, conversation_id: row.conversation_id, parent_query_id: row.parent_query_id,
      question: row.question, as_of: row.as_of, topic_ids: row.topic_ids, status: row.status, message: row.message,
      answer: approved ? row.answer : null, citations, approval_kind: approved ? row.approval_kind : null,
      created_at: row.created_at, expires_at: row.expires_at };
  });
}

export function uploadLimit() {
  return import.meta.env.MODE === 'vercel'
    ? { bytes: 4_000_000, label: '4 MB' }
    : { bytes: 25 * 1024 * 1024, label: '25 MB' };
}

const messages: Record<string, string> = {
  hosting_storage_unconfigured: 'This hosted workspace is not connected to persistent storage yet. Sign-in and live research will be available once hosting setup is complete.',
  gateway_upload_too_large: 'This hosted workspace accepts PDFs up to 4 MB. Split the document into chapter PDFs.',
  hosting_backend_unavailable: 'The research service is temporarily unavailable. Please try again shortly.',
  invalid_credentials: 'That username or password was not recognised.',
  invalid_or_expired_credentials: 'Your session has ended. Please sign in again.',
  query_expired: 'This answer has passed its 30-day retention window.',
  admin_required: 'This action requires an administrator account.',
  username_already_exists: 'That username is already in use.',
  review_state_or_revision_changed: 'This review changed in another session. Refresh before continuing.',
  access_changed_reprocess_required: 'The user’s plan changed. Reprocess this question before approval.',
  approval_requires_answer_and_citations: 'Add an answer and select its supporting sources.',
  citation_not_in_permitted_query_evidence: 'A selected citation is not available to this user. Reprocess the question.',
  inline_citations_must_be_in_approval_selection: 'Select every source referenced by an inline [S…] citation.',
  public_answer_must_not_contain_links: 'Remove URLs and PDF links from the public answer. They are admin-only.',
  registered_corpus_unavailable: 'Prepare the corpus before using the source library.',
  stale_source_review_revision: 'Another admin changed this source review. Reload it before continuing.',
  stale_stage_digest: 'The parsed source changed. Reload and check the original again.',
  stale_source_review_revision_or_stage: 'This source changed. Reload it before sending a decision.',
  active_corpus_changed: 'The active corpus changed. Refresh before preparing or activating a publication.',
  active_source_review_frozen_requires_revision_policy: 'This source is already active. Its review is frozen; replacement requires a separate revision workflow.',
  complete_reviewed_clause_exceeds_512_tokens: 'This complete clause exceeds 512 tokens with its anchors. Review the clause boundaries; do not silently drop conditions or exceptions.',
  review_anchor_not_on_claimed_source_page: 'An evidence quote does not match its selected source item and page.',
  review_date_not_supported: 'A date does not match its selected source quote.',
  review_date_evidence_ambiguous: 'The date quote is ambiguous. Select a short, exact date excerpt.',
  notification_identity_not_supported: 'The identity quote does not support this notification number and series.',
  amendment_target_not_supported: 'The amendment target does not match its source quote.',
  retrospective_effect_requires_separate_policy: 'Confirm the earlier effective date and quote the original clause that expressly states it.',
  corrigendum_or_series_requires_separate_policy: 'This document type or series needs a separate review policy.',
  notification_already_present_requires_revision_policy: 'This notification is already in the corpus. A replacement workflow is needed.',
  source_review_missing_or_changed: 'A selected source review is missing or changed. Refresh the selection.',
  publication_not_verified_for_current_retriever: 'Verify this snapshot for the currently configured retrieval backend before activation.',
  publication_base_digest_mismatch: 'The selected snapshot belongs to a different base. Refresh publications before continuing.',
  activation_verification_failed: 'Activation verification failed. The previous corpus remains active; check the backend.',
  sync_job_in_progress: 'An import is already queued or running. Refresh import history instead of starting another.',
  notification_sync_disabled: 'The hosted import worker is disabled. Configure it on the backend first.',
  notification_sync_worker_unavailable: 'The import worker is unavailable. Check the backend and refresh.',
  ingestion_operation_conflict: 'Ingestion storage is busy. Wait for the current import or publication, then refresh.',
  ingestion_registry_unavailable: 'The ingestion registry is unavailable. Check persistent backend storage before retrying.',
  upload_worker_unavailable: 'The PDF parsing worker is unavailable. Enable it on the backend before uploading.',
  invalid_uploaded_pdf: 'This file is not a structurally valid PDF. Export a valid PDF and try again.',
  uploaded_pdf_size_limit: 'Choose a PDF no larger than 25 MB.',
  uploaded_pdf_page_limit: 'Choose a PDF with 1–500 pages. Split larger books into chapter PDFs.',
  encrypted_pdf_not_supported: 'Password-protected PDFs are not supported. Supply an authorised, unencrypted copy.',
  active_pdf_content_not_supported: 'This PDF contains active or embedded content. Supply a plain document-only PDF.',
  upload_size_or_digest_mismatch: 'The transferred file does not match the reservation. Select the same original file and retry.',
  pdf_already_registered: 'This exact PDF is already registered. No duplicate publication was created.',
  source_hash_conflicting_classification: 'This PDF is already assigned another source type. It cannot be relabelled to change access.',
  replacement_source_type_mismatch: 'A replacement must keep the original source type and plan restriction.',
  replacement_target_not_active: 'That replacement target is no longer active. Refresh the library.',
  replacement_target_changed: 'The target changed after this upload was reserved. Refresh and reserve a replacement against the current version.',
  replacement_notification_identity_changed: 'A replacement notification must retain the original notification identity.',
  uploaded_chunk_review_failed: 'A chunk failed provenance or size checks. Inspect the parse; do not approve an incomplete source.',
  notification_identity_required: 'Enter the notification series, number and year. They will be checked against source quotes during review.',
};
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError && error.code === 'uploaded_pdf_size_limit') return `Choose a non-empty PDF no larger than ${uploadLimit().label}.`;
  if (error instanceof ApiError) return messages[error.code] || (error.status === 422
    ? 'Check the form fields and try again.' : error.status === 404 ? 'This item is no longer available.' : 'The request could not be completed. Please refresh and try again.');
  return error instanceof Error && error.message === 'sample_pdf_unavailable'
    ? 'PDF viewing uses the real backend. The sample preview contains no PDF files.'
    : 'Could not reach the API. Check that the backend is running.';
}

export class ApiClient implements Client {
  sample = false;
  private token = '';
  private queryStreams = new Set<() => void>();
  // Public same-origin routing; internal runtime service bindings never enter the browser bundle.
  constructor(private base = import.meta.env.DEV || import.meta.env.MODE === 'vercel' ? '/api' : '', private expired: () => void = () => {}) {}

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    const tokenUsed = this.token;
    if (tokenUsed) headers.set('Authorization', `Bearer ${tokenUsed}`);
    if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
    const started = performance.now();
    let response: Response;
    try {
      response = await fetch(this.base + path, { ...init, headers, cache: 'no-store', credentials: 'omit' });
      console.info('[BharatGST timing]', { event: 'api.response', method: init.method || 'GET',
        durationMs: Math.round(performance.now() - started), status: response.status,
        requestId: response.headers.get('X-Request-ID'), queryId: response.headers.get('X-Query-ID') });
    } catch (error) {
      console.info('[BharatGST timing]', { event: 'api.failed', durationMs: Math.round(performance.now() - started) });
      throw error;
    }
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      if (response.status === 401 && path !== '/auth/token' && tokenUsed === this.token) { this.logout(); this.expired(); }
      throw new ApiError(response.status, data.error || data.detail || 'request_failed');
    }
    return response.json() as Promise<T>;
  }

  async login(username: string, password: string) {
    // Memory only: no token, credential or source content in web storage.
    this.logout();
    const result = await this.request<{ access_token: string }>('/auth/token', { method: 'POST', body: JSON.stringify({ username, password }) });
    this.token = result.access_token;
    try { return await this.me(); } catch (error) { this.logout(); throw error; }
  }
  logout() { this.token = ''; for (const stop of this.queryStreams) stop(); }
  me() { return this.request<User>('/me'); }
  health() { return this.request<Health>('/health'); }
  async notifications() {
    const rows: PublishedNotification[] = [];
    for (let offset = 0; ; offset += 100) {
      const page = await this.request<PublishedNotification[]>(`/notifications?limit=100&offset=${offset}`);
      rows.push(...page); if (page.length < 100) return rows;
    }
  }
  async queries() {
    // Page through the API's 100-row maximum, instead of silently dropping older chats.
    const rows: Query[] = [];
    for (let offset = 0; ; offset += 100) {
      const page = await this.request<Query[]>(`/queries?limit=100&offset=${offset}`);
      rows.push(...page);
      if (page.length < 100) return rows;
    }
  }
  watchQueries(callback: (rows: Query[]) => void, onError?: (error: unknown) => void): () => void {
    const tokenUsed = this.token;
    let stopped = false;
    let controller: AbortController | undefined;
    let reader: ReadableStreamDefaultReader<Uint8Array> | undefined;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let delay = 1000;
    const current = () => !stopped && !!tokenUsed && tokenUsed === this.token;
    const stop = () => {
      stopped = true; clearTimeout(timer); controller?.abort();
      void reader?.cancel().catch(() => {});
      this.queryStreams.delete(stop);
    };
    this.queryStreams.add(stop);
    const connect = async () => {
      if (!current()) { stop(); return; }
      controller = new AbortController();
      try {
        const response = await fetch(this.base + '/events/queries', {
          headers: { Authorization: `Bearer ${tokenUsed}`, Accept: 'text/event-stream' },
          signal: controller.signal, cache: 'no-store', credentials: 'omit',
        });
        if (!current()) { void response.body?.cancel().catch(() => {}); return; }
        if (!response.ok) {
          const error = new ApiError(response.status, response.status === 401 ? 'invalid_or_expired_credentials' : 'query_stream_failed');
          if (response.status === 401) { this.logout(); this.expired(); return; }
          if (response.status === 403 || response.status === 404 || response.status === 405) { stop(); onError?.(error); return; }
          throw error;
        }
        if (!response.headers.get('Content-Type')?.toLowerCase().startsWith('text/event-stream') || !response.body) {
          throw new ApiError(502, 'invalid_query_stream');
        }
        reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '', event = '', data: string[] = [];
        const line = (value: string) => {
          if (!value) {
            if (event === 'queries' && data.length) {
              const rows = publicStreamRows(JSON.parse(data.join('\n')));
              if (current()) { delay = 1000; callback(rows); }
            }
            event = ''; data = []; return;
          }
          if (value.startsWith(':')) return;
          const colon = value.indexOf(':');
          const field = colon < 0 ? value : value.slice(0, colon);
          const content = colon < 0 ? '' : value.slice(colon + 1).replace(/^ /, '');
          if (field === 'event') event = content;
          if (field === 'data') data.push(content);
          // IDs are connection-local sequences; every reconnect receives a fresh snapshot.
        };
        while (current()) {
          const { done, value } = await reader.read();
          if (!current()) return;
          if (done) throw new Error('query_stream_closed');
          buffer += decoder.decode(value, { stream: true });
          let end: number;
          while ((end = buffer.search(/[\r\n]/)) >= 0) {
            if (buffer[end] === '\r' && end === buffer.length - 1) break;
            const width = buffer[end] === '\r' && buffer[end + 1] === '\n' ? 2 : 1;
            const value = buffer.slice(0, end); buffer = buffer.slice(end + width); line(value);
          }
          if (buffer.length + data.reduce((size, part) => size + part.length, 0) > 8 * 1024 * 1024) throw new Error('query_stream_too_large');
        }
      } catch (error) {
        if (current()) onError?.(error);
      } finally {
        controller.abort();
        await reader?.cancel().catch(() => {}); reader = undefined;
        if (current()) {
          timer = setTimeout(() => { void connect(); }, delay);
          delay = Math.min(delay * 2, 15000);
        }
      }
    };
    void connect();
    return stop;
  }
  submit(data: Question) { return this.request<Query>('/queries', { method: 'POST', body: JSON.stringify(data) }); }
  async reviews(scope: 'pending' | 'all' = 'pending') {
    const rows: AdminQuery[] = [];
    for (let offset = 0; ; offset += 100) {
      const page = await this.request<AdminQuery[]>(`/admin/reviews?limit=100&offset=${offset}${scope === 'all' ? '&scope=all' : ''}`);
      rows.push(...page);
      if (page.length < 100) return rows;
    }
  }
  review(id: string) { return this.request<AdminQuery>(`/admin/queries/${encodeURIComponent(id)}`); }
  saveDraft(id: string, revision: number, text: string) {
    return this.request<AdminQuery>(`/admin/queries/${encodeURIComponent(id)}/draft`, { method: 'PUT', body: JSON.stringify({ revision, draft_text: text }) });
  }
  decide(id: string, data: Decision) { return this.request<Query>(`/admin/queries/${encodeURIComponent(id)}/decision`, { method: 'POST', body: JSON.stringify(data) }); }
  reprocess(id: string, revision: number) {
    return this.request<AdminQuery>(`/admin/queries/${encodeURIComponent(id)}/reprocess`, { method: 'POST', body: JSON.stringify({ revision }) });
  }
  users() { return this.request<User[]>('/admin/users'); }
  createUser(username: string, password: string, plan: Plan) { return this.request<User>('/admin/users', { method: 'POST', body: JSON.stringify({ username, password, plan }) }); }
  setPlan(id: string, plan: Plan) { return this.request<User>(`/admin/users/${encodeURIComponent(id)}/plan`, { method: 'PATCH', body: JSON.stringify({ plan }) }); }
  sources() { return this.request<Source[]>('/admin/sources'); }
  pdf(id: string) { return this.pdfRequest(`/admin/sources/${encodeURIComponent(id)}/pdf`); }
  stagedPdf(id: string) { return this.pdfRequest(`/admin/ingestion/notifications/${encodeURIComponent(id)}/pdf`); }
  async incomingSources() {
    const rows: IncomingSource[] = [];
    for (let offset = 0; ; offset += 100) {
      const page = await this.request<IncomingSource[]>(`/admin/ingestion/notifications?limit=100&offset=${offset}`);
      rows.push(...page); if (page.length < 100) return rows;
    }
  }
  sourceDetail(id: string) { return this.request<SourceDetail>(`/admin/ingestion/notifications/${encodeURIComponent(id)}`); }
  approveSource(id: string, data: SourceReview) { return this.request<SourceDecision>(`/admin/ingestion/notifications/${encodeURIComponent(id)}/review`, { method: 'PUT', body: JSON.stringify(data) }); }
  rejectSource(id: string, revision: number, stage_sha256: string, reason: string) {
    return this.request<SourceDecision>(`/admin/ingestion/notifications/${encodeURIComponent(id)}/reject`, { method: 'POST', body: JSON.stringify({ revision, stage_sha256, reason }) });
  }
  corpusStatus() { return this.request<CorpusStatus>('/admin/ingestion/corpus'); }
  publications() { return this.request<Publication[]>('/admin/ingestion/publications'); }
  preparePublication(version_ids: string[], base_sha256: string) {
    return this.request<Publication>('/admin/ingestion/publications', { method: 'POST', body: JSON.stringify({ version_ids, base_sha256 }) });
  }
  activatePublication(id: string, base_sha256: string) {
    return this.request<{ state: string }>(`/admin/ingestion/publications/${encodeURIComponent(id)}/activate`, { method: 'POST', body: JSON.stringify({ base_sha256, confirm: true }) });
  }
  syncStatus() { return this.request<SyncStatus>('/admin/ingestion/sync'); }
  triggerSync(key: string) { return this.request<SyncJob>('/admin/ingestion/sync', { method: 'POST', body: '{}', headers: { 'Idempotency-Key': key } }); }
  async uploads() {
    const rows: UploadedSource[] = [];
    for (let offset = 0; ; offset += 100) {
      const page = await this.request<UploadedSource[]>(`/admin/uploads?limit=100&offset=${offset}`);
      rows.push(...page); if (page.length < 100) return rows;
    }
  }
  async uploadFile(file: File, spec: UploadSpec) {
    if (file.size > uploadLimit().bytes || !file.size) throw new ApiError(413, 'uploaded_pdf_size_limit');
    const bytes = await file.arrayBuffer();
    const sha256 = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))).map((n) => n.toString(16).padStart(2, '0')).join('');
    const reserved = await this.request<UploadedSource>('/admin/uploads', { method: 'POST', body: JSON.stringify({ ...spec, sha256, byte_count: file.size }) });
    return this.request<UploadedSource>(`/admin/uploads/${encodeURIComponent(reserved.id)}/pdf`, { method: 'PUT', body: file, headers: { 'Content-Type': 'application/pdf' } });
  }
  uploadDetail(id: string) { return this.request<UploadDetail>(`/admin/uploads/${encodeURIComponent(id)}/detail`); }
  uploadedPdf(id: string) { return this.pdfRequest(`/admin/uploads/${encodeURIComponent(id)}/pdf`); }
  retryUpload(id: string) { return this.request<UploadedSource>(`/admin/uploads/${encodeURIComponent(id)}/retry`, { method: 'POST' }); }
  reviewBook(id: string, decision: BookDecision) { return this.request<SourceDecision>(`/admin/uploads/${encodeURIComponent(id)}/review`, { method: 'PUT', body: JSON.stringify(decision) }); }
  private async pdfRequest(path: string) {
    // Never navigate to a URL from model text; use this fixed authenticated route.
    const tokenUsed = this.token;
    const response = await fetch(this.base + path, {
      headers: { Authorization: `Bearer ${tokenUsed}` }, cache: 'no-store', credentials: 'omit',
    });
    if (!response.ok) {
      if (response.status === 401 && tokenUsed === this.token) { this.logout(); this.expired(); }
      throw new ApiError(response.status, 'pdf_unavailable');
    }
    if (!(response.headers.get('Content-Type') || '').startsWith('application/pdf')) throw new ApiError(502, 'invalid_pdf');
    return response.blob();
  }
}
