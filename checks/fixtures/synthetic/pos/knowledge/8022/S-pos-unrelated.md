# S-pos-unrelated · 合成主题

## 1. 问题与范围

## 2. 因子与取值

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|
| clm.S-pos-unrelated.foreign-key | INT 列在 context-foreign-key 外键上下文中被接受。 | {"type": "INT", "context": "context-foreign-key"} | `run.S-pos-unrelated.20260101T000000Z.syn1` | 1 | `cas.S-pos-unrelated.context-foreign-key.0001` |
| clm.S-pos-unrelated.wrong-subject | GEOMETRY 列在 ST_GeomType 下返回类型名，排序规则为 utf8mb4_0900_ai_ci。 | {"type": "GEOMETRY", "function": "ST_GeomType", "collation": "utf8mb4_0900_ai_ci"} | `run.S-pos-unrelated.20260101T000000Z.syn1` | 1 | `cas.S-pos-unrelated.value.0003` |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|

## 6. 缺口与未覆盖

## 7. 复现与取证
