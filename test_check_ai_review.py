"""Tests for scripts/check_ai_review.py and scripts/post_review.py (no network: gh is replaced in memory)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
import check_ai_review  # noqa: E402
import post_review  # noqa: E402
from check_ai_review import problems, team_accounts, trusted  # noqa: E402
from post_review import TODO, carry_summary, finding_body, last_reviewed, reply_body, risky_main_changes, same_change  # noqa: E402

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

NEW_STEPS = ("| 결과 | 절차 |\n|---|---|\n| ✅ 완료 | **AI 리뷰 실행**<br>내장 /code-review, 1회째(처음) |\n"
             f"| ✅ 같음 | **게시 직전 PR 커밋**<br>PR 최신 커밋을 다시 읽어 봄. 리뷰한 커밋 {SHA[:7]} 그대로 |\n")
NEW_GOOD = GOOD.replace(f"| 단계 | 결과 |\n|---|---|\n| 리뷰한 커밋 | {SHA[:7]} |\n| 게시 직전 PR 커밋 | 같음 |\n", NEW_STEPS)
TABLES = f"""### [AI 리뷰] 결과
코멘트만 남김(병합을 막지 않음).
리뷰 상태: 완료

**절차 확인**: ✅ 모두 확인
| 결과 | 절차 |
|---|---|
| ✅ 확인 | **AI 리뷰 실행**<br>내장 /code-review, 1회째(처음) |
| ✅ 확인 | **게시 직전 PR 커밋**<br>PR 최신 커밋을 다시 읽어 봄. 리뷰한 커밋 {SHA[:7]} 그대로 |

**1. 명세 충족 여부**: ✅ 충족 1 · ❌ 미충족 0 · ❓ 확인 필요 0
| 코드 확인 | 명세 항목 |
|---|---|
| ✅ 충족 | **목차 제목 표시**<br>쪽이 12개면 "전체 12쪽" |

**필수 검사(리뷰 시점)**: ❌ 1개 실패
| 결과 | 필수 검사 |
|---|---|
| ❌ 실패 | **viewer**<br>viewer 기능 시험 |
| ⏳ 대기 | **ai-review**<br>이 요약이 올라가면 돎 |

**2. 충돌 여부**: ✅ 없음
| 결과 | 확인 항목 |
|---|---|
| ✅ 없음 | **main과 병합 충돌**<br>mergeable=MERGEABLE |
| ✅ 없음 | **다른 기능과의 충돌**<br>받는 쪽 없음 |

**3. 코드 최적성** (참고 의견): ✅ 특이사항 없음

**4. AI 지적** (줄 코멘트로 남김): 🔴 1 · 🟡 0 · 🟣 0
| 등급 | 지적 |
|---|---|
| 🔴 Important | **번호가 1 밀림**<br>`pages.py:3`<br>줄 코멘트: 있음 |
"""


class Summary(unittest.TestCase):
    def test_complete_summary_on_latest_commit_passes(self):
        self.assertEqual(problems(GOOD, SHA), [])

    def test_missing_section_fails(self):
        self.assertIn("양식 칸 없음: **3. 코드 최적성**", problems(GOOD.replace("**3. 코드가 최적인가**", ""), SHA))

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
            f.write('admin: "@lead"\ncomponents:\n  a:\n    owner: "@ana"\n  b:\n    owner: ""\n  c:\n    owner: \'@Bob\'\n')
        self.assertEqual(team_accounts(f.name), {"lead", "ana", "bob"})
        os.unlink(f.name)

    def test_pr_author_and_outsiders_are_not_trusted(self):
        c = {"user": "ana", "author_association": "COLLABORATOR"}
        self.assertFalse(trusted(c, "ana", {"ana", "lead"}))          # own PR
        self.assertTrue(trusted(c, "bob", {"ana", "lead"}))
        self.assertFalse(trusted({"user": "eve", "author_association": "MEMBER"}, "bob", {"ana", "lead"}))
        self.assertTrue(trusted({"user": "Ana"}, "bob", {"ana"}))     # logins ignore case
        self.assertFalse(trusted({"user": "ANA"}, "ana", {"ana"}))


def run_check(comments, accounts=frozenset({"bob"}), files="pages.py\n", edited=frozenset(), bot=""):
    """check_ai_review.main on PR 31 by ana, with gh answering from memory (bodies unescaped, as jq prints them)."""
    comments = [dict(c, id=c.get("id", f"N{i}")) for i, c in enumerate(comments)]
    def gh(*args):
        if args[1].endswith("/pulls/31"):
            return f"{SHA}\tana\n"
        if args[1] == "graphql":  # editor of a comment: "ana" edited the ones listed in `edited`
            node = next(a for a in args if a.startswith("id="))[3:]
            return "ana\tbob\n" if node in edited else "\tbob\n"
        if "/pulls/31/files" in args[2]:
            return files
        return "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in comments)
    with mock.patch.object(check_ai_review, "gh", gh), mock.patch.object(check_ai_review, "team_accounts", lambda: set(accounts)), \
            mock.patch.dict(os.environ, {"AI_REVIEW_BOT": bot}):
        return check_ai_review.main(["31"])


class Check(unittest.TestCase):
    OLD = GOOD.replace(SHA[:7], "abc1234")

    def test_latest_summary_decides(self):
        self.assertEqual(run_check([{"user": "bob", "body": self.OLD}, {"user": "bob", "body": GOOD}]), 0)
        self.assertEqual(run_check([{"user": "bob", "body": GOOD}, {"user": "bob", "body": self.OLD}]), 1)

    def test_only_team_members_other_than_the_author_count(self):
        self.assertEqual(run_check([{"user": "ana", "body": GOOD}]), 1)
        self.assertEqual(run_check([{"user": "eve", "body": GOOD}]), 1)

    def test_summary_edited_by_someone_else_is_ignored(self):
        self.assertEqual(run_check([{"user": "bob", "body": GOOD, "id": "X"}], edited={"X"}), 1)
        self.assertEqual(run_check([{"user": "bob", "body": GOOD, "id": "Y"}, {"user": "bob", "body": GOOD, "id": "X"}], edited={"X"}), 0)

    def test_ci_review_bot_counts_only_when_named(self):
        self.assertEqual(run_check([{"user": "github-actions[bot]", "body": GOOD}]), 1)
        self.assertEqual(run_check([{"user": "github-actions[bot]", "body": GOOD}], bot="github-actions[bot]"), 0)
        self.assertEqual(run_check([{"user": "github-actions[bot]", "body": GOOD}], accounts=set(), bot="github-actions[bot]"), 0)

    def test_harness_only_pr_needs_no_ai_review(self):
        self.assertEqual(run_check([], files="AGENTS.md\nscripts/check_ai_review.py\n.github/workflows/check.yml\n"), 0)
        self.assertEqual(run_check([], files="scripts/check_pr.py\ntests/test_check_pr.py\n.gitleaks.toml\n"), 0)
        self.assertEqual(run_check([], files="AGENTS.md\npages.py\n"), 1)   # a feature file is in it: review needed
        self.assertEqual(run_check([], files="src/README.md\n"), 1)           # only the root README counts as harness

    def test_line_separator_in_another_comment_does_not_break_the_check(self):
        self.assertEqual(run_check([{"user": "eve", "body": "붙여 넣은\u2028글\x85끝"}, {"user": "bob", "body": GOOD}]), 0)

    def test_no_accounts_lookup_error_or_unexpected_error_is_could_not_check(self):
        self.assertEqual(run_check([{"user": "bob", "body": GOOD}], accounts=set()), 2)
        def broken(*args):
            raise subprocess.CalledProcessError(1, "gh", stderr="HTTP 502")
        with mock.patch.object(check_ai_review, "gh", broken):
            self.assertEqual(check_ai_review.main(["31"]), 2)
        def bad_map():
            raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
        self.assertEqual(self._unexpected(bad_map), 2)  # e.g. components.yaml is not UTF-8

    def _unexpected(self, bad_map):
        def gh(*args):
            if args[1].endswith("/pulls/31"):
                return f"{SHA}\tana\n"
            return "pages.py\n" if "/files" in args[2] else ""
        with mock.patch.object(check_ai_review, "gh", gh), mock.patch.object(check_ai_review, "team_accounts", bad_map):
            return check_ai_review.main(["31"])


class Post(unittest.TestCase):
    def post(self, summary, commit=SHA, findings="[]", me="bob", review_ok=True, summary_ok=True, ci=False):
        calls, self.payloads = [], []
        def gh(args, payload=None):
            calls.append(args)
            self.payloads.append(payload)
            if args[:2] == ["api", "user"]:
                return True, me
            if args[1].endswith("/pulls/31"):
                return True, f"{SHA}\tana"
            if args[-3].endswith("/reviews"):
                return review_ok, "HTTP 422: line not in diff" if not review_ok else "{}"
            return summary_ok, "{}" if summary_ok else "HTTP 502"
        self.dir = tempfile.mkdtemp()
        open(f"{self.dir}/s.md", "w", encoding="utf-8").write(summary)
        open(f"{self.dir}/f.json", "w", encoding="utf-8").write(findings)
        with mock.patch.object(post_review, "gh", gh), mock.patch.object(post_review, "team_accounts", lambda: {"bob"}), \
                mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true" if ci else ""}):  # same result on a PC and inside GitHub Actions
            post_review.review("repos/o/r", "31", ["--commit", commit, "--summary", f"{self.dir}/s.md", "--findings", f"{self.dir}/f.json"])
        return calls

    FINDING = '[{"path": "pages.py", "line": 3, "severity": "Important", "title": "번호가 1 밀림"}]'

    def test_posts_a_summary_the_check_accepts(self):
        calls = self.post(GOOD)
        self.assertEqual(calls[-1][-3], "repos/o/r/issues/31/comments")  # read head, check account, post summary
        self.assertEqual(len(calls), 3)

    def test_refuses_what_the_check_would_reject_before_posting(self):
        for summary, commit in ((Check.OLD, SHA), (GOOD.replace("| 같음 |", "| 미확인 |"), SHA), (GOOD, "")):
            with self.subTest(commit=commit), self.assertRaises(SystemExit):
                self.post(summary, commit)

    def test_refuses_an_account_the_check_would_not_count(self):
        for me in ("ana", "eve"):  # the PR author, someone outside components.yaml
            with self.subTest(me=me), self.assertRaises(SystemExit):
                self.post(GOOD, me=me)

    def test_ci_posting_skips_the_account_check(self):
        calls = self.post(GOOD, me="ana", ci=True)
        self.assertNotIn(["api", "user", "--jq", ".login"], calls)

    def test_partial_review_is_still_posted(self):
        self.assertEqual(len(self.post(GOOD.replace("리뷰 상태: 완료", "리뷰 상태: 부분 완료(시간 초과)"))), 3)

    def test_findings_move_into_the_summary_when_lines_are_refused(self):
        self.post(GOOD, findings=self.FINDING, review_ok=False)
        self.assertIn("줄 코멘트로 달지 못해 여기에 옮긴 지적", self.payloads[-1]["body"])
        self.assertIn("번호가 1 밀림", self.payloads[-1]["body"])

    def test_moved_findings_are_saved_when_the_summary_also_fails(self):
        with self.assertRaises(SystemExit):
            self.post(GOOD, findings=self.FINDING, review_ok=False, summary_ok=False)
        self.assertIn("번호가 1 밀림", open(f"{self.dir}/s.md.merged.md", encoding="utf-8").read())

    def test_only_failed_replies_are_kept_for_the_rerun(self):
        replies = [{"comment_id": 1, "result": "수정 완료", "what": "a"}, {"comment_id": 2, "result": "질문", "what": "b"}]
        d = tempfile.mkdtemp()
        json.dump(replies, open(f"{d}/r.json", "w", encoding="utf-8"), ensure_ascii=False)
        def gh(args, payload=None):
            return ("/comments/2/" not in args[-3]), "HTTP 502"
        with mock.patch.object(post_review, "gh", gh), self.assertRaises(SystemExit):
            post_review.reply("repos/o/r", "31", ["--replies", f"{d}/r.json"])
        self.assertEqual([r["comment_id"] for r in json.load(open(f"{d}/r.json.failed.json", encoding="utf-8"))], [2])


class Templates(unittest.TestCase):
    def test_finding_always_has_every_field_in_order(self):
        body = finding_body({"path": "pages.py", "line": 12, "severity": "Important", "title": "목차가 깨짐", "problem": "이름 변경", "repro": "toc_title → 오류"})
        self.assertEqual(body.splitlines(), ["**[AI 리뷰] 🔴 병합 전에 고쳐야 할 버그: 목차가 깨짐**", f"- **할 일**: {TODO}",
                                             "- **위치**: `pages.py:12`", "- **문제**: 이름 변경", "- **근거**: 없음", "- **영향**: 없음",
                                             "- **재현**: toc_title → 오류", "- **제안**: 없음", "- **공식 등급**: Important"])

    def test_reply_template_and_allowed_results(self):
        self.assertEqual(reply_body({"result": "수정 완료", "what": "별칭 추가", "where": "pages.py:13 (abc1234)", "check": "test_toc 통과"}),
                         "**[작성자 답변] ✅ 수정 완료**\n- **처리 내용**: 별칭 추가\n- **바뀐 곳**: pages.py:13 (abc1234)\n- **확인**: test_toc 통과"
                         "\n- **다음**: 승인자가 실제로 고쳐졌는지 확인")
        with self.assertRaises(ValueError):
            reply_body({"result": "승인"})
        with self.assertRaises(ValueError):
            finding_body({"severity": "높음", "title": "x"})


class Carry(unittest.TestCase):
    def repo(self):
        """A throwaway repository: (directory, git, commit). The functions under test run git in the working directory."""
        d = tempfile.mkdtemp()
        def git(*args):
            return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=d,
                                  capture_output=True, text=True, check=True).stdout.strip()
        def commit(name, text):
            os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
            open(os.path.join(d, name), "w", encoding="utf-8").write(text)
            git("add", name)
            git("commit", "-qm", name)
            return git("rev-parse", "HEAD")
        git("init", "-q", "-b", "main")
        commit("a.txt", "1\n")
        return d, git, commit

    def merge_main(self, git):
        git("checkout", "-q", "pr")
        git("merge", "-q", "--no-edit", "main")
        return git("rev-parse", "HEAD")

    def in_repo(self, d, run):
        cwd = os.getcwd()
        os.chdir(d)
        try:
            return run()
        finally:
            os.chdir(cwd)

    def test_same_change_only_when_main_was_merged_in(self):
        d, git, commit = self.repo()
        git("checkout", "-qb", "pr")
        old = commit("b.txt", "pr\n")
        git("checkout", "-q", "main")
        commit("c.txt", "main\n")
        merged = self.merge_main(git)
        changed = commit("b.txt", "pr 2\n")
        # only main came in / the PR itself changed / a commit that is gone: review again
        self.assertEqual(self.in_repo(d, lambda: (same_change(old, merged, "main"), same_change(old, changed, "main"),
                                                  same_change("0" * 40, merged, "main"))), (True, False, False))

    def test_main_changes_the_pr_may_depend_on_need_a_new_review(self):
        d, git, commit = self.repo()
        feature_map = 'components:\n  pages:\n    paths: ["pages.py"]\n    consumers: {page_count: [viewer]}\n  viewer:\n    paths: ["viewer.py"]\n'
        git("checkout", "-qb", "pr")
        old = commit("viewer.py", "v\n")
        git("checkout", "-q", "main")
        commit("GUIDE.md", "doc\n")
        docs_only = self.merge_main(git)
        git("checkout", "-q", "main")
        for name in ("pages.py", "contracts/p.json", "util.py"):  # a feature viewer takes values from, a shared spec, unowned code
            commit(name, "x\n")
        related = self.merge_main(git)
        self.assertEqual(self.in_repo(d, lambda: risky_main_changes(old, docs_only, "main", feature_map)), [])
        self.assertEqual(sorted(self.in_repo(d, lambda: risky_main_changes(old, related, "main", feature_map))),
                         ["contracts/p.json", "pages.py", "util.py"])

    def test_carry_starts_from_the_newest_summary_still_in_the_pr_history(self):
        d, git, commit = self.repo()
        git("checkout", "-qb", "pr")
        kept = commit("b.txt", "pr\n")
        dropped = commit("b.txt", "dropped by a force push\n")
        git("reset", "-q", "--hard", kept)
        head = commit("c.txt", "after\n")
        summaries = [{"body": f"| 리뷰한 커밋 | {kept} |"}, {"body": f"| 리뷰한 커밋 | {dropped} |"}]
        self.assertEqual(self.in_repo(d, lambda: last_reviewed(summaries, head)), (summaries[0]["body"], kept))
        self.assertIsNone(self.in_repo(d, lambda: last_reviewed(summaries[1:], head)))

    def test_carried_summary_passes_the_check_for_the_new_commit_and_keeps_findings(self):
        new, newer = "e" * 40, "f" * 40
        body = GOOD.replace(f"| 리뷰한 커밋 | {SHA[:7]} |", f"| 리뷰한 커밋 | {SHA} |\n| 내장 /code-review | 완료 |") \
            + "1. `pages.py:3` 🔴 번호가 1 밀림\n\n필수 검사(리뷰 시점): viewer ❌ 실패\n\n- main과 병합 충돌: 없음\n"
        once = carry_summary(body, SHA, new, ["viewer"], "MERGEABLE")
        twice = carry_summary(once, new, newer, ["viewer"], "MERGEABLE")
        self.assertEqual((problems(once, new), problems(twice, newer)), ([], []))
        self.assertIn(f"AI가 실제로 본 커밋 {SHA}", twice)  # still the commit the AI actually read
        self.assertEqual((twice.count("| 이어 씀 |"), twice.count("\n이어 씀: ")), (1, 1))
        self.assertIn("1. `pages.py:3` 🔴 번호가 1 밀림", twice)
        self.assertIn("필수 검사(이어 쓴 시점): viewer ✅ 통과", twice)

    def test_carry_rewrites_the_result_first_layout_too(self):
        new = "e" * 40
        body = GOOD.replace(f"| 리뷰한 커밋 | {SHA[:7]} |", f"| 리뷰한 커밋 | {SHA} |") + (
            "- **필수 검사(리뷰 시점): 1개 실패**\n  - viewer ❌ 실패\n- **main과 병합 충돌: 없음**\n  - mergeable=MERGEABLE\n\n다음 줄\n")
        once = carry_summary(body, SHA, new, ["viewer"], "MERGEABLE")
        self.assertEqual(problems(once, new), [])
        self.assertIn("- **필수 검사(이어 쓴 시점): 모두 통과**\n  - viewer ✅ 통과\n  - ai-review는 이 요약이 올라가면 확인됨\n", once)
        self.assertIn(f"- **main과 병합 충돌: 없음**\n  - mergeable=MERGEABLE\n  - 최신 main을 반영한 커밋 {new[:7]}에 이어 씀", once)
        self.assertNotIn("viewer ❌ 실패", once)
        self.assertIn("\n\n다음 줄\n", once)  # lines after the block stay

    def test_result_first_steps_table_passes_and_a_moved_commit_fails(self):
        self.assertNotEqual(NEW_GOOD, GOOD)
        self.assertEqual(problems(NEW_GOOD, SHA), [])
        self.assertEqual(problems(post_review.glue_results(NEW_GOOD), SHA), [])
        self.assertTrue(any("게시 직전 PR 커밋" in p for p in problems(NEW_GOOD.replace("| ✅ 같음 |", "| ❌ 다름 |"), SHA)))

    def test_carry_keeps_the_result_first_steps_table(self):
        new, newer = "e" * 40, "f" * 40
        body = post_review.glue_results(NEW_GOOD.replace(f"리뷰한 커밋 {SHA[:7]}", f"리뷰한 커밋 {SHA}"))
        once = carry_summary(body, SHA, new, ["viewer"], "MERGEABLE")
        twice = carry_summary(once, new, newer, ["viewer"], "MERGEABLE")
        self.assertEqual((problems(once, new), problems(twice, newer)), ([], []))
        self.assertIn(f"| 결과 | 절차 |\n|---|---|\n| ✅ 확인 | **이어 쓴 요약**<br>AI가 실제로 본 커밋 {SHA}.", twice)
        self.assertEqual(twice.count("**이어 쓴 요약**"), 1)
        self.assertIn(f"**AI 리뷰 실행**<br>커밋 {SHA[:7]}에서 돌린 결과(이번엔 다시 돌리지 않음). 내장", twice)
        self.assertIn(f"리뷰한 커밋 {newer} 그대로", twice)
        self.assertIn(f"커밋 {new}과", carry_summary(f"{GOOD}커밋 {SHA}과\n", SHA, new, ["v"], "M"))  # a Korean particle right after the hash

    def test_result_column_is_glued_once_and_still_passes_the_check(self):
        body = GOOD + "| 코드 확인 | 명세 항목 |\n|---|---|\n| ✅ 충족 | **제목**<br>내용 |\n| ❓ 확인 필요 | **제목 2**<br>이유: 실제 화면을 봐야 앎 |\n"
        once = post_review.glue_results(body)
        self.assertEqual(post_review.glue_results(once), once)
        self.assertIn("| 코\u2060드\u00a0확\u2060인 |", once)
        self.assertIn("| ✅\u00a0충\u2060족 |", once)
        self.assertIn("| ❓\u00a0확\u2060인\u00a0필\u2060요 |", once)
        self.assertIn("| 리뷰한 커밋 |", once)  # other tables are left alone
        self.assertEqual(problems(once, SHA), problems(body, SHA))

    def test_noun_headings_pass_and_question_headings_still_count(self):
        self.assertEqual((problems(TABLES, SHA), problems(GOOD, SHA)), ([], []))  # GOOD keeps the questions posted before 12/30
        self.assertIn("양식 칸 없음: **2. 충돌 여부**", problems(TABLES.replace("**2. 충돌 여부**", ""), SHA))
        moved = TABLES.replace("| ✅ 확인 | **게시 직전 PR 커밋**", "| ❌ 문제 | **게시 직전 PR 커밋**")
        self.assertTrue(any("게시 직전 PR 커밋" in p for p in problems(moved, SHA)))

    def test_every_result_mark_is_glued_once(self):
        once = post_review.glue_results(TABLES)
        self.assertEqual(post_review.glue_results(once), once)
        for cell in ("⏳ 대기", "🔴 Important", "❌ 실패", "✅ 확인"):
            self.assertIn(f"| {post_review.glue(cell)} |", once)
        self.assertEqual(problems(once, SHA), [])

    def test_carry_updates_the_checks_and_conflict_tables(self):
        new, newer = "e" * 40, "f" * 40
        body = post_review.glue_results(TABLES.replace(f"리뷰한 커밋 {SHA[:7]}", f"리뷰한 커밋 {SHA}"))
        once = carry_summary(body, SHA, new, ["secrets", "viewer"], "MERGEABLE")
        twice = carry_summary(once, new, newer, ["secrets", "viewer"], "MERGEABLE")
        self.assertEqual((problems(once, new), problems(twice, newer)), ([], []))
        self.assertIn("**필수 검사(이어 쓴 시점)**: ✅ 모두 통과\n| 결과 | 필수 검사 |\n|---|---|\n| ✅ 통과 | **viewer**<br>viewer 기능 시험 |\n"
                      "| ⏳ 대기 | **ai-review**<br>", twice)  # ai-review runs after the summary, so its row stays
        self.assertEqual(twice.count("| ✅ 통과 | **secrets** |"), 1)  # a check missing from the table is added once
        self.assertIn(f"| ✅ 없음 | **main과 병합 충돌**<br>mergeable=MERGEABLE<br>최신 main을 반영한 커밋 {newer[:7]}에 이어 씀. "
                      f"PR 자체 변경은 커밋 {SHA[:7]}와 같음 |", twice)
        self.assertIn("| ✅ 없음 | **다른 기능과의 충돌**<br>받는 쪽 없음 |", twice)
        self.assertIn("| 🔴 Important | **번호가 1 밀림**", twice)  # findings stay
        self.assertEqual(twice.count("**이어 쓴 요약**"), 1)
        self.assertIn(f"| ✅ 확인 | **AI 리뷰 실행**<br>커밋 {SHA[:7]}에서 돌린 결과(이번엔 다시 돌리지 않음). 내장", twice)


if __name__ == "__main__":
    unittest.main()
