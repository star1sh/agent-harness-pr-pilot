"""Tests for scripts/check_ai_review.py and scripts/post_review.py (no network: templates and rules only)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from check_ai_review import problems, team_accounts, trusted  # noqa: E402
from post_review import finding_body, reply_body  # noqa: E402

SHA = "d71ed899ee4cd4a5dc9b473b30d25e8e4b4023a0"
GOOD = f"""### [AI 리뷰] 결과
코멘트만 남기며 병합을 막지 않습니다.
리뷰 상태: 완료

**절차 확인**
| 단계 | 결과 |
|---|---|
| 리뷰한 커밋 | {SHA[:7]} |
| 게시 직전 PR 커밋 | 같음 |

**1. 명세대로 됐나**
**2. 충돌이 없나**
**3. 코드가 최적인가**
**4. AI 지적** (줄 코멘트로 남김): Important 0 · Nit 0 · Pre-existing 0
"""


class Summary(unittest.TestCase):
    def test_complete_summary_on_latest_commit_passes(self):
        self.assertEqual(problems(GOOD, SHA), [])

    def test_missing_section_fails(self):
        self.assertIn("양식 칸 없음: **3. 코드가 최적인가**", problems(GOOD.replace("**3. 코드가 최적인가**", ""), SHA))

    def test_summary_for_an_older_commit_fails(self):
        self.assertTrue(any("다시 리뷰 필요" in p for p in problems(GOOD, "0" * 40)))

    def test_failed_or_unfinished_review_fails(self):
        for status in ("실패(PR을 읽지 못함)", "부분 완료(시간 초과)", "완료되지 않음", "완료 못 함"):
            with self.subTest(status=status):
                self.assertIn("리뷰 상태가 ‘완료’가 아님", problems(GOOD.replace("리뷰 상태: 완료", f"리뷰 상태: {status}"), SHA))

    def test_head_moved_or_unchecked_before_posting_fails(self):
        for row in ("| 게시 직전 PR 커밋 | 다름(abc1234) |", "| 게시 직전 PR 커밋 | 미확인 |", ""):
            with self.subTest(row=row):
                body = GOOD.replace("| 게시 직전 PR 커밋 | 같음 |", row)
                self.assertTrue(any("게시 직전 PR 커밋" in p for p in problems(body, SHA)))

    def test_missing_commit_fails(self):
        self.assertIn("리뷰한 커밋이 적혀 있지 않음", problems(GOOD.replace(f"| 리뷰한 커밋 | {SHA[:7]} |", ""), SHA))


class Authors(unittest.TestCase):
    def test_team_accounts_come_from_the_feature_map(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as f:
            f.write('admin: "@lead"\ncomponents:\n  a:\n    owner: "@ana"\n  b:\n    owner: ""\n')
        self.assertEqual(team_accounts(f.name), {"lead", "ana"})
        os.unlink(f.name)

    def test_pr_author_and_outsiders_are_not_trusted(self):
        c = {"user": "ana", "author_association": "COLLABORATOR"}
        self.assertFalse(trusted(c, "ana", {"ana", "lead"}))          # own PR
        self.assertTrue(trusted(c, "bob", {"ana", "lead"}))
        self.assertFalse(trusted({"user": "eve", "author_association": "MEMBER"}, "bob", {"ana", "lead"}))


class Templates(unittest.TestCase):
    def test_finding_always_has_every_field_in_order(self):
        body = finding_body({"severity": "Important", "title": "목차가 깨짐", "problem": "이름 변경", "repro": "toc_title → 오류"})
        self.assertEqual(body.splitlines(), ["**[AI 리뷰 · Important] 목차가 깨짐**", "- 문제: 이름 변경", "- 근거: 없음",
                                             "- 영향: 없음", "- 재현: toc_title → 오류", "- 제안: 없음"])

    def test_reply_template_and_allowed_results(self):
        self.assertEqual(reply_body({"result": "고침", "what": "별칭 추가", "where": "pages.py:13 (abc1234)", "check": "test_toc 통과"}),
                         "**[답변 · 고침]**\n- 처리 내용: 별칭 추가\n- 바뀐 곳: pages.py:13 (abc1234)\n- 확인: test_toc 통과")
        with self.assertRaises(ValueError):
            reply_body({"result": "승인"})
        with self.assertRaises(ValueError):
            finding_body({"severity": "높음", "title": "x"})


if __name__ == "__main__":
    unittest.main()
