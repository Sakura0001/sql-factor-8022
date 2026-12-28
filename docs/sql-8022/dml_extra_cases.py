"""Reviewed E02R1 text. Only read the fixed, hash-checked JSON fields as data."""
import re

DIGEST='fc5ac3f3dc085913410677d6ebb8251351fd742d7c85624cee82572165aad850'
DO='15.2-DO'
H='15.2-HANDLER'
D='15.2-INSERT-DELAYED'
NOTES={
    DO:"DO 不返回结果集。变量副作用、诊断和行数分组读取。自动获取警告可能影响后续语句，不能混判。",
    H:"句柄限当前会话。测试游标移动要先定位，关闭、DDL 后失效、到达末尾以及 LIMIT 0 需分别判定。无索引读取的顺序只限本组种子。",
    D:"8.0.22 将 DELAYED 作为兼容写法处理。分开记录最终响应、3005 警告和同步读回，不能据此推断异步执行。"
}
RULE=("每个分支和对照组均从独立空库 d 和新会话开始，已选 d，autocommit=1。记录版本、sql_mode、引擎和连接名。"
      "仅使用已有权限，缺前提时记录缺口。禁用客户端自动查询。失败后先取诊断。结束回滚未提交事务，关闭存活句柄，"
      "仅逆序移除本组新建的依赖对象和表，断开专用连接。所有例子均未执行。")
SEED={
    DO:"`CREATE TABLE t(id INT PRIMARY KEY,v INT) ENGINE=InnoDB; INSERT INTO t VALUES(1,10),(2,20);` 同一 SQL 模式做对照，记录是否包含 ERROR_FOR_DIVISION_BY_ZERO。复合定义整条发送。",
    H:"A、B 都选 d。A 先建 `CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT,KEY idx_ab(a,b)) ENGINE=InnoDB; INSERT INTO t VALUES(1,10,100),(2,20,200),(3,20,300),(4,30,400);`。仅 B8 使用第二连接 B。B10 只读历史。",
    D:"`CREATE TABLE mi(id INT PRIMARY KEY,v INT) ENGINE=MyISAM; CREATE TABLE mi2 LIKE mi; CREATE TABLE base(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;` 各表初始为空。每种写法都单独重置。目标写入后立即 `SHOW WARNINGS;`，随后按目标表执行 `SELECT id,v FROM mi ORDER BY id;` 或相应表的同列查询。MyISAM 不靠回滚清理。"
}
HOME=['# MySQL 8.0.22 DO、HANDLER 与 INSERT DELAYED','',
      '3 主题，29 分支。8 个分支有行集判据，10 个只绑错误，10 个只绑成功，1 个仅观察。新设计未跑库。','',
      '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E02R1/assessment.md)','']
CROSS=['## 跨主题对照','',
       '- [CALL](../e01r1/README.md) 与 [诊断](../m2r1/README.md)　DO B5 在过程内部立即取行数，再通过 OUT 回读。DO B3 的日期警告另组查看，不能插在行数检查之前。',
       '- [事务](../m1r1/README.md)　HANDLER B8 由 B 写入，A 读主键末行。比较 B 回滚与提交，A 关闭句柄并结束旧快照后再读。调用只含普通 DML 的过程与删除过程引发的提交应分开。',
       '- [INSERT 与 REPLACE](../d02ar1/README.md)　INSERT DELAYED B7 从 (1,10) 开始，带或不带 DELAYED 的冲突更新均预期得到 (1,11)，替换写入则为 (1,99)。']
FIX={
    DO+'#B3':"分别执行 `DO CAST('x' AS DATE); SHOW WARNINGS;` 和 `DO CAST('2020-01-01' AS DATE); SHOW WARNINGS;`。均预期成功且无行集，前者观察 1292，后者预期无该警告。另组 `SELECT CAST('x' AS DATE),CAST('2020-01-01' AS DATE);` 预期 NULL 与 2020-01-01。",
    DO+'#B7':"`CREATE FUNCTION fdo() RETURNS INT DETERMINISTIC BEGIN DO 1+1; RETURN 42; END; SELECT fdo();` 预期 42。另组 `CREATE TABLE dt(id INT,v INT); CREATE TABLE dt2 LIKE dt; CREATE TRIGGER dt_bd BEFORE INSERT ON dt FOR EACH ROW BEGIN DO 1+1; SET @trg_hit=NEW.id; END;`。`SET @trg_hit=-1; INSERT INTO dt VALUES(1,1); SELECT id,v,@trg_hit FROM dt;` 预期 (1,1,1)。无触发器对照 `SET @trg_hit=-1; INSERT INTO dt2 VALUES(1,1); SELECT id,v,@trg_hit FROM dt2;` 预期 (1,1,-1)。标记只说明执行路径到达赋值语句。",
    DO+'#B8':"独立连接 `SET @lk=CONCAT('e02_',CONNECTION_ID()); SELECT GET_LOCK(@lk,0);` 仅返回 1 时继续，否则停止该组。`SELECT IS_USED_LOCK(@lk)=CONNECTION_ID();` 得 1，再 `DO RELEASE_LOCK(@lk); SELECT IS_FREE_LOCK(@lk);` 预期无结果集、随后得 1。异常时仅本连接释放自身取得的本组锁并断开。另组在包含 ERROR_FOR_DIVISION_BY_ZERO 的模式下 `DO 1/0, CAST('x' AS UNSIGNED); SHOW WARNINGS;` 预期完成，单查 1365 和 1292。",
    H+'#B6':"`CREATE VIEW v AS SELECT id,a FROM t; CREATE TABLE m(a INT PRIMARY KEY) ENGINE=MEMORY; INSERT INTO m VALUES(1),(2);` 分别执行 `HANDLER v OPEN;` 预期 1347，`HANDLER m OPEN;` 预期 1031，后者仅按原引擎观察设计。",
    H+'#B7':"`HANDLER t OPEN; HANDLER t READ FIRST; ALTER TABLE t ADD COLUMN c INT; SELECT COUNT(*) FROM t;` 得 4。`HANDLER t READ NEXT;` 预期 1109。`HANDLER t OPEN; HANDLER t READ FIRST; HANDLER t CLOSE;` 预期首行 (1,10,100,NULL)。独立重置后 `HANDLER t OPEN; TRUNCATE TABLE t;`，再 `HANDLER t READ FIRST;` 预期 1109。重新 `HANDLER t OPEN; HANDLER t READ FIRST; HANDLER t CLOSE; SELECT COUNT(*) FROM t;` 预期空集和 0，原表没有列 c。",
    H+'#B8':"A 执行 `HANDLER t OPEN;`。B 执行 `START TRANSACTION; INSERT INTO t VALUES(5,50,500);`，保持未提交。A 执行 ``HANDLER t READ `PRIMARY` LAST;`` 预期 (4,30,400)。B 执行 `ROLLBACK;`，A 再读末行仍为 (4,30,400)。独立重置只将 B 的结束语句改为 `COMMIT;`。两组最后 A 都执行 ``HANDLER t CLOSE; COMMIT; HANDLER t OPEN; HANDLER t READ `PRIMARY` LAST; HANDLER t CLOSE;``，回滚组预期 (4,30,400)，提交组预期 (5,50,500)。",
    H+'#B9':"`CREATE TABLE hn(id INT PRIMARY KEY,v INT,ik INT,KEY k_ik(ik)) ENGINE=InnoDB; INSERT INTO hn VALUES(1,10,2),(2,20,5),(3,30,6),(4,40,7);` ``HANDLER hn OPEN AS h; HANDLER h READ k_ik <= (2); HANDLER h READ k_ik < (2); HANDLER h READ `PRIMARY` LAST; HANDLER h READ `PRIMARY` FIRST LIMIT 0; HANDLER h CLOSE;`` 依次预期 (1,10,2)、空集、(4,40,7)、空集。`HANDLER noalias CLOSE;` 预期 1109。",
    H+'#B10':None,
    H+'#B12':"`CREATE TABLE he(id INT PRIMARY KEY,v INT) ENGINE=InnoDB; INSERT INTO he VALUES(1,10),(2,20);` ``HANDLER he OPEN AS e; HANDLER e READ `PRIMARY` LAST; HANDLER e READ `PRIMARY` NEXT; HANDLER e CLOSE;`` 预期末行为 (2,20)，再读为空集。",
    D+'#B3':"确认 nosuch 不存在。分别执行 `INSERT DELAYED INTO nosuch VALUES(1,1);` 和 `INSERT INTO nosuch VALUES(1,1);`，最终错误均预期 1146。3005 单列为警告。另组 `INSERT DELAYED INTO mi VALUES(1,1);` 后核 (1,1)。",
    D+'#B4':"临时表组先 `CREATE TEMPORARY TABLE tmp(id INT PRIMARY KEY,v INT);`，记录实际引擎。分别重置执行 `INSERT DELAYED INTO tmp VALUES(1,1);` 与 `INSERT INTO tmp VALUES(1,1);`。同会话 `SELECT id,v FROM tmp;` 均得 (1,1)。替换组每次先 `INSERT INTO mi VALUES(1,10);`，再分别执行 `REPLACE DELAYED INTO mi VALUES(1,999);` 或 `REPLACE INTO mi VALUES(1,999);`，均预期仅 (1,999)。",
    D+'#B5':"`CREATE VIEW dv AS SELECT * FROM base;` 分组执行 `INSERT DELAYED INTO dv VALUES(1,10);` 或 `INSERT INTO dv VALUES(1,10);`，每次从空基表开始，`SELECT id,v FROM base;` 与 `SELECT id,v FROM dv;` 均预期 (1,10)。",
    D+'#B7':"每组先 `INSERT INTO base VALUES(1,10);`，只选一种写法。`INSERT DELAYED INTO base VALUES(1,99) ON DUPLICATE KEY UPDATE v=v+1;` 与 `INSERT INTO base VALUES(1,99) ON DUPLICATE KEY UPDATE v=v+1;` 都预期 (1,11)。`REPLACE INTO base VALUES(1,99);` 则为 (1,99)。各组取诊断后 `SELECT id,v FROM base;` 核只有一行。"
}
HISTORY={
    DO+'#B5':"E/do-basic #18–19 在日期转换后读到 -1。R1/E-dml/r1-do #5、19–20 的过程内行数经 OUT 读到 0。均仅观察，不归因于某个客户端动作。",
    DO+'#B7':"r1-do #22 只绑函数返回 42，#23–24 插入与行值仅观察。命中标记属新增设计。",
    DO+'#B8':"r1-do #25、27 为观察，#26 只绑成功。#28 的警告不在成功判据内。",
    H+'#B6':"handler-basic #53 绑定视图错误，#54 对 MEMORY 的 1031 为观察。",
    H+'#B7':"handler-basic #57 改列，#59 绑定读取错误。#62–63 截表后读取仅观察。",
    H+'#B8':"r1-handler #28、30 核未提交与回滚后末行，提交组是新设计。",
    H+'#B10':"仅引历史。r1-handler #40、49 只绑刷新加锁成功，#42、46 的 (1,10) 与 #50 的 1192 分属不同时间点，均只观察。无新增锁管理操作。",
    D+'#B7':"r1-insert-delayed #25 只绑成功，#26 观察到 (1,11)。"
}
def cases(sid,branches,count):
    result=[]
    for n in range(1,count+1):
        key=f'{sid}#B{n}'
        value=FIX.get(key,branches[key]['next_check'])
        if value and key not in FIX:
            value=re.sub(r'`(HANDLER [^`]+READ `PRIMARY` [^`]+)`',r'``\1``',value)
            value=value.replace('；','。').replace('：','，')
        result.append(value)
    return NOTES[sid],SEED[sid],*result

