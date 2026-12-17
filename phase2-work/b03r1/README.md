# Phase 2 B03R1 返修索引

B03R1 仅返修 X03、X04、X05、X07–X16 与 G2；基于 B03 新副本，只写 phase2-work 新目录；R6、旧包、旧证据、计划与 reviews 只读；未启动 C、后备或白盒。

- 新候选：`phase2-work/candidate-b03r1/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b03r1.zip`（SHA-256 `a8614508939a35c15033317b1ffc793e5d0cc144f00689f04fd0ebf5c1abd86f`；候选摘要 `d5ddd2603169cc1295aa64642f529931b064a99718e83225fa78f41cc871723d`）
- 新交接：`phase2-work/handoff/p2-b03r1.md`
- 逐项修复映射：`phase2-work/b03r1/repair-map.json`
- 13 张 X 卡 + G2：`phase2-work/b03r1/<卡号>/result.json`
- 同批日志：`phase2-work/b03r1/logs/command-results.json`（124 项命令）
- 路由：`check_routes.py` 225 事实/450 查询；`phase2-work/b03r1/logs/check-routes.json`
- 源库/运行审计：`phase2-work/b03r1/logs/inspect-b03r1.json`（22 runs/11 对/1,074 步）
- 新跑规格/运行：`p2-b03r1-group{1,2,3}.json` 与 `runs/p2-b03r1-group{1,2,3}-{a,b}.json`
- B03R1 专项/负例：`.../clean-artifacts/output__p2__b03r1-checks.json`、`...__b03r1-negative.json`
- G2：`.../output__p2__g2-checks.json`（69 断言）、`...__g2-negative.json`（4/4）、`phase2-work/b03r1/G2/result.json`
- 卡检查/构建器回归：`phase2-work/b03r1/logs/cards-check.json`、`.../build-cards-negative.json`
- 保留清单：`phase2-work/b03r1/logs/preserved.json`（3,563 个文件 + 9 个旧候选摘要）
- 差异：`phase2-work/b03r1/changes-vs-b03.tsv`
