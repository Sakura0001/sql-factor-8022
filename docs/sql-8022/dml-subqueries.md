# 同表写入、子查询与物化

[返回主题目录](README.md) · MySQL 8.0.22 · W02C-DML-SUBQUERIES

文档级测试设计，未执行。每组从独立的一次性测试库和新会话开始，A、B 不能在同一数据上连续执行。示例含写入，仅用于隔离环境。记录版本、表结构、sql_mode、optimizer_switch 和实际错误，不把语法命中当成实测。

## 同表 INSERT SELECT

目标是区分表种类对重复引用的限制。两轮都使用相同的列和数据，B 仅在建表时增加 TEMPORARY。普通表可作为外层 SELECT 的来源，临时表在同一语句中重复打开另有限制。参见 [15.2.7.1 INSERT SELECT](https://dev.mysql.com/doc/refman/8.0/en/insert-select.html)。

```sql
-- A 的建表语句
CREATE TABLE case30 (id INT PRIMARY KEY, v INT) ENGINE=InnoDB;

-- B 的建表语句，在另一空测试库单独使用
CREATE TEMPORARY TABLE case30 (id INT PRIMARY KEY, v INT) ENGINE=InnoDB;
```

每轮只使用上面一条建表语句，再分别使用下方相同的输入。

```sql
INSERT INTO case30 VALUES (1, 10), (2, 20);
INSERT INTO case30 (id, v)
SELECT src.id + 100, src.v + 1 FROM case30 AS src;
SELECT id, v FROM case30 ORDER BY id;
```

记录写入是否获准、错误类别和最终行集。源键为 1、2，候选新键为 101、102，避免重复键干扰。若要单测唯一性，另起普通表组，仅把 `src.id + 100` 换为 `src.id`。

## UPDATE 和 DELETE 读取目标表

每个片段均从上面的普通表和最初两行开始。比较目标表读取位置，固定筛选条件和更新表达式。A 为直接子查询限制候选，B 将读取放进派生表并请求阻止合并。不要从提示文本推断优化器实际采用了哪条路径。参见 [子查询限制](https://dev.mysql.com/doc/refman/8.0/en/subquery-restrictions.html) 和 [派生表优化](https://dev.mysql.com/doc/refman/8.0/en/derived-table-optimization.html)。

```sql
-- A
UPDATE case30 SET v = v + 1
WHERE id IN (SELECT id FROM case30 WHERE v >= 20);

-- B
UPDATE /*+ NO_MERGE(src) */ case30 AS dst
JOIN (SELECT id FROM case30 WHERE v >= 20) AS src ON src.id = dst.id
SET dst.v = dst.v + 1;
```

先对 B 单独比较有无提示，再把派生表换为 CTE，观察目标表访问、是否物化与语句能否执行。这三项应分别记录。CTE 名称本身不保证物化。参见 [UPDATE](https://dev.mysql.com/doc/refman/8.0/en/update.html) 和 [WITH](https://dev.mysql.com/doc/refman/8.0/en/with.html)。

```sql
-- C，先用 EXPLAIN 对照，未确认执行路径
EXPLAIN WITH src AS (SELECT id FROM case30 WHERE v >= 20)
UPDATE case30 AS dst JOIN src ON src.id = dst.id
SET dst.v = dst.v + 1;
```

[DELETE](https://dev.mysql.com/doc/refman/8.0/en/delete.html) 的第一轮只比较计划或解析错误，避免在审阅示例时删除数据。此处没有执行删除，也未记录受影响行数。

```sql
EXPLAIN DELETE FROM case30
WHERE id IN (SELECT id FROM case30 WHERE v >= 20);

EXPLAIN DELETE /*+ NO_MERGE(src) */ dst
FROM case30 AS dst
JOIN (SELECT id FROM case30 WHERE v >= 20) AS src ON src.id = dst.id;
```

后续实测保持相同初态，设置执行超时，DML 在独立事务内完成并回滚。临时表随测试会话关闭而清理，普通表随一次性测试库回收。

关联主题包括 [INSERT SELECT](dml/15.2-INSERT-SELECT.md)、[UPDATE](dml/15.2-UPDATE.md)、[DELETE](dml/15.2-DELETE.md)、[派生表](dml/15.2-DERIVED-TABLE.md)、[CTE](dml/15.2-WITH.md) 和 [临时表](ddl/15.1-CREATE-TEMPORARY-TABLE.md)。
