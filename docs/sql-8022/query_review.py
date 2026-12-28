"""Reviewed MySQL 8.0.22 query examples. All SQL is inert documentation."""
import hashlib
import json
import os
from pathlib import Path
import re

MAP_HASH = 'c611d21a775b6a397b14a3b5e37af21d869052d300975bcbd6199ae8d8c76aad'
# Each list is ordered by the original B number. Seeds apply only to new checks.
CASES = {
'JOIN': [
"独立表 t1(i1,j1) 两行 (1,1),(2,2)，t2(i2,j2) 两行 (1,1),(3,3)。SELECT COUNT(*) FROM t1 CROSS JOIN t2 得 4。加 ON t1.i1=t2.i2 后计数 1。#17 只绑等值内连接原投影。",
"l(id,k) 插 (1,1),(2,1),(3,2),(4,NULL)，r(id,k,w) 插 (1,1,100),(2,1,200),(3,NULL,300)。SELECT l.id,r.id FROM l LEFT JOIN r ON l.k=r.k 得 (1,1),(1,2),(2,1),(2,2),(3,NULL),(4,NULL)。INNER 只保留前四对。末尾加 WHERE r.w>100 只剩 (1,2),(2,2)。改为 ON l.k=r.k AND r.w>100 还保留 (3,NULL),(4,NULL)。单独将等号改为 <=> 后 (4,NULL) 变 (4,3)。",
"n1(i,j) 为 (1,1),(NULL,2)，n2(k,j) 为 (1,1),(2,NULL)。SELECT * FROM n1 LEFT JOIN n2 USING(j) 按 j,i,k 返回三列，未匹配行 (2,NULL,NULL)。ON n1.j=n2.j 为四列，未匹配行 (NULL,2,NULL,NULL)。另核 RIGHT 保留 n2 无匹配行。",
"按 B1 的 t1、t2，SELECT i1,i2 FROM t1 STRAIGHT_JOIN t2 ON t1.i1=t2.i2 得一对 (1,1)。另核 EXPLAIN，行集不证明访问顺序。",
"按 B1 增 t3(i3,j3)=(1,1),(4,4)。SELECT i1,i3 FROM (t1,t2) JOIN t3 ON t1.i1=t3.i3 得两对 (1,1)。去括号的 #23 报 1054，核 ON 可见范围。#22、26 分别核前向和嵌套引用。",
"p(id,v) 按 id 分区，p0<10、p1<20，写 (1,10),(15,150)。SELECT id FROM p PARTITION(p0) 得 1，去分区得 1、15，改 p9 核 1735。#36–38 指定索引前先建 idx_i2，行集不证明所用索引。#41 无派生表别名核 1248。",
"按 B1 核 #29 无 ON 的 JOIN 为四行。#30 FULL OUTER、#31 NATURAL 加 ON、#33 ON 同时 USING 都为 1064。#32 未知列 1054，#34 重名 1066。#35 SELECT * FROM t1 CROSS JOIN t2 ON t1.i1=t2.i2 ORDER BY t1.i1 成功得 (1,1,1,1)。",
"a、b 各有 id=1,2。SELECT id FROM a JOIN b ON a.id=b.id 核 1052。投影改 a.id 得 1、2。",
"a、b 的 id 都是 1、2 时反连接空集。独立重置 b 只含 1，SELECT a.id FROM a LEFT JOIN b ON a.id=b.id WHERE b.id IS NULL 得 2。对照 NOT EXISTS，另向允许 NULL 的子表加入 NULL 后核 NOT IN。"],
'SELECT': [
"t(id,v,s) 插 (1,10,'a'),(2,20,'b'),(3,10,'c')。#5–11 区分同名投影 (1,2)、未限定星号 1064 与限定星号四列。按列序读取重复列名，不能用字典覆盖。",
"按 B1。SELECT ALL v FROM t ORDER BY v 得 10,10,20。DISTINCT 与 DISTINCTROW 均得 10,20。ALL 和 DISTINCT 同写才是本条 1221 对照。",
"SELECT 1 UNION SELECT 2 得 1、2，首项单用 HIGH_PRIORITY 另验。第二项写 HIGH_PRIORITY 的原句才绑定 1234。",
"按 B1。SELECT v,COUNT(*) AS c FROM t WHERE v>0 GROUP BY v HAVING COUNT(*)>1 ORDER BY v LIMIT 1 得 (10,2)。把 HAVING 移至 GROUP BY 前核 1064。WHERE 使用同层投影别名核 1054。文本次序不限定实际执行计划。",
"单独空库核 CREATE TABLE ic(a INT, b INT INVISIBLE) 的 1064。建表失败即查对象不存在，后续 1146 不证明隐藏列。改普通列后 SELECT * FROM ic 应显示 a,b 两列。",
"SELECT 1+2 AS x,NULL AS y 无 FROM，核列名 x,y 和唯一行 (3,NULL)。另查空表 FROM 对照为空，分别记录元数据类型。",
"按 B1。SELECT SQL_BIG_RESULT v,COUNT(*) FROM t GROUP BY v ORDER BY v 及去提示均预期 (10,2),(20,1)。SELECT SQL_SMALL_RESULT DISTINCT v FROM t ORDER BY v 得两行，去 DISTINCT 得三行。不据此判定计划。"],
'SELECT-WHERE': [
"t(id,v,s) 插 (1,10,'a'),(2,NULL,'b'),(3,5,''),(4,20,'A'),(5,10,'b'),(6,20,'b')。s 用 utf8mb4 且大小写不敏感。v=10 选 1、5。以下独立对照复用这六行。",
"SELECT id FROM t WHERE v=NULL 无行。v IS NULL 和 v<=>NULL 均选 2。另投影 v=NULL 逐行均为 UNKNOWN。",
"SELECT id FROM t WHERE v=10 OR v=20 AND s='a' ORDER BY id 得 1,4,5。将前两项 OR 括起来后只留 1。真值按 T,F,U 排行和列，AND 三行为 TFU、FFF、UFU，OR 为 TTT、TFU、UTU，NOT 为 F,T,U。WHERE 只保留 T。",
"按 B1 的六行。s=0 选全部，s='' 只选 3，v/0>1 空，s COLLATE utf8mb4_bin='a' 只选 1。警告另取，记录 sql_mode。",
"SELECT id FROM t WHERE COUNT(*)>0 核 1111。另验 WHERE ROW_NUMBER() OVER (ORDER BY id)=1 报 3593，SELECT v AS alias_v FROM t WHERE alias_v>1 报 1054。改 WHERE v>1 得五行。",
"v=(SELECT MAX(v) FROM t) 选 4、6。v NOT IN (10,NULL) 无行，去 NULL 后选 3、4、6，v 为 NULL 的行仍不选。",
"以 COUNT(*) 分别核 WHERE 1、0、'0'、'abc'、NULL、s AND v，期望 6,0,0,0,0,0。#36 返回五个 id，区别于一行计数。",
"大小写不敏感时 SELECT id FROM t WHERE s LIKE 'a%' ORDER BY id 得 1、4。改 s COLLATE utf8mb4_bin LIKE 'a%' 仅 1。"],
'SELECT-GROUP-BY': [
"t(k,v) 插 (1,10),(1,20),(2,5),(NULL,7)。SELECT k,SUM(v),COUNT(*) FROM t GROUP BY k ORDER BY k 得 (NULL,7,1),(1,30,2),(2,5,1)。无 ORDER BY 只比多重集。",
"按 B1。SELECT k,SUM(v),COUNT(*),GROUPING(k) AS g FROM t GROUP BY k WITH ROLLUP ORDER BY g,k 得前三组 g=0，汇总 (NULL,42,4,1)。真实 NULL 组为 (NULL,7,1,0)。",
"按 B1。SELECT k,COUNT(*) FROM t WHERE k IS NULL GROUP BY k WITH ROLLUP 得两次 (NULL,1)。投影加 DISTINCT 得一次，再加 GROUPING(k) 将两行分开。",
"另设 t(id INT PRIMARY KEY,v INT)，插 (1,10),(2,10),(3,20)。SELECT v,COUNT(*) FROM t GROUP BY v ASC 核 1064。改 GROUP BY v ORDER BY v ASC 得 (10,2),(20,1)。",
"按 B4。SELECT v,COUNT(*) FROM t GROUP BY v HAVING id>1 核 1054，id 列确实存在。改 HAVING COUNT(*)>1 得 (10,2)。",
"按 B4。保存并开启 ONLY_FULL_GROUP_BY，SELECT id,v,COUNT(*) FROM t GROUP BY v 核 1055。关闭后 v=10 组的 id 可为 1 或 2。改 SELECT MAX(id),v,COUNT(*) FROM t GROUP BY v ORDER BY v 得 (2,10,2),(3,20,1)。恢复模式。",
"按 B4。SELECT v AS vv,COUNT(*) FROM t GROUP BY vv HAVING vv>10 ORDER BY vv 得 (20,1)，改 GROUP BY 1 等价。GROUPING SETS 和 CUBE 的两种原句分别观察 1064。"],
'SELECT-ORDER-BY-LIMIT': [
"t(id,v,s) 插 (1,10,'b'),(2,NULL,'a'),(3,20,'c'),(4,10,'a'),(5,0,NULL),(6,30,'B')。#7 的 k 是 v+1。SELECT id FROM t ORDER BY v,id 得 2,5,1,4,3,6。#11–13 三个 1054 分别核。",
"按 B1。SELECT id FROM t ORDER BY v 时 1、4 次序不固定。改 ORDER BY v ASC,id DESC 得 2,5,4,1,3,6。另核二进制排序，字符列用 utf8mb4。",
"按 B1，InnoDB 固定同一读取快照。SELECT id FROM t ORDER BY v,id LIMIT 3 得 2,5,1。LIMIT 3,3 与 LIMIT 3 OFFSET 3 均得 4,3,6。同值跨页无交叠。另按 id 每页两行，偏移 0、2、4 分别得 1,2 和 3,4 和 5,6。偏移 6 或 LIMIT 0 空。",
"LIMIT (SELECT 2) 原句 1064。按 B1 独立执行 PREPARE s FROM 'SELECT id FROM t ORDER BY id LIMIT ?'，SET @n=2，EXECUTE s USING @n 得 1、2。DEALLOCATE PREPARE s。直发问号另核，不推断协议绑定。",
"按 B1。SELECT id FROM (SELECT id FROM t ORDER BY id DESC LIMIT 2) AS d ORDER BY id 得 5,6。(SELECT id FROM t ORDER BY id LIMIT 2) UNION ALL (SELECT id FROM t ORDER BY id DESC LIMIT 2) ORDER BY id 得 1,2,5,6。另对 ROLLUP 用 GROUPING 区分两类 NULL 再排序分页。",
"独立 t(id,s) 插 (1,'aaaa3'),(2,'aaaa2'),(3,'aaaa1')。记录原 @@session.max_sort_length，SET SESSION max_sort_length=4 后立即读警告及有效值。SELECT id,s FROM t ORDER BY s 比较修改前后，完整排序键预期 3,2,1；仅比较前缀时不指定同值次序。恢复原值。",
"按 B1 核 SELECT id FROM t ORDER BY id LIMIT 18446744073709551615 为六行，加一核 1064。-1、1.5、字符串 '1'、裸 ? 各单独核原观察，区别于 B4 预处理。"],
'SELECT-WINDOW': [
"t(id,k,v) 插 (1,1,10),(2,1,20),(3,2,5)。SELECT id,SUM(v) OVER () AS a,SUM(v) OVER (ORDER BY k) AS b FROM t ORDER BY id 得 (1,35,30),(2,35,30),(3,35,35)。默认帧有排序时含同值组。",
"原句 SELECT id, SUM(val) OVER nosuch FROM n 仅核 3579。按 B1 另验 SELECT id,k,SUM(v) OVER w AS s FROM t WINDOW w AS (PARTITION BY k ORDER BY k,id ROWS UNBOUNDED PRECEDING) ORDER BY id 与 SELECT id,k,SUM(v) OVER (PARTITION BY k ORDER BY k,id ROWS UNBOUNDED PRECEDING) AS s FROM t ORDER BY id。按 id 均得 s=10,30,5。去 PARTITION 得 10,30,35。",
"按 B1。SELECT id,SUM(v) OVER (ORDER BY k RANGE UNBOUNDED PRECEDING) FROM t ORDER BY id 得 30,30,35。只改 ROWS 时按 id 可能为 10,30,35 或 30,20,35。两者都改为 k,id 唯一键则均为 10,30,35。另设 t2(id,k,v) 插 (1,1,10),(2,1,20),(3,2,5),(4,2,NULL),(5,NULL,7)。SELECT id,SUM(v) OVER (PARTITION BY k ORDER BY id) FROM t2 ORDER BY id 得 10,30,5,5,7。外层降序只反转输出，WHERE 1=0 空集。",
"按 B1。SELECT id,NTH_VALUE(v,2) FROM FIRST OVER (ORDER BY id) FROM t ORDER BY id 得 NULL,20,20。仅改 FROM LAST 核 1235。写进 OVER 的错误位置核 1064。window-basics #20–25 逐句历史为 1235,1235,1235,1064,1235,3593。",
"按 B1。SELECT id FROM (SELECT id,ROW_NUMBER() OVER (ORDER BY id) AS rn FROM t) AS d WHERE rn=1 得 1。将窗口直接置于 WHERE、HAVING、GROUP BY 分别核历史 3593。",
"按 B1。SELECT id,LAG(v) OVER w,LEAD(v) OVER w,NTILE(2) OVER w FROM t WINDOW w AS (ORDER BY id) ORDER BY id 得 (1,NULL,20,1),(2,10,5,1),(3,20,NULL,2)。另对照原六行输入中的 NULL 与越界默认值。",
"按 B1。SELECT id,NTILE(0) OVER (ORDER BY id) FROM t 核 1210，改 2 得 1,1,2。subquery-window-derived #26–36 中分别核未定义 3579、重名 3591、两个 WINDOW 子句 1064、反向帧 3586、LAG 负字面量 1064、数值键配日期间隔 3589。",
"n(id,val) 为 (1,10),(2,20),(3,20),(4,NULL)。SELECT DISTINCT val,SUM(val) OVER () AS total FROM n ORDER BY val 得 (NULL,50),(10,50),(20,50)。改为 SELECT val,SUM(val) OVER () FROM (SELECT DISTINCT val FROM n) AS d ORDER BY val 总和为 30。窗口内 DISTINCT 为另一语法。"],
'SELECT-LOCKING-READ': [
"InnoDB t(i INT PRIMARY KEY,v INT) 插 (1,10),(2,20),(3,30)，u(j INT PRIMARY KEY,w INT) 插 (1,100),(2,200)，提交。START TRANSACTION 后 SELECT * FROM t WHERE i=2 FOR UPDATE 得 (2,20)，回滚。分别改 FOR SHARE 和 LOCK IN SHARE MODE 同行，不据此推断排他性。",
"按 B1。持锁端 SELECT t.i,u.w FROM t JOIN u ON t.i=u.j FOR UPDATE OF t 得 (1,100),(2,200)。竞争端分别对 u.j=1、t.i=1 作 FOR UPDATE NOWAIT，前者读 (1,100)，后者核 3572。每组重置。",
"按 B1。SELECT * FROM t ORDER BY i LIMIT 1 FOR UPDATE SKIP LOCKED 无竞争得 (1,10)。交换 LIMIT 与锁子句顺序核 1064。NOWAIT 与 SKIP LOCKED 并列、旧式共享锁再加 NOWAIT 分别核 1064。",
"按 B1。持锁端 SELECT * FROM t WHERE i=(SELECT j FROM u WHERE j=1) FOR UPDATE 得 (1,10)。竞争端 SELECT * FROM u WHERE j=1 FOR UPDATE NOWAIT 得 (1,100)。重置后仅在内层也加 FOR UPDATE，竞争端核 3572。",
"按 B1，单独空库核 CREATE TABLE nt AS SELECT * FROM t FOR UPDATE 的历史 1746，复核对象是否残留。另组 SELECT 1 FOR UPDATE UNION SELECT 1 FOR UPDATE 核 1064。两支分别加括号的原 t/u 查询得 1、2、3。",
"lk(id INT PRIMARY KEY) 插 1。SELECT * FROM lk AS a FOR UPDATE OF a 得 1。只改 OF lk 核 3568，相同对象指定两次锁核 3569。旧语法 LOCK IN SHARE MODE NOWAIT 核 1064。",
"InnoDB lk(id INT PRIMARY KEY,v INT) 插 (1,10),(2,20),(3,30) 已提交。c2 START TRANSACTION 后 SELECT * FROM lk WHERE id=1 FOR UPDATE。c3 每组另开事务，SELECT * FROM lk WHERE id=1 FOR UPDATE 等待核 1205，末尾加 NOWAIT 核 3572，改 SKIP LOCKED 空集。去 WHERE 全表 SKIP LOCKED 得 (2,20),(3,30)；未锁 id=2 NOWAIT 得 (2,20)。各组独立重置。c3 超时后显式 ROLLBACK，c2 COMMIT 或 ROLLBACK 后 c3 新事务重试应得 (1,10)，再回滚。",
"按 B1 无竞争，#5 普通读，#6 开事务，#7 SELECT i,v FROM t WHERE i=2 FOR UPDATE 得 (2,20)，#8 范围 i>=2 得 (2,20),(3,30)，#9 提交，#10 原三行。",
"另设 B1 的 t，第二行改为 (2,NULL)。无竞争事务内 SELECT i,v FROM t WHERE v IS NULL FOR SHARE 及 i=2 的旧式共享锁均读该行，i=99 空。#9–11 核三行、两行、单行，#12 旧式共享锁加 SKIP LOCKED 报 1064，#13–14 提交后复读。"],
}

RULE = '独立库按本主题分支初态重置，未注明时沿用本主题 B1。响应后同连接立即 SHOW WARNINGS，再核行、列与残留。错误与成功空集分开，结束清理并恢复变量。'
LOCK = '固定 InnoDB 和 RR，保存并设置双方 innodb_lock_wait_timeout=1，客户端限时 5 秒。双端各自显式开事务，竞争端先回滚，持锁端释放后新事务重试。无权限时仅标注锁观测前提。'
NOTES = {
    '15.2-'+name: '按原 run 和 seq 读取判据。独立对照未实测。'+msg for name,msg in zip(CASES,[
        '注意多重匹配、NULL 补行、列宽与 ON 可见范围。',
        '区分列名与值，修饰符不证明执行计划。',
        '区分三值逻辑、过滤结果与排序规则。',
        '区分真实 NULL 和汇总 NULL，固定分组模式。',
        '分页须有唯一键与稳定快照。预处理与直发分开。',
        'B2 只绑定未声明窗口。区分窗口顺序与输出顺序。',
        'B7 仅观察，B8、B9 无竞争行集不证明争用。'])
}


def render(root, folder, files):
    """Build separate pages from the reviewed metadata, checked history and new cases."""
    source = root / folder
    dest = root / 'docs/sql-8022/core/d03ar1'
    review = root / 'reviews/breadth-8022/core-loop/D03a'
    data = (review/'step-map.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest() != MAP_HASH:
        raise ValueError('步骤表变化，请重新审查 D03a')
    steps = {v['branch_id']:v for v in map(json.loads,data.splitlines())}
    entries = list(map(json.loads,(source/'index.jsonl').read_text().splitlines()))
    rows = list(map(json.loads,(source/'branches.jsonl').read_text().splitlines()))
    by_id = {v['branch_id']:v for v in rows}
    assert len(rows)==55 and by_id.keys()==steps.keys()
    def save(path, body):
        assert str(Path(folder)/path) in files
        target = dest/path
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists() or target.read_text()!=body:
            target.write_text(body,encoding='utf8')
    def line(value):
        return json.dumps(value,ensure_ascii=False)+'\n'
    home=['# MySQL 8.0.22 查询用例','',
          '7 个主题、55 个分支。19 个分支含行集，9 个仅绑定错误，27 个为观察。新增对照未运行。','',
          '[主题索引](index.jsonl) · [分支](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/D03aR1/assessment.md)','']
    for item in entries:
        sid=item['id']
        topic=sid.removeprefix('15.2-')
        path=item['path']
        home.append(f"- [{item['name']}]({path})　{NOTES[sid]}")
        raw=(source/path).read_text()
        head=raw.split('## 原 run 初态')[0]
        head=head.replace('INNER JOIN ON 1=1','INNER JOIN ON t1.i1=t2.i2').replace('#26 STRAIGHT_JOIN/{OJ} 行','#26 仅 STRAIGHT_JOIN 的两列')
        head=head.replace('#29 CROSS 无 ON 合法','#29 JOIN 无 ON 合法').replace('#35 CROSS 带 ON 1064','#35 CROSS JOIN 带 ON 成功，返回 (1,1,1,1)')
        head=re.sub(r'\]\(([^)]+)\)',lambda m: m[0] if m[1].startswith(('https:', 'http:', '#')) else ']('+os.path.relpath((source/path).parent/m[1],(dest/path).parent)+')',head)
        head=head.replace('../../../../../breadth-work/d03ar1/', '../')
        parts=[head.rstrip(),'', '## 对照与证据','', RULE, '',
               '每个 run 分开阅读。链接中的 seq 定位原始操作，初态取该步之前同一运行的建表、装载和会话设置。独立预期只用于新用例。无外层排序时比较多重集，保留重复次数。历史 JSON 中 null 表示 SQL NULL。','']
        if topic=='SELECT-LOCKING-READ':
            parts.extend([LOCK,''])
        for number,case in enumerate(CASES[topic],1):
            key=f'{sid}#B{number}'
            row, history=by_id[key],steps[key]
            assert row['citation']==history['citation']
            raw_block=raw.split(f'### B{number}　',1)[1].split('\n### ',1)[0]
            form=raw_block.split('**形式**：',1)[1].split('\n')[0]
            # Never conflate separate run schedules or session state.
            bound=[s for s in history['steps'] if s['bound']]
            assert [(s['run'],s['seq']) for s in bound]==[(s['run'],s['seq']) for s in row['criteria_steps']]
            row['next_check']=case+(' '+LOCK if topic=='SELECT-LOCKING-READ' else '')+' '+RULE
            row['gap']='独立对照未执行。'+NOTES[sid].rsplit('。',2)[-2]+'。'
            if not bound:
                row['scope']='仅历史观察，无绑定判据。详见 history。'
            row['history']=history['steps']
            parts.extend([f"### B{number} · {row['citation']}",'',form,'','**独立对照**　'+case,''])
            if not bound:
                parts.extend(['仅有历史观察。',''])
            for step in sorted(history['steps'],key=lambda s:not s['bound']):
                r=step['run']
                ref=os.path.relpath(root/'sprint8022'/r,(dest/path).parent)
                label=f"{Path(r).name} 第 {step['seq']} 步"
                if step['bound']:
                    result='绑定 '+line(step['criterion']).strip()
                    assert step['sql'] in row['scope']
                else:
                    result='观察 '+line({'rows':step['rows']} if step['rows'] is not None else {'errno':step['errno']}).strip()
                parts.append(f"- [{label}]({ref}) · {step['conn']} · `{step['sql']}` → `{result}`")
            parts.append('')
        parts.extend(['## 待核事项','']+['- '+g for g in item['gaps']])
        save(path,'\n'.join(parts)+'\n')
    save('README.md','\n'.join(home)+'\n')
    save('branches.jsonl',''.join(map(line,rows)))
    save('index.jsonl',''.join(map(line,entries)))
    return dest.relative_to(root).as_posix()

