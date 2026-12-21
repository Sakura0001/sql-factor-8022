# MySQL 8.0.22 专题场景与变换

[回到主题目录](README.md) · 下面是自写的测试设计草稿。例子只用于阅读，没有运行。每组独立，以空白测试库中的普通 InnoDB 表为背景。含写入或结构修改的语句仅用于一次性测试表。不要在业务表直接执行。

## 如何从一个建表需求找到关联测试

以订单和客户为例。先查 [CREATE TABLE](ddl/15.1-CREATE-TABLE.md) 的列与约束，再沿外键、索引、写入、查询和事务观察变化。分区测试单独使用无外键的表。

```sql
CREATE TABLE customer (
  id INT PRIMARY KEY,
  region VARCHAR(20) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE orders (
  id INT PRIMARY KEY,
  customer_id INT,
  amount DECIMAL(10,2) NOT NULL DEFAULT 0,
  KEY ix_customer (customer_id),
  CONSTRAINT fk_customer FOREIGN KEY (customer_id)
    REFERENCES customer(id) ON DELETE SET NULL
) ENGINE=InnoDB;
```

| 变换位置 | 对照写法或数据 | 观察点 |
|---|---|---|
| [索引](ddl/15.1-CREATE-INDEX.md) | 单列索引与 `(customer_id, amount)`、反序的 `(amount, customer_id)` | 分开检查外键依赖的索引和查询使用的索引，记录建表后的实际定义 |
| [外键](ddl/15.1-FOREIGN-KEY.md) | 父键存在、缺失、子键为 NULL。再单独把删除动作换成 RESTRICT 或 CASCADE | 父表删除能否完成，子行被保留、修改还是删除。区分引擎 |
| [插入](dml/15.2-INSERT.md) | 省略 amount、写 DEFAULT、显式写 NULL，分别用单行和多行 | 对照 sql_mode、落库值、受影响行数和告警 |
| [冲突更新](dml/15.2-INSERT-ON-DUPLICATE-KEY-UPDATE.md) | 既有订单号与新订单号混合。分别让更新后的父键存在或缺失 | 分开观察主键冲突、外键检查和语句结束时的数据 |
| [更新](dml/15.2-UPDATE.md)与[删除](dml/15.2-DELETE.md) | 指定单个订单号、没有命中、批量命中，再比较关联写法 | 检查命中行与实际变化行，区分父表和子表的影响 |

## SELECT 与子查询

让客户分别拥有零笔、一笔、多笔订单，再放入一笔 customer_id 为空的订单。以下两个查询分别表达“没有匹配行”和“不属于子查询给出的集合”。不要直接假设两者在含 NULL 时等价。

```sql
SELECT c.id FROM customer AS c
WHERE NOT EXISTS (
  SELECT 1 FROM orders AS o WHERE o.customer_id = c.id
);

SELECT c.id FROM customer AS c
WHERE c.id NOT IN (SELECT o.customer_id FROM orders AS o);
```

- 在第二个子查询中加入 `WHERE o.customer_id IS NOT NULL`，核对哪些客户重新出现。再把内层改成空集，区分空集和只含 NULL 的集合。参见 [IN](dml/15.2-IN-SUBQUERY.md)、[EXISTS](dml/15.2-EXISTS-SUBQUERY.md) 和 [相关子查询](dml/15.2-CORRELATED-SUBQUERY.md)。
- 把内层改为投影中的[标量子查询](dml/15.2-SCALAR-SUBQUERY.md)，分别返回零行、一行、多行。再将读取 amount 改为求 MAX，观察返回行数和 NULL。
- 用 [LEFT JOIN](dml/15.2-JOIN.md) 改写时，把金额条件分别放在 ON 与 WHERE，检查无订单客户是否保留。用 [GROUP BY](dml/15.2-SELECT-GROUP-BY.md) 对照 COUNT(*) 与 COUNT(o.id)。对[分页](dml/15.2-SELECT-ORDER-BY-LIMIT.md)增加唯一排序键，单独观察并列值顺序。

## 事务与锁

预置订单 10，金额为 10。两个会话连接同一隔离测试库，记录隔离级别和 autocommit。B 采用自动提交的普通查询。此处只描述观察顺序。

| 步骤 | 会话 A | 会话 B |
|---|---|---|
| 1 | `START TRANSACTION` | 记录初始金额 |
| 2 | `UPDATE orders SET amount=20 WHERE id=10` | 读取订单 10 |
| 3 | `SAVEPOINT s`，再把金额改为 30 | 再次读取 |
| 4 | `ROLLBACK TO SAVEPOINT s`，读取本会话金额 | 比较两会话的读值 |
| 5 | `COMMIT` | 再读并与步骤 1 对照 |

下一组恢复相同初态，只把最后一步改为完整 [ROLLBACK](tx/15.3-ROLLBACK.md)。另开一组在 B 显式开启事务，对照[隔离级别](tx/15.3-SET-TRANSACTION.md)和[锁定读](dml/15.2-SELECT-LOCKING-READ.md)。后续执行锁等待用例时应设超时，两个会话均须结束事务。将涉及隐式提交的 DDL 单独分组。

## 分区与视图

- [分区](ddl/15.1-ALTER-TABLE-PARTITION.md)单独建表，以 `CREATE TABLE order_part (id INT PRIMARY KEY) ENGINE=InnoDB PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (100), PARTITION p1 VALUES LESS THAN MAXVALUE)` 为起点。分别插入 99、100、101，对照全表查询和 `SELECT id FROM order_part PARTITION (p0)`。维护动作使用独立副本，避免丢失基准行。
- [视图](ddl/15.1-CREATE-VIEW.md)以 `CREATE VIEW positive_orders AS SELECT id, amount FROM orders WHERE amount > 0 WITH CHECK OPTION` 为起点。通过视图将金额从正数改为零，对照没有检查选项的版本。再用聚合视图区分可查询和可更新的条件。分别查 [ALTER VIEW](ddl/15.1-ALTER-VIEW.md) 与 [DROP VIEW](ddl/15.1-DROP-VIEW.md) 的权限和依赖。

各链接文末提供手册章节和原始分支回查方法。这些组合没有独立实测证据，不能直接用作预期结果。
