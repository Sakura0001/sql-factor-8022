# MySQL 8.0.22 · 引擎查询文档独立修订

E25R2 由验收方基于 E25 独立修正。没有新增实测。

[索引](index.jsonl) · [分支](branches.jsonl) · [原审查](../../reviews/breadth-8022/core-loop/E25/assessment.md)

- [SHOW ENGINE](topics/15.7-SHOW-ENGINE.md)　指定引擎，再选 STATUS 或 MUTEX。直接查询以具备 PROCESS 为前提。区分成功零行、空字符串和无结果集。B4 仅保留脱敏的调用历史。
- [SHOW ENGINES](topics/15.7-SHOW-ENGINES.md)　STORAGE 可省略。两种 SHOW 均返回六列。INFORMATION_SCHEMA.ENGINES 含 COMMENT，历史 #20 只选取其中五列。B3 没有绑定或历史引用。

## 从引擎清单到状态查询

先确认引擎可用性。只有名称确实未知时才用作未知引擎负例。NDB 可用时跳过历史环境的负例。单引擎结果看 Type、Name、Status，不能按清单行数推算。

比较清单时先查重，再以 Engine 为键核对双向差集。两个 SHOW 在本地比较全部六列，丢弃注释原文。与五列投影比较时，逐键核对 Support、Transactions、XA 和 Savepoints。仅两边同为 SQL NULL 时将空值视作一致。

按当次清单计算各个 Support 分组的键集和计数。匹配行为空和 COUNT 返回一行零分开记录。NO 表示不支持，DISABLED 表示支持但已禁用。

