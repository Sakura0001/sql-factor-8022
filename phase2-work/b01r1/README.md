# Phase 2 B01R1 返修结果索引

B01R1 只在 B01 新副本返修 27 卡：9 个 T 类型、17 个 E 复核、X06/Q10；Q09 以 `P2-Q09` 支持记录给出。B02/B03/G2/C/后备未启动。A01–A03、B01、R6、原库、计划与 reviews 保留。

- 新候选：`phase2-work/candidate-b01r1/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b01r1.zip`（SHA-256 `45fb59ffceb796c64458dcbe121afcbcf3c8c5af1781c60d09a203697efd9a2d`；候选摘要 `d60d3ce805d8f44e0cb28b351ddffbb49403ee35575865cfb8db5a07557ba478`）
- 新交接：`phase2-work/handoff/p2-b01r1.md`
- 新卡路径：`phase2-work/b01r1/<卡号>/result.json`（27 张）
- 同批日志：`phase2-work/b01r1/logs/command-results.json`（85 项命令）
- 干净包产物：`phase2-work/b01r1/logs/clean-artifacts/`
- 源库审计：`phase2-work/b01r1/logs/inspect-b01r1.json`
- 卡/依赖/来源/日志检查：`phase2-work/b01r1/logs/cards-check.json`
- 构建器回归：`phase2-work/b01r1/logs/build-cards-negative.json`
- 复核反例专项：`phase2-work/b01r1/logs/review-mutations.json`
- A01–A03/B01 保留清单：`phase2-work/b01r1/logs/preserved.json`（含 A03/B01 候选摘要）
- 变化：`phase2-work/b01r1/changes-vs-b01.tsv`、`changes-vs-r6.tsv`

修复要点：E-B02/V03/B06/V06 降级为相关/观察并按条件拆项；E-B11 保留 X02 字节重复键对照及主键/序列/字面量差异说明；其余 E 不变或保留观察；9 张 T 卡 gaps 展平、r6_comparison 增加逐事实条件差异；X06 每轮绑定模式/DDL/种子/前后行/即时诊断级别代码；Q09 绑定 R5 run_id/SET NAMES/DDL/写入/读回及深库 DDL；旧新负例 13 项。
