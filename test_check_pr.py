"""Tests for scripts/check_pr.py (no git: text only)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from check_pr import spec_problems, template_problems, test_warnings  # noqa: E402

TEMPLATE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".github", "pull_request_template.md"), encoding="utf-8").read()


def filled(**changes):
    body = TEMPLATE
    for part in ("## 1. 해결할 문제", "## 2. 구현 결정", "## 3. 제출 기준 [재제출 때 갱신]", "## 4. 자체 검사 [재제출 때 갱신]"):
        body = body.replace(part, part + "\n- 실제로 쓴 내용")
    for old, new in changes.items():
        body = body.replace(old, new)
    return body


class Template(unittest.TestCase):
    def test_filled_template_passes(self):
        self.assertEqual(template_problems(filled(), TEMPLATE), [])

    def test_unfilled_or_missing_sections_fail(self):
        self.assertEqual(len(template_problems(TEMPLATE, TEMPLATE)), 4)  # sections 1-4 untouched; 5 and 6 may stay empty
        body = filled().replace("## 2. 구현 결정", "## 구현 결정")
        self.assertIn("PR 양식 칸 없음: ## 2. 구현 결정", template_problems(body, TEMPLATE))


class Spec(unittest.TestCase):
    def test_spec_change_needs_an_agreement_pr_link(self):
        self.assertEqual(len(spec_problems(["contracts/pages.json", "pages.py"], "규격 변경")), 1)
        self.assertEqual(spec_problems(["contracts/pages.json"], "관련 합의 PR: #12(병합됨)"), [])
        self.assertEqual(spec_problems(["contracts/pages.json"], "- PR 종류: 합의"), [])
        self.assertEqual(spec_problems(["pages.py"], "규격 그대로"), [])

    def test_unfilled_kind_line_is_not_an_agreement_pr(self):
        self.assertEqual(len(spec_problems(["contracts/pages.json"], "- PR 종류: 구현 / 합의(공유 규격 기록만 변경)")), 1)


class Tests(unittest.TestCase):
    def test_removed_test_or_assert_is_warned_only_in_test_files(self):
        diff = "--- a/test_viewer.py\n+++ b/test_viewer.py\n@@ -3 +3 @@\n-    assert label(0) == '1쪽'\n+    pass\n" \
               "--- a/viewer.py\n+++ b/viewer.py\n@@ -1 +1 @@\n-assert x\n+y\n" \
               "--- a/tests/test_api.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-def test_upload():\n"
        warns = test_warnings(diff)
        self.assertEqual(len(warns), 2)
        self.assertTrue(warns[0].startswith("test_viewer.py:") and warns[1].startswith("tests/test_api.py:"))


if __name__ == "__main__":
    unittest.main()
