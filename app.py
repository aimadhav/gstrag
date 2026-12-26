"""Vercel Services entrypoint; local single-host API remains unchanged."""

from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from starlette.responses import JSONResponse


def cloud_runtime():
    return os.environ.get("VERCEL_ENV") in {"preview", "production"} or (
        os.environ.get("VERCEL") == "1" and os.environ.get("VERCEL_ENV") != "development")


class BackendMount:
    """Mount a locally owned application without initializing storage on import."""
    backend = None

    async def __call__(self, scope, receive, send):
        if self.backend is not None:
            await self.backend(scope, receive, send)
            return
        response = JSONResponse({"status": "unavailable", "error": "hosting_storage_unconfigured"},
                                status_code=503, headers={"Cache-Control": "no-store"})
        await response(scope, receive, send)


def create_service(backend_factory=None):
    gateway = BackendMount()

    @asynccontextmanager
    async def lifespan(application):
        # Ephemeral Functions cannot own this app's SQLite queue or local files.
        # Gate BEFORE importing Settings/create_app, which initialize storage.
        if cloud_runtime():
            yield
            return
        factory = backend_factory
        if factory is None:
            from gst_rag.api import create_app
            factory = create_app
        backend = factory()
        gateway.backend = backend
        application.state.backend = backend
        try:
            async with backend.router.lifespan_context(backend):
                yield
        finally:
            gateway.backend = None

    application = FastAPI(title="Bharat GST service ingress", lifespan=lifespan,
                          docs_url=None, redoc_url=None, openapi_url=None)
    application.mount("/api", gateway)
    return application


app = create_service()
