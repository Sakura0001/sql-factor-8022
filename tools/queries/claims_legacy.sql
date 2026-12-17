-- claims（05-04 之前的口径）：索引的 claim_links 没有 effective_use 列时使用。
-- 只在一次性合成索引或尚未按 05-04 重建的旧索引上生效；正式索引一律走 claims.sql。
-- 参数：:package, :status, :claim_id, :limit, :offset
SELECT c.claim_id, c.package, c.status, c.independent_criterion, c.statement,
       c.conditions_json, c.criterion_note, c.conflict_basis, c.notes_json, c.approved_by,
       c.run_id, m.assertion_scope, m.evidence_contract, m.evidence_use_contract,
       coalesce(m.historical, 0) AS historical,
       m.applicable_version AS applicable_version,
       m.adjudication_json AS adjudication_json,
       coalesce(m.superseded_by_json, '[]') AS superseded_by_json,
       coalesce(m.supersedes_json, '[]') AS supersedes_json,
       (SELECT COUNT(se.step_id) FROM claim_links se WHERE se.claim_id = c.claim_id) AS evidence_steps,
       (SELECT COUNT(DISTINCT ce.case_id) FROM claim_links ce WHERE ce.claim_id = c.claim_id) AS evidence_cases,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'support') AS support_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'observe') AS observe_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'contradict') AS contradict_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'prepare') AS prepare_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'recheck') AS recheck_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'skipped') AS skipped_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'case') AS legacy_case_links,
       (SELECT COUNT(DISTINCT ce.case_id) FROM claim_contrary ce WHERE ce.claim_id = c.claim_id) AS contrary_cases
FROM claims c LEFT JOIN claim_meta m USING(claim_id)
WHERE (:package IS NULL OR c.package = :package)
  AND (:status IS NULL OR c.status = :status)
  AND (:claim_id IS NULL OR c.claim_id = :claim_id)
ORDER BY c.package, c.claim_id
LIMIT coalesce(:limit, 10) OFFSET coalesce(:offset, 0);
