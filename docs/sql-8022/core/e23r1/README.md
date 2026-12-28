# MySQL 8.0.22 · 库名与打开表

[主题索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E23R1/assessment.md)

8 个运行、138 次引用、136 个不同步骤。9 个观察分支均无绑定判据。6 组只读设计尚未执行。

- [SHOW DATABASES](topics/15.7-SHOW-DATABASES.md)　DATABASES 和 SCHEMAS 先比可见库名集合。LIKE 会改变列头。聚合的一行数值、成功零行和测试子集零行分别记录。
- [SHOW OPEN TABLES](topics/15.7-SHOW-OPEN-TABLES.md)　FROM 或 IN 限定库。目录记录对象，打开表列表记录采样时可见的缓存状态。空结果不能证明对象不存在，0/0 不能排除元数据锁。

## 如何判读空结果

R4 #37 返回两行，测试库子集为零。#40 返回零行。#48 列出七行，#49 是一行聚合值 7。比较库名时按集合、重复键和总数分别核验。

R5 主运行 #21、22 的缺库和空库查询都返回零行。先核 SCHEMATA，再核 TABLES 和两次缓存快照。环境变化时保留观测，不据此判断对象消失。

按 Database 和 Table 对齐测试键。采样前确认外部窗口，观察者不持锁。In_use、Name_locked 与表句柄计数分列，记录采样顺序。没有对应分组与聚合值为零的结果形状不同。

[表与列](../e16r1/README.md) · [库表定义](../e18r1/README.md) · [诊断信息](../m2r1/README.md)
