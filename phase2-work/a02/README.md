# Phase 2 A02 返修结果索引

A01 的交接、ZIP、根目录 result 卡和证据均保留；A02 修复只写入 `phase2-work/` 下的新路径。

- 新候选：`phase2-work/candidate-a02/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-a02.zip`（SHA-256 `c97b1ef3e2dd320704c1894dd331deecfc45b680e310a0b93ccec8b093ea1095`）
- 新交接：`phase2-work/handoff/p2-a02.md`
- 新卡路径：`phase2-work/a02/<卡号>/result.json`（13 张；A01 原卡仍在 `phase2-work/<卡号>/result.json`，另存于 `phase2-work/a01-snapshot/cards/`）
- 真实命令日志：`phase2-work/a02/logs/command-results.json`（52 项命令全部 exit 0）
- 干净包产物副本：`phase2-work/a02/logs/clean-artifacts/`
- 源库核对：`phase2-work/a02/logs/inspect-a02.json`
- A01 快照：`phase2-work/a01-snapshot/`（原卡、A01 构建脚本）

A02 结果卡由 `phase2-work/tools/build_result_cards.py` 读取 `command-results.json` 生成；缺命令、命令失败、ZIP 哈希不符或候选摘要过期时不会生成全绿卡。
