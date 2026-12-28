# MySQL 8.0.22 空间参考系 DDL

2 主题，11 分支。3 个有行为判据，8 个只有观察。111 条历史关联中有 10 项绑定，3 项同时核对错误码与行集。新增对照未执行。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E05R1/assessment.md)

- [CREATE SPATIAL REFERENCE SYSTEM](topics/15.1-CREATE-SPATIAL-REFERENCE-SYSTEM.md)　OR REPLACE 与 IF NOT EXISTS 互斥。区分 SRID、SQL 名称与 WKT 内部名称。引用列存在时单独交换坐标轴的结果仍待验证。
- [DROP SPATIAL REFERENCE SYSTEM](topics/15.1-DROP-SPATIAL-REFERENCE-SYSTEM.md)　先判断 SRID 是否存在，再核列引用。IF EXISTS 的缺失诊断不能推导对有依赖对象的结果。四个分支均为观察。

## 联查

- 生命周期从 CREATE B1、B2 的创建与重名，查到 DROP B3 的缺失对象。不同分支各自初始化。
- CREATE B3、B6 与 DROP B1、B2、B4 对照 GEOMETRY 和 POINT 列。分别核定义、列引用和行值，移除引用后再核对象。
- 诊断紧随目标语句，先取错误与警告，再看元数据。保留编号只查历史。
