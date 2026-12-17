"""fix-04 A05 验收：被替代的历史解释可查但不参与默认裁决（只调用 lookup.py CLI）。

    python3 -B -m checks.fix04_superseded_acceptance

检查两类 AFTER SET NEW 历史解释（BINARY .1076 / VARBINARY .1077）与其替代结论：
  1. 显式按 claim_id 查询仍能取回历史结论，并带 historical / applicable_version / superseded_by；
  2. 默认结论列表（claims --package … --status conflict）不含历史结论；
  3. --include-superseded 时历史结论重新出现；
  4. 用例级 --with-claims 默认不含历史结论，--include-superseded 时包含；
  5. 替代结论是 verified，且能取回 1362 的被拒步骤；
  6. 对应用例 expect=conflict、reason_code=conflict_target_confirmed、方向分歧为
     manual=success / adjudicated=rejected（BEFORE 正例与对象计数 0 由同包 .1901/.1902 覆盖）。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CASES = [
    ("T-type-binary", "cas.T-type-binary.trg-after-assign-new-conflict.1076",
     "clm.T-type-binary.deep-trg-after-assign-new-conflict",
     "clm.T-type-binary.deep-trg-assign-new-after-rejected",
     "fac.T-type-binary.deep-trigger=lvl.T-type-binary.deep-trigger.trg-after-assign-new-conflict"),
    ("T-type-varbinary", "cas.T-type-varbinary.trg-after-assign-new-conflict.1077",
     "clm.T-type-varbinary.deep-trg-after-assign-new-conflict",
     "clm.T-type-varbinary.deep-trg-assign-new-after-rejected",
     "fac.T-type-varbinary.deep-trigger=lvl.T-type-varbinary.deep-trigger.trg-after-assign-new-conflict"),
]


def cli(args):
    proc = subprocess.run([sys.executable, "-B", "lookup.py", *args, "--json"],
                          cwd=str(ROOT), capture_output=True, text=True)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stderr


def main() -> int:
    failures = []
    for package, case_id, legacy, replacement, case_cond in CASES:
        # 1 显式查询可追溯
        rc, payload, err = cli(["claims", "--claim-id", legacy])
        items = payload.get("items", [])
        if rc != 0 or not items:
            failures.append(f"{package}: 显式查询历史结论失败 exit={rc} {err[:120]}")
            continue
        item = items[0]
        if not item.get("historical") or replacement not in (item.get("superseded_by") or []):
            failures.append(f"{package}: 历史结论缺少 historical/superseded_by：{item}")
        if not item.get("applicable_version"):
            failures.append(f"{package}: 历史结论缺少 applicable_version")

        # 2 默认列表不含历史结论
        rc, payload, _ = cli(["claims", "--package", package, "--status", "conflict", "--limit", "200"])
        default_ids = {i["claim_id"] for i in payload.get("items", [])}
        if legacy in default_ids:
            failures.append(f"{package}: 默认结论列表仍包含已被替代的历史结论")
        if replacement not in default_ids and rc == 0:
            pass  # 替代结论状态为 verified，不在 conflict 列表里

        # 3 --include-superseded 时出现
        rc, payload, _ = cli(["claims", "--package", package, "--status", "conflict",
                              "--include-superseded", "--limit", "200"])
        with_ids = {i["claim_id"] for i in payload.get("items", [])}
        if legacy not in with_ids:
            failures.append(f"{package}: --include-superseded 时历史结论未出现")

        # 4 用例级 --with-claims 默认排除
        rc, payload, _ = cli(["atoms", "--case-cond", case_cond, "--with-claims", "--limit", "10"])
        case_items = payload.get("items", [])
        if not case_items or case_items[0]["case_id"] != case_id:
            failures.append(f"{package}: 用例条件未命中 {case_id}")
        else:
            claim_ids = {c["claim_id"] for c in case_items[0].get("claims", [])}
            if legacy in claim_ids:
                failures.append(f"{package}: 用例默认关联仍包含已被替代的历史结论")
            superseded_here = case_items[0].get("superseded_claims") or []
            if legacy not in {x["claim_id"] for x in superseded_here}:
                failures.append(f"{package}: 用例没有暴露 superseded_claims（默认排除后必须能追溯）")
            elif replacement not in superseded_here[0]["superseded_by"]:
                failures.append(f"{package}: superseded_claims 未指向替代结论")
        rc, payload, _ = cli(["atoms", "--case-cond", case_cond, "--with-claims",
                              "--include-superseded", "--limit", "10"])
        claim_ids = {c["claim_id"] for c in (payload.get("items") or [{}])[0].get("claims", [])}
        if legacy not in claim_ids:
            failures.append(f"{package}: --include-superseded 时用例关联未包含历史结论")

        # 5 替代结论 verified 且可取回 1362 步骤
        rc, payload, _ = cli(["claims", "--claim-id", replacement])
        rep = (payload.get("items") or [{}])[0]
        if rep.get("status") != "verified":
            failures.append(f"{package}: 替代结论状态为 {rep.get('status')}，应为 verified")
        if legacy not in (rep.get("supersedes") or []):
            failures.append(f"{package}: 替代结论没有 supersedes 指向历史结论")
        # 替代结论覆盖的是同包 .1902（AFTER 创建被拒 1362 + 对象计数 0 + 普通写入 + 最终字节）
        rc2, payload2, _ = cli(["atoms", "--case-cond", case_cond.replace(
            "trg-after-assign-new-conflict", "trg-assign-new-after-rejected"),
            "--with-claims", "--limit", "10"])
        rep_cases = [i["case_id"] for i in payload2.get("items", [])]
        if not rep_cases:
            failures.append(f"{package}: 替代结论对应的 .1902 用例未取回")
        else:
            rep_claims = {c["claim_id"] for c in payload2["items"][0].get("claims", [])}
            if replacement not in rep_claims:
                failures.append(f"{package}: .1902 用例未关联替代结论")
        rc, payload, _ = cli(["evidence", "--claim-id", replacement, "--limit", "50"])
        errnos = {s.get("errno") for s in payload.get("items", [])}
        if 1362 not in errnos:
            failures.append(f"{package}: 替代结论的证据里没有 1362 步骤（实际 {sorted(x for x in errnos if x)}）")

        # 6 用例本身的方向分歧与原因码
        rc, payload, _ = cli(["case", case_id])
        result = (payload.get("items") or [{}])[0].get("results", [{}])[0]
        if result.get("expect") != "conflict":
            failures.append(f"{package}: 用例 expect={result.get('expect')}，应为 conflict")
        if result.get("reason_code") != "conflict_target_confirmed":
            failures.append(f"{package}: reason_code={result.get('reason_code')}")
        divergence = json.loads(result.get("divergence_json") or "null")
        if divergence != {"manual_side": "success", "adjudicated_side": "rejected"}:
            failures.append(f"{package}: direction_divergence={divergence}")

        # 7 fix-05 05-05：claim_ids 语义（默认只含当前有效，历史单列并标注状态）
        rc, payload, err = cli(["atoms", "--case-cond", case_cond, "--limit", "10"])
        item = (payload.get("items") or [{}])[0]
        if rc != 0 or item.get("case_id") != case_id:
            failures.append(f"{package}: atoms 默认查询失败 exit={rc} {err[:120]}")
        else:
            if legacy in (item.get("claim_ids") or []):
                failures.append(f"{package}: atoms 默认 claim_ids 仍含历史结论 {legacy}")
            if legacy not in (item.get("historical_claim_ids") or []):
                failures.append(f"{package}: atoms 未单列 historical_claim_ids")
            state = (item.get("claim_id_status") or {}).get(legacy) or {}
            if state.get("state") != "superseded" or replacement not in (state.get("superseded_by") or []):
                failures.append(f"{package}: claim_id_status 未标注历史结论与替代关系：{state}")
            if item.get("claim_ids") != item.get("claim_ids_current"):
                failures.append(f"{package}: claim_ids 与 claim_ids_current 不一致")
            if not item.get("claim_ids_note"):
                failures.append(f"{package}: 缺少 claim_ids_note（防误用说明）")

        # 8 fix-05 05-05：coverage 默认分栏
        rc, payload, err = cli(["coverage", "--case-id", case_id])
        cov = (payload.get("items") or [{}])[0]
        if rc != 0 or cov.get("case_id") != case_id:
            failures.append(f"{package}: coverage 查询失败 exit={rc} {err[:120]}")
        else:
            if legacy in (cov.get("claim_ids") or "").split(","):
                failures.append(f"{package}: coverage 默认 claim_ids 仍含历史结论")
            if legacy not in (cov.get("historical_claim_ids") or "").split(","):
                failures.append(f"{package}: coverage 未单列 historical_claim_ids")
            if replacement not in (cov.get("historical_claim_replacements") or ""):
                failures.append(f"{package}: coverage 未给出历史结论的替代关系")

    # 9 fix-05 05-05：summary 必须给出 总数 / 当前 / 历史 与 conflict 分列
    rc, payload, err = cli(["summary"])
    totals = ((payload.get("items") or [{}])[0]).get("claim_totals") or {}
    if rc != 0 or not totals:
        failures.append(f"summary 缺少 claim_totals exit={rc} {err[:120]}")
    else:
        if totals.get("total") != (totals.get("current") or 0) + (totals.get("historical") or 0):
            failures.append(f"summary 总数不等于当前+历史：{totals}")
        if (totals.get("conflict_historical") or 0) < len(CASES):
            failures.append(f"summary conflict_historical 少于 {len(CASES)} 条历史解释：{totals}")

    print(json.dumps({"checked": ["explicit_lookup", "default_excludes", "include_superseded",
                                  "case_claims", "replacement_verified_1362", "divergence",
                                  "claim_ids_semantics", "coverage_split", "summary_totals"],
                      "failures": failures, "ok": not failures}, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
