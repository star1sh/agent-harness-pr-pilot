"""Check that a PR has an AI review summary for its latest commit, written in the review-pr template. No model calls.

usage: python3 scripts/check_ai_review.py <pr-number> [--repo owner/name]
Reads the PR and its comments with gh (GH_TOKEN in CI). Exit 0 = ok, 1 = problems (printed), 2 = could not check.
It checks that the review happened on the latest commit and kept the template, not whether its findings are right.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TITLE = "### [AI 리뷰] 결과"
# headings were questions before 12/30 (‘1. 명세대로 됐나’): summaries already posted with them still count
SECTIONS = [("리뷰 상태:",), ("**절차 확인**",), ("**1. 명세 충족 여부**", "**1. 명세대로 됐나**"), ("**2. 충돌 여부**", "**2. 충돌이 없나**"),
            ("**3. 코드 최적성**", "**3. 코드가 최적인가**"), ("**4. AI 지적**",)]


# Harness files are changed by the settings admin and checked by local tests and CODEOWNERS, not by the AI review (user decision 12/29).
HARNESS = ("AGENTS.md", "CLAUDE.md", "REVIEW.md", "README.md", "components.yaml", ".github/", ".claude/", ".agents/", "hooks/",
           "scripts/check_submission.py", "scripts/post_review.py", "scripts/check_ai_review.py", "scripts/check_pr.py", ".gitleaks.toml",
           "tests/test_check_ai_review.py", "tests/test_check_submission.py", "tests/test_check_pr.py", "tests/smoke.py",
           "test_check_ai_review.py", "test_check_submission.py", "test_check_pr.py")


def harness_only(files):
    return bool(files) and all(f.startswith(HARNESS) for f in files)


def structure(body):
    """Template parts the summary must have, whatever the review found."""
    found = [f"양식 칸 없음: {s[0]}" for s in SECTIONS if not any(a in body for a in s)]
    if not re.search(r"리뷰한 커밋[^0-9a-f]{0,12}[0-9a-f]{7,40}", body):
        found.append("리뷰한 커밋이 적혀 있지 않음")
    return found


def problems(body, head_sha):
    body = body.replace("\u2060", "").replace("\u00a0", " ")  # post_review glues short table cells so GitHub keeps them on one line
    found = structure(body)
    m = re.search(r"리뷰한 커밋[^0-9a-f]{0,12}([0-9a-f]{7,40})", body)
    if m and not head_sha.startswith(m.group(1)):
        found.append(f"리뷰한 커밋 {m.group(1)[:12]}이 PR 최신 커밋 {head_sha[:12]}과 다름: 다시 리뷰 필요")
    if not re.search(r"^리뷰 상태:\s*완료\s*$", body, re.M):
        found.append("리뷰 상태가 ‘완료’가 아님")
    # the old layout (‘| 게시 직전 PR 커밋 | 같음 |’) or the result-first one (‘| ✅ 확인 | **게시 직전 PR 커밋**…’, ‘✅ 같음’ until 12/30 PM)
    if not re.search(r"게시 직전 PR 커밋\s*\|\s*같음\s*\||\|\s*✅ (?:확인|같음)\s*\|\s*\*\*게시 직전 PR 커밋\*\*", body):
        found.append("게시 직전 PR 커밋이 ‘같음’으로 확인되지 않음: 다시 리뷰 필요")
    return found


def team_accounts(path="components.yaml"):
    """admin and owner accounts (lower case) from the feature map on main; empty set when the team has not filled it in."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return set()
    return {a.lower() for a in re.findall(r"""^\s*(?:admin|owner):\s*["']?@([A-Za-z0-9-]+)""", text, re.M)}


def trusted(comment, pr_author, accounts):
    user = comment["user"].lower()  # GitHub logins ignore case
    bot = os.environ.get("AI_REVIEW_BOT", "").lower()  # option 2: the CI review job posts as this account (github-actions[bot])
    return user != pr_author.lower() and (user in accounts or (bot != "" and user == bot))  # the author cannot post the AI review of their own PR


def edited_by_other(node_id):
    """True when the comment was last edited by someone other than its author (write access lets people edit others' comments)."""
    q = "query($id: ID!) { node(id: $id) { ... on IssueComment { editor { login } author { login } } } }"
    out = gh("api", "graphql", "-f", f"query={q}", "-f", f"id={node_id}", "--jq", '.data.node | [(.editor.login // ""), (.author.login // "")] | @tsv')
    editor, author = (out.rstrip("\n").split("\t") + ["", ""])[:2]
    return bool(editor) and editor.lower() != author.lower()


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def main(argv):
    pr = argv[0]
    base = f"repos/{argv[argv.index('--repo') + 1]}" if "--repo" in argv else "repos/{owner}/{repo}"
    try:
        head, author = gh("api", f"{base}/pulls/{pr}", "--jq", "[.head.sha, .user.login] | @tsv").strip().split("\t")
        files = [f for f in gh("api", "--paginate", f"{base}/pulls/{pr}/files?per_page=100", "--jq", ".[].filename").split("\n") if f]
        if harness_only(files):
            print("통과: 하네스 파일만 바뀐 PR이라 AI 리뷰 대상이 아님(설정 관리자 승인으로 확인)")
            return 0
        out = gh("api", "--paginate", f"{base}/issues/{pr}/comments?per_page=100", "--jq", ".[] | {body, user: .user.login, id: .node_id} | @json")
        comments = [json.loads(s) for s in out.split("\n") if s]  # not splitlines(): U+2028 inside a body is no line break here
        accounts = team_accounts()
        if not accounts and not os.environ.get("AI_REVIEW_BOT"):
            print("검사하지 못함: components.yaml에 admin·owner 계정이 없음")
            return 2
        summaries = [c for c in comments if c["body"].lstrip().startswith(TITLE) and trusted(c, author, accounts)]
        while summaries and edited_by_other(summaries[-1]["id"]):
            print("- 다른 사람이 고친 요약은 세지 않음")
            summaries.pop()
    except (subprocess.CalledProcessError, ValueError) as e:
        print("검사하지 못함(GitHub 조회 오류):", getattr(e, "stderr", e))
        return 2
    except Exception as e:  # anything unexpected means "could not check", never "no review"
        print("검사하지 못함(예상하지 못한 오류):", repr(e))
        return 2
    found = problems(summaries[-1]["body"], head) if summaries else ["AI 리뷰 요약 코멘트가 없음(작성자가 아닌 팀원이 남긴 것만 셈)"]
    for f in found:
        print("-", f)
    print("통과" if not found else f"실패 ({len(found)}건)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
