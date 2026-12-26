"""Check semantic aggregation independently of the hosted judge."""
import unittest

from scripts.report_pro_relevance import average_precision, summarize


class RelevanceReportTests(unittest.TestCase):
    def test_trailing_noise_costs_precision_even_when_ap_is_perfect(self):
        group = [{"useful": value} for value in [1, 0, 0]]
        scores = summarize([group])
        self.assertEqual(scores["ap"], 1)
        self.assertEqual(scores["precision"], 1/3)

    def test_macro_weights_questions_equally(self):
        groups = [[{"useful": 1}], [{"useful": 0}] * 3]
        scores = summarize(groups)
        self.assertEqual(scores["precision"], 1/4)
        self.assertEqual(scores["macro"], 1/2)
        self.assertEqual(scores["any_useful"], 1)
        self.assertEqual(scores["all_useful"], 1)

    def test_top_five_never_pads_short_payloads(self):
        groups = [[{"useful": 1}], [{"useful": 0}] * 5 + [{"useful": 1}]]
        scores = summarize(groups, 5)
        self.assertEqual(scores["chunks"], 6)
        self.assertEqual(scores["precision"], 1/6)
        self.assertEqual(scores["any_useful"], 1)

    def test_ap_uses_precision_at_each_relevant_rank(self):
        self.assertAlmostEqual(average_precision([1, 0, 1]), (1 + 2/3)/2)
        self.assertEqual(average_precision([0, 0]), 0)

