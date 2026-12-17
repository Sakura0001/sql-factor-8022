-- resolve：这个字符串指什么（因子、等级、结论、实体）
-- 参数：:name（必填），:limit
SELECT name, kind, ref_id, package, detail
FROM names
WHERE lower(name) LIKE '%' || lower(:name) || '%'
   OR lower(ref_id) LIKE '%' || lower(:name) || '%'
ORDER BY
  CASE kind WHEN 'factor' THEN 1 WHEN 'level' THEN 2 WHEN 'claim' THEN 3 ELSE 4 END,
  ref_id
LIMIT coalesce(:limit, 10);
