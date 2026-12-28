"""Reviewed MySQL 8.0.22 event DDL. Static examples only."""
DIGEST='0775b19c365a52452e341ae9c03e1d390b40580458401f5adf99032769bf37c4'
C,A,D=('15.1-'+op+'-EVENT' for op in ('CREATE','ALTER','DROP'))
NOTES={
    C:'区分一次与周期、完成保留与启用状态。定义已保存不能证明主体已运行。历史定义者字段已省略。',
    A:'分别读回时间表、名称、主体和状态。缺失对象的错误不能判定间隔表达式对已有对象的行为。',
    D:'区分普通缺失、IF EXISTS 诊断及同名表。调度器运行中的删除竞争仅列缺口。'}
HOME=['# MySQL 8.0.22 事件 DDL','',
      '3 主题，21 分支。5 个有行为判据，15 个只有观察，1 个候选。历史 165 条关联中有 39 项绑定。新例未执行。','',
      '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E04R1/assessment.md)','']
CROSS=['## 联查','',
       '- 生命周期按 CREATE B2、ALTER B2、DROP B5 比较周期、单次和删除后的元数据。各组重新建对象。',
       '- CREATE B4 的调度表达式与[存储函数](../e01r1/README.md)联查。区分存储函数、带表子查询和内置函数。',
       '- CREATE B5、ALTER B6 只检查保存的主体。DROP B6 另查同名表的行值。任何一项都不能推断后台执行结果。']
RULE="""假设隔离环境已有两个专用空库 e04db、d2，默认库 e04db。各分支和标明独立的组从空库开始。只在现有 EVENT 及所需建表、例程、读取和清理权限齐备时考虑。只读 `SELECT @@global.event_scheduler,@@session.time_zone,CURRENT_TIMESTAMP;`，调度器须已为 OFF。记录会话时区和版本，未来事件须在到期前读完，条件不符即停组。每次 DDL 后先记录结果和 `SHOW WARNINGS;`，再读如下元数据。失败核无新增对象或原快照未变。比较主体时保留原文并另核语义，定义者不入报告。

`SELECT EVENT_SCHEMA,EVENT_NAME,EVENT_TYPE,STATUS,TIME_ZONE,EXECUTE_AT,INTERVAL_VALUE,INTERVAL_FIELD,STARTS,ENDS,ON_COMPLETION,EVENT_COMMENT,EVENT_DEFINITION,LAST_EXECUTED FROM information_schema.EVENTS WHERE EVENT_SCHEMA IN ('e04db','d2') ORDER BY EVENT_SCHEMA,EVENT_NAME;`

文中 I_S 指 information_schema。表计数用 `SELECT COUNT(*) FROM log_t;`，仅限已建该表的组。每组结束按最终库名和名称只清理本组建成的事件，再清理本组函数和表，恢复各会话时区，复查元数据为空、调度器仍为 OFF。保留两个库，不启用调度器。"""
GAPS={D+'#B3':'仅候选。调度器运行时的竞争没有独立证据，不提供操作步骤。'}
HISTORY={
    C+'#B4':' 过去时间计数与重名错误属于不同对象。B/create-event #37 历史函数返回 NOW()，#38 为存储函数调用，#39 子查询读取 log_t。新例以常量函数独立对照。1588、1544 仅作观察。',
    C+'#B5':' R2/readback/event #7 两行第二列已脱敏。#8 日志为空，#9 事件计数 2。不能推断触发时缺表的结果。',
    C+'#B6':' B2/generated-check-event #34、36 的时间均为 2027-01-01 08:00:00，时区 +08:00。新例为双时区对照。',
    C+'#B7':' 注释两次成功及读回 64、65 仅为观察。名称长度单列于 B4。',
    C+'#B8':' B2/routines-events #40 的 1543 限于 CREATE。',
    A+'#B3':' C/alter-event-chars #27 同名改名观察到 1551，不能套给两对象冲突。',
    A+'#B4':' 1539 仅绑定两个缺对象场景。缺子句 1064 另列观察。',
    A+'#B7':' C2/ddl-object-gaps #29 历史为 ON，#30–38 为观察。独立设计假设 OFF，不推导是否实际执行。',
    D+'#B2':' C/drop-event-routines #10–11 的 Note 1305 仅为观察。',
    D+'#B6':' R4/ddl/drop-event #20 使用 IF EXISTS q。普通删除 q 仅是新增对照。'}
BASE='`CREATE EVENT e_min ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR DO SELECT 1;`'
FIX={
    C+'#B3':"""`CREATE EVENT e_np ON SCHEDULE EVERY 1 HOUR ON COMPLETION NOT PRESERVE DO SELECT 1;` 与 `CREATE EVENT e_pres ON SCHEDULE EVERY 1 HOUR ON COMPLETION PRESERVE DO SELECT 1;` 均应 ENABLED，核 ON_COMPLETION 分别为 NOT PRESERVE、PRESERVE。另组只建 `CREATE EVENT e_pres ON SCHEDULE EVERY 1 HOUR ON COMPLETION PRESERVE DISABLE DO SELECT 1;`，核 DISABLED。再独立建 `CREATE EVENT e_pres ON SCHEDULE EVERY 1 HOUR ON COMPLETION PRESERVE DISABLE COMMENT 'c' DO SELECT 1;`，核注释 c 且状态仍 DISABLED。""",
    A+'#B3':"""四组重置。① `CREATE EVENT e1 ON SCHEDULE EVERY 1 HOUR DO SELECT 1; ALTER EVENT e1 RENAME TO e2;` 应只余 e2。② `CREATE EVENT e2 ON SCHEDULE EVERY 1 HOUR DO SELECT 1; ALTER EVENT e2 RENAME TO e2;` 预期 1551。③ `CREATE EVENT e2 ON SCHEDULE EVERY 1 HOUR DO SELECT 1; ALTER EVENT e04db.e2 RENAME TO d2.e2;` 应仅 d2 有 e2。④ `CREATE EVENT e1 ON SCHEDULE EVERY 1 HOUR DO SELECT 1; CREATE EVENT e2 ON SCHEDULE EVERY 1 HOUR DISABLE DO SELECT 2; ALTER EVENT e1 RENAME TO e2;` 新对照预期冲突，记录实际错误码。每组改名前后核两个库，成功只变名称或库，失败两份快照相同，逐项对比状态、周期与主体。""",
    A+'#B7':"""同一组依次变更，每一步读回。`CREATE TABLE log_t(n INT); CREATE EVENT ev ON SCHEDULE EVERY 1 DAY DO SELECT 1;` 初态 ENABLED。`ALTER EVENT ev ON SCHEDULE EVERY 2 HOUR STARTS CURRENT_TIMESTAMP + INTERVAL 1 HOUR ENDS CURRENT_TIMESTAMP + INTERVAL 1 DAY DISABLE;` 核 2 HOUR、起止有序且 DISABLED。`ALTER EVENT ev ON COMPLETION PRESERVE ENABLE COMMENT 'c1' DO SELECT 2;` 核 PRESERVE、ENABLED、c1 和 SELECT 2。`ALTER EVENT ev ON COMPLETION NOT PRESERVE DISABLE;` 核 NOT PRESERVE、DISABLED。`ALTER EVENT ev RENAME TO d2.ev2;` 核旧名消失，新名状态与主体保持。`ALTER EVENT d2.ev2 DO SELECT 9;` 核主体变为 SELECT 9，状态仍 DISABLED，日志计数 0。另组 `ALTER EVENT d2.nosuch DISABLE;` 预期 1539。逆序时间另组 `CREATE EVENT d2.ev3 ON SCHEDULE EVERY 1 DAY DO SELECT 1; ALTER EVENT d2.ev3 ON SCHEDULE EVERY 2 HOUR STARTS CURRENT_TIMESTAMP + INTERVAL 2 DAY ENDS CURRENT_TIMESTAMP + INTERVAL 1 DAY;` 仅候选，记录诊断并比较变更前后时间表，不预设错误码。""",
    D+'#B3':None}
def cases(sid,branches,count):
    out=[]
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        v=FIX.get(key,branches[key]['next_check'])
        if key==C+'#B2':
            v=v.replace('INTERVAL_VALUE/FIELD、STARTS/ENDS 非空','e_every 为 1 DAY，核默认 STARTS 非空、ENDS 为 NULL。e_se 为 12 HOUR，STARTS 与 ENDS 均非空且有序')
        if key==C+'#B4':
            v=v.replace('建 log_t 与 e_min；','').replace('先建未来 e_min 并查得 1 行',BASE+' 并查得 1 行').replace('**IF NOT EXISTS 组**：','**IF NOT EXISTS 组** 另建 '+BASE+'，保存原定义后执行 ')
            v=v.replace('先 `CREATE FUNCTION f_now() RETURNS DATETIME DETERMINISTIC RETURN NOW();`', "先 `CREATE TABLE log_t(n INT); INSERT INTO log_t VALUES (1);`。假设常量时间尚未到期，建 `CREATE FUNCTION f_now() RETURNS DATETIME DETERMINISTIC NO SQL RETURN '2030-01-01 00:00:00';`")
        if key==C+'#B6':
            v='只适用于 UTC 2028-06-01 12:00:00 之前。'+v
        if key==C+'#B7':
            v=v.replace('组1：','同组先建 ').replace('组2：','再建 ').replace('分别查','一起查').replace('两组独立重置；','')
        if key==C+'#B8':
            v=v.replace('不套用 ALTER 的 1543','不推导 ALTER 结果')
        if key in (A+'#B4',D+'#B4'):
            v=v.replace('d2 中 `CREATE EVENT e2 ','`CREATE EVENT d2.e2 ')
        if key==D+'#B6':
            v=v.split('组4：')[0]+"""组4 依次建删，每次确认一行再归零。`CREATE EVENT q ON SCHEDULE EVERY 1 HOUR DO SELECT 1; DROP EVENT IF EXISTS q;` 再作普通删除对照 `CREATE EVENT q ON SCHEDULE EVERY 1 HOUR DO SELECT 1; DROP EVENT q;`。限定名 `CREATE EVENT e04db.qe ON SCHEDULE EVERY 1 HOUR DO SELECT 1; DROP EVENT e04db.qe;`。最后核表 t 仍有且仅有 7。"""
        if v:
            v=v.replace('清理事件/表/库对象','按公共规则清理').replace('清理表/事件/库','按公共规则清理').replace('；','。').replace('**：','** ')
        out.append(v)
    return NOTES[sid],'独立对照不继承历史对象。',*out

