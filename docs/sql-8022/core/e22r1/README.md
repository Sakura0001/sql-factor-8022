# MySQL 8.0.22 · 存储函数与过程状态

[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E22R1/assessment.md)

4 个运行、141 次引用、129 个不同步骤。9 个观察分支均无判据，6 组新设计未执行。

- [SHOW FUNCTION STATUS](topics/15.7-SHOW-FUNCTION-STATUS.md)　无库名过滤时按 Db 分桶，默认库不能限定结果。函数 ORDER BY 为候选，LIMIT 的历史错误只在过程 B1 的交叉引用中。
- [SHOW PROCEDURE STATUS](topics/15.7-SHOW-PROCEDURE-STATUS.md)　R5 #43 按 Type=FUNCTION 过滤过程列表得到零行。过程 IN、LIMIT、错列未验，不能将函数 LIMIT 结果移给过程。

## 按库、名称和类型核对

R5/routines-code-status #24、40 各返回 28 行。扣除 22 和 26 行系统记录后，分别有 6 个函数、2 个过程。#31 至 #45–46 的 f1 注释从空变为非空，创建和修改时间仍为 01:02:06。以 #46 覆盖 f1 后，#47 的 8 行 9 列投影与八个键的安全类型、字符集、两项排序规则、注释状态一致。该投影没有时间列。

新对照为七个函数和三个过程。先核重复键及两侧差集，再比属性。Created 对 CREATED，Modified 对 LAST_ALTERED，Comment 只比 NULL、空串、非空。旧时间不换算。同一秒内的变更可能无法用时间区分。

已观察 1064 的组合包括两侧 FROM、LIKE 与 WHERE 同用，以及函数 IN、函数 LIMIT 和过程 ORDER BY。函数错列为 1054。其余语法和错误预测须另验。

[例程定义](../e21r1/README.md) · [存储例程](../e01r1/README.md) · [事件元数据](../e20r1/README.md)
