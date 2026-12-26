"""The researcher catalogue exposes only identities/dates from the active corpus."""
import json
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from gst_rag.api import create_app
from gst_rag.auth import Settings, issue_token
from gst_rag.ingestion import write_json
from gst_rag.store import Store


class NotificationCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(self.temp)
        self.settings = Settings(self.root, self.root / "users.sqlite3", "n" * 48, worker_enabled=False, generation="off")
        self.store = Store(self.settings.db_path)
        self.plus = self.store.create_user("researcher", "unused-fixture-hash", "plus")
        self.pro = self.store.create_user("pro-researcher", "unused-fixture-hash", "pro")
        self.bundle = {"sources": [
            {"document_id": "notice", "source_type": "notification", "name": "DO_NOT_PROJECT_SOURCE_PATH", "pdf_path": "PRIVATE.pdf"},
            {"document_id": "firm", "source_type": "firm_book", "name": "PRIVATE_FIRM_BOOK"},
            {"document_id": "archived", "source_type": "notification", "archived": True},
        ], "records": [], "links": []}
        self.http = self.enterContext(TestClient(create_app(self.settings, self.store)))

    def record(self, key="central_tax_rate:8/2025", **overrides):
        return {"document_id": "notice", "source_type": "notification", "plan_required": "plus",
                "text": "PRIVATE_SOURCE_EXCERPT", "source_refs": ["PRIVATE_REF"],
                "notification": {"key": key, "issued_on": "2025-01-01", "effective_from": "2025-01-02",
                                 "reviewer_id": "PRIVATE_REVIEWER", "source_url": "PRIVATE_URL"}, **overrides}

    def get(self, user=None, params=""):
        write_json(self.root / "data/app/corpus.json", self.bundle)
        return self.http.get("/notifications" + params, headers={"Authorization": "Bearer " + issue_token(user or self.plus, self.settings)})

    def test_requires_authentication(self):
        self.assertEqual(self.http.get("/notifications").status_code, 401)

    def test_only_safe_fields_and_same_access_for_both_plans(self):
        self.bundle["records"] = [self.record(), {"document_id": "firm", "source_type": "firm_book", "plan_required": "pro", "text": "PRIVATE_FIRM_CONTENT"}]
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.get(self.pro).json())
        self.assertEqual(set(response.json()[0]), {"key", "title", "issued_on", "effective_from"})
        self.assertNotIn("PRIVATE", response.text)
        self.assertNotIn("pdf", response.text.lower())

    def test_empty_catalog_does_not_invent_updates(self):
        self.assertEqual(self.get().json(), [])

    def test_same_notification_number_keeps_each_series_separate(self):
        self.bundle["records"] = [self.record(f"{series}:1/2026") for series in
                                  ("central_tax", "central_tax_rate", "integrated_tax_rate", "union_territory_tax_rate")]
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.get(self.pro).json())
        self.assertEqual({row["title"].split(" · ")[1] for row in response.json()},
                         {"Central Tax", "Central Tax (Rate)", "Integrated Tax (Rate)", "Union Territory Tax (Rate)"})

    def test_deduplicates_clauses_and_sorts_by_issue_date(self):
        later = self.record("central_tax:9/2025")
        later["notification"] = later["notification"] | {"issued_on": "2025-02-01", "effective_from": "2025-02-02"}
        self.bundle["records"] = [self.record(), self.record(), later]
        response = self.get().json()
        self.assertEqual([r["key"] for r in response], ["central_tax:9/2025", "central_tax_rate:8/2025"])

    def test_archived_and_ineligible_records_not_listed(self):
        self.bundle["records"] = [self.record(document_id="archived"), self.record(eligible_for_retrieval=False)]
        self.assertEqual(self.get().json(), [])

    def test_staging_never_read_and_publication_refreshes_next_request(self):
        staged = self.root / "data/app/notification_sync/staging/example/staged.json"
        write_json(staged, {"records": [self.record()]})
        self.assertEqual(self.get().json(), [])
        self.bundle["records"] = [self.record()]
        self.assertEqual(len(self.get().json()), 1)

    def test_conflicting_dates_fail_closed(self):
        conflicting = self.record()
        conflicting["notification"]["effective_from"] = "2025-01-03"
        self.bundle["records"] = [self.record(), conflicting]
        response = self.get()
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("PRIVATE", response.text)

    def test_malformed_metadata_returns_safe_error(self):
        for value in ["bad-key", None]:
            with self.subTest(value=value):
                self.bundle["records"] = [self.record(value)]
                response = self.get()
                self.assertEqual(response.status_code, 503)
                self.assertNotIn("PRIVATE", response.text)

    def test_bounded_pagination(self):
        self.bundle["records"] = [self.record("central_tax:8/2025"), self.record("central_tax:9/2025")]
        self.assertEqual(len(self.get(params="?limit=1&offset=1").json()), 1)
        self.assertEqual(self.get(params="?limit=101").status_code, 422)


if __name__ == "__main__": unittest.main()
