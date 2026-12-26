"""Exercise actual RAGAS metric calculations with deterministic fake transports."""
import asyncio
from importlib.util import find_spec
import json
from pathlib import Path
import unittest

import numpy as np

from gst_rag.auth import Settings
from gst_rag.evaluation import create_metrics, evaluate_cases


@unittest.skipUnless(find_spec('ragas'), 'Install assurance extra for RAGAS metric tests')
class RagasTests(unittest.TestCase):
    def setUp(self):
        self.prompts = []
        prompts = self.prompts
        class Client:
            def _complete(self, data, prompt, schema):
                prompts.append(data)
                name = schema['title']
                if name == 'StatementGeneratorOutput':
                    result = {'statements':['Synthetic condition applies.']}
                elif name == 'NLIStatementOutput':
                    result = {'statements':[{'statement':'Synthetic condition applies.', 'reason':'Supported by context.', 'verdict':1}]}
                elif name == 'AnswerRelevanceOutput':
                    result = {'question':'What condition applies?', 'noncommittal':0}
                elif name == 'ContextPrecisionOutput':
                    result = {'reason':'Useful context', 'verdict':1}
                else:
                    raise ValueError('Unexpected metric schema')
                return result, {'totalTokenCount':2}
        class Encoder:
            def encode(self, texts, task):
                prompts.extend(texts)
                return np.array([[1.,0.] for _ in texts])
        self.metrics, self.judge = create_metrics(Settings(Path('.'),Path('unused'),'x'*32),
            strictness=1, client=Client(), encoder=Encoder())

    def test_three_real_metrics_and_privacy_before_judge(self):
        result = asyncio.run(evaluate_cases([{'id':'synthetic', 'user_input':'What condition applies? PAN ABCDE1234F',
            'response':'Synthetic condition applies.', 'retrieved_contexts':['Synthetic condition applies. GSTIN 27ABCDE1234F1Z5']}], self.metrics))
        self.assertEqual(result['complete_count'], 1, result)
        self.assertAlmostEqual(result['means']['faithfulness'], 1.)
        self.assertAlmostEqual(result['means']['answer_relevancy'], 1.)
        self.assertAlmostEqual(result['means']['context_precision_without_reference'], 1.)
        self.assertNotIn('ABCDE1234F', json.dumps(self.prompts))
        self.assertNotIn('27ABCDE1234F1Z5', json.dumps(self.prompts))

    def test_unreleased_answers_not_scored(self):
        report = asyncio.run(evaluate_cases([{'id':'pending', 'status':'pending_review'}], self.metrics))
        self.assertEqual(report['rows'][0]['status'], 'skipped_unreleased_answer')
        self.assertEqual(self.judge.calls, 0)

    def test_failures_are_reported_not_converted_to_zero_or_printed(self):
        class BadMetric:
            async def ascore(self, **kwargs):
                raise RuntimeError('PRIVATE_PROVIDER_ERROR')
        case = {'user_input':'Question?', 'response':'Answer.', 'retrieved_contexts':['Context']}
        result = asyncio.run(evaluate_cases([case], {'faithfulness':BadMetric()}))
        self.assertEqual(result['means'], {})
        self.assertEqual(result['rows'][0]['errors']['faithfulness'], 'RuntimeError')
        self.assertNotIn('PRIVATE_PROVIDER_ERROR', json.dumps(result))
