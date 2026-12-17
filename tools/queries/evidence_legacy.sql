-- evidence（05-04 之前的口径）：索引的 claim_links 没有 declared_use / effective_use / bucket 列时使用。
-- 只在一次性合成索引或尚未按 05-04 重建的旧索引上生效；lookup.py 会同时在 stderr 提示
-- 「索引未按 05-04 重建」，正式索引一律走 evidence.sql。
-- 参数：:case_id, :run_id, :claim_id, :step_id, :use, :full, :limit, :offset
SELECT s.run_id, s.case_id, s.step_id, s.seq, s.phase, s.sql, s.expected_json, s.errno,
       s.message, s.sqlstate, s.sqlstate_available, s.affected, s.rows_json, s.fields_json,
       s.diagnostics_json, s.ms, s.verdict, s.basis, s.skipped, s.skip_reason,
       CASE WHEN s.skipped = 1 OR s.verdict = 'skipped' THEN 0 ELSE 1 END AS executed,
       cr.terminal_state, cr.outcome, cr.reason,
       coalesce(lk.use, CASE WHEN lc.has_step = 0 THEN 'case' ELSE 'context' END) AS use,
       CASE WHEN lk.step_id IS NOT NULL THEN 1 ELSE 0 END AS cited
FROM steps s
JOIN case_results cr ON cr.case_id = s.case_id AND cr.run_id = s.run_id
LEFT JOIN (SELECT claim_id, run_id, case_id, step_id, MIN(use) AS use
             FROM claim_links
            WHERE claim_id = :claim_id AND step_id IS NOT NULL
            GROUP BY claim_id, run_id, case_id, step_id) lk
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
  AND (:use IS NULL OR (lk.use IS NOT NULL
                        AND instr(',' || :use || ',', ',' || lk.use || ',') > 0))
ORDER BY s.run_id, s.case_id, s.seq
LIMIT coalesce(:limit, 50) OFFSET coalesce(:offset, 0);
