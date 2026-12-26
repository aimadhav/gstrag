"""Bounded follow-up memory, ownership, retention and downgrade boundaries."""
import json
from pathlib import Path
import tempfile
import unittest
from gst_rag.store import Store
from gst_rag.service import Worker
from gst_rag.conversation import CLARIFY, route_question


class ConversationContextTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Store(Path(temp.name) / 'db', clock=lambda: 1000)
        self.user = self.store.create_user('alice', 'unused', 'pro')
        self.other = self.store.create_user('bob', 'unused')

    def approved(self, question, parent=None, source='icai_book'):
        row = self.store.enqueue(self.user['id'], question, None, [], parent)
        with self.store.connection() as db:
            db.execute("UPDATE queries SET status='approved',answer_text=?,citations=? WHERE id=?",
                ('Previous answer [S1]', json.dumps([{'source_type': source}]), row['id']))
        return row

    def test_prior_turns_in_order_and_only_three_ancestors(self):
        parent = None
        for i in range(5):
            parent = self.approved('Question ' + str(i), parent and parent['id'])
        context = self.store.conversation_context(parent['id'], self.user['id'], 'pro')
        self.assertEqual(len(context), 6)
        self.assertEqual(context[0]['text'], 'Question 2')
        self.assertEqual(context[-2]['text'], 'Question 4')
        self.assertNotIn('[S1]', json.dumps(context))

    def test_owner_and_expiry_are_checked(self):
        row = self.approved('Question')
        self.assertEqual(self.store.conversation_context(row['id'], self.other['id'], 'pro'), [])
        with self.store.connection() as db:
            db.execute('UPDATE queries SET expires_at=999 WHERE id=?', (row['id'],))
        self.assertEqual(self.store.conversation_context(row['id'], self.user['id'], 'pro'), [])

    def test_downgraded_followup_keeps_question_but_excludes_old_firm_answer(self):
        row = self.approved('Composite supply?', source='firm_book')
        self.store.set_plan(self.user['id'], 'plus')
        self.assertEqual(self.store.conversation_context(row['id'], self.user['id'], 'plus'),
            [{'role': 'user', 'text': 'Composite supply?'}])
        self.assertEqual(self.store.query(row['id'])['answer_text'], 'Previous answer [S1]')

    def test_worker_uses_history_for_retrieval_and_drafting(self):
        row = self.approved('What is composite supply?')
        followup = self.store.enqueue(self.user['id'], 'What are its conditions?', None, [], row['id'])
        calls = []
        class Retrieval:
            def retrieve(inner, question, *args):
                calls.append(question)
                return {'status': 'review_required', 'citations': [], 'review_reasons': []}
        class Drafter:
            def draft(inner, job, packet):
                self.assertIn('What is composite supply?', json.dumps(job['conversation_context']))
                self.assertFalse(packet.get('history_used_as_evidence', False))
                return packet, None
        Worker(self.store, Retrieval, Drafter()).run_once()
        self.assertIn('What is composite supply?', calls[0])
        self.assertIn('Current question: What are its conditions?', calls[0])
        packet = json.loads(self.store.query(followup['id'])['private_packet'])
        self.assertEqual(len(packet['conversation_context']), 2)

    def test_clarification_prompt_is_kept_for_a_short_user_reply(self):
        row = self.approved('Does this qualify?')
        with self.store.connection() as db:
            db.execute("UPDATE queries SET status='clarification_required',public_message=? WHERE id=?",
                ('Are the items sold for a single price?', row['id']))
        context = self.store.conversation_context(row['id'], self.user['id'], 'pro')
        self.assertEqual(context[-1], {'role': 'assistant', 'text': 'Are the items sold for a single price?'})

    def test_current_question_first_routes(self):
        history = [{'role': 'user', 'text': 'What is composite supply?'}]
        for q in ['How is mixed supply taxed?', 'What is transaction value?', 'How does GST TDS work?']:
            with self.subTest(q=q):
                route = route_question(q, history)
                self.assertEqual((route.kind, route.query), ('standalone', q))
        route = route_question('What are its exceptions?', history)
        self.assertEqual(route.kind, 'followup')
        self.assertIn('composite supply', route.query)
        self.assertIn('What are its exceptions?', route.query)

    def test_ambiguous_and_corrected_references(self):
        history = [{'role': 'user', 'text': 'Compare composite or mixed supply'}]
        self.assertEqual(route_question('What are its exceptions?', history).kind, 'ambiguous')
        history = [{'role': 'user', 'text': 'How is composite supply taxed?'}]
        route = route_question('I meant mixed supply, not composite supply', history)
        self.assertEqual(route.kind, 'correction')
        self.assertEqual(route.query, 'How is mixed supply taxed?')
        self.assertEqual(route_question('Actually, the other one', history).kind, 'ambiguous')
        history = [{'role': 'user', 'text': 'Does composition apply if turnover is 20 lakh?'}]
        route = route_question('Actually, turnover is 30 lakh', history)
        self.assertEqual(route.kind, 'correction')
        self.assertNotIn('20 lakh', route.query)
        self.assertIn('30 lakh', route.query)
        self.assertEqual(route_question('What about GSTR-1?', history).kind, 'standalone')
        self.assertEqual(route_question('What are the exceptions?', history).kind, 'followup')
        self.assertEqual(route_question('What are its exceptions?', []).kind, 'ambiguous')
        history = [{'role': 'user', 'text': 'What are its exceptions?'},
                   {'role': 'assistant', 'text': CLARIFY}]
        route = route_question('Composite supply', history)
        self.assertEqual(route.kind, 'clarified')
        self.assertIn("Composite supply's exceptions", route.query)

    def test_ambiguous_route_is_delivered_without_retrieval(self):
        row = self.approved('Compare composite or mixed supply')
        followup = self.store.enqueue(self.user['id'], 'What are its exceptions?', None, [], row['id'])
        def forbidden():
            return None
        class Retrieval:
            def retrieve(inner, *args):
                self.fail('Ambiguous query must not retrieve')
        Worker(self.store, Retrieval).run_once()
        result = self.store.query(followup['id'])
        self.assertEqual(result['status'], 'clarification_required')
        self.assertIn('Which provision', result['public_message'])
