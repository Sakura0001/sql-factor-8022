"""按索引重写 README.md 的覆盖统计（避免 README 与实际证据不一致）。

    python3 -m tools.write_readme

只替换「当前覆盖」一句话与「## 当前覆盖」表格；其余正文保持不变。
数据来源：build/kb-8022.sqlite（themes / v_results / claims）与 reviews/rerun-compare-8022/summary.json。
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
README = ROOT / "README.md"


def main():
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    themes = [dict(r) for r in con.execute(
        "SELECT package, case_count, run_id FROM themes WHERE package <> 'shared' ORDER BY package")]
    states = {}
    for r in con.execute("SELECT package, terminal_state, COUNT(*) n FROM v_results "
                         "GROUP BY package, terminal_state"):
        states.setdefault(r["package"], {})[r["terminal_state"]] = r["n"]
    claim_states = {}
    for r in con.execute("SELECT package, status, COUNT(*) n FROM claims GROUP BY package, status"):
        claim_states.setdefault(r["package"], {})[r["status"]] = r["n"]
    runs = con.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
    total_cases = sum(t["case_count"] for t in themes)
    total_states = {}
    for pkg, st in states.items():
        for k, v in st.items():
            total_states[k] = total_states.get(k, 0) + v
    total_claims = {}
    for pkg, st in claim_states.items():
        for k, v in st.items():
            total_claims[k] = total_claims.get(k, 0) + v

    rerun_path = ROOT / "reviews" / "rerun-compare-8022" / "summary.json"
    rerun = json.loads(rerun_path.read_text(encoding="utf-8")) if rerun_path.is_file() else None

    order = ["as_expected", "observed", "mismatch", "conflict", "not_run", "error"]
    state_text = "、".join(f"{total_states[k]} {k}" for k in order if total_states.get(k))
    claim_text = "、".join(f"{total_claims[k]} {k}" for k in ("verified", "observed", "conflict", "candidate")
                          if total_claims.get(k))
    line = (f"当前覆盖：{len(themes)} 个主题、{total_cases} 个用例、{runs} 次封存运行、"
            f"{sum(total_claims.values())} 条结论（{claim_text}）；终态 {state_text}。")

    rows = []
    for t in themes:
        pkg = t["package"]
        st = states.get(pkg, {})
        cs = claim_states.get(pkg, {})
        st_text = "、".join(f"{st[k]} {k}" for k in order if st.get(k)) or "—"
        cs_text = "、".join(f"{cs[k]} {k}" for k in ("verified", "observed", "conflict", "candidate")
                            if cs.get(k)) or "—"
        rows.append(f"| {pkg} | {t['case_count']} | {st_text} | {cs_text} |")
    table = ("| 主题 | 用例 | 终态 | 结论 |\n|---|---:|---|---|\n" + "\n".join(rows) +
             f"\n\n合计 {total_cases} 例：{state_text}；结论 {claim_text}。")
    if rerun:
        table += (f"\n\n复跑核对：{rerun['packages']} 个主题中 {rerun['identical']} 个最近两次封存运行逐例一致"
                  + (f"，{len(rerun['differing'])} 个存在差异" if rerun.get("differing") else "")
                  + (f"，{len(rerun['not_comparable'])} 个不足两次运行" if rerun.get("not_comparable") else "")
                  + "（明细见 `reviews/rerun-compare-8022/summary.json`）。")

    text = README.read_text(encoding="utf-8")
    text = re.sub(r"当前覆盖：.*", line, text, count=1)
    text = re.sub(r"- 主题知识文档 \d+ 篇：", f"- 主题知识文档 {len(themes)} 篇：", text, count=1)
    text = re.sub(r"## 当前覆盖\n\n.*?\n\n## 复现与校验",
                  "## 当前覆盖\n\n" + table + "\n\n## 复现与校验", text, count=1, flags=re.S)
    README.write_text(text, encoding="utf-8")
    print(json.dumps({"themes": len(themes), "cases": total_cases, "runs": runs,
                      "claims": total_claims, "states": total_states}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
