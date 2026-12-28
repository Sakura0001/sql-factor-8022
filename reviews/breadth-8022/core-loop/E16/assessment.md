# E16 第 96 轮 · 内容需返修

[原交接](../../../../breadth-work/handoff/e16.md) · [结构与冻结](check.log) · [引用](audit.log) · [设计筛查](design.log) · [原预检](precheck.md)

MySQL 8.0.22。2 主题 12 分支、31 链接、6 文件及 1394 项冻结通过。9 个运行、174 步、176 条引用中 15 条空集。14 次引用带运行层错误码预期，只有 R6/show-tables #41 c2 1046 与 #38 c1 1064 绑定 TABLES B6、B7。#42、#39 和正常输出均无绑定。8 observed、2 pending、2 behavior 保持原级。未执行新 SQL 或交付脚本，不接入阅读版。

## E16R1 五项返修

1. 选择正确的默认库。TABLES B1/B2/B3/B5/B7 和 COLUMNS B1 在专用新连接建限定名对象后直接查未限定名，不能依赖连接碰巧已有默认库。各组显式 USE e16db 并核 SELECT DATABASE()，或按语法全部限定。预检数据库存在、可见并且为空，不能只查六个目标名却断言全库六行。验证空库 e16db2 和缺库、缺表等负例前提。B6 保持新观察连接无默认库，建表与清理由 c0，c1 前后都查 DATABASE() 为 SQL NULL，c1 不执行 USE。避免拿新设计连接号替代历史连接号。
2. TABLES B3 创建了 t1 和 v1，两者均可见时 WHERE 1=1 应得 2 行，不能照搬 show-tables2 #32 单行。明确返回名称和 FULL 类型，删除“Key?”占位。按实际输出头考虑配置，COLLATE 需先核连接字符集或使用明确引入符。B2 不把小写与大写命中数当跨平台常量，结合 lower_case_table_names、SQL 模式和匹配名称；分清文字下划线和通配。B1 的 FROM/IN d 改为 e16db。B4 给出 IN 及反引号连字符库名的实际独立文本对照，注明预置条件和未满足时不适用。B5 只检验普通命名表。B7 保持 LIMIT 与 WHERE 分开。
3. COLUMNS B4 核 R4/show-columns #40 六列。原行为 Field=q、Type=int、Null=YES、Key 为空串、Default 为 SQL NULL、Extra 为文本 NULL。原稿“Null 列显示字符串 NULL”错误。历史及新设计预期分开，新建表不得直接套用该历史。负例避免同时指定 e16db.nosuchtbl 和 FROM nosuchdb。用已存在表名查确认不存在的库（参考 R4/show-columns-supp #15），另用已有库查缺表，分别预测 1049、1146。临时表在创建连接上另证存在、清理后独立检查，不能只用 I_S 缺行作证。视图和系统表按实际列指出可比范围，替换含混的 Extras。
4. COLUMNS B2/B4 对 MyISAM、InnoDB 显式查实际 ENGINE，不符停组，防止替代引擎误判。FULL 的真实顺序为 Field、Type、Collation、Null、Key、Default、Extra、Privileges、Comment，不能把 Collation 排到最后。按本组定义核每条过滤命中列，B2 的 Privileges 仅权限前提/列名，不在预期声称有未提供的操作。B3 列出四列设计中各谓词的具体命中字段，不能照搬另一运行中三列表或八列表的计数。给出无序按键与列顺序分别比对的 SHOW 和 I_S 查询，列清可比字段与状态差异，保留权限脱敏。
5. 11 组均存在连续重复 SHOW WARNINGS，部分重复环境查询。每条语句独占一行，保留一次紧邻目标的同连接诊断，先保存原返回与列头。每组明确正例、预期错误后的独立检查、非预期结果停组和清理。核残留前先删本组视图后删本组表，临时表专门收尾。去重后重核 README、正文、scope、next_check 与交接，COLUMNS B5 保持脱敏历史和缺口。保留 8.0.22 与后续用户不可见列的区别。

提交全新 E16R1 完整替代件。验收方重跑 check.py E16R1、冻结、E16/audit_refs.py e16r1、E16/design_review.py e16r1 及人工逐项复核。旧阅读版与原始证据未变，无需回退。
