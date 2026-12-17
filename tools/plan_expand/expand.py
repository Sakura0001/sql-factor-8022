"""Deterministic plan expansion (B34).

    python3 -m tools.plan_expand.expand --package F-str-substring

The plugin is discovered by path (scenarios/8022/<package>/plugin.py) and must
expose build(conn, kit). The generated plan is frozen in plans/8022/<package>.json
with a denominator and shards of at most 32 cases.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter
from pathlib import Path

from lab.mysql8022 import casekit
from lab.mysql8022 import instance as I
from lab.mysql8022 import version as V

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "scenarios" / "8022"
PLANS = ROOT / "plans" / "8022"
MAX_SHARD = 32


def load_plugin(package):
    path = SCENARIOS / package / "plugin.py"
    if not path.is_file():
        raise SystemExit(f"缺少插件：{path}")
    spec = importlib.util.spec_from_file_location(f"scenario_{package.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "build"):
        raise SystemExit(f"插件缺少 build(conn, kit)：{path}")
    return module, path


def validate_cases(package, cases):
    seen = set()
    problems = []
    for case in cases:
        cid = case.get("case_id")
        if not cid or not cid.startswith(f"cas.{package}."):
            problems.append(f"case_id 不合法：{cid}")
        if cid in seen:
            problems.append(f"重复 case_id：{cid}")
        seen.add(cid)
        if not case.get("steps"):
            problems.append(f"{cid} 没有步骤")
        for step in case["steps"]:
            if "sql" not in step:
                problems.append(f"{cid} 存在缺少 sql 的步骤")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--package", required=True)
    parser.add_argument("--basedir", default=None)
    args = parser.parse_args(argv)

    module, plugin_path = load_plugin(args.package)
    inst = I.Instance(basedir=args.basedir)
    try:
        inst.initialize()
        inst.start()
        conn = inst.connect()
        from lab.mysql8022.integrity import QUALIFIED
        check = V.check_connection(conn, source_ok=inst.fingerprint["mysqld_sha256"] in QUALIFIED)
        if check["verdict"] != "target":
            print(json.dumps({"blocked": True, "check": check}, ensure_ascii=False, indent=2))
            return 3
        with conn.cursor() as cur:
            cur.execute("CREATE DATABASE IF NOT EXISTS kb_plan CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
            cur.execute("USE kb_plan")
        built = module.build(conn, casekit)
        conn.close()
        inventory = None
        generated_levels = None
        extra_factors = None
        if isinstance(built, dict):
            cases = built["cases"]
            inventory = built.get("inventory")
            generated_levels = built.get("generated_levels")
            extra_factors = built.get("extra_factors")
        else:
            cases = built
    finally:
        inst.cleanup()

    problems = validate_cases(args.package, cases)
    # fix-04 A03：当前计划的活动分歧必须声明目标步骤（或显式 pending/legacy 标记）。
    from lab.mysql8022.run import plan_conflict_defects
    problems = problems + plan_conflict_defects({"cases": cases})
    if problems:
        print("计划校验失败：")
        for p in problems[:40]:
            print(" -", p)
        return 2

    for case in cases:
        for index, step in enumerate(case.get("steps", []), 1):
            if step.get("requires") is None and not step.get("independent"):
                # 只读元数据观察（information_schema 查询）不依赖前一步是否成功：
                # 审计要求「必要的状态回查仍然执行」，且这类查询在表不存在时只返回空结果，不会级联报错。
                if step.get("phase") == "observe" and "information_schema" in (step.get("sql") or ""):
                    step["requires"] = []
                    step["independent"] = True
                else:
                    step["requires"] = [index - 1] if index > 1 else []
    cases = sorted(cases, key=lambda c: c["case_id"])
    for index, case in enumerate(cases, 1):
        case["seq"] = index
    shards = []
    for start in range(0, len(cases), MAX_SHARD):
        chunk = cases[start:start + MAX_SHARD]
        shards.append({"shard_id": f"shard-{start // MAX_SHARD + 1:04d}",
                       "case_ids": [c["case_id"] for c in chunk]})
    plan = {
        "schema": "plans/8022/1",
        "package": args.package,
        "target": "8.0.22",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "generator": {
            "plugin": str(plugin_path.relative_to(ROOT)),
            "plugin_sha256": hashlib.sha256(plugin_path.read_bytes()).hexdigest(),
            "basedir": inst.fingerprint["basedir"],
            "mysqld_sha256": inst.fingerprint["mysqld_sha256"],
            "tool": "tools/plan_expand/expand.py",
        },
        "denominator": {
            "planned_cases": len(cases),
            "by_expect": dict(Counter(c.get("expect", "success") for c in cases)),
            "by_scenario": dict(Counter(c["scenario_id"] for c in cases)),
            "shard_size": MAX_SHARD,
            "shards": len(shards),
        },
        "shards": shards,
        "inventory": inventory,
        "cases": cases,
    }
    if extra_factors:
        # 手写插件可以把实际用到的原子因子定义交给展开器写入 catalog（生成物），
        # 避免直接手改 catalog 或让插件写文件。
        catalog_path = ROOT / "catalog" / "8022" / f"{args.package}.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        existing = {f["factor_id"]: f for f in catalog.get("factors", [])}
        for factor in extra_factors:
            if factor["factor_id"] in existing:
                known = {l["level_id"] for l in existing[factor["factor_id"]].get("levels", [])}
                for level in factor.get("levels", []):
                    if level["level_id"] not in known:
                        existing[factor["factor_id"]].setdefault("levels", []).append(level)
            else:
                catalog.setdefault("factors", []).append(factor)
        catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
        plan["extra_factors"] = [f["factor_id"] for f in extra_factors]
    if generated_levels:
        catalog_path = ROOT / "catalog" / "8022" / f"{args.package}.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        for factor in catalog["factors"]:
            extra = generated_levels.get(factor["factor_id"])
            if extra:
                factor["generated_levels"] = extra
        catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        plan["generated_levels"] = {k: len(v) for k, v in generated_levels.items()}
    PLANS.mkdir(parents=True, exist_ok=True)
    out = PLANS / f"{args.package}.json"
    if out.exists():
        old = json.loads(out.read_text(encoding="utf-8"))
        if dict(plan, generated_utc=old.get("generated_utc")) == old:
            plan = old
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"package": args.package, "planned_cases": len(cases),
                      "shards": len(shards), "by_expect": plan["denominator"]["by_expect"],
                      "plan": str(out.relative_to(ROOT))}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
