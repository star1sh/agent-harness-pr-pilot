"""Tests for the owner check in scripts/check_submission.py (no git: feature map text only)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from check_submission import others_files  # noqa: E402

MAP = """admin: "@lead"
components:
  ocr:
    owner: "@Ana"
    paths: ["src/ocr/**"]
    consumers: {cells: [viewer]}
  viewer:
    owner: '@bob'
    paths: ["src/viewer/**", "src/ui/*.py"]
  rag:
    owner: ""
    paths: ["src/rag/**"]
"""


class OwnedPaths(unittest.TestCase):
    def test_only_files_of_features_owned_by_someone_else_fail(self):
        changed = ["src/ocr/a/b.py", "src/viewer/v.py", "src/ui/x.py", "src/rag/r.py", "README.md", "contracts/pages.json"]
        self.assertEqual(others_files(changed, MAP, "ana"), ["src/viewer/v.py", "src/ui/x.py"])
        self.assertEqual(others_files(changed, MAP, "BOB"), ["src/ocr/a/b.py"])

    def test_feature_without_owner_or_no_feature_map_checks_nothing(self):
        self.assertEqual(others_files(["src/rag/r.py"], MAP, "ana"), [])
        self.assertEqual(others_files(["src/ocr/a.py"], "", "ana"), [])


if __name__ == "__main__":
    unittest.main()
