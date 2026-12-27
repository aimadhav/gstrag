import copy
import json
import unittest
from pathlib import Path

from gst_rag.auth import Settings
from gst_rag.generation import IndieRouterClient, PrimaryWithFallback, GenerationError


class Response:
    status_code = 200
    content = b'json'

    def json(self):
        return {'choices': [{'finish_reason': 'stop', 'message': {'content': '{"status":"draft"}'}}],
                'usage': {'prompt_tokens': 12, 'completion_tokens': 4}}


class Session:
    def __init__(self):
        self.calls = []
        self.response = Response()

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


class Provider:
    def __init__(self, error=None):
        self.error, self.calls = error, 0

    def generate(self, data):
        self.calls += 1
        if self.error:
            raise GenerationError(self.error)
        return {'ok': True}, {}

    verify = generate


class IndieRouterTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(Path('.'), Path('unused'), 'x' * 32, generation='indierouter',
                                 indierouter_model='glm-5.3-flash',
                                 indierouter_key='synthetic', gemini_key='synthetic-backup')

    def test_wire_and_usage(self):
        session = Session()
        result, usage = IndieRouterClient(self.settings, session).generate({'question': 'What is GST?'})
        self.assertEqual(result['status'], 'draft')
        url, kwargs = session.calls[0]
        self.assertEqual(url, 'https://api.indierouter.ai/v1/chat/completions')
        self.assertEqual(kwargs['json']['model'], 'glm-5.3-flash')
        self.assertEqual(kwargs['headers']['Authorization'], 'Bearer synthetic')
        self.assertEqual(usage['promptTokenCount'], 12)
        self.assertIn('schema', kwargs['json']['messages'][0]['content'])

    def test_fallback_only_on_availability(self):
        for reason, expected in [('provider_unavailable', 1), ('not_configured', 1),
                                 ('provider_response_invalid', 1), ('provider_safety_blocked', 0)]:
            primary, backup = Provider(reason), Provider()
            client = PrimaryWithFallback(self.settings, primary, backup)
            if expected:
                self.assertTrue(client.generate({})[0]['ok'])
            else:
                with self.assertRaises(GenerationError):
                    client.generate({})
            self.assertEqual(backup.calls, expected)

    def test_deepseek_disables_thinking_for_draft_and_verifier(self):
        from dataclasses import replace
        settings = replace(self.settings, indierouter_model='deepseek-v4.1-flash')
        session = Session()
        client = IndieRouterClient(settings, session)
        client.generate({'question': 'Synthetic GST question'})
        client.verify({'question': 'Synthetic verifier'})
        for _, kwargs in session.calls:
            self.assertEqual(kwargs['json']['model'], 'deepseek-v4.1-flash')
            self.assertEqual(kwargs['json']['chat_template_kwargs'], {'thinking': False})
            self.assertNotIn('extra_body', kwargs['json'])

    def test_content_block_never_falls_back(self):
        session = Session()
        session.response = copy.copy(session.response)
        session.response.status_code = 422
        client = PrimaryWithFallback(self.settings, IndieRouterClient(self.settings, session), Provider())
        with self.assertRaisesRegex(GenerationError, 'provider_safety_blocked'):
            client.verify({})
        self.assertEqual(client.fallback.calls, 0)
