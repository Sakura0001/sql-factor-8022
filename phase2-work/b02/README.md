# Phase 2 B02 结果索引

B02 在 B01R3 独立副本上新增 13 张函数卡（HEX、CONCAT、TRIM、CAST、COALESCE、IFNULL、ROUND、DATE_ADD、JSON_EXTRACT、COUNT、SUM、ROW_NUMBER、RANK）与 C00 排序语义小样，共 14 卡；A03/B01 的 40 记录、121 事实、87 claim、17 E 复核与 27 张 B01 卡、13 张 A03 卡保留。仅做 B02；B03、G2、C、后备未启动。R6、原库、旧版、计划与 reviews 未改。

- 新候选：`phase2-work/candidate-b02/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b02.zip`（SHA-256 `980ff8f570f0e48dc9a4f1afd1972412dee4a2c44fd5a9a203f8f3e844c2e8de`；候选摘要 `5d44ea65159d3d40092e1fe63da86bd6228bd84f84eb1f9e5f32a409ecac1233`）
- 新交接：`phase2-work/handoff/p2-b02.md`
- 14 卡：`phase2-work/b02/<卡号>/result.json`
- 同批日志：`phase2-work/b02/logs/command-results.json`（104 项命令）
- 源库/运行审计：`phase2-work/b02/logs/inspect-b02.json`
- B02 专项与反例：`phase2-work/b02/logs/clean-artifacts/output__p2__b02-checks.json`、`...__b02-negative.json`
- 卡/来源/依赖/日志检查：`phase2-work/b02/logs/cards-check.json`
- 构建器回归：`phase2-work/b02/logs/build-cards-negative.json`
- 复用清单：`phase2-work/b02/reuse-manifest.json`
- 旧版保留清单：`phase2-work/b02/logs/preserved.json`（516 个文件 + A03/B01/B01R1/B01R2/B01R3 候选摘要）
- B01R2→B02 候选差异：`phase2-work/b02/changes-vs-b01r3.tsv`
