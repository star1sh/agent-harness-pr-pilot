import unittest
from pages import pages, count_pages


class Pages(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(pages(2), [{"index": 0}, {"index": 1}])
        self.assertEqual(pages(0), [])

    def test_count(self):
        self.assertEqual(count_pages(pages(3)), 3)
