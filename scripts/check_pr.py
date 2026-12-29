"""PR rules that need no judgment, checked in CI before the AI review. No model calls.

usage: python3 scripts/check_pr.py BASE_SHA HEAD_SHA TEMPLATE_PATH   (the PR description comes in the PR_BODY environment variable)
Exit 0 = ok (warnings are printed as GitHub annotations), 1 = a rule failed.
Principle: GitHub awesome-copilot review skill "Apply the deterministic checklists ... first" (MIT).
Reading the PR body from an environment variable follows awslabs/aidlc-workflows pull-request-lint.yml (MIT-0).
"""
import os
import re
import subprocess
import sys

REQUIRED = ("## 1.", "## 2.", "## 3.", "## 4.")  # 5 (review questions) and 6 (resubmission history) may stay empty at first
SPEC_DIR = "contracts/"  # shared specs (AGENTS.md: 공유 규격)


def norm(s):
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    return re.sub(r"\s+", " ", s).strip()


def sections(text):
    """{heading: normalized body} for every level-2 heading; tags like "[재제출 때 갱신]" are dropped from headings."""
    out, cur = {}, None
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            cur = re.sub(r"\s*\[[^\]]*\]\s*$", "", line.strip())
            out[cur] = []
        elif cur:
            out[cur].append(line)
    return {k: norm("\n".join(v)) for k, v in out.items()}


def template_problems(body, template):
    want, got = sections(template), sections(body)
    found = []
    for head, tmpl in want.items():
        if not head.startswith(REQUIRED):
            continue
        if head not in got:
            found.append(f"PR 양식 칸 없음: {head}")
        elif got[head] in ("", tmpl):
            found.append(f"PR 양식 칸을 채우지 않음: {head}")
    return found


def spec_problems(files, body):
    """AGENTS.md: an implementation PR that changes a shared spec links its merged agreement PR."""
    if not any(f.startswith(SPEC_DIR) for f in files) or re.search(r"PR 종류:\s*합의", body):
        return []
    # shortcut: any PR reference counts as the link; check the referenced PR by hand if this is gamed
    if re.search(r"#\d+|/pull/\d+", body):
        return []
    return [f"공유 규격({SPEC_DIR})이 바뀌었는데 PR 본문에 합의 PR 링크(#번호)가 없음"]


def test_warnings(diff):
    """Removed or changed test functions and asserts: a warning only, since tidying tests is sometimes right."""
    warn, path = [], None
    for line in diff.split("\n"):
        if line.startswith("--- "):
            path = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("-") and not line.startswith("---") and path and re.search(r"(^|/)(test_[^/]*\.py|tests?/)", path):
            if re.search(r"\bdef test_|\bassert", line):
                warn.append(f"{path}: 지워지거나 바뀐 시험 줄: {line[1:].strip()[:80]}")
    return warn


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def main(argv):
    base, head, template = argv
    body = os.environ.get("PR_BODY", "")
    files = [f for f in git("diff", "--name-only", "--no-renames", base, head, "--").split("\n") if f]
    found = template_problems(body, open(template, encoding="utf-8").read()) + spec_problems(files, body)
    for w in test_warnings(git("diff", "-U0", "--no-renames", base, head, "--")):
        print(f"::warning::{w}")
    for f in found:
        print("-", f)
    print("통과" if not found else f"실패 ({len(found)}건)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
