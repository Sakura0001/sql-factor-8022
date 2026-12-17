"""fix-05 P0 · 05-02：SUBSTRING 发布后消费验收（正式源码，不依赖 reviews/ 或 handoff/ 下的临时脚本）。

    python3 -B -m checks.fix05_substring_check                 # 正常数据必须通过（退出码 0）
    python3 -B -m checks.fix05_substring_check --self-inject   # 错误注入：每种注入都必须被检出

验收对象是「发布后的当前真实知识状态」：
  * 报告 reviews/fix-05/P0/function-consumption.json（由 checks.fix05_substring_consumption 生成）；
  * 报告必须与**当前**索引一致（重新调用 lookup.py CLI 复核，不信任报告自述）；
  * 291 条用例都必须能查到「已验证支持步骤」（status=verified 且**实际可用用途**
    effective_use（缺省退回 use）=support、executed=1、verdict=match）；
  * 9 条 #arg3=NULL 用例必须指向 verified 命题、8.0.22 版本、具体 SQL 与实测 NULL；
  * 只有真正没有已验证支持步骤时才允许写 missing_reason；报告中不得再出现固定的「无引用」说明；
  * 26 条扩展语料仍必须是**真实未覆盖**的负例（重新执行其精确检索，必须 0 命中）。

环境变量：
  KB8022_INDEX        指向一次性索引副本（错误注入用）
  KB8022_FIX05_OUT    报告目录（默认 reviews/fix-05/P0）
  KB8022_FIX05_REPORT 直接指定报告文件

本脚本只读索引与报告，不执行数据库运行、计划展开、发布、索引重建、渲染或收尾。
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checks.fix05_substring_consumption import (  # noqa: E402
    PACKAGE, READ_RE, link_info, step_use, use_inconsistent,
)
from lab.mysql8022.integrity import QUALIFIED  # noqa: E402

OUT = Path(os.environ.get("KB8022_FIX05_OUT") or (ROOT / "reviews" / "fix-05" / "P0"))
REPORT = Path(os.environ.get("KB8022_FIX05_REPORT") or (OUT / "function-consumption.json"))
CONSUMER_MODULE = "checks/fix05_substring_consumption.py"
ORACLE_MODULE = "checks/fix05_substring_oracle.py"
FORBIDDEN_TEXT = ["无引用", "无结论关联（缺口）", "reviews/fix-04", "handoff/"]
ARG3_CASE = "cas.F-str-substring.ext-null-length-binary-5.2111"
ARG3_CLAIM = "clm.F-str-substring.null-length-returns-null"


class CheckError(RuntimeError):
    pass


def cli(args, index=None, timeout=180):
    env = dict(os.environ)
    if index is not None:
        env["KB8022_INDEX"] = str(index)
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "lookup.py"), *args, "--json"],
                          cwd=str(ROOT), capture_output=True, text=True, env=env, timeout=timeout)
    if proc.returncode != 0:
        raise CheckError(f"lookup.py 失败（exit={proc.returncode}）：{' '.join(args)}\n"
                         f"{proc.stderr[-400:]}")
    return json.loads(proc.stdout)


def rerun_recorded_query(text, index=None):
    """重新执行报告里记录的 CLI 命令（不信任报告里记录的命中数）。"""
    parts = shlex.split(text)
    if parts[:3] != ["python3", "-B", "lookup.py"]:
        raise CheckError(f"无法解析记录的命令：{text}")
    args = parts[3:]
    if "--json" not in args:
        args = args + ["--json"]
    return cli(args, index=index)


def fetch_all(index=None):
    items, pages, offset = [], [], 0
    while True:
        page = cli(["atoms", "--package", PACKAGE, "--terminal-state", "as_expected",
                    "--with-steps", "--with-claims", "--limit", "100", "--offset", str(offset)],
                   index=index)
        pages.append({"offset": offset, "count": len(page["items"]),
                      "truncated": page["truncated"]})
        items += page["items"]
        if not page["truncated"]:
            break
        offset = page["next_offset"]
    return items, pages, page["build"]


def read_steps_of(item):
    """该用例中「被测函数读步骤」（HEX(SUBSTRING/SUBSTR/MID(...))）。"""
    return [st for st in (item.get("steps") or [])
            if st.get("phase") == "read" and READ_RE.fullmatch(st.get("sql") or "")]


def all_null(step):
    rows = step.get("rows")
    return bool(rows) and all(cell.get("t") == "null" for cell in rows[0])


def validate(report_path=REPORT, index=None):
    """返回 (failures, notes, stats)。"""
    failures, notes, stats = [], [], {}
    report_path = Path(report_path)

    def check(ok, message):
        if not ok:
            failures.append(message)
        return ok

    # ---- 0. 用途解析口径自检（不依赖索引）----
    check(step_use({"use": "support"}) == "support", "用途解析：缺 effective_use 时应退回 use")
    check(step_use({"use": "support", "effective_use": "observe"}) == "observe",
          "用途解析：effective_use 必须优先于声明用途 use")
    check(step_use({"use": "support", "effective_use": None}) == "support",
          "用途解析：effective_use 为空时应退回 use")
    check(use_inconsistent({"use": "support", "effective_use": "observe"}) is True,
          "用途解析：use 与 effective_use 不一致时必须标记为矛盾")
    check(use_inconsistent({"use": "support", "effective_use": "support"}) is False,
          "用途解析：两者一致时不得标记为矛盾")

    if not check(report_path.is_file(), f"缺少消费报告：{report_path}"):
        return failures, notes, stats
    raw = report_path.read_text(encoding="utf-8")
    report = json.loads(raw)

    # ---- A. 报告来源与自相矛盾文本 ----
    check(report.get("task") == "05-02", f"task 应为 05-02，实际 {report.get('task')!r}")
    check(report.get("package") == PACKAGE, "package 不是 F-str-substring")
    check(report.get("independent_model") is False, "independent_model 必须如实为 false")
    check(report.get("oracle", {}).get("module") == ORACLE_MODULE,
          f"判据模块必须是正式源码 {ORACLE_MODULE}，实际 {report.get('oracle', {}).get('module')!r}")
    check((ROOT / ORACLE_MODULE).is_file(), f"缺少正式判据模块 {ORACLE_MODULE}")
    check((ROOT / CONSUMER_MODULE).is_file(), f"缺少正式消费程序 {CONSUMER_MODULE}")
    for word in FORBIDDEN_TEXT:
        check(word not in raw, f"报告仍含被禁止的文本 {word!r}（旧版固定「无引用」说明或临时脚本依赖）")
    for key in ("json", "sql"):
        art = report.get("artifacts", {}).get(key)
        check(bool(art) and Path(art).is_file(), f"artifacts.{key} 指向的文件不存在：{art!r}")

    # ---- B/C. 取回当前索引样本，并核对报告对应当前索引 ----
    items, pages, live_build = fetch_all(index=index)
    rep_build = report.get("index_build", {})
    check(rep_build.get("runs") == live_build.get("runs"),
          f"报告的运行编号与当前索引不一致：报告 {rep_build.get('runs')} / 当前 {live_build.get('runs')}")
    check(rep_build.get("version") == live_build.get("version") == "8.0.22",
          "索引版本不是 8.0.22")
    check(rep_build.get("build_sha256") == live_build.get("build_sha256"),
          "索引构建指纹与当前索引不一致")
    check(live_build.get("build_sha256") in QUALIFIED, "当前索引构建未通过核验")

    # ---- C. 逐用例：当前有效结论必须含已验证支持步骤 ----
    check(len(items) == 291 and len({i["case_id"] for i in items}) == 291,
          f"CLI 取回样本不是 291 条唯一用例（实际 {len(items)}）")
    check(pages[-1]["truncated"] is False, "分页末尾仍标记截断")
    live_links = {i["case_id"]: link_info(i) for i in items}
    inconsistent = [(cid, st) for cid, l in live_links.items()
                    for st in l["inconsistent_use_steps"]]
    check(not inconsistent,
          f"以下链接的声明用途与实际可用用途自相矛盾（use ≠ effective_use），不得计为支持证据："
          f"{inconsistent[:5]}{'…' if len(inconsistent) > 5 else ''}")
    no_support = sorted(cid for cid, l in live_links.items() if not l["has_verified_support"])
    check(not no_support,
          f"以下用例在当前索引中查不到已验证支持步骤（status=verified 且实际可用用途=support、"
          f"executed=1、verdict=match）：{no_support[:10]}{'…' if len(no_support) > 10 else ''}")
    stats["live_cases"] = len(items)
    stats["live_cases_with_verified_support"] = len(items) - len(no_support)

    # ---- D. 报告逐用例记录必须与当前索引一致，且 missing_reason 只在真缺口出现 ----
    rep_cases = {c["case_id"]: c for c in report.get("case_links", [])}
    check(len(rep_cases) == len(items),
          f"报告 case_links 条数 {len(rep_cases)} 与样本数 {len(items)} 不一致")
    for cid, live in live_links.items():
        rep = rep_cases.get(cid)
        if not check(rep is not None, f"报告缺少用例 {cid}"):
            continue
        check(sorted(rep.get("claim_ids", [])) == sorted(live["claim_ids"]),
              f"{cid} 的 claim_ids 与当前索引不一致")
        check(sorted(rep.get("matched_claim_ids", [])) == sorted(live["matched_claim_ids"]),
              f"{cid} 的 matched_claim_ids 与当前索引不一致")
        rep_steps = sorted((s["claim_id"], s["step_id"]) for s in rep.get("verified_support_steps", []))
        live_steps = sorted((s["claim_id"], s["step_id"]) for s in live["verified_support_steps"])
        check(rep_steps == live_steps, f"{cid} 的已验证支持步骤与当前索引不一致")
        if live["has_verified_support"]:
            check(rep.get("missing_reason") is None,
                  f"{cid} 已有已验证支持步骤，报告却仍写 missing_reason")
        else:
            check(rep.get("missing_reason") is not None,
                  f"{cid} 没有已验证支持步骤，报告却没有写 missing_reason")

    cov = report.get("claim_coverage", {})
    check(cov.get("cases") == len(items), "claim_coverage.cases 与样本数不一致")
    check(cov.get("cases_without_claim_ids") == 0, "仍有用例没有任何结论关联")
    check(cov.get("cases_with_verified_support") == len(items) - len(no_support),
          "claim_coverage.cases_with_verified_support 与当前索引不一致")
    check(sorted(cov.get("cases_without_verified_support", [])) == no_support,
          "claim_coverage.cases_without_verified_support 与当前索引不一致")

    # ---- E. #arg3=NULL 的 9 条：verified 命题 + 版本 + SQL + 实测 NULL ----
    probe = cli(["atoms", "--package", PACKAGE,
                 "--entity-cond", "subject-arg:function_param:#arg3=NULL",
                 "--with-claims", "--with-steps", "--limit", "50"], index=index)
    arg3_items = probe["items"]
    check(len(arg3_items) == 9, f"#arg3=NULL 用例应为 9 条，实际 {len(arg3_items)}")
    rep_arg3 = {a["case_id"]: a for a in report.get("arg3_null_cases", [])}
    check(len(rep_arg3) == 9, f"报告 arg3_null_cases 应为 9 条，实际 {len(rep_arg3)}")
    for item in arg3_items:
        cid = item["case_id"]
        links = link_info(item)
        check(links["has_verified_support"], f"{cid} 没有已验证支持步骤")
        verified = [c for c in links["claims"] if c["status"] == "verified"]
        check(verified, f"{cid} 没有 verified 结论")
        for c in verified:
            check(c["version"] == "8.0.22", f"{cid} 引用的 {c['claim_id']} 版本不是 8.0.22")
            check(c["build_sha256"] in QUALIFIED, f"{cid} 引用的 {c['claim_id']} 构建未通过核验")
            check("NULL" in (c["statement"] or ""),
                  f"{cid} 引用的 {c['claim_id']} 命题文本未提到 NULL")
        reads = read_steps_of(item)
        check(len(reads) == 2, f"{cid} 的被测读步骤应为 2 条，实际 {len(reads)}")
        support_ids = {s["step_id"] for s in links["verified_support_steps"]}
        for st in reads:
            check(st["step_id"] in support_ids,
                  f"{cid} 的读步骤 {st['step_id']} 未被任何已验证支持步骤覆盖")
            check(all_null(st), f"{cid} 的读步骤 {st['step_id']} 封存实测不是 SQL NULL")
        rep = rep_arg3.get(cid)
        if not check(rep is not None, f"报告缺少 #arg3=NULL 用例 {cid}"):
            continue
        check(rep.get("has_verified_support") is True, f"{cid} 报告未标记已验证支持步骤")
        check(rep.get("missing_reason") is None, f"{cid} 报告仍写 missing_reason")
        check(rep.get("live_all_null") is True, f"{cid} 本次实测不是全 NULL")
        check(all(v is None for v in rep.get("live", [])), f"{cid} 报告的实测值不是 NULL")
        check(all(v is None for v in rep.get("oracle", [])), f"{cid} 独立模型期望不是 NULL")
        check(rep.get("agree") is True, f"{cid} 独立模型与实测不一致")
        rep_verified = rep.get("verified_claims", [])
        check(rep_verified, f"{cid} 报告没有 verified 命题")
        for c in rep_verified:
            check(c.get("status") == "verified", f"{cid} 报告引用的 {c.get('claim_id')} 不是 verified")
            check(c.get("version") == "8.0.22", f"{cid} 报告引用的 {c.get('claim_id')} 版本不是 8.0.22")
            check(c.get("support_steps"), f"{cid} 报告引用的 {c.get('claim_id')} 没有支持步骤 SQL")
        null_steps = {s["step_id"] for s in rep.get("sealed_null_reads", [])}
        check({st["step_id"] for st in reads} <= null_steps,
              f"{cid} 报告未把两条读步骤登记为封存 NULL")
    stats["arg3_cases"] = len(arg3_items)

    # ---- F. 复算、封存复现与实例 ----
    recompute = report.get("recomputation", {})
    check(recompute.get("cases") == 291 and recompute.get("diverge") == 0,
          "独立模型复算存在与 8.0.22 实测不一致的用例")
    sealed = report.get("sealed_evidence_agreement", {})
    check(sealed.get("cases") == 291 and sealed.get("sealed_equals_live") == 291,
          "本次复算未完全复现封存证据")
    inst = report.get("live_instance", {})
    check(inst.get("version") == "8.0.22", "复算实例版本不是 8.0.22")
    check(inst.get("skip_networking") == 1 and inst.get("socket_is_private") is True,
          "复算实例未使用私有 socket / 未关闭网络")
    check(inst.get("build_sha256") in QUALIFIED, "复算实例构建未通过核验")

    # ---- G. 扩展语料必须是真实未覆盖负例（重新检索，不信任报告里的命中数） ----
    ext = report.get("extended_corpus", [])
    check(len(ext) == 26, f"扩展语料应为 26 条，实际 {len(ext)}")
    for e in ext:
        check(e.get("agree") is True, f"扩展探针 {e.get('probe_id')} 与独立模型不一致")
        check(e.get("kb_hits") == 0,
              f"扩展探针 {e.get('probe_id')} 已被知识库覆盖，不能再当负例")
        again = rerun_recorded_query(e["kb_exact_expression_query"], index=index)
        check(again["gap"]["intersection"] == 0,
              f"扩展探针 {e.get('probe_id')} 重新检索命中 {again['gap']['intersection']} 条，"
              f"已不再是真实缺口")
    gaps = report.get("gaps", [])
    check(sorted(g["probe_id"] for g in gaps) == sorted(e["probe_id"] for e in ext),
          "gaps 列表与扩展语料不一致")

    # ---- H. 端到端链路示例 ----
    chain = report.get("chain_example", {})
    check(chain.get("step1_whitebox_function", {}).get("hits"),
          "链路示例缺少函数解析结果")
    step3 = chain.get("step3_multi_condition_intersection", {})
    if check(bool(step3.get("query")), "链路示例缺少多条件交集查询"):
        live3 = rerun_recorded_query(step3["query"], index=index)
        check(live3["gap"]["intersection"] == step3.get("intersection"),
              "链路示例的交集数与重新检索不一致")
        check(step3.get("intersection", 0) > 0, "链路示例的交集为空")
    step5 = chain.get("step5_claim_state", {})
    check(step5.get("has_verified_support") is True, "链路示例未指向已验证支持步骤")
    check(step5.get("missing_reason") is None, "链路示例仍写 missing_reason")
    check(any(c.get("version") == "8.0.22" and c.get("status") == "verified"
              for c in step5.get("verified_claims", [])),
          "链路示例没有 8.0.22 的 verified 命题")
    stats["extended_probes"] = len(ext)
    return failures, notes, stats


# --------------------------------------------------------------------------- 错误注入
NEW_LINK_COLUMNS = ["declared_use", "effective_use", "bucket",
                    "independent_criterion", "criterion_level", "effective_use_reason"]


def ensure_new_columns(con):
    """05-04 落地后 claim_links 会带新列；本函数只在**一次性副本**上补齐它们以便做兼容性负例。

    仅用于错误注入与兼容性验证：补齐的列一律由现有 use 派生（declared_use=effective_use=use），
    不代表 05-04 的真实裁决结果，也不写入正式索引。
    """
    have = {r[1] for r in con.execute("PRAGMA table_info(claim_links)")}
    emulated = []
    for col in NEW_LINK_COLUMNS:
        if col not in have:
            con.execute(f"ALTER TABLE claim_links ADD COLUMN {col} TEXT")
            emulated.append(col)
    if emulated:
        con.execute("UPDATE claim_links SET declared_use = coalesce(declared_use, use), "
                    "effective_use = coalesce(effective_use, use)")
    con.commit()
    return emulated


INDEX_MUTATIONS = {
    "drop-link": ("DELETE FROM claim_links WHERE case_id=?", (ARG3_CASE,)),
    "unverify-claim": ("UPDATE claims SET status='observed' WHERE claim_id=?", (ARG3_CLAIM,)),
    # 支持步骤的实际判定被改成 observed（claim_details 取 coalesce(e.verdict, s.verdict)）
    "verdict-flip": ("UPDATE claim_step_evidence SET verdict='observed' "
                     "WHERE case_id=? AND use='support'", (ARG3_CASE,)),
    # 支持步骤被标记为未执行
    "executed-flip": ("UPDATE claim_step_evidence SET executed=0 "
                      "WHERE case_id=? AND use='support'", (ARG3_CASE,)),
    "null-tamper": ("UPDATE steps SET rows_json=? WHERE step_id=?",
                    ('[[{"t":"str","v":"41"}]]', ARG3_CASE + ".s03")),
    # 05-04 落地后的口径：声明用途仍是 support，但实际可用用途变成 observe
    "effective-use-observe": ("UPDATE claim_links SET effective_use='observe' "
                              "WHERE case_id=? AND use='support'", (ARG3_CASE,)),
}

REPORT_MUTATIONS = {
    "report-fabricated-missing": lambda rep: rep["case_links"][0].update(
        {"missing_reason": {"reason": "无引用"}}),
    "report-stale-build": lambda rep: rep["index_build"].update(
        {"runs": ["run.F-str-substring.19990101T000000Z.dead"]}),
    "report-wrong-claim": lambda rep: rep["case_links"][0].update(
        {"matched_claim_ids": ["clm.F-str-substring.does-not-exist"]}),
}


def mutated_index(tmp, sql, params):
    src = Path(os.environ.get("KB8022_INDEX") or (ROOT / "build" / "kb-8022.sqlite"))
    dst = Path(tmp) / "kb-mutated.sqlite"
    shutil.copyfile(src, dst)
    con = sqlite3.connect(str(dst))
    emulated = ensure_new_columns(con)
    con.execute(sql, params)
    con.commit()
    con.close()
    return dst, emulated


def self_inject():
    """每种注入都必须在一次性副本上被检出；全部检出才返回 0。"""
    results = []
    baseline_failures, _, _ = validate()
    results.append({"mode": "baseline", "detected": bool(baseline_failures),
                    "failures": baseline_failures[:3]})
    for mode, (sql, params) in INDEX_MUTATIONS.items():
        with tempfile.TemporaryDirectory(prefix="fix05-inject-") as tmp:
            index, emulated = mutated_index(tmp, sql, params)
            out = Path(tmp) / "out"
            out.mkdir()
            env = dict(os.environ, KB8022_INDEX=str(index), KB8022_FIX05_OUT=str(out))
            proc = subprocess.run([sys.executable, "-B", "-m", "checks.fix05_substring_consumption"],
                                  cwd=str(ROOT), capture_output=True, text=True, env=env, timeout=1800)
            report = out / "function-consumption.json"
            if not report.is_file():
                results.append({"mode": mode, "detected": True,
                                "detail": f"消费程序未产出报告（exit={proc.returncode}）",
                                "stderr": proc.stderr[-300:]})
                continue
            failures, _, _ = validate(report_path=report, index=index)
            results.append({"mode": mode, "consumer_exit": proc.returncode,
                            "schema_emulated_columns": emulated,
                            "detected": bool(failures), "failures": failures[:3]})
    for mode, mutate in REPORT_MUTATIONS.items():
        with tempfile.TemporaryDirectory(prefix="fix05-inject-") as tmp:
            rep = json.loads(Path(REPORT).read_text(encoding="utf-8"))
            mutate(rep)
            path = Path(tmp) / "function-consumption.json"
            path.write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
            failures, _, _ = validate(report_path=path)
            results.append({"mode": mode, "detected": bool(failures), "failures": failures[:3]})
    undetected = [r["mode"] for r in results
                  if (r["mode"] == "baseline" and r["detected"])
                  or (r["mode"] != "baseline" and not r["detected"])]
    return results, undetected


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-inject", action="store_true", help="在一次性副本上做错误注入并要求全部检出")
    args = ap.parse_args()
    if args.self_inject:
        results, undetected = self_inject()
        print(json.dumps({"self_inject": results, "undetected": undetected},
                         ensure_ascii=False, indent=1))
        return 0 if not undetected else 1
    failures, notes, stats = validate()
    print(json.dumps({"task": "05-02", "report": str(REPORT), "stats": stats,
                      "failures": failures, "notes": notes}, ensure_ascii=False, indent=1))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
