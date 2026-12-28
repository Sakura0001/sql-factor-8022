"""Reviewed routine examples for documentation only. Each branch has its own schema."""
RULE = ("每个分支及重置组使用独立空库 d 与新连接 A，已选 d，utf8mb4，严格模式，autocommit=1，sql_notes=1。"
        "只用已有例程权限，函数需已有日志策略允许，不改权限和全局设置。复合定义整条送达，客户端分隔符不属于服务端 SQL。"
        "执行前记录会话模式和 SHOW CREATE，创建后记录定义保存的模式。改变会话模式不会重写该定义，实参转换另核。"
        "下文元数据指 information_schema.ROUTINES 按 ROUTINE_SCHEMA='d'、名称及类型取唯一行，参数查 information_schema.PARAMETERS 并按 ORDINAL_POSITION 排序。"
        "失败先取诊断再核对象。每组结束回滚未提交写入，按依赖逆序仅移除本组新建的视图、触发器、例程及表，恢复会话并断开。")
T="`CREATE TABLE t(id INT PRIMARY KEY,v INT) ENGINE=InnoDB; INSERT INTO t VALUES(1,10),(2,20);`"
P="`CREATE PROCEDURE p1() SELECT 1;`"
F="`CREATE FUNCTION f1() RETURNS INT DETERMINISTIC RETURN 1;`"
A="`CREATE PROCEDURE p(IN a INT) COMMENT 'old' SELECT a;`"
I="`CREATE PROCEDURE pins(IN a INT) INSERT INTO t VALUES(a,a*10);`"
TX="先建 `CREATE PROCEDURE p3() SELECT 3;`。A 执行 `START TRANSACTION; UPDATE t SET v=11 WHERE id=1;`，命中一行。实验组接 `DROP PROCEDURE p3;`，对照组省略这一步。两组均执行 `ROLLBACK;`。B 用新快照 `SELECT v FROM d.t WHERE id=1;`，预期实验组 11、过程计数 0，对照组 10、计数 1。原 C/drop-event-routines #46–50 只观察对象未恢复。"
IO="`CREATE PROCEDURE p(OUT ver INT,INOUT incr INT) BEGIN SET ver=42; SET incr=incr+1; END; SET @ver=-1,@inc=10; CALL p(@ver,@inc); SELECT @ver,@inc;` 预期 42、11。重置后只把 @inc 改成 NULL，预期 42、NULL。r2-call #10 仅成功码，#11 才绑定两个值。"
CASES={
'15.1-CREATE-PROCEDURE':(
"8.0.22 不接受过程 IF NOT EXISTS。区分参数方向、创建时特征、调用输出和表中写入。",
"按分支建过程，初始无同名表或例程。",
"`CREATE PROCEDURE p_min() SELECT 1; SHOW CREATE PROCEDURE p_min; CALL p_min();` 核无参定义与单行 1。再建 `CREATE PROCEDURE p_min() SELECT 2;` 预期 1304，重调仍为 1。`CREATE PROCEDURE d.p_qual() SELECT 1; CALL d.p_qual();` 亦得 1。R2/ddl 的 #3–8 与 B 下同名文件分别定位。",
T+" `CREATE PROCEDURE p_io(IN a INT,OUT b INT,INOUT c INT) BEGIN SET b=a*2; SET c=c+a; INSERT INTO t VALUES(a,c); END; SET @io=7; CALL p_io(5,@o,@io); SELECT @o,@io; SELECT * FROM t WHERE id=5;` 预期 10、12 和 (5,12)。`CALL p_io(5);` 少参数为 1318，`CALL p_io(5,1,@io);` 不可写 OUT 为 1414，行数仍为 3。",
T+" `CREATE PROCEDURE pc(OUT n INT) READS SQL DATA SQL SECURITY INVOKER COMMENT 'cnt' SELECT COUNT(*) INTO n FROM t; CALL pc(@n); SELECT @n;` 得 2。核元数据 IS_DETERMINISTIC、SQL_DATA_ACCESS、SECURITY_TYPE、ROUTINE_COMMENT 为 NO、READS SQL DATA、INVOKER、cnt。",
"`CREATE PROCEDURE pd() BEGIN CREATE TABLE inner_t(a INT); SELECT 1; END; CALL pd(); SHOW CREATE TABLE inner_t;` 首次得 1 且表含列 a。`CREATE PROCEDURE pc() BEGIN COMMIT; END;` 预期可建。`CREATE PROCEDURE pu() BEGIN USE d; END;` 创建期 1314，pu 计数 0。",
"`CREATE PROCEDURE IF NOT EXISTS p_min() SELECT 1;` 预期解析错误 1064，过程数 0。只去掉 IF NOT EXISTS 再建并 `CALL p_min();` 得 1。",
"`CREATE PROCEDURE ps(x VARCHAR(10) CHARACTER SET latin1 COLLATE latin1_bin) SELECT HEX(x),COLLATION(x),x='A'; CALL ps(_latin1 0x61);` 预期 61、latin1_bin、0。参数模式默认 IN。重建只改为 latin1_swedish_ci，预期 61、latin1_swedish_ci、1。",
"`CREATE PROCEDURE pr() SELECT COUNT(*) FROM missing_t;` 预期定义可查。`CALL pr();` 预期 1146。`CREATE TABLE missing_t(i INT); CALL pr();` 此时得 0。"),
'15.1-ALTER-PROCEDURE':(
"特征变更后复查定义和调用。空特征及重复声明只按 8.0.22 历史观察设计。",
"B1–B5 先建 "+P+"，B6–B7 先建 "+A+"。记录 SHOW CREATE PROCEDURE 和原特征。",
"`ALTER PROCEDURE p1 COMMENT 'p1'; SHOW CREATE PROCEDURE p1; CALL p1();` 注释变为 p1，结果仍为 1。",
"`ALTER PROCEDURE p1 SELECT 2;` 预期 1064，`SHOW CREATE PROCEDURE p1; CALL p1();` 仍为 SELECT 1、单行 1。",
"`ALTER PROCEDURE nosuch COMMENT 'x';` 预期 1305，nosuch 计数 0，`CALL p1();` 仍得 1。",
"`ALTER PROCEDURE p1;` 预期成功，前后定义的主体相同，`CALL p1();` 得 1。C2/ddl-object-gaps #42 与 #48 中间另有改动。",
"`ALTER PROCEDURE p1 COMMENT 'a' COMMENT 'b';` 核 ROUTINE_COMMENT 为 b。`ALTER PROCEDURE p1 CONTAINS SQL NO SQL;` 核 SQL_DATA_ACCESS 为 NO SQL，`CALL p1();` 得 1。见 C2/ddl-object-gaps2 #6–9 观察。",
"`ALTER PROCEDURE p COMMENT 'multi' LANGUAGE SQL MODIFIES SQL DATA SQL SECURITY DEFINER; CALL p(9);` 原注释 old 变为 multi，核 DEFINER、MODIFIES SQL DATA、SQL 及输出 9。",
"`ALTER PROCEDURE nosuch COMMENT 'x';` 预期 1305。分别试 `ALTER PROCEDURE IF EXISTS p COMMENT 'x';`、`ALTER PROCEDURE p SELECT 2;` 和 `ALTER PROCEDURE p(a INT);`，各 1064。每次核注释仍为 old，`CALL p(11);` 得 11。历史 R4 #17、20 的 multi 来自另一初态。"),
'15.1-DROP-PROCEDURE':(
"一次只删一个过程。成功码、Note、元数据和隐式提交独立核对。",
"B1、B4 建 "+P+"，其余按各组说明。",
"`CALL p1(); DROP PROCEDURE p1;` 首次读 1，删除后过程计数 0，`CALL p1();` 预期 1305。",
T+TX,
"automatic_sp_privileges 只保留环境前提。没有授权前后快照，不能从例程消失推出权限变化，不设计权限操作。",
"`DROP PROCEDURE IF EXISTS p1; SHOW WARNINGS;` 首次无缺失提示，原样再做一次预期成功且有 Note 1305，两次后过程数均为 0。",
"`CREATE PROCEDURE p() SELECT 1; CREATE PROCEDURE q() SELECT 2; DROP PROCEDURE p; CALL q();` 得 2。再 `DROP PROCEDURE p;` 为 1305。`DROP PROCEDURE IF EXISTS q;` 成功后 q 计数 0。`DROP PROCEDURE IF EXISTS p; SHOW WARNINGS;` 预期 Note 1305。",
"`CREATE PROCEDURE d.s1() SELECT 1; CREATE FUNCTION d.s1() RETURNS INT DETERMINISTIC RETURN 2; DROP PROCEDURE d.s1; SELECT d.s1();` 得 2。仅 FUNCTION 一行，重复删除过程为 1305。"),
'15.1-CREATE-FUNCTION-STORED':(
"仅存储函数。返回转换和实参转换分开核对，函数用 SELECT 调用。8.0.22 不使用 IF NOT EXISTS 作正例。",
"记录创建和调用时的 sql_mode。独立负例用不同函数名，失败后核元数据计数 0。",
F+" `SELECT f1();` 得 1，重复创建为 1304，旧主体不变。",
"`CREATE FUNCTION fb() RETURNS BINARY(4) DETERMINISTIC RETURN 'A'; SELECT HEX(fb()),LENGTH(fb());` 得 41000000、4。`CREATE FUNCTION fd() RETURNS DECIMAL(4,2) DETERMINISTIC RETURN 1.234; SELECT fd(); SHOW WARNINGS;` 预期 1.23，单查 Note 1265。B #16–19 是观察。",
"`CREATE FUNCTION fc(x INT) RETURNS INT DETERMINISTIC READS SQL DATA SQL SECURITY INVOKER COMMENT 'fn comment' RETURN x+1; SELECT fc(1),fc(NULL);` 预期 2、NULL。核 YES、READS SQL DATA、INVOKER 及注释。若日志前提允许，另建 `CREATE FUNCTION fx() RETURNS INT RETURN 1;`，核默认 NO、CONTAINS SQL、DEFINER。",
"分别以 `CREATE FUNCTION f_bad() RETURNS INT DETERMINISTIC BEGIN` 开始并以 `END` 结束。主体 `SELECT 1; RETURN 1;` 为 1415，`COMMIT; RETURN 1;` 与 `CREATE TABLE q(i INT); RETURN 1;` 各为 1422，`USE d; RETURN 1;` 为 1314，`SET @a=1;` 缺 RETURN 为 1320。均核创建期，历史本分支只绑 1415。",
"`CREATE FUNCTION fo(OUT x INT) RETURNS INT DETERMINISTIC RETURN x;` 预期 1064，替换为 INOUT 也预期 1064。只去掉方向后建成，`SELECT d.fo(7);` 得 7。",
T+" `CREATE FUNCTION fs(x TINYINT) RETURNS INT DETERMINISTIC RETURN x; SELECT fs(100);` 得 100。严格模式 `SELECT fs(1000);` 为 1264。`CREATE FUNCTION fq() RETURNS INT READS SQL DATA RETURN (SELECT COUNT(*) FROM t); SELECT fq();` 得 2。",
"`CREATE FUNCTION ft() RETURNS SET('a','b') DETERMINISTIC RETURN 'a'; SELECT ft();` 得 a。`CREATE FUNCTION fr() RETURNS INT READS SQL DATA RETURN (SELECT COUNT(*) FROM absent_t);` 可建，`SELECT fr();` 为 1146。独立会话创建和调用均设非严格模式 `SET SESSION sql_mode=''; CREATE FUNCTION fo(x TINYINT) RETURNS TINYINT DETERMINISTIC RETURN x; SELECT fo(1000),fo(-1000);` 预期 127、-128，结束恢复。"),
'15.1-ALTER-FUNCTION':(
"ALTER FUNCTION 仅改存储函数特征，返回声明、函数体和确定性另做负例。",
F+" 先保存 SHOW CREATE FUNCTION f1 的定义并确认返回 1。",
"`ALTER FUNCTION f1 COMMENT 'c1'; SHOW CREATE FUNCTION f1; SELECT f1();` 核 c1 与 1。再 `ALTER FUNCTION f1 COMMENT 'a' COMMENT 'b';` 预期注释 b。",
"分别试 `ALTER FUNCTION f1 RETURN 2;`、`ALTER FUNCTION f1 RETURNS INT;`、`ALTER FUNCTION f1(x INT) RETURNS INT;`。每次预期 1064，`SHOW CREATE FUNCTION f1; SELECT f1();` 仍是 RETURN 1、值 1。",
"`ALTER FUNCTION nosuch COMMENT 'x';` 预期 1305，nosuch 计数 0，`SELECT f1();` 得 1。",
"`ALTER FUNCTION f1; SHOW CREATE FUNCTION f1; SELECT f1();` 按 C #18 设计，预期空特征可接受，主体不变，得 1。",
"`ALTER FUNCTION f1 DETERMINISTIC;` 预期 1064，`SHOW CREATE FUNCTION f1; SELECT f1();` 确定性仍为 YES，得 1。"),
'15.1-DROP-FUNCTION-STORED':(
"仅对明确创建的存储函数做对照。内置名称和可加载函数只记录历史边界。",
"B1、B4 建 "+F+"。只使用本组自建的存储函数，删除时限定库名。",
"`SELECT d.f1(); DROP FUNCTION d.f1;` 删除前得 1，函数计数变为 0，`SELECT d.f1();` 预期 1305。",
"`CREATE FUNCTION f3() RETURNS INT DETERMINISTIC RETURN 3; CREATE VIEW v3 AS SELECT f3() AS x; SELECT x FROM v3; DROP FUNCTION d.f3;` 删除前得 3。`SELECT * FROM v3;` 预期 1356，单查视图仍在。C/drop-event-routines #35–38 是观察。",
"仅存储函数与可加载函数的名称冲突候选。无同名注册及解析证据，保留缺口，不设计加载、卸载或同名操作。",
"`DROP FUNCTION IF EXISTS d.f1; SHOW WARNINGS;` 首次不应有缺失提示，重复该组预期成功并有 Note 1305。函数计数 0。",
"`CREATE FUNCTION d.qf() RETURNS INT DETERMINISTIC RETURN 1; SELECT d.qf(); DROP FUNCTION d.qf;` 得 1 后计数 0。再次 `DROP FUNCTION d.qf;` 为 1305。`DROP FUNCTION IF EXISTS d.qf; SHOW WARNINGS;` 核成功和 Note 1305。",
"`CREATE PROCEDURE p() SELECT 1;` 对仅有过程的名称，`DROP FUNCTION d.p;` 预期 1305，`CALL p();` 得 1。R4 #16 的 LOWER 为 1305，#17 仍得 abc，#18 未注册名为 1305，仅列历史。"),
'15.2-CALL':(
"CALL 逐组取尽所有结果和结束状态。OUT 回写、结果集、受影响行和异常分别判定。",
"B4、B5、B6 先建 "+T+"。B5、B6 再建 "+I+"。每组使用独立用户变量。",
"`CREATE PROCEDURE p0() SELECT 1; CALL p0; CALL p0();` 两次分别取完，各一行 1。",
IO,
"`CREATE PROCEDURE pout_err(OUT y INT) BEGIN SET y=7; SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='boom'; END; SET @y=-1; CALL pout_err(@y);` 预期 1644，另核 `SELECT @y;` 仍为 -1。历史只绑错误码。",
"`CREATE PROCEDURE prs() SELECT id,v FROM t ORDER BY id; CALL prs();` 单结果集依次为 (1,10)、(2,20)。再 `SELECT 1;` 得 1。",
"`CALL pins(3); SELECT id,v FROM t ORDER BY id;` #13 仅成功码，#14 才核三行 (1,10)、(2,20)、(3,30)。",
"`CALL pins(3); SELECT ROW_COUNT();` 之间不插入 SHOW 或查询，预期 1。随后 `SELECT v FROM t WHERE id=3;` 得 30。内部 @rc 与外部 ROW_COUNT() 不通用，此项仍是候选。",
"`CREATE PROCEDURE p_multi() BEGIN SELECT 1; SELECT 2; END; CALL p_multi();` 支持多结果的客户端依次取 1、2 和结束状态，再 `SELECT 99;` 得 99。r1-call #19 只绑第一结果集 [[1]]。",
"`CREATE PROCEDURE pe(OUT e INT) BEGIN DECLARE EXIT HANDLER FOR SQLEXCEPTION SET e=99; SIGNAL SQLSTATE '45000'; SET e=2; END; CALL pe(@e); SELECT @e;` 预期 99。新组只换 CONTINUE，预期 2。r1-call #20 只绑成功码，#21、23 的 99、2 为观察。",
"`CREATE PROCEDURE p_set(INOUT x INT) SET x=x+1; CREATE PROCEDURE p_outer(OUT o INT) BEGIN DECLARE v INT DEFAULT 5; CALL p_set(v); SET o=v; END; CALL p_outer(@o); SELECT @o;` 预期 6。`CREATE TABLE trig(id INT,v INT); CREATE TRIGGER tr_bi BEFORE INSERT ON trig FOR EACH ROW CALL p_set(NEW.v); INSERT INTO trig VALUES(1,10); SELECT * FROM trig;` 得 (1,11)。#24 只绑成功，#25、28 是观察。",
"`CREATE PROCEDURE p0() SELECT 1; CALL p0(1);` 预期 1318，`CALL p0();` 得 1。",
"`CREATE PROCEDURE pout(OUT x INT) SET x=1; CALL pout(5);` 预期 1414。换 `CALL pout(@x); SELECT @x;` 得 1。")}
CROSS=[
"## 跨主题独立对照","",RULE,"",
"每行重置。对照[事务](../m1r1/README.md)和[会话与预处理](../m2r1/README.md)，以下预期未运行。","",
"|场景|操作与判定|","|---|---|",
"|动态 SQL|`CREATE PROCEDURE ps() PREPARE sp1 FROM 'SELECT 42'; CALL ps(); EXECUTE sp1;` 得 42。`DEALLOCATE PREPARE sp1;` 后再 `EXECUTE sp1;` 预期 1243。|",
"|调用诊断|`CREATE PROCEDURE p0() SELECT 1; CALL p0(1); SHOW ERRORS;` 立即取 1318。改为 `CALL p0();` 取尽单行 1 后核 SHOW ERRORS 为空。|",
"|参数回写|"+IO+"|",
"|DML 回滚|"+T+I+" `START TRANSACTION; CALL pins(3); SELECT v FROM t WHERE id=3;` 得 30。`ROLLBACK;` 后 B 新读 `SELECT COUNT(*) FROM d.t;` 得 2，换 COMMIT 为 3。|",
"|隐式提交|"+T+TX+"|"]

