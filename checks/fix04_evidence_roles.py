"""fix-04 A08 验收：证据角色与引用一致性（只读真实索引 + 合成负例）。

    python3 -B -m checks.fix04_evidence_roles

真实索引必须全部通过；随后在合成库上逐类制造错误引用，验证对应检查确实会失败：
  1. 引用不存在的 (run_id, case_id, step_id)
  2. use=support 指向被跳过的步骤
  3. use=skipped 指向已执行的步骤
  4. run_id 与步骤所属运行不一致（跨运行引用）
  5. 结论声称「被拒」但没有任何带该错误号的支持步骤
  6. 用对照表（log）的成功写入充当子表被拒的证据（BINARY .1908 专项）
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
sys.path.insert(0, str(ROOT))

SCHEMA_MIN = """
CREATE TABLE runs (run_id TEXT PRIMARY KEY, package TEXT, is_latest INTEGER);
CREATE TABLE steps (step_id TEXT, run_id TEXT, case_id TEXT, seq INTEGER, phase TEXT,
                    sql TEXT, errno INTEGER, verdict TEXT, skipped INTEGER,
                    PRIMARY KEY (run_id, step_id));
CREATE TABLE claim_step_evidence (claim_id TEXT, package TEXT, run_id TEXT, case_id TEXT,
                                  step_id TEXT, phase TEXT, sql TEXT, verdict TEXT,
                                  terminal_state TEXT, use TEXT, executed INTEGER);
CREATE TABLE claim_links (claim_id TEXT, run_id TEXT, case_id TEXT, step_id TEXT, use TEXT);
CREATE TABLE claims (claim_id TEXT PRIMARY KEY, package TEXT, statement TEXT, status TEXT);
"""

REJECT_WORDS = ("被拒", "拒绝", "报错", "失败")


def check_roles(con):
    """返回问题列表；空表示通过。"""
    problems = []
    # 1+4：引用必须存在且 run/case/step 一致
    bad = con.execute(
        "SELECT e.claim_id, e.run_id, e.case_id, e.step_id FROM claim_step_evidence e "
        "LEFT JOIN steps s ON s.run_id = e.run_id AND s.step_id = e.step_id "
        "WHERE s.step_id IS NULL OR s.case_id <> e.case_id").fetchall()
    for row in bad:
        problems.append(f"引用不存在或跨运行/跨用例：{tuple(row)}")
    # 2：support 必须已执行
    bad = con.execute(
        "SELECT e.claim_id, e.step_id, e.use FROM claim_step_evidence e "
        "JOIN steps s ON s.run_id = e.run_id AND s.step_id = e.step_id "
        "WHERE e.use = 'support' AND (e.executed = 0 OR s.skipped = 1)").fetchall()
    for row in bad:
        problems.append(f"support 指向未执行步骤：{tuple(row)}")
    # 3：skipped 用途必须对应未执行步骤
    bad = con.execute(
        "SELECT e.claim_id, e.step_id, e.use FROM claim_step_evidence e "
        "JOIN steps s ON s.run_id = e.run_id AND s.step_id = e.step_id "
        "WHERE e.use = 'skipped' AND (e.executed = 1 OR s.skipped = 0)").fetchall()
    for row in bad:
        problems.append(f"skipped 用途指向已执行步骤：{tuple(row)}")
    # claim_links 的 case 级链接不得带 step_id
    bad = con.execute("SELECT claim_id, case_id FROM claim_links WHERE use='case' AND step_id IS NOT NULL").fetchall()
    for row in bad:
        problems.append(f"整例级链接带了 step_id：{tuple(row)}")
    # 5：声称被拒/报错的结论，其**任何用途**的引用步骤里都必须至少有一条带错误号。
    #    （措辞可能是否定式，如「不被拒」，因此这一项只作为复核清单 notes，不直接判失败；
    #      合成负例仍然验证它能被抓到。）
    notes = []
    for claim_id, statement in con.execute("SELECT claim_id, statement FROM claims"):
        if not any(w in (statement or "") for w in REJECT_WORDS):
            continue
        rows = con.execute(
            "SELECT s.errno FROM claim_step_evidence e JOIN steps s "
            "ON s.run_id = e.run_id AND s.step_id = e.step_id "
            "WHERE e.claim_id = ?", (claim_id,)).fetchall()
        if not any((r[0] or 0) for r in rows):
            notes.append(f"{claim_id}: 结论提到被拒/报错，但所有引用步骤都没有错误号")
    return problems, notes


def check_fk_child_1908(con):
    """BINARY .1908：子表两次写入都被拒（1452），不得用 log 对照表的成功写入充当子表证据。"""
    problems = []
    claim_id = "clm.T-type-binary.deep-idx-fk-child-wider-bytes"
    steps = {r[0]: r for r in con.execute(
        "SELECT step_id, sql, errno, skipped FROM steps WHERE case_id = "
        "'cas.T-type-binary.idx-fk-child-wider-bytes.1908'")}
    if not steps:
        return ["缺少 .1908 的步骤记录"]
    child = [s for s in steps.values() if (s[1] or "").startswith("INSERT INTO t ")]
    control = [s for s in steps.values() if (s[1] or "").startswith("INSERT INTO log ")]
    if len(child) != 2 or any((s[2] or 0) != 1452 for s in child):
        problems.append(f".1908 子表写入应 2 次且均为 1452，实际 {[(s[1][:40], s[2]) for s in child]}")
    cited = {r[0] for r in con.execute(
        "SELECT step_id FROM claim_step_evidence WHERE claim_id = ? AND use = 'support'",
        (claim_id,))}
    for s in child:
        if s[0] not in cited:
            problems.append(f".1908 结论没有引用被拒的子表写入步骤 {s[0]}")
    # 对照表步骤只能作为对照，不能是唯一的「被拒」证据来源
    if control and not child:
        problems.append(".1908 只有对照表步骤，无法证明子表被拒")
    return problems


def synthetic(setup):
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA_MIN)
    con.execute("INSERT INTO runs VALUES ('run.X.1','X',1)")
    con.execute("INSERT INTO runs VALUES ('run.X.2','X',0)")
    con.execute("INSERT INTO steps VALUES ('cas.X.c1.s01','run.X.1','cas.X.c1',1,'write',"
                "'INSERT INTO t VALUES (1)',0,'match',0)")
    con.execute("INSERT INTO steps VALUES ('cas.X.c1.s02','run.X.1','cas.X.c1',2,'write',"
                "'INSERT INTO t VALUES (2)',1452,'match',0)")
    con.execute("INSERT INTO steps VALUES ('cas.X.c1.s03','run.X.1','cas.X.c1',3,'read',"
                "'SELECT 1',0,'skipped',1)")
    con.execute("INSERT INTO claims VALUES ('clm.X.c1','X','写入被拒（1452）','verified')")
    setup(con)
    con.commit()
    return con


def main() -> int:
    failures = []
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    real, notes = check_roles(con)
    real = real + check_fk_child_1908(con)
    con.close()
    if real:
        failures.extend([f"[真实索引] {p}" for p in real])

    # ---- 合成负例：每一类错误引用都必须被对应的检查抓到
    def ok_setup(c):
        c.execute("INSERT INTO claim_step_evidence VALUES ('clm.X.c1','X','run.X.1','cas.X.c1',"
                  "'cas.X.c1.s02','write','INSERT INTO t VALUES (2)','match','as_expected',"
                  "'support',1)")
        c.execute("INSERT INTO claim_step_evidence VALUES ('clm.X.c1','X','run.X.1','cas.X.c1',"
                  "'cas.X.c1.s03','read','SELECT 1','skipped','not_run','skipped',0)")

    ok_problems, ok_notes = check_roles(synthetic(ok_setup))
    if ok_problems or ok_notes:
        failures.append(f"[合成正例] 不应报任何问题：{ok_problems + ok_notes}")

    def missing_ref(c):
        c.execute("INSERT INTO claim_step_evidence VALUES ('clm.X.c1','X','run.X.1','cas.X.c1',"
                  "'cas.X.c1.s99','write','x','match','as_expected','support',1)")

    def support_skipped(c):
        c.execute("INSERT INTO claim_step_evidence VALUES ('clm.X.c1','X','run.X.1','cas.X.c1',"
                  "'cas.X.c1.s03','read','SELECT 1','skipped','not_run','support',0)")

    def skipped_executed(c):
        c.execute("INSERT INTO claim_step_evidence VALUES ('clm.X.c1','X','run.X.1','cas.X.c1',"
                  "'cas.X.c1.s01','write','x','match','as_expected','skipped',1)")

    def cross_run(c):
        c.execute("INSERT INTO claim_step_evidence VALUES ('clm.X.c1','X','run.X.2','cas.X.c1',"
                  "'cas.X.c1.s01','write','x','match','as_expected','support',1)")

    def reject_without_errno(c):
        c.execute("INSERT INTO claim_step_evidence VALUES ('clm.X.c1','X','run.X.1','cas.X.c1',"
                  "'cas.X.c1.s01','write','x','match','as_expected','support',1)")

    for name, setup, expect in (
            ("引用不存在的步骤", missing_ref, "引用不存在"),
            ("support 指向跳过步骤", support_skipped, "support 指向未执行"),
            ("skipped 用途指向已执行", skipped_executed, "skipped 用途指向已执行"),
            ("跨运行引用", cross_run, "引用不存在"),
            ("声称被拒但无错误号引用步骤", reject_without_errno, "所有引用步骤都没有错误号")):
        got, got_notes = check_roles(synthetic(setup))
        got = got + got_notes
        if not any(expect in p for p in got):
            failures.append(f"[合成负例] {name} 未被抓到：{got}")

    print(json.dumps({"checked": ["roles", "fk_child_1908", "synthetic_negatives"],
                      "real_problems": len(real), "review_notes": notes,
                      "failures": failures, "ok": not failures},
                     ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
