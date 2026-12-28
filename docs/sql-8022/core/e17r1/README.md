# MySQL 8.0.22 · SHOW TABLE STATUS

[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E17R1/assessment.md)

B1 查库、视图、分区与临时表，B2 看 LIKE 与 WHERE，B3 对照统计缓存，B4 对照写入、截断、分析与校验和。B5 仅保留脱敏缺口。4 组新设计未执行。

- [SHOW TABLE STATUS](topics/15.7-SHOW-TABLE-STATUS.md)　按库名与 Name 对账。Rows 和 Auto_increment 可能滞后，按独立 COUNT、MAX 和主键集核对实际数据。5 分支均为历史观察，无绑定判据。

## 按输出顺序核对 18 列

| SHOW | INFORMATION_SCHEMA.TABLES | 检查范围 |
|---|---|---|
| Name | TABLE_NAME | 同库内的对象键，另核重复与缺失 |
| Engine | ENGINE | 存储引擎，v1 的值为 SQL NULL |
| Version | VERSION | 格式字段，不能用作服务器版本号 |
| Row_format | ROW_FORMAT | 实际行格式，压缩设置另核 |
| Rows | TABLE_ROWS | InnoDB 估计行数，和实际计数分列 |
| Avg_row_length | AVG_ROW_LENGTH | 平均行长，记录采样时点 |
| Data_length | DATA_LENGTH | 数据长度，按引擎解释 |
| Max_data_length | MAX_DATA_LENGTH | 最大数据长度，按引擎解释 |
| Index_length | INDEX_LENGTH | 索引长度，按引擎解释 |
| Data_free | DATA_FREE | 空闲空间，不固定为零 |
| Auto_increment | AUTO_INCREMENT | 报告的下一自增值，可能滞后 |
| Create_time | CREATE_TIME | 创建时间，记录会话时区 |
| Update_time | UPDATE_TIME | 更新时间，可空或滞后 |
| Check_time | CHECK_TIME | 检查时间，可空，核检查前后 |
| Collation | TABLE_COLLATION | 表默认排序规则，另核列级设置 |
| Checksum | CHECKSUM | 元数据校验和，与 CHECKSUM TABLE 分开读 |
| Create_options | CREATE_OPTIONS | 建表选项，配合实际行格式检查 |
| Comment | TABLE_COMMENT | 注释，v1 样本为 VIEW |

按库和对象名分组。先报重复键，再算两侧独有键，最后核同键属性，区分 SQL NULL、空串和 0。统计和时间另记会话、采样条件及前后变化。视图列入两侧。临时表在创建连接直接核查。分区行按库、表及分区名单独比，禁止将分区值与表级值相加。

[表与列元数据](../e16r1/README.md) · [视图和分区](../d01br1/README.md) · [截断与自增](../d01cr1/topics/15.1-TRUNCATE-TABLE.md)
