"""Local-demo authentication: Argon2 passwords and short-lived signed JWTs."""

from dataclasses import dataclass, field
import os
from pathlib import Path
import secrets
import time

import jwt
from pwdlib import PasswordHash
from .hybrid import RETRIEVERS
from .guardrails import NVIDIA_MODEL, NVIDIA_POLICY_MODEL

PASSWORDS = PasswordHash.recommended()


@dataclass
class Settings:
    root: Path
    db_path: Path
    jwt_secret: str
    retriever: str = "bm25"
    worker_enabled: bool = True
    token_seconds: int = 1800
    pinecone_index: str = "gstrag-jina-v1"
    generation: str = "gemini"
    gemini_key: str | None = field(default=None, repr=False)
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_allow_firm_content: bool = False
    notification_sync_enabled: bool = False
    notification_sync_secret: str | None = field(default=None, repr=False)
    notification_sync_max_pages: int = 1
    notification_sync_max_documents: int = 2
    notification_sync_since_year: int = 2025
    upload_worker_enabled: bool = False
    reranker: str = "off"
    reranker_model: str = "jina-reranker-v3.5"
    nemo_enabled: bool = False
    langfuse_enabled: bool = False
    langfuse_capture_chat_io: bool = False
    langfuse_capture_stage_io: bool = False
    nemo_nvidia_shadow: bool = False
    nvidia_api_key: str | None = field(default=None, repr=False)
    nemo_nvidia_model: str = NVIDIA_MODEL
    nemo_lightning_primary: bool = False
    indierouter_key: str | None = field(default=None, repr=False)
    indierouter_model: str = "deepseek-v4.1-flash"
    indierouter_allow_firm_content: bool = False
    indierouter_max_output_tokens: int = 4096
    worker_concurrency: int = 1
    retrieval_preload: bool = False
    max_pending_queries: int = 200
    max_pending_per_user: int = 5

    def __post_init__(self):
        if not 1 <= self.worker_concurrency <= 8:
            raise ValueError('GST_WORKER_CONCURRENCY must be between 1 and 8')
        if not 1 <= self.max_pending_per_user <= self.max_pending_queries <= 10000:
            raise ValueError('Pending query limits must be positive and per-user <= global <= 10000')
        if len(self.jwt_secret.encode()) < 32:
            raise ValueError("GST_JWT_SECRET must contain at least 32 bytes")
        if self.retriever not in RETRIEVERS:
            raise ValueError("GST_RETRIEVER must be bm25, jina, pinecone, hybrid, or hybrid_jina")
        if self.generation not in {"gemini", "indierouter", "off"}:
            raise ValueError("GST_GENERATION must be indierouter, gemini or off")
        import re
        if not re.fullmatch(r"(?:glm-[a-z0-9.-]{1,64}|deepseek-v4\.1-flash)", self.indierouter_model):
            raise ValueError("INDIEROUTER_MODEL must be a supported GLM ID or deepseek-v4.1-flash")
        if not 256 <= self.indierouter_max_output_tokens <= 32768:
            raise ValueError("INDIEROUTER_MAX_OUTPUT_TOKENS must be between 256 and 32768")
        if self.reranker not in {"off", "jina"}:
            raise ValueError("GST_RERANKER must be off or jina")
        if self.nemo_nvidia_model not in {NVIDIA_MODEL, NVIDIA_POLICY_MODEL}:
            raise ValueError("GST_NEMO_NVIDIA_MODEL must be a supported NVIDIA model ID")
        import re
        if self.notification_sync_secret is not None:
            if not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", self.notification_sync_secret):
                raise ValueError("GST_NOTIFICATION_SYNC_SECRET must be a 32–256 character URL-safe random secret")
            if self.notification_sync_secret == self.jwt_secret:
                raise ValueError("Notification sync and JWT signing secrets must be different")
        if self.notification_sync_enabled and not self.notification_sync_secret:
            raise ValueError("Notification sync requires its dedicated secret")
        if not (1 <= self.notification_sync_max_pages <= 5 and 1 <= self.notification_sync_max_documents <= 5
                and 2000 <= self.notification_sync_since_year <= 2099):
            raise ValueError("Notification sync bounds are invalid")
        if not re.fullmatch(r"gemini-[a-z0-9.-]{1,80}", self.gemini_model):
            raise ValueError("GEMINI_MODEL must be a plain Gemini model ID")

    @classmethod
    def local(cls):
        from dotenv import load_dotenv
        project_root = Path(__file__).resolve().parents[2]
        load_dotenv(project_root / ".env", override=False)
        # An isolated local-services check must not start another queue owner
        # against the normal demo database. This path does not imply durability.
        configured_root = os.environ.get("GST_STORAGE_ROOT")
        if configured_root and not Path(configured_root).is_absolute():
            raise ValueError("GST_STORAGE_ROOT must be an absolute path")
        root = Path(configured_root).resolve() if configured_root else project_root
        secret = os.environ.get("GST_JWT_SECRET")
        if not secret:
            path = root / "data/app/jwt.key"
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with path.open("x", encoding="utf-8") as handle:
                    handle.write(secrets.token_urlsafe(48))
            except FileExistsError:
                pass
            secret = path.read_text(encoding="utf-8").strip()
        return cls(root=root, db_path=root / "data/app/gstrag.sqlite3", jwt_secret=secret,
                   retriever=os.environ.get("GST_RETRIEVER", "bm25"),
                   worker_concurrency=int(os.environ.get('GST_WORKER_CONCURRENCY', '2')),
                   retrieval_preload=os.environ.get('GST_RETRIEVAL_PRELOAD', 'true').lower() == 'true',
                   max_pending_queries=int(os.environ.get('GST_MAX_PENDING_QUERIES', '200')),
                   max_pending_per_user=int(os.environ.get('GST_MAX_PENDING_PER_USER', '5')),
                   pinecone_index=os.environ.get("PINECONE_INDEX_NAME", "gstrag-jina-v1"),
                   generation=os.environ.get("GST_GENERATION", "gemini"),
                   gemini_key=os.environ.get("GEMINI_API_KEY", "").strip() or None,
                   gemini_model=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                   gemini_allow_firm_content=os.environ.get("GEMINI_ALLOW_FIRM_CONTENT", "false").lower() == "true",
                   notification_sync_enabled=os.environ.get("GST_NOTIFICATION_SYNC_ENABLED", "false").lower() == "true",
                   notification_sync_secret=os.environ.get("GST_NOTIFICATION_SYNC_SECRET", "").strip() or None,
                   notification_sync_max_pages=int(os.environ.get("GST_NOTIFICATION_SYNC_MAX_PAGES", "1")),
                   notification_sync_max_documents=int(os.environ.get("GST_NOTIFICATION_SYNC_MAX_DOCUMENTS", "2")),
                   notification_sync_since_year=int(os.environ.get("GST_NOTIFICATION_SYNC_SINCE_YEAR", "2025")),
                   upload_worker_enabled=os.environ.get("GST_UPLOAD_WORKER_ENABLED", "true").lower() == "true",
                   reranker=os.environ.get("GST_RERANKER", "jina"),
                   reranker_model=os.environ.get("JINA_RERANKER_MODEL", "jina-reranker-v3.5"),
                   nemo_enabled=os.environ.get('GST_NEMO_ENABLED', 'true').lower() == 'true',
                   langfuse_enabled=os.environ.get('GST_LANGFUSE_ENABLED', 'true').lower() == 'true',
                   langfuse_capture_chat_io=os.environ.get('GST_LANGFUSE_CAPTURE_CHAT_IO', 'false').lower() == 'true',
                   langfuse_capture_stage_io=os.environ.get('GST_LANGFUSE_CAPTURE_STAGE_IO', 'false').lower() == 'true',
                   nemo_nvidia_shadow=os.environ.get('GST_NEMO_NVIDIA_SHADOW', 'false').lower() == 'true',
                   nvidia_api_key=os.environ.get('NVIDIA_API_KEY', '').strip() or None,
                   nemo_nvidia_model=os.environ.get('GST_NEMO_NVIDIA_MODEL', NVIDIA_MODEL),
                   nemo_lightning_primary=os.environ.get('GST_NEMO_LIGHTNING_PRIMARY', 'true').lower() == 'true',
                   indierouter_key=os.environ.get('INDIEROUTER_API_KEY', '').strip() or None,
                   indierouter_model=os.environ.get('INDIEROUTER_MODEL', 'deepseek-v4.1-flash'),
                   indierouter_allow_firm_content=os.environ.get('INDIEROUTER_ALLOW_FIRM_CONTENT', 'false').lower() == 'true',
                   indierouter_max_output_tokens=int(os.environ.get('INDIEROUTER_MAX_OUTPUT_TOKENS', '4096')))


def issue_token(user, settings):
    now = int(time.time())
    return jwt.encode({"sub": user["id"], "plan": user["plan"], "iat": now, "exp": now + settings.token_seconds,
                       "iss": "gst-rag-local", "aud": "gst-rag-api"}, settings.jwt_secret, algorithm="HS256")


def token_user_id(token, settings):
    return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"], issuer="gst-rag-local", audience="gst-rag-api",
                      options={"require": ["sub", "iat", "exp", "iss", "aud"]})["sub"]
