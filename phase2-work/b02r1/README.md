# Phase 2 B02R1 返修索引

B02R1 仅返修 B02 的 13 张函数卡与 C00，共 14 卡。逐事实绑定共享会话/DDL/种子/基准/变化步骤，独立 criteria 校验 SQL/errno/rows/warnings/conditions；新增 16 步×2 双跑补 HEX 内部 00、CONCAT 纯文本端、COALESCE 原值、IFNULL 直接查询、DATE_ADD 物化类型、ROUND 原值。B03、G2、C、后备未启动；R6、旧版、原库、计划与 reviews 只读。

- 新候选：`phase2-work/candidate-b02r1/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b02r1.zip`（SHA-256 `c717f309a99da4fc4cde6f367081f8cc036aac2834d4613a948b6f3be432b913`；候选摘要 `42847b9b7ddcff47a718328f6bd4576b10ff3d25353d2d9b5f684f45392b6bbf`）
- 新交接：`phase2-work/handoff/p2-b02r1.md`
- 14 卡：`phase2-work/b02r1/<卡号>/result.json`
- 同批日志：`phase2-work/b02r1/logs/command-results.json`（104 项命令）
- 源库/运行审计：`phase2-work/b02r1/logs/inspect-b02r1.json`
- B02R1 专项与负例：`phase2-work/b02r1/logs/clean-artifacts/output__p2__b02r1-checks.json`、`...__b02r1-negative.json`
- 卡检查：`phase2-work/b02r1/logs/cards-check.json`
- 构建器回归：`phase2-work/b02r1/logs/build-cards-negative.json`
- 复用清单：`phase2-work/b02r1/reuse-manifest.json`
- 旧版保留清单：`phase2-work/b02r1/logs/preserved.json`（588 个文件 + A03/B01/B01R1/B01R2/B01R3/B02 候选摘要）
- 候选差异：`phase2-work/b02r1/changes-vs-b02.tsv`
