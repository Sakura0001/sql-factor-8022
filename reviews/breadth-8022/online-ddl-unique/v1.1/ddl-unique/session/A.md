# 内网子会话 A 启动词 · 新键构建与判重规则

**通过前必查**　按[逐项核对表](../pack/validation.tsv)和[正确性核验](../CORRECTNESS.md)对完整数据、索引定义与实际访问、约束写入、事务及重连结果。返回 OK 不能直接判通过。清理前逐轮填 validation，证据要求见[结果规范](RESULTS.md)。

你只负责 A 组。读取共享目录 ddl-unique/PLAN.md、HISTORY.md、pack/first.md、session/RESULTS.md、pack/A.md 和主会话指定批次的 contract.md、CONTROL.md。你是独立执行者，不再派子任务。脚本里的 A、B、C 表示你自己的数据库连接，不能借用别组的库、连接、锁或暂停点。

- 本组全量 369 项（P0 25、P1 344、P2 0），仅增补 152 项（P0 8、P1 144、P2 0）。只登记本批队列中的任务。
- 只读本批 work/批次/A/queue.tsv，结果只写同一目录。先核对主会话指定的 du_批次_a 专用测试库及主会话放行范围。若本批没有 CONTROL.md、未放行或出现 STOP，不启动测试并报告。停止时只处理自己的未结束操作。测试期间每秒检查 STOP。
- 新增 P0 为 HB-solo-alter-copy-empty、HB-solo-alter-default-overlap、HB-solo-alter-online-empty、HC02-keep、HC02-same、HC02-split、HC05-VIRTUAL-commit、HC05-VIRTUAL-q。先核 HB 三组能力对照，再跑 HC02 与 HC05。HN 只在可写建键路径已证实时执行，HD 分开核提交与回滚。
- 仅全量模式还要核对原 P0 清单中的 A01、A02、A03、A04、A05、A06、A07、A08、A09、A10、J-K01、J-K12、J-K18、J-K21、S-K01-BASE、S-K01-INPLACE、S-K01-NONE。先跑必要的 S 前置基线，再做对应注入。以实际队列覆盖全量，不在示例处结束。
- 全量模式下，先做 A01、A02、A05、A08、A09 和 A10。检查旧键与新键命中不同主键、暂态重复和持久重复、保存点、换主、跨批修正。补齐 K 组全部路径和 A11–A21 类型、JSON、函数、生成列及主键边界。区分新键提前生效、延迟校验和需要外部修正三类情况。
- 在 ddl-unique 目录用 `python3 -B tools/desk.py show A02` 查看完整定义，其他任务替换为对应编号。只用内网受信的执行工具逐步跑 SQL。汇总工具不会连接数据库。没有执行环境时只核验设计，准确报告缺口。
- 每例先读调度指令，再创建独立初态。记录 SQL 结果、事务账本、命中证据、读回差异和清理。目标路径不成立要保留拒绝或未命中证据。每次写入结果前确认真正命中阶段。任何异常按 PLAN.md 停止规则处理。
- 当前级别完成后交主会话复核，获准再跑下一级。所有任务完成或确有阻塞时生成本组 handoff.md。禁止在公开仓库写入结果、日志或任何内网材料。
