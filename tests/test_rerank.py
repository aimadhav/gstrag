"""Offline provider contract, ordering, cache identity and corrupt-result fallback."""
import copy
import unittest
from unittest.mock import Mock, patch
from gst_rag.rerank import JinaReranker


class Session:
    def __init__(self):
        self.calls = []
        self.payload = {'results': [{'index': 1, 'relevance_score': .9}, {'index': 0, 'relevance_score': .3}]}

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        payload = copy.deepcopy(self.payload)
        class Response:
            status_code = 200
            def json(self):
                return payload
        return Response()


class RerankTests(unittest.TestCase):
    def setUp(self):
        self.session = Session()
        self.reranker = JinaReranker(key='SYNTHETIC', session=self.session)
        self.records = [{'chunk_id': 'a', 'embedding_text': 'First passage'},
                        {'chunk_id': 'b', 'embedding_text': 'Second passage'}]

    def test_order_and_bounded_provider_contract(self):
        records, audit = self.reranker.rerank('Question?', self.records)
        self.assertEqual([r['chunk_id'] for r in records], ['b', 'a'])
        self.assertEqual(audit['status'], 'reranked')
        _, request = self.session.calls[0]
        self.assertEqual(request['json']['documents'], ['First passage', 'Second passage'])
        self.assertFalse(request['json']['return_documents'])
        self.assertEqual(request['timeout'], (5, 8))

    def test_exact_cache_reuse_and_candidate_identity(self):
        self.reranker.rerank('Question?', self.records)
        result, audit = self.reranker.rerank('Question?', self.records)
        self.assertTrue(audit['cache_hit'])
        self.assertEqual(len(self.session.calls), 1)
        changed = copy.deepcopy(self.records)
        changed[0]['embedding_text'] = 'Different permitted passage'
        self.reranker.rerank('Question?', changed)
        self.assertEqual(len(self.session.calls), 2)

    def test_provider_cannot_invent_or_duplicate_candidate_indexes(self):
        for indexes in [[0, 0], [0, 99], [True, 1], [0], [0, 1, 2]]:
            with self.subTest(indexes=indexes):
                self.session.payload = {'results': [{'index': i, 'relevance_score': .5} for i in indexes]}
                with self.assertRaises(ValueError):
                    self.reranker.rerank(str(indexes), self.records)

    @patch("gst_rag.rerank.time.sleep")
    def test_rate_limit_retry_and_safe_failure(self, sleep):
        limited = Mock(status_code=429, headers={"Retry-After": "3"})
        good = self.session.post("unused")
        self.session.post = Mock(side_effect=[limited, good])
        self.assertEqual(self.reranker.rerank("retry", self.records)[1]["status"], "reranked")
        sleep.assert_called_once_with(3)
        self.session.post = Mock(return_value=Mock(status_code=429, headers={"Retry-After": "60"}))
        with self.assertRaises(RuntimeError) as caught:
            self.reranker.rerank("long delay", self.records)
        self.assertEqual(caught.exception.code, "http_429")
        self.assertEqual(self.session.post.call_count, 1)

    def test_nonfinite_scores_rejected(self):
        self.session.payload['results'][0]['relevance_score'] = float('nan')
        with self.assertRaises(ValueError):
            self.reranker.rerank('Question?', self.records)

    def test_same_text_cannot_return_a_previous_plans_record(self):
        self.reranker.rerank('Question?', self.records)
        permitted = [{**r, 'chunk_id': 'permitted-' + r['chunk_id']} for r in self.records]
        records, audit = self.reranker.rerank('Question?', permitted)
        self.assertTrue(audit['cache_hit'])
        self.assertEqual([r['chunk_id'] for r in records], ['permitted-b', 'permitted-a'])
