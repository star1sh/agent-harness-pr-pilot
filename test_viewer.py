import json
import unittest
from pathlib import Path
from viewer import open_page, page_label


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
