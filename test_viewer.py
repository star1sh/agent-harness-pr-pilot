import json
import unittest
from pathlib import Path
from viewer import open_page


class SourceLink(unittest.TestCase):
    def test_open_source(self):
        first = json.loads(Path("contracts/pages.json").read_text())["first_index"]
        for page in (1, 12):
            self.assertEqual(open_page(first + page - 1), page)
