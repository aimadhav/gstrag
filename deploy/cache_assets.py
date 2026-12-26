"""Build-time public model assets only. Never reads application data or secrets."""
import json
import os
from pathlib import Path

from huggingface_hub import snapshot_download
from transformers import AutoTokenizer


def main():
    assets = json.loads(Path(__file__).with_name("assets.json").read_text())
    spec = assets["tokenizer"]
    snapshot = Path(snapshot_download(
        spec["repo"], revision=spec["revision"], allow_patterns=spec["files"], token=False,
    ))
    # Existing application requests the default revision, offline.
    ref = snapshot.parents[1] / "refs/main"
    ref.parent.mkdir(parents=True, exist_ok=True)
    ref.write_text(spec["revision"], encoding="utf-8")
    AutoTokenizer.from_pretrained(spec["repo"], local_files_only=True, fix_mistral_regex=False)
    include_docling = os.environ.get("DOWNLOAD_DOCLING_ASSETS", "false").lower() == "true"
    selected = assets["docling"] if include_docling else []
    artifacts = Path(os.environ["DOCLING_ARTIFACTS_PATH"])
    artifacts.mkdir(parents=True, exist_ok=True)
    for model in selected:
        target = Path(os.environ["DOCLING_ARTIFACTS_PATH"]) / model["repo"].replace("/", "--")
        snapshot_download(model["repo"], revision=model["revision"],
                          allow_patterns=model.get("files"), local_dir=target, token=False)
    # Preserve the asset identity in the resulting image, without credentials.
    (Path(os.environ["DOCLING_ARTIFACTS_PATH"]).parent / "manifest.json").write_text(
        json.dumps({"tokenizer": spec, "docling": selected}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
