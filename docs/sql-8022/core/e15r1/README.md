# MySQL 8.0.22 · 字符集与排序规则

**[全量 JSON](inventory.json)**　charsets 按 Charset 查 41 条，collations 按 Collation 查 272 条，每条保留原列名与字段类型。按 Id 查阅时使用 by_id 中的十进制字符串键取得名称。

[原始快照](../../../../sprint8022/work/evidence/R4/charset-collation.json) 的 steps 按 seq 字段值定位，4 为 SHOW CHARACTER SET，20 为 SHOW COLLATION。读取 columns 和 rows，不以 seq 当数组下标。

快照含 41 个默认项，逐个核对字符集名称及默认排序规则名称。PAD SPACE 222 条，NO PAD 50 条。utf8mb4 有 75 条，其中 NO PAD 49 条。utf8 有 28 条。

R4/charset-collation #16 字符集总数为 41，#21 前缀 utf8mb4 命中 75 行，#33 字面后缀 _bin 命中 41 行。补充运行 charset-collation-supp #29 只统计 utf8mb3，返回一行计数 0。

这两个 SHOW 快照已作内部比对。INFORMATION_SCHEMA 全字段等价性待验。比对时分别按名称和 Id 检查缺失、重复、双向差集，再核同键全部属性。NULL、空串与缺列分开。

[主题索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E15R1/assessment.md)

- [SET CHARACTER SET](topics/15.7-SET-CHARACTER-SET.md)　分开检查 client、connection、results 和 collation_connection。DEFAULT 对照须先读到不同的前值。前后相同不能证明设置生效。
- [SHOW CHARACTER SET](topics/15.7-SHOW-CHARACTER-SET.md)　快照有 41 个字符集，4 列。按 Charset 匹配，COUNT 返回的一行 0 与空结果不同。权限范围未验证。
- [SHOW COLLATION](topics/15.7-SHOW-COLLATION.md)　快照有 272 个排序规则，7 列。按名称与 Id 交叉校验。元数据的匹配行为不能用目标排序规则的 Pad_attribute 推断。

## 联查

- [SET NAMES 与诊断](../m2r1/README.md)　库默认与客户端声明分开核对。

三个主题共 15 分支，14 observed、1 candidate。105 次原引用，95 个步骤，均无绑定判据。12 个独立对照仅为文档设计。
