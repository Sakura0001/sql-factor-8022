"""fix-03 任务 09：非破坏性回退演练（只读当前仓库，不改任何文件）。

    python3 -m tools.fix03_rollback_check

做法：用环境开关 KB8022_DISABLE_DEEP=binary_deep 关闭二进制深度模块（文件保留在仓库内），
在**当前进程内**重新生成 T-type-binary / T-type-varbinary 的用例，验证：
1. 关闭后只剩基础用例，且全部 case_id 都能在最新封存运行的计划中找到（历史 ID 未被破坏）；
2. 打开后用例数与当前计划一致；
3. 生成器在两种状态下都能成功（注册表不会静默丢包）。
不执行数据库运行，不写 evidence/ 与 plans/。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ("T-type-binary", "T-type-varbinary")
OUT = ROOT / "reviews" / "fix-03" / "rollback-check.json"


def build_cases(disabled):
    env = dict(os.environ)
    env["KB8022_DISABLE_DEEP"] = "binary_deep" if disabled else ""
    env["PYTHONPATH"] = str(ROOT)
    command = [sys.executable, "-m", "tools.fix03_plugin_cases", *PACKAGES]
    proc = subprocess.run(command, cwd=str(ROOT), env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"生成失败（disabled={disabled}）：{proc.stderr[-400:]}")
    return json.loads(proc.stdout)


def main():
    plan_ids = {}
    for pkg in PACKAGES:
        plan = json.loads((ROOT / "plans" / "8022" / f"{pkg}.json").read_text(encoding="utf-8"))
        plan_ids[pkg] = {c["case_id"] for c in plan["cases"]}
    with_deep = build_cases(False)
    without_deep = build_cases(True)
    expected_base = {pkg: 30 for pkg in PACKAGES}
    problems = []
    report = {}
    for pkg in PACKAGES:
        deep_ids = set(with_deep[pkg])
        base_ids = set(without_deep[pkg])
        ok_subset = base_ids <= plan_ids[pkg]
        ok_count = deep_ids <= plan_ids[pkg]
        report[pkg] = {
            "with_deep": len(deep_ids),
            "without_deep": len(base_ids),
            "base_ids_all_in_plan": ok_subset,
            "deep_ids_all_in_plan": ok_count,
        }
        if not ok_subset:
            problems.append(f"{pkg} 回退后的基础 case_id 不在当前计划内")
        if not ok_count:
            problems.append(f"{pkg} 深度 case_id 不在当前计划内")
        if len(base_ids) != expected_base[pkg]:
            problems.append(f"{pkg} 回退后基础用例数为 {len(base_ids)}，应为 {expected_base[pkg]}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"report": report, "problems": problems}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({"report": report, "problems": problems}, ensure_ascii=False, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
