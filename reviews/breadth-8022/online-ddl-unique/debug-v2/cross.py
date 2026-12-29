"""Manual multi-gate and key-interaction cases. Each row starts from a new schema."""
from itertools import product
from suite import ONLINE

BASE = "CREATE TABLE t(id INT PRIMARY KEY,k INT,j JSON,g INT AS (ABS(k)) VIRTUAL%s) ENGINE=InnoDB; INSERT INTO t(id,k,j) VALUES(1,7,'[10,20]'),(2,8,'[14,24]')"
U = {'V':'UNIQUE KEY ug(g)', 'M':'UNIQUE KEY um((CAST(j AS UNSIGNED ARRAY)))'}
PRED = {'V':('ug','g=7'), 'M':('um','10 MEMBER OF(j)')}
CHECK = 'SHOW CREATE TABLE t; SHOW INDEX FROM t; SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id'
FAIL = '两行仍重合时不得发布。保留全部已提交行，失败后查旧约束，清重再试一次。'
TEMP = '按终态契约应发布。若回放提前拒绝，保留错误与旧表，按产品承诺判定。'


def compare(name,expr):
    sql=[]
    for index in ('PRIMARY',name):
        q=f'SELECT id FROM t FORCE INDEX({index}) WHERE {expr} ORDER BY id'
        sql.extend(['EXPLAIN '+q,q])
    return '; '+'; '.join(sql)


def cases():
    rows=[]
    def add(family,title,setup,ddl,window,steps,expect,check,source,priority="P0"):
        rows.append(dict(id=f'J{len(rows)+1:03}',family=family,title=title,setup=setup,ddl=ddl,
                         window=window,steps=steps,expect=expect,check_sql=CHECK+check,
                         source=source,priority=priority,lane='J'))
    for old,new in [('M','V'),('V','M')]:
        setup=BASE%(', '+U[old])
        ddl='ALTER TABLE t ADD '+U[new]+ONLINE
        oldonly,newonly=((-9,'[30,10]'),(-7,'[30,40]')) if old=='M' else ((-7,'[30,40]'),(-9,'[30,10]'))
        def ins(pair):return "INSERT INTO t(id,k,j) VALUES(3,%d,'%s');"%pair
        fix="UPDATE t SET "+("k=-9" if new=='V' else "j='[30,40]'")+" WHERE id=3;"
        for title,ops,expect in [
            ('仅撞旧键',ins(oldonly),'旧键拒绝 1062，只有 1、2，D 成功。'),
            ('双撞',ins((-7,'[30,10]')),'旧键拒绝，保留 1、2，D 成功。错误归属须取键名。'),
            ('仅撞新键',ins(newonly),'若 3 提交，1、2、3 都在。'+FAIL+' 修正 SQL 为 '+fix),
            ('新冲突后修正',ins(newonly)+fix,'3 为 (-9,[30,40])，1、2 原样。'+TEMP),
            ('提交后移交',ins(newonly)+' DELETE FROM t WHERE id=1;','只剩 2、3，新键原值只归 3。'+TEMP),
            ('先旧拒绝再新增暂重',ins(oldonly)+' 留 1062 后 '+ins(newonly)+fix,'仅第一条拒绝，1、2 原样，3 为 (-9,[30,40])。'+TEMP),
            ('撤销新冲突','START TRANSACTION; '+ins(newonly)+' ROLLBACK;','只有 1、2。'+TEMP)]:
            add('新旧交叉',old+' 已有 → 新建 '+new+' × '+title,setup,ddl,'REPLAY',
                'O 确认可写。W1 自动提交，显式事务除外。'+ops+' O 放行 D。',expect,
                compare(*PRED[old])+compare(*PRED[new]),'C02/C05/C06 交叉')
    for kind,tail in product(('VIRTUAL','STORED'),('COMMIT','ROLLBACK','ROLLBACK TO p; COMMIT','ROLLBACK TO q; COMMIT')):
        setup=(BASE%'').replace('VIRTUAL',kind)
        expected={'COMMIT':'NULL、7','ROLLBACK':'7、8','ROLLBACK TO p; COMMIT':'7、8','ROLLBACK TO q; COMMIT':'NULL、8'}[tail]
        add('计算值释放',kind+' × 计算值转 NULL × '+tail,setup,'ALTER TABLE t ADD '+U['V']+ONLINE,'BUILD',
            'W1 START TRANSACTION; SAVEPOINT p; UPDATE t SET k=NULL WHERE id=1; SAVEPOINT q; '
            'UPDATE t SET k=-7 WHERE id=2; '+tail+'; O 放行 D。',
            '主键 1、2 的 g 依次为 '+expected+'，JSON 不变，D 应成功。核 NULL、7、8 三个桶。表内 g 应与 ABS(k) 一致。',
            '; SELECT id,k,g,ABS(k) FROM t ORDER BY id'+''.join(compare('ug',q) for q in ('g=7','g=8','g IS NULL')),'C05 · 8.0.26-F146')
    for a,b in [('10','NULL'),('NULL','10'),('NULL','NULL'),('10','20')]:
        for end in ('ROLLBACK','COMMIT'):
            q=f'a <=> {a} AND b <=> {b}'
            add('删除回滚','复合唯一键 ('+a+','+b+') × 删除后 '+end,
                f'CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT) ENGINE=InnoDB; INSERT INTO t VALUES(1,{a},{b})',
                'ALTER TABLE t ADD UNIQUE KEY u(a,b)'+ONLINE,'SPLIT',
                'W1 START TRANSACTION; DELETE FROM t WHERE id=1; O 放到 D 已处理该删除、发布前仍可写的第二点。'
                f'W2 自动提交 INSERT INTO t VALUES(3,{a},{b}); W1 {end}; O 放行。无删除应用证据或写阻塞均记未命中。',
                ('仅 3，发布成功。' if end=='COMMIT' else '应有 1、3。'+('含 NULL 应合法，发布成功。' if 'NULL' in (a,b) else FAIL)),
                compare('u',q),'C04 · #116502 变体')
    for key in ('V','M'):
        idx,pred=PRED[key]
        ddl='ALTER TABLE t ADD '+U[key]+ONLINE
        ins="INSERT INTO t(id,k,j) VALUES(3,-7,'[30,10]');"
        fix="UPDATE t SET k=-9,j='[30]' WHERE id=3;"
        for label,first,second,exp in [
            ('存量保留',True,'','保留 1、2、3。'+FAIL+' 修正用 '+fix),
            ('存量扫描前修正',True,fix,'3 为 (-9,[30])。记录快照是否已建立，区分扫描拒绝和增量拒绝。'+TEMP),
            ('存量修正再撤销',True,'START TRANSACTION; '+fix+' ROLLBACK;','3 仍为 (-7,[30,10])。'+FAIL),
            ('另一会话在重检前修正',False,fix,'1、2 原样，3 为 (-9,[30])。'+TEMP),
            ('重检前删旧主',False,'DELETE FROM t WHERE id=1;','只剩 2、3。目标值移交给 3。'+TEMP),
            ('修正后再撞另一行',False,"UPDATE t SET k=-8,j='[14]' WHERE id=3;",'3 与 2 的 g=8 或成员 14 相同。'+FAIL)]:
            add('存量与重检',key+' × '+label,(BASE%'')+('; '+ins if first else ''),ddl,
                ('START' if second else 'OFFLINE') if first else 'SPLIT',
                ('D 单独执行。' if not second else 'D 在读快照前暂停。W1 '+second+' O 放行。') if first else
                '第一可写点 W1 '+ins+' O 放行到确认 D 记下该冲突、且仍可写的重检前。W2 '+second+' O 再放行。核同一任务和键级顺序。',
                exp,compare(idx,pred)+compare(idx,'g=8' if key=='V' else '14 MEMBER OF(j)'),'U12/U14/U40')
        for step in ('clean','persistent','transient','same_name'):
            duplicate=step=='persistent'
            first='ALTER TABLE t ADD INDEX ix(k)'+ONLINE
            second='ALTER TABLE t ADD UNIQUE KEY ix(g)'+ONLINE if step=='same_name' else ddl
            add('第二条 DDL',key+' × 第一条 ALTER 未完再发建键 × '+step,BASE%'',first,'BUILD',
                'D1 停在 BUILD。'+(('W1 '+ins+(fix if not duplicate else '')) if step in ('transient','persistent') else '')+
                ' D2 另一连接异步发 '+second+'；O 记录两条语句的连接号、起止、MDL 等待与拿锁顺序，不等待 D2 完成就放行 D1。'
                '若串行，按 D2 启动时的存量基线判定。若能并发，另核发布顺序与两份任务日志。',
                'D1 应仅建普通 ix。'+('D2 与 ix 重名，不能覆盖，只有 1、2。' if step=='same_name' else
                '1、2、3 均在。'+FAIL if duplicate else 'D2 如支持应成功。'+('3 为 (-9,[30])。' if step=='transient' else '只有 1、2。')),
                '' if step=='same_name' else compare(idx,pred),'U17/U18 · 两条独立 DDL','P1')
    for old,target in [('V','M'),('M','V')]:
        ddl='ALTER TABLE t ADD '+U[old]+', ADD '+U[target]+ONLINE
        for choose in ('V','M','both'):
            fix={'V':'k=-9','M':"j='[30]'",'both':"k=-9,j='[30]'"}[choose]
            add('两键次序',old+' 在前、'+target+' 在后 × 仅修正 '+choose,BASE%'',ddl,'REPLAY',
                "确认当前构建索引名。W1 INSERT INTO t(id,k,j) VALUES(3,-7,'[30,10]'); UPDATE t SET "+fix+" WHERE id=3; O 放行。",
                '1、2、3 均在，两个新键原子发布或都不存在。'+(TEMP if choose=='both' else ('元素 10 仍重复。' if choose=='V' else 'g=7 仍重复。')+FAIL),
                compare(*PRED['M'])+compare(*PRED['V']),'U19 · Z286–292 反序')
    for k in ('k','g'):
        ddl='ALTER TABLE t ADD UNIQUE KEY ux('+k+')'+ONLINE
        for name,aux,sql in [
            ('触发器改写', 'CREATE TRIGGER bi BEFORE INSERT ON t FOR EACH ROW SET NEW.k=7', "INSERT INTO t(id,k,j) VALUES(3,77,'[30]')"),
            ('可更新视图','CREATE VIEW w AS SELECT id,k,j FROM t',"INSERT INTO w VALUES(3,7,'[30]')"),
            ('存储过程',"CREATE PROCEDURE put3() INSERT INTO t(id,k,j) VALUES(3,7,'[30]')","CALL put3()"),
            ('INSERT SET','',"INSERT INTO t SET id=3,k=7,j='[30]'"),
            ('多表更新',"CREATE TABLE src(id INT PRIMARY KEY,k INT); INSERT INTO src VALUES(2,7)",'UPDATE t JOIN src USING(id) SET t.k=src.k')]:
            last='2' if name=='多表更新' else '3'
            for keep in (False,True):
                add('间接写入',name+' × '+k+(' 持续' if keep else ' 修正'),(BASE%'')+('; '+aux if aux else ''),ddl,'BUILD',
                    'W1 自动提交 '+sql+'; 核实际写入 k=7。'+('' if keep else ' W2 UPDATE t SET k=9 WHERE id='+last+';')+' O 放行。',
                    '1、2'+('、3' if last=='3' else '')+' 保留，id='+last+' 的 k='+('7。'+FAIL if keep else '9。'+TEMP),
                    compare('ux',k+'=7')+compare('ux',k+'=9'),'U36 · 间接键值路径','P1')
    return rows
