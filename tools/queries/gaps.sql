-- gaps：哪些仍缺证据（计划减去已验证项）
-- 参数：:package, :include_superseded, :limit
SELECT 'case' AS kind, cr.package, cr.case_id AS ref_id, cr.terminal_state AS state,
       coalesce(cr.reason, '') AS detail
FROM v_results cr
WHERE cr.terminal_state <> 'as_expected'
  AND (:package IS NULL OR cr.package = :package)
UNION ALL
-- fix-05 05-05：默认不把已被替代的历史结论列为当前缺口；
-- :include_superseded=1 时历史结论重新出现，并在 detail 标注「已被替代」。
SELECT 'claim' AS kind, c.package, c.claim_id AS ref_id, c.status AS state,
       CASE WHEN coalesce(m.historical,0) = 1 OR coalesce(m.superseded_by_json,'[]') <> '[]'
            THEN '【已被替代的历史解释，不参与默认裁决】'
                 || coalesce(c.conflict_basis, c.criterion_note, '')
            ELSE coalesce(c.conflict_basis, c.criterion_note, '') END AS detail
FROM claims c LEFT JOIN claim_meta m USING(claim_id)
WHERE c.status <> 'verified'
  AND (:include_superseded = 1
       OR NOT (coalesce(m.historical,0) = 1 OR coalesce(m.superseded_by_json,'[]') <> '[]'))
  AND (:package IS NULL OR c.package = :package)
UNION ALL
SELECT 'factor' AS kind, f.package, f.factor_id AS ref_id, 'no_verified_case' AS state,
       '该因子没有任何 as_expected 用例' AS detail
FROM factors f
WHERE NOT EXISTS (
        SELECT 1 FROM case_factors cf JOIN v_results cr ON cr.case_id = cf.case_id
        WHERE cf.factor_id = f.factor_id AND cr.terminal_state = 'as_expected')
  AND (:package IS NULL OR f.package = :package)
UNION ALL
SELECT 'level' AS kind, l.package, l.level_id AS ref_id, 'no_case_binding' AS state,
       '该取值未绑定到用例，需核对现有步骤或补测' AS detail
FROM levels l
WHERE (:package IS NULL OR l.package=:package)
  AND NOT EXISTS (SELECT 1 FROM case_factors f WHERE f.level_id=l.level_id)
ORDER BY kind, package, ref_id
LIMIT coalesce(:limit, 50);
