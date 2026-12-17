"""fix-04 D02 验收：真实差分（退出码即结论）。

    python3 -B -m checks.fix04_id_map_check

  1. fix-03 回放必须复现审计口径：新增 161、删除 0、保留 ID 字段变化 758，
     T-type-binary 120→161、T-type-varbinary 121→169；
  2. fix-04 自身差分必须非空且与实际改动一致（新增 2 例 = T-binary-varwidth 诊断用例，
     变化集中在 5 个包）；
  3. 两端不得无意取到同一批运行：计划已变但未重新执行的包必须被报错；
  4. 被替代关系必须出现在差分里。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "reviews" / "fix-04" / "D"


def main() -> int:
    failures = []
    replay = json.loads((D / "id-map-fix03-replay.json").read_text(encoding="utf-8"))
    t = replay["totals"]
    if (t["added"], t["removed"], t["changed"]) != (161, 0, 758):
        failures.append(f"fix-03 回放应为 161/0/758，实际 {t['added']}/{t['removed']}/{t['changed']}")
    b = replay["packages"].get("T-type-binary", {})
    v = replay["packages"].get("T-type-varbinary", {})
    if (b.get("old_count"), b.get("new_count")) != (120, 161):
        failures.append(f"T-type-binary 应为 120→161，实际 {b.get('old_count')}→{b.get('new_count')}")
    if (v.get("old_count"), v.get("new_count")) != (121, 169):
        failures.append(f"T-type-varbinary 应为 121→169，实际 {v.get('old_count')}→{v.get('new_count')}")
    if replay.get("errors"):
        failures.append(f"fix-03 回放存在错误：{replay['errors'][:3]}")

    own = json.loads((D / "id-map-fix04.json").read_text(encoding="utf-8"))
    if own.get("errors"):
        failures.append(f"fix-04 差分存在错误：{own['errors'][:3]}")
    changed_pkgs = {pkg for pkg, e in own["packages"].items()
                    if e["added"] or e["removed"] or e["changed"]}
    expect_pkgs = {"O-trigger-read-new-gen", "T-binary-varwidth", "T-type-binary",
                   "T-type-tinyint", "T-type-varbinary"}
    if changed_pkgs != expect_pkgs:
        failures.append(f"fix-04 改动包集合应为 {sorted(expect_pkgs)}，实际 {sorted(changed_pkgs)}")
    vw = own["packages"].get("T-binary-varwidth", {})
    if len(vw.get("added", [])) != 2:
        failures.append(f"T-binary-varwidth 应新增 2 例，实际 {len(vw.get('added', []))}")
    if own["totals"]["removed"]:
        failures.append("fix-04 不应删除任何 case_id")
    if not own["claims"]["superseded"]:
        failures.append("差分里缺少被替代关系")

    # 负例：计划已变但未重新执行必须报错（构造一个假基线指向旧运行）
    import subprocess
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="fix04-idmap-"))
    fake = json.loads((ROOT / "reviews/fix-04/A/baseline.json").read_text(encoding="utf-8"))
    fake["packages"]["T-type-binary"]["baseline_run"] = "run.T-type-binary.20261215T024210Z.5bf2"
    # 让「最新运行」也回到基线运行：只能通过 --new-from 指向同一基线实现
    (tmp / "baseline.json").write_text(json.dumps(fake, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "tools.fix03_id_map", "--old-from", str(tmp / "baseline.json"),
         "--new-from", str(tmp / "baseline.json"), "--out", str(tmp / "out.json")],
        cwd=str(ROOT), capture_output=True, text=True)
    out = json.loads((tmp / "out.json").read_text(encoding="utf-8")) if (tmp / "out.json").is_file() else {}
    if not out.get("errors"):
        failures.append("负例：计划已变但两端取到同一运行时应报错，实际没有报错")

    print(json.dumps({"checked": ["fix03_replay", "fix04_delta", "same_run_guard", "superseded"],
                      "failures": failures, "ok": not failures}, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
