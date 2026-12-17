# Phase 2 B01R2 小修结果索引

B01R2 只在 B01R1 新副本小修原 27 卡中的 8 卡（T-BLOB、E-B06、E-V06、E-B02、E-V03、T-TIMESTAMP、T-JSON、T-CHAR）及 fact_comparison 分支校验、汇总。其余 19 卡事实与实测不变。B02/B03/G2/C/后备未启动；未新跑数据库。A01–A03、B01、B01R1、R6、原库、计划与 reviews 保留。

- 新候选：`phase2-work/candidate-b01r2/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b01r2.zip`（SHA-256 `4e39b1396711acc72d54134f81270d799e026b8504735387e62d495ee9a7c93f`；候选摘要 `1cbc0011bf0a5d7f86d98cd92afbdf03710a47b2c055af3f8aacae649c7d243f`）
- 新交接：`phase2-work/handoff/p2-b01r2.md`
- 新卡路径：`phase2-work/b01r2/<卡号>/result.json`（27 张）
- 同批日志：`phase2-work/b01r2/logs/command-results.json`（86 项命令）
- 干净包产物：`phase2-work/b01r2/logs/clean-artifacts/`
- 源库审计：`phase2-work/b01r2/logs/inspect-b01r2.json`
- 卡/依赖/来源/日志检查：`phase2-work/b01r2/logs/cards-check.json`
- 构建器回归：`phase2-work/b01r2/logs/build-cards-negative.json`
- 评审 check_links 输出：`phase2-work/b01r2/logs/check-links.json`
- B01R1 反例复跑：`phase2-work/b01r2/logs/b01r1-review-mutations.json`
- A01–A03/B01/B01R1 保留清单：`phase2-work/b01r2/logs/preserved.json`（含 A03/B01/B01R1 候选摘要）
- 变化：`phase2-work/b01r2/changes-vs-b01r1.tsv`、`changes-vs-b01.tsv`、`changes-vs-r6.tsv`

B01R2 修复：T-BLOB `13-BLOB#B7`；E-B06/E-V06 严格失败后无独立读回；E-B02/E-V03 深库写 A 前已有空串；T-TIMESTAMP/T-JSON/T-CHAR 对照按原 DDL/时区/错误操作/空格数订正；E 汇总为 26 findings（5 citable/21 observed）；嵌套 fact_comparison 校验与不存在/跨类型分支负例。
