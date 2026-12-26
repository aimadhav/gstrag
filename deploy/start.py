"""Single-owner production launcher; validation does not create accounts or data."""
import os
from pathlib import Path
import sys


def validate(environ=None, is_mount=None):
    env = os.environ if environ is None else environ
    is_mount = os.path.ismount if is_mount is None else is_mount
    root = Path(env.get("GST_STORAGE_ROOT", ""))
    if not root.is_absolute() or str(root) == root.anchor:
        raise ValueError("Set GST_STORAGE_ROOT to the absolute attached volume root")
    if not root.is_dir() or not is_mount(root):
        raise ValueError("GST_STORAGE_ROOT must be an existing persistent volume mount")
    railway_mount = env.get("RAILWAY_VOLUME_MOUNT_PATH")
    if env.get("RAILWAY_ENVIRONMENT_ID") and not railway_mount:
        raise ValueError("Attach the persistent Railway volume before starting")
    if railway_mount and Path(railway_mount).resolve() != root.resolve():
        raise ValueError("GST_STORAGE_ROOT must equal RAILWAY_VOLUME_MOUNT_PATH")
    if len(env.get("GST_JWT_SECRET", "").encode()) < 32:
        raise ValueError("Supply GST_JWT_SECRET privately (at least 32 bytes)")
    if not (root / "data/app/corpus.json").is_file():
        raise ValueError("Privately provision data/app/corpus.json and its registered PDFs first")
    port = int(env.get("PORT", "8000"))
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be between 1 and 65535")
    return root, port


def main():
    try:
        root, port = validate()
        # Verify the published corpus and PDFs, and cached tokenizer, before API
        # construction can create an empty SQLite schema. No source is copied.
        from gst_rag.service import Corpus
        from gst_rag.token_budget import load_budget_tokenizer
        corpus = Corpus(root)
        if not corpus.records or not corpus.sources:
            raise ValueError("Provision a reviewed, nonempty corpus before starting")
        for document_id in corpus.sources:
            corpus.pdf_path(document_id)
        load_budget_tokenizer()
    except Exception:
        # Avoid printing upstream exceptions containing private paths or content.
        print("Backend preflight failed: check mount, private JWT variable, corpus/PDF integrity and image assets.", file=sys.stderr)
        return 1
    if sys.argv[1:] == ["--check"]:
        print("Backend preflight passed; API and database were not started.")
        return 0
    os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "gst_rag.api:create_app",
                             "--factory", "--host", "0.0.0.0", "--port", str(port),
                             "--workers", "1", "--no-access-log"])


if __name__ == "__main__":
    raise SystemExit(main())
