"""Public /api routing and lifespan ownership; never pretend local disk is durable."""

from contextlib import asynccontextmanager
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient


def entrypoint():
    spec = importlib.util.spec_from_file_location("gst_vercel_entrypoint", Path(__file__).resolve().parents[1] / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VercelEntrypointTests(unittest.TestCase):
    def test_original_prefixed_path_routes_and_child_lifespan_is_run(self):
        events = []

        @asynccontextmanager
        async def lifespan(app):
            events.append("start")
            yield
            events.append("stop")

        backend = FastAPI(lifespan=lifespan)

        @backend.get("/health")
        def health(request: Request):
            return {"status": "ok", "root_path": request.scope["root_path"]}

        @backend.get("/protected")
        def protected():
            from fastapi import HTTPException
            raise HTTPException(401, "credentials_required")

        with patch.dict("os.environ", {"VERCEL": "1", "VERCEL_ENV": "development"}, clear=True):
            with TestClient(entrypoint().create_service(lambda: backend)) as client:
                self.assertEqual(events, ["start"])
                self.assertEqual(client.get("/api/health").json(), {"status": "ok", "root_path": "/api"})
                self.assertEqual(client.get("/api/protected").status_code, 401)
                self.assertEqual(client.get("/health").status_code, 404)
        self.assertEqual(events, ["start", "stop"])

    def test_cloud_never_constructs_local_storage_and_returns_truthful_503(self):
        for env in ({"VERCEL": "1"}, {"VERCEL_ENV": "production"}, {"VERCEL_ENV": "preview"}):
            with self.subTest(env=env), patch.dict("os.environ", env, clear=True):
                def forbidden_factory():
                    raise AssertionError("No local database/worker in cloud Functions")
                with TestClient(entrypoint().create_service(forbidden_factory)) as client:
                    for path in ("/api/health", "/api/queries", "/api/auth/token"):
                        response = client.get(path)
                        self.assertEqual(response.status_code, 503)
                        self.assertEqual(response.headers["cache-control"], "no-store")
                        self.assertEqual(response.json(), {"status": "unavailable", "error": "hosting_storage_unconfigured"})

    def test_local_service_storage_is_isolated_from_normal_demo(self):
        from gst_rag.auth import Settings
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict("os.environ", {"GST_STORAGE_ROOT": directory}, clear=True), patch("dotenv.load_dotenv"):
                settings = Settings.local()
            self.assertEqual(settings.root, Path(directory).resolve())
            self.assertEqual(settings.db_path, Path(directory).resolve() / "data/app/gstrag.sqlite3")
            self.assertTrue((settings.root / "data/app/jwt.key").is_file())

    def test_relative_service_storage_is_rejected(self):
        from gst_rag.auth import Settings
        with patch.dict("os.environ", {"GST_STORAGE_ROOT": "tmp/relative"}, clear=True), patch("dotenv.load_dotenv"):
            with self.assertRaisesRegex(ValueError, "absolute"):
                Settings.local()


if __name__ == "__main__":
    unittest.main()
