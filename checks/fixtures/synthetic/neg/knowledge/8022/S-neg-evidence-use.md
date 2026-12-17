# S-neg-evidence-use · 合成主题

## 1. 问题与范围

## 2. 因子与取值

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|
| clm.S-neg-evidence-use.verified-buckets | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | {"type": "BINARY(4)"} | `run.S-neg-evidence-use.20260101T000000Z.syn1` | 1 | `cas.S-neg-evidence-use.observed.0001` |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|
| clm.S-neg-evidence-use.observed-executed | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | {"type": "BINARY(4)"} | `run.S-neg-evidence-use.20260101T000000Z.syn1` | 1 | `cas.S-neg-evidence-use.observed.0001` |

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|
| clm.S-neg-evidence-use.conflict-executed | BINARY(4) 列写入 X'4142' 时实测报 1406，与手册描述不一致。 | {"type": "BINARY(4)"} | `run.S-neg-evidence-use.20260101T000000Z.syn1` | 1 | `cas.S-neg-evidence-use.conflict.0003` |

## 6. 缺口与未覆盖

## 7. 复现与取证
