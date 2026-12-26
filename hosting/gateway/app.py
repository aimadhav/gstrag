"""Standalone Vercel FastAPI entrypoint; no local storage or core imports.

Service root: hosting/gateway; entrypoint: app:app. Public /api/{path}
maps to GST_BACKEND_URL/{path}, including any configured backend path prefix.
GST_BACKEND_URL is read at request time and must be an external HTTPS URL.
Request bodies, including multipart overhead, are limited to 4,000,000 bytes.
"""

import os
from urllib.parse import unquote, urlsplit

import httpx
from fastapi import FastAPI, Request
from starlette.responses import JSONResponse, StreamingResponse


MAX_UPLOAD_BYTES = 4_000_000
CHUNK_BYTES = 64 * 1024
HOP_HEADERS = {
    b"connection", b"keep-alive", b"proxy-authenticate", b"proxy-authorization",
    b"proxy-connection", b"te", b"trailer", b"transfer-encoding", b"upgrade",
}


def _error(status, code):
    return JSONResponse({"status": "unavailable", "error": code},
                        status_code=status, headers={"cache-control": "no-store"})


def _validate_path(path):
    # Check repeated escapes too: an upstream router may decode again.
    for _ in range(8):
        if (not path.startswith("/") or "//" in path or "\\" in path
                or any(ord(c) < 32 or ord(c) == 127 for c in path)
                or any(segment in {".", ".."} for segment in path.split("/"))):
            raise ValueError("unsafe_path")
        decoded = unquote(path, errors="strict")
        if decoded == path:
            return
        path = decoded
    raise ValueError("unsafe_path")


def _backend_url():
    value = os.environ.get("GST_BACKEND_URL", "")
    if (not value or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value)
            or any(c in value for c in "\\?#")):
        raise ValueError("invalid_backend")
    parts = urlsplit(value)
    if (parts.scheme != "https" or not parts.hostname or "@" in parts.netloc
            or parts.username is not None or parts.password is not None):
        raise ValueError("invalid_backend")
    _validate_path(parts.path or "/")
    url = httpx.URL(value)
    if not url.host or not url.is_absolute_url:
        raise ValueError("invalid_backend")
    return url


def _headers(raw, *, response=False):
    blocked = HOP_HEADERS | {b"cookie", b"set-cookie", b"host"}
    for name, value in raw:
        if name.lower() == b"connection":
            blocked.update(token.strip().lower() for token in value.split(b","))
    if response:
        blocked |= {b"cache-control", b"cdn-cache-control", b"vercel-cdn-cache-control"}
    else:
        # HTTPX computes framing; client-supplied proxy routing headers are untrusted.
        blocked |= {b"content-length", b"forwarded", b"x-original-url", b"x-rewrite-url"}
    return [(name, value) for name, value in raw
            if name.lower() not in blocked and not name.lower().startswith(b"x-forwarded-")]


def create_app(*, transport=None):
    application = FastAPI(title="GST hosted gateway", docs_url=None,
                          redoc_url=None, openapi_url=None, redirect_slashes=False)

    @application.middleware("http")
    async def no_store(request, call_next):
        response = await call_next(request)
        response.headers["cache-control"] = "no-store"
        return response

    @application.api_route("/api", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    @application.api_route("/api/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    async def proxy(request: Request):
        try:
            backend = _backend_url()
        except (ValueError, httpx.InvalidURL):
            return _error(503, "hosting_storage_unconfigured")
        try:
            raw = request.scope["raw_path"].decode("ascii")
            if raw != "/api" and not raw.startswith("/api/"):
                raise ValueError("unsafe_path")
            suffix = raw[4:] or "/"
            _validate_path(suffix)
            # Never URL-join user input: only the path/query of a validated origin change.
            target = backend.copy_with(
                raw_path=backend.raw_path.rstrip(b"/") + suffix.encode("ascii"),
            ).copy_with(query=request.scope["query_string"] or None)
        except (ValueError, httpx.InvalidURL):
            return _error(400, "invalid_proxy_path")

        length = request.headers.get("content-length")
        if length is not None:
            if not length.isascii() or not length.isdecimal():
                return _error(400, "invalid_content_length")
            # Avoid parsing arbitrarily large integer strings.
            if len(length.lstrip("0")) > 10 or int(length.lstrip("0") or "0") > MAX_UPLOAD_BYTES:
                return _error(413, "gateway_upload_too_large")
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_UPLOAD_BYTES:
                return _error(413, "gateway_upload_too_large")
            body.extend(chunk)

        client = httpx.AsyncClient(transport=transport, trust_env=False,
                                   follow_redirects=False,
                                   timeout=httpx.Timeout(60.0, connect=10.0))
        client.headers.clear()  # Do not reintroduce HTTPX's default Connection header.
        upstream = None
        try:
            outgoing = client.build_request(request.method, target,
                                            headers=_headers(request.headers.raw),
                                            content=bytes(body))
            upstream = await client.send(outgoing, stream=True)
            chunks = upstream.aiter_raw(chunk_size=CHUNK_BYTES)
            # Failures before response bytes start can still become a safe 502.
            first = await anext(chunks, b"")
        except httpx.HTTPError:
            if upstream is not None:
                await upstream.aclose()
            await client.aclose()
            return _error(502, "hosting_backend_unavailable")
        except BaseException:
            if upstream is not None:
                await upstream.aclose()
            await client.aclose()
            raise

        async def stream():
            try:
                if first:
                    yield first
                async for chunk in chunks:
                    yield chunk
            except httpx.HTTPError:
                # Headers already sent: abort rather than append an error to a PDF.
                raise RuntimeError("hosting_backend_stream_failed") from None
            finally:
                await upstream.aclose()
                await client.aclose()

        response = StreamingResponse(stream(), status_code=upstream.status_code)
        response.raw_headers = _headers(upstream.headers.raw, response=True)
        response.raw_headers.append((b"cache-control", b"no-store"))
        return response

    return application


app = create_app()
