"""Post an AI review, or replies to review comments, in the team templates. No model calls.

usage:
  python3 scripts/post_review.py review <pr> --commit <sha> --summary <summary.md> --findings <findings.json> [--repo owner/name]
  python3 scripts/post_review.py reply <pr> --replies <replies.json> [--repo owner/name]
  python3 scripts/post_review.py carry <pr> [--repo owner/name]
findings.json: [{"path", "line", "side": "RIGHT"|"LEFT", "severity": "Important"|"Nit"|"Pre-existing",
                 "title", "problem", "evidence", "impact", "repro", "suggestion"}]
replies.json:  [{"comment_id", "result": "수정 완료"|"수정 안 함"|"질문", "what", "where", "check"}]
carry: when only the base branch was merged into the PR since the last summary (same patch-id of the PR's own change) and it did not
       touch what the PR depends on (contracts/, the PR's features or features it takes values from, unowned code),
       post that summary again for the new commit instead of reviewing again.
Bodies go to GitHub as JSON on stdin, never through a shell. The review is posted as COMMENT only: it never approves.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile

from check_ai_review import HARNESS, TITLE, edited_by_other, problems, team_accounts, trusted

# Markers and meanings are the official Code Review severity table (code-review-pull-requests: 🔴 Important, 🟡 Nit, 🟣 Pre-existing)
SEVERITIES = {"Important": ("🔴", "병합 전에 고쳐야 할 버그"), "Nit": ("🟡", "사소한 문제"), "Pre-existing": ("🟣", "이번 PR 전부터 있던 버그")}
# Author replies: marker, and what the approver does next (the reply's last line)
RESULTS = {"수정 완료": ("✅", "승인자가 실제로 고쳐졌는지 확인"), "수정 안 함": ("❌", "승인자가 이유가 타당한지 확인"),
           "질문": ("❓", "승인자가 답변")}
TODO = "승인자가 판정(고칠 것 / 받아들임 / 해당 없음). ‘고칠 것’이면 작성자가 AI에 수정을 지시하고 답변(✅ 수정 완료 / ❌ 수정 안 함 / ❓ 질문)"
WJ, NBSP = "\u2060", "\u00a0"  # word joiner, no-break space


def glue(text):
    """Keep text on one line: GitHub squeezes a short table column and breaks Korean words between letters."""
    return WJ.join(text).replace(f"{WJ} {WJ}", NBSP)


def glue_results(summary):
    """Result columns (cells that start with a mark, like ‘✅ 충족’ or ‘🔴 Important’) stay on one line. Applying it twice changes nothing."""
    summary = summary.replace("| 코드 확인 |", f"| {glue('코드 확인')} |").replace("| 결과 | 절차 |", f"| {glue('결과')} | 절차 |")
    return re.sub(r"^\| ([✅❌❓⏳💡🔴🟡🟣] [^|\n]{1,12}?) \|", lambda m: f"| {glue(m.group(1))} |", summary, flags=re.M)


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
    summary = glue_results(open(opt(argv, "--summary"), encoding="utf-8").read())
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


def same_change(old, new, base_ref):
    """True when the PR's own change is the same at both commits, e.g. only the base branch was merged in since the last review:
    each commit's diff from its merge base has the same patch-id."""
    def git(*args, data=None):
        return subprocess.run(["git", *args], input=data, capture_output=True, check=True).stdout
    try:
        ids = [git("patch-id", "--stable", data=git("diff", git("merge-base", base_ref, sha).decode().strip(), sha)).decode().split(" ")[0]
               for sha in (old, new)]
    except subprocess.CalledProcessError:  # a commit that is gone (force-pushed) or was not fetched: review again
        return False
    return bool(ids[0]) and ids[0] == ids[1]


def last_reviewed(summaries, head):
    """The newest summary whose reviewed commit is still in the PR's history (a force push can drop it): (body, commit) or None."""
    for c in reversed(summaries):
        m = re.search(r"리뷰한 커밋[^0-9a-f]{0,12}([0-9a-f]{7,40})", c["body"])
        if m and subprocess.run(["git", "merge-base", "--is-ancestor", m.group(1), head], capture_output=True).returncode == 0:
            return c["body"], m.group(1)
    return None


def features(feature_map):
    """{feature: (path patterns, features that take its values)} from components.yaml, read line by line like check_submission."""
    found, name = {}, None
    for line in feature_map.splitlines():
        if re.match(r"[A-Za-z0-9_-]+:", line):  # a top-level key ends the feature list
            name = None
        elif m := re.match(r"  ([A-Za-z0-9_-]+):\s*$", line):
            name = m.group(1)
            found[name] = ([], set())
        elif name and (m := re.match(r"\s+paths:\s*\[(.*)\]", line)):
            found[name][0].extend(re.findall(r"""["']([^"']+)["']""", m.group(1)))
        elif name and (m := re.match(r"\s+consumers:\s*\{(.*)\}", line)):
            found[name][1].update(t.strip() for group in re.findall(r"\[([^\]]*)\]", m.group(1)) for t in group.split(",") if t.strip())
    return found


def risky_main_changes(old, new, base_ref, feature_map):
    """Files the base branch changed since the review that the PR may depend on: shared specs (contracts/), the PR's own features,
    features it takes values from (components.yaml consumers), or code no feature owns. Harness files and docs do not count."""
    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.splitlines()
    since = [git("merge-base", base_ref, c)[0] for c in (old, new)]
    feats = features(feature_map)
    def owners(path):
        return {n for n, (patterns, _) in feats.items() if any(fnmatch.fnmatch(path, p) for p in patterns)}
    own = set().union(*(owners(f) for f in git("diff", "--name-only", since[1], new)))
    near = own | {n for n, (_, takers) in feats.items() if takers & own}
    return [f for f in git("diff", "--name-only", since[0], since[1])
            if f.startswith("contracts/") or owners(f) & near or not (owners(f) or f.startswith(HARNESS) or f.endswith(".md"))]


def carry_summary(body, old, new, names, mergeable):
    """The last summary moved to a new commit whose PR change is the same as at the reviewed commit. Findings stay as they were.
    names: the required checks, all passed at the new commit (carry's precondition)."""
    body = body.replace(WJ, "").replace(NBSP, " ")  # read it plain; review() glues the result cells again when posting
    checks = " · ".join(f"{n} ✅ 통과" for n in names)
    carried = r"^\| (?:✅ )?(?:이어 씀|확인) \| (?:\*\*이어 쓴 요약\*\*<br>)?AI가 실제로 본 커밋 "  # ‘✅ 이어 씀’ until 12/30 PM
    seen = re.search(carried + r"([0-9a-f]{7,40})", body, re.M)
    first = seen.group(1) if seen else old
    why = f"AI가 실제로 본 커밋 {first}. 그 뒤 main만 반영돼 PR 자체 변경이 같아 다시 리뷰하지 않음"
    note = f"이어 씀: 아래 지적은 커밋 {first[:7]}의 AI 리뷰 결과 그대로(그 뒤 main만 반영돼 PR 자체 변경 같음)"
    # reviewed commit, checks commit, spec link, scope. Not \b: a Korean particle right after the hash (‘…과’) is a word letter too
    text = re.sub(rf"(?<![0-9a-f]){old}[0-9a-f]*(?![0-9a-f])", lambda m: new, body)
    text = re.sub(rf"^(?:{carried[1:]}|이어 씀: ).*\n", "", text, flags=re.M)  # a summary carried before
    if "| 결과 | 절차 |\n|---|---|\n" in text:  # the result-first steps table (12/30)
        text = text.replace("| 결과 | 절차 |\n|---|---|\n", f"| 결과 | 절차 |\n|---|---|\n| ✅ 확인 | **이어 쓴 요약**<br>{why} |\n", 1)
        text = re.sub(r"^(\| ✅ (?:확인|완료) \| \*\*AI 리뷰 실행\*\*<br>)(?:커밋 [0-9a-f]{7}에서 돌린 결과\(이번엔 다시 돌리지 않음\)\. )?",
                      lambda m: f"{m.group(1)}커밋 {first[:7]}에서 돌린 결과(이번엔 다시 돌리지 않음). ", text, flags=re.M)
    else:
        text = re.sub(r"^(\| 리뷰한 커밋 \|.*)$", lambda m: f"{m.group(1)}\n| 이어 씀 | {why} |", text, count=1, flags=re.M)
    text = re.sub(r"^\| 내장 /code-review \|.*$", lambda m: f"| 내장 /code-review | 완료(커밋 {first[:7]}에서, 이번엔 다시 돌리지 않음) |",
                  text, flags=re.M)
    text = re.sub(r"^필수 검사\((?:리뷰|이어 쓴) 시점\):.*$",
                  lambda m: f"필수 검사(이어 쓴 시점): {checks} (ai-review는 이 요약이 올라가면 확인됨)", text, flags=re.M)
    text = re.sub(r"^- main과 병합 충돌:.*$", lambda m: f"- main과 병합 충돌: 없음 (mergeable={mergeable}). 최신 main을 반영한 커밋 "
                  f"{new[:7]}에 이어 씀. PR 자체 변경은 커밋 {first[:7]}와 같음", text, flags=re.M)
    # the layout with the result in bold and the reasons on the lines below (12/30)
    text = re.sub(r"^- \*\*필수 검사\((?:리뷰|이어 쓴) 시점\):.*\*\*.*(?:\n  - .*)*$", lambda m: "- **필수 검사(이어 쓴 시점): 모두 통과**\n"
                  f"  - {checks}\n  - ai-review는 이 요약이 올라가면 확인됨", text, flags=re.M)
    text = re.sub(r"^- \*\*main과 병합 충돌:.*\*\*.*(?:\n  - .*)*$", lambda m: f"- **main과 병합 충돌: 없음**\n  - mergeable={mergeable}\n"
                  f"  - 최신 main을 반영한 커밋 {new[:7]}에 이어 씀. PR 자체 변경은 커밋 {first[:7]}와 같음", text, flags=re.M)
    # every result in a table (12/30 PM): each listed check passed except ai-review, which runs after this summary; missing checks are added
    def checks_table(m):
        rows = re.sub(r"^\| [^|\n]* \| (\*\*(?!ai-review)[^*\n]+\*\*)", r"| ✅ 통과 | \1", m.group(2), flags=re.M)
        listed = set(re.findall(r"^\| [^|\n]* \| \*\*([^*\n]+)\*\*", rows, re.M))
        return m.group(1) + rows + "".join(f"| ✅ 통과 | **{n}** |\n" for n in names if n not in listed)
    text = re.sub(r"^(\| 결과 \| 필수 검사 \|\n\|---\|---\|\n)((?:\|.*\n)*)", checks_table, text, count=1, flags=re.M)
    text = re.sub(r"^\*\*필수 검사\((?:리뷰|이어 쓴) 시점\)\*\*:.*$", "**필수 검사(이어 쓴 시점)**: ✅ 모두 통과", text, flags=re.M)
    text = re.sub(r"^\| [^|\n]* \| \*\*main과 병합 충돌\*\*.*$", lambda m: f"| ✅ 없음 | **main과 병합 충돌**<br>mergeable={mergeable}<br>"
                  f"최신 main을 반영한 커밋 {new[:7]}에 이어 씀. PR 자체 변경은 커밋 {first[:7]}와 같음 |", text, flags=re.M)
    return re.sub(r"^(\*\*4\. AI 지적\*\*.*)$", lambda m: f"{m.group(1)}\n{note}", text, count=1, flags=re.M)


def carry(base, pr, argv):
    """Re-review after only the base branch was merged in: post the newest summary again for the new commit instead of reviewing again."""
    ok, info = gh(["api", f"{base}/pulls/{pr}", "--jq", "[.head.sha, .user.login, .base.ref, (.mergeable | tostring)] | @tsv"])
    if not ok:
        sys.exit("이어 쓰지 않음: PR을 읽지 못함 " + info[-200:])
    head, author, branch, mergeable = info.split("\t")
    ok, out = gh(["api", "--paginate", f"{base}/issues/{pr}/comments?per_page=100", "--jq", ".[] | {body, user: .user.login, id: .node_id} | @json"])
    accounts = team_accounts()
    # summaries the ai-review check would count (the team's, not edited by someone else); the newest one still in the PR history is carried
    summaries = [c for c in (json.loads(s) for s in out.split("\n") if s)
                 if c["body"].lstrip().startswith(TITLE) and trusted(c, author, accounts)] if ok else []
    try:
        summaries = [c for c in summaries if not edited_by_other(c["id"])]
    except subprocess.CalledProcessError:
        sys.exit("이어 쓰지 않음: GitHub 조회 오류")
    if subprocess.run(["git", "fetch", "-q", "origin", branch, f"pull/{pr}/head"], capture_output=True).returncode != 0:
        sys.exit("평소대로 리뷰: 커밋을 가져오지 못함")
    found = last_reviewed(summaries, head)
    if not found:
        sys.exit("평소대로 리뷰: 지금 PR 기록에 있는 커밋의 AI 리뷰 요약이 없음")
    last, old = found
    if head.startswith(old):
        sys.exit("이어 쓰지 않음: 최신 커밋의 요약이 이미 있음")
    if mergeable != "true":
        sys.exit(f"평소대로 리뷰: main과 병합할 수 있는지 확인되지 않음(mergeable={mergeable})")
    if not same_change(old, head, f"origin/{branch}"):
        sys.exit("평소대로 리뷰: PR 자체 변경이 지난 리뷰 때와 다르거나 비교하지 못함")
    try:
        feature_map = open("components.yaml", encoding="utf-8").read()
    except OSError:
        feature_map = ""  # no feature map: every code change counts as one the PR may depend on
    try:
        risky = risky_main_changes(old, head, f"origin/{branch}", feature_map)
    except subprocess.CalledProcessError:
        risky = ["(비교하지 못함)"]
    if risky:
        sys.exit("평소대로 리뷰: 지난 리뷰 뒤 main이 이 PR과 관련된 곳을 바꿈 " + ", ".join(risky[:5]))
    ok, out = gh(["api", f"{base}/commits/{head}/check-runs?per_page=100", "--jq",
                  '.check_runs[] | [.id, .name, .status, (.conclusion // "")] | @tsv'])
    latest = {}  # a check that ran again counts by its last run
    for run in filter(None, out.split("\n") if ok else []):
        rid, name, status, conclusion = run.split("\t")
        if int(rid) > latest.get(name, (0,))[0]:
            latest[name] = (int(rid), status, conclusion)
    if not latest or any(s != "completed" or c != "success" for _, s, c in latest.values()):
        sys.exit("이어 쓰지 않음: 새 커밋의 자동 검사가 끝나지 않았거나 실패함. 끝난 뒤 다시 실행")
    body = carry_summary(last, old, head, sorted(latest), "MERGEABLE")
    with tempfile.TemporaryDirectory() as d:  # posted through review(): same commit, account and template checks
        open(f"{d}/s.md", "w", encoding="utf-8").write(body)
        open(f"{d}/f.json", "w", encoding="utf-8").write("[]")
        review(base, pr, ["--commit", head, "--summary", f"{d}/s.md", "--findings", f"{d}/f.json"])


def main(argv):
    action, pr = argv[0], argv[1]
    base = f"repos/{opt(argv, '--repo')}" if "--repo" in argv else "repos/{owner}/{repo}"
    {"review": review, "reply": reply, "carry": carry}[action](base, pr, argv)


if __name__ == "__main__":
    main(sys.argv[1:])
