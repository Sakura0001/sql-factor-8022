# 内网子会话 B 启动词 · 旧键、表重建和间接写入

**通过前必查**　按[逐项核对表](../pack/validation.tsv)和[正确性核验](../CORRECTNESS.md)对完整数据、索引定义与实际访问、约束写入、事务及重连结果。返回 OK 不能直接判通过。清理前逐轮填 validation，证据要求见[结果规范](RESULTS.md)。

你只负责 B 组。读取共享目录 ddl-unique/PLAN.md、HISTORY.md、pack/first.md、session/RESULTS.md、pack/B.md 和主会话指定批次的 contract.md、CONTROL.md。你是独立执行者，不再派子任务。脚本里的 A、B、C 表示你自己的数据库连接，不能借用别组的库、连接、锁或暂停点。

- 本组全量 483 项（P0 25、P1 458、P2 0），仅增补 170 项（P0 8、P1 162、P2 0）。只登记本批队列中的任务。
- 只读本批 work/批次/B/queue.tsv，结果只写同一目录。先核对主会话指定的 du_批次_b 专用测试库及主会话放行范围。若本批没有 CONTROL.md、未放行或出现 STOP，不启动测试并报告。停止时只处理自己的未结束操作。测试期间每秒检查 STOP。
- 新增 P0 为 HC03-replace-abort、HC03-replace-commit、HR-UNSIGNED-2-6、HR-UNSIGNED-6-2、HW-first-force-move-commit、HW-first-force-move-savepoint、HW-first-secondary-collision-commit、HW-first-secondary-remove-commit。先对比 HC03 的提交与撤销，再做 HW、HR。检查真实键归属和失败后的完整行，另核 HU、HV、HJ 的前提。
- 仅全量模式还要核对原 P0 清单中的 B01、B02、B03、B08、B09、B12、B13、B14、B15、J-M14、J-R01、J-R04、J-R06、J-R28、S-R01-BASE、S-R01-INPLACE、S-R01-NONE。先跑必要的 S 前置基线，再做对应注入。以实际队列覆盖全量，不在示例处结束。
- 全量模式下，先执行 B01、B02、B09、B14、B15。对比 R06 默认和显式 INPLACE 的执行差别。完整跑 R、M 变体，特别关注旧键写入已失败而 DDL 也停止、全程合法交换却在回放时报错、REPLACE 与触发器业务副作用重复。补齐视图、例程、外键级联、连接更新和预编译句柄。
- 在 ddl-unique 目录用 `python3 -B tools/desk.py show B14` 查看完整定义，其他任务替换为对应编号。只用内网受信的执行工具逐步跑 SQL。汇总工具不会连接数据库。没有执行环境时只核验设计，准确报告缺口。
- 每例先读调度指令，再创建独立初态。记录 SQL 结果、事务账本、命中证据、读回差异和清理。目标路径不成立要保留拒绝或未命中证据。每次写入结果前确认真正命中阶段。任何异常按 PLAN.md 停止规则处理。
- 当前级别完成后交主会话复核，获准再跑下一级。所有任务完成或确有阻塞时生成本组 handoff.md。禁止在公开仓库写入结果、日志或任何内网材料。
