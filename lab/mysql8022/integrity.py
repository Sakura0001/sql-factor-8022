"""Shared rules for sealed 8.0.22 evidence. Never use a sample as a full run."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from lab.mysql8022.archive import sha256_file

PLANS = Path(__file__).resolve().parents[2] / "plans/8022"
# This project's qualified macOS package. Qualify new builds before extending.
QUALIFIED = {"e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c"}


def inspect_run(directory):
    d = Path(directory)
    pkg = d.parent.name

    def require(ok, message):
        if not ok:
            raise ValueError(f"{d}: {message}")

    def get(name):
        return json.loads((d / name).read_text(encoding="utf-8"))

    m = get("manifest.json")
    entries = m["files"]
    files = [f["path"] for f in entries]
    require(len(set(files)) == len(files) and
            {"environment.json", "plan.json", "cases.jsonl", "summary.json"} <= set(files), "封存清单缺项或重复")
    lines = []
    for f in entries:
        name = f["path"]
        require(Path(name).name == name and (d / name).is_file(), "封存文件缺失")
        require((d / name).stat().st_size == f["bytes"] and sha256_file(d / name) == f["sha256"],
                f"{name} 内容与清单不一致")
        lines.append(f"{f['sha256']}  {f['bytes']:>10}  {name}")
    require(hashlib.sha256("\n".join(lines).encode()).hexdigest() == m["manifest_sha256"], "清单摘要不一致")
    env, summary, plan = get("environment.json"), get("summary.json"), get("plan.json")
    require(m["package"] == summary["package"] == plan["package"] == pkg and
            m["run_id"] == summary["run_id"] == d.name, "包名或运行编号不一致")
    require(env["target"] == plan["target"] == summary["target"] == env["server"]["VERSION()"] == "8.0.22"
            and env["version_check"]["verdict"] == "target" and env["version_check"]["source_ok"] is True
            and env["build"]["mysqld_sha256"] in QUALIFIED, "版本或构建未通过核验")
    require(env["plan"]["sha256"] == sha256_file(d / "plan.json"), "冻结计划摘要不一致")
    records = [json.loads(line) for line in (d / "cases.jsonl").read_text(encoding="utf-8").splitlines()
               if line.strip()]
    planned = {case["case_id"] for case in plan["cases"]}
    actual = {case["case_id"] for case in records}
    require(len(planned) == len(plan["cases"]) == summary["planned_cases"] == env["plan"]["planned_cases"]
            and len(actual) == len(records) and actual <= planned and all(c["package"] == pkg for c in records),
            "计划或记录存在重复、错包或未知用例")
    require(Counter(c["terminal_state"] for c in records) == summary["terminal_states"], "终态汇总不一致")
    if not summary["incomplete"]:
        require(actual == planned and len(actual) == summary["selected_cases"] == env["plan"]["selected_cases"],
                "完整运行缺例或选择范围不一致")
    return records, env, summary


def complete_runs(base, current=True):
    base = Path(base)
    runs = []
    for d in base.iterdir() if base.is_dir() else ():
        if not ((d / "summary.json").exists() or (d / "manifest.json").exists()):
            continue
        _, env, summary = inspect_run(d)
        if not summary["incomplete"]:
            runs.append((env["started_utc"], d.name, d, env["plan"]["sha256"]))
    runs.sort()
    if current and runs and runs[-1][-1] != sha256_file(PLANS / (base.name + ".json")):
        raise ValueError(f"{base.name} 最新完整实测与当前计划不同，请重新执行")
    return [item[2] for item in runs]
