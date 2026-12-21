# 第 33 轮 W02F 语句文档简评

2026-12-17 18:20 按磁盘交接完成独立审阅。接收文档并合入阅读版。当前无法读取 DeepSeek 桌面原会话，尚未确认桌面是否空闲，未派 W03。下次巡检须先核对最新轮次及文件摘要。

[交接](../../../breadth-work/handoff/w02f.md)及 117 个文件的 SHA-256 分别见 received.sha256 与 source.sha256。原件 115 个 ID 均可读，354 个本地链接可解析，版本、类别、别名与本轮计划对应。与原阅读版 106 条互斥，并集等于 tasks.jsonl 的 221 个 W02 entry_id。这个数字包括语句、子句和概念，不能作为全量语法或行为覆盖率。未执行 SQL。

| 新增类别 | 主题 | 阅读版抽查 |
| --- | ---: | --- |
| 管理 | 78 | [SET](../../../docs/sql-8022/admin/15.7-SET.md) 与 SHOW 的多种作用域、权限及结果脱敏 |
| 复合语句 | 20 | [GET DIAGNOSTICS](../../../docs/sql-8022/compound/15.6-GET-DIAGNOSTICS.md) 和 SIGNAL 的顶层用法 |
| 复制 | 10 | [CHANGE MASTER TO](../../../docs/sql-8022/replication/15.4-CHANGE-MASTER-TO.md) 与 START REPLICA 的版本边界 |
| 工具 | 4 | [EXPLAIN](../../../docs/sql-8022/tools/15.8-EXPLAIN.md) 的计划与实际执行 |
| 预处理 | 3 | [PREPARE](../../../docs/sql-8022/prepare/15.5-PREPARE.md) 的参数和句柄 |

## 主要修正

1. 原稿 115 个语法块混有解释文字。示例标题有 217 处旧 verified 字样，其中包括引用等级仅为 observed 的条目。阅读版以 W00 简式语法配合各主题对照，按分支 ID 和 citation 回查，不沿用标题判定。每个新增主题选取或改写一例，标记 document_only。原始材料不变。
2. 70 条记录的 nodes 与 sections 列表存在顺序差异。集合相同，但按位置配对会错引章节。模型改读 statement_context.sections 字典，例如 purge-binary-logs、binary-log 和 reset-master 各自按节点定位。
3. 复合语句的统一限制太宽。[SIGNAL](https://dev.mysql.com/doc/refman/8.0/en/signal.html) 和 [GET CURRENT DIAGNOSTICS](https://dev.mysql.com/doc/refman/8.0/en/get-diagnostics.html) 允许顶层使用。STACKED 依赖活动处理器。补诊断区接收变量。RETURN 样例的 DETERMINISTIC 是示例选择，[函数声明](https://dev.mysql.com/doc/refman/8.0/en/create-procedure.html)另受日志、权限和函数特征限制。
4. [EXPLAIN ANALYZE](https://dev.mysql.com/doc/refman/8.0/en/explain.html) 会实际运行语句，不沿用统一低风险标签。[PREPARE](https://dev.mysql.com/doc/refman/8.0/en/prepare.html) 自 8.0.22 起通常在准备阶段确定参数类型。协议绑定另行测试。
5. [START REPLICA](https://dev.mysql.com/doc/refman/8.0/en/start-replica.html) 自 8.0.22 起使用，旧别名保留。UNTIL 的日志位置和 GTID 条件分开。[CHANGE MASTER TO](https://dev.mysql.com/doc/refman/8.0/en/change-master-to.html) 的新语句名从 8.0.23 起使用，但 SOURCE_CONNECTION_AUTO_FAILOVER 已在 8.0.22 引入。

## 后续

优先用[阅读版](../../../docs/sql-8022/README.md)与[模型索引](../../../docs/sql-8022/index.jsonl)。按原分支复核条件、权限、风险、执行计划、复制拓扑与协议行为留到验证阶段。W03 先补计划中的 386 个公开函数名称，覆盖签名、别名、版本和限制，保留未知项。没有原会话空闲确认时不派工。

阅读版用 `python3 -B docs/sql-8022/build.py` 重建。回退可禁用 build.py 中 statement_notes.load 的结果（设 other 为空字典），重建 106 项目录。新增五类阅读页可另行归档，原始交接、证据与旧版本保持不变。

## 重建与下一批准备

检查通过。阅读版有 221 个语句主题、1086 个选项条目、1381 个历史分支入口。727 个相对链接可定位，115 个新入口均含文档例子及按节点定位的手册章节。两次生成后的 reading.sha256 一致，原件摘要复核通过。冻结清单 1394/1394 未变。

另从 W00 提取[函数名称速查](../../../docs/sql-8022/function-names.jsonl)，按 W03 名单核对 386 个不同名称和 20 类。仅用于枚举，均为 prepare_only。W03 切勿将 search_terms 中的 NAME() 当作零参数签名，亦不能把一个预编译样本当作所有用法。补齐 W01R2 中 COUNT DISTINCT 的检索映射，落实别名关系和语句同名区分。

### 函数预审清单

2026-12-17 18:50 复核 W02F 交接、源文件和阅读版摘要一致。桌面工具仍不可用，未发消息。核对 386 个函数 ID，发现 30 个名称与 HELP 标题不同。IF、INSERT、REPEAT、REPLACE、VALUES 与语句同名。合并同名类型与 COUNT 检索修正，共列出 [适合优先核对的 41 项](function-review-queue.jsonl)。这是检索风险提示，不代表错绑或已确认别名，不能替代 W03 全部 386 项。
