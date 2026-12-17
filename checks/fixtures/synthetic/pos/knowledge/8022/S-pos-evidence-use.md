# S-pos-evidence-use · 合成主题

## 1. 问题与范围

## 2. 因子与取值

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|
| clm.S-pos-evidence-use.verified-contradiction | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `cas.S-pos-evidence-use.contradict.0002` |
| clm.S-pos-evidence-use.verified-without-support | BINARY(4) 列声明被接受。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `-` |
| clm.S-pos-evidence-use.verified-cites-skipped | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `cas.S-pos-evidence-use.contradict.0002` |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|
| clm.S-pos-evidence-use.observed-all-skipped | 写入 X'41' 后 HEX(b) 回读为 41。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `-` |
| clm.S-pos-evidence-use.recheck-missing-step | BINARY(4) 列建表后回查 HEX(b)。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `-` |
| clm.S-pos-evidence-use.skipped-in-observed-bucket | BINARY(4) 列写入 X'41' 成功。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `-` |
| clm.S-pos-evidence-use.metadata-mismatch | BINARY(4) 列声明被接受。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `cas.S-pos-evidence-use.contradict.0002` |
| clm.S-pos-evidence-use.evidence-uses-mismatch | BINARY(4) 列声明被接受。 | {"type": "BINARY(4)"} | `run.S-pos-evidence-use.20260101T000000Z.syn1` | 1 | `cas.S-pos-evidence-use.contradict.0002` |

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |
|---|---|---|---|---|---|

## 6. 缺口与未覆盖

## 7. 复现与取证
