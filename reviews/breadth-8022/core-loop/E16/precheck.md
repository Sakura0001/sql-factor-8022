# E16 · MySQL 8.0.22 SHOW TABLES 与 SHOW COLUMNS

[计划](../PLAN.md) · [步骤映射](step-map.jsonl) · [上批审查](../E15R1/assessment.md)。按以下五项落实，保持可单独检索。

1. SHOW TABLES 7 分支与 SHOW COLUMNS 5 分支，共 8 observed、2 pending、2 behavior。9 运行、176 次引用、174 个不同步骤。按映射逐条保留 run#seq、连接标签、实际 errno、关键列与行、诊断及判据范围。scope 和正文都要可回查。仅 TABLES B6 的 R6/show-tables #41 c2 绑定 1046、B7 #38 c1 绑定 1064，均只核错误码。原样保留 criteria_steps。不得把 #42、#39 或正常行集写成已绑定。G2/g2-batch7、show-columns-priv、涉及权限的其他片段只记脱敏历史与缺口，禁止复写身份、授权、账户、定义者、路径、敏感输出或操作。COLUMNS B5 仅记历史和缺口。TABLES B6 仅设计无默认库和显式指定库的普通对照。
2. TABLES B1/B2 对照 FROM、IN、FULL、空库、视图、临时表、LIKE 大小写、百分号、下划线与转义、空串、NULL。R6/show-tables #12/13 有六行，#19–25 依次 5/5/3/2/1/0/6，#34/35 需另核临时表存在。记录 lower_case_table_names 和 SQL 模式前提。B3/B4 分开动态列头、Table_type 仅 FULL、库名引用、系统视图与排序规则。show-tables #29 含 LIMIT 3，不能据此否定 WHERE。show-tables2 #12/13 对照，show-tables3 #8–16 区分表名和类型列的比较，#18 实际列名与语句中的 D 有差异。B5 的 show-tables2 #14–21 是普通命名表对照，不证明真实内部对象可见。B6/B7 分开 1046/1049、1054/1064。
3. COLUMNS B1/B2 覆盖 COLUMNS/FIELDS、FROM/IN 与限定名、同名异库、EXTENDED FULL 顺序。R4/show-columns #9–14 分别为 8×6、8×6、8×9、10×6、10×9、1064。列头、Field/Key/Default/Extra、生成列及索引含义分开；#37–39 无主键对照 x/y 和三个内部列（与有主键的两个内部列区别），G2/g2-batch2 #13/14 依据实际引擎解释。不要把引擎内部列等同用户不可见列。排除 8.0.22 之后的语法。B3/B4 分开 LIKE/WHERE 及组合、反引号列名、视图、临时表、系统表、缺表 1146 与缺库 1049。多次运行同名表结构与行数分开。
4. 除 COLUMNS B5 外的 11 个分支均在 next_check 与正文提供独立未执行 SQL 文本。以预置空测试库和专用新会话为前提，按需建最小自有对象，给具体预检、非空即停、建表/视图定义、命中与未命中的单因素对照、逐条预期、行集及列头判定、即时同连接 SHOW WARNINGS、独立读回及异常收尾。无默认库用未选库的新连接且先核 DATABASE()，不得先 USE。动态值和权限只作前提。普通对象与临时对象区别，清理仅本组已建对象并核残留。无写入说明免清理原因。全文不要重复粘贴同一 SQL 块。
5. README 给常用写法与分支速查，关联已审 DDL、视图和元数据。将 SHOW 和 INFORMATION_SCHEMA 明确可比的列按键对账，给左右差集及同键属性差，单列临时表、内部列、权限、顺序与统计边界，禁止笼统判等。仅文档和已有证据，不执行 SQL，不引入实例操作。交接前核短序号所属运行、版本、链接和所有字段同步，诚实列缺口。
