# MySQL 8.0.22 查询表达式、变量与集合运算

6 个主题，41 个分支。11 个有行集判据，4 个有错误且无行集，26 个为观察。新增预期未跑库。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/D03cR1/assessment.md)

- [DUAL](topics/15.2-DUAL.md)　DUAL 用于无实体表的表达式。注意过滤、空输入聚合与别名可见性。区分语法占位和限定库名的对象。
- [PARENTHESIZED QUERY EXPRESSIONS](topics/15.2-PARENTHESIZED-QUERY-EXPRESSIONS.md)　目标为 8.0.22。区分括号内外的 ORDER BY、LIMIT 与 INTO。后续版本的嵌套规则不前移。
- [SELECT INTO](topics/15.2-SELECT-INTO.md)　变量个数和行数分开判断。结果末尾 INTO 自 8.0.20 起可用。文件分支只保留限制和历史引用。
- [SET OPERATIONS](topics/15.2-SET-OPERATIONS.md)　8.0.22 支持 UNION 系列，INTERSECT、EXCEPT 属后续版本，MINUS 不作合法操作符。列名看首块，类型综合各块。
- [TABLE](topics/15.2-TABLE.md)　自 8.0.19 起。列数与行数分别判定。B4 与 B5 仍为观察。行集和成功码不证明锁效果。
- [VALUES](topics/15.2-VALUES.md)　区分直接 VALUES 的历史顺序和外层 SELECT 排序。原探针按列表比较，包含顺序。直接多行来源与 IN 的异常见 IN-SUBQUERY B4，仅作历史引用。
