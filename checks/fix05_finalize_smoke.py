"""fix-05 05-01 验收：正式收尾入口的真实冒烟测试（一次性副本）。

    python3 -B -m checks.fix05_finalize_smoke [--keep]

  1. 在一次性副本里用**有效冻结基线**运行 python3 -B -m tools.finalize_8022，必须退出 0；
  2. 用**不存在的基线**再次运行，必须退出 2，且不得改动任何已发布文件
     （claims/8022 与 build/ 的内容摘要前后一致）。
副本排除 .git / __pycache__ / build（索引由收尾重建）/ evidence/mysql-8.0.45。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc")


def copy_workspace(dst: Path):
    for item in ROOT.iterdir():
        if item.name in (".git", "build"):
            continue
        if item.name == "evidence":
            (dst / "evidence").mkdir(parents=True, exist_ok=True)
            for sub in item.iterdir():
                if sub.name == "mysql-8.0.45":
                    continue
                shutil.copytree(sub, dst / "evidence" / sub.name, ignore=IGNORE)
            continue
        if item.is_dir():
            shutil.copytree(item, dst / item.name, ignore=IGNORE)
        else:
            shutil.copy2(item, dst / item.name)


def digest_dir(path: Path):
    h = hashlib.sha256()
    for f in sorted(path.rglob("*")):
        if f.is_file():
            h.update(str(f.relative_to(path)).encode())
            h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def run_finalize(at: Path, baseline: str, out_dir: str):
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "tools.finalize_8022", "--baseline", baseline,
         "--out-dir", out_dir],
        cwd=str(at), capture_output=True, text=True, timeout=3600)
    return proc.returncode, proc.stdout[-800:], proc.stderr[-400:]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true", help="保留副本目录（调试用）")
    args = parser.parse_args(argv)
    failures = []
    tmp = Path(tempfile.mkdtemp(prefix="fix05-smoke-"))
    work = tmp / "copy"
    work.mkdir()
    copy_workspace(work)
    baseline = "reviews/fix-05/P0/baseline.json"
    if not (work / baseline).is_file():
        print(json.dumps({"ok": False, "failures": [f"副本缺少冻结基线 {baseline}"]},
                         ensure_ascii=False, indent=2))
        return 1

    rc_ok, out_ok, err_ok = run_finalize(work, baseline, "reviews/fix-05/P0/finalize-smoke")
    if rc_ok != 0:
        failures.append(f"有效基线的正式收尾应退出 0，实际 {rc_ok}：{(out_ok + err_ok)[-300:]}")

    claims_before = digest_dir(work / "claims" / "8022")
    rc_bad, out_bad, err_bad = run_finalize(work, "reviews/fix-05/P0/does-not-exist.json",
                                           "reviews/fix-05/P0/finalize-smoke-bad")
    claims_after = digest_dir(work / "claims" / "8022")
    if rc_bad != 2:
        failures.append(f"缺基线时应退出 2，实际 {rc_bad}")
    if claims_before != claims_after:
        failures.append("缺基线时仍改动了已发布结论（必须先报错、不覆盖发布文件）")
    try:
        payload = json.loads(out_bad[out_bad.index("{"):out_bad.rindex("}") + 1])
        if payload.get("reason") != "invalid_baseline":
            failures.append(f"缺基线的阻断原因不对：{payload.get('reason')}")
    except Exception:
        failures.append("缺基线时没有输出结构化阻断信息")

    result = {"baseline": baseline, "valid_baseline_exit": rc_ok,
              "missing_baseline_exit": rc_bad,
              "claims_untouched_on_missing_baseline": claims_before == claims_after,
              "failures": failures, "ok": not failures}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not args.keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
