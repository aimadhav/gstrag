import unittest
from gst_rag.judge import validate_checks

class JudgeTests(unittest.TestCase):
    def setUp(self):
        self.data = {"points":[{"id":1}], "answer_lines":[{"line":2,"text":"Same day."}],
                     "evidence":[{"citation_id":"S1","source_type":"firm_book"},
                                 {"citation_id":"S2","source_type":"notification"}]}
        self.item = dict(id=1,status="covered",answer_ids=[2],reason="Timing matches",notification_id="")

    def test_quote_from_actual_answer(self):
        self.assertEqual(validate_checks(self.data,{"checks":[self.item]})[0]["quote"],"Same day.")

    def test_reject_invalid(self):
        for edit in [dict(id=2),dict(answer_ids=[3]),dict(status="missing"),dict(answer_ids=[]),
                     dict(status="review",notification_id="S1"),dict(notification_id="S2")]:
            with self.assertRaises(ValueError):
                validate_checks(self.data,{"checks":[self.item | edit]})

    def test_duplicate(self):
        self.data["points"].append({"id":2})
        with self.assertRaises(ValueError):
            validate_checks(self.data,{"checks":[self.item,self.item | dict(status="missing",answer_ids=[])]})

    def test_amendment_review(self):
        item=self.item | dict(status="review",notification_id="S2")
        self.assertEqual(validate_checks(self.data,{"checks":[item]})[0]["status"],"review")
