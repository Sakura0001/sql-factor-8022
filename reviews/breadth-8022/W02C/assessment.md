# 第 30 轮 W02C 知识文档简评

**可进入 W02D 事务与锁。** 17:01 原会话已交接。已查 [交接摘要](received.sha256) 和 [源文件摘要](source.sha256)。本批覆盖 25 个已有主题和 1 个 DML 交叉专题。26 个 ID 唯一，索引中的文件和回链路径可读，README 与主题正文共 135 个相对链接均有效。只审知识内容，不执行 SQL。

## 阅读版应采用的修订

1. 12 条来源误写为 15.2.1，此节为 CALL。SELECT 是 15.2.13。行子查询、EXISTS、相关子查询依次为 15.2.15.5、.6、.7。阅读版按本机 sections.jsonl 由节点生成章节，核 [官方目录](https://dev.mysql.com/doc/refman/8.0/en/sql-data-manipulation-statements.html)。后续各批必须以节点反查章节，勿猜编号。
2. [括号查询](https://dev.mysql.com/doc/refman/8.0/en/parenthesized-query-expressions.html)第 2 组不能断言内外层 ORDER BY 和 LIMIT 在 8.0.22 按固定顺序生效。把未定义结果和多层受限写法分开，保留为探索例。VALUES 的排序示例使用 [column_0 等列名](https://dev.mysql.com/doc/refman/8.0/en/values.html)，避免笼统写成只能用列序号。
3. ANY 与 ALL 组同时更换了比较符，无法单独归因。统一用大于号。行比较只有普通等值比较适合展开成逐列等值 AND，不把大小比较也这样改写。
4. 同表插入例子将原主键原样插回，有数据时会引入重复键。改用独立初态、新键区间，分开测试临时表重复打开及重复键。参见 [INSERT SELECT](https://dev.mysql.com/doc/refman/8.0/en/insert-select.html)。分别建临时表的两个片段不能无清理连续执行。CTE 是否被合并、读取目标表的限制与实际执行计划保留待测。

W02C 原件只读。优先使用阅读版的专题和索引。后续单独验证窗口边界、NULL、锁范围、递归、同表写入和物化。W02D 直接补事务与锁，须有会话初态、有限等待和结束步骤，保持文档级。

## 已合入阅读版

[主目录](../../../docs/sql-8022/README.md)与[模型索引](../../../docs/sql-8022/index.jsonl)按原 25 个主题各收录 1 组精选对照，未将交付中的所有示例原样纳入。通过 query_pair 读取前提、两条 SQL、观察点、手册定位和 document_only 状态。另有 6 个关联入口用 crosscut_path 访问[同表写入专题](../../../docs/sql-8022/dml-subqueries.md)，不重复计入语句总数。原交付保留，后续检索优先使用阅读版。

对照已统一 ANY 与 ALL 的运算符、ROWS 与 RANGE 的排序键。递归示例原负例实际未在递归成员分组，已改为仅在递归成员增加 GROUP BY。SELECT INTO 限定源表仅一行，隔离列数差异。回查 25 组的两条 SQL、前提及观察点与索引一致，全部 362 个阅读版本地链接可达，W02C 原件与 R6 冻结清单未变化。文档级审阅保留原有实测标记，不新增数据库行为结论。
