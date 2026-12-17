"""Rebuild the read-only SQLite index from files (B21).

    python3 -m tools.factor_index.build [--out build/kb-8022.sqlite]

Sources: catalog/8022, plans/8022, evidence/mysql-8.0.22, claims/8022.
The index is disposable; nothing is written back to the source files.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from lab.mysql8022.integrity import inspect_run
from lab.mysql8022.archive import sha256_file
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "catalog" / "8022"
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"
DEFAULT_OUT = ROOT / "build" / "kb-8022.sqlite"

SCHEMA = """
PRAGMA journal_mode=OFF;
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE themes (package TEXT PRIMARY KEY, target TEXT, factor_count INTEGER,
                     level_count INTEGER, case_count INTEGER, claim_count INTEGER,
                     run_id TEXT, status TEXT);
CREATE TABLE factors (factor_id TEXT PRIMARY KEY, package TEXT, name TEXT, unit TEXT,
                      value_type TEXT, applicable_when TEXT, value_rule TEXT, status TEXT,
                      levels_generated INTEGER, source_json TEXT, note TEXT);
CREATE TABLE levels (level_id TEXT PRIMARY KEY, factor_id TEXT, package TEXT, slug TEXT,
                     value_json TEXT, value_rule TEXT, class TEXT, boundary INTEGER,
                     unit TEXT, note TEXT);
CREATE TABLE scenarios (scenario_id TEXT PRIMARY KEY, package TEXT, case_count INTEGER);
CREATE TABLE cases (case_id TEXT PRIMARY KEY, scenario_id TEXT, package TEXT, expect TEXT,
                    factors_json TEXT, resolved_json TEXT, series_json TEXT, notes TEXT);
CREATE TABLE case_factors (case_id TEXT, factor_id TEXT, level_id TEXT,
                           PRIMARY KEY (case_id, factor_id));
CREATE TABLE case_binding_factors (binding_id TEXT, case_id TEXT, package TEXT, role TEXT,
                                   entity_kind TEXT, entity_ref TEXT, factor_id TEXT, level_id TEXT,
                                   steps_json TEXT);
CREATE TABLE case_bindings (binding_id TEXT PRIMARY KEY, case_id TEXT, alias TEXT,
                            entity_kind TEXT, entity_ref TEXT, decl TEXT, role TEXT,
                            primary_flag INTEGER, steps_json TEXT, note TEXT);
CREATE TABLE runs (run_id TEXT PRIMARY KEY, package TEXT, target TEXT, version TEXT,
                   version_comment TEXT, build_sha256 TEXT, host_platform TEXT,
                   started_utc TEXT, finished_utc TEXT, planned_cases INTEGER,
                   recorded_cases INTEGER, incomplete INTEGER, is_latest INTEGER,
                   summary_json TEXT);
CREATE TABLE case_results (run_id TEXT, case_id TEXT, package TEXT, terminal_state TEXT,
                           outcome TEXT, reason TEXT, has_observations INTEGER, shard INTEGER,
                           -- fix-04 A05/A08：分歧用例即使目标被裁决确认（as_expected），
                           -- 也必须能查到 expect=conflict、方向分歧与判定原因码
                           expect TEXT, reason_code TEXT, divergence_json TEXT,
                           PRIMARY KEY (run_id, case_id));
CREATE TABLE steps (step_id TEXT, run_id TEXT, case_id TEXT, seq INTEGER, phase TEXT,
                    sql TEXT, expected_json TEXT, errno INTEGER, message TEXT, sqlstate TEXT,
                    sqlstate_available INTEGER, affected INTEGER, rows_json TEXT,
                    fields_json TEXT, diagnostics_json TEXT, ms REAL, verdict TEXT, basis TEXT,
                    skipped INTEGER, skip_reason TEXT,
                    -- fix-04 A06：诊断观测必须完整保存，禁止用空明细代替「总数 0」
                    diagnostics_count INTEGER, diagnostics_truncated INTEGER,
                    diagnostics_max_retained INTEGER, diagnostics_detail_limit INTEGER,
                    diagnostics_error TEXT, diagnostics_source_unclear INTEGER,
                    diagnostics_method TEXT, diagnostics_state TEXT,
                    PRIMARY KEY (run_id, step_id));
CREATE TABLE diagnostics (run_id TEXT, step_id TEXT, case_id TEXT, level TEXT, code INTEGER,
                          message TEXT);
CREATE TABLE claims (claim_id TEXT PRIMARY KEY, package TEXT, statement TEXT, status TEXT,
                     independent_criterion INTEGER, criterion_note TEXT, conflict_basis TEXT,
                     conditions_json TEXT, scope_json TEXT, notes_json TEXT, approved_by TEXT,
                     run_id TEXT);
CREATE TABLE claim_evidence (claim_id TEXT, package TEXT, run_id TEXT, case_id TEXT);
-- use：证据用途（support / observe / contradict / prepare / recheck / skipped），
-- executed=0 表示该步骤在运行中被跳过，任何用途都不得当作执行成功。
CREATE TABLE claim_step_evidence (claim_id TEXT, package TEXT, run_id TEXT, case_id TEXT,
                                  step_id TEXT, phase TEXT, sql TEXT, expected_json TEXT,
                                  actual_json TEXT, verdict TEXT, terminal_state TEXT,
                                  selector_json TEXT, note TEXT, use TEXT, executed INTEGER,
                                  skip_reason TEXT);
CREATE TABLE claim_contrary (claim_id TEXT, package TEXT, run_id TEXT, case_id TEXT,
                             step_id TEXT, severity TEXT, reason TEXT, use TEXT);
-- fix-05 05-04：声明用途与实际可用用途分开存（新增表，不改动既有两张表的列，
-- 避免破坏按位置插入的既有自检与工具）。use 列保持发布件里的声明用途；
-- effective_use 是按封存实测推导出的实际可用用途，任何「按用途筛选支持证据」的查询
-- 都必须用它。bucket 是归档所在桶，buckets 列出该步骤同时出现的全部分桶。
-- 主键带 bucket：同一个步骤可以被同一条结论以不同用途引用两次
-- （例如既作支持证据又作准备步骤），两种用途必须各自保留，不能互相覆盖。
CREATE TABLE claim_step_use (claim_id TEXT, run_id TEXT, case_id TEXT, step_id TEXT,
                             bucket TEXT, declared_use TEXT, effective_use TEXT,
                             effective_use_reason TEXT, effective_use_source TEXT,
                             independent_criterion INTEGER, criterion_level TEXT,
                             target_criterion_json TEXT,
                             PRIMARY KEY (claim_id, run_id, case_id, step_id, bucket));
CREATE TABLE claim_meta (claim_id TEXT PRIMARY KEY, assertion_scope TEXT,
                         evidence_contract TEXT, downgrade_json TEXT,
                         evidence_use_contract TEXT, evidence_uses_json TEXT,
                         -- fix-04 A05：被替代关系与适用版本
                         historical INTEGER, applicable_version TEXT,
                         adjudication_json TEXT, superseded_by_json TEXT,
                         supersedes_json TEXT);
CREATE TABLE claim_relations (claim_id TEXT, related_claim_id TEXT, relation TEXT,
                              PRIMARY KEY (claim_id, related_claim_id, relation));
CREATE TABLE names (name TEXT, kind TEXT, ref_id TEXT, package TEXT, detail TEXT);
CREATE INDEX idx_names ON names(name);
CREATE INDEX idx_levels_factor ON levels(factor_id);
CREATE INDEX idx_cases_package ON cases(package);
CREATE INDEX idx_binding_factors ON case_binding_factors(factor_id, level_id);
CREATE INDEX idx_binding_factors_case ON case_binding_factors(case_id);
CREATE INDEX idx_results_case ON case_results(case_id);
CREATE INDEX idx_steps_case ON steps(case_id);
CREATE INDEX idx_diag_code ON diagnostics(code);
"""


def jdump(value):
    return json.dumps(value, ensure_ascii=False)


def record_step_use(cur, claim_id, ref, bucket, *, support_passed):
    """写入声明用途 / 实际可用用途（fix-05 05-04）。

    同一 (claim, run, case, step) 可能同时出现在两个分桶（被跳过的步骤既进
    skipped_evidence 又进 contrary_evidence）：第一次写入决定 bucket，buckets 累积全部分桶。
    """
    fields = use_fields(ref, ref.get("use") or "support", bucket=bucket,
                        support_passed=support_passed)
    cur.execute("INSERT OR REPLACE INTO claim_step_use VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (claim_id, ref.get("run_id"), ref.get("case_id"), ref.get("step_id"),
                 fields["bucket"], fields["declared_use"], fields["effective_use"],
                 fields["effective_use_reason"], fields["effective_use_source"],
                 fields["independent_criterion"], fields["criterion_level"],
                 fields["target_criterion_json"]))


def use_fields(ref, default_use, *, bucket, support_passed):
    """一条证据引用的「声明用途 / 归档桶 / 实际可用用途」三元组（fix-05 05-04）。

    发布件带 effective_use 时直接采用（source=published）；旧发布件没有该字段时，
    用与发布器完全相同的规则从引用自带的封存实测字段推导（source=derived-legacy），
    绝不因为缺字段就默认成 support。
    """
    declared_use = ref.get("declared_use") or ref.get("use") or default_use
    executed = ref.get("executed")
    if executed is None:
        executed = not (ref.get("skipped") or ref.get("verdict") == "skipped")
    has_criterion = ref.get("independent_criterion")
    if has_criterion is None:
        has_criterion = ref.get("expected") is not None
    target = ref.get("target_criterion")
    criterion_level = ref.get("criterion_level") or ("step" if has_criterion
                                                     else ("target" if target else "none"))
    effective_use = ref.get("effective_use")
    reason = ref.get("effective_use_reason")
    source = "published"
    if effective_use is None:
        from tools.claim_publish.publish import effective_use_of  # 同一套规则，避免两处漂移
        effective_use, reason = effective_use_of(
            declared_use=declared_use,
            executed=bool(executed),
            verdict=ref.get("verdict"),
            has_criterion=bool(has_criterion),
            case_state=ref.get("terminal_state"),
            support_passed=support_passed,
            constraint_contradiction=False,
        )
        source = "derived-legacy"
    return {
        "declared_use": declared_use,
        "effective_use": effective_use,
        "effective_use_reason": reason,
        "effective_use_source": source,
        "bucket": ref.get("bucket") or bucket,
        "independent_criterion": 1 if has_criterion else 0,
        "criterion_level": criterion_level,
        "target_criterion_json": jdump(target) if target else None,
    }


def build(out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_path.parent) as tmp:
        staged = Path(tmp) / out_path.name
        with closing(sqlite3.connect(staged)) as con:
            counts = _populate(con)
        staged.replace(out_path)
    return counts


def _populate(con):
    con.executescript(SCHEMA)
    cur = con.cursor()

    factors = {}
    for path in sorted(CATALOG.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        pkg = doc["package"]
        for factor in doc.get("factors", []):
            factors[factor["factor_id"]] = pkg
            cur.execute("INSERT OR REPLACE INTO factors VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (factor["factor_id"], pkg, factor.get("name"), factor.get("unit"),
                         factor.get("value_type"), factor.get("applicable_when"),
                         factor.get("value_rule"), factor.get("status"),
                         1 if factor.get("levels_generated") else 0,
                         jdump(factor.get("source", [])), factor.get("note", "")))
            cur.execute("INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
                        (factor.get("name", ""), "factor", factor["factor_id"], pkg, factor.get("unit")))
            levels = list(factor.get("levels", [])) + list(factor.get("generated_levels", []))
            for lv in levels:
                cur.execute("INSERT OR REPLACE INTO levels VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (lv["level_id"], factor["factor_id"], pkg, lv.get("slug"),
                             jdump(lv.get("value")), lv.get("value_rule"), lv.get("class"),
                             1 if lv.get("boundary") else 0, lv.get("unit"), lv.get("note", "")))
                cur.execute("INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
                            (lv.get("slug", ""), "level", lv["level_id"], pkg,
                             jdump(lv.get("value"))))

    scenario_counts = {}
    for path in sorted(PLANS.glob("*.json")):
        plan = json.loads(path.read_text(encoding="utf-8"))
        pkg = plan["package"]
        for case in plan["cases"]:
            cur.execute("INSERT OR REPLACE INTO cases VALUES (?,?,?,?,?,?,?,?)",
                        (case["case_id"], case["scenario_id"], pkg, case.get("expect"),
                         jdump(case.get("factors", {})), jdump(case.get("resolved", {})),
                         jdump(case.get("series")), case.get("notes", "")))
            scenario_counts[case["scenario_id"]] = scenario_counts.get(case["scenario_id"], 0) + 1
            for fid, lid in (case.get("factors") or {}).items():
                cur.execute("INSERT OR REPLACE INTO case_factors VALUES (?,?,?)",
                            (case["case_id"], fid, lid))
            for b in case.get("bindings", []):
                cur.execute("INSERT OR REPLACE INTO case_bindings VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (b["binding_id"], case["case_id"], b.get("alias"), b.get("entity_kind"),
                             b.get("entity_ref"), b.get("decl"), b.get("role"),
                             1 if b.get("primary") else 0, jdump(b.get("steps", [])),
                             b.get("note", "")))
                cur.execute("INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
                            (b.get("entity_ref", ""), "entity", b["binding_id"], pkg, b.get("role")))
                for fid, lid in (b.get("factors") or {}).items():
                    cur.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                                (b["binding_id"], case["case_id"], pkg, b.get("role"),
                                 b.get("entity_kind"), b.get("entity_ref"), fid, lid,
                                 jdump(b.get("steps", []))))
    for sid, count in scenario_counts.items():
        pkg = sid.split(".")[1]
        cur.execute("INSERT OR REPLACE INTO scenarios VALUES (?,?,?)", (sid, pkg, count))

    latest = {}
    for pkg_dir in sorted(EVIDENCE.glob("*")):
        if not pkg_dir.is_dir():
            continue
        for run_dir in sorted(pkg_dir.glob("*")):
            if not any((run_dir / n).exists() for n in ("manifest.json", "summary.json")):
                continue
            records, env, summary = inspect_run(run_dir)
            pkg = pkg_dir.name
            key = (env["started_utc"], run_dir.name, env["plan"]["sha256"])
            if not summary["incomplete"] and key > latest.get(pkg, ()):
                latest[pkg] = key
            cur.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (summary["run_id"], summary["package"], env["target"],
                         env["server"]["VERSION()"], env["server"]["@@version_comment"],
                         env["build"]["mysqld_sha256"], env["build"]["host_platform"],
                         env.get("started_utc"), summary.get("finished_utc"),
                         summary.get("planned_cases"), len(records),
                         1 if summary.get("incomplete") else 0, 0, jdump(summary)))
            for rec in records:
                verif = rec.get("verification") or {}
                conflict_info = verif.get("conflict") or {}
                cur.execute("INSERT OR REPLACE INTO case_results VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (summary["run_id"], rec["case_id"], rec["package"], rec["terminal_state"],
                             rec.get("outcome"), rec.get("reason", ""),
                             1 if rec.get("has_observations") else 0, rec.get("shard"),
                             rec.get("expect"),
                             verif.get("reason_code") or conflict_info.get("reason_code"),
                             jdump(conflict_info.get("direction_divergence"))))
                for index, step in enumerate(rec.get("steps", []), 1):
                    step_id = step.get("step_id") or f"{rec['case_id']}.infra-{index:03d}"
                    skipped = 1 if (step.get("skipped") or step.get("verdict") == "skipped") else 0
                    d_count = step.get("diagnostics_count")
                    d_error = step.get("diagnostics_error")
                    d_unclear = step.get("diagnostics_source_unclear")
                    d_state = diagnostics_state(step, skipped)
                    cur.execute("INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,"
                                "?,?,?,?,?,?,?,?)",
                                (step_id, summary["run_id"], rec["case_id"], index, step.get("phase"),
                                 step.get("sql"), jdump(step.get("expected")), step.get("errno"),
                                 step.get("message"), step.get("sqlstate"),
                                 1 if step.get("sqlstate_available") else 0, step.get("affected"),
                                 jdump(step.get("rows")), jdump(step.get("fields")),
                                 jdump(step.get("diagnostics")), step.get("ms"), step.get("verdict"),
                                 step.get("basis"), skipped, step.get("skip_reason"),
                                 d_count,
                                 (None if step.get("diagnostics_truncated") is None
                                  else (1 if step.get("diagnostics_truncated") else 0)),
                                 step.get("diagnostics_max_retained"),
                                 step.get("diagnostics_detail_limit"),
                                 d_error,
                                 (None if d_unclear is None else (1 if d_unclear else 0)),
                                 step.get("diagnostics_method"), d_state))
                    for d in step.get("diagnostics", []):
                        cur.execute("INSERT INTO diagnostics VALUES (?,?,?,?,?,?)",
                                    (summary["run_id"], step_id, rec["case_id"], d[0], d[1], d[2]))

    for pkg, (_, run_id, plan_digest) in latest.items():
        if plan_digest != sha256_file(PLANS / (pkg + ".json")):
            raise ValueError(f"{pkg} 最新完整运行与计划不同")
        cur.execute("UPDATE runs SET is_latest=1 WHERE run_id=?", (run_id,))

    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("run_id") != latest.get(path.stem, (None, None))[1]:
            raise ValueError(f"{path.stem} 结论尚未按最新运行发布")
        for claim in doc.get("claims", []):
            cur.execute("INSERT OR REPLACE INTO claims VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (claim["claim_id"], claim["package"], claim["statement"], claim["status"],
                         1 if claim.get("independent_criterion") else 0,
                         claim.get("criterion_note", ""), claim.get("conflict_basis"),
                         jdump(claim.get("conditions", {})), jdump(claim.get("scope")),
                         jdump(claim.get("notes", [])), claim.get("approved_by"), doc.get("run_id")))
            cur.execute("INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
                        (claim["claim_id"], "claim", claim["claim_id"], claim["package"], claim["status"]))
            # 步骤级链接按用途分桶写入；旧发布件没有 use 字段时按 support / contradict 归类。
            for key, default_use in (("evidence", "support"),
                                     ("observed_evidence", "observe"),
                                     ("preparation_evidence", "prepare"),
                                     ("recheck_evidence", "recheck"),
                                     ("skipped_evidence", "skipped")):
                for ref in claim.get(key) or []:
                    for case_id in ref.get("case_ids", []):
                        cur.execute("INSERT INTO claim_evidence VALUES (?,?,?,?)",
                                    (claim["claim_id"], ref.get("package"), ref.get("run_id"), case_id))
                    if ref.get("step_id"):
                        use = ref.get("use") or default_use
                        executed = ref.get("executed")
                        if executed is None:
                            executed = use != "skipped"
                        cur.execute("INSERT INTO claim_step_evidence "
                                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                    (claim["claim_id"], ref.get("package"), ref.get("run_id"),
                                     ref.get("case_id"), ref.get("step_id"), ref.get("phase"),
                                     ref.get("sql"), jdump(ref.get("expected")),
                                     jdump(ref.get("actual")), ref.get("verdict"),
                                     ref.get("terminal_state"), jdump(ref.get("selector")),
                                     ref.get("note"), use, 1 if executed else 0,
                                     ref.get("skip_reason")))
                        record_step_use(cur, claim["claim_id"], ref, key,
                                        support_passed=(key == "evidence"))
            for ref in claim.get("contrary_evidence", []):
                for case_id in ref.get("case_ids") or [ref.get("case_id")]:
                    if case_id:
                        cur.execute("INSERT INTO claim_contrary VALUES (?,?,?,?,?,?,?,?)",
                                    (claim["claim_id"], ref.get("package"), ref.get("run_id"),
                                     case_id, ref.get("step_id"), ref.get("severity"),
                                     ref.get("reason") or ref.get("note"),
                                     ref.get("use") or "contradict"))
                        if ref.get("step_id"):
                            record_step_use(cur, claim["claim_id"], ref, "contrary_evidence",
                                            support_passed=False)
            superseded_by = list(claim.get("superseded_by") or [])
            supersedes = list(claim.get("supersedes") or [])
            cur.execute("INSERT OR REPLACE INTO claim_meta VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (claim["claim_id"], claim.get("assertion_scope"),
                         claim.get("evidence_contract"),
                         jdump(claim.get("downgrade_reasons", [])),
                         claim.get("evidence_use_contract"),
                         jdump(claim.get("evidence_uses") or {}),
                         1 if claim.get("historical") else 0,
                         claim.get("applicable_version"),
                         jdump(claim.get("adjudication")),
                         jdump(superseded_by), jdump(supersedes)))
            for other in superseded_by:
                cur.execute("INSERT OR REPLACE INTO claim_relations VALUES (?,?,?)",
                            (claim["claim_id"], other, "superseded_by"))
            for other in supersedes:
                cur.execute("INSERT OR REPLACE INTO claim_relations VALUES (?,?,?)",
                            (claim["claim_id"], other, "supersedes"))

    cur.executescript("""
        CREATE INDEX idx_contrary_claim ON claim_contrary(claim_id,run_id,step_id);
        CREATE INDEX idx_contrary_case ON claim_contrary(run_id,case_id);
        -- use='case' 表示尚未迁移的整例引用（step_id 为 NULL），查询默认不再展开它。
        -- fix-05 05-04：use 保持**发布件里的声明用途**（与 claims/8022 一致，
        -- 既有按桶核对索引与发布件的工具不受影响），另存 declared_use / effective_use：
        -- effective_use 是按封存实测推导出的**实际可用用途**，任何「按用途筛选支持证据」
        -- 的查询都必须用它，不能只看 use。
        -- 分桶由来源表 + 声明用途推出：claim_step_evidence 的 use 与分桶一一对应，
        -- claim_contrary 一律是 contrary_evidence；同一 (claim,run,case,step,bucket) 只有一行。
        CREATE TABLE claim_links AS
          SELECT l.claim_id,l.run_id,l.case_id,l.step_id,l.use AS use,
                 coalesce(u.declared_use,l.use) AS declared_use,
                 coalesce(u.effective_use,l.use) AS effective_use,
                 coalesce(u.bucket, CASE l.use WHEN 'support' THEN 'evidence'
                                               WHEN 'observe' THEN 'observed_evidence'
                                               WHEN 'prepare' THEN 'preparation_evidence'
                                               WHEN 'recheck' THEN 'recheck_evidence'
                                               WHEN 'skipped' THEN 'skipped_evidence'
                                               ELSE NULL END) AS bucket,
                 u.independent_criterion AS independent_criterion,
                 u.criterion_level AS criterion_level,
                 u.effective_use_reason AS effective_use_reason,
                 u.target_criterion_json AS target_criterion_json,
                 u.effective_use_source AS effective_use_source
            FROM claim_step_evidence l
            LEFT JOIN claim_step_use u
              ON u.claim_id=l.claim_id AND u.run_id=l.run_id
             AND u.case_id=l.case_id AND u.step_id=l.step_id
             AND u.bucket = CASE l.use WHEN 'support' THEN 'evidence'
                                       WHEN 'observe' THEN 'observed_evidence'
                                       WHEN 'prepare' THEN 'preparation_evidence'
                                       WHEN 'recheck' THEN 'recheck_evidence'
                                       WHEN 'skipped' THEN 'skipped_evidence'
                                       ELSE NULL END
          UNION SELECT l.claim_id,l.run_id,l.case_id,l.step_id,coalesce(l.use,'contradict') AS use,
                 coalesce(u.declared_use,l.use,'contradict') AS declared_use,
                 coalesce(u.effective_use,l.use,'contradict') AS effective_use,
                 coalesce(u.bucket,'contrary_evidence') AS bucket,
                 u.independent_criterion AS independent_criterion,
                 u.criterion_level AS criterion_level,
                 u.effective_use_reason AS effective_use_reason,
                 u.target_criterion_json AS target_criterion_json,
                 u.effective_use_source AS effective_use_source
            FROM claim_contrary l
            LEFT JOIN claim_step_use u
              ON u.claim_id=l.claim_id AND u.run_id=l.run_id
             AND u.case_id=l.case_id AND u.step_id=l.step_id
             AND u.bucket='contrary_evidence'
          UNION SELECT e.claim_id,e.run_id,e.case_id,NULL,'case','case','case','case',NULL,NULL,NULL,NULL,'legacy' 
            FROM claim_evidence e JOIN claim_meta m USING(claim_id)
            WHERE m.evidence_contract='legacy-case-level/1';
        CREATE INDEX idx_claim_links ON claim_links(claim_id,run_id,case_id,step_id);
        CREATE INDEX idx_claim_links_use ON claim_links(claim_id,use);
        CREATE INDEX idx_claim_reverse ON claim_links(run_id,case_id);
        CREATE INDEX idx_claim_cases ON claim_evidence(run_id, case_id, claim_id);
        CREATE INDEX idx_claim_steps ON claim_step_evidence(claim_id, run_id, step_id);
        CREATE INDEX idx_claim_by_id ON claim_evidence(claim_id);
    """)
    con.executescript('''
    CREATE VIEW v_results AS
      SELECT cr.* FROM case_results cr JOIN runs r ON r.run_id = cr.run_id WHERE r.is_latest = 1;
    CREATE VIEW v_steps AS
      SELECT s.* FROM steps s JOIN runs r ON r.run_id = s.run_id WHERE r.is_latest = 1;
    ''')

    for path in sorted(CATALOG.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        pkg = doc["package"]
        fcount = len(doc.get("factors", []))
        lcount = sum(len(f.get("levels", [])) + len(f.get("generated_levels", [])) for f in doc.get("factors", []))
        cur.execute("SELECT COUNT(*) FROM cases WHERE package=?", (pkg,))
        ccount = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM claims WHERE package=?", (pkg,))
        clcount = cur.fetchone()[0]
        cur.execute("SELECT run_id FROM runs WHERE package=? AND is_latest=1", (pkg,))
        row = cur.fetchone()
        cur.execute("INSERT OR REPLACE INTO themes VALUES (?,?,?,?,?,?,?,?)",
                    (pkg, doc.get("target"), fcount, lcount, ccount, clcount,
                     row[0] if row else None, doc.get("status")))

    cur.execute("INSERT OR REPLACE INTO meta VALUES ('target','8.0.22')")
    cur.execute("INSERT OR REPLACE INTO meta VALUES ('built_from','catalog/plans/evidence/claims')")
    con.commit()
    counts = {}
    for table in ("themes", "factors", "levels", "cases", "case_results", "steps", "claims", "runs"):
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        counts[table] = cur.fetchone()[0]
    con.close()
    return counts


def diagnostics_state(step, skipped=False):
    """诊断观测形态（fix-04 A06）。

    - not_executed：步骤被跳过，诊断区与本步骤无关；
    - unknown     ：采集失败 / 来源不可靠 / 旧档缺总数（禁止当作「无诊断」）；
    - empty       ：已执行、采集可靠且总数为 0；
    - nonempty    ：已执行、采集可靠且总数 > 0。
    """
    if skipped:
        return "not_executed"
    count = step.get("diagnostics_count")
    if step.get("diagnostics_error") or step.get("diagnostics_source_unclear") or count is None:
        return "unknown"
    return "empty" if count == 0 else "nonempty"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    counts = build(args.out)
    print(json.dumps({"index": str(args.out), "counts": counts}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
