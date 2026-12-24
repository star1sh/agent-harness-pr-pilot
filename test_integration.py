"""연결 시나리오: pages(보내는 쪽) → viewer(받는 쪽)를 실제로 이어서 돌린다."""
import unittest
from pages import pages
from viewer import labels


class PagesToViewer(unittest.TestCase):
    def test_labels_from_pages(self):
        self.assertEqual(labels(pages(2)), ["1쪽", "2쪽"])
        self.assertEqual(labels(pages(12))[-1], "12쪽")
