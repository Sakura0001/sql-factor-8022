-- claims：在这个环境下已知什么（带前提的结论及其证据）
-- 参数：:package, :status, :claim_id, :limit, :offset
-- evidence_* 列按**实际可用用途**（claim_links.effective_use）分别计数；
-- declared_support_steps 是发布者声明为 support 的步骤数，declared_support_not_effective
-- 是其中实际不能当支持证据的条数（声明用途 ≠ 实际用途），两者必须一起看。
-- skipped_steps 是被跳过的引用步骤，它们没有执行结果，不得计入任何“已执行”口径。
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
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.effective_use = 'support') AS support_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.effective_use = 'observe') AS observe_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.effective_use = 'contradict') AS contradict_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.effective_use = 'prepare') AS prepare_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.effective_use = 'recheck') AS recheck_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.effective_use = 'skipped') AS skipped_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.effective_use = 'pending') AS pending_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.declared_use = 'support') AS declared_support_steps,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id
          AND se.declared_use = 'support' AND se.effective_use <> 'support') AS declared_support_not_effective,
       (SELECT COUNT(*) FROM claim_links se WHERE se.claim_id = c.claim_id AND se.use = 'case') AS legacy_case_links,
       (SELECT COUNT(DISTINCT ce.case_id) FROM claim_contrary ce WHERE ce.claim_id = c.claim_id) AS contrary_cases
FROM claims c LEFT JOIN claim_meta m USING(claim_id)
WHERE (:package IS NULL OR c.package = :package)
  AND (:status IS NULL OR c.status = :status)
  AND (:claim_id IS NULL OR c.claim_id = :claim_id)
  -- fix-04 A05：被替代关系随行返回；默认排除由 lookup.py 统一处理（--include-superseded 可追溯）
ORDER BY c.package, c.claim_id
LIMIT coalesce(:limit, 10) OFFSET coalesce(:offset, 0);
