"""Draft policy: selected paths, ancestry and push destination. Python 3.9+."""
from pathlib import PurePosixPath
import fnmatch
import os
import re
import subprocess
import sys

def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def check_paths(*refs):
    raw = git("diff", "--name-only", "-z", "--no-renames", "--diff-filter=ACMRT", *refs, "--")
    for name in raw.split(b"\0"):
        if not name:
            continue
        p = PurePosixPath(os.fsdecode(name).lower())
        blocked = (p.name == ".env" or (p.name.startswith(".env.") and p.name != ".env.example")
                   or p.suffix in {".key", ".p12", ".pfx", ".pem"}
                   or "customer-data" in p.parts)
        require(not blocked, "제출 제외 경로 발견 (값과 파일명은 출력하지 않음)")

def owned_patterns(feature_map):
    """(path pattern, owner) for every feature in components.yaml that has an owner."""
    found, owner, paths = [], "", []
    for line in feature_map.splitlines() + ["  end:"]:
        if re.match(r"  [A-Za-z0-9_-]+:\s*$", line):  # the next feature starts
            found += [(p, owner) for p in paths if owner]
            owner, paths = "", []
        elif m := re.match(r"""\s+owner:\s*["']?@([A-Za-z0-9-]+)""", line):
            owner = m.group(1).lower()
        elif m := re.match(r"\s+paths:\s*\[(.*)\]", line):
            paths = re.findall(r"""["']([^"']+)["']""", m.group(1))
    return found

def others_files(changed, feature_map, author):
    """Changed files inside a feature that someone other than the PR author owns."""
    owned = owned_patterns(feature_map)
    # shortcut: fnmatch's * also crosses "/", so "src/ocr/**" covers everything below src/ocr/; enough for components.yaml patterns
    return [f for f in changed if any(fnmatch.fnmatch(f, p) and o != author.lower() for p, o in owned)]

def check_range(base, head, author=None):
    for sha in (base, head):
        require(len(sha) in (40, 64) and all(c in "0123456789abcdef" for c in sha), "전체 커밋 ID 필요")
    git("merge-base", "--is-ancestor", base, head)
    check_paths(base, head)
    git("diff", "--check", base, head, "--")
    if author:  # CI only: the feature map comes from the base commit, so a PR cannot claim paths for itself
        try:
            feature_map = git("show", f"{base}:components.yaml").decode()
        except subprocess.CalledProcessError:
            feature_map = ""
        changed = [os.fsdecode(n) for n in git("diff", "--name-only", "-z", "--no-renames", base, head, "--").split(b"\0") if n]
        bad = others_files(changed, feature_map, author)
        require(not bad, f"다른 담당자 기능의 파일 변경 {len(bad)}개: {', '.join(bad[:5])} (그 담당자에게 요청)")

def run(argv):
    if argv == ["staged"]:
        check_paths("--cached")
        git("diff", "--cached", "--check", "--")
    elif argv[:1] == ["range"] and (len(argv) == 3 or (len(argv) == 5 and argv[3] == "--author")):
        check_range(argv[1], argv[2], argv[4] if len(argv) == 5 else None)
    elif len(argv) == 3 and argv[0] == "push":
        require(argv[1] == "origin", "제출 원격은 origin만 허용")
        require(git("remote", "get-url", "origin").decode().strip() == argv[2], "조회와 제출 URL 불일치")
        for line in sys.stdin:
            _, head, target, old = line.split()
            require(target.startswith("refs/heads/submit/"), "submit/ 브랜치만 허용")
            require(head.strip("0"), "원격 삭제는 별도 관리 절차 사용")
            if old.strip("0"):
                git("merge-base", "--is-ancestor", old, head)
            base = git("ls-remote", "--exit-code", "--refs", "origin", "refs/heads/main").split()[0].decode()
            check_range(base, head)
    else:
        raise ValueError("staged | range BASE_SHA HEAD_SHA [--author LOGIN] | push REMOTE URL")

if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except subprocess.CalledProcessError:
        sys.exit("검사 실패: 원격 접근, 커밋 포함 관계, diff --check 결과 확인")
    except (ValueError, OSError, IndexError) as exc:
        sys.exit("제출 보류: " + str(exc))
