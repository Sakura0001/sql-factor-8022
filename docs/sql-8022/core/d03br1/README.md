# MySQL 8.0.22 子查询、派生表、UNION 与 CTE

12 个主题，79 个分支。34 个有行集判据，9 个有错误且无行集，1 个只绑定成功码，35 个为观察。新增预期未跑库。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/D03bR1/assessment.md)

- [SUBQUERIES](topics/15.2-SUBQUERIES.md)　按位置先定列数、行数与空集语义。目标表直接自读与已物化派生表分开。量化子查询内 LIMIT 另核。
- [SCALAR SUBQUERY](topics/15.2-SCALAR-SUBQUERY.md)　标量最多一行一列。区分零行、NULL 与空表聚合。元数据和实际字符长度单独核。
- [ROW SUBQUERY](topics/15.2-ROW-SUBQUERY.md)　行比较核长度、字典序与 NULL。行 = ANY 的成功不外推到 > ALL。
- [IN SUBQUERY](topics/15.2-IN-SUBQUERY.md)　逐行核三值逻辑。直接多行 VALUES 有异常历史，仅作观察，不归纳为规则。
- [EXISTS SUBQUERY](topics/15.2-EXISTS-SUBQUERY.md)　EXISTS 看是否产出行。重复内层匹配、聚合、过滤和 LIMIT 分别对照。
- [QUANTIFIED SUBQUERY](topics/15.2-QUANTIFIED-SUBQUERY.md)　只有 = ANY 对应 IN，<> ALL 对应 NOT IN。SOME 与 ANY 同义。区分空集与全 NULL。
- [CORRELATED SUBQUERY](topics/15.2-CORRELATED-SUBQUERY.md)　按查询块解析同名别名。B4 保留 observed，四项绑定只涉及开关，不能证明执行计划改写。
- [DERIVED TABLE](topics/15.2-DERIVED-TABLE.md)　外层查询块与同层前表分开。派生表须有别名。聚合阻止合并，计划另查。
- [LATERAL DERIVED TABLE](topics/15.2-LATERAL-DERIVED-TABLE.md)　核引用方向、外层保留行、聚合与非聚合的空集差异。EXPLAIN 不证明行集。
- [UNION](topics/15.2-UNION.md)　默认 DISTINCT。列名依首块，类型和宽度综合各块。只在全局排序后断言顺序。8.0.22 排除 INTERSECT、EXCEPT。
- [WITH](topics/15.2-WITH.md)　CTE 名称只在当前语句内有效。B5 只绑定成功码。INSERT 的 WITH 放在查询前。
- [WITH RECURSIVE](topics/15.2-WITH-RECURSIVE.md)　锚点决定列宽。每组设置独立计数终止条件和双重上限，历史 3636 只作引用。
