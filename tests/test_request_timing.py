import json
import unittest
from types import SimpleNamespace

from gst_rag.request_timing import correlation, timed, timed_http


class TimingTests(unittest.TestCase):
    def test_nested_events_do_not_log_payload(self):
        with self.assertLogs('gst_rag.request_timing', level='INFO') as captured:
            with correlation('test-id'), timed('worker'):
                response = timed_http('http.glm.chat', lambda **kw: SimpleNamespace(status_code=200),
                                      headers={'Authorization': 'secret-value'})
        events = [json.loads(line.split(':', 2)[-1]) for line in captured.output]
        self.assertEqual(response.status_code, 200)
        self.assertEqual([e['event'] for e in events],
                         ['worker.start', 'http.glm.chat.start', 'http.glm.chat.end', 'worker.end'])
        self.assertEqual(events[1]['parent_span_id'], events[0]['span_id'])
        self.assertEqual(events[2]['http_status'], 200)
        self.assertNotIn('secret-value', str(events))

    def test_error_is_timed_without_message(self):
        with self.assertLogs('gst_rag.request_timing', level='INFO') as captured:
            with self.assertRaises(ValueError), correlation('test-id'), timed('failure'):
                raise ValueError('private content')
        self.assertIn('ValueError', captured.output[-1])
        self.assertNotIn('private content', str(captured.output))
