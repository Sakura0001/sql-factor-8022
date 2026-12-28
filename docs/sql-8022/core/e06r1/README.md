# MySQL 8.0.22 表空间 DDL

3 主题，16 分支。13 个观察、3 个候选。4 个历史运行、90 条关联、84 个不同步骤，均无绑定判据。新例未执行。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E06R1/assessment.md)

- [CREATE TABLESPACE](topics/15.1-CREATE-TABLESPACE.md)　省略文件与显式指定文件分组。CREATE 带 AUTOEXTEND_SIZE=4M 的历史样本建成，读取同名元数据列报 1054。未验证扩展步长。
- [ALTER TABLESPACE](topics/15.1-ALTER-TABLESPACE.md)　区分空空间和有表改名。改名后的 ENCRYPTION 仅 N 有历史，Y 未测。AUTOEXTEND_SIZE=4M 历史报 3185，未证明语法不支持或实际生效。
- [DROP TABLESPACE](topics/15.1-DROP-TABLESPACE.md)　含空表也有依赖。删除失败后须核表、归属、空间和行，移除本组表后再查空间。

## 联查

- CREATE B5、ALTER B1、DROP B1/B2 各自建独立对象。比较 SPACE、限定表名与空间名，区分删表、删库历史和删空间。
- CREATE B2 与 ALTER B6 对读扩展选项，分开判断建成、列可见性和实际增长。8.0.23 的效果不计入目标版本。
- CREATE B2、ALTER B3 分开记录加密选项与环境。另查[会话及诊断](../m2r1/README.md)，先取诊断再读对象。
