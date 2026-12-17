# Phase 2 B02R2 离线小修索引

B02R2 仅做原 B02 14 卡的离线小修：从最终 facts 补齐 6 个 aliases（174 事实/348 路由），修旧错绑测试空操作，订正 HEX.binary-edge、CONCAT 对照引用、IFNULL 两表/包装、SUM.group COUNT 区别，并记录同卡部分失效的 behavior 边界。未重跑数据库；B03、G2、C、后备未启动。

- 新候选：`phase2-work/candidate-b02r2/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b02r2.zip`（SHA-256 `15e9ba2e7823735617ed25ead82eb497c41acd58517224c01b40e6c2bc17f1aa`；候选摘要 `dfabda2e4bf00d8ae9a95bc12b9aaa483478751bd51cd5feea3dbe4bbb4efe79`）
- 新交接：`phase2-work/handoff/p2-b02r2.md`
- 14 卡：`phase2-work/b02r2/<卡号>/result.json`
- 同批日志：`phase2-work/b02r2/logs/command-results.json`（108 项命令）
- 路由正例：`check_routes.py` 348/348 通过；日志 `clean.check_routes`
- 源库/运行审计：`phase2-work/b02r2/logs/inspect-b02r2.json`
- 专项与负例：`phase2-work/b02r2/logs/clean-artifacts/` 下 `b02r2-checks`、`b02r1-negative`、`b02-negative`、`b02r2-routes-negative`、`b02r2-boundary`
- 卡检查：`phase2-work/b02r2/logs/cards-check.json`
- 构建器回归：`phase2-work/b02r2/logs/build-cards-negative.json`
- 复用清单：`phase2-work/b02r2/reuse-manifest.json`
- 旧版保留清单：`phase2-work/b02r2/logs/preserved.json`（669 个文件 + A03/B01/B01R1/B01R2/B01R3/B02/B02R1 候选摘要）
- 候选差异：`phase2-work/b02r2/changes-vs-b02r1.tsv`
