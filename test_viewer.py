import json
import unittest
from pathlib import Path
from viewer import open_page, page_label, range_label, toc_title, total_label


class SourceLink(unittest.TestCase):
    def test_open_source(self):
        first = json.loads(Path("contracts/pages.json").read_text())["first_index"]
        for page in (1, 12):
            self.assertEqual(open_page(first + page - 1), page)


class PageLabel(unittest.TestCase):
    def test_label(self):
        self.assertEqual(page_label(0), "1쪽")
        self.assertEqual(page_label(11), "12쪽")

    def test_invalid(self):
        for value in (-1, 1.5, "3", True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError) as caught:
                    page_label(value)
                self.assertIn(f"got {value!r}", str(caught.exception))


class RangeLabel(unittest.TestCase):
    def test_range(self):
        self.assertEqual(range_label(2, 4), "3~5쪽")
        self.assertEqual(range_label(0, 0), "1쪽")

    def test_invalid(self):
        for start, end in ((-1, 2), (0, 1.5), ("1", 2), (3, 2)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    range_label(start, end)


class TotalLabel(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total_label([{"index": 0}, {"index": 1}, {"index": 2}]), "총 3쪽")
        self.assertEqual(total_label([{"index": 0}]), "총 1쪽")

    def test_empty(self):
        self.assertEqual(total_label([]), "쪽 없음")

    def test_invalid(self):
        for value in ("abc", {"index": 0}, None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    total_label(value)


class TocTitle(unittest.TestCase):
    def test_title(self):
        self.assertEqual(toc_title([{"index": i} for i in range(12)]), "전체 12쪽")

    def test_empty(self):
        self.assertEqual(toc_title([]), "쪽 없음")

    def test_invalid(self):
        for value in ("abc", {"index": 0}, None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    toc_title(value)
