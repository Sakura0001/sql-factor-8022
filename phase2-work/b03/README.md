# Phase 2 B03 组合与 G2 索引

B03 从 B02R2 副本开始，新增 13 张组合卡（X03、X04、X05、X07–X16）与单独 G2 验收卡；只写 phase2-work 新目录，未启动 C、后备或白盒；R6、旧证据、计划与 reviews 只读。

- 新候选：`phase2-work/candidate-b03/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b03.zip`（SHA-256 `dfabbc52c85c2f9d2f98f665a368d647982082a5d67cbe863815bb5ecd282360`；候选摘要 `3d9dbe43d1dc5f1ba8ea46ad55c2f0be5e47c3d4886a1d22ada731b120e5dfe9`）
- 新交接：`phase2-work/handoff/p2-b03.md`
- 13 张 X 卡 + G2：`phase2-work/b03/<卡号>/result.json`
- 同批日志：`phase2-work/b03/logs/command-results.json`（123 项命令）
- 路由：`check_routes.py` 212 事实/424 查询；`phase2-work/b03/logs/check-routes.json`
- 源库/运行审计：`phase2-work/b03/logs/inspect-b03.json`（22 runs/11 对/894 步）
- B03 专项/负例：`.../clean-artifacts/output__p2__b03-checks.json`、`...__b03-negative.json`
- B03 新跑：`phase2/evidence/specs/p2-b03-group{1,2,3}.json` 与 `runs/p2-b03-group{1,2,3}-{a,b}.json`
- X07 复用：`p2-b02-c00` 的 A/B runs、C00 spec 与独立 `p2-b03-x07-criteria.json`
- G2：`phase2-work/b03/G2/result.json`、`phase2-work/b03/logs/clean-artifacts/output__p2__g2-checks.json`、`phase2-work/b03/reuse-manifest.json`
- 卡检查：`phase2-work/b03/logs/cards-check.json`
- 构建器回归：`phase2-work/b03/logs/build-cards-negative.json`
- 旧版保留清单：`phase2-work/b03/logs/preserved.json`（2109 个文件 + A03/B01/B01R1/B01R2/B01R3/B02/B02R1/B02R2 候选摘要）
- 候选差异：`phase2-work/b03/changes-vs-b02r2.tsv`
