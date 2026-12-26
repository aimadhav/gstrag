"""Offline regression tests for selecting whole evidence inside the plan boundary."""
import unittest

from gst_rag.evidence_focus import focused_books
from gst_rag.notifications import notification_context
from test_notifications import notification


def book(key, heading, text, doc="chapter"):
    return dict(chunk_id=key, headings=[heading], text=text, document_id=doc,
                source_type="icai_book", embedding_text=text)


class EvidenceFocusTests(unittest.TestCase):
    def setUp(self):
        self.explanation = book("a", "Overview", "Discounts")
        self.clause = book("b", "Value of taxable supply.", "A discount on an invoice")
        self.books = [self.explanation]
        self.pool = [*self.books, self.clause]
        self.empty = {"selected_keys": []}

    def test_companion_is_original_clause_not_synthetic_text(self):
        result = focused_books("Does a rebate affect value?", self.books, self.pool, self.empty)
        self.assertIs(result[1], self.clause)
        self.assertEqual(len(result), 2)

    def test_no_expansion_from_a_document_outside_the_leading_chapters(self):
        self.clause["document_id"] = "unrelated"
        self.assertEqual(focused_books("Value after a discount?", self.books, self.pool, self.empty), self.books)

    def test_comparison_keeps_books_and_direct_notice_does_not_pad(self):
        choice = {"selected_keys": ["central_tax:2/2025"]}
        self.assertEqual(focused_books("What does the notification cover?", self.books, self.pool, choice), [])
        self.assertTrue(focused_books("Compare the notification with the book", self.books, self.pool, choice))
        self.assertTrue(focused_books("Explain CGST on a product", self.books, self.pool, choice))

    def test_mere_change_in_scenario_does_not_force_a_notice(self):
        notice = notification()
        selected, audit = notification_context({"candidates": [notice]},
            "Would a change of buyer matter?", [], self.books, [notice])
        self.assertEqual(selected["candidates"], [])
        self.assertEqual(audit["omitted_keys"], [notice["notification"]["key"]])
        self.assertFalse(audit["scope_verified"])

    def test_parallel_rate_series_on_same_topic(self):
        central = notification("9/2025")
        integrated = notification("10/2025")
        integrated["notification"]["key"] = "integrated_tax_rate:9/2025"
        selected, audit = notification_context({"candidates": [central, integrated]},
            "Explain Integrated Tax (Rate) notification 9/2025", [], [], [central, integrated])
        self.assertEqual(selected["candidates"], [integrated])
        self.assertEqual(audit["omitted_keys"], [central["notification"]["key"]])

    def test_short_table_continuation_is_scoped_to_its_document(self):
        first = book("a", "Rates for supplies", "Row = one")
        second = book("b", "Rates for supplies", "Row = two")
        foreign = book("c", "Rates for supplies", "Row = different", "other")
        self.assertEqual(focused_books("Explain rates", [first], [first, second, foreign], self.empty),
                         [first, second])


    def test_generic_example_heading_does_not_join_distant_examples(self):
        first = book("a", "Example:", "Row = one")
        distant = book("b", "Example:", "Row = unrelated")
        self.assertEqual(focused_books("Explain rates", [first], [first, distant], self.empty),
                         [first])
