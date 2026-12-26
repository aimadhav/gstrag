"""Small SQLite state machine. No ORM, external broker, or public draft fields."""

from contextlib import contextmanager
import json
import sqlite3
import time
from uuid import uuid4


class StateError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


class Store:
    retention_seconds = 30 * 24 * 60 * 60

    def __init__(self, path, clock=time.time):
        self.path, self.clock = path, clock
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('user','admin')),
                    plan TEXT NOT NULL CHECK(plan IN ('plus','pro')), active INTEGER NOT NULL DEFAULT 1,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS queries (
                    id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
                    conversation_id TEXT NOT NULL, parent_query_id TEXT REFERENCES queries(id) ON DELETE SET NULL,
                    question TEXT NOT NULL, as_of TEXT, topic_ids TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('queued','processing','pending_review','clarification_required','approved','refused','expired')),
                    revision INTEGER NOT NULL DEFAULT 0, plan_at_retrieval TEXT,
                    private_packet TEXT, draft_text TEXT, answer_text TEXT, citations TEXT NOT NULL DEFAULT '[]',
                    approval_kind TEXT, public_message TEXT, created_at REAL NOT NULL,
                    updated_at REAL NOT NULL, approved_at REAL, expires_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS review_events (
                    id INTEGER PRIMARY KEY, query_id TEXT NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
                    actor_id TEXT NOT NULL REFERENCES users(id), action TEXT NOT NULL,
                    created_at REAL NOT NULL, details TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS queries_owner ON queries(user_id, created_at);
                CREATE INDEX IF NOT EXISTS queries_queue ON queries(status, created_at);
                CREATE INDEX IF NOT EXISTS queries_expiry ON queries(expires_at);
            """)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def user(self, user_id=None, username=None):
        with self.connection() as db:
            row = db.execute("SELECT * FROM users WHERE id=?" if user_id else "SELECT * FROM users WHERE username=?",
                             (user_id or username,)).fetchone()
            return dict(row) if row else None

    def users(self):
        with self.connection() as db:
            return [dict(r) for r in db.execute("SELECT id,username,role,plan FROM users ORDER BY created_at,id LIMIT 100")]

    def create_user(self, username, password_hash, plan="plus", role="user", bootstrap=False):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if bootstrap and db.execute("SELECT 1 FROM users WHERE role='admin' LIMIT 1").fetchone():
                raise StateError(409, "admin_already_bootstrapped")
            user_id = str(uuid4())
            try:
                db.execute("INSERT INTO users(id,username,password_hash,role,plan,created_at) VALUES(?,?,?,?,?,?)",
                           (user_id, username, password_hash, role, plan, self.clock()))
            except sqlite3.IntegrityError as exc:
                raise StateError(409, "username_already_exists") from exc
        return self.user(user_id=user_id)

    def set_plan(self, user_id, plan):
        with self.connection() as db:
            if not db.execute("UPDATE users SET plan=? WHERE id=?", (plan, user_id)).rowcount:
                raise StateError(404, "user_not_found")
        return self.user(user_id=user_id)

    def enqueue(self, user_id, question, as_of, topics, parent_id=None, max_pending=200, max_per_user=5):
        from .privacy import redact_sensitive
        question = redact_sensitive(question)
        now, query_id = self.clock(), str(uuid4())
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            pending = db.execute("SELECT user_id FROM queries WHERE status IN ('queued','processing') AND expires_at>?", (now,)).fetchall()
            if len(pending) >= max_pending or sum(r['user_id'] == user_id for r in pending) >= max_per_user:
                raise StateError(429, 'query_capacity_exceeded')
            parent = None
            if parent_id:
                parent = db.execute("SELECT * FROM queries WHERE id=? AND user_id=?", (parent_id, user_id)).fetchone()
                self._live(parent)
            db.execute("""INSERT INTO queries(id,user_id,conversation_id,parent_query_id,question,as_of,topic_ids,status,
                       created_at,updated_at,expires_at) VALUES(?,?,?,?,?,?,?,'queued',?,?,?)""",
                       (query_id, user_id, parent["conversation_id"] if parent else str(uuid4()), parent_id,
                        question, as_of, json.dumps(topics), now, now, now + self.retention_seconds))
        return self.query(query_id, user_id)

    def _live(self, row):
        if row is None:
            raise StateError(404, "query_not_found")
        if row["expires_at"] <= self.clock():
            raise StateError(410, "query_expired")

    def query(self, query_id, user_id=None):
        with self.connection() as db:
            row = db.execute("SELECT q.*,u.username FROM queries q JOIN users u ON u.id=q.user_id WHERE q.id=?" + (" AND q.user_id=?" if user_id else ""),
                             (query_id, user_id) if user_id else (query_id,)).fetchone()
            self._live(row)
            return dict(row)

    def queries(self, user_id=None, conversation_id=None, review_only=False, limit=50, offset=0):
        terms, args = ["q.expires_at> ?"], [self.clock()]
        if user_id:
            terms.append("q.user_id=?")
            args.append(user_id)
        if conversation_id:
            terms.append("q.conversation_id=?")
            args.append(conversation_id)
        if review_only:
            terms.append("q.status='pending_review'")
        with self.connection() as db:
            return [dict(r) for r in db.execute("SELECT q.*,u.username FROM queries q JOIN users u ON u.id=q.user_id WHERE " + " AND ".join(terms)
                    + " ORDER BY q.created_at DESC, q.id LIMIT ? OFFSET ?", (*args, limit, offset))]

    def conversation_context(self, parent_id, user_id, plan):
        """Bounded ancestor turns, owner/expiry checked; old Pro answers excluded after downgrade."""
        import re
        groups, seen = [], set()
        with self.connection() as db:
            while parent_id and parent_id not in seen and len(groups) < 3:
                seen.add(parent_id)
                row = db.execute("SELECT question,answer_text,citations,status,parent_query_id,public_message FROM queries "
                    "WHERE id=? AND user_id=? AND expires_at>?", (parent_id, user_id, self.clock())).fetchone()
                if row is None:
                    break
                turns = [{"role": "user", "text": row['question'][:600]}]
                citations = json.loads(row['citations'])
                permitted = {'icai_book', 'notification'} | ({'firm_book'} if plan == 'pro' else set())
                if (row['status'] == 'approved' and row['answer_text'] and citations
                        and all(c.get('source_type') in permitted for c in citations)):
                    turns.append({"role": "assistant", "text": re.sub(r'\[S[1-9][0-9]*\]', '', row['answer_text'])[:800]})
                elif row['status'] == 'clarification_required' and row['public_message']:
                    turns.append({'role': 'assistant', 'text': row['public_message'][:500]})
                groups.append(turns)
                parent_id = row['parent_query_id']
        from .privacy import sanitize_payload
        return sanitize_payload([turn for group in reversed(groups) for turn in group])

    def recover_processing(self):
        # Single-process demo only; do not run several independent worker owners.
        with self.connection() as db:
            return db.execute("UPDATE queries SET status='queued', revision=revision+1, private_packet=NULL, draft_text=NULL WHERE status='processing'").rowcount

    def claim(self):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT q.*,u.plan AS current_plan FROM queries q JOIN users u ON u.id=q.user_id
                WHERE q.status='queued' AND q.expires_at>? AND u.active=1 ORDER BY q.created_at,q.id LIMIT 1""", (self.clock(),)).fetchone()
            if not row:
                return None
            db.execute("UPDATE queries SET status='processing',plan_at_retrieval=?,revision=revision+1,updated_at=? WHERE id=?",
                       (row["current_plan"], self.clock(), row["id"]))
            return {**dict(row), "status": "processing", "plan_at_retrieval": row["current_plan"], "revision": row["revision"] + 1}

    def job_current(self, job):
        """Recheck access before an optional external generation call."""
        with self.connection() as db:
            row = db.execute("""SELECT q.*,u.plan AS current_plan,u.active FROM queries q
                JOIN users u ON u.id=q.user_id WHERE q.id=?""", (job["id"],)).fetchone()
            return bool(row and row["status"] == "processing" and row["revision"] == job["revision"]
                        and row["expires_at"] > self.clock() and row["active"]
                        and row["current_plan"] == job["plan_at_retrieval"])

    def finish(self, job, packet, draft_text=None):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT q.*,u.plan AS current_plan,u.active FROM queries q JOIN users u ON u.id=q.user_id WHERE q.id=?", (job["id"],)).fetchone()
            if not row or row["status"] != "processing" or row["revision"] != job["revision"] or row["expires_at"] <= self.clock():
                return False
            if row["current_plan"] != job["plan_at_retrieval"] or not row["active"]:
                db.execute("UPDATE queries SET status='queued',plan_at_retrieval=NULL,private_packet=NULL,draft_text=NULL,revision=revision+1 WHERE id=?", (job["id"],))
                return False
            action = packet.get('delivery', {}).get('action')
            if action in {'conversation', 'clarification', 'refusal'}:
                from .quality import POLICY_VERSION, smalltalk_reply
                if packet['delivery'].get('policy') != POLICY_VERSION:
                    action = None
                else:
                    text = smalltalk_reply(row['question']) if action == 'conversation' else packet['delivery'].get('message')
                    if action == 'clarification':
                        from .generation import validate_answer
                        from .quality import QualityVerdict
                        generated = packet.get('generated_answer', {})
                        try:
                            if packet.get('generation') == 'local_query_clarification':
                                from .conversation import route_question
                                history = self.conversation_context(row['parent_query_id'], row['user_id'], row['current_plan'])
                                canonical = route_question(row['question'], history).clarification
                                if not canonical:
                                    raise ValueError('No ambiguous reference')
                            elif generated.get('status') == 'needs_clarification':
                                canonical = validate_answer(generated, {c['citation_id']: c for c in packet.get('citations', [])}).clarification_question
                            else:
                                verdict = QualityVerdict.model_validate(packet['quality_check']['verdict'])
                                if not verdict.critical_context_missing:
                                    raise ValueError('No missing-context verdict')
                                canonical = verdict.clarification_question or 'Which transaction facts or date should this explanation apply to?'
                            if canonical != text:
                                raise ValueError('Clarification mismatch')
                        except Exception:
                            text = None
                    if action == 'refusal' and text not in {
                        "Answer verification is temporarily unavailable. Please try again later.",
                        "I can help with GST research, but cannot bypass access rules or reveal private information.",
                        "I don't have enough reliable material to answer this yet. Please add the relevant provision, notification number or transaction facts.",
                        "I couldn't verify a reliable answer from the available material. Please add a specific provision, notification or more context."}:
                        text = None
                    if not isinstance(text, str) or not text.strip():
                        action = None
                    else:
                        validate_public_text(text)
                        now = self.clock()
                        status = {'conversation': 'approved', 'clarification': 'clarification_required', 'refusal': 'refused'}[action]
                        db.execute("""UPDATE queries SET status=?,private_packet=?,draft_text=?,answer_text=?,public_message=?,
                            citations='[]',approval_kind=?,approved_at=?,expires_at=?,revision=revision+1,updated_at=? WHERE id=?""",
                            (status, json.dumps(packet), draft_text, text if action == 'conversation' else None,
                             None if action == 'conversation' else text, 'automatic' if action == 'conversation' else 'automatic_'+action,
                             now if action == 'conversation' else None, now+self.retention_seconds, now, job['id']))
                        return True
            automatic_citations = None
            if packet.get("delivery", {}).get("action") == "automatic":
                try:
                    from .generation import validate_answer, render_answer
                    from .quality import POLICY_VERSION, checked_verdict, risk_reasons
                    from .benchmark import allowed
                    available = {c["citation_id"]: c for c in packet.get("citations", [])}
                    generated = validate_answer(packet["generated_answer"], available)
                    quality = packet.get("quality_check", {})
                    if (packet["delivery"].get("policy") != POLICY_VERSION or quality.get("policy") != POLICY_VERSION
                            or quality.get("status") != "passed" or risk_reasons(row["question"], packet)
                            or checked_verdict(packet["generated_answer"], quality.get("verdict", {}))
                            or not draft_text or render_answer(generated) != draft_text):
                        raise ValueError("Automatic release prerequisites failed")
                    ids = list(dict.fromkeys(e.citation_id for claim in generated.book_explanation + generated.latest_notification
                                             + generated.practical_effect for e in claim.evidence))
                    for cid in ids:
                        c = available[cid]
                        if (not allowed(c, row["current_plan"]) or not c.get("pages")
                                or any(type(p) is not int or p < 1 for p in c["pages"])):
                            raise ValueError("Automatic citation not permitted")
                    validate_public_text(draft_text)
                    automatic_citations = [{k: available[cid][k] for k in ["citation_id", "source_name", "source_type", "pages"]}
                                           for cid in ids]
                except Exception:
                    packet["delivery"]["action"] = "review"
                    packet.setdefault("review_reasons", []).append("automatic_release_validation_failed")
                    packet.setdefault("generation_details", {})["automatic_approval"] = False
            if automatic_citations:
                now = self.clock()
                packet["delivery"].update(actor="system", released_at=now)
                db.execute("""UPDATE queries SET status='approved',private_packet=?,draft_text=?,answer_text=?,citations=?,
                    approval_kind='automatic',approved_at=?,expires_at=?,revision=revision+1,updated_at=? WHERE id=?""",
                    (json.dumps(packet), draft_text, draft_text, json.dumps(automatic_citations), now,
                     now + self.retention_seconds, now, job["id"]))
                return True
            status = "clarification_required" if packet["status"] == "clarification_required" else "pending_review"
            db.execute("UPDATE queries SET status=?,private_packet=?,draft_text=?,public_message=?,revision=revision+1,updated_at=? WHERE id=?",
                       (status, json.dumps(packet), draft_text, packet.get("public_message"), self.clock(), job["id"]))
            return True

    def _review_row(self, db, query_id, revision):
        row = db.execute("SELECT q.*,u.plan AS current_plan FROM queries q JOIN users u ON u.id=q.user_id WHERE q.id=?", (query_id,)).fetchone()
        self._live(row)
        if row["revision"] != revision or row["status"] != "pending_review":
            raise StateError(409, "review_state_or_revision_changed")
        return row

    def draft(self, query_id, revision, text, actor_id):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self._review_row(db, query_id, revision)
            db.execute("UPDATE queries SET draft_text=?,revision=revision+1,updated_at=? WHERE id=?", (text, self.clock(), query_id))
            self._event(db, query_id, actor_id, "draft_saved", {})
        return self.query(query_id)

    def _event(self, db, query_id, actor_id, action, details):
        db.execute("INSERT INTO review_events(query_id,actor_id,action,created_at,details) VALUES(?,?,?,?,?)",
                   (query_id, actor_id, action, self.clock(), json.dumps(details)))

    def decide(self, query_id, revision, action, text, citation_ids, actor_id):
        from .benchmark import allowed
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._review_row(db, query_id, revision)
            citations, answer, message = [], None, None
            if action in {"approve", "edit_and_approve"}:
                if row["current_plan"] != row["plan_at_retrieval"]:
                    raise StateError(409, "access_changed_reprocess_required")
                answer = row["draft_text"] if action == "approve" else text
                if not answer or not citation_ids:
                    raise StateError(422, "approval_requires_answer_and_citations")
                packet = json.loads(row["private_packet"] or "{}")
                available = {c["citation_id"]: c for c in packet.get("citations", [])}
                for key in dict.fromkeys(citation_ids):
                    source = available.get(key)
                    if source is None or not allowed(source, row["current_plan"]):
                        raise StateError(422, "citation_not_in_permitted_query_evidence")
                    citations.append({k: source[k] for k in ["citation_id", "source_name", "source_type", "pages"]})
                import re
                if not set(re.findall(r"\[(S[1-9][0-9]*)\]", answer)) <= set(citation_ids):
                    raise StateError(422, "inline_citations_must_be_in_approval_selection")
                validate_public_text(answer)
                status = "approved"
            elif action in {"refuse", "request_clarification"}:
                if not text:
                    raise StateError(422, "decision_requires_public_message")
                validate_public_text(text)
                message = text
                status = "refused" if action == "refuse" else "clarification_required"
            else:
                raise StateError(422, "unknown_review_action")
            now = self.clock()
            db.execute("""UPDATE queries SET status=?,answer_text=?,citations=?,approval_kind=?,public_message=?,approved_at=?,
                       expires_at=?,revision=revision+1,updated_at=? WHERE id=?""",
                       (status, answer, json.dumps(citations), action, message, now if status == "approved" else None,
                        now + self.retention_seconds, now, query_id))
            self._event(db, query_id, actor_id, action, {"citation_ids": list(dict.fromkeys(citation_ids))})
        return self.query(query_id)

    def requeue(self, query_id, revision, actor_id):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM queries WHERE id=?", (query_id,)).fetchone()
            self._live(row)
            if row["revision"] != revision or row["status"] not in {"pending_review", "clarification_required"}:
                raise StateError(409, "query_cannot_be_reprocessed")
            db.execute("""UPDATE queries SET status='queued',private_packet=NULL,draft_text=NULL,plan_at_retrieval=NULL,
                public_message=NULL,revision=revision+1,updated_at=? WHERE id=?""", (self.clock(), query_id))
            self._event(db, query_id, actor_id, "requeued", {})
        return self.query(query_id)

    def purge(self, apply=False):
        with self.connection() as db:
            count = db.execute("SELECT count(*) FROM queries WHERE expires_at<=?", (self.clock(),)).fetchone()[0]
            if apply:
                db.execute("DELETE FROM queries WHERE expires_at<=?", (self.clock(),))
            return count


def validate_public_text(text):
    import re
    # Plain-text answers only in this demo. PDF URLs belong to admin endpoints.
    if re.search(r"https?://|file://|/admin/|\]\(", text, re.I):
        raise StateError(422, "public_answer_must_not_contain_links")
