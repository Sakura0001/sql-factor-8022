"""fix-05 P0 · 05-02：SUBSTRING 发布后消费复验（正式源码）。

    python3 -B -m checks.fix05_substring_consumption

只允许：
  * 只读 CLI：python3 -B lookup.py ...（分页取回全部样本；索引路径可用环境变量 KB8022_INDEX
    指向一次性副本，用于错误注入负例）
  * 自建一次性隔离实例（lab.mysql8022.instance.isolated_instance，私有 socket、临时数据目录，
    退出即清理），**不运行 lab.mysql8022.run / publish / index / render / finalize**
  * 判据 = checks/fix05_substring_oracle.py 的手写语义模型；**不读取生成器 expected、计划 resolved、
    索引 steps.expected 作为判据**（封存值只在 cross_check 字段里做旁证记录）

与 fix-04 轮 reviews/fix-04/C/c07_consumer.py 的差别（发布后知识状态已变化）：
  * 逐用例记录「当前有效结论 + 已验证支持步骤」，只有确实没有任何已验证支持步骤时才写
    missing_reason（旧版无条件写「无引用」说明，与同一条记录里的 claim_id 自相矛盾）；
  * #arg3=NULL 的 9 条用例必须给出 verified 命题、版本、SQL 与实测 NULL；
  * 扩展语料仍作为「真实未覆盖」负例保留，并重新检索确认仍未被覆盖。

输出（可用 KB8022_FIX05_OUT 改到一次性目录）：
  reviews/fix-05/P0/function-consumption.json、reviews/fix-05/P0/substring-sql-repro.md
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import os

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checks import fix05_substring_oracle as oracle  # noqa: E402
from lab.mysql8022.instance import isolated_instance  # noqa: E402
from lab.mysql8022.integrity import QUALIFIED  # noqa: E402

OUT = Path(os.environ.get("KB8022_FIX05_OUT") or (ROOT / "reviews" / "fix-05" / "P0"))
OUT.mkdir(parents=True, exist_ok=True)
PACKAGE = "F-str-substring"
DDL_RE = re.compile(r"^CREATE TABLE t \(b (BINARY|VARBINARY|VARCHAR)\(5\)"
                    r"(?: CHARACTER SET utf8mb4)?\) ENGINE=InnoDB ROW_FORMAT=DYNAMIC$")
DML_RE = re.compile(r"^INSERT INTO t VALUES \((.*)\)$")
READ_RE = re.compile(r"^SELECT HEX\((SUBSTRING|SUBSTR|MID)\(b(?:, | FROM )(-?\d+|NULL)"
                     r"(?:(?:, | FOR )(-?\d+|NULL))?\)\) FROM t$")
OBS_SQL = "SELECT OCTET_LENGTH(b), CHAR_LENGTH(b) FROM t"


def cli(*args, timeout=90):
    out = subprocess.check_output([sys.executable, "-B", str(ROOT / "lookup.py"), *args, "--json"],
                                  cwd=ROOT, timeout=timeout)
    return json.loads(out)


def fetch_all():
    """CLI 分页取回全部 as_expected 样本（不依赖任何本地缓存）。"""
    items, pages, offset = [], [], 0
    while True:
        page = cli("atoms", "--package", PACKAGE, "--terminal-state", "as_expected",
                   "--with-steps", "--with-claims", "--limit", "100", "--offset", str(offset))
        pages.append({"offset": offset, "count": len(page["items"]),
                      "truncated": page["truncated"], "next_offset": page["next_offset"]})
        items += page["items"]
        if not page["truncated"]:
            break
        offset = page["next_offset"]
    return items, pages, page["build"]


def parse_case(row):
    steps = row["steps"]
    assert len(steps) == 5, (row["case_id"], len(steps))
    ddl, dml, read1, read2, obs = [s["sql"] for s in steps]
    m = DDL_RE.fullmatch(ddl)
    assert m, ddl
    assert obs == OBS_SQL, obs
    lit = DML_RE.fullmatch(dml).group(1)
    parsed = []
    for sql in (read1, read2):
        r = READ_RE.fullmatch(sql)
        assert r, sql
        alias, pos, length = r.group(1), r.group(2), r.group(3)
        parsed.append({
            "sql": sql,
            "alias": alias,
            "pos": None if pos == "NULL" else int(pos),
            "length": oracle.OMITTED if length is None else (None if length == "NULL" else int(length)),
            "clause": "from-for" if " FROM " in sql else "comma",
        })
    return {"case_id": row["case_id"], "coltype": m.group(1), "literal": lit,
            "reads": parsed, "ddl": ddl, "dml": dml, "obs_sql": obs}


def expected_for(case):
    value, unit = oracle.stored_value(case["coltype"], case["literal"])
    reads = [oracle.substring_hex(value, unit, r["pos"], r["length"]) for r in case["reads"]]
    return reads, oracle.lengths(value, unit), {"unit": unit,
                                                "stored_hex": None if value is None else value.hex().upper()}


def run_steps(cur, case):
    """在隔离实例上按计划顺序执行 5 条 SQL，返回实测结果（不读 expected）。"""
    live = []
    for sql in [case["ddl"], case["dml"]] + [r["sql"] for r in case["reads"]] + [case["obs_sql"]]:
        cur.execute(sql)
        if cur.description:
            rows = cur.fetchall()
            assert len(rows) == 1, (sql, rows)
            live.append(list(rows[0]))
        else:
            live.append({"affected": cur.rowcount})
    return live


def step_use(step):
    """步骤的**实际可用用途**：05-04 落地后以 effective_use 为准，否则退回 use。

    只看声明用途（use）会把「声明为 support、实际为 observed」的链接误当成支持证据，
    因此只要 CLI 给出 effective_use 就必须用它。
    """
    eff = step.get("effective_use")
    return eff if eff not in (None, "") else step.get("use")


def use_inconsistent(step):
    """use 与 effective_use 同时存在且不相等：声明/实际用途自相矛盾，不得计为支持证据。"""
    use, eff = step.get("use"), step.get("effective_use")
    return use not in (None, "") and eff not in (None, "") and use != eff


def link_info(row):
    """把 CLI 返回的结论详情整理成「当前有效结论 + 已验证支持步骤」。

    判定口径（与 05-05 的 matched_claim_ids 语义一致）：
      * 只看 CLI 的 matched_claim_ids / claims 详情（默认已排除被替代的历史解释）；
      * 「已验证支持步骤」= 结论 status=verified，且该步骤 use=support、executed=1、verdict=match；
      * 只有一条支持步骤都没有时，才允许写 missing_reason。
    """
    details = row.get("claims") or []
    verified, support_steps, inconsistent = [], [], []
    for c in details:
        steps = [{"step_id": st["step_id"], "phase": st["phase"],
                  "use": st.get("use"), "declared_use": st.get("declared_use"),
                  "effective_use": st.get("effective_use"),
                  "use_resolved": step_use(st),
                  "bucket": st.get("bucket"),
                  "independent_criterion": st.get("independent_criterion"),
                  "criterion_level": st.get("criterion_level"),
                  "effective_use_reason": st.get("effective_use_reason"),
                  "use_inconsistent": use_inconsistent(st),
                  "verdict": st["verdict"], "executed": st["executed"], "sql": st["sql"]}
                 for st in (c.get("steps") or [])]
        sup = [st for st in steps
               if c["status"] == "verified" and st["use_resolved"] == "support"
               and not st["use_inconsistent"]
               and st["executed"] == 1 and st["verdict"] == "match"]
        for st in steps:
            if st["use_inconsistent"]:
                inconsistent.append({"claim_id": c["claim_id"], "step_id": st["step_id"],
                                     "use": st.get("use"),
                                     "effective_use": st.get("effective_use"),
                                     "declared_use": st.get("declared_use")})
        for st in sup:
            support_steps.append(dict(st, claim_id=c["claim_id"]))
        verified.append({
            "claim_id": c["claim_id"], "status": c["status"], "version": c["version"],
            "run_id": c["run_id"], "build_sha256": c["build_sha256"],
            "statement": c["statement"],
            "support_steps": sup,
            "prepare_steps": [st for st in steps if st["use"] == "prepare"],
            "other_steps": [st for st in steps if st["use"] not in ("support", "prepare")],
        })
    return {
        "claim_ids": row.get("claim_ids", []),
        "matched_claim_ids": row.get("matched_claim_ids", []),
        "context_claim_ids": row.get("context_claim_ids", []),
        "superseded_claims": row.get("superseded_claims", []),
        "claims": verified,
        "verified_support_steps": support_steps,
        "inconsistent_use_steps": inconsistent,
        "has_verified_support": bool(support_steps),
        "missing_reason": None,
    }


def sealed_null_reads(row):
    """该用例中「读步骤的封存实测值为 SQL NULL」的步骤（用于 #arg3=NULL 的实测核对）。"""
    out = []
    for st in row.get("steps") or []:
        if st.get("phase") != "read" or not st.get("rows"):
            continue
        cells = st["rows"][0]
        if all(c.get("t") == "null" for c in cells):
            out.append({"step_id": st["step_id"], "sql": st["sql"], "rows": st["rows"],
                        "verdict": st.get("verdict"), "executed": st.get("executed")})
    return out


def arg3_claim_map():
    """按 #arg3=NULL 实体检索结论关联；同时记录加 --claim-status verified 的结果。"""
    base = cli("atoms", "--package", PACKAGE,
               "--entity-cond", "subject-arg:function_param:#arg3=NULL",
               "--with-claims", "--with-steps", "--limit", "50")
    verified = cli("atoms", "--package", PACKAGE,
                   "--entity-cond", "subject-arg:function_param:#arg3=NULL",
                   "--with-claims", "--claim-status", "verified", "--limit", "50")
    return ({i["case_id"]: i.get("claim_ids", []) for i in base["items"]},
            {"query": "python3 -B lookup.py atoms --package F-str-substring "
                      "--entity-cond 'subject-arg:function_param:#arg3=NULL' --with-claims --with-steps --limit 50 --json",
             "cases": len(base["items"]),
             "cases_with_claims": sum(1 for i in base["items"] if i.get("claim_ids")),
             "cases_with_matched_claims": sum(1 for i in base["items"]
                                             if i.get("matched_claim_ids")),
             "verified_claim_ids": sorted({c for i in verified["items"]
                                           for c in (i.get("matched_claim_ids") or [])}),
             "verified_query_cases": len(verified["items"]),
             "verified_query": "python3 -B lookup.py atoms --package F-str-substring "
                               "--entity-cond 'subject-arg:function_param:#arg3=NULL' --with-claims "
                               "--claim-status verified --limit 50 --json"})


def main():
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    items, pages, build = fetch_all()
    assert len(items) == len({r["case_id"] for r in items}) == 291, "样本集合漂移"
    cases = [parse_case(r) for r in items]
    sealed = {r["case_id"]: r for r in items}

    results, arg3_rows = [], []
    with isolated_instance() as inst:
        assert inst.fingerprint["mysqld_sha256"] in QUALIFIED, "构建未通过核验"
        with closing(inst.connect(read_timeout=10, write_timeout=10)) as db, db.cursor() as cur:
            cur.execute("SELECT VERSION(), @@skip_networking, @@socket, @@sql_mode, @@character_set_connection")
            env = cur.fetchone()
            assert env[0] == "8.0.22" and env[1] == 1 and env[2] == str(inst.socket), env
            cur.execute("CREATE DATABASE review04")
            cur.execute("USE review04")
            deadline = time.monotonic() + 600
            for case in cases:
                assert time.monotonic() < deadline, "超时"
                want_reads, want_len, meta = expected_for(case)
                live = run_steps(cur, case)
                live_reads = [None if live[2][0] is None else live[2][0],
                              None if live[3][0] is None else live[3][0]]
                live_len = list(live[4])
                agree = (live_reads == want_reads and live_len == want_len)
                sealed_steps = sealed[case["case_id"]]["steps"]
                def sealed_values(step):
                    if step["rows"] is None:
                        return None
                    return [c.get("v") for c in step["rows"][0]]
                sealed_reads = [sealed_values(sealed_steps[2]), sealed_values(sealed_steps[3])]
                sealed_obs = sealed_values(sealed_steps[4])
                cross = {
                    "sealed_read_values": sealed_reads,
                    "sealed_obs": sealed_obs,
                    "sealed_verdicts": [s["verdict"] for s in sealed_steps],
                    "sealed_matches_live": sealed_reads == [[live_reads[0]], [live_reads[1]]]
                    and sealed_obs == live_len,
                }
                results.append({
                    "case_id": case["case_id"], "coltype": case["coltype"],
                    "literal": case["literal"], "unit": meta["unit"],
                    "stored_hex": meta["stored_hex"],
                    "reads": [{"sql": r["sql"], "alias": r["alias"], "clause": r["clause"],
                               "pos": r["pos"],
                               "length": "OMITTED" if r["length"] is oracle.OMITTED else r["length"],
                               "oracle": w, "live": l}
                              for r, w, l in zip(case["reads"], want_reads, live_reads)],
                    "lengths": {"sql": case["obs_sql"], "oracle": want_len, "live": live_len},
                    "agree": agree,
                    "sealed_cross_check": cross,
                    "links": link_info(sealed[case["case_id"]]),
                    "sealed_null_reads": sealed_null_reads(sealed[case["case_id"]]),
                })
                cur.execute("DROP TABLE t")
            # ---- 扩展语料：独立推导 + 实测 + 知识库缺口核对 ----
            extended = run_extended(cur)
            instance_info = {
                "version": env[0], "skip_networking": env[1], "socket_is_private": env[2] == str(inst.socket),
                "sql_mode": env[3], "charset_connection": env[4],
                "build_sha256": inst.fingerprint["mysqld_sha256"],
                "distribution": inst.fingerprint["distribution"],
                "started_utc": inst.started_utc,
                "cleanup": "isolated_instance 上下文退出时 stop + 删除临时数据目录（一次性实例）",
            }

    claim_map, claim_probe = arg3_claim_map()
    agree_n = sum(1 for r in results if r["agree"])
    arg3 = [r for r in results if any(
        rd["length"] is None for rd in r["reads"])]
    claims = package_claims()
    # 发布后知识状态：只有确实没有已验证支持步骤时才写 missing_reason（见 link_info）。
    for r in results:
        if not r["links"]["has_verified_support"]:
            r["links"]["missing_reason"] = missing_reason(
                r, sealed[r["case_id"]], claims)
    arg3_report = []
    for r in arg3:
        links = r["links"]
        arg3_report.append({
            "case_id": r["case_id"],
            "sql": [rd["sql"] for rd in r["reads"]],
            "live": [rd["live"] for rd in r["reads"]],
            "oracle": [rd["oracle"] for rd in r["reads"]],
            "agree": r["agree"],
            "live_all_null": all(rd["live"] is None for rd in r["reads"]),
            "sealed_null_reads": r["sealed_null_reads"],
            "claim_ids_from_cli": claim_map.get(r["case_id"], []),
            "matched_claim_ids": links["matched_claim_ids"],
            "verified_claims": [
                {"claim_id": c["claim_id"], "status": c["status"], "version": c["version"],
                 "run_id": c["run_id"], "build_sha256": c["build_sha256"],
                 "statement": c["statement"],
                 "support_steps": [{"step_id": st["step_id"], "phase": st["phase"],
                                    "sql": st["sql"], "verdict": st["verdict"],
                                    "executed": st["executed"]}
                                   for st in c["support_steps"]]}
                for c in links["claims"] if c["status"] == "verified"],
            "verified_support_steps": links["verified_support_steps"],
            "has_verified_support": links["has_verified_support"],
            "missing_reason": links["missing_reason"],
        })

    payload = {
        "task": "05-02",
        "generated_utc": started,
        "package": PACKAGE,
        "independent_model": False,
        "independent_model_note": "本复验由同一实施模型执行，未引入独立模型；判据是正式源码 "
                                  "checks/fix05_substring_oracle.py 的手写语义模型"
                                  "（依据 MySQL 8.0 手册 14.8 / 13.3.3），不读生成器 expected。",
        "oracle": {"module": "checks/fix05_substring_oracle.py",
                   "rules": [{"id": rid, "basis": basis, "quote_key": q, "text": text}
                             for rid, basis, q, text in oracle.RULES],
                   "manual_quotes": oracle.MANUAL_QUOTES},
        "index_build": build,
        "cli_paging": {"pages": pages, "total_items": len(items),
                       "unique_case_ids": len({r["case_id"] for r in items}),
                       "truncated_at_end": pages[-1]["truncated"]},
        "live_instance": instance_info,
        "sealed_evidence_agreement": {
            "cases": len(results),
            "sealed_equals_live": sum(1 for r in results
                                      if r["sealed_cross_check"]["sealed_matches_live"]),
            "note": "封存值只作旁证，不作为判据；本字段用于证明本次复算复现了既有封存证据。"},
        "recomputation": {"cases": len(results), "agree": agree_n,
                          "diverge": len(results) - agree_n,
                          "divergences": [r for r in results if not r["agree"]]},
        "arg3_null_claim_probe": claim_probe,
        "arg3_null_cases": arg3_report,
        "claim_coverage": {
            "cases": len(results),
            "cases_with_claim_ids": sum(1 for r in results if r["links"]["claim_ids"]),
            "cases_without_claim_ids": sum(1 for r in results if not r["links"]["claim_ids"]),
            "cases_with_matched_claim_ids": sum(1 for r in results
                                                if r["links"]["matched_claim_ids"]),
            "cases_with_verified_support": sum(1 for r in results
                                               if r["links"]["has_verified_support"]),
            "cases_without_verified_support": [r["case_id"] for r in results
                                               if not r["links"]["has_verified_support"]],
            "without_claim_scenarios": sorted({sealed[r["case_id"]]["scenario_id"]
                                               for r in results
                                               if not r["links"]["claim_ids"]}),
            "note": "口径：claim_ids=CLI 原始关联（含历史运行）；matched_claim_ids=当前有效结论"
                    "（已排除被替代解释）；已验证支持步骤=status=verified 且 use=support、"
                    "executed=1、verdict=match。",
        },
        "case_links": [
            {"case_id": r["case_id"], "scenario_id": sealed[r["case_id"]]["scenario_id"],
             "claim_ids": r["links"]["claim_ids"],
             "matched_claim_ids": r["links"]["matched_claim_ids"],
             "superseded_claims": r["links"]["superseded_claims"],
             "verified_support_steps": [
                 {"claim_id": st["claim_id"], "step_id": st["step_id"], "phase": st["phase"],
                  "use": st.get("use"), "declared_use": st.get("declared_use"),
                  "effective_use": st.get("effective_use"),
                  "use_resolved": st.get("use_resolved"), "bucket": st.get("bucket"),
                  "verdict": st["verdict"], "executed": st["executed"], "sql": st["sql"]}
                 for st in r["links"]["verified_support_steps"]],
             "has_verified_support": r["links"]["has_verified_support"],
             "missing_reason": r["links"]["missing_reason"]}
            for r in results],
        "extended_corpus": extended,
        "gaps": [e for e in extended if e["kb_hits"] == 0],
        "chain_example": chain_example(results),
        "artifacts": {"json": str(OUT / "function-consumption.json"),
                      "sql": str(OUT / "substring-sql-repro.md")},
    }
    (OUT / "function-consumption.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    write_sql_repro(results, extended, instance_info)
    sealed_ok = sum(1 for r in results if r["sealed_cross_check"]["sealed_matches_live"])
    print(json.dumps({"cases": len(results), "agree": agree_n,
                      "sealed_equals_live": sealed_ok,
                      "diverge": len(results) - agree_n,
                      "cases_with_verified_support": sum(1 for r in results
                                                         if r["links"]["has_verified_support"]),
                      "arg3_null": len(arg3_report),
                      "arg3_with_verified_support": sum(1 for a in arg3_report
                                                        if a["has_verified_support"]),
                      "extended": len(extended),
                      "extended_gaps": sum(1 for e in extended if e["kb_hits"] == 0),
                      "extended_diverge": sum(1 for e in extended if not e["agree"])},
                     ensure_ascii=False))
    return 0 if (agree_n == len(results) and sealed_ok == len(results)
                 and all(e["agree"] for e in extended)) else 3


def package_claims():
    page = cli("claims", "--package", PACKAGE, "--limit", "50")
    return [{"claim_id": c["claim_id"], "status": c["status"],
             "conditions": c.get("conditions_json"), "statement": c["statement"][:160]}
            for c in page["items"]]


def _cond_mismatch(cond, row):
    """把结论 conditions 与本用例的实际取值做**字面**比对（不做语义判定）。"""
    why = []
    inp = cond.get("input")
    if inp and row["literal"] not in str(inp):
        why.append(f"conditions.input={inp!r} 不含本用例输入 {row['literal']!r}")
    cols = cond.get("columns")
    if cols and f"{row['coltype']}(5)" not in str(cols):
        why.append(f"conditions.columns={cols!r} 不含本用例列类型 {row['coltype']}(5)")
    aliases = cond.get("aliases")
    if aliases:
        tokens = {t.strip() for t in str(aliases).replace("、", "/").split("/")}
        used = {rd["alias"] for rd in row["reads"]}
        if not used <= tokens:
            why.append(f"conditions.aliases={aliases!r} 不含本用例别名 {sorted(used)}")
    if isinstance(cond.get("start"), int) or isinstance(cond.get("length"), int):
        for rd in row["reads"]:
            if isinstance(cond.get("start"), int) and rd["pos"] != cond["start"]:
                why.append(f"conditions.start={cond['start']} 与本用例起点 {rd['pos']} 不同")
            if isinstance(cond.get("length"), int) and rd["length"] != cond["length"]:
                why.append(f"conditions.length={cond['length']} 与本用例长度 {rd['length']} 不同")
    if not why:
        why.append("conditions 文本未发现与本用例取值的字面差异"
                   "（仅字面比对，未做语义判定，需人工复核）")
    return why


def missing_reason(row, item, claims):
    """仅在确实没有「已验证支持步骤」时调用：逐条给出可核对的原因，不写固定文案。"""
    per_claim = []
    for c in claims:
        cond = json.loads(c["conditions"]) if c["conditions"] else {}
        per_claim.append({"claim_id": c["claim_id"], "status": c["status"],
                          "conditions": cond,
                          "why_not_applicable": _cond_mismatch(cond, row)})
    return {
        "case_id": row["case_id"],
        "scenario_id": item.get("scenario_id"),
        "cli_claim_ids": item.get("claim_ids", []),
        "matched_claim_ids": item.get("matched_claim_ids", []),
        "other_claims": item.get("other_claims", []),
        "reason": ("本用例在当前有效结论中没有任何 status=verified 且 use=support、executed=1、"
                   "verdict=match 的步骤；下列 per_claim 为包内全部结论的 conditions 原文与"
                   "字面差异，仅供复核，不构成语义判定。"),
        "per_claim": per_claim,
        "case_factors": item.get("case_factors", []),
    }


def chain_example(results):
    """从白盒函数名 → 参数位置 → 列类型 → 输入特征 → SQL → 实测 → 结论 的完整链路。"""
    target = next(r for r in results if r["case_id"] == "cas.F-str-substring.ext-null-length-binary-5.2111")
    resolve = cli("resolve", "SUBSTRING", "--limit", "5")
    factors = cli("factors", "--package", PACKAGE, "--limit", "50")
    atoms = cli("atoms", "--package", PACKAGE,
                "--case-cond", "fac.shared.column-type=lvl.shared.column-type.binary-5",
                "--case-cond", "fac.shared.input-value=lvl.shared.input-value.a-zhong",
                "--binding-cond",
                "subject-arg:fac.F-str-substring.atom-arg-slot=lvl.F-str-substring.atom-arg-slot.arg3-length",
                "--binding-cond",
                "subject-arg:fac.F-str-substring.atom-arg-value=lvl.F-str-substring.atom-arg-value.null",
                "--same-binding", "--with-steps", "--with-claims", "--limit", "20")
    return {
        "step1_whitebox_function": {
            "query": "python3 -B lookup.py resolve SUBSTRING --limit 5 --json",
            "hits": [{"kind": h.get("kind"), "ref_id": h.get("ref_id"), "name": h.get("name"),
                      "package": h.get("package")} for h in resolve["items"]],
        },
        "step2_parameter_position_factors": {
            "query": "python3 -B lookup.py factors --package F-str-substring --limit 50 --json",
            "factors": [{"factor_id": f["factor_id"], "name": f["name"]} for f in factors["items"]],
        },
        "step3_multi_condition_intersection": {
            "query": "python3 -B lookup.py atoms --package F-str-substring "
                     "--case-cond fac.shared.column-type=lvl.shared.column-type.binary-5 "
                     "--case-cond fac.shared.input-value=lvl.shared.input-value.a-zhong "
                     "--binding-cond subject-arg:fac.F-str-substring.atom-arg-slot=lvl.F-str-substring.atom-arg-slot.arg3-length "
                     "--binding-cond subject-arg:fac.F-str-substring.atom-arg-value=lvl.F-str-substring.atom-arg-value.null "
                     "--same-binding --with-steps --with-claims --limit 20 --json",
            "intersection": atoms["gap"]["intersection"],
            "cases": [i["case_id"] for i in atoms["items"]],
            "claim_ids": sorted({c for i in atoms["items"] for c in (i.get("claim_ids") or [])}),
        },
        "step4_sql_and_measurement": {
            "case_id": target["case_id"],
            "sql": [rd["sql"] for rd in target["reads"]] + [target["lengths"]["sql"]],
            "oracle": [rd["oracle"] for rd in target["reads"]] + [target["lengths"]["oracle"]],
            "live_8022": [rd["live"] for rd in target["reads"]] + [target["lengths"]["live"]],
            "agree": target["agree"],
        },
        "step5_claim_state": {
            "claim_ids": target["links"]["claim_ids"],
            "matched_claim_ids": target["links"]["matched_claim_ids"],
            "verified_claims": [{"claim_id": c["claim_id"], "status": c["status"],
                                 "version": c["version"], "run_id": c["run_id"],
                                 "statement": c["statement"],
                                 "support_steps": c["support_steps"]}
                                for c in target["links"]["claims"]],
            "verified_support_steps": target["links"]["verified_support_steps"],
            "has_verified_support": target["links"]["has_verified_support"],
            "missing_reason": target["links"]["missing_reason"],
        },
    }


# --------------------------------------------------------------------------- 扩展语料
EXTENDED = [
    # (probe_id, coltype, literal, alias, pos, length, 目的)
    ("E01", "BINARY", "_utf8mb4'A中'", "MID", 1, None, "alias=MID × arg3=NULL（现有 alias 用例只覆盖 省略/1）"),
    ("E02", "BINARY", "_utf8mb4'A中'", "SUBSTR", 1, None, "alias=SUBSTR × arg3=NULL"),
    ("E03", "VARBINARY", "_utf8mb4'A中'", "MID", -1, None, "alias=MID × arg3=NULL × 负起点"),
    ("E04", "VARCHAR", "_utf8mb4'A中'", "SUBSTR", 2, None, "alias=SUBSTR × arg3=NULL × 字符单位"),
    ("E05", "BINARY", "_utf8mb4 X'410042'", "SUBSTRING", 1, None, "内嵌零字节输入 × arg3=NULL"),
    ("E06", "VARBINARY", "_utf8mb4 X'410042'", "SUBSTRING", 2, None, "内嵌零字节输入 × arg3=NULL"),
    ("E07", "VARCHAR", "_utf8mb4 X'410042'", "SUBSTRING", 2, None, "内嵌零字节输入 × arg3=NULL × 字符单位"),
    ("E08", "BINARY", "_utf8mb4 X'4100'", "SUBSTRING", 2, None, "尾零输入 × arg3=NULL"),
    ("E09", "VARBINARY", "_utf8mb4 X'4100'", "SUBSTRING", -1, None, "尾零输入 × arg3=NULL"),
    ("E10", "BINARY", "NULL", "SUBSTRING", 1, None, "源列 NULL × arg3=NULL"),
    ("E11", "VARCHAR", "NULL", "SUBSTRING", 1, None, "源列 NULL × arg3=NULL × 字符单位"),
    ("E12", "BINARY", "_utf8mb4'A中'", "SUBSTRING", 0, None, "pos=0 × arg3=NULL"),
    ("E13", "BINARY", "_utf8mb4'A中'", "SUBSTRING", 6, None, "pos=N+1（越界）× arg3=NULL"),
    ("E14", "BINARY", "_utf8mb4'A中'", "SUBSTRING", -6, None, "pos=-(N+1)（越界）× arg3=NULL"),
    ("E15", "VARCHAR", "_utf8mb4'A中'", "SUBSTRING", 3, None, "字符单位 pos=N+1 × arg3=NULL"),
    ("E16", "VARCHAR", "_utf8mb4'A中'", "SUBSTRING", -3, None, "字符单位 pos=-(N+1) × arg3=NULL"),
    ("E17", "BINARY", "_utf8mb4'A中'", "SUBSTRING", None, None, "pos=NULL × arg3=NULL（双 NULL）"),
    ("E18", "BINARY", "_utf8mb4'A中'", "SUBSTRING", 1, -5, "len=-5（现有长度等级只到 -1）"),
    ("E19", "VARBINARY", "_utf8mb4'A中'", "SUBSTRING", 1, -5, "len=-5 × VARBINARY"),
    ("E20", "VARCHAR", "_utf8mb4'A中'", "SUBSTRING", 1, -5, "len=-5 × 字符单位"),
    ("E21", "BINARY", "_utf8mb4'A中'", "SUBSTRING", 2, 10, "len 大于剩余长度（>rest）"),
    ("E22", "VARCHAR", "_utf8mb4'A中'", "SUBSTRING", 1, 10, "len 大于剩余长度 × 字符单位"),
    ("E23", "BINARY", "_utf8mb4'A中'", "MID", 0, oracle.OMITTED, "alias=MID × pos=0 × 省略 len"),
    ("E24", "VARBINARY", "''", "SUBSTRING", 1, oracle.OMITTED, "空串输入 × 省略 len"),
    ("E25", "VARCHAR", "''", "SUBSTRING", -1, oracle.OMITTED, "空串输入 × 负起点 × 字符单位"),
    ("E26", "VARBINARY", "_utf8mb4 X'410042'", "SUBSTRING", 3, 1, "内嵌零字节 × 取零字节本身"),
]

LEVEL = {
    "coltype": {"BINARY": "lvl.shared.column-type.binary-5",
                "VARBINARY": "lvl.shared.column-type.varbinary-5",
                "VARCHAR": "lvl.shared.column-type.varchar-5-utf8mb4"},
    "alias": {"SUBSTRING": "lvl.F-str-substring.alias.substring",
              "SUBSTR": "lvl.F-str-substring.alias.substr",
              "MID": "lvl.F-str-substring.alias.mid"},
    "input": {"_utf8mb4'A中'": "lvl.shared.input-value.a-zhong",
              "_utf8mb4 X'410042'": "lvl.shared.input-value.embedded-zero",
              "_utf8mb4 X'4100'": "lvl.shared.input-value.trailing-zero",
              "NULL": "lvl.shared.input-value.null",
              "''": "lvl.shared.input-value.empty"},
    "unit": {"BINARY": "lvl.F-str-substring.atom-arg-unit.byte",
             "VARBINARY": "lvl.F-str-substring.atom-arg-unit.byte",
             "VARCHAR": "lvl.F-str-substring.atom-arg-unit.char"},
}

ATOM = "fac.F-str-substring.atom-"
LVL = "lvl.F-str-substring.atom-"


def arg_value_level(value):
    if value is None:
        return "null"
    if value is oracle.OMITTED:
        return "omitted"
    if value < 0:
        return "negative"
    if value == 0:
        return "zero"
    return "positive"


def start_boundary_level(pos, n, source_is_null):
    if source_is_null:
        return "not-applicable"
    if pos is None:
        return "null"
    if pos == 0:
        return "zero"
    if pos == 1:
        return "at-first"
    if pos == -1:
        return "at-last" if n == 1 else "interior"
    if pos > 1:
        if pos > n:
            return "beyond"
        return "at-last" if pos == n else "interior"
    if pos < -1:
        if pos < -n:
            return "beyond"
        return "at-first" if pos == -n else "interior"
    raise ValueError(pos)


def length_boundary_level(length, pos, n, source_is_null):
    if source_is_null:
        return "not-applicable"
    if length is None:
        return "null"
    if length is oracle.OMITTED:
        return "omitted"
    if length < 0:
        return "negative"
    if length == 0:
        return "zero"
    if pos is None or pos == 0:
        return "not-applicable"
    start = pos - 1 if pos > 0 else n + pos
    if start < 0 or start >= n:
        return "not-applicable"
    rest = n - start
    if length > rest:
        return "beyond-rest"
    if length == rest:
        return "exact-rest"
    return "shorter"


def kb_probe(probe, subject_expr, value, unit, n):
    """返回 (精确表达式命中, 因子条件命中, 两条查询, 表达性说明)。"""
    pid, coltype, literal, alias, pos, length, _ = probe
    arg3_ref = ("(omitted)" if length is oracle.OMITTED else
                ("NULL" if length is None else str(length)))
    exact_regex = "^" + re.escape(f"{subject_expr}#arg3={arg3_ref}") + "$"
    # 实体引用只含表达式本身，不含列类型与输入值；必须同时带上用例级条件，
    # 否则会把不同列类型 / 不同输入的同形表达式混在一起（本次复验实测到该现象）。
    exact_args = ["atoms", "--package", PACKAGE,
                  "--case-cond", f"fac.shared.column-type={LEVEL['coltype'][coltype]}",
                  "--case-cond", f"fac.F-str-substring.alias={LEVEL['alias'][alias]}",
                  "--entity-cond", f"subject-arg:function_param:{exact_regex}",
                  "--limit", "1"]
    if literal in LEVEL["input"]:
        exact_args[5:5] = ["--case-cond", f"fac.shared.input-value={LEVEL['input'][literal]}"]
    exact = cli(*exact_args)["gap"]["intersection"]
    expr_only = cli("atoms", "--package", PACKAGE,
                    "--entity-cond", f"subject-arg:function_param:{exact_regex}",
                    "--limit", "1")["gap"]["intersection"]

    source_is_null = value is None
    args = ["atoms", "--package", PACKAGE,
            "--case-cond", f"fac.shared.column-type={LEVEL['coltype'][coltype]}",
            "--case-cond", f"fac.F-str-substring.alias={LEVEL['alias'][alias]}"]
    notes = []
    if literal in LEVEL["input"]:
        args += ["--case-cond", f"fac.shared.input-value={LEVEL['input'][literal]}"]
    else:
        notes.append(f"输入字面量 {literal} 没有对应 input-value 等级，检索退化为不限制输入")
    args += ["--entity-group", f"arg3:subject-arg:{ATOM}arg-slot={LVL}arg-slot.arg3-length",
             "--entity-group", f"arg3:subject-arg:{ATOM}arg-value={LVL}arg-value.{arg_value_level(length)}",
             "--entity-group", f"arg3:subject-arg:{ATOM}arg-unit={LEVEL['unit'][coltype]}",
             "--entity-group",
             f"arg3:subject-arg:{ATOM}length-boundary={LVL}length-boundary."
             f"{length_boundary_level(length, pos, n, source_is_null)}",
             "--entity-group", f"arg2:subject-arg:{ATOM}arg-slot={LVL}arg-slot.arg2-start",
             "--entity-group",
             f"arg2:subject-arg:{ATOM}start-boundary={LVL}start-boundary."
             f"{start_boundary_level(pos, n, source_is_null)}",
             "--limit", "1"]
    factor_page = cli(*args[:-2] + ["--with-steps", "--limit", "5"])
    factor_hits = factor_page["gap"]["intersection"]
    factor_cases = [{"case_id": i["case_id"],
                     "subject_sql": next((st["sql"] for st in i.get("steps", [])
                                          if st["phase"] == "read"), None)}
                    for i in factor_page["items"]]
    if isinstance(length, int) and length not in (-1, 0, 1):
        notes.append(f"长度具体值 {length} 没有独立因子等级（atom-arg-value 只区分符号/零/省略/NULL），"
                     f"因子检索无法把它与同符号的其它长度区分")
    if isinstance(pos, int) and pos not in (-1, 0, 1) and abs(pos) > 2:
        notes.append("起点具体值没有独立因子等级（atom-start-boundary 只区分首/末/内部/越界/零/NULL）")
    return (exact, factor_hits, expr_only, factor_cases,
            "python3 -B lookup.py " + " ".join(exact_args) + " --json",
            "python3 -B lookup.py " + " ".join(args) + " --json",
            notes)


def run_extended(cur):
    out = []
    for probe in EXTENDED:
        pid, coltype, literal, alias, pos, length, purpose = probe
        ddl = (f"CREATE TABLE t (b {coltype}(5)"
               + (" CHARACTER SET utf8mb4" if coltype == "VARCHAR" else "")
               + ") ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
        dml = f"INSERT INTO t VALUES ({literal})"
        pos_sql = "NULL" if pos is None else str(pos)
        if length is oracle.OMITTED:
            subject_expr = f"{alias}(b, {pos_sql})"
            observer = f"SELECT HEX({alias}(b FROM {pos_sql})) FROM t"
        else:
            len_sql = "NULL" if length is None else str(length)
            subject_expr = f"{alias}(b, {pos_sql}, {len_sql})"
            observer = f"SELECT HEX({alias}(b FROM {pos_sql} FOR {len_sql})) FROM t"
        subject = f"SELECT HEX({subject_expr}) FROM t"
        value, unit = oracle.stored_value(coltype, literal)
        n = 0 if value is None else len(oracle.units_of(value, unit))
        want = [oracle.substring_hex(value, unit, pos, length)] * 2
        want_len = oracle.lengths(value, unit)
        cur.execute("DROP TABLE IF EXISTS t")
        cur.execute(ddl)
        cur.execute(dml)
        live = []
        for sql in (subject, observer, OBS_SQL):
            cur.execute(sql)
            live.append(list(cur.fetchone()))
        cur.execute("DROP TABLE t")
        (exact, factor_hits, expr_only, factor_cases, exact_q, factor_q, notes) = kb_probe(
            probe, subject_expr, value, unit, n)
        out.append({
            "probe_id": pid, "purpose": purpose, "coltype": coltype, "literal": literal,
            "alias": alias, "pos": pos,
            "length": "OMITTED" if length is oracle.OMITTED else length,
            "unit": unit, "n_units": n,
            "stored_hex": None if value is None else value.hex().upper(),
            "subject_expr": subject_expr,
            "sql": [ddl, dml, subject, observer, OBS_SQL],
            "oracle": {"reads": want, "lengths": want_len},
            "live_8022": {"reads": [live[0][0], live[1][0]], "lengths": live[2]},
            "agree": [live[0][0], live[1][0]] == want and list(live[2]) == want_len,
            "kb_hits": exact,
            "kb_expression_only_hits": expr_only,
            "kb_exact_expression_query": exact_q,
            "kb_factor_hits": factor_hits,
            "kb_factor_hit_cases": factor_cases,
            "kb_factor_query": factor_q,
            "kb_notes": notes,
        })
    return out


def write_sql_repro(results, extended, instance_info):
    lines = ["# 05-02 SUBSTRING SQL 复现记录（fix-05 P0）", "",
             f"- 实例：MySQL {instance_info['version']}，skip_networking={instance_info['skip_networking']}，"
             f"私有 socket，构建 sha256 `{instance_info['build_sha256']}`",
             f"- 启动（UTC）：{instance_info['started_utc']}；清理：{instance_info['cleanup']}",
             "- 判据：checks/fix05_substring_oracle.py（手册 14.8 / 13.3.3），不读生成器 expected。",
             "", "## 一、9 条 #arg3=NULL 现有用例（按 CLI 分页取回的 SQL 原样复算）", ""]
    for r in results:
        if not any(rd["length"] is None for rd in r["reads"]):
            continue
        lines.append(f"### {r['case_id']}")
        lines.append("```sql")
        lines.append(f"CREATE TABLE t (b {r['coltype']}(5)"
                     + (" CHARACTER SET utf8mb4" if r["coltype"] == "VARCHAR" else "")
                     + ") ENGINE=InnoDB ROW_FORMAT=DYNAMIC;")
        lines.append(f"INSERT INTO t VALUES ({r['literal']});")
        for rd in r["reads"]:
            lines.append(f"{rd['sql']};")
        lines.append(f"{r['lengths']['sql']};")
        lines.append("DROP TABLE t;")
        lines.append("```")
        lines.append(f"- 模型期望：{[rd['oracle'] for rd in r['reads']]} / {r['lengths']['oracle']}")
        lines.append(f"- 8.0.22 实测：{[rd['live'] for rd in r['reads']]} / {r['lengths']['live']}")
        links = r["links"]
        if links["has_verified_support"]:
            got = "；".join(f"{st['claim_id']}@{st['step_id']}" for st in links["verified_support_steps"])
            lines.append(f"- 一致：{r['agree']}；已验证支持步骤：{got}")
        else:
            lines.append(f"- 一致：{r['agree']}；无已验证支持步骤（真实缺口，见 missing_reason）")
        lines.append("")
    lines += ["## 二、扩展语料（独立推导，用作「真实未覆盖」负例）", ""]
    for e in extended:
        lines.append(f"### {e['probe_id']} · {e['purpose']}")
        lines.append("```sql")
        for sql in e["sql"]:
            lines.append(sql + ";")
        lines.append("DROP TABLE t;")
        lines.append("```")
        lines.append(f"- 模型期望：{e['oracle']['reads']} / {e['oracle']['lengths']}")
        lines.append(f"- 8.0.22 实测：{e['live_8022']['reads']} / {e['live_8022']['lengths']}")
        lines.append(f"- 一致：{e['agree']}；知识库命中：{e['kb_hits']}")
        if e["kb_notes"]:
            lines.append(f"- 因子表达性：{'；'.join(e['kb_notes'])}")
        lines.append("")
    (OUT / "substring-sql-repro.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
