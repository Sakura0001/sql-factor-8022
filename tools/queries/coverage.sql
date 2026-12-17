-- Match factor and level on the same binding. Keep unclaimed and unexecuted cases.
-- 参数：:package, :case_id, :factor_id, :level_id, :binding_role, :include_superseded, :limit, :offset
SELECT c.package,c.case_id,c.scenario_id,c.notes,c.expect,c.factors_json,
       v.run_id,v.terminal_state,v.outcome,
       v.reason_code AS reason_code, v.divergence_json AS divergence_json,
       -- fix-05 05-05：默认只列当前有效结论（historical=0 且未被替代）；
       -- 已被替代的历史解释单列在 historical_claim_ids / historical_claim_replacements，
       -- 只有显式 :include_superseded=1 才回到 claim_ids。
       (SELECT group_concat(x.claim_id, ',') FROM (
            SELECT DISTINCT e.claim_id FROM claim_links e
            LEFT JOIN claim_meta m ON m.claim_id = e.claim_id
            WHERE e.run_id=v.run_id AND e.case_id=c.case_id
              AND (:include_superseded = 1
                   OR (coalesce(m.historical,0) = 0
                       AND coalesce(m.superseded_by_json,'[]') = '[]'))
            ORDER BY 1
       ) x) AS claim_ids,
       (SELECT group_concat(x.claim_id, ',') FROM (
            SELECT DISTINCT e.claim_id FROM claim_links e
            LEFT JOIN claim_meta m ON m.claim_id = e.claim_id
            WHERE e.run_id=v.run_id AND e.case_id=c.case_id
              AND (coalesce(m.historical,0) = 1
                   OR coalesce(m.superseded_by_json,'[]') <> '[]')
            ORDER BY 1
       ) x) AS historical_claim_ids,
       (SELECT group_concat(h.claim_id || '=>' || coalesce(h.superseded_by_json,'[]'), ';')
          FROM (SELECT DISTINCT e.claim_id, m.superseded_by_json
                  FROM claim_links e LEFT JOIN claim_meta m ON m.claim_id = e.claim_id
                 WHERE e.run_id=v.run_id AND e.case_id=c.case_id
                   AND (coalesce(m.historical,0) = 1
                        OR coalesce(m.superseded_by_json,'[]') <> '[]')) h
       ) AS historical_claim_replacements
FROM cases c LEFT JOIN v_results v ON v.case_id=c.case_id
WHERE (:package IS NULL OR c.package=:package)
 AND (:case_id IS NULL OR c.case_id=:case_id)
 AND ((:factor_id IS NULL AND :level_id IS NULL AND :binding_role IS NULL) OR EXISTS (
     SELECT 1 FROM case_factors f WHERE f.case_id=c.case_id
        AND (:factor_id IS NULL OR f.factor_id=:factor_id)
        AND (:level_id IS NULL OR f.level_id=:level_id)
        AND :binding_role IS NULL)
   OR (:binding_role IS NOT NULL AND EXISTS (
     SELECT 1 FROM case_binding_factors bf WHERE bf.case_id=c.case_id
        AND bf.role=:binding_role
        AND (:factor_id IS NULL OR bf.factor_id=:factor_id)
        AND (:level_id IS NULL OR bf.level_id=:level_id))))
ORDER BY c.package,c.case_id
LIMIT :limit OFFSET :offset;
