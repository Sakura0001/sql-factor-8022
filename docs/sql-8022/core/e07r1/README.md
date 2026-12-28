# MySQL 8.0.22 日志文件组 DDL

3 主题，12 分支。2 个行为分支只绑定错误码，另有 2 个观察、8 个候选。2 个运行、22 条关联、20 个不同步骤。10 组新对照均未执行。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E07R1/assessment.md)

- [CREATE LOGFILE GROUP](topics/15.1-CREATE-LOGFILE-GROUP.md)　仅三个历史错误码有绑定。无 NDB 的失败不能判定 NDB 对容量、持久化或选项的处理。
- [ALTER LOGFILE GROUP](topics/15.1-ALTER-LOGFILE-GROUP.md)　三个分支均为候选。区分引擎可用性、组是否存在以及输入容量。没有 ALTER 步骤。
- [DROP LOGFILE GROUP](topics/15.1-DROP-LOGFILE-GROUP.md)　三个分支均为候选。普通 InnoDB 表空间与 NDB 的日志文件组依赖分开看。没有本主题绑定。

## 联查

- 生命周期按 CREATE B1、B5，ALTER B1–B3 和 DROP B1–B3 查名称与依赖。专用环境的成功路径待核。参见[表空间](../e06r1/README.md)。
- 错误阶段对照 CREATE B2、B3、B6。语法错误、引擎不可用和非 NDB 引擎的结果分别记录。
- 先取同一连接的诊断，再核目标组名的 FILES 计数。结果只涉及可见元数据。参见[会话与诊断](../m2r1/README.md)。
