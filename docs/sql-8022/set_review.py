"""D03cR1 offline reading edition. SQL is documentation, never executed."""
import hashlib
import json
import os
from pathlib import Path

MAP_HASH = '67ff24db1bf6006558f7317f4a5a24c67d77782dbd816e0981fd4f59530a7c3c'
RULE = '每例在独立库按本主题初态重置，InnoDB 装载后提交。响应后同连接紧接 SHOW WARNINGS，再检查值与残留。结束回滚未完成事务，恢复设置，清理本例新对象并关闭专用连接。'
CASES = {
'DUAL': (
'DUAL 用于无实体表的表达式。注意过滤、空输入聚合与别名可见性。区分语法占位和限定库名的对象。',
'已选库 d，库内无名为 DUAL 的实体表。另备空表 t(id INT PRIMARY KEY,v INT)。',
"SELECT 1+1,UPPER('x'),NULL FROM DUAL 和去掉 FROM DUAL 各得一行 (2,'X',NULL)。",
'SELECT * FROM DUAL 核 1096，SELECT DUAL 核 1064，SELECT 1 FROM d.DUAL 核 1146。SELECT 1 FROM DUAL 得 1。',
'SELECT COUNT(*) FROM DUAL 得 1。加 WHERE FALSE 得一行 0。再加 HAVING COUNT(*)=1 得空集。对照同条件的非聚合 SELECT 1 FROM DUAL WHERE FALSE 也是空集。',
'SELECT 1 FROM DUAL,t 与 SELECT 1 FROM DUAL JOIN t ON t.id=1 各核 1064。SELECT 1 FROM t 语法合法，空表无行。',
'SELECT 1 FROM DUAL UNION SELECT 2 ORDER BY 1 得 1、2。START TRANSACTION 后 INSERT INTO t(id,v) SELECT 1,1 FROM DUAL，SHOW WARNINGS 后 SELECT * FROM t 得 (1,1)。ROLLBACK 后 SELECT COUNT(*) FROM t 得 0。',
"SELECT 1 AS a,2+3 AS b,UPPER('x') AS c FROM DUAL 得列 a,b,c 和 (1,5,'X')。对照无 FROM 的列名与行。",
'SELECT 1 AS a FROM DUAL WHERE 1=1 得 1，改为 WHERE NULL 或 WHERE 1=0 得空集。改 WHERE a=1 核 1054。SELECT 1 FROM DUAL AS d 核 1064。SELECT d.x FROM (SELECT 1 AS x FROM DUAL) AS d 得 1。'),
'PARENTHESIZED-QUERY-EXPRESSIONS': (
'目标为 8.0.22。区分括号内外的 ORDER BY、LIMIT 与 INTO。后续版本的嵌套规则不前移。',
't1(a INT) 插 (1),(2),(3)，t2(b INT) 插 (2),(4)。',
'(SELECT 1) 得一行 1。(SELECT 1 AS result UNION SELECT 2) 得两行 1、2，列名 result。空括号 () 核 1064。',
'(SELECT 1 AS result UNION SELECT 2) ORDER BY result LIMIT 1 OFFSET 1 得 2。改 DESC 得 1。无最终排序时只要求一行且取值属于 1、2。',
'(SELECT a FROM t1 ORDER BY a LIMIT 2) UNION (SELECT b FROM t2 ORDER BY b LIMIT 1) 得 1、2。改 UNION ALL 得 1、2、2。去掉两个 LIMIT 后分别为 1、2、3、4 和 1、2、2、3、4。局部次序不决定输出顺序。',
"(SELECT 'a' UNION SELECT 'b' LIMIT 2) LIMIT 3 核 1235，对应 pqe-basics #20。另组 (SELECT 1 UNION SELECT 2 ORDER BY 1) ORDER BY 1 的 1235 仅为 #21 观察。去内层排序保留外层则得 1、2。",
'(SELECT 1 INTO @x) INTO @y 核 3953。另组 (SELECT 1 AS n UNION SELECT 2) ORDER BY n LIMIT 1 INTO @x，SHOW WARNINGS 后 SELECT @x 核 1。INTERSECT、EXCEPT 的 1064 分开记录。',
'SELECT * FROM ((SELECT 1 AS a) UNION (SELECT 2)) AS d ORDER BY a 得 1、2。SELECT a FROM t1 WHERE a IN ((SELECT 1) UNION (SELECT 2)) ORDER BY a 同样得 1、2。'),
'SELECT-INTO': (
'变量个数和行数分开判断。结果末尾 INTO 自 8.0.20 起可用。文件分支只保留限制和历史引用。',
"t(id INT PRIMARY KEY,v INT) 插 (1,10),(2,20),(3,30),(4,10)。另建 u(id INT PRIMARY KEY,v INT,s VARCHAR(4)) 插 (1,10,'a'),(2,20,'b')。新连接重置用户变量。",
'SELECT v INTO @x FROM t WHERE id=1，SHOW WARNINGS 后 SELECT @x 得 10。改为 SELECT v FROM t WHERE id=2 INTO @y，SHOW WARNINGS 后 SELECT @y 得 20。另一新连接的 @x 仍为 NULL。',
'SET @n=-99 后 SELECT v INTO @n FROM t WHERE id=999，SHOW WARNINGS 查 1329，SELECT @n 仍为 -99。r2-select-into #6 只绑成功码，1329 是历史观察，#7 绑回读。SELECT v INTO @m FROM t WHERE v=10 命中两行，核 1172，不依赖错误后的变量值。SELECT id,v INTO @one FROM t WHERE id=1 核 1222。',
"TABLE u ORDER BY id LIMIT 1 INTO @i,@v,@s，SHOW WARNINGS 后 SELECT @i,@v,@s 核 (1,10,'a')。去掉 LIMIT 1 核 1172。select-into-nested #7 的 3954 仅证明子查询内 SELECT INTO 受限。",
'SELECT 1 UNION SELECT 2 INTO @u 核 1172。仅把第二项改为 1 后去重剩一行，SHOW WARNINGS 后 SELECT @u 得 1。',
'仅静态核对。OUTFILE 允许多行及字段、行格式，DUMPFILE 限单行且无分隔转义。需要 FILE 权限，检查 secure_file_priv 为 NULL、限定目录和空串三种前提。已有文件不能覆盖。历史 1086、1290、1172 分别按对应步骤读，不操作文件。',
'独立程序上下文用 DECLARE x INT 后 SELECT COUNT(*) INTO x FROM t，查局部 x 为 4。另定义 OUT o INT 参数，程序体 SELECT COUNT(*) INTO o FROM t，CALL p2(@po) 后 SHOW WARNINGS，再 SELECT @po 得 4。局部 x 在调用结束后不可直接访问，@x 属会话变量。'),
'SET-OPERATIONS': (
'8.0.22 支持 UNION 系列，INTERSECT、EXCEPT 属后续版本，MINUS 不作合法操作符。列名看首块，类型综合各块。',
"t1(x INT) 插 (1),(1),(2)，t2(a VARCHAR(5)) 插 ('1'),('3')。另备同类型空表 e(x INT)。",
"SELECT x FROM t1 UNION SELECT a FROM t2 ORDER BY 1 得 '1','2','3'。改 ALL 得五行，'1' 三次。SELECT NULL UNION SELECT NULL 得一个 NULL，ALL 得两个。",
"SELECT x AS k FROM t1 UNION SELECT a FROM t2 的列名为 k，交换分支得 a。SELECT LENGTH(c) FROM (SELECT 'a' AS c UNION SELECT REPEAT('b',20)) d ORDER BY 1 得 1、20。SELECT 1,2 UNION SELECT 3 核 1222。",
"SELECT x AS k FROM t1 UNION SELECT a FROM t2 ORDER BY k DESC LIMIT 2 得 '3','2'。改用序号 1 同结果，ORDER BY a 核 1054，ORDER BY t1.x 核 1250，未设别名时 ORDER BY MAX(x) 核 3028。",
"SELECT x FROM t1 UNION SELECT a FROM t2 ORDER BY 1 LIMIT 1 INTO @su，SHOW WARNINGS 后 SELECT @su 核 '1'。无序只核成员。去掉 LIMIT 核 1172，#48 的变量值仅观察。SELECT 1 UNION SELECT HIGH_PRIORITY 2 核 1234。单独比较锁子句，不从行集推断持锁。",
'TABLE t1 INTERSECT TABLE t2 核 1064，分别改为 EXCEPT、MINUS 同样核 1064。#29 是多行标量子查询 1242，单独对照 SELECT (SELECT 1 UNION SELECT 2)。',
'SELECT 1 UNION ALL SELECT 1 UNION SELECT 1 只得一个 1。SELECT 1 UNION SELECT 1 UNION ALL SELECT 1 得两个 1。后置 DISTINCT 去掉左侧已有重复。',
'SELECT 1 UNION DISTINCT SELECT 1 只得 1。改为 UNION ALL 得两个 1。SELECT 1,2 UNION SELECT 3 核 1222，不能由列数错误推断类型不兼容。',
'SELECT x FROM e UNION ALL SELECT x FROM t1 得 1、1、2，仅改 UNION 得 1、2。两边都是 e 得空集。#9 的 1222 区别于 #10、11 的 1064。'),
'TABLE': (
'自 8.0.19 起。列数与行数分别判定。B4 与 B5 仍为观察。行集和成功码不证明锁效果。',
'tone(n INT) 插 (42)，tmulti(n INT) 插 (1),(2)，tpair(x INT,y INT) 插 (4,-2),(5,9),(4,-2)，u(a INT,b INT) 插 (1,2),(3,4)。',
'TABLE tpair 返回两列三行，(4,-2) 两次，(5,9) 一次。TABLE tpair ORDER BY x LIMIT 2 得两个 (4,-2)。TABLE tmulti ORDER BY n LIMIT 1 OFFSET 1 得 2。',
'SELECT (TABLE tone) 得 42。SELECT (TABLE tmulti) 核 1242。SELECT (TABLE tpair) 核 1241。SELECT n FROM tmulti WHERE n IN (TABLE tmulti) ORDER BY n 保留 1、2，改为 IN (TABLE tpair) 核 1241。',
'TABLE tpair UNION TABLE u 得 (4,-2),(5,9),(1,2),(3,4) 各一次。换 UNION ALL 则 (4,-2) 两次。TABLE tmulti UNION TABLE tpair 核 1222。',
'无竞争下 START TRANSACTION 后 TABLE tpair FOR UPDATE 得 B1 的三行，随后回滚。原 table-statement #12 同绑 expect_errno=0 和含重复的三行，仍属 observed，未绑定争用效果。',
'仅文档。历史 #56–57 为 c2 开事务并锁表内行，#58 为 c1 的 3572，#59 为 c2 回滚。新例用已提交 InnoDB lk(id INT PRIMARY KEY,v INT) 和独立对照表 ctrl 同含 (1,10),(2,20)。双方 RR，保存并设置 innodb_lock_wait_timeout=1，客户端上限 5 秒。基线 c1 开事务读 id=1 得 (1,10) 后回滚。c2 START TRANSACTION 后 TABLE lk FOR UPDATE。c1 另开事务，SELECT * FROM lk WHERE id=1 FOR UPDATE NOWAIT 核 3572，回滚。各组独立重置，去 NOWAIT 核 1205，改读 ctrl 中 id=1 得 (1,10)，ctrl 中 id=99 无行。每组 c1 先回滚，c2 再回滚，c1 新事务重读 lk 的 id=1 得 (1,10)，回滚并恢复双方设置。',
'SELECT * FROM (TABLE tmulti ORDER BY n LIMIT 1) AS d 得一列 1。TABLE tmulti GROUP BY n 与 TABLE tmulti WHERE n=1 各核 1064。对照外层 SELECT * FROM (TABLE tmulti) AS d WHERE n=1 得 1。'),
'VALUES': (
'区分直接 VALUES 的历史顺序和外层 SELECT 排序。原探针按列表比较，包含顺序。直接多行来源与 IN 的异常见 IN-SUBQUERY B4，仅作历史引用。',
'常量查询无需建表。写入例用 t(id INT PRIMARY KEY,v INT)，已提交 (1,10)。',
"VALUES ROW(1+1,UPPER('a')),ROW(NULL,'') 得两行 (2,'A'),(NULL,'')。检查列名 column_0、column_1。",
'SELECT * FROM (VALUES ROW(1,9),ROW(2,8),ROW(3,7)) AS v(a,b) ORDER BY b 得 (3,7),(2,8),(1,9)。直接 VALUES 按 column_1 排序另记原序，见 B8。',
'VALUES ROW(1),ROW(2),ROW(3) LIMIT 2 只核两行和成员，LIMIT 0 为空集。外层 SELECT * FROM (VALUES ROW(3),ROW(1),ROW(2)) v(x) ORDER BY x LIMIT 1 OFFSET 1 核 2。',
'VALUES ROW() 核 3942，VALUES ROW(1,2),ROW(3) 核 1136，VALUES ROW(DEFAULT) 核 3943，SELECT x FROM (VALUES ROW(1)) AS v 核 1054。',
'START TRANSACTION 后 INSERT INTO t VALUES ROW(10,20),ROW(30,40)，SHOW WARNINGS 后 SELECT * FROM t ORDER BY id 得 (1,10),(10,20),(30,40)。再 UPDATE t SET v=v+1 WHERE id=10，SHOW WARNINGS 后同查仅 (10,21) 改变。ROLLBACK 后同查保留 (1,10)。',
'VALUES ROW(1,2),ROW(3,4) 得两列两行。SELECT column_0 FROM (VALUES ROW(1,2),ROW(3,4)) v ORDER BY column_0 得 1、3。',
"VALUES ROW(1),ROW(2),ROW(1) UNION VALUES ROW(1) 得 1、2。改 ALL 后 1 三次，2 一次。VALUES ROW(1) LIMIT '1' 核 1064。",
'VALUES ROW(2),ROW(1),ROW(3) ORDER BY column_0 的升序语义候选为 1、2、3，DESC 为 3、2、1。values-order #3、4 的历史绑定却都是 2、1、3。#5 使用两行 2、1 和升序 LIMIT 1，候选为 1，绑定为 2。外层 SELECT 排序的 #6、8 绑定 1、2、3，#7 绑定 (3,7),(2,8),(1,9)。原行为只限这些步骤。'),
}
NOTES = {'15.2-'+name: spec[0] for name,spec in CASES.items()}


def render(root, folder, files):
    base = root / folder
    target = root / 'docs/sql-8022/core/d03cr1'
    data = (root/'reviews/breadth-8022/core-loop/D03c/step-map.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest() != MAP_HASH:
        raise ValueError('D03c 步骤表已变化，请复核')
    histories = {r['branch_id']:r for r in map(json.loads, data.splitlines())}
    def read(path):
        return list(map(json.loads, path.read_text().splitlines()))
    entries = read(base/'index.jsonl')
    rows = read(base/'branches.jsonl')
    branches = {r['branch_id']:r for r in rows}
    catalog = {r['id']:r for r in read(root/'breadth-8022/data/catalog.jsonl') if r['id'] in NOTES}
    assert set(catalog)==set(NOTES)=={e['id'] for e in entries}
    assert len(rows)==41 and histories.keys()==branches.keys()
    def save(rel, lines):
        path = target / rel
        assert str(Path(folder)/rel) in files and path.resolve().is_relative_to(target)
        path.parent.mkdir(parents=True,exist_ok=True)
        body='\n'.join(lines)+'\n'
        if not path.exists() or path.read_text()!=body:
            path.write_text(body,encoding='utf8')
    def compact(obj):
        return json.dumps(obj,ensure_ascii=False)
    home=['# MySQL 8.0.22 查询表达式、变量与集合运算','',
          '6 个主题，41 个分支。11 个有行集判据，4 个有错误且无行集，26 个为观察。新增预期未跑库。','',
          '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/D03cR1/assessment.md)','']
    for item in entries:
        sid=item['id']
        item['status']='document_checked'
        topic=sid.removeprefix('15.2-')
        note,seed,*cases=CASES[topic]
        card=catalog[sid]
        assert len(cases)==len(card['branches'])
        assert set(item['nodes'])==set(card['manual_nodes']),sid
        path=item['path']
        home.append(f"- [{item['name']}]({path})　{note}")
        item['gaps']=[note,'新对照未运行，诊断、元数据与计划须独立确认。']
        refs=' · '.join(f"[{item['sections'][n]} {n}](https://dev.mysql.com/doc/refman/8.0/en/{n}.html)" for n in item['nodes'])
        parts=[f"# {item['name']} · MySQL 8.0.22",'',
               f"[本批](../README.md) · [语法与选项](../../../dml/{sid}.md) · [分支](../branches.jsonl) · [来源](../../../../../breadth-8022/data/catalog.jsonl)",'',
               f"稳定 ID `{sid}`　风险 {item['risk']}　文档复核，新增用例未运行。",'',
               '```text',card['form'],'```','',note,'',refs,'','## 独立初态','',seed,'',RULE,'',
               '历史绑定按原列表比较，独立预期另列。无全局排序按多重集比较。只按各 run 在对应步骤前的初态读历史，禁止把下方记录串成脚本。rows 为 null 表示无行集记录，[] 才是空行集。','']
        for i,case in enumerate(cases,1):
            key=f'{sid}#B{i}'
            row=branches[key]
            hist=histories[key]
            assert row['citation']==hist['citation']
            bound=[s for s in hist['steps'] if s['bound']]
            refs_in_source=[(s['run'],s['seq']) for s in row['criteria_steps']]
            assert [(s['run'],s['seq']) for s in bound]==refs_in_source

            for step in hist['steps']:
                if 'outfile' in step['run'].lower() or any(token in compact(step) for token in ('/tmp/','/private/','OUTFILE','DUMPFILE')):
                    assert not step['bound']
                    step.pop('sql')
                    step.pop('rows')
                    step['reference_only']=True
            row.update(history=hist['steps'],initial_state=seed,next_check=case+('' if key=='15.2-SELECT-INTO#B5' else ' '+RULE),gap='独立对照未执行。'+note)
            row['scope']='仅观察，无绑定判据。' if not bound else '只限以下原步骤。'+' '.join(
                f"{s['run']}#{s['seq']} {compact(s['criterion'])}" for s in bound)
            if row['citation']=='observed' and bound:
                row['scope']='仅成功码与行集，维持 observed。'+row['scope']
            parts.extend([f"### B{i} · {row['citation']}",'','**独立对照**　'+case,'','**历史范围**　'+row['scope'],''])
            for step in sorted(hist['steps'],key=lambda s:not s['bound']):
                r=step['run']
                ref=os.path.relpath(root/'sprint8022'/r,(target/path).parent)
                label=f"{Path(r).name} 第 {step['seq']} 步"
                if step.get('reference_only'):
                    parts.append(f"- [{label}]({ref}) · 仅引用文件边界 · errno={step['errno']}")
                    continue
                if step['bound']:
                    result='绑定 '+compact(step['criterion'])
                else:
                    result='观察 '+compact({k:step[k] for k in ['errno','rows']})
                sql=step['sql']
                parts.append(f"- [{label}]({ref}) · {step['conn']} · `` {sql} `` → `` {result} ``")
            parts.append('')
        save(path,parts)
    save('README.md',home)
    save('branches.jsonl',map(compact,rows))
    save('index.jsonl',map(compact,entries))
    return target.relative_to(root).as_posix()
