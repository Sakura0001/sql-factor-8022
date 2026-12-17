# S-neg-diagnostics · 合成主题

## 1. 问题与范围

## 2. 因子与取值

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|
| clm.S-neg-diagnostics.zero-diagnostics | CREATE TABLE 语句不产生任何诊断。 | {"statement": "CREATE TABLE"} | `run.S-neg-diagnostics.20260101T000000Z.syn1` | 1 | `cas.S-neg-diagnostics.diagnostics-empty.0001` |
| clm.S-neg-diagnostics.zero-warnings | DROP TABLE IF EXISTS 对不存在的表没有警告。 | {"statement": "DROP TABLE IF EXISTS"} | `run.S-neg-diagnostics.20260101T000000Z.syn1` | 1 | `cas.S-neg-diagnostics.warnings-empty-with-note.0002` |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|

## 6. 缺口与未覆盖

## 7. 复现与取证
