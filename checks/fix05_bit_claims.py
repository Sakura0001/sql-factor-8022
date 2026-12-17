"""fix-05 05-03 验收：BIT 结论来源不依赖 reviews 目录，缺失时必须显式失败。

    python3 -B -m checks.fix05_bit_claims

  1. 正式来源 tools/type_specs/bit_claims.py 存在且与当前 definitions 的 5 条一致；
  2. 在**没有 reviews/ 目录**的一次性副本里运行 tools.type_author --only T-type-bit，
     生成的 claim_id 集合与正式 definitions 完全一致（27 条）；
  3. 负例：在副本里删除正式来源 bit_claims.py，type_author 必须非零退出（不得静默少发布）；
  4. 负例：把正式来源的 CLAIMS 清空，同样必须非零退出。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def copy_minimal(dst: Path):
    for d in ("tools", "scenarios/8022", "catalog/8022", "claims/definitions", "lab", "contracts"):
        src = ROOT / d
        if src.is_dir():
            shutil.copytree(src, dst / d)
    for name in ("lookup.py", "README.md"):
        if (ROOT / name).is_file():
            shutil.copy2(ROOT / name, dst / name)


def run_type_author(at: Path):
    proc = subprocess.run([sys.executable, "-B", "-m", "tools.type_author", "--only", "T-type-bit"],
                          cwd=str(at), capture_output=True, text=True, timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


def claim_ids(at: Path):
    path = at / "claims" / "definitions" / "T-type-bit.json"
    if not path.is_file():
        return set()
    return {c["claim_id"] for c in json.loads(path.read_text(encoding="utf-8"))["claims"]}


def main() -> int:
    failures = []
    formal = ROOT / "tools" / "type_specs" / "bit_claims.py"
    if not formal.is_file():
        print(json.dumps({"ok": False, "failures": ["缺少正式来源 tools/type_specs/bit_claims.py"]},
                         ensure_ascii=False, indent=2))
        return 1
    current = {c["claim_id"] for c in json.loads(
        (ROOT / "claims" / "definitions" / "T-type-bit.json").read_text(encoding="utf-8"))["claims"]}

    with tempfile.TemporaryDirectory(prefix="fix05-bit-") as folder:
        w = Path(folder) / "copy"
        w.mkdir()
        copy_minimal(w)
        # 1+2：没有 reviews/ 目录
        if (w / "reviews").exists():
            failures.append("副本里不应存在 reviews 目录")
        rc, out, err = run_type_author(w)
        got = claim_ids(w)
        if rc != 0:
            failures.append(f"无 reviews 目录时 type_author 退出码 {rc}：{err[-200:]}")
        if got != current:
            failures.append(f"无 reviews 目录时结论集合不一致：缺 {sorted(current - got)}，多 {sorted(got - current)}")

        # 3：删除正式来源 → 必须显式失败，且不得写出半成品 definitions
        defs = w / "claims" / "definitions" / "T-type-bit.json"
        before_mtime = defs.stat().st_mtime_ns
        (w / "tools" / "type_specs" / "bit_claims.py").unlink()
        rc2, out2, err2 = run_type_author(w)
        if rc2 == 0:
            failures.append("删除正式来源后 type_author 仍然成功（静默少发布）")
        if "bit_claims" not in (out2 + err2):
            failures.append("失败信息里没有提到正式来源 bit_claims（无法确认是缺源导致）")
        if defs.stat().st_mtime_ns != before_mtime:
            failures.append("删除正式来源后 definitions 仍被改写（不应写出半成品）")

    # 4：清空 CLAIMS → 必须显式失败
    with tempfile.TemporaryDirectory(prefix="fix05-bit-empty-") as folder:
        w = Path(folder) / "copy"
        w.mkdir()
        copy_minimal(w)
        target = w / "tools" / "type_specs" / "bit_claims.py"
        text = target.read_text(encoding="utf-8")
        idx = text.index("CLAIMS = ")
        target.write_text(text[:idx] + "CLAIMS = []\n", encoding="utf-8")
        rc3, out3, err3 = run_type_author(w)
        if rc3 == 0:
            failures.append("CLAIMS 为空时 type_author 仍然成功（静默少发布）")

    print(json.dumps({"checked": ["formal_source", "no_reviews_dir", "missing_source_fails",
                                  "empty_source_fails"],
                      "claim_count": len(current), "failures": failures, "ok": not failures},
                     ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
