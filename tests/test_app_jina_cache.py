"""Offline compatibility checks for the app's incremental embedding cache."""

import hashlib
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import numpy as np

from gst_rag.vector_store import Jina, app_jina


class AppJinaCacheTest(unittest.TestCase):
    @patch.dict(os.environ, {"JINA_API_KEY": "offline"})
    @patch("requests.post")
    def test_read_only_seed_and_incremental_misses(self, post):
        query, passage = "retrieval.query", "retrieval.passage"
        saved = "GST ₹"

        def key(task):
            return hashlib.sha256(json.dumps([Jina.model, task, saved], ensure_ascii=False).encode()).hexdigest()

        for location in ("app/cache", "processed/notification_experiment_v01"):
            with self.subTest(location=location), tempfile.TemporaryDirectory() as tmp:
                post.reset_mock()
                seed = Path(tmp) / "data" / location / "jina_cache.json"
                seed.parent.mkdir(parents=True)
                original = json.dumps({key(query): [3, 4], key(passage): [0, 2]}).encode()
                seed.write_bytes(original)
                stamp = seed.stat().st_mtime_ns
                post.return_value.json.return_value = {
                    "data": [{"index": 0, "embedding": [2, 0]}], "usage": {"total_tokens": 3}}
                client = app_jina(tmp)
                np.testing.assert_allclose(client.encode([saved], passage), [[0, 1]])
                expected = [[1, 0], [0.6, 0.8], [1, 0]]
                texts = ["new", saved, "new"]
                np.testing.assert_allclose(client.encode(texts, query), expected)
                self.assertEqual(post.call_args.kwargs["json"]["input"], ["new"])
                self.assertEqual((client.requests, client.tokens), (1, 3))
                np.testing.assert_allclose(app_jina(tmp).encode(texts, query), expected)
                post.assert_called_once()
                with closing(sqlite3.connect(client.db_path)) as db:
                    self.assertEqual(db.execute("SELECT count(*) FROM embeddings").fetchone(), (1,))
                self.assertEqual(seed.read_bytes(), original)
                self.assertEqual(seed.stat().st_mtime_ns, stamp)
                self.assertEqual(list(Path(tmp).rglob("jina_cache.json")), [seed])
