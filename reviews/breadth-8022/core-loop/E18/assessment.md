# E18 第 100 轮 · 库和视图定义需返修

[交接](../../../../breadth-work/handoff/e18.md) · [结构与冻结](check.log) · [引用审计](audit.log) · [设计筛查](design.log) · [预检](precheck.md)

目标 MySQL 8.0.22。2 主题、8 分支、6 文件、32 链接、1394 项冻结及上版接入清单通过。5 运行 89 引用 88 个不同步骤，R4/show-create-trigger-view #53 在 B1、B4 各用一次。8 observed、无绑定判据。按引用计 69 次成功、10 次 1064、4 次 1049、2 次 1142、1146/1347/1356/1054 各一次。7 组设计 128 条非诊断语句，紧邻诊断通过。筛查标记按人工复核合并为以下五项。未跑库或执行交付脚本，保留原交接，未接阅读版，无需回退。

## E18R1 五项返修

1. **DATABASE B1/B2 的可比范围。** 原 B2 将两列定义与 SCHEMATA 六列写成一致，CATALOG_NAME、SQL_PATH 没有相应的 SHOW 输出，不能逐列判等。按库名核键，分别列明字符集、排序规则（可能省略）、加密的对应与转换。R4/show-create-database #32 的 DEFAULT_ENCRYPTION 按 d、d2、d3 为 YES、NO、YES，定义中是 Y/N。修正 scope 中的 d3、区分 SQL NULL 与 #33 OPTIONS 空串。G2 #97 的 READ ONLY=1 与 SHOW 内普通注释另比。只有当某个实际查询的预置库满足只读条件时才核该项。B1 也不能无条件要求 COLLATE 文本出现。库级仅只读，保留 IF NOT EXISTS 与缺库 1049 对照。
2. **缺库与会话初态。** DATABASE B1/B4 在负例后重新查询目标 SCHEMATA 计数并给已知库正例，确认无创建副作用。B3 补两个预置名称可见性和会话模式读取。不假定原 sql_quote_show_create 必为 1，按保存值恢复。明确反引号对照的非 ANSI_QUOTES 前提。VIEW B1/B2/B4 每组先核两个专用库存在且可见、全库对象数 0、负例库确实不存在，再核目标名。仅查创建目标的名不能推出全库为空或 I_S.VIEWS 恰有三行。负例后另查对象状态，异常停止，只清已成功创建对象，恢复会话后释放。
3. **VIEW B1 缺失效前对照。** 目前只在删掉 t2 后查 v_dep。给 t 和 t2 各一条已知非空记录，先核依赖视图 SHOW 成功无对应警告、SELECT 返回确切键，再只删除本组 t2，重复相同两句。保留 G2/g2-batch4 #26 的 errno=0 且 Warning 1356 与 #27 的 errno=1356 且 Error 1356。清理时跳过已删对象。v/v2/v3 也要给实际查询和预期投影。记录 sql_quote 保存值与模式。R4 #63 的 SHOW CREATE TABLE 查视图与另一个运行的错列 1054 单列。禁止把 SHOW 成功写成视图仍可查询。
4. **VIEW B2/B4 的模式与输出。** B2 恢复原模式不保证切回非 ANSI。预检原模式、ANSI_QUOTES 和引用开关，不满足则明确不适用。切换前后各查 v_ansi 的 col1，核结果 ab 与规范化表示分别判定，v_c 使用已知行核实。B4 按真实创建时 character_set_client、collation_connection 比较，不固定 utf8mb4。原 #76 选择了七列含身份字段，输出脱敏；新设计只选六列。按键核 SECURITY_TYPE、CHECK_OPTION、IS_UPDATABLE 等，解释 SHOW 直接可比与 I_S 独有项。没选 VIEW_DEFINITION 时明确只比定义摘要中的实际属性，不声称全文比对。给 v/v2/v3 非空投影和错列后正例。
5. **脱敏和一致性。** VIEW B3 的 scope 上下文仍出现具体过程名和调用文本，删除这些细节，所有位置仅保留引用、诊断级别及代码、脱敏形状与缺口。#67 有两条 1142 诊断，#68 一条。其余步骤也标诊断级别及代码，空诊断可用统一约定。只对确有前导注释的输入讨论是否保留，不给所有定义加相同推断。系统对象和全库名录只记形状。同步正文、README、scope、next_check、交接，补库 DDL 入口并核链接。保留一次紧邻诊断、原 8 分支和空判据。不要把交付自检当实测。

新建完整 e18r1 替代件。验收方重跑 check.py E18R1、冻结检查、E18/audit_refs.py e18r1、E18/design_review.py e18r1，人工复核上述五项。
