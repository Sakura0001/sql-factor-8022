# Phase 2 A03 返修结果索引

A01、A02 的交接、ZIP、根目录/A02 卡、候选、日志与历史证据均保留；A03 修复只写入 `phase2-work/` 下的新路径。

- 新候选：`phase2-work/candidate-a03/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-a03.zip`（SHA-256 `f66efa371a2ff520bc7facdf63a3748f7a1dce07b199c2c613d8aa7f1b82e76d`；候选摘要 `b41f615dc593db9c510b072d0cfc2a5fb57275eff5323e65e9aaff695b7e341b`）
- 新交接：`phase2-work/handoff/p2-a03.md`
- 新卡路径：`phase2-work/a03/<卡号>/result.json`（13 张）
- 真实命令日志：`phase2-work/a03/logs/command-results.json`（53 项命令全部 exit 0）
- 干净包产物副本：`phase2-work/a03/logs/clean-artifacts/`
- 源库/绑定核对：`phase2-work/a03/logs/inspect-a03.json`
- 构建器：`phase2-work/a03/tools/build_result_cards_a03.py` / `build_result_cards.py`
- 构建器回归：`phase2-work/a03/logs/build-cards-negative.json`
- A02 保留清单：`phase2-work/a03/logs/a02-preserved.json`

A03 核心改动：`phase2/fact-bindings.json` 独立事实/claim 绑定，查询/反查/审计共用；父级错误传播到子事实；6 个 SUBSTRING 部分摘录仅 source-only 并指向可查询 `package_facts`；Q01 更正为 8 步 4 对，Q04 第五项 BINARY 末单位为 SQL NULL。
