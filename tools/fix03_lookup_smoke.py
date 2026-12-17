"""fix-03 收尾：索引反查冒烟测试（coverage → claims → evidence 双向可达）。

    python3 -m tools.fix03_lookup_smoke

任一检查失败返回非零。检查内容：
1. 因子 → 用例 → 结论 → 步骤 的正向链路可走通；
2. 结论 → 步骤 的反向链路可走通，且步骤带 SQL 与判定；
3. 分页稳定：同一查询 offset 0/1 不重复，且与一次性结果一致；
4. 未覆盖条件返回空结果而不是相似命中。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    proc = subprocess.run([sys.executable, "lookup.py", *args, "--json"],
                          cwd=str(ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"lookup.py {' '.join(args)} 退出码 {proc.returncode}: {proc.stderr[:200]}")
    return json.loads(proc.stdout)


def main():
    failures = []
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(name)

    cov = run("coverage", "--factor-id", "fac.T-type-binary.deep-index", "--limit", "2")
    check("coverage 返回用例", cov.get("items"), f"count={cov.get('count')}")
    claim_ids = []
    for item in cov.get("items", []):
        for cid in (item.get("claim_ids") or "").split(","):
            if cid:
                claim_ids.append(cid)
    check("coverage 给出结论 ID", claim_ids, ",".join(claim_ids[:3]))

    if claim_ids:
        claims = run("claims", "--claim-id", claim_ids[0])
        check("claims 反查命中", claims.get("items"), claim_ids[0])
        ev = run("evidence", "--claim-id", claim_ids[0])
        steps = ev.get("items", [])
        check("evidence 返回具体步骤", steps and all(s.get("step_id") for s in steps),
              f"steps={len(steps)}")
        check("步骤带 SQL 与判定",
              all(s.get("sql") and s.get("verdict") for s in steps) if steps else False)

    page0 = run("gaps", "--limit", "2", "--offset", "0")
    page2 = run("gaps", "--limit", "2", "--offset", "2")
    whole = run("gaps", "--limit", "4", "--offset", "0")
    ids0 = [i.get("ref_id") for i in page0.get("items", [])]
    ids2 = [i.get("ref_id") for i in page2.get("items", [])]
    ids_all = [i.get("ref_id") for i in whole.get("items", [])]
    check("相邻分页不重复", ids0 and ids2 and not set(ids0) & set(ids2), f"{ids0} / {ids2}")
    check("分页与一次性结果一致", ids0 + ids2 == ids_all[:4], f"{ids0 + ids2} vs {ids_all[:4]}")

    empty = run("coverage", "--factor-id", "fac.T-type-binary.deep-nonexistent", "--limit", "2")
    check("未覆盖条件返回空结果", empty.get("count") == 0, f"count={empty.get('count')}")

    out = ROOT / "reviews" / "fix-03" / "lookup-smoke.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"checks": checks, "failed": failures}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({"checks": len(checks), "failed": failures}, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
