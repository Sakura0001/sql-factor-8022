"""fix-03 任务 12：模型查询验收（只调用 lookup.py CLI 的独立消费测试）。

    python3 -m checks.fix03_query_acceptance          # 全部 10 题
    python3 -m checks.fix03_query_acceptance --only q05
    python3 -m checks.fix03_query_acceptance --no-write   # 不写 reviews/ 产物（仍会跑全部检查）

题目文件：checks/questions/fix03/qNN-*.json
产物：reviews/fix-03/batch2/q12-acceptance.json / q12-acceptance.md
     reviews/fix-03/batch2/q12-cli/<题号>-{hit,miss,extraN}.json（每条查询的原始 CLI 输出，总是保存）

每题验证：
1. 应命中查询：必须包含 must_include、不得包含 must_exclude、空/非空与 empty_reason 符合预期；
2. 不应命中查询：不得包含 must_exclude（通常就是应命中的目标用例），并给出可核对的缺口说明；
3. 分页稳定：同一查询 offset 0 / offset 2（limit 2）不重复，且与一次性结果的前 4 条一致；
4. 反向证据可达：命中的用例可以用 `lookup.py evidence --case-id` 取回带 SQL 与判定的步骤；
5. 结构化判据（binding_sets / step_facts / absent / present）用 CLI 输出或 `lookup.py coverage` 复核。

任一题任一检查失败 → 退出码非零。
本脚本只读索引，不执行数据库运行、计划展开、类型生成、索引重建、渲染或发布。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "checks" / "questions" / "fix03"
OUT = ROOT / "reviews" / "fix-03" / "batch2"
CLI_OUT = OUT / "q12-cli"
FULL_LIMIT = 200


def cli(args):
    """调用真实 CLI，返回 (退出码, JSON 负载或 None, 原始 stdout, stderr)。"""
    proc = subprocess.run([sys.executable, "lookup.py", *args, "--json"],
                          cwd=str(ROOT), capture_output=True, text=True)
    payload = None
    if proc.returncode == 0 and proc.stdout.strip():
        try:
            payload = json.loads(proc.stdout)
        except ValueError:
            payload = None
    return proc.returncode, payload, proc.stdout, proc.stderr


def ids_of(payload):
    return [item.get("case_id") for item in (payload or {}).get("items", [])]


def atoms_args(side):
    """题目文件里的 args 不含子命令；统一补上 atoms。"""
    return ["atoms", *side.get("args", [])]


def command_text(args):
    return "python3 lookup.py " + " ".join(args)


def check(checks, name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})
    return bool(ok)


def run_side(side, label, checks, save):
    """运行一侧（应命中 / 不应命中 / 附加）查询并做通用断言。"""
    args = atoms_args(side)
    rc, payload, raw, err = cli(args + ["--limit", str(FULL_LIMIT)])
    if save is not None:
        save.write_text(raw if raw else json.dumps({"stderr": err}, ensure_ascii=False), encoding="utf8")
    result = {"command": command_text(args), "exit_code": rc,
              "count": (payload or {}).get("count"), "ids": ids_of(payload),
              "gap": (payload or {}).get("gap"), "payload": payload}
    check(checks, f"{label}：CLI 退出码为 0", rc == 0, f"exit={rc} {err[:160]}")
    check(checks, f"{label}：返回可解析的 JSON", payload is not None)
    if payload is None:
        return result
    ids = result["ids"]
    check(checks, f"{label}：结果无重复", len(ids) == len(set(ids)), f"{len(ids)} 条")
    for cid in side.get("must_include", []):
        check(checks, f"{label}：应命中 {cid}", cid in ids, f"实际 {ids[:8]}")
    for cid in side.get("must_exclude", []):
        check(checks, f"{label}：不应命中 {cid}", cid not in ids, f"实际 {ids[:8]}")
    expect_empty = side.get("expect_empty")
    if expect_empty is not None:
        check(checks, f"{label}：空结果符合预期（expect_empty={expect_empty}）",
              (len(ids) == 0) == bool(expect_empty), f"count={len(ids)}")
    if side.get("all_conditions_have_candidates"):
        stats = []
        gap = payload.get("gap") or {}
        for key in ("conditions", "entity_conditions", "entity_groups"):
            stats += gap.get(key) or []
        zero = [s for s in stats if s.get("candidates") == 0]
        check(checks, f"{label}：每个条件单独都有候选（缺口来自组合而非缺数据）",
              stats and not zero, f"zero={zero[:3]}")
    reason = side.get("empty_reason_contains")
    if reason:
        actual = (payload.get("gap") or {}).get("empty_reason") or ""
        check(checks, f"{label}：缺口说明包含「{reason}」", reason in actual, actual[:200])
    return result


def paging_checks(args, checks, label):
    """同一查询 offset 0 / 2（limit 2）不重复，且与一次性结果一致。"""
    _, whole, _, _ = cli(args + ["--limit", str(FULL_LIMIT)])
    _, page0, _, _ = cli(args + ["--limit", "2", "--offset", "0"])
    _, page2, _, _ = cli(args + ["--limit", "2", "--offset", "2"])
    all_ids = ids_of(whole)
    ids0, ids2 = ids_of(page0), ids_of(page2)
    check(checks, f"{label}：分页 offset0/offset2 不重复",
          not (set(ids0) & set(ids2)), f"{ids0} / {ids2}")
    check(checks, f"{label}：分页拼接与一次性结果一致",
          ids0 + ids2 == all_ids[:4], f"{ids0 + ids2} vs {all_ids[:4]}")
    return {"offset0": ids0, "offset2": ids2, "whole_head": all_ids[:4]}


def reverse_evidence(question, hit_ids, checks):
    """命中的用例必须能反向取回步骤证据（SQL + 判定）。"""
    out = []
    for cid in question.get("reverse", {}).get("case_ids", hit_ids[:2]):
        rc, payload, _, err = cli(["evidence", "--case-id", cid, "--limit", "100"])
        steps = (payload or {}).get("items", [])
        ok = rc == 0 and steps and all(s.get("sql") and s.get("verdict") for s in steps)
        check(checks, f"反向证据：{cid} 可取回带 SQL 与判定的步骤", ok,
              f"steps={len(steps)} exit={rc} {err[:120]}")
        out.append({"case_id": cid, "steps": len(steps),
                    "executed": sum(1 for s in steps if s.get("executed") == 1),
                    "skipped": sum(1 for s in steps if s.get("executed") == 0)})
    for claim_id in question.get("reverse", {}).get("claim_ids", []):
        rc, payload, _, err = cli(["evidence", "--claim-id", claim_id, "--limit", "100"])
        steps = (payload or {}).get("items", [])
        ok = rc == 0 and steps and all(s.get("step_id") for s in steps)
        check(checks, f"反向证据：结论 {claim_id} 可取回被引用步骤", ok,
              f"steps={len(steps)} exit={rc} {err[:120]}")
        out.append({"claim_id": claim_id, "steps": len(steps),
                    "uses": sorted({s.get("use") for s in steps})})
    return out


def coverage_count(case_id, factor_id, level_id, binding_role=None):
    args = ["coverage", "--case-id", case_id, "--factor-id", factor_id, "--level-id", level_id]
    if binding_role:
        args += ["--binding-role", binding_role]
    rc, payload, _, _ = cli(args + ["--limit", "5"])
    return rc, (payload or {}).get("count", 0) if payload else -1


def structural_checks(side, result, checks, label):
    """binding_sets / step_facts / absent / present：只用 CLI 输出或 coverage 复核。"""
    payload = result.get("payload") or {}
    items = payload.get("items", [])
    for spec in side.get("binding_sets", []):
        for item in items:
            matched = []
            for binding in item.get("matched_bindings", []):
                have = {(f["factor_id"], f["level_id"]) for f in binding.get("factors", [])}
                if all(tuple(pair) in have for pair in spec["factors"]):
                    matched.append(binding["binding_id"])
            name = spec.get("name", "组")
            check(checks, f"{label}：{item['case_id']} 存在满足「{name}」的绑定", bool(matched),
                  f"{matched}")
            if side.get("binding_sets_distinct") and matched:
                chosen = matched[0]
                for other in side.get("binding_sets", []):
                    if other is spec:
                        continue
                    others = [b["binding_id"] for b in item.get("matched_bindings", [])
                              if all(tuple(pair) in {(f["factor_id"], f["level_id"])
                                                    for f in b.get("factors", [])}
                                     for pair in other["factors"])]
                    check(checks,
                          f"{label}：{item['case_id']} 的「{name}」与「{other.get('name', '组')}」"
                          "落在不同绑定", chosen not in others, f"{chosen} vs {others}")
    for spec in side.get("step_facts", []):
        found = False
        for item in items:
            for step in item.get("steps", []):
                if not step["step_id"].endswith(spec["step_id_endswith"]):
                    continue
                if "errno" in spec and step.get("errno") != spec["errno"]:
                    continue
                if "phase" in spec and step.get("phase") != spec["phase"]:
                    continue
                if "rows_contains" in spec and spec["rows_contains"] not in json.dumps(
                        step.get("rows"), ensure_ascii=False):
                    continue
                if "expected_contains" in spec and spec["expected_contains"] not in json.dumps(
                        step.get("expected"), ensure_ascii=False):
                    continue
                if "diag_code" in spec and not any(
                        d["code"] == spec["diag_code"] for d in step.get("diagnostics", [])):
                    continue
                if "no_diag_level" in spec and any(
                        d["level"] == spec["no_diag_level"] for d in step.get("diagnostics", [])):
                    continue
                found = True
        check(checks, f"{label}：存在符合 {json.dumps(spec, ensure_ascii=False)} 的步骤", found)
    for spec in side.get("entity_refs", []):
        for item in items:
            ok = any(b["role"] == spec["role"] and b["entity_ref"] == spec["entity_ref"]
                     for b in item.get("matched_bindings", []))
            check(checks, f"{label}：{item['case_id']} 返回角色 {spec['role']} 的实体 "
                          f"{spec['entity_ref']}", ok,
                  f"{[(b['role'], b['entity_ref']) for b in item.get('matched_bindings', [])]}")
    for spec in side.get("claim_facts", []):
        for item in items:
            for claim in item.get("claims", []) or []:
                if spec.get("claim_id") and claim["claim_id"] != spec["claim_id"]:
                    continue
                ok = (claim.get("status") == spec.get("status")
                      and claim.get("version") == spec.get("version")
                      and bool(claim.get("run_id"))
                      and len(claim.get("steps", [])) >= spec.get("min_steps", 1))
                check(checks, f"{label}：结论 {claim['claim_id']} 状态/版本/步骤可定位", ok,
                      f"status={claim.get('status')} version={claim.get('version')} "
                      f"run_id={claim.get('run_id')} steps={len(claim.get('steps', []))}")
    for spec in side.get("absent", []):
        bad = []
        for cid in result["ids"]:
            rc, count = coverage_count(cid, spec["factor_id"], spec["level_id"],
                                       spec.get("binding_role"))
            if rc != 0 or count:
                bad.append((cid, count))
        check(checks, f"{label}：结果中没有任何用例带 {spec['level_id']}"
                      + (f"（角色 {spec['binding_role']}）" if spec.get("binding_role") else ""),
              not bad, f"{bad[:4]}")
    for spec in side.get("present", []):
        for cid in result["ids"]:
            rc, count = coverage_count(cid, spec["factor_id"], spec["level_id"],
                                       spec.get("binding_role"))
            check(checks, f"{label}：{cid} 带 {spec['level_id']}"
                          + (f"（角色 {spec['binding_role']}）" if spec.get("binding_role") else ""),
                  rc == 0 and count > 0, f"count={count}")


def describe_item(item):
    """把一条命中结果压成「复现 SQL + 实际结果」。"""
    steps = []
    for step in item.get("steps", []):
        steps.append({
            "step_id": step["step_id"], "seq": step["seq"], "phase": step["phase"],
            "sql": step["sql"], "expected": step.get("expected"),
            "errno": step.get("errno"), "verdict": step.get("verdict"),
            "executed": step.get("executed"),
            "rows": step.get("rows"),
            "diagnostics": step.get("diagnostics"),
        })
    return {
        "case_id": item["case_id"], "package": item.get("package"),
        "expect": item.get("expect"), "terminal_state": item.get("terminal_state"),
        "outcome": item.get("outcome"), "run_id": item.get("run_id"),
        "claim_ids": item.get("claim_ids"),
        "matched_bindings": [{"binding_id": b["binding_id"], "role": b["role"],
                              "entity_kind": b["entity_kind"], "entity_ref": b["entity_ref"],
                              "decl": b.get("decl"), "steps": b.get("steps"),
                              "factors": b.get("factors")}
                             for b in item.get("matched_bindings", [])],
        "step_matches": item.get("step_matches"),
        "steps": steps,
        "claims": item.get("claims"),
    }


def run_question(path, save_cli):
    question = json.loads(path.read_text(encoding="utf8"))
    qid = question["id"]
    checks = []
    if save_cli:
        CLI_OUT.mkdir(parents=True, exist_ok=True)
    hit = run_side(question["hit"], "应命中", checks,
                   (CLI_OUT / f"{qid}-hit.json") if save_cli else None)
    miss = run_side(question["miss"], "不应命中", checks,
                    (CLI_OUT / f"{qid}-miss.json") if save_cli else None)
    extras = []
    for index, side in enumerate(question.get("extra", []), start=1):
        result = run_side(side, f"附加{index}（{side.get('name', '')}）", checks,
                          (CLI_OUT / f"{qid}-extra{index}.json") if save_cli else None)
        structural_checks(side, result, checks, f"附加{index}")
        extras.append({"name": side.get("name", ""), "command": result["command"],
                       "count": result["count"], "ids": result["ids"],
                       "empty_reason": (result.get("gap") or {}).get("empty_reason")})
    structural_checks(question["hit"], hit, checks, "应命中")
    structural_checks(question["miss"], miss, checks, "不应命中")
    paging = paging_checks(atoms_args(question["hit"]), checks, "应命中分页")
    paging_miss = paging_checks(atoms_args(question["miss"]), checks, "不应命中分页")
    for index, side in enumerate(question.get("extra", []), start=1):
        paging_checks(atoms_args(side), checks, f"附加{index}分页")

    contrast = None
    if question.get("contrast"):
        spec = question["contrast"]
        a_args = ["atoms", *spec["a_args"]]
        b_args = ["atoms", *spec["b_args"]]
        _, a, _, _ = cli(a_args + ["--limit", str(FULL_LIMIT)])
        _, b, _, _ = cli(b_args + ["--limit", str(FULL_LIMIT)])
        ids_a, ids_b = set(ids_of(a)), set(ids_of(b))
        only_a = sorted(ids_a - ids_b)
        only_b = sorted(ids_b - ids_a)
        for cid in spec.get("a_minus_b_must_include", []):
            check(checks, f"对照：A−B 应包含 {cid}", cid in only_a, f"only_a={only_a[:6]}")
        for cid in spec.get("b_minus_a_must_include", []):
            check(checks, f"对照：B−A 应包含 {cid}", cid in only_b, f"only_b={only_b[:6]}")
        check(checks, "对照：两个查询结果确实不同", ids_a != ids_b,
              f"A={len(ids_a)} B={len(ids_b)}")
        contrast = {"a_command": command_text(a_args), "b_command": command_text(b_args),
                    "a_count": len(ids_a), "b_count": len(ids_b),
                    "a_minus_b": only_a, "b_minus_a": only_b,
                    "note": spec.get("note", "")}

    reverse = reverse_evidence(question, hit["ids"], checks)

    primary = None
    for item in (hit.get("payload") or {}).get("items", []):
        if item["case_id"] in question["hit"].get("must_include", []):
            primary = describe_item(item)
            break
    if primary is None and (hit.get("payload") or {}).get("items"):
        primary = describe_item((hit["payload"])["items"][0])

    failed = [c["check"] for c in checks if not c["ok"]]
    return {
        "id": qid,
        "title": question["title"],
        "intent": question.get("intent", ""),
        "ok": not failed,
        "failed": failed,
        "checks": checks,
        "hit": {"command": hit["command"], "count": hit["count"], "ids": hit["ids"],
                "gap": hit.get("gap")},
        "miss": {"command": miss["command"], "count": miss["count"], "ids": miss["ids"],
                 "empty_reason": (miss.get("gap") or {}).get("empty_reason"),
                 "gap": miss.get("gap")},
        "extras": extras,
        "contrast": contrast,
        "paging": paging,
        "paging_miss": paging_miss,
        "reverse_evidence": reverse,
        "primary": primary,
        "exclusion_basis": question.get("exclusion_basis", ""),
        "cannot_conclude": question.get("cannot_conclude", ""),
        "notes": question.get("notes", ""),
    }


def write_markdown(report, path):
    lines = ["# fix-03 任务 12 · 模型查询验收结果", "",
             f"- 题目数：{report['questions']}，通过：{report['passed']}，失败：{report['failed']}",
             f"- 索引：build/kb-8022.sqlite（只读）；脚本：checks/fix03_query_acceptance.py",
             f"- 退出码：{report['exit_code']}", ""]
    for q in report["results"]:
        lines.append(f"## {q['id']} {q['title']}")
        lines.append("")
        lines.append(f"- 结论：{'通过' if q['ok'] else '失败（' + '；'.join(q['failed']) + '）'}")
        lines.append(f"- 应命中查询：`{q['hit']['command']}`")
        lines.append(f"- 应命中 ID（{q['hit']['count']} 条）：{', '.join(q['hit']['ids']) or '（空）'}")
        lines.append(f"- 不应命中查询：`{q['miss']['command']}`")
        lines.append(f"- 不应命中结果（{q['miss']['count']} 条）：{', '.join(q['miss']['ids']) or '（空）'}"
                     + (f"；缺口说明：{q['miss']['empty_reason']}" if q['miss']['empty_reason'] else ""))
        lines.append(f"- 排除依据：{q['exclusion_basis']}")
        if q["contrast"]:
            c = q["contrast"]
            lines.append(f"- 对照：A={c['a_count']} 条、B={c['b_count']} 条；"
                         f"A−B={', '.join(c['a_minus_b']) or '（空）'}；"
                         f"B−A={', '.join(c['b_minus_a']) or '（空）'}。{c['note']}")
        for extra in q["extras"]:
            lines.append(f"- 附加（{extra['name']}）：`{extra['command']}` → "
                         f"{extra['count']} 条：{', '.join(extra['ids']) or '（空）'}")
        if q["primary"]:
            p = q["primary"]
            lines.append(f"- 复现 SQL（{p['case_id']}，run_id={p['run_id']}，终态={p['terminal_state']}）：")
            lines.append("")
            lines.append("```sql")
            for step in p["steps"]:
                if step["phase"] in ("reset", "cleanup"):
                    continue
                lines.append(f"-- {step['step_id']} [{step['phase']}] verdict={step['verdict']}"
                             f" errno={step['errno']}")
                lines.append((step["sql"] or "").rstrip(";") + ";")
            lines.append("```")
            lines.append("")
            lines.append("- 实际结果：")
            for step in p["steps"]:
                if step["phase"] in ("reset", "cleanup", "session"):
                    continue
                lines.append(f"  - `{step['step_id']}` errno={step['errno']} "
                             f"rows={json.dumps(step['rows'], ensure_ascii=False)} "
                             f"diagnostics={json.dumps(step['diagnostics'], ensure_ascii=False)}")
        lines.append(f"- 分页（应命中）：offset0={q['paging']['offset0']}，offset2={q['paging']['offset2']}，"
                     f"与一次性前 4 条一致={q['paging']['offset0'] + q['paging']['offset2'] == q['paging']['whole_head']}")
        lines.append(f"- 分页（不应命中）：offset0={q['paging_miss']['offset0']}，"
                     f"offset2={q['paging_miss']['offset2']}，"
                     f"与一次性前 4 条一致="
                     f"{q['paging_miss']['offset0'] + q['paging_miss']['offset2'] == q['paging_miss']['whole_head']}")
        lines.append(f"- 反向证据：{json.dumps(q['reverse_evidence'], ensure_ascii=False)}")
        lines.append(f"- 不能推出的结论：{q['cannot_conclude']}")
        if q["notes"]:
            lines.append(f"- 备注：{q['notes']}")
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", action="append", default=[], help="只跑指定题号，可重复，如 q05")
    parser.add_argument("--no-write", action="store_true", help="不写 reviews/ 产物")
    args = parser.parse_args()

    paths = sorted(QUESTIONS.glob("q*.json"))
    if args.only:
        paths = [p for p in paths if any(p.name.startswith(f"{qid}-") for qid in args.only)]
    if not paths:
        print("没有题目文件", file=sys.stderr)
        return 2

    results = [run_question(path, True) for path in paths]
    failed = [r["id"] for r in results if not r["ok"]]
    exit_code = 1 if failed else 0
    report = {
        "questions": len(results),
        "passed": len(results) - len(failed),
        "failed": len(failed),
        "failed_ids": failed,
        "exit_code": exit_code,
        "index": "build/kb-8022.sqlite",
        "results": results,
    }
    if not args.no_write:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "q12-acceptance.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        write_markdown(report, OUT / "q12-acceptance.md")
    for r in results:
        print(f"[{r['id']}] {'通过' if r['ok'] else '失败'} "
              f"命中 {r['hit']['count']} 条 / 反例 {r['miss']['count']} 条"
              + ("" if r["ok"] else " → " + "；".join(r["failed"][:4])))
    print(json.dumps({"questions": report["questions"], "passed": report["passed"],
                      "failed": failed, "exit_code": exit_code}, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
