# 结论总表（合成夹具）

| 结论 ID | 主题 | 状态 | 结论 | 证据用例数 | run_id |
|---|---|---|---|---|---|
| clm.S-neg-declaration.declaration | S-neg-declaration | verified | INT 列声明后 DATA_TYPE 为 int。 | 1 | `run.S-neg-declaration.20260101T000000Z.syn1` |
| clm.S-neg-reject.unique-enforced | S-neg-reject | verified | UNIQUE 唯一索引生效：插入重复值被拒绝（1062）。 | 1 | `run.S-neg-reject.20260101T000000Z.syn1` |
| clm.S-neg-criterion-scope.declaration-and-observation | S-neg-criterion-scope | verified | INT 列可声明普通索引；VIRTUAL 生成列 g 在 information_schema 中可见。 | 1 | `run.S-neg-criterion-scope.20260101T000000Z.syn1` |
| clm.S-neg-diagnostics.zero-diagnostics | S-neg-diagnostics | verified | CREATE TABLE 语句不产生任何诊断。 | 1 | `run.S-neg-diagnostics.20260101T000000Z.syn1` |
| clm.S-neg-diagnostics.zero-warnings | S-neg-diagnostics | verified | DROP TABLE IF EXISTS 对不存在的表没有警告。 | 1 | `run.S-neg-diagnostics.20260101T000000Z.syn1` |
| clm.S-neg-evidence-use.observed-executed | S-neg-evidence-use | observed | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | 1 | `run.S-neg-evidence-use.20260101T000000Z.syn1` |
| clm.S-neg-evidence-use.conflict-executed | S-neg-evidence-use | conflict | BINARY(4) 列写入 X'4142' 时实测报 1406，与手册描述不一致。 | 1 | `run.S-neg-evidence-use.20260101T000000Z.syn1` |
| clm.S-neg-evidence-use.verified-buckets | S-neg-evidence-use | verified | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | 1 | `run.S-neg-evidence-use.20260101T000000Z.syn1` |
