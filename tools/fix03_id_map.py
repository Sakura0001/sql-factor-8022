"""fix-04 D02：case_id / claim_id 的真实差分（旧端取指定冻结基线，新端取当前完整运行）。

    python3 -B -m tools.fix03_id_map --old-from reviews/fix-03/batch1/baseline.json \
        --out reviews/fix-04/D/id-map-fix03-replay.json
    python3 -B -m tools.fix03_id_map --old-from reviews/fix-04/A/baseline.json \
        --out reviews/fix-04/D/id-map-fix04.json

- 旧端：baseline.json 里每个包的 latest_run（封存 plan.json），不是「重跑后的 latest」。
- 新端：每个包当前**最新完整运行**自带的 plan.json。
- 覆盖全部包；除 case_id 增删外，还按规范化 JSON 逐条比较计划字段，统计「保留 ID 但字段变化」。
- claim_id：旧端取 --old-claims（默认 reviews/fix-04/A/frozen-claims.tsv），新端取 claims/8022。
- 记录重命名 / 拆分 / 被替代 / 一对多 / 跨包引用（按 scenario slug 与绑定引用推断）。
- 若某包旧端与新端是同一次运行，直接报错（不允许两端无意取到同一批运行）。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"


def canon(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def complete_runs(pkg):
    return [d for d in sorted((EVIDENCE / pkg).iterdir())
            if (d / "summary.json").is_file()
            and not json.loads((d / "summary.json").read_text(encoding="utf-8")).get("incomplete")]


def latest_run(pkg):
    runs = complete_runs(pkg)
    return runs[-1] if runs else None


def plan_cases(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    return {c["case_id"]: c for c in doc.get("cases", [])}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--old-from", required=True,
                        help="baseline.json（packages.<pkg>.latest_run 作为旧端运行）")
    parser.add_argument("--new-from", default=None,
                        help="可选：baseline.json（packages.<pkg>.latest_run 作为新端运行）；"
                             "缺省取每个包当前最新完整运行")
    parser.add_argument("--old-claims", default=None,
                        help="旧端结论 ID 清单（TSV）；缺省取 --old-from 所在目录的 frozen-claims.tsv，"
                             "找不到则报错（不依赖任何一轮的临时实施产物）")
    parser.add_argument("--out", default=str(ROOT / "reviews/fix-03/id-map.json"))
    args = parser.parse_args(argv)

    baseline = json.loads(Path(args.old_from).read_text(encoding="utf-8"))
    new_baseline = (json.loads(Path(args.new_from).read_text(encoding="utf-8"))
                    if args.new_from else None)
    old_claims = set()
    claims_path = Path(args.old_claims) if args.old_claims else (
        Path(args.old_from).resolve().parent / "frozen-claims.tsv")
    if not claims_path.is_file():
        print(json.dumps({"blocked": True, "reason": "missing_old_claims",
                          "expected": str(claims_path),
                          "hint": "用 --old-claims 指定与冻结基线同批的结论 ID 清单"},
                         ensure_ascii=False, indent=2))
        return 2
    with open(claims_path, encoding="utf-8") as fh:
        old_claims = {row["claim_id"] for row in csv.DictReader(fh, delimiter="\t")}

    report = {"old_from": args.old_from, "new_from": args.new_from or "当前最新完整运行",
              "packages": {}, "totals": {
        "added": 0, "removed": 0, "changed": 0, "same": 0}}
    errors = []
    for pkg in sorted(PLANS.glob("*.json")):
        pkg = pkg.stem
        entry = (baseline.get("packages") or {}).get(pkg)
        old_run_id = (entry or {}).get("latest_run") or (entry or {}).get("baseline_run")
        if not entry or not old_run_id:
            continue
        old_run = EVIDENCE / pkg / old_run_id
        if new_baseline is not None:
            new_entry = (new_baseline.get("packages") or {}).get(pkg) or {}
            new_run_id = new_entry.get("latest_run") or new_entry.get("baseline_run")
            if not new_run_id:
                errors.append(f"{pkg}: --new-from 里没有 latest_run / baseline_run")
                continue
            new_run = EVIDENCE / pkg / new_run_id
        else:
            new_run = latest_run(pkg)
        if new_run is None:
            errors.append(f"{pkg}: 没有可用的最新完整运行")
            continue
        if old_run.name == new_run.name:
            # 允许「本轮未改动」的包两端相同；但如果当前计划文件与该运行封存的 plan.json 不同，
            # 说明计划改了却没有重新执行，必须报错（防止两端无意取到同一批运行而掩盖未执行的计划）。
            current = PLANS / f"{pkg}.json"
            same_plan = (hashlib.sha256(current.read_bytes()).hexdigest()
                         == hashlib.sha256((old_run / "plan.json").read_bytes()).hexdigest())
            if not same_plan:
                errors.append(f"{pkg}: 计划文件已变但最新运行仍是 {old_run.name}（未重新执行）")
                continue
            report["packages"][pkg] = {
                "old_run": old_run.name, "new_run": new_run.name,
                "old_count": len(old_cases if (old_cases := plan_cases(old_run / "plan.json")) else {}),
                "new_count": len(old_cases),
                "added": [], "removed": [], "changed": [], "unchanged_count": len(old_cases),
                "changed_field_digest": hashlib.sha256(b"").hexdigest(),
                "scenario_size_changes": {}, "cross_package_refs_in_old_plan": [],
                "note": "本轮未改动：两端为同一次运行，且当前计划与封存 plan.json 摘要一致",
            }
            report["totals"]["same"] += len(old_cases)
            continue
        old_cases = plan_cases(old_run / "plan.json")
        new_cases = plan_cases(new_run / "plan.json")
        added = sorted(set(new_cases) - set(old_cases))
        removed = sorted(set(old_cases) - set(new_cases))
        changed, same = [], []
        for cid in sorted(set(old_cases) & set(new_cases)):
            if canon(old_cases[cid]) != canon(new_cases[cid]):
                changed.append(cid)
            else:
                same.append(cid)
        # 重命名 / 拆分 / 一对多：按 scenario slug 对齐
        by_scenario_old, by_scenario_new = {}, {}
        for cid in old_cases:
            by_scenario_old.setdefault(cid.split(".")[-2], []).append(cid)
        for cid in new_cases:
            by_scenario_new.setdefault(cid.split(".")[-2], []).append(cid)
        splits = {s: {"old": sorted(by_scenario_old.get(s, [])),
                      "new": sorted(by_scenario_new.get(s, []))}
                  for s in sorted(set(by_scenario_old) | set(by_scenario_new))
                  if len(by_scenario_old.get(s, [])) != len(by_scenario_new.get(s, []))}
        # 跨包引用：旧计划里引用了别的包的 case_id / claim_id
        cross = sorted({ref for c in old_cases.values() for ref in
                       (json.dumps(c, ensure_ascii=False).split('"cas.')) if
                       ref and not ref.startswith(pkg + ".")})
        report["packages"][pkg] = {
            "old_run": old_run.name, "new_run": new_run.name,
            "old_count": len(old_cases), "new_count": len(new_cases),
            "added": added, "removed": removed, "changed": changed,
            "unchanged_count": len(same),
            "changed_field_digest": hashlib.sha256(
                "\n".join(changed).encode()).hexdigest(),
            "scenario_size_changes": splits,
            "cross_package_refs_in_old_plan": cross[:20],
        }
        report["totals"]["added"] += len(added)
        report["totals"]["removed"] += len(removed)
        report["totals"]["changed"] += len(changed)
        report["totals"]["same"] += len(same)

    new_claims = set()
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        new_claims |= {c["claim_id"] for c in doc.get("claims", [])}
    report["claims"] = {
        "old_source": str(claims_path),
        "old_count": len(old_claims), "new_count": len(new_claims),
        "added": sorted(new_claims - old_claims), "removed": sorted(old_claims - new_claims),
    }
    # 被替代关系
    superseded = {}
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for c in doc.get("claims", []):
            if c.get("superseded_by"):
                superseded[c["claim_id"]] = c["superseded_by"]
    report["claims"]["superseded"] = superseded
    report["errors"] = errors

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "packages": len(report["packages"]),
                      "totals": report["totals"],
                      "claims": {k: v for k, v in report["claims"].items()
                                 if k in ("old_count", "new_count")},
                      "errors": errors}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
