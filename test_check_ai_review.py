"""Tests for scripts/check_ai_review.py (no network: only the template checks)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from check_ai_review import problems  # noqa: E402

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


class Template(unittest.TestCase):
    def test_complete_summary_on_latest_commit_passes(self):
        self.assertEqual(problems(GOOD, SHA), [])

    def test_missing_section_fails(self):
        self.assertIn("양식 칸 없음: **3. 코드가 최적인가**", problems(GOOD.replace("**3. 코드가 최적인가**", ""), SHA))

    def test_summary_for_an_older_commit_fails(self):
        self.assertTrue(any("다시 리뷰 필요" in p for p in problems(GOOD, "0" * 40)))

    def test_failed_review_fails(self):
        self.assertIn("리뷰 상태가 ‘완료’가 아님", problems(GOOD.replace("리뷰 상태: 완료", "리뷰 상태: 실패(PR을 읽지 못함)"), SHA))

    def test_head_moved_before_posting_fails(self):
        moved = GOOD.replace("| 게시 직전 PR 커밋 | 같음 |", "| 게시 직전 PR 커밋 | 다름(abc1234) |")
        self.assertIn("게시 직전에 PR 커밋이 바뀌었음: 다시 리뷰 필요", problems(moved, SHA))

    def test_missing_commit_fails(self):
        self.assertIn("리뷰한 커밋이 적혀 있지 않음", problems(GOOD.replace(f"| 리뷰한 커밋 | {SHA[:7]} |", ""), SHA))


if __name__ == "__main__":
    unittest.main()
