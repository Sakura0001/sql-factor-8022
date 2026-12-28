# MySQL 8.0.22 · 存储函数与过程定义

[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E21R1/assessment.md)

7 个观察分支，均无绑定判据。2 个运行、126 次引用、80 个不同步骤。5 组只读设计未执行。

- [SHOW CREATE FUNCTION](topics/15.7-SHOW-CREATE-FUNCTION.md)　仅查询存储函数定义。六列以 Function 开头。R4 #36–41 实际查询过程，函数语法负例与函数缺库仍待验证。
- [SHOW CREATE PROCEDURE](topics/15.7-SHOW-CREATE-PROCEDURE.md)　六列以 Procedure 开头。区分签名、创建环境和查看环境。无参过程的参数行数与无参函数的返回槽分开核对。

## 三个来源如何对齐

用库、例程名称和类型做双向差集。R4 #59 限定 d 库，十列投影无库名。#60 和 #61 分别有十个过程和两个函数，十一列。十二键的安全类型、三项字符集或排序规则和注释有无均对应。定义不显示时区分 SQL NULL 和脱敏省略。

SHOW CREATE 与 ROUTINES 比 SQL_MODE。STATUS 的 Security_type 对 SECURITY_TYPE。SQL_DATA_ACCESS 从 ROUTINES 读，Modified 与 Created 仅在本次 STATUS 投影出现。预置样本为两函数、六过程，勿套用历史总数。

PARAMETERS 按 SPECIFIC_SCHEMA、SPECIFIC_NAME、ROUTINE_TYPE、ORDINAL_POSITION 核对。函数的返回槽和入参分开，过程没有返回槽。先核例程存在，再判断是否无参。

[存储例程](../e01r1/README.md) · [事件定义](../e20r1/README.md) · [触发器定义](../e19r1/README.md)
