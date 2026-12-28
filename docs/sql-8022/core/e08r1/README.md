# MySQL 8.0.22 · SERVER 定义

3 主题、12 分支。两个历史运行共 47 个不同步骤，5 个观察、7 个候选，绑定判据为零。下列检查均未执行。

[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E08R1/assessment.md)

- [CREATE SERVER](topics/15.1-CREATE-SERVER.md)　5 个分支只有历史观察。区分定义写入、指定字段读回和实际远端能力。未查的字段、失败后的残留和跨会话效果待核。
- [ALTER SERVER](topics/15.1-ALTER-SERVER.md)　4 个候选均无历史。比较改动字段和其他可见字段，分别记录诊断及事务结果。
- [DROP SERVER](topics/15.1-DROP-SERVER.md)　3 个候选均无历史。区分存在、缺失和 IF EXISTS。CREATE 主题的删除观察不计入本主题。

## 联查

- 定义生命周期见 CREATE B3/B4、ALTER B1/B3 和 DROP B1/B3。实例级定义与远端访问分开判断。
- CREATE B5、ALTER B4、DROP B2 用同样的 InnoDB 哨兵设计。参见[事务](../m1r1/README.md)与[诊断](../m2r1/README.md)。
- 所有账号和地址均为占位，历史只保留字段状态和数值摘要。不得用示例建立外连。
