"""Regenerate inventory/scope.tsv (B30) from the plan and the index."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
OUT = ROOT / "inventory" / "scope.tsv"


def main():
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    pk = {}
    for line in (ROOT / "plan" / "tasks.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("package"):
            pk[r["package"]] = {"domain": r.get("domain"), "batch": r.get("batch")}
    impl = {r["package"]: dict(r) for r in con.execute("SELECT * FROM themes")}
    states = {}
    for r in con.execute("SELECT package, terminal_state, COUNT(*) n FROM v_results "
                         "GROUP BY package, terminal_state"):
        states.setdefault(r["package"], {})[r["terminal_state"]] = r["n"]
    claims = {}
    for r in con.execute("SELECT package, status, COUNT(*) n FROM claims GROUP BY package, status"):
        claims.setdefault(r["package"], {})[r["status"]] = r["n"]
    rows = ["package\tdomain\tplan_batch\tstatus\tcases\tas_expected\tother_states\tclaims\tnote"]
    for package in sorted(set(pk) | set(impl)):
        if package == "shared":
            continue
        info = pk.get(package, {"domain": "-", "batch": "-"})
        if package in impl:
            st = states.get(package, {})
            cl = claims.get(package, {})
            others = {k: v for k, v in st.items() if k != "as_expected"}
            note = ("本轮新增（用户指定的数据类型专题）" if package.startswith("T-type-")
                    else "本轮已实施：catalog + scenarios + plans + evidence + claims")
            rows.append(f"{package}\t{info['domain']}\t{info['batch']}\timplemented\t"
                        f"{impl[package]['case_count']}\t{st.get('as_expected', 0)}\t"
                        f"{json.dumps(others, ensure_ascii=False)}\t"
                        f"{json.dumps(cl, ensure_ascii=False)}\t{note}")
        else:
            rows.append(f"{package}\t{info['domain']}\t{info['batch']}\tnot_started\t0\t0\t{{}}\t{{}}\t"
                        "计划包，本轮未实施")
    rows.append("shared\t-\t-\timplemented\t0\t0\t{}\t{}\t跨主题公共因子命名空间")
    OUT.write_text("\n".join(rows) + "\n", encoding="utf-8")
    implemented = sum(1 for r in rows[1:] if "\timplemented\t" in r)
    print(json.dumps({"rows": len(rows) - 1, "implemented": implemented}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
