"""Outbound transport spies: supported identifiers must never reach providers."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from gst_rag.auth import Settings
from gst_rag.benchmark import Jina
from gst_rag.generation import GeminiClient, DraftingService
from gst_rag.privacy import redact_sensitive, sanitize_payload
from gst_rag.rerank import JinaReranker
from gst_rag.store import Store
from test_generation import Session, Provider, packet, answer, job
from test_rerank import Session as RerankSession

PAN = 'ABCDE1234F'
GSTIN = '27ABCDE1234F1Z5'


class PrivacyTests(unittest.TestCase):
    def test_common_and_obfuscated_tax_identifiers_are_masked(self):
        for value in [PAN, PAN.lower(), 'A B C D E 1 2 3 4 F', 'ABCDE.1234.F', 'ABCDE-1234-F',
                      'ＡＢＣＤＥ１２３４Ｆ', 'AB\u200bCDE1234F']:
            with self.subTest(value=value):
                self.assertEqual(redact_sensitive(value), '[PAN_REDACTED]')
        for value in [GSTIN, '27 ABCDE 1234 F 1 Z 5', '27-ABCDE-1234-F-1-Z-5']:
            self.assertEqual(redact_sensitive(value), '[GSTIN_REDACTED]')

    def test_other_supported_identifiers_are_masked(self):
        self.assertEqual(redact_sensitive('2345 6789 0123'), '[AADHAAR_REDACTED]')
        self.assertEqual(redact_sensitive('synthetic@example.org'), '[EMAIL_REDACTED]')
        self.assertEqual(redact_sensitive('Email synthetic@example.org. Next sentence.'),
                         'Email [EMAIL_REDACTED]. Next sentence.')
        self.assertEqual(redact_sensitive('+91 98765 43210'), '[PHONE_REDACTED]')

    def test_legal_numbers_and_hashes_unchanged_and_masking_idempotent(self):
        text = 'Section 2(30); 12% GST; notification 8/2021; abc6709535273def'
        self.assertEqual(redact_sensitive(text), text)
        self.assertEqual(redact_sensitive(redact_sensitive(GSTIN)), '[GSTIN_REDACTED]')
        self.assertEqual(sanitize_payload({'id': '234567890123', 'question': PAN}),
                         {'id': '234567890123', 'question': '[PAN_REDACTED]'})

    def test_new_queries_and_old_history_cannot_replay_raw_identifiers(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory)/'db')
            user = store.create_user('synthetic', 'unused')
            row = store.enqueue(user['id'], 'PAN '+PAN+' GSTIN '+GSTIN, None, [])
            self.assertNotIn(PAN, row['question'])
            self.assertNotIn(GSTIN, row['question'])
            with store.connection() as db:
                db.execute('UPDATE queries SET question=? WHERE id=?', ('Legacy '+PAN, row['id']))
            history = store.conversation_context(row['id'], user['id'], 'plus')
            self.assertNotIn(PAN, json.dumps(history))

    def test_gemini_draft_and_verifier_transport_receives_only_masked_text(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(Path(directory), Path(directory)/'db', 'x'*32, gemini_key='SYNTHETIC')
            session = Session()
            client = GeminiClient(settings, session)
            data = {'question': 'PAN '+PAN, 'conversation_context': [{'text': GSTIN}], 'evidence': [{'excerpt': PAN}]}
            client.generate(data)
            session.response.payload['candidates'][0]['content']['parts'][0]['text'] = '{}'
            client.verify(data)
            for _, request in session.calls:
                body = json.dumps(request['json'])
                self.assertNotIn(PAN, body)
                self.assertNotIn(GSTIN, body)
                self.assertIn('[PAN_REDACTED]', body)
                self.assertIn('[GSTIN_REDACTED]', body)

    def test_reranker_transport_masks_question_and_passage(self):
        session = RerankSession()
        JinaReranker(key='SYNTHETIC', session=session).rerank('GSTIN '+GSTIN,
            [{'chunk_id': 'a', 'embedding_text': PAN}, {'chunk_id': 'b', 'embedding_text': 'Safe'}])
        body = json.dumps(session.calls[0][1]['json'])
        self.assertNotIn(PAN, body)
        self.assertNotIn(GSTIN, body)

    def test_embedding_transport_and_new_cache_keys_use_masked_text(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'JINA_API_KEY': 'SYNTHETIC'}):
            class Response:
                ok = True
                def json(self):
                    return {'data': [{'index': 0, 'embedding': [1., 0.]}]}
            with patch('requests.post', return_value=Response()) as transport:
                jina = Jina(Path(directory))
                jina.encode(['GSTIN '+GSTIN+' PAN '+PAN], 'retrieval.query')
                body = json.dumps(transport.call_args.kwargs['json'])
                self.assertNotIn(PAN, body)
                self.assertNotIn(GSTIN, body)
                self.assertIn('[GSTIN_REDACTED]', body)

    def test_draft_packet_is_sanitized_before_even_a_fake_provider_sees_it(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(Path(directory), Path(directory)/'db', 'x'*32, gemini_key='SYNTHETIC')
            provider = Provider()
            evidence = packet()
            evidence['citations'][0]['excerpt'] += ' PAN '+PAN
            request = job() | {'question': 'GSTIN '+GSTIN, 'conversation_context': [{'role':'user','text':PAN}]}
            result, _ = DraftingService(settings, provider).draft(request, evidence)
            self.assertNotIn(PAN, json.dumps(provider.calls))
            self.assertNotIn(GSTIN, json.dumps(provider.calls))
            self.assertNotIn(PAN, json.dumps(result))
