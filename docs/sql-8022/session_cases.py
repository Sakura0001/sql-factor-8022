"""Independent reading examples for MySQL 8.0.22. These strings are never run."""
RULE = ('各组从独立测试库 d 和新连接 A 开始，B 为另一连接。装载后提交。只取目标响应，诊断按分支顺序，禁用工具自动附加查询。'
        '每组结束仅清理本组新对象，恢复会话设置并关闭专用连接。历史编号仅定位，所有新预期均待验。')
PS = ("CREATE TABLE t(a INT,b VARCHAR(20)) ENGINE=InnoDB; INSERT INTO t VALUES (1,'x'),(2,'y'),(3,'z'); COMMIT; "
      "各例语句名起初不存在，仅用 SQL PREPARE，不推断原生协议。离组前用 DEALLOCATE PREPARE 逐一释放仍存在的名字。")
DIAG = ('先保存 sql_mode、max_error_count、sql_notes。初设 SESSION max_error_count=64、sql_notes=1。'
        '每种诊断读法均在同一连接重新触发，只有连续诊断组例外。结果比较 Level、Code 和消息要点。')
WARN = DIAG + ("SET SESSION sql_mode=''; CREATE TABLE wt(a TINYINT NOT NULL,b CHAR(2)) ENGINE=InnoDB; "
               "称 W 为 INSERT INTO wt VALUES (300,'abc'),(400,'def')。每组空表起步。")
ERR = DIAG + ("SET SESSION sql_mode='ERROR_FOR_DIVISION_BY_ZERO'; CREATE TABLE t(id INT PRIMARY KEY,v INT); "
              "INSERT INTO t VALUES (1,10); COMMIT; E 为 CREATE TABLE t(id INT)，W 为 SELECT 1/0，S 为 SELECT id FROM t。")
CHAR = ('库 d 默认 latin1、latin1_swedish_ci。先保存 A、B 四项，A 初始 SET NAMES utf8mb4 COLLATE utf8mb4_bin。'
        '按 SELECT @@character_set_client,@@character_set_connection,@@character_set_results,@@collation_connection 顺序取四元组。'
        '固定 utf8mb4 默认排序 utf8mb4_0900_ai_ci。客户端发送 UTF-8 字节，驱动不额外切换。结束核 B 不变并关闭专用连接。')
IX = ('CREATE TABLE d.t(id INT PRIMARY KEY,a INT,b VARCHAR(20),KEY k1(a,b),UNIQUE KEY uk(b(4)),KEY kexpr((a+1))) ENGINE=InnoDB; '
      '按 Key_name、Seq_in_index 比较普通输出，不固定 Cardinality 或显示顺序。')
PLAN = ('CREATE TABLE t(id INT PRIMARY KEY,a INT,KEY ka(a)) ENGINE=InnoDB; INSERT INTO t VALUES (1,10),(2,20),(3,30); COMMIT; '
        '独立查询 SELECT * FROM t WHERE a=10 应得 (1,10)。计划不证明结果，不锁定估计行数、选中索引、代价和耗时。')
CASES = {
'15.5-PREPARE': (
'区分准备失败、名字替换与执行失败。参数推导限定 8.0.22。', PS,
"PREPARE s1 FROM 'SELECT a FROM t WHERE a = ?' 成功。SET @v=2 后 EXECUTE s1 USING @v 得 2。DEALLOCATE PREPARE s1 后同样执行核 1243。只把 EXECUTE B1 的历史行集归到原步骤。",
"A 执行 PREPARE S4 FROM 'SELECT 1'，EXECUTE s4 得 1。B 首次 EXECUTE s4 核 1243，B 再 PREPARE s4 FROM 'SELECT 7' 得独立名字。A 用 PREPARE s4 FROM 'SELECT 99' 覆盖后执行得 99。再 PREPARE s4 FROM 'SELECT FROM' 核 1064，A 执行旧名核 1243，B 仍得 7。参照 ps-basic #16–21。",
"SET @q='SELECT 1;' 后 PREPARE s FROM @q，EXECUTE s 得 1。独立改为两句 'SELECT 1; SELECT 2'、NULL 或 PREPARE s FROM (SELECT 'SELECT 1') 分别核 1064。对照 ps-basic #45、58–60 和 prepared-supp #57–60。",
"PREPARE s FROM 'SELECT a FROM t WHERE a ? 1' 和 PREPARE s FROM 'SELECT * FROM ?' 核 1064。前者缺操作符。WHERE ? = ? 使用两个值，另绑 1、1 应保留三行。PREPARE q FROM 'SELECT ''?''' 后 EXECUTE q 得文字问号。PREPARE o FROM 'SELECT a FROM t ORDER BY ?' 绑 1，核集合 1、2、3，不推断排序。IN (?) 绑 2 得单行 2。见 ps-basic #22–26 及 prepared-supp #70–79。",
"PREPARE c FROM 'CREATE TABLE aux(a INT)' 为待验正例。核准备阶段无 aux，EXECUTE c 后有 a 列。prepared-supp #31–32、41–42 分别为建触发器和 SHOW WARNINGS 的准备失败 1295，#49–50 为 COMMIT 准备成功。另对照 ps-basic #52–54 的 START TRANSACTION 和 COMMIT，不能推广同一限制到所有 DDL。",
None,
"只记录 @@max_prepared_stmt_count 上限。容量充足时 PREPARE s FROM 'SELECT 1' 和 PREPARE u FROM 'SELECT 2' 后，失败覆盖 s，EXECUTE s 核 1243，EXECUTE u 仍得 2。ps-scope #31 的 1461 限原环境，不调上限或耗尽容量。自动重准备见 EXECUTE B7。",
"PREPARE addp FROM 'SELECT ? + 1 AS r' 后分别 SET @s='5'、SET @s='abc'、SET @s=NULL，再 EXECUTE addp USING @s，预期 6、1、NULL。第二组立即 SHOW WARNINGS 核 1292。另组 PREPARE strp FROM 'SELECT CONCAT(?, ''x'')' 绑 5 得 '5x'。记录各次结果列类型与值，勿从显示文本倒推参数类型。参照 prepared-supp #96–105。"),
'15.5-EXECUTE': (
'历史只绑定 B1 和 B6 三项行集。INTO 的赋值和后续读取分开。', PS,
"PREPARE s1 FROM 'SELECT a FROM t WHERE a = ?'。先 SET @v=2，再 EXECUTE s1 USING @v 得 [[2]]。仅改为 SET @v=3 再执行得 [[3]]。ps-basic #7、9 各自只绑行集。",
"PREPARE s FROM 'SELECT a FROM t WHERE a=? OR a=? ORDER BY a'。SET @v=2,@w=3 后 EXECUTE s USING @v 核 1210，多传一个 @w 也核 1210。EXECUTE s USING @v,@w 得 2、3。原 ps-basic #27–31 参数数目另看原句。",
"PREPARE s FROM 'SELECT ? + 1'。将 @v 分别设为 2、'abc'、NULL、2.5，逐次 EXECUTE s USING @v 核 3、1、NULL、3.5。第二组立即核 1292。另改 SELECT ? AS x，按输入核原值或 NULL 并记录返回元数据，不套用加法转换。",
"PREPARE s10 FROM 'SELECT a INTO @out FROM t WHERE a = ?'。各组先 SET @out=-99。SET @v=3 后 EXECUTE s10 USING @v 无行集，SELECT @out 才得 3，见 ps-basic #40–42。重置后 @v=99 核警告 1329 和 -99。另 PREPARE m FROM 'SELECT a INTO @out FROM t WHERE a<=?' 绑 2 核 1172，不固定错误后的变量值。",
"EXECUTE nosuch 核 1243。另 PREPARE s FROM 'SELECT 1' 后 EXECUTE s 得 1，DEALLOCATE PREPARE s 后 EXECUTE s 核 1243。",
"PREPARE s17 FROM 'SELECT a FROM t ORDER BY a LIMIT ?'。SET @n=2 后 EXECUTE s17 USING @n 得 [[1],[2]]，仅此为 ps-basic #57 绑定。另建 CREATE PROCEDURE pc(IN x INT, OUT y INT) SET y=x*2，PREPARE sc FROM 'CALL pc(?, @o)'，SET @i=21,@o=NULL 后 EXECUTE sc USING @i，SELECT @o 核 42。ps-scope #40–47 仅观察。",
"PREPARE m FROM 'SELECT * FROM t ORDER BY a'。EXECUTE m 先得三行两列。对照无 DDL 重试与 ALTER TABLE t ADD COLUMN c INT DEFAULT 7 后重试，后者三行各多一列 7。每次执行前后用 SHOW SESSION STATUS LIKE 'Com_stmt_reprepare' 比增量，候选 0 与正值。只在本组新建 t 上移除表后再执行核 1146，核 DEALLOCATE PREPARE m。ps-scope #36–39 只投影 a，仍为 1、2。prepared-supp #106–111 星号由 (2,20) 到 (2,20,7)，两个历史初态分开。",
"PREPARE p1 FROM 'SELECT ?'，SET @v=1 后 EXECUTE p1 USING @v 得 1。EXECUTE p1 USING 1 和 EXECUTE p1 USING ? 各核 1064。prepared-supp #8–11 另有建过程 px 失败 1064，随后 CALL px() 才是 1305。"),
'15.5-DEALLOCATE-PREPARE': (
'显式释放与过程返回分开。容量上限不能判定名字仍存在。', PS,
"PREPARE s2 FROM 'SELECT 1' 后 EXECUTE s2 得 1。DEALLOCATE PREPARE s2 成功，再 EXECUTE s2 核 1243。另一组只改成 DROP PREPARE s2，预期相同。见 ps-basic #34–39。",
"DEALLOCATE PREPARE nosuch 核 1243。另 PREPARE s FROM 'SELECT 2' 后连续两次 DEALLOCATE PREPARE s，首次成功，第二次核 1243。",
None,
"只在无其他活动时比较 SHOW GLOBAL STATUS LIKE 'Prepared_stmt_count'。PREPARE s FROM 'SELECT 1' 前、后、DEALLOCATE PREPARE s 后候选为 n、n+1、n。@@max_prepared_stmt_count 不变。并发时以 EXECUTE s 报 1243 判定名字失效，不试探上限。",
"CREATE PROCEDURE pp() BEGIN PREPARE sp1 FROM 'SELECT 42'; END。CALL pp() 后同会话 EXECUTE sp1 得 42，参照 ps-scope #8–10。另建 CREATE PROCEDURE p_dyn() BEGIN PREPARE s FROM 'SELECT 1'; EXECUTE s; DEALLOCATE PREPARE s; END。CALL p_dyn() 得 1，之后 EXECUTE s 核 1243，见 prepared-supp #86–88。"),
'15.7-SET': (
'区分变量作用域、错误后残留与后续读回。全局和持久化仅列前提。','A、B 初始用户变量均未定义，记录两端会话 sql_mode，A 设为非空模式后开始。',
"SET @v=1，SET @v:=@v+1，SET @v='a' 后每次 SELECT @v 分别核 1、2、'a'。B 读 @v 始终为 NULL。",
"独立对照 SET SESSION sql_mode=''、SET LOCAL sql_mode=''、SET @@SESSION.sql_mode=''、SET @@LOCAL.sql_mode=''、SET @@sql_mode=''、SET sql_mode=''。A 的 SELECT @@session.sql_mode 核空串，B 保持本端初值。见 set_show #43–44。",
"仅比较已存全局与会话读值，二者允许不同。set_show #67 对会话专用变量的全局赋值报 1228。权限和动态性是前提，不变更实例。",
"仅查历史。set_show #66、71、72 分别记录 1228、1238、1193。区分运行值与持久化目标，不能由读会话值证明重启后生效。不写配置。",
"每组先 SET @a=9,@b=8。成功对照 SET @a=1,@b=2 后 SELECT @a,@b 得 1、2。另 SET @a=1,@@nosuch=2 核 1193，预期仍为 9、8。set_show #73–74 是作用域错误 1229 后 @atomic 仍为 NULL，不能证明其他错误都原子。",
"候选。SET @v=9 后建 CREATE PROCEDURE pl(IN n INT) BEGIN DECLARE v INT; SET v=n+1; SELECT v,@v; END。CALL pl(3) 核 4、9，返回后 SELECT @v 仍为 9。",
"仅记录敏感变量所需权限、会话作用域和日志前提。无历史判据，不改变权限、日志或全局状态。"),
'15.7-SET-NAMES': (
'连接字符集、客户端真实字节和列的排序规则分列。', CHAR,
"SET NAMES utf8mb4 后四项为 utf8mb4、utf8mb4、utf8mb4、utf8mb4_0900_ai_ci，见 set_show #7–8。CREATE TABLE cs(s VARCHAR(8)) CHARACTER SET utf8mb4，INSERT INTO cs VALUES ('é') 后 SELECT HEX(s),LENGTH(s),CHAR_LENGTH(s) FROM cs 核 C3A9、2、1。",
"SET NAMES utf8mb4 COLLATE utf8mb4_bin 后前三项 utf8mb4，第四项 utf8mb4_bin。SELECT HEX('é'),LENGTH('é'),'A'='a' 核 C3A9、2、0。换为 utf8mb4_0900_ai_ci 只将比较结果改为 1，独立列定义不变。",
"独立组 SET NAMES utf8mb4 COLLATE latin1_swedish_ci 核 1253，SET NAMES nosuchcharset 核 1115，SET NAMES utf8mb4 COLLATE nosuch_collation 核 1273，SET NAMES '' 核 1115。每次错误后比较四元组与初态相等。见 set_show #15–18。",
"SET CHARACTER SET utf8mb4 后四项为 utf8mb4、latin1、utf8mb4、latin1_swedish_ci，见 set_show #22–23。发送相同 C3A9，SELECT HEX('é'),LENGTH('é') 按转换至 latin1 核 E9、1。改 SET NAMES utf8mb4，连接项为 utf8mb4，核 C3A9、2。勿用带引入符的字面量代替客户端转换。",
"候选。仅列禁止作为客户端字符集的输入边界，例如 ucs2。前提是客户端与服务器均可辨认该名称，失败时核四项未变化。无协议层结论。"),
'15.7-SHOW-WARNINGS': (
'每次从目标响应直接进入指定诊断。列表容量、条件总数和工具附加语句分开。', WARN,
"W 后立即 SHOW WARNINGS，按 g2-warnings #20–22 核四行 Warning，代码依次 1264、1265、1264、1265，对应两行的 a 越界和 b 截断。诊断后再查 SELECT a,b FROM wt 核多重集 (127,'ab')、(127,'de')。",
"W 后各自重测 SHOW WARNINGS LIMIT 1、SHOW WARNINGS LIMIT 1,1、SHOW WARNINGS LIMIT 0，分别得首条 1264、第二条 1265、空集。独立 SHOW COUNT(*) WARNINGS 得 4。不要将 LIMIT 当成存储上限。",
"W 后分组 SHOW ERRORS 空集，SHOW COUNT(*) ERRORS 得 0，SHOW COUNT(*) WARNINGS 得 4。换不存在表 SELECT * FROM nosuchtable 后 SHOW ERRORS 与 SHOW WARNINGS 均核 Error 1146。",
"连续组 W 后 SHOW WARNINGS 两次，再 SHOW COUNT(*) WARNINGS，候选四行、四行、4。对照 W 后插入 SELECT a FROM wt 再 SHOW WARNINGS 核空，单列 SELECT 1 无表查询组，单独记录是否保留，禁止工具额外读变量。",
"SET SESSION max_error_count=0 后 W，列表空、总数 4。另恢复 64，确认表 absent 不存在。SET SESSION sql_notes=0 后 DROP TABLE IF EXISTS absent 核列表空，对照 sql_notes=1 核 Note 1051。关闭 Note 时另跑 W 仍核四条 Warning。",
"关闭工具自动查询。max_error_count 分别为 0 和 1024，SELECT * FROM nosuchtable 报 1146 后列表分别 0 行和 1 行，总数均为 1。另组 SET SESSION max_error_count=1 后 W，列表只存 1264，偏移 1 为空，总数 4。见 g2-warnings #4–13、23–27。",
"A 执行 SELECT * FROM nosuchtable 核 1146，B 执行 SELECT CAST('abc' AS UNSIGNED) 后立即 SHOW WARNINGS 核 1292。A 再 SHOW WARNINGS 仍为 1146。对照 A 出错后先成功读 SELECT a FROM wt，A 再查诊断为空。",
"show-warnings #6 响应带警告而 #7 显式查询为空。独立组 W 后直接 SHOW WARNINGS 核四行，另组 W 后先 SELECT @@warning_count 核 4 再 SHOW WARNINGS 核是否已清空。区分响应附带字段与实际追加 SQL，记录客户端发送序列。",
"建 CREATE PROCEDURE pw() INSERT INTO wt VALUES (700,'mno'),(800,'pqr')。CALL pw() 后立即 SHOW WARNINGS 核四行，两组 1264、1265。独立重触发查询 SELECT @@warning_count 得 4。对照直接执行相同 INSERT，核两行 (127,'mn')、(127,'pq')。见 g2-warnings #29–32。"),
'15.7-SHOW-ERRORS': (
'错误列表只看 Error。条件总数另含 Warning 和启用的 Note。', ERR,
"E 失败 1050 后直接 SHOW ERRORS 核一行 Error 1050 及表名。连续 SHOW COUNT(*) ERRORS 得 1。S 成功后 SHOW ERRORS 为空，表中仍仅 (1,10)。",
"W 得 NULL。独立 SHOW ERRORS 为空，SHOW WARNINGS 核 Warning 1365，SHOW COUNT(*) ERRORS 得 0，SHOW COUNT(*) WARNINGS 得 1，见 showerrors #10–14。",
"E 后重测 SHOW ERRORS LIMIT 1、SHOW ERRORS LIMIT 0,1 均核一行，SHOW ERRORS LIMIT 1,1 和 SHOW ERRORS LIMIT 0 为空。SHOW ERRORS LIMIT -1、SHOW ERRORS WHERE 1=1、SHOW ERRORS LIKE 'x'、SHOW ERROR、SHOW COUNT(*) ERROR 分别核 1064。",
"分别在 S、W、E 后直接 SELECT @@error_count,@@warning_count 核 (0,0)、(0,1)、(1,1)。另重触发分别用 SHOW COUNT(*) ERRORS 与 SHOW COUNT(*) WARNINGS 核两值。showerrors #26 是 #25 语法错误后的变量查询 (1,1)，不是 LIMIT 行集。",
"候选。PREPARE se FROM 'SHOW ERRORS' 核 1295，随后直接 SHOW ERRORS 核该错误。prepared-supp #43–44 是跨主题参考，不增加本分支绑定。"),
'15.7-SHOW-CREATE-TABLE': (
'核规范化对象定义。展示选项与物理状态分别记录。','固定 sql_quote_show_create=1、默认库 d、引擎 InnoDB、字符集 utf8mb4，记录 sql_mode。各对象独立重建。',
"CREATE TABLE d.t2(id INT PRIMARY KEY,v VARCHAR(10) DEFAULT 'x',KEY k(v(4))) ENGINE=InnoDB。SHOW CREATE TABLE d.t2 与当前库下 SHOW CREATE TABLE t2 核同一对象，id 非空、默认值 x、前缀 4。只改 sql_quote_show_create 核引号差异。",
"CREATE TABLE t(id INT AUTO_INCREMENT PRIMARY KEY,a INT DEFAULT 1 COMMENT 'a',b VARCHAR(24),g INT AS (a+1) STORED,KEY ab(a,b(4)) INVISIBLE,UNIQUE KEY ub(b),KEY fx((a+1)),CONSTRAINT pos CHECK(a>0)) ENGINE=InnoDB。SHOW CREATE TABLE t 核自增、默认与注释、生成方式、列序、前缀、不可见性、唯一性、表达式和检查约束，忽略规范化空格。",
"CREATE TABLE t(a INT) 后 CREATE VIEW v AS SELECT a FROM t。SHOW CREATE TABLE v 核视图名及投影列 a，不能按基表引擎比较。SHOW CREATE TABLE information_schema.TABLES 的历史定义独立看待，不把账号或全文设为常量。",
"固定 auto_increment_increment 与 auto_increment_offset 均为 1。CREATE TABLE ai(id INT PRIMARY KEY AUTO_INCREMENT,v INT)，INSERT INTO ai(v) VALUES(10),(20)。SHOW CREATE TABLE ai 预期下一值 3。TRUNCATE TABLE ai 后 INSERT INTO ai(v) VALUES(30)，核 (1,30) 和下一值 2。show-create-table #31 的 4 仅限历史。",
"仅列已有 SQL SECURITY DEFINER 过程与底表的权限前提。历史 CALL 返回的定义按目标库表和稳定字段比对，不能推断调用者享有直接访问权。不创建账户或切换身份。",
"具备 MyISAM 才适用。建表前 SET SESSION sql_mode=''，CREATE TABLE rf(a INT) ENGINE=MyISAM ROW_FORMAT=COMPRESSED。g2-batch3 #89 的 SHOW CREATE TABLE rf 含 COMPRESSED，#90 的 SHOW TABLE STATUS LIKE 'rf' 为 Fixed。另组在建表前切换严格模式，分开比较建表响应、诊断与对象残留。"),
'15.7-SHOW-INDEX': (
'区分普通输出、过滤后的索引行与估算统计。',IX,
"SHOW INDEX FROM d.t 核五行。PRIMARY 的 id 与 uk 的 b 各一行，Non_unique=0，uk 的 Sub_part=4。k1 的 a、b 序号为 1、2。kexpr 的 Column_name 为 NULL，Expression 核 a+1。初态 Visible 均 YES。SHOW KEYS FROM d.t 复核同一集合。",
"SHOW INDEX FROM d.t WHERE Key_name='k1' 返回两行 a、b，按序号比较。改 WHERE Non_unique=0 只见 PRIMARY、uk。改 WHERE Visible='NO' 初态为空。",
"SHOW INDEX 缺表名核 1064，SHOW INDEX FROM nosuch 核 1146，SHOW INDEX FROM nodb.t 核 1049。另建 CREATE VIEW v AS SELECT id,a FROM t 及 CREATE TEMPORARY TABLE tt(id INT PRIMARY KEY,y INT,KEY ky(y))。分别对 v、tt、information_schema.TABLES 查普通索引，按 show-index #39–42 核 0、2、0 行。",
"ANALYZE TABLE d.t 后索引定义不变。ALTER TABLE d.t ALTER INDEX k1 INVISIBLE 后 SHOW INDEX FROM d.t 核 k1 两行 Visible=NO，改 VISIBLE 复原。DROP INDEX k1 ON d.t 后余三行。另组 CREATE TABLE child(id INT PRIMARY KEY,p INT,FOREIGN KEY(p) REFERENCES t(id)) ENGINE=InnoDB，核 p 有前导索引，先清 child。MyISAM 的 DISABLE KEYS 和 ENABLE KEYS 另用非唯一键表，只比较定义与状态。",
"只保留既有可见列权限前提。按相同对象的可见索引字段比较，列不可见时不能推出索引缺失。不变更授权或切换用户。"),
'15.8-EXPLAIN': (
'区分表结构、估计计划、实际执行和结果。仅对只读示例设计 ANALYZE。',PLAN,
"EXPLAIN t 核 id、a 两列，id 为非空主键。EXPLAIN t a 和 EXPLAIN t 'a%' 只见 a。EXPLAIN t missing 为空。与 EXPLAIN SELECT * FROM t WHERE a=10 的计划列区分。",
"分别看 EXPLAIN DELETE FROM t WHERE id=1、EXPLAIN UPDATE t SET a=11 WHERE id=1、EXPLAIN INSERT INTO t VALUES(4,40)、EXPLAIN REPLACE INTO t VALUES(1,11)。只看计划，普通表内容仍为原三行。EXPLAIN TABLE t 是查询计划，见 tools #55、58–61。",
"对 SELECT * FROM t WHERE a=10 分别加 EXPLAIN FORMAT=TRADITIONAL、EXPLAIN FORMAT=JSON、EXPLAIN FORMAT=TREE，核传统 type/key 列、JSON 的 query_block、树状算子。EXPLAIN FORMAT=NOSUCH SELECT * FROM t 核 1791。见 tools #46–50。",
"EXPLAIN ANALYZE FORMAT=TREE SELECT * FROM t WHERE a=10 涉及真实执行，核顶层一行和运行指标。改 FORMAT=JSON 核 1235。EXPLAIN ANALYZE TABLE t 核三行，参照 tools #52–57 的格式边界，原表行数另计。",
"FOR CONNECTION 只保留目标连接与可见权限前提。tools #51 是无效连接 1094 的观察，不能推断所有连接。不探查其他会话。",
"设本会话 sql_notes=1。EXPLAIN SELECT * FROM t WHERE id=1 后紧接 SHOW WARNINGS，参照 tools #43 核 Note 1003 与重写内容。另 EXPLAIN SELECT * FROM t WHERE nosuch=1 核 1054。诊断不替代 SELECT 行集。",
"SELECT @@explain_format 核 1193，SHOW VARIABLES LIKE 'explain_format' 核空，见 tools #65–66。8.0.22 逐句指定 FORMAT，不套入后续版本的默认格式变量。"),
}
