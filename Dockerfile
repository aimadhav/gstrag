# syntax=docker/dockerfile:1
# Version tags are pinned; resolve immutable image digests before release.
FROM ghcr.io/astral-sh/uv:0.9.11 AS uv
FROM python:3.12.12-slim-bookworm AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/opt/assets/huggingface \
    DOCLING_ARTIFACTS_PATH=/opt/assets/docling \
    HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false \
    OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgl1 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app

FROM base AS builder
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
COPY deploy/check_lock.py deploy/
RUN python deploy/check_lock.py
# The project explicitly assigns torch/torchvision to the uv CPU index.
# Fail on a stale lock, rather than silently resolving or installing CUDA.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --extra assurance --no-install-project
COPY src/ src/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --extra assurance --no-editable \
    && .venv/bin/python -c "import torch; assert torch.version.cuda is None, 'CPU PyTorch required'"
COPY deploy/cache_assets.py deploy/assets.json deploy/
ARG DOWNLOAD_DOCLING_ASSETS=false
RUN DOWNLOAD_DOCLING_ASSETS=${DOWNLOAD_DOCLING_ASSETS} .venv/bin/python deploy/cache_assets.py

FROM base AS runtime
ENV PATH=/app/.venv/bin:$PATH HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    GST_STORAGE_ROOT=/storage GST_RETRIEVER=bm25 GST_GENERATION=gemini \
    GST_RERANKER=off GST_NEMO_ENABLED=true GST_LANGFUSE_ENABLED=true \
    GST_NOTIFICATION_SYNC_ENABLED=false GST_UPLOAD_WORKER_ENABLED=false \
    RAGAS_DO_NOT_TRACK=true
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /opt/assets /opt/assets
COPY deploy/start.py /app/deploy/start.py
# Railway's attached volume is root-owned by default. No baked-in data/volume.
# Startup requires a real mount and an explicitly provisioned corpus.
EXPOSE 8000
CMD ["python", "/app/deploy/start.py"]
