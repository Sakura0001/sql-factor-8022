# MySQL 8.0.22 存储例程与 CALL

7 主题，49 分支。17 个分支有行集判据，7 个只绑错误，2 个只绑成功。另有 20 个观察、3 个候选。新增对照未执行。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E01R1/assessment.md)

- [CREATE PROCEDURE](topics/15.1-CREATE-PROCEDURE.md)　8.0.22 不接受过程 IF NOT EXISTS。区分参数方向、创建时特征、调用输出和表中写入。
- [ALTER PROCEDURE](topics/15.1-ALTER-PROCEDURE.md)　特征变更后复查定义和调用。空特征及重复声明只按 8.0.22 历史观察设计。
- [DROP PROCEDURE](topics/15.1-DROP-PROCEDURE.md)　一次只删一个过程。成功码、Note、元数据和隐式提交独立核对。
- [CREATE FUNCTION (STORED)](topics/15.1-CREATE-FUNCTION-STORED.md)　仅存储函数。返回转换和实参转换分开核对，函数用 SELECT 调用。8.0.22 不使用 IF NOT EXISTS 作正例。
- [ALTER FUNCTION](topics/15.1-ALTER-FUNCTION.md)　ALTER FUNCTION 仅改存储函数特征，返回声明、函数体和确定性另做负例。
- [DROP FUNCTION (STORED)](topics/15.1-DROP-FUNCTION-STORED.md)　仅对明确创建的存储函数做对照。内置名称和可加载函数只记录历史边界。
- [CALL](topics/15.2-CALL.md)　CALL 逐组取尽所有结果和结束状态。OUT 回写、结果集、受影响行和异常分别判定。

## 跨主题独立对照

每个分支及重置组使用独立空库 d 与新连接 A，已选 d，utf8mb4，严格模式，autocommit=1，sql_notes=1。只用已有例程权限，函数需已有日志策略允许，不改权限和全局设置。复合定义整条送达，客户端分隔符不属于服务端 SQL。执行前记录会话模式和 SHOW CREATE，创建后记录定义保存的模式。改变会话模式不会重写该定义，实参转换另核。下文元数据指 information_schema.ROUTINES 按 ROUTINE_SCHEMA='d'、名称及类型取唯一行，参数查 information_schema.PARAMETERS 并按 ORDINAL_POSITION 排序。失败先取诊断再核对象。每组结束回滚未提交写入，按依赖逆序仅移除本组新建的视图、触发器、例程及表，恢复会话并断开。

每行重置。对照[事务](../m1r1/README.md)和[会话与预处理](../m2r1/README.md)，以下预期未运行。

|场景|操作与判定|
|---|---|
|动态 SQL|`CREATE PROCEDURE ps() PREPARE sp1 FROM 'SELECT 42'; CALL ps(); EXECUTE sp1;` 得 42。`DEALLOCATE PREPARE sp1;` 后再 `EXECUTE sp1;` 预期 1243。|
|调用诊断|`CREATE PROCEDURE p0() SELECT 1; CALL p0(1); SHOW ERRORS;` 立即取 1318。改为 `CALL p0();` 取尽单行 1 后核 SHOW ERRORS 为空。|
|参数回写|`CREATE PROCEDURE p(OUT ver INT,INOUT incr INT) BEGIN SET ver=42; SET incr=incr+1; END; SET @ver=-1,@inc=10; CALL p(@ver,@inc); SELECT @ver,@inc;` 预期 42、11。重置后只把 @inc 改成 NULL，预期 42、NULL。r2-call #10 仅成功码，#11 才绑定两个值。|
|DML 回滚|`CREATE TABLE t(id INT PRIMARY KEY,v INT) ENGINE=InnoDB; INSERT INTO t VALUES(1,10),(2,20);``CREATE PROCEDURE pins(IN a INT) INSERT INTO t VALUES(a,a*10);` `START TRANSACTION; CALL pins(3); SELECT v FROM t WHERE id=3;` 得 30。`ROLLBACK;` 后 B 新读 `SELECT COUNT(*) FROM d.t;` 得 2，换 COMMIT 为 3。|
|隐式提交|`CREATE TABLE t(id INT PRIMARY KEY,v INT) ENGINE=InnoDB; INSERT INTO t VALUES(1,10),(2,20);`先建 `CREATE PROCEDURE p3() SELECT 3;`。A 执行 `START TRANSACTION; UPDATE t SET v=11 WHERE id=1;`，命中一行。实验组接 `DROP PROCEDURE p3;`，对照组省略这一步。两组均执行 `ROLLBACK;`。B 用新快照 `SELECT v FROM d.t WHERE id=1;`，预期实验组 11、过程计数 0，对照组 10、计数 1。原 C/drop-event-routines #46–50 只观察对象未恢复。|
