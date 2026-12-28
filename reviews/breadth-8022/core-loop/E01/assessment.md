# 第 67 轮 E01 · MySQL 8.0.22 存储例程与 CALL 验收

**未通过，保留原件，不接入阅读版。** [交接](../../../../breadth-work/handoff/e01.md)和桌面第 67 轮 2913 步完成一致。[11 个文件摘要](delivery.sha256)在桌面完成后再次核对无变化。[日志](check.log)记录结构检查通过 7 主题、49 分支、74 个链接，1394 项冻结、M2R1 及预检摘要无变化。未运行 SQL 或交付代码。

[审查脚本](audit_refs.py)对照目录、[步骤表](step-map.jsonl)和 18 份原始运行，414 条关联含 311 条非绑定。原等级和 criteria_steps 均一致，但内容检查退出 2。[逐条结果](findings.jsonl)列出 24 个分支中的 79 处失真。其中 28 项把非零错误写为成功，51 项只写成功而漏掉行集，另 24 项本来仅有成功码。需全面重写独立预期，禁止只替换几个词绕过检查。复核命令为 python3 -B reviews/breadth-8022/core-loop/E01/audit_refs.py breadth-work/e01r1/branches.jsonl。退出 0 后仍要逐项核语义，不能据此宣称实测。

## E01R1 八组返修

1. 全批。步骤表用 criterion.errno 与 criterion.rows，字段缺失就没有该项绑定，切勿默认 errno 为 0。原始 run 中字段是 expect_errno 与 expect_rows。逐项按完整 run 相对路径、seq、conn 对齐，尤其 B/create-procedure.json 与 R2/ddl/create-procedure.json 同名不同内容。scope 明示实际错误码、结果列和值或只绑成功码的边界，来源含敏感字段只列稳定部分及引用。next_check 单独写可复核的新种子、SQL、读回、预期、清理。不得直接堆叠跨运行 SQL。禁止用“按实际”“成功/失败”代替具体预期，文档新设计不升级证据。
2. CREATE PROCEDURE 第 42 行的 DATA_ACCESS 不是原查询列，改用 SQL_DATA_ACCESS 等真实字段。R2/ddl/create-procedure #3–8 依次创建、查元数据、查定义、调用得 1、重名 1304、限定名创建成功。B/create-procedure #46 的 IF NOT EXISTS 在 8.0.22 为 1064，#56–57 为 1318、1414。新过程 p_io 必须先 SET @io=7，再传 5，读回 10、12 和新行 (5,12)。字符集加固定字节、排序或 HEX 判定。先创建缺表过程再调用和补表后调用分列。
3. ALTER PROCEDURE 第 44–47 行。C2/ddl-object-gaps #42 空特征成功，#48 CALL 得 1。C2/ddl-object-gaps2 #6–9 重复 COMMENT 后读 b，CONTAINS SQL NO SQL 后读 NO SQL。R4/ddl/alter-procedure #12–14 是 multi、DEFINER、MODIFIES SQL DATA 并调用 p(9) 得 9。#15 与 #22 为 1305，#16、18、19 为 1064，#17、20、21 核原定义与结果。不能改成无参过程后继续引用原结果。
4. DROP PROCEDURE 第 38–47 行。各自独立建 p3、q 等，去掉 DROP PROCEDURE IF EXISTS q,p 这种拼接语句，原运行每条只操作一个对象。C/drop-event-routines #46–50 仅观察删除 p3 后回滚仍计数 0。DML 哨兵是新增对照，A 更新一行后删 p3 再回滚，B 新读 11，与不删直接回滚读 10 对照。R4/ddl/drop-procedure #11、21、22、24 各 1305，#12、14、23 的成功与 Note 分开。
5. CREATE FUNCTION STORED 第 40–48 行。使用 SELECT 调用函数。B/create-function-stored #16–19 核 BINARY(4) 的 41000000、4 和 DECIMAL 的 1.23、Note 1265。#36 直接返回结果集绑定 1415，与合法标量子查询分开。#37、38 的 1422、#39 的 1314 仅观察，#40 OUT 1064、#44 重名 1304。R2/readback/functions #6、7、9、11 分别为 100、1264、2、7。B2/routines-events #12–13 缺表调用 1146，#14–15 SET 返回 a，#16–20 非严格越界为 127、-128 且警告 1264，和严格错误分列。
6. ALTER FUNCTION 第 44–47 行。C/alter-function-procedure #18 空特征成功，#19 缺失绑定 1305，#34–35 重复注释取 b。C2/ddl-object-gaps #51 改 DETERMINISTIC 和 #52 改返回及主体均为 1064，#53 仍得 1。用 SHOW CREATE FUNCTION f1、SELECT f1() 和原元数据核验，不写 CALL 1。
7. DROP FUNCTION STORED 第 41–44 行。C/drop-event-routines #35–38 函数 f3 返回 3，依赖视图 v3，DROP 成功，读视图报 1356。按单个对象区分命名空间，删掉混合列表。R4/ddl/drop-function-stored #16 是 LOWER 的 1305，不能用 ABS 替代。该边界及未注册可加载函数只列历史，不做加载、卸载或对真实内置名称的新操作。
8. CALL 第 38–52 行及 README 交叉表。r2-call #3–4 初态两行，#8–11 定义 p(OUT ver, INOUT incr)，@inc=10，调用只绑成功，读回 42、11。#13、14 插 3 后三行，不能从一行变三行。call-errors #16 的 pout_err(@y) 绑定 1644。r1-call #15 为两行 (1,10)、(2,20)，#19 只绑第一结果集 [[1]]。#20、24 仅绑成功码，#21、23、25、28 分别观察到 99、2、6、(1,11)。#29、30 错误 1318、1414。新例给完整定义、参数和触发器实际插入。ROW_COUNT() 单独重置且紧接 CALL，不能先查警告。过程返回未显式释放时同会话 EXECUTE sp1 得 42，显式释放后才有 1243，对照已核 M2R1。避免在交叉表混用不同例程的初态与值。

按原[预检](precheck.md)交付完整替代稿，保留 26 behavior、20 observed、3 candidate。所有清理仅说明本轮新对象。最后写交接，写完停止。
