-- evidence：结论怎么来的（按用例与步骤取前置 SQL、预期、实测、警告与错误）
-- 参数：:case_id, :run_id, :claim_id, :step_id, :use, :full, :limit, :offset
--
-- :claim_id 给出时的默认口径（fix-03 任务 06；fix-05 05-04 补充声明/实际用途）：
--   * 只返回**被该结论引用的步骤**（claim_links 中 step_id 非空的行）；
--   * use 列是**实际可用用途**（effective_use）：support / observe / contradict /
--     prepare / recheck / skipped / pending（待审）；declared_use 是发布者声明的用途，
--     两者不同即说明「声明支持但实际只能观察」之类的降级，必须同时可见；
--   * bucket 是归档所在桶（evidence / observed_evidence / preparation_evidence /
--     recheck_evidence / skipped_evidence / contrary_evidence）；
--   * independent_criterion / criterion_level / target_criterion_json 说明这一步有没有
--     独立判据、判据在步骤级还是用例级 conflict_target 级；
--   * :full=1 时额外返回这些用例的完整上下文（准备、清理与未被引用的步骤，use='context'）；
--   * 结论尚未迁移（只有整例引用 legacy-case-level/1）时仍返回整例，use='case'；
--   * :use 为逗号分隔的用途列表，**按 effective_use 过滤**（context / case 行不带用途）。
-- executed=0 表示该步骤在运行中被跳过：它没有执行结果，不得当作执行成功。
SELECT s.run_id, s.case_id, s.step_id, s.seq, s.phase, s.sql, s.expected_json, s.errno,
       s.message, s.sqlstate, s.sqlstate_available, s.affected, s.rows_json, s.fields_json,
       s.diagnostics_json, s.ms, s.verdict, s.basis, s.skipped, s.skip_reason,
       CASE WHEN s.skipped = 1 OR s.verdict = 'skipped' THEN 0 ELSE 1 END AS executed,
       cr.terminal_state, cr.outcome, cr.reason,
       coalesce(lk.effective_use, CASE WHEN lc.has_step = 0 THEN 'case' ELSE 'context' END) AS use,
       lk.declared_use AS declared_use,
       lk.effective_use AS effective_use,
       lk.effective_use_reason AS effective_use_reason,
       lk.bucket AS bucket,
       lk.independent_criterion AS independent_criterion,
       lk.criterion_level AS criterion_level,
       lk.target_criterion_json AS target_criterion_json,
       coalesce(lk.link_rows, 0) AS link_rows,
       CASE WHEN lk.step_id IS NOT NULL THEN 1 ELSE 0 END AS cited
FROM steps s
JOIN case_results cr ON cr.case_id = s.case_id AND cr.run_id = s.run_id
LEFT JOIN (SELECT l.claim_id, l.run_id, l.case_id, l.step_id, l.use, l.declared_use,
                  l.effective_use, l.effective_use_reason, l.bucket, l.independent_criterion,
                  l.criterion_level, l.target_criterion_json, cnt.link_rows
             FROM claim_links l
             JOIN (SELECT claim_id, run_id, case_id, step_id, MIN(rowid) AS rid,
                          COUNT(*) AS link_rows
                     FROM claim_links
                    WHERE claim_id = :claim_id AND step_id IS NOT NULL
                    GROUP BY claim_id, run_id, case_id, step_id) cnt
               ON cnt.rid = l.rowid) lk
       ON lk.run_id = s.run_id AND lk.case_id = s.case_id AND lk.step_id = s.step_id
LEFT JOIN (SELECT claim_id, run_id, case_id,
                  MAX(CASE WHEN step_id IS NOT NULL THEN 1 ELSE 0 END) AS has_step
             FROM claim_links
            WHERE claim_id = :claim_id
            GROUP BY claim_id, run_id, case_id) lc
       ON lc.run_id = s.run_id AND lc.case_id = s.case_id
WHERE (:case_id IS NULL OR s.case_id = :case_id)
  AND ((:run_id IS NULL AND EXISTS (SELECT 1 FROM runs r WHERE r.run_id = s.run_id AND r.is_latest = 1))
       OR s.run_id = :run_id)
  AND (:step_id IS NULL OR s.step_id = :step_id)
  AND (:claim_id IS NULL OR (
        lk.step_id IS NOT NULL
        OR (:full = 1 AND lc.case_id IS NOT NULL)
        OR (lc.case_id IS NOT NULL AND lc.has_step = 0)))
  AND (:use IS NULL OR (lk.effective_use IS NOT NULL
                        AND instr(',' || :use || ',', ',' || lk.effective_use || ',') > 0))
ORDER BY s.run_id, s.case_id, s.seq
LIMIT coalesce(:limit, 50) OFFSET coalesce(:offset, 0);
