"""Offline gateway contracts: synthetic bodies and HTTPX MockTransport only."""

import asyncio
import gzip
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from starlette.requests import Request


spec = importlib.util.spec_from_file_location(
    "hosted_gateway", Path(__file__).resolve().parents[1] / "hosting/gateway/app.py")
gateway = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gateway)


class BytesStream(httpx.AsyncByteStream):
    def __init__(self, *chunks):
        self.chunks = chunks
        self.closed = False

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk

    async def aclose(self):
        self.closed = True


def reply(status=200, body=b"ok", headers=None):
    return httpx.Response(status, headers=headers, stream=BytesStream(body))


class HostedGatewayTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict("os.environ", {
            "GST_BACKEND_URL": "https://backend.example/railway/v1/"})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def client(self, handler):
        return TestClient(gateway.create_app(transport=httpx.MockTransport(handler)))

    def forbidden(self, request):
        self.fail("Invalid requests must never reach the backend")

    def test_auth_prefix_query_body_and_fixed_host(self):
        def backend(request):
            self.assertEqual(request.method, "POST")
            self.assertEqual(str(request.url),
                             "https://backend.example/railway/v1/auth/token?a=1&a=2&q=a%2Fb+z")
            self.assertEqual(request.headers["host"], "backend.example")
            self.assertEqual(request.headers["authorization"], "Bearer synthetic-token")
            self.assertEqual(request.headers["idempotency-key"], "retry-1")
            self.assertEqual(request.headers["content-type"], "application/json")
            self.assertEqual(request.content, b'{"name":"test"}')
            for name in ("cookie", "connection", "x-private", "proxy-authorization",
                         "forwarded", "x-forwarded-host", "x-original-url"):
                self.assertNotIn(name, request.headers)
            return reply(401, b'{"detail":"credentials_required"}', {
                "content-type": "application/json", "www-authenticate": "Bearer",
                "connection": "x-private", "x-private": "drop", "set-cookie": "session=drop",
                "cache-control": "public, max-age=999", "cdn-cache-control": "public",
                "vercel-cdn-cache-control": "public", "x-request-id": "trace-1"})

        with self.client(backend) as client:
            response = client.post("/api/auth/token?a=1&a=2&q=a%2Fb+z", content=b'{"name":"test"}',
                                   headers={"host": "attacker.example", "authorization": "Bearer synthetic-token",
                                            "idempotency-key": "retry-1", "content-type": "application/json",
                                            "cookie": "session=drop", "connection": "x-private",
                                            "x-private": "drop", "proxy-authorization": "drop",
                                            "forwarded": "host=attacker.example",
                                            "x-forwarded-host": "attacker.example",
                                            "x-original-url": "https://attacker.example"})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "credentials_required"})
        self.assertEqual(response.headers["www-authenticate"], "Bearer")
        self.assertEqual(response.headers["x-request-id"], "trace-1")
        self.assertEqual(response.headers["cache-control"], "no-store")
        for name in ("set-cookie", "connection", "x-private", "cdn-cache-control", "vercel-cdn-cache-control"):
            self.assertNotIn(name, response.headers)

    def test_methods_and_api_root_are_preserved(self):
        seen = []

        def backend(request):
            seen.append((request.method, request.url.path))
            return reply(204, b"")

        methods = ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
        with self.client(backend) as client:
            for method in methods:
                self.assertEqual(client.request(method, "/api").status_code, 204)
            self.assertEqual(client.get("/api/").status_code, 204)
            for path in ("/health", "/docs", "/openapi.json"):
                response = client.get(path)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(seen, [(method, "/railway/v1/") for method in methods] + [("GET", "/railway/v1/")])

    def test_config_is_read_at_request_time_and_cannot_supply_credentials(self):
        invalid = ["", "http://backend.example", "http://localhost:8000",
                   "https://user:password@backend.example", "https://user@backend.example",
                   "https://backend.example?", "https://backend.example?q=1",
                   "https://backend.example#", "https://backend.example#fragment",
                   "https://backend.example/../escape", "https://backend.example/%252e%252e",
                   "https://backend.example\\@attacker.example", "https://backend.example\n",
                   "https:///missing", "https://backend.example:invalid", "//backend.example"]
        with self.client(self.forbidden) as client:
            for value in invalid:
                with self.subTest(value=value), patch.dict("os.environ", {"GST_BACKEND_URL": value}):
                    response = client.get("/api/health")
                    self.assertEqual(response.status_code, 503)
                    self.assertEqual(response.json(), {"status": "unavailable", "error": "hosting_storage_unconfigured"})
                    self.assertEqual(response.headers["cache-control"], "no-store")

    def test_missing_url(self):
        with patch.dict("os.environ"):
            import os
            os.environ.pop("GST_BACKEND_URL", None)
            with self.client(self.forbidden) as client:
                self.assertEqual(client.get("/api/health").status_code, 503)

    def test_raw_traversal_and_authority_paths_are_rejected(self):
        # Override raw ASGI paths so the test client cannot normalize ../ away.
        for raw in (b"/api/../escape", b"/api/./escape", b"/api/%2e%2e/escape",
                    b"/api/%252e%252e/escape", b"/api/%2F%2Fattacker.example/x",
                    b"/api//attacker.example/x", b"/api/%5cattacker.example",
                    b"/api/%00x", b"/api/%FF"):
            application = gateway.create_app(transport=httpx.MockTransport(self.forbidden))

            async def raw_app(scope, receive, send):
                if scope["type"] == "http":
                    scope = dict(scope, raw_path=raw, path=raw.decode("ascii"))
                await application(scope, receive, send)

            with self.subTest(raw=raw), TestClient(raw_app) as client:
                response = client.get("/api/test")
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"], "invalid_proxy_path")

    def test_query_url_and_encoded_path_cannot_override_origin(self):
        def backend(request):
            self.assertEqual(request.url.host, "backend.example")
            self.assertEqual(request.url.scheme, "https")
            self.assertEqual(request.url.raw_path,
                             b"/railway/v1/files/report%20one.pdf?url=https://attacker.example/x&x=%2F%3F")
            return reply()

        with self.client(backend) as client:
            response = client.get("/api/files/report%20one.pdf?url=https://attacker.example/x&x=%2F%3F")
        self.assertEqual(response.status_code, 200)

    def test_redirects_are_passed_without_following(self):
        calls = []

        def backend(request):
            calls.append(str(request.url))
            return reply(307, b"", {"location": "https://attacker.example/escape", "set-cookie": "drop=1"})

        with self.client(backend) as client:
            response = client.get("/api/download", follow_redirects=False)
        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "https://attacker.example/escape")
        self.assertNotIn("set-cookie", response.headers)
        self.assertEqual(calls, ["https://backend.example/railway/v1/download"])

    def test_transport_failures_return_safe_502(self):
        for error in (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.RemoteProtocolError):
            def backend(request):
                raise error("https://user:private@backend.example secret-path token=secret")

            with self.subTest(error=error), self.client(backend) as client:
                response = client.get("/api/health")
                self.assertEqual(response.status_code, 502)
                self.assertEqual(response.json(), {"status": "unavailable", "error": "hosting_backend_unavailable"})
                self.assertEqual(response.headers["cache-control"], "no-store")

    def test_initial_stream_failure_is_safe_and_closes_upstream(self):
        class BrokenStream(BytesStream):
            async def __aiter__(self):
                raise httpx.ReadError("private upstream URL and token")
                yield b""  # Keep this an async iterator.

        stream = BrokenStream()
        with self.client(lambda request: httpx.Response(200, stream=stream)) as client:
            response = client.get("/api/report.pdf")
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["error"], "hosting_backend_unavailable")
        self.assertTrue(stream.closed)

    def test_pdf_bytes_range_metadata_and_status_survive_raw_streaming(self):
        pdf = b"%PDF-1.7\nsynthetic compressed content\n%%EOF"
        encoded = gzip.compress(pdf)
        stream = BytesStream(encoded[:8], encoded[8:])

        def backend(request):
            self.assertEqual(request.headers["range"], "bytes=0-42")
            return httpx.Response(206, stream=stream, headers={
                "content-type": "application/pdf", "content-encoding": "gzip",
                "content-length": str(len(encoded)), "content-disposition": 'inline; filename="report.pdf"',
                "content-range": "bytes 0-42/100", "accept-ranges": "bytes", "etag": '"pdf-v1"'})

        with self.client(backend) as client:
            response = client.get("/api/reports/1/pdf", headers={"range": "bytes=0-42"})
        self.assertEqual(response.status_code, 206)
        self.assertEqual(response.content, pdf)  # Test client's single gzip decode.
        self.assertEqual(response.headers["content-length"], str(len(encoded)))
        self.assertEqual(response.headers["content-type"], "application/pdf")
        self.assertEqual(response.headers["content-range"], "bytes 0-42/100")
        self.assertEqual(response.headers["content-disposition"], 'inline; filename="report.pdf"')
        self.assertEqual(response.headers["etag"], '"pdf-v1"')
        self.assertTrue(stream.closed)

    def test_large_pdf_is_streamed_and_late_errors_are_sanitized(self):
        async def check(fail):
            class LargeStream(BytesStream):
                reads = 0

                async def __aiter__(self):
                    for _ in range(20):
                        self.reads += 1
                        if fail and self.reads == 3:
                            raise httpx.ReadError("private upstream URL and token")
                        yield b"p" * gateway.CHUNK_BYTES

            stream = LargeStream()
            application = gateway.create_app(transport=httpx.MockTransport(
                lambda request: httpx.Response(200, stream=stream, headers={"content-type": "application/pdf"})))
            endpoint = next(route.endpoint for route in application.routes if route.path == "/api/{path:path}")

            async def receive():
                return {"type": "http.request", "body": b"", "more_body": False}

            request = Request({"type": "http", "method": "GET", "path": "/api/report.pdf",
                               "raw_path": b"/api/report.pdf", "query_string": b"", "headers": []}, receive)
            response = await endpoint(request)
            self.assertEqual(stream.reads, 1)  # Only one bounded chunk prefetched.
            if fail:
                with self.assertRaisesRegex(RuntimeError, "^hosting_backend_stream_failed$"):
                    async for _ in response.body_iterator:
                        pass
            else:
                chunks = [chunk async for chunk in response.body_iterator]
                self.assertEqual(len(chunks), 20)
                self.assertTrue(all(len(chunk) == gateway.CHUNK_BYTES for chunk in chunks))
            self.assertTrue(stream.closed)

        asyncio.run(check(False))
        asyncio.run(check(True))

    def test_upload_limit_for_declared_and_chunked_bodies(self):
        with patch.object(gateway, "MAX_UPLOAD_BYTES", 8), self.client(self.forbidden) as client:
            for headers in ({"content-length": "9"}, {"content-length": "99999999999999999999"},
                            {"content-length": "1"}):
                self.assertEqual(client.post("/api/upload", content=b"123456789", headers=headers).status_code, 413)
            self.assertEqual(client.post("/api/upload", content=iter([b"1234", b"56789"])).status_code, 413)
            for length in ("-1", "invalid", "1,1"):
                self.assertEqual(client.post("/api/upload", headers={"content-length": length}).status_code, 400)

    def test_body_at_limit_and_multipart_content_type_are_forwarded(self):
        body = b"--boundary\r\nsynthetic\r\n--boundary--"

        def backend(request):
            self.assertEqual(request.content, body)
            self.assertEqual(request.headers["content-type"], "multipart/form-data; boundary=boundary")
            self.assertEqual(request.headers["content-length"], str(len(body)))
            return reply(201)

        with patch.object(gateway, "MAX_UPLOAD_BYTES", len(body)), self.client(backend) as client:
            response = client.post("/api/upload", content=body,
                                   headers={"content-type": "multipart/form-data; boundary=boundary"})
        self.assertEqual(response.status_code, 201)


if __name__ == "__main__":
    unittest.main()
