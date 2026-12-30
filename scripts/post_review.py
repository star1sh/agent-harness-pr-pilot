"""Post an AI review, or replies to review comments, in the team templates. No model calls.

usage:
  python3 scripts/post_review.py review <pr> --commit <sha> --summary <summary.md> --findings <findings.json> [--repo owner/name]
  python3 scripts/post_review.py reply <pr> --replies <replies.json> [--repo owner/name]
findings.json: [{"path", "line", "side": "RIGHT"|"LEFT", "severity": "Important"|"Nit"|"Pre-existing",
                 "title", "problem", "evidence", "impact", "repro", "suggestion"}]
replies.json:  [{"comment_id", "result": "수정 완료"|"수정 안 함"|"질문", "what", "where", "check"}]
Bodies go to GitHub as JSON on stdin, never through a shell. The review is posted as COMMENT only: it never approves.
"""
import json
import os
import re
import subprocess
import sys

from check_ai_review import TITLE, problems, team_accounts, trusted

# Markers and meanings are the official Code Review severity table (code-review-pull-requests: 🔴 Important, 🟡 Nit, 🟣 Pre-existing)
SEVERITIES = {"Important": ("🔴", "병합 전에 고쳐야 할 버그"), "Nit": ("🟡", "사소한 문제"), "Pre-existing": ("🟣", "이번 PR 전부터 있던 버그")}
# Author replies: marker, and what the approver does next (the reply's last line)
RESULTS = {"수정 완료": ("✅", "승인자가 실제로 고쳐졌는지 확인"), "수정 안 함": ("❌", "승인자가 이유가 타당한지 확인"),
           "질문": ("❓", "승인자가 답변")}
TODO = "승인자가 판정(고칠 것 / 받아들임 / 해당 없음). ‘고칠 것’이면 작성자가 AI에 수정을 지시하고 답변(✅ 수정 완료 / ❌ 수정 안 함 / ❓ 질문)"
FINDING_FIELDS = (("problem", "문제"), ("evidence", "근거"), ("impact", "영향"), ("repro", "재현"), ("suggestion", "제안"))
REPLY_FIELDS = (("what", "처리 내용"), ("where", "바뀐 곳"), ("check", "확인"))


def finding_body(f):
    """Meaning and what to do first, then one line per field, so the comment reads at a glance."""
    if f.get("severity") not in SEVERITIES:
        raise ValueError(f"등급은 {tuple(SEVERITIES)} 중 하나: {f.get('severity')}")
    mark, meaning = SEVERITIES[f["severity"]]
    lines = [f"**[AI 리뷰] {mark} {meaning}: {str(f.get('title', '')).strip()}**", f"- **할 일**: {TODO}"]
    if f.get("path"):
        lines.append(f"- **위치**: `{f['path']}:{f.get('line', '')}`")
    lines += [f"- **{label}**: {str(f.get(key, '')).strip() or '없음'}" for key, label in FINDING_FIELDS]
    lines.append(f"- **공식 등급**: {f['severity']}")
    return "\n".join(lines)


def reply_body(r):
    if r.get("result") not in RESULTS:
        raise ValueError(f"답변 결과는 {tuple(RESULTS)} 중 하나: {r.get('result')}")
    mark, after = RESULTS[r["result"]]
    lines = [f"**[작성자 답변] {mark} {r['result']}**"]
    lines += [f"- **{label}**: {str(r.get(key, '')).strip() or '없음'}" for key, label in REPLY_FIELDS]
    lines.append(f"- **다음**: {after}")
    return "\n".join(lines)


def gh(args, payload=None):
    p = subprocess.run(["gh", *args], input=None if payload is None else json.dumps(payload),
                       capture_output=True, text=True)
    return p.returncode == 0, (p.stdout or p.stderr).strip()


def opt(argv, name):
    return argv[argv.index(name) + 1]


def review(base, pr, argv):
    commit = opt(argv, "--commit")
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        sys.exit(f"게시하지 않음: --commit은 커밋 SHA(7~40자)여야 함: {commit!r}")
    summary = open(opt(argv, "--summary"), encoding="utf-8").read()
    findings = json.load(open(opt(argv, "--findings"), encoding="utf-8"))
    ok, info = gh(["api", f"{base}/pulls/{pr}", "--jq", "[.head.sha, .user.login] | @tsv"])
    head, _, author = info.partition("\t")
    if not ok or not head.startswith(commit):
        sys.exit(f"게시하지 않음: 리뷰한 커밋 {commit[:12]}이 PR 최신 커밋 {head[:12]}과 다름(다시 리뷰)")
    # in CI (option 2) the review job itself is the required check; on a person's PC the check must be able to count this account
    ok, me = (True, "") if os.environ.get("GITHUB_ACTIONS") == "true" else gh(["api", "user", "--jq", ".login"])
    if os.environ.get("GITHUB_ACTIONS") != "true" and (not ok or not trusted({"user": me}, author, team_accounts())):
        sys.exit(f"게시하지 않음: 이 계정({me})의 요약은 ai-review 검사가 세지 않음(PR 작성자이거나 components.yaml의 admin·owner가 아님)")
    # same checks as the ai-review check, except the status: a partial or failed review is still posted and stays red
    bad = [p for p in problems(summary, head) if not p.startswith("리뷰 상태")]
    if not summary.lstrip().startswith(TITLE) or bad:
        sys.exit("게시하지 않음: 요약이 양식과 다름 " + "; ".join(bad))
    comments = [{"path": f["path"], "line": int(f["line"]), "side": f.get("side", "RIGHT"), "body": finding_body(f)}
                for f in findings]
    note = "AI 리뷰 줄 코멘트. 요약은 이 PR의 ‘[AI 리뷰] 결과’ 코멘트."
    posted = 0
    if comments:
        ok, out = gh(["api", "-X", "POST", f"{base}/pulls/{pr}/reviews", "--input", "-"],
                     {"commit_id": head, "event": "COMMENT", "body": note, "comments": comments})
        posted = len(comments) if ok else 0
        if not ok:  # GitHub refuses the whole review when one line is outside the diff: keep every finding visible
            summary += "\n\n**줄 코멘트로 달지 못해 여기에 옮긴 지적**\n\n" + "\n\n".join(
                f"`{f['path']}:{f['line']}`\n{finding_body(f)}" for f in findings)
            print("줄 코멘트 게시 실패, 요약에 옮김:", out[-200:])
    ok, out = gh(["api", "-X", "POST", f"{base}/issues/{pr}/comments", "--input", "-"], {"body": summary})
    if not ok:
        if comments and not posted:  # the findings now live only in this summary: keep them on disk
            path = opt(argv, "--summary") + ".merged.md"
            open(path, "w", encoding="utf-8").write(summary)
            sys.exit(f"요약 게시 실패(줄 코멘트 0건, 지적은 {path}에 합쳐 저장함: 다시 실행할 때 --summary {path}, --findings에 [] 파일): " + out[-300:])
        sys.exit(f"요약 게시 실패(줄 코멘트 {posted}건은 이미 게시됨: 다시 실행할 때 --findings에 [] 파일을 주면 요약만 올림): " + out[-300:])
    print(f"게시함: 줄 코멘트 {posted}건, 요약 1건" + (f"(줄 코멘트로 못 단 {len(comments)}건은 요약에 옮김)" if comments and not posted else ""))


def reply(base, pr, argv):
    replies = json.load(open(opt(argv, "--replies"), encoding="utf-8"))
    bodies = [(r, reply_body(r)) for r in replies]  # check every reply before posting any
    failed = []
    for r, body in bodies:
        ok, out = gh(["api", "-X", "POST", f"{base}/pulls/{pr}/comments/{r['comment_id']}/replies", "--input", "-"], {"body": body})
        if not ok:
            failed.append((r, out[-150:]))
    print(f"답변 {len(bodies) - len(failed)}건 게시" + (", 실패: " + " | ".join(f"{r['comment_id']}: {why}" for r, why in failed) if failed else ""))
    if failed:
        path = opt(argv, "--replies") + ".failed.json"  # rerun with this file only, so posted replies are not repeated
        json.dump([r for r, _ in failed], open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        sys.exit(f"실패한 답변 {len(failed)}건만 {path}에 저장함. 다시 실행할 때 --replies {path}")


def main(argv):
    action, pr = argv[0], argv[1]
    base = f"repos/{opt(argv, '--repo')}" if "--repo" in argv else "repos/{owner}/{repo}"
    {"review": review, "reply": reply}[action](base, pr, argv)


if __name__ == "__main__":
    main(sys.argv[1:])
