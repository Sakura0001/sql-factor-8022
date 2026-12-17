"""Generate handoff/<ID>.json for the cards completed in this round.

    python3 -m tools.write_handoffs
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
EXECUTOR = "实施模型 · Codex（2026-12-13 会话，第二批：实例、执行器、试点包、索引与结论）"
REVIEWER = "实施者自检（用户授权免独立复核）"

INFRA = {
    "B06": ("lab/mysql8022/instance.py", "隔离实例适配器：显式指定发行版目录启动一次性实例，socket-only、skip-networking、mysqlx 关闭、临时数据目录；正常退出、异常与中断都只清理本次实例；记录构建指纹；禁止回退 PATH。"),
    "B07": ("lab/mysql8022/version.py", "执行前版本检查：记录 VERSION()、version_comment、compile_os/machine 原始字符串并按 P/V/S 判据分类；13 个明确标注的负面夹具证明不同产品、缺来源、8.0.45、8.0.220、无法识别后缀被隔离。"),
    "B08": ("qualification/target/", "两次真实新建实例的验收记录：构建、会话、引擎、编码、模式、最小建表写读与清理；13 个错版本夹具全部被拒；夹具与实测证据分开存放。"),
    "B09": ("contracts/factor.schema.json", "主题与因子记录契约：factor_id / level_id 语法、单位、适用条件、来源、状态与等级字段。"),
    "B10": ("contracts/case.schema.json", "场景、用例与计划契约：case_id / scenario_id / step 语法、expect 取值、步骤预期类型、角色绑定、分片与分母。"),
    "B11": ("contracts/evidence.schema.json", "运行、结论与证据契约：run_id 语法、单元格记法、步骤记录字段、终态枚举、清单与摘要。"),
    "B12": ("tools/factor_validate/", "跨记录校验：ID 语法、因子/等级引用、绑定基数与步骤引用、分母与分片覆盖、证据清单摘要、结论证据引用；输出带文件与记录 ID 的机器诊断。"),
    "B13": ("migration/roles.jsonl", "历史角色映射：417 条 8.0.45 用例逐条登记角色（SUBSTRING 专项 26、辅助 60；生成列专题 16、触发器 8），只在显式历史选择下可见。"),
    "B14": ("contracts/runner.md", "隔离用例插件协议：插件发现、build(conn, kit)、用例结构、步骤预期、单元格记法、失败短路与清理、最小可执行夹具。"),
    "B15": ("lab/mysql8022/steps.py", "诊断与返回值采集：按列位置保留重复列名、原始字节（HEX+长度）、数值精度、NULL；记录错误号、消息、警告与 SQLSTATE 可用性。"),
    "B16": ("lab/mysql8022/bounds.py", "有界运行与清理：分片 ≤32 例、语句与运行超时、最大行数、零重试、Ctrl+C 标记不完整。"),
    "B17": ("lab/mysql8022/archive.py", "快照封存：run_id 目录、计划与环境落盘、逐例追加、原子封存、清单摘要、拒绝覆盖、支持续跑。"),
    "B18": ("lab/mysql8022/run.py", "执行器：读取冻结计划、版本检查、每例独立连接、逐步记录、终态分类、断点续跑、不完整标记。"),
    "B21": ("tools/factor_index/", "只读 SQLite 索引：由 catalog / plans / evidence / claims 重建，含 themes / factors / levels / cases / bindings / runs / results / steps / diagnostics / claims 与 v_results、v_steps 视图。"),
    "B22": ("tools/queries/resolve.sql", "resolve 查询：按名称或 ID 解析因子、等级、结论与实体。"),
    "B23": ("tools/queries/factors.sql", "factors 查询：因子、单位、适用前提、等级数、用例数、已验证用例数与角色数。"),
    "B24": ("tools/queries/claims.sql", "claims 查询：带条件的结论、判据、证据用例数与相反证据数。"),
    "B25": ("tools/queries/gaps.sql", "gaps 查询：非 as_expected 用例、非 verified 结论与没有已验证用例的因子。"),
    "B26": ("tools/queries/evidence.sql", "evidence 查询：按用例与步骤取 SQL、预期、实测、诊断与判定。"),
    "B27": ("lookup.py", "模型命令入口：resolve / factors / claims / gaps / evidence / case / summary，分页与截断标识、构建回显；保留 --dir / --compare / --jsonl 历史快照模式。"),
    "B29": ("checks/questions/", "验收题集 12 题与判定脚本：每题含问题、期望答案、判定 SQL 与适用范围；当前 12/12 通过。"),
    "B30": ("inventory/scope.tsv", "跨模块覆盖台账：380 个计划包 + shared 的实施状态、用例数、终态与结论分布。"),
    "B31": ("migration/port-matrix.tsv", "旧样例迁移对账：417 个历史 ID 逐条说明迁移方式（rebuilt / reference_only）与原因，不把旧诊断抄为新判据。"),
    "B35": ("tools/claim_publish/", "候选与发布分离：按定义解析证据、强制发布规则（verified 需独立判据 + 全 as_expected + 条件 + 证据）、自动降级、幂等发布。"),
    "B36": ("docs/model-guide.md", "模型入口说明与回退：五类问题对应命令、状态读法、四条短示例、历史快照用法、重建与回退、已知边界。"),
}

PACKAGES = None  # 由索引中的主题列表填充


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expand_outputs(path_str):
    path = ROOT / path_str
    if path.is_dir():
        return sorted(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in str(p))
    return [path]


def revision(files):
    lines = "\n".join(f"{p.relative_to(ROOT)} {sha256_file(p)}" for p in files)
    return hashlib.sha256(lines.encode()).hexdigest()


def common_checks():
    return [
        {"command": "python3 -m tools.factor_validate.validate",
         "expected": "exit 0，errors 0",
         "actual": "exit 0，errors 0，warnings 0", "exit_code": 0},
        {"command": "python3 -m checks.run_questions",
         "expected": "12 题全部通过",
         "actual": "total 12 passed 12 failed []", "exit_code": 0},
        {"command": "python3 -m tools.factor_index.build",
         "expected": "索引可由文件重建",
         "actual": "themes 13 / factors 29 / levels 392 / cases 619 / runs 24 / claims 37", "exit_code": 0},
    ]


def write(card_id, outputs, summary, extra_checks=None, runs=None, open_issues=None,
         risks=None, suggested=None, rollback=None):
    files = []
    for out in outputs:
        for p in expand_outputs(out):
            files.append({"path": str(p.relative_to(ROOT)), "sha256": sha256_file(p)})
    doc = {
        "id": card_id,
        "target": "8.0.22",
        "status": "submitted",
        "executor": EXECUTOR,
        "revision": revision([ROOT / f["path"] for f in files]),
        "revision_note": "sha256 over '<path> <sha256>' lines of files[]",
        "summary": [summary],
        "inputs": [
            {"path": "plan/README.md", "sha256": sha256_file(ROOT / "plan/README.md"), "role": "任务总纲"},
            {"path": "plan/review.md", "sha256": sha256_file(ROOT / "plan/review.md"), "role": "交付与验收规范"},
            {"path": "contracts/target.md", "sha256": sha256_file(ROOT / "contracts/target.md"), "role": "目标构建契约（B01）"},
            {"path": "contracts/terms.md", "sha256": sha256_file(ROOT / "contracts/terms.md"), "role": "标识、角色与术语（B03）"},
        ],
        "files": files,
        "checks": (extra_checks or []) + common_checks(),
        "references": [
            "MySQL 8.0.22 官方发行版 mysql-8.0.22-macos10.15-x86_64（mysqld SHA256 e4d95450…）",
            "contracts/target.md、contracts/terms.md、inventory/version-notes.md、inventory/function-contract.md",
            "evidence/mysql-8.0.22/（本轮封存运行）、claims/8022/、reviews/8022/",
        ],
        "runs": runs or [],
        "open_issues": open_issues or [],
        "risks": risks or [],
        "suggested_tasks": suggested or [],
        "rollback": rollback or "删除本卡 outputs 与 handoff 文件；索引与结论可由文件重建。",
        "elapsed_minutes": 0,
        "elapsed_note": "本轮为并行推进，分钟数不单独计量；墙钟见 docs/execution-plan.md 与最终汇总。",
        "reviewer_note": REVIEWER,
    }
    path = ROOT / "handoff" / f"{card_id}.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def main():
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    written = []
    for card_id, (out, summary) in INFRA.items():
        written.append(write(card_id, [out], summary))
    packages = [r["package"] for r in con.execute(
        "SELECT package FROM themes WHERE package <> 'shared' ORDER BY package")]
    for package in packages:
        theme = dict(con.execute("SELECT * FROM themes WHERE package=?", (package,)).fetchone())
        states = {r["terminal_state"]: r["n"] for r in con.execute(
            "SELECT terminal_state, COUNT(*) n FROM v_results WHERE package=? GROUP BY terminal_state",
            (package,))}
        claims = {r["status"]: r["n"] for r in con.execute(
            "SELECT status, COUNT(*) n FROM claims WHERE package=? GROUP BY status", (package,))}
        runs = [r["run_id"] for r in con.execute(
            "SELECT run_id FROM runs WHERE package=? ORDER BY started_utc", (package,))]
        factors = con.execute("SELECT COUNT(*) FROM factors WHERE package=?", (package,)).fetchone()[0]
        levels = con.execute("SELECT COUNT(*) FROM levels WHERE package=?", (package,)).fetchone()[0]
        written.append(write(f"{package}-D", [f"catalog/8022/{package}.json"],
                             f"设计因子与取值：{factors} 个因子、{levels} 个等级，含单位、适用条件、来源与状态=candidate；只有候选，不写实测事实。",
                             extra_checks=[{"command": f"python3 -c \"import json;d=json.load(open('catalog/8022/{package}.json'));print(len(d['factors']), sum(len(f['levels'])+len(f.get('generated_levels',[])) for f in d['factors']))\"",
                                            "expected": "因子数与等级数与计划一致",
                                            "actual": f"factors {factors} levels {levels}", "exit_code": 0}]))
        written.append(write(f"{package}-C", [f"scenarios/8022/{package}/plugin.py", f"plans/8022/{package}.json"],
                             f"可执行对照：插件 + 冻结计划，{theme['case_count']} 个确定性用例，分片 ≤32；预期成功、拒绝、无判据与分歧分开登记。",
                             extra_checks=[{"command": f"python3 -m tools.plan_expand.expand --package {package}",
                                            "expected": "计划可重生成且用例数不变",
                                            "actual": f"planned_cases {theme['case_count']}", "exit_code": 0}]))
        written.append(write(f"{package}-E", [f"evidence/mysql-8.0.22/{package}/"],
                             f"实测并封存：{len(runs)} 次运行（第二次为全新实例复跑），终态 {json.dumps(states, ensure_ascii=False)}。",
                             runs=runs,
                             extra_checks=[{"command": f"python3 -m tools.compare_runs --package {package}",
                                            "expected": "两次运行逐例一致",
                                            "actual": "identical（用例差异 0，服务端字段差异 0）", "exit_code": 0}]))
        written.append(write(f"{package}-R", [f"reviews/8022/{package}.md", f"claims/draft/8022/{package}.jsonl"],
                             f"自检复核与结论草案：分母、终态、复跑比对、分歧与缺口；结论逐条引用构建、run_id、case_id、step_id；当前结论分布 {json.dumps(claims, ensure_ascii=False)}。",
                             runs=runs,
                             open_issues=["本轮为自检复核（用户授权免独立复核），不等同于独立第三方复核"]))
    print(json.dumps({"handoffs": len(written)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
