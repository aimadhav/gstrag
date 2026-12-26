"""Selective release, fail-closed quality checks and final access rechecks."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from gst_rag.api import create_app
from gst_rag.auth import PASSWORDS, Settings, issue_token
from gst_rag.generation import DraftingService
from gst_rag.ingestion import write_json
from gst_rag.quality import claims_for_check
from gst_rag.store import Store
from test_generation import answer, packet


class CheckedProvider:
    def __init__(self):
        self.raw = answer()
        self.raw.update(latest_notification=[], practical_effect=[], review_flags=[])
        self.verify_calls = []
        self.change_verdict = lambda verdict: verdict
        self.callback = None
        self.unavailable = False

    def generate(self, data):
        return copy.deepcopy(self.raw), {"totalTokenCount": 12}

    def verify(self, data):
        self.verify_calls.append(copy.deepcopy(data))
        if self.unavailable:
            raise RuntimeError('PRIVATE_PROVIDER_ERROR')
        if self.callback:
            self.callback()
        verdict = {"claim_checks": [{"claim_id": c["claim_id"], "supported": True} for c in data["claims"]],
            "evidence_complete": True, "answers_question": True, "critical_context_missing": False, "conflict_found": False, "firm_opinion_used": False}
        return self.change_verdict(verdict), {"totalTokenCount": 8}


class SelectiveReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password_hash = PASSWORDS.hash('synthetic-check-password')

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        write_json(root / 'data/app/corpus.json', {"records": [], "sources": [], "links": []})
        self.settings = Settings(root, root / 'db', 'x' * 32, worker_enabled=False,
                                 gemini_key='SYNTHETIC', gemini_allow_firm_content=True)
        self.store = Store(self.settings.db_path)
        self.user = self.store.create_user('plus', self.password_hash)
        self.provider = CheckedProvider()
        self.evidence = packet()
        self.app = create_app(self.settings, self.store, service_factory=lambda: self,
                              drafter=DraftingService(self.settings, self.provider))
        self.client = self.enterContext(TestClient(self.app))

    def retrieve(self, question, topics, as_of, plan):
        result = copy.deepcopy(self.evidence)
        result['plan_used'] = plan
        return result

    def request(self, question='Explain the conceptual synthetic book condition.'):
        headers = {'Authorization': 'Bearer ' + issue_token(self.user, self.settings)}
        submitted = self.client.post('/queries', json={'question': question}, headers=headers)
        self.assertEqual(submitted.status_code, 202)
        self.app.state.worker.run_once()
        row = self.store.query(submitted.json()['id'])
        return row, self.client.get('/queries/' + row['id'], headers=headers).json()

    def assert_private(self, row, public):
        self.assertEqual(public['status'], 'pending_review')
        self.assertIsNone(public['answer'])
        self.assertEqual(public['citations'], [])
        self.assertIsNone(public['approval_kind'])

    def test_routine_answer_is_automatically_released_without_fake_admin_approval(self):
        row, public = self.request()
        self.assertEqual(public['status'], 'approved')
        self.assertEqual(public['approval_kind'], 'automatic')
        self.assertEqual(public['answer'], row['draft_text'])
        self.assertEqual(set(public['citations'][0]), {'citation_id', 'source_name', 'source_type', 'pages'})
        for secret in ['packet', 'draft_text', 'PRIVATE_PDF', 'generation_details']:
            self.assertNotIn(secret, json.dumps(public))
        self.assertEqual(json.loads(row['private_packet'])['review_reasons'], [])
        self.assertEqual(len(self.provider.verify_calls), 1)

    def test_missing_date_does_not_block_a_pure_conceptual_answer(self):
        row, public = self.request('Explain a concept. Do not determine a transaction tax rate or liability.')
        self.assertEqual(public['approval_kind'], 'automatic')

    def penalty_evidence(self, source='icai_book'):
        self.evidence = packet(source)
        text = 'Under synthetic provision A the penalty is ten units for a late filing.'
        self.evidence['citations'][0]['excerpt'] = text
        self.provider.raw.update(review_flags=['compliance_action'], book_explanation=[
            {'text': text, 'evidence': [{'citation_id': 'S1', 'quote': text}]}])

    def test_supported_penalty_passes_for_both_plans(self):
        for plan, source in [('plus', 'icai_book'), ('pro', 'firm_book')]:
            self.store.set_plan(self.user['id'], plan)
            self.penalty_evidence(source)
            row, public = self.request('What is the penalty for late filing under provision A?')
            self.assertEqual(public['approval_kind'], 'automatic')
            self.assertEqual(public['citations'][0]['source_type'], source)
            self.assertIn('ten units', public['answer'])
        self.assertEqual(len(self.provider.verify_calls), 2)

    def test_partial_penalty_answer_requires_review_even_with_supported_claims(self):
        self.penalty_evidence()
        self.provider.change_verdict = lambda v: v | {'evidence_complete': False}
        row, public = self.request('What penalty and filing deadline does provision A specify?')
        self.assert_private(row, public)
        self.assertIn('documentary_support_incomplete', json.loads(row['private_packet'])['review_reasons'])

    def test_missing_completeness_verdict_never_releases(self):
        self.provider.change_verdict = lambda v: {k:x for k,x in v.items() if k != 'evidence_complete'}
        self.assert_private(*self.request())

    def test_unsupported_ordinary_claim_requires_review(self):
        self.provider.change_verdict = lambda v: v | {'claim_checks': [{'claim_id': 'B1', 'supported': False}]}
        self.assert_private(*self.request())

    def test_verifier_cannot_omit_a_claim_and_release(self):
        self.provider.change_verdict = lambda v: v | {'claim_checks': []}
        self.assert_private(*self.request())

    def test_unknown_quality_claim_id_requires_review(self):
        self.provider.change_verdict = lambda v: v | {'claim_checks': [{'claim_id': 'B2', 'supported': True}]}
        self.assert_private(*self.request())

    def test_duplicate_verifier_claim_ids_require_review(self):
        self.provider.change_verdict = lambda v: v | {'claim_checks': [{'claim_id': 'B1', 'supported': True}] * 2}
        self.assert_private(*self.request())

    def test_customer_cannot_request_automatic_release_as_an_input_field(self):
        headers = {'Authorization': 'Bearer ' + issue_token(self.user, self.settings)}
        response = self.client.post('/queries', headers=headers,
            json={'question': 'Explain the concept.', 'delivery': {'action': 'automatic'}})
        self.assertEqual(response.status_code, 422)

    def test_quality_transport_failure_stays_private_and_redacted(self):
        self.provider.unavailable = True
        row, public = self.request()
        self.assertEqual(public['status'], 'safe_refusal')
        self.assertIsNone(public['answer'])
        self.assertIn('try again', public['message'])
        self.assertNotIn('PRIVATE_PROVIDER_ERROR', row['private_packet'])

    def test_conflict_and_firm_opinion_each_require_review(self):
        for field in ['conflict_found', 'firm_opinion_used']:
            with self.subTest(field=field):
                self.provider.change_verdict = lambda v: v | {field: True}
                self.assert_private(*self.request())

    def test_wrong_question_answer_requires_review(self):
        self.provider.change_verdict = lambda v: v | {'answers_question': False}
        row, public = self.request()
        self.assert_private(row, public)

    def test_provisional_uncertainty_is_rechecked(self):
        self.provider.raw['review_flags'] = ['uncertain']
        row, public = self.request()
        self.assertEqual(public['approval_kind'], 'automatic')
        self.assertEqual(len(self.provider.verify_calls), 1)

    def test_truncated_used_source_requires_review(self):
        self.evidence['citations'][0]['truncated_for_budget'] = True
        self.assert_private(*self.request())

    def test_used_notification_can_pass_a_grounding_check(self):
        self.provider.raw['latest_notification'] = answer()['latest_notification']
        row, public = self.request()
        self.assertEqual(public['approval_kind'], 'automatic')

    def test_firm_book_explanation_is_not_automatically_treated_as_firm_opinion(self):
        self.store.set_plan(self.user['id'], 'pro')
        self.evidence = packet('firm_book')
        row, public = self.request()
        self.assertEqual(public['approval_kind'], 'automatic')
        self.assertEqual(public['citations'][0]['source_type'], 'firm_book')

    def test_tentative_firm_opinion_flag_can_be_corrected_by_grounding_check(self):
        self.store.set_plan(self.user['id'], 'pro')
        self.evidence = packet('firm_book')
        self.provider.raw['review_flags'] = ['firm_opinion']
        row, public = self.request()
        self.assertEqual(public['approval_kind'], 'automatic')
        quality = json.loads(row['private_packet'])['quality_check']
        self.assertTrue(quality['draft_opinion_flag_rechecked'])
        self.assertFalse(quality['verdict']['firm_opinion_used'])

    def test_confirmed_opinion_flag_remains_private(self):
        self.provider.raw['review_flags'] = ['firm_opinion']
        self.provider.change_verdict = lambda v: v | {'firm_opinion_used': True}
        self.assert_private(*self.request())

    def test_explicit_author_opinion_is_never_softened_by_the_quality_gate(self):
        self.evidence['citations'][0]['excerpt'] += ' In our opinion, a different interpretation is possible.'
        self.provider.raw['book_explanation'][0]['text'] = 'In our opinion, a different interpretation is possible.'
        self.provider.raw['book_explanation'][0]['evidence'][0]['quote'] = 'In our opinion, a different interpretation is possible.'
        row, public = self.request()
        self.assert_private(row, public)
        self.assertEqual(self.provider.verify_calls, [])
        self.assertIn('explicit_firm_opinion', json.loads(row['private_packet'])['review_reasons'])

    def test_adjacent_unused_opinion_does_not_block_quoted_law(self):
        self.evidence['citations'][0]['excerpt'] += ' In our opinion, a different interpretation is possible.'
        row, public = self.request()
        self.assertEqual(public['approval_kind'], 'automatic')

    def test_missing_ordinary_facts_asks_user_instead_of_admin(self):
        self.provider.change_verdict = lambda v: v | {'critical_context_missing': True,
            'clarification_question': 'Are these goods supplied for a single price?'}
        row, public = self.request()
        self.assertEqual(public['status'], 'clarification_required')
        self.assertEqual(public['message'], 'Are these goods supplied for a single price?')
        self.assertIsNone(public['answer'])
        self.assertEqual(public['citations'], [])

    def test_no_evidence_requires_review_without_calling_verifier(self):
        self.evidence['citations'] = []
        row, public = self.request()
        self.assert_private(row, public)
        self.assertEqual(self.provider.verify_calls, [])

    def test_missing_facts_with_conflict_still_requires_admin(self):
        self.provider.change_verdict = lambda v: v | {'critical_context_missing': True, 'conflict_found': True}
        self.assert_private(*self.request())

    def test_nemo_output_block_overrides_otherwise_automatic_answer(self):
        from gst_rag.guardrails import NemoGuard

        class Guard(NemoGuard):
            def check(self, direction, text):
                return {'engine':'nemo', 'status':'blocked' if direction == 'output' else 'passed'}
        self.app.state.worker.guard = Guard()
        row, public = self.request()
        self.assert_private(row, public)
        packet = json.loads(row['private_packet'])
        self.assertEqual(packet['quality_check']['status'], 'passed')
        self.assertEqual(packet['guardrails']['output']['status'], 'blocked')
        self.assertFalse(packet['generation_details']['automatic_approval'])

    def test_greetings_use_no_retrieval_or_model_verifier(self):
        self.retrieve = lambda *a: (_ for _ in ()).throw(AssertionError('No retrieval for greeting'))
        row, public = self.request('Hello!')
        self.assertEqual(public['status'], 'approved')
        self.assertIn('GST question', public['answer'])
        self.assertEqual(self.provider.verify_calls, [])

    def test_admin_all_scope_includes_completed_clarification_and_queued_messages(self):
        admin = self.store.create_user('admin', self.password_hash, 'pro', 'admin')
        approved, _ = self.request()
        self.provider.change_verdict = lambda v: v | {'evidence_complete': False}
        pending, _ = self.request('What penalty applies?')
        self.provider.change_verdict = lambda v: v | {'critical_context_missing': True}
        clarification, _ = self.request()
        queued = self.store.enqueue(self.user['id'], 'Not processed yet', None, [])
        headers = {'Authorization': 'Bearer ' + issue_token(admin, self.settings)}
        rows = self.client.get('/admin/reviews?scope=all', headers=headers).json()
        self.assertEqual({row['id'] for row in rows}, {r['id'] for r in [approved, pending, clarification, queued]})
        self.assertEqual({row['username'] for row in rows}, {'plus'})
        self.assertEqual({row['status'] for row in rows}, {'approved', 'pending_review', 'clarification_required', 'queued'})
        self.assertEqual([row['id'] for row in self.client.get('/admin/reviews', headers=headers).json()], [pending['id']])
        published = next(r for r in rows if r['id'] == approved['id'])
        self.assertEqual(published['answer'], approved['answer_text'])
        self.assertEqual(published['released_citation_ids'], ['S1'])
        page1 = self.client.get('/admin/reviews?scope=all&limit=2', headers=headers).json()
        page2 = self.client.get('/admin/reviews?scope=all&limit=2&offset=2', headers=headers).json()
        self.assertEqual({r['id'] for r in page1 + page2}, {r['id'] for r in rows})
        user_headers = {'Authorization': 'Bearer ' + issue_token(self.user, self.settings)}
        self.assertEqual(self.client.get('/admin/reviews?scope=all', headers=user_headers).status_code, 403)

    def test_forged_greeting_cannot_publish_a_substantive_answer(self):
        from gst_rag.quality import POLICY_VERSION
        queued = self.store.enqueue(self.user['id'], 'Explain the concept.', None, [])
        job = self.store.claim()
        self.store.finish(job, {'status': 'review_required', 'delivery': {'action': 'conversation', 'policy': POLICY_VERSION},
            'review_reasons': []}, 'Unverified answer')
        self.assertEqual(self.store.query(queued['id'])['status'], 'pending_review')

    def test_plan_change_during_quality_check_requeues_instead_of_releasing(self):
        self.store.set_plan(self.user['id'], 'pro')
        self.evidence = packet('firm_book')
        self.provider.callback = lambda: self.store.set_plan(self.user['id'], 'plus')
        row, public = self.request()
        self.assertEqual(public['status'], 'queued')
        self.assertIsNone(public['answer'])
        self.assertIsNone(row['private_packet'])

    def test_forged_automatic_flag_cannot_release_without_quality_proof(self):
        queued = self.store.enqueue(self.user['id'], 'Explain the concept.', None, [], None)
        job = self.store.claim()
        forged = packet() | {'delivery': {'action': 'automatic', 'policy': 'selective-review-v1'}}
        self.store.finish(job, forged, 'Unverified draft')
        self.assertEqual(self.store.query(queued['id'])['status'], 'pending_review')
