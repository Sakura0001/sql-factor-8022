# 结论总表（合成夹具）

| 结论 ID | 主题 | 状态 | 结论 | 证据用例数 | run_id |
|---|---|---|---|---|---|
| clm.S-pos-nocriterion.declaration-accepted | S-pos-nocriterion | observed | INT 列的声明在 8.0.22 上被接受。 | 1 | `run.S-pos-nocriterion.20260101T000000Z.syn1` |
| clm.S-pos-nocriterion.generated-value | S-pos-nocriterion | verified | VIRTUAL 生成列 g 在写入 X'41' 后回读为 41000000。 | 1 | `run.S-pos-nocriterion.20260101T000000Z.syn1` |
| clm.S-pos-constraint.unique-enforced | S-pos-constraint | verified | UNIQUE 唯一索引在 8.0.22 上生效：插入重复值被拒绝（1062），约束起作用。 | 1 | `run.S-pos-constraint.20260101T000000Z.syn1` |
| clm.S-pos-unrelated.foreign-key | S-pos-unrelated | verified | INT 列在 context-foreign-key 外键上下文中被接受。 | 1 | `run.S-pos-unrelated.20260101T000000Z.syn1` |
| clm.S-pos-unrelated.wrong-subject | S-pos-unrelated | verified | GEOMETRY 列在 ST_GeomType 下返回类型名，排序规则为 utf8mb4_0900_ai_ci。 | 1 | `run.S-pos-unrelated.20260101T000000Z.syn1` |
| clm.S-pos-brokenref.value | S-pos-brokenref | verified | INT 列写入 1 后回读为 1。 | 1 | `run.S-pos-brokenref.20260101T000000Z.syn1` |
| clm.S-pos-brokenref.missing-run | S-pos-brokenref | verified | INT 列写入 2 后回读为 2。 | 1 | `run.S-pos-brokenref.20260101T000000Z.syn1` |
| clm.S-pos-version.value | S-pos-version | verified | INT 列的声明在 8.0.22 上被接受。 | 1 | `run.S-pos-version.20260101T000000Z.syn1` |
| clm.S-pos-version.foreign-evidence | S-pos-version | verified | INT 列在历史快照上被接受。 | 1 | `run.S-pos-version.20260101T000000Z.syn1` |
| clm.S-pos-stale.value | S-pos-stale | verified | INT 列写入 1 后回读为 1。 | 1 | `run.S-pos-stale.20260101T000000Z.old` |
| clm.S-pos-diagnostics.zero-diagnostics | S-pos-diagnostics | verified | DROP TABLE IF EXISTS 对不存在的表不产生任何诊断。 | 1 | `run.S-pos-diagnostics.20260101T000000Z.syn1` |
| clm.S-pos-diagnostics.zero-warnings | S-pos-diagnostics | verified | CREATE TABLE 语句没有警告。 | 1 | `run.S-pos-diagnostics.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.observed-all-skipped | S-pos-evidence-use | observed | 写入 X'41' 后 HEX(b) 回读为 41。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.verified-contradiction | S-pos-evidence-use | verified | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.recheck-missing-step | S-pos-evidence-use | observed | BINARY(4) 列建表后回查 HEX(b)。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.skipped-in-observed-bucket | S-pos-evidence-use | observed | BINARY(4) 列写入 X'41' 成功。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.metadata-mismatch | S-pos-evidence-use | observed | BINARY(4) 列声明被接受。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.verified-without-support | S-pos-evidence-use | verified | BINARY(4) 列声明被接受。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.evidence-uses-mismatch | S-pos-evidence-use | observed | BINARY(4) 列声明被接受。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
| clm.S-pos-evidence-use.verified-cites-skipped | S-pos-evidence-use | verified | BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。 | 1 | `run.S-pos-evidence-use.20260101T000000Z.syn1` |
