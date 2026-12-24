"""Draft policy: selected paths, ancestry and push destination. Python 3.9+."""
from pathlib import PurePosixPath
import os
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

def check_range(base, head):
    for sha in (base, head):
        require(len(sha) in (40, 64) and all(c in "0123456789abcdef" for c in sha), "전체 커밋 ID 필요")
    git("merge-base", "--is-ancestor", base, head)
    check_paths(base, head)
    git("diff", "--check", base, head, "--")

def run(argv):
    if argv == ["staged"]:
        check_paths("--cached")
        git("diff", "--cached", "--check", "--")
    elif len(argv) == 3 and argv[0] == "range":
        check_range(argv[1], argv[2])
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
        raise ValueError("staged | range BASE_SHA HEAD_SHA | push REMOTE URL")

if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except subprocess.CalledProcessError:
        sys.exit("검사 실패: 원격 접근, 커밋 포함 관계, diff --check 결과 확인")
    except (ValueError, OSError, IndexError) as exc:
        sys.exit("제출 보류: " + str(exc))
