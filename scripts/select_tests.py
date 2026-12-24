"""Pick the tests a PR must run from components.yaml: changed features, the features that consume them, and the scenarios covering any of those.

usage: python3 select_tests.py BASE_SHA HEAD_SHA   (prints test modules; reasons go to stderr)
"""
import subprocess
import sys
from fnmatch import fnmatch

import yaml


def select(changed, conf):
    comps, scen, run_all_if = conf["components"], conf.get("scenarios", {}), conf.get("run_all_if", [])
    every = sorted({t for c in comps.values() for t in c.get("tests", [])} | set(scen))
    hit, why = set(), []
    for f in changed:
        if any(f.startswith(p) if p.endswith("/") else f == p for p in run_all_if):
            return every, [f"{f}: 전체 시험 조건"]
        owners = [n for n, c in comps.items() if any(fnmatch(f, p) for p in c.get("paths", []))]
        if not owners:
            return every, [f"{f}: 어느 기능에도 없는 경로라 전체 시험"]
        hit.update(owners)
        why.append(f"{f}: {', '.join(owners)}")
    affected = set(hit)
    for n in hit:
        for receivers in comps[n].get("consumers", {}).values():
            affected.update(receivers)
    why.append(f"바뀐 기능 {sorted(hit)} + 받는 쪽 → 영향 기능 {sorted(affected)}")
    tests = {t for n in affected for t in comps[n].get("tests", [])}
    tests |= {s for s, covered in scen.items() if affected & set(covered)}
    return sorted(tests), why


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        conf = {"components": {"a": {"paths": ["a.py"], "tests": ["test_a"], "consumers": {"x": ["b"]}},
                               "b": {"paths": ["b.py"], "tests": ["test_b"]}},
                "scenarios": {"test_ab": ["a", "b"]}, "run_all_if": ["contracts/"]}
        assert select(["a.py"], conf)[0] == ["test_a", "test_ab", "test_b"]
        assert select(["b.py"], conf)[0] == ["test_ab", "test_b"]
        assert select(["contracts/x.json"], conf)[0] == ["test_a", "test_ab", "test_b"]
        assert select(["README.md"], conf)[0] == ["test_a", "test_ab", "test_b"]
        print("self-test ok")
        sys.exit(0)
    base, head = sys.argv[1], sys.argv[2]
    changed = subprocess.check_output(["git", "diff", "--name-only", base, head], text=True).split()
    with open("components.yaml", encoding="utf-8") as fh:
        tests, why = select(changed, yaml.safe_load(fh))
    print("\n".join(why), file=sys.stderr)
    print(" ".join(tests))
