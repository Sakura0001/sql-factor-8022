"""Author data-type packages from compact specs.

    python3 -m tools.type_author [--only NAME ...]

For every spec this writes
  catalog/8022/T-type-<name>.json          因子、等级与类型知识（可读 JSON）
  scenarios/8022/T-type-<name>/plugin.py   薄插件（读取自身 catalog 生成用例）
  claims/definitions/T-type-<name>.json    结论定义
The specs live in tools/type_specs/*.py and are the authoring source; the JSON
files under catalog/ are the knowledge that the rest of the project consumes.
"""
from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path

from tools.type_specs import contexts as ctxmod

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog" / "8022"
SCENARIOS = ROOT / "scenarios" / "8022"
CLAIM_DEFS = ROOT / "claims" / "definitions"

PLUGIN_TEMPLATE = '''"""{title}（由 tools/type_author.py 生成；知识在 catalog/8022/{package}.json）。"""
import json
from pathlib import Path

from lab.mysql8022 import typecases

PACKAGE = "{package}"
CATALOG = Path(__file__).resolve().parents[3] / "catalog" / "8022" / f"{{PACKAGE}}.json"


def build(conn, kit):
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    cases = typecases.build_type_cases(catalog, kit)
    from tools.type_specs import deep_registry
    return cases + deep_registry.deep_cases(PACKAGE, catalog, kit)
'''


def level(factor_id, slug, value, cls="enum", boundary=False, unit=None, note=""):
    ns, fslug = factor_id.split(".")[1], factor_id.split(".")[2]
    return {"level_id": f"lvl.{ns}.{fslug}.{slug}", "slug": slug, "value": value,
            "value_rule": None, "class": cls, "boundary": boundary, "unit": unit, "note": note}


def build_factors(package, spec):
    factors = []

    def add(suffix, name, unit, applicable, items, key="slug"):
        if not items:
            return
        fid = f"fac.{package}.{suffix}"
        levels = []
        for item in items:
            slug = item[key]
            value = item.get("sql") or item.get("literal") or item.get("note") or slug
            levels.append(level(fid, slug, value,
                                cls="boundary" if item.get("boundary") else "enum",
                                boundary=bool(item.get("boundary")), unit=unit,
                                note=item.get("note", "")))
        factors.append({
            "factor_id": fid, "name": name, "unit": unit, "value_type": "enum",
            "applicable_when": applicable, "value_rule": None, "levels_generated": False,
            "source": spec["type"].get("sources", []), "status": "candidate",
            "note": "", "levels": levels,
        })

    add("declaration", f"{spec['type']['name']} 声明形式", "none",
        f"{spec['type']['name']} 列的声明写法", spec.get("declarations", []))
    add("value", f"{spec['type']['name']} 写入值", spec["type"].get("value_unit", "none"),
        f"写入 {spec['type']['name']} 列的单个值", spec.get("value_samples", []))
    if spec.get("compare_samples"):
        add("compare", f"{spec['type']['name']} 比较与排序", "none",
            f"{spec['type']['name']} 的比较与排序", spec["compare_samples"])
    if spec.get("convert_samples"):
        add("conversion", f"{spec['type']['name']} 隐式转换", "none",
            f"写入 {spec['type']['name']} 时的隐式转换", spec["convert_samples"])
    if spec.get("special"):
        add("special", f"{spec['type']['name']} 特有行为", "none",
            f"{spec['type']['name']} 的类型特有行为", spec["special"])
    ctx_items = spec.get("contexts") or ctxmod.context_samples(spec)
    if ctx_items:
        add("context", f"{spec['type']['name']} 对象上下文", "none",
            f"{spec['type']['name']} 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性",
            ctx_items)
    return factors


def write_package(spec):
    package = spec["package"]
    factors = build_factors(package, spec)
    # 深度样板维度（TINYINT、BINARY、VARBINARY）由 tools/type_specs/deep_registry.py 统一提供
    from tools.type_specs import deep_registry
    factors = factors + deep_registry.deep_factors(package)
    catalog = {
        "schema": "catalog/8022/1",
        "package": package,
        "target": "8.0.22",
        "status": "candidate",
        "measured": {"state": "not_measured", "reason": "D 阶段只登记候选因子与取值"},
        "type": spec["type"],
        "declarations": spec.get("declarations", []),
        "value_samples": spec.get("value_samples", []),
        "compare_samples": spec.get("compare_samples", []),
        "convert_samples": spec.get("convert_samples", []),
        "special": spec.get("special", []),
        "contexts": spec.get("contexts") or ctxmod.context_samples(spec),
        "factors": factors,
        "constraints": spec.get("constraints", []),
        "notes": spec.get("notes", ""),
    }
    CATALOG.mkdir(parents=True, exist_ok=True)
    (CATALOG / f"{package}.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plugin_dir = SCENARIOS / package
    plugin_dir.mkdir(parents=True, exist_ok=True)
    (plugin_dir / "plugin.py").write_text(
        PLUGIN_TEMPLATE.format(package=package, title=spec["type"]["name"]), encoding="utf-8")
    source_claims = list(spec.get("claims", [])) + ctxmod.context_claims(package, spec)
    source_claims.extend(deep_registry.deep_claims(package))
    claims = []
    for c in source_claims:
        select = dict(c.get("select", {}))
        if "scenario" in select:
            select["scenario_id"] = f"scn.{package}.{select.pop('scenario')}"
        # 步骤级证据选择器（tools/claim_publish/publish.py 的 steps/1 契约）原样透传；
        # 允许在 SPECS 里写 "scenario" 简写，这里统一展开为完整 scenario_id。
        evidence = []
        for entry in c.get("evidence", []) or []:
            item = dict(entry)
            item["select"] = dict(entry.get("select", {}))
            if "scenario" in item["select"]:
                item["select"]["scenario_id"] = f"scn.{package}.{item['select'].pop('scenario')}"
            evidence.append(item)
        claims.append({
            "claim_id": f"clm.{package}.{c['slug']}",
            "statement": c["statement"],
            "conditions": c.get("conditions", {}),
            "status": c.get("status", "verified"),
            "independent_criterion": c.get("independent_criterion", True),
            "criterion_note": c.get("criterion", ""),
            "conflict_basis": c.get("conflict_basis"),
            "assertion_scope": c.get("assertion_scope"),
            "select": select,
            "evidence": evidence,
            "notes": c.get("notes", []),
            # fix-04 A05：被替代关系与适用版本必须透传到定义文件
            "superseded_by": c.get("superseded_by", []),
            "supersedes": c.get("supersedes", []),
            "historical": bool(c.get("historical")),
            "applicable_version": c.get("applicable_version"),
            "adjudication": c.get("adjudication"),
        })
    CLAIM_DEFS.mkdir(parents=True, exist_ok=True)
    (CLAIM_DEFS / f"{package}.json").write_text(
        json.dumps({"package": package, "claims": claims}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return package


def load_specs():
    specs = []
    for module in sorted(Path(__file__).parent.joinpath("type_specs").glob("*.py")):
        if module.name == "__init__.py":
            continue
        mod = importlib.import_module(f"tools.type_specs.{module.stem}")
        specs.extend(getattr(mod, "SPECS", []))
    return specs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args(argv)
    specs = load_specs()
    if args.only:
        specs = [s for s in specs if s["package"] in args.only or s["type"]["name"] in args.only]
    written = [write_package(s) for s in specs]
    print(json.dumps({"packages": len(written), "names": written}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
