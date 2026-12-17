-- factors：该测什么（因子、等级、适用前提、关联角色与已验证情况）
-- 参数：:package, :factor_id, :role, :limit, :offset
-- 角色口径（fix-03 任务 11）：
--   role_count       —— 该因子在**绑定级**（case_binding_factors）出现过的角色数，精确到实体；
--   case_role_count  —— 旧口径：与该因子同用例出现过的角色数（整例共现，可能跨列，
--                       仅保留用于兼容旧调用，不得用它拼「输入 × 主体」的组合）。
SELECT f.factor_id, f.package, f.name, f.unit, f.value_type, f.applicable_when, f.status,
       (SELECT COUNT(*) FROM levels l WHERE l.factor_id = f.factor_id) AS level_count,
       (SELECT COUNT(*) FROM case_factors cf WHERE cf.factor_id = f.factor_id) AS case_count,
       (SELECT COUNT(*) FROM case_binding_factors bf WHERE bf.factor_id = f.factor_id) AS binding_count,
       (SELECT COUNT(*) FROM case_factors cf
          JOIN v_results cr ON cr.case_id = cf.case_id
         WHERE cf.factor_id = f.factor_id AND cr.terminal_state = 'as_expected') AS as_expected_cases,
       (SELECT COUNT(DISTINCT bf.role) FROM case_binding_factors bf
         WHERE bf.factor_id = f.factor_id) AS role_count,
       (SELECT COUNT(DISTINCT cb.role) FROM case_bindings cb
          JOIN case_factors cf ON cf.case_id = cb.case_id
         WHERE cf.factor_id = f.factor_id) AS case_role_count
FROM factors f
WHERE (:package IS NULL OR f.package = :package)
  AND (:factor_id IS NULL OR f.factor_id = :factor_id)
  AND (:role IS NULL OR EXISTS (
        SELECT 1 FROM case_binding_factors bf
        WHERE bf.factor_id = f.factor_id AND bf.role = :role)
      OR (:role IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM case_binding_factors bf2 WHERE bf2.factor_id = f.factor_id)
          AND EXISTS (
            SELECT 1 FROM case_bindings cb JOIN case_factors cf ON cf.case_id = cb.case_id
            WHERE cf.factor_id = f.factor_id AND cb.role = :role)))
ORDER BY f.package, f.factor_id
LIMIT coalesce(:limit, 10) OFFSET coalesce(:offset, 0);
