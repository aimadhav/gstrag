"""Fail before downloading a CUDA dependency tree from an unsuitable lock."""
from pathlib import Path
import tomllib


def check(path=Path("uv.lock")):
    packages = tomllib.loads(path.read_text(encoding="utf-8"))["package"]
    for name in ("torch", "torchvision"):
        matches = [p for p in packages if p["name"] == name]
        if not matches or any(p.get("source", {}).get("registry") != "https://download.pytorch.org/whl/cpu" for p in matches):
            raise ValueError("Regenerate the project uv.lock with its explicit pytorch-cpu index before building")
    if any(p["name"].startswith("nvidia-") for p in packages):
        raise ValueError("Remove CUDA dependencies by regenerating the CPU project lock before building")


if __name__ == "__main__":
    try:
        check()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
