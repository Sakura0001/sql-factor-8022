# MySQL 8.0.22 会话、诊断、预处理与执行计划

10 个主题，65 个分支。2 个有行集判据、49 个观察、8 个待核、4 个候选、2 个受限。新增预期未跑库。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/M2R1/assessment.md)

- [PREPARE](topics/15.5-PREPARE.md)　区分准备失败、名字替换与执行失败。参数推导限定 8.0.22。
- [EXECUTE](topics/15.5-EXECUTE.md)　历史只绑定 B1 和 B6 三项行集。INTO 的赋值和后续读取分开。
- [DEALLOCATE PREPARE](topics/15.5-DEALLOCATE-PREPARE.md)　显式释放与过程返回分开。容量上限不能判定名字仍存在。
- [SET](topics/15.7-SET.md)　区分变量作用域、错误后残留与后续读回。全局和持久化仅列前提。
- [SET NAMES](topics/15.7-SET-NAMES.md)　连接字符集、客户端真实字节和列的排序规则分列。
- [SHOW WARNINGS](topics/15.7-SHOW-WARNINGS.md)　每次从目标响应直接进入指定诊断。列表容量、条件总数和工具附加语句分开。
- [SHOW ERRORS](topics/15.7-SHOW-ERRORS.md)　错误列表只看 Error。条件总数另含 Warning 和启用的 Note。
- [SHOW CREATE TABLE](topics/15.7-SHOW-CREATE-TABLE.md)　核规范化对象定义。展示选项与物理状态分别记录。
- [SHOW INDEX](topics/15.7-SHOW-INDEX.md)　区分普通输出、过滤后的索引行与估算统计。
- [EXPLAIN](topics/15.8-EXPLAIN.md)　区分表结构、估计计划、实际执行和结果。仅对只读示例设计 ANALYZE。
