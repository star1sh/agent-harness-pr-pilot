import unittest
from pages import pages, page_count, pages_between


class Pages(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(pages(2), [{"index": 0}, {"index": 1}])
        self.assertEqual(pages(0), [])

    def test_count(self):
        self.assertEqual(page_count(pages(3)), 3)

    def test_between(self):
        self.assertEqual(pages_between(2, 4), [{"index": 2}, {"index": 3}])
        self.assertEqual(pages_between(3, 3), [])
