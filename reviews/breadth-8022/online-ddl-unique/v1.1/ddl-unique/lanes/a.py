"""A 组。以合成数据区分旧约束、新键回放及生效后约束。"""


BASE = ("CREATE TABLE t (id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,"
        "s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,"
        "PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
SEED = "INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo')"
DUP = "INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')"
ROWS = 'SELECT id,a,b,v,s FROM t ORDER BY id'
KEYS = 'SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id'
INDEX = ("SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME "
         "FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() "
         "AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX")
GUARD = ('若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。'
         '另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。')
NET = ('若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。'
       '核终态索引定义和实际键归属。')


def spec(n, title, ddl, u, phase, steps, expect, checks=None, init=None, alter=''):
    return dict(id=f'A{n:02}', title=title, ddl=ddl, u=u, phase=phase,
                priority='P0' if n<=10 else 'P1', init=init or [], alter=alter,
                steps=steps, checks=[ROWS, INDEX] + ([KEYS] if checks is None else checks),
                expect=expect)


def b(*statements):
    return [('B',sql) for sql in statements]


def tx(*statements):
    return b('START TRANSACTION', *statements, 'COMMIT')


def cross(last, changed, swap=False):
    steps = tx(DUP) + [
        ('#', GUARD + '确认 B 已提交，C 在新事务开始前必须读到同键的 id=1、3。'),
        ('C', 'SELECT id FROM t WHERE b=100 ORDER BY id')]
    if changed:
        steps.append(('#','推进到首次提交已进入一批回放，下一批仍可接收变更的位置。'
                          '记录两个批次边界。不能区分批次时只记普通跨事务对照。'))
    steps += [('C','START TRANSACTION'),('C',last)]
    if swap:
        steps += [('C','DELETE FROM t WHERE id=3'),
                  ('C',"INSERT INTO t(id,a,b,v,s) VALUES(4,40,100,44,'foxtrot')")]
    return steps+[('C','COMMIT')]


def cases():
    out = [
        spec(1,'旧键、新键和多键分别命中不同记录','K01',['U05','U19'],'SCAN',
             [('#','B 使用自动提交逐条执行，记录各错误键名。首三条预期旧键冲突，逐条处理错误并继续。')]
             + b("INSERT INTO t(id,a,b,v,s) VALUES(4,10,400,44,'old')",
                 "INSERT INTO t(id,a,b,v,s) VALUES(5,10,500,22,'two-old')",
                 "INSERT INTO t(id,a,b,v,s) VALUES(6,10,200,66,'old-new')",
                 'START TRANSACTION', DUP, 'ROLLBACK')
             + [('#',GUARD)],
             '前两条分别撞 ua 和 ua/uv，第三条同时撞 id=1 的 ua 和 id=2 的新 b。'
             '三条均不得入表，不强定多冲突的报错顺序。末条只撞 b，若准入则回滚。'
             '最终旧键 a 和 v 归属不变，只有种子两行。'+NET,
             init=[BASE,SEED,'ALTER TABLE t ADD UNIQUE KEY uv(v)']),

        spec(2,'同一事务插入再删除新键重复行','K01',['U06'],'SCAN',
             [('#',GUARD)] + tx(DUP,'DELETE FROM t WHERE id=3'),
             '两次影响行数各 1，提交后只有种子两行，b=100 仍对应 id=1。'+NET),

        spec(3,'由独立建索引入口触发同一事务改键','K02',['U07','U26'],'SCAN',
             [('#',GUARD)] + tx(DUP,'UPDATE t SET b=300 WHERE id=3',
                               'UPDATE t SET b=100 WHERE id=3','UPDATE t SET b=300 WHERE id=3'),
             'id=3 只在 b=300 下出现一次，b=100 仍对应 1。检查中途往返未产生多余索引项。'+NET),

        spec(4,'冲突与无关更新同笔回滚','K18',['U08'],'SCAN',
             [('#',GUARD)] + b('START TRANSACTION',"UPDATE t SET s='undo' WHERE id=2",DUP,'ROLLBACK'),
             'id=2 的 s 仍为 bravo，id=3 不存在。换主键成功时 PRIMARY 仅含 b，ua 保留。'
             '回滚产生的键不得成为阻塞源。'+NET),

        spec(5,'保存点局部撤销后再写，保留旧主键唯一性','K20',['U09'],'SCAN',
             [('#',GUARD)] + tx("UPDATE t SET s='before' WHERE id=1",'SAVEPOINT sp',DUP,
                                'ROLLBACK TO SAVEPOINT sp',"UPDATE t SET s='after' WHERE id=2"),
             '最终 id=1、2 的 s 分别为 before、after，id=3 不存在。成功时 PRIMARY(b)、uid(id)、ua(a) 都在。'+NET),

        spec(6,'跨事务删除新行，保留原键所有者','K13',['U10'],'SCAN',
             cross('DELETE FROM t WHERE id=3',False),
             'B、C 都提交后原始两行完整，b=100 仅归 id=1。成功时 ib(b) 已成为唯一索引。'+NET),

        spec(7,'同键所有者连续移交，区分旧行与新行','K01',['U11','U16'],'SCAN',
             cross('DELETE FROM t WHERE id=1',False,True),
             'C 先删旧行，再删中间行并插入 id=4。最终只剩 id=2 和 id=4，b=100 仅指向 id=4 且 s=foxtrot。'
             '另从同初态复跑一轮，略去 C 对 id=3 的删除和 id=4 的插入，b=100 应仅指向 id=3。'+NET),

        spec(8,'增量跨批次纠正新键冲突','K01',['U12'],'APPLY',
             cross('UPDATE t SET b=300 WHERE id=3',True),
             '最终 b 与 id 分别为 (100,1)、(200,2)、(300,3)。核重复批次未重复落行或丢失更新。'+NET),

        spec(9,'持续重复到切换，同句加列并建唯一键','K21',['U13','U18'],'SCAN',
             tx(DUP)+[('#','若写入成功则保留重复，释放 A 并观察至产品规定的等待上限。'
                           '不得在 A 仍等待时删除冲突来替代持续冲突验证。若写入阻塞，按限时停止并记录先后次序。')],
             '未启用显式去重。若重复已提交，b=100 必须保留 id=1、3，不能发布有效 ub。'
             '若按约定 DDL 失败，z 与 ub 均不存在。若约定等待人工修复，单列等待状态，由主会话按时限收尾。'
             '若写入被拒，按拦截路径核种子行，DDL 成功后 z 默认 0 且 ub 生效，持续重复路径未命中。',
             [KEYS,'SHOW CREATE TABLE t','SELECT * FROM t ORDER BY id']),

        spec(10,'两条新唯一键发布后再碰撞、改键、复用','K12',['U19','U20'],'POST',
             [('#','先确认 A 成功、ub 和 uv 都已发布。B 在同一事务中逐条处理首条 INSERT 及第一次 UPDATE 的重复键错误。')]
             + tx("INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,22,'reject')",
                  "INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'ok')",
                  'UPDATE t SET b=100 WHERE id=3','UPDATE t SET b=400 WHERE id=3',
                  'DELETE FROM t WHERE id=3',"INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,33,'reuse')"),
             '第一次 INSERT 同时命中 id=1 的 ub、id=2 的 uv，首次 UPDATE 命中 ub。'
             '两条应拒绝且事务其余语句继续。两条种子不变，id=4 唯一拥有 (400,33)，不得再读到 id=3。',
             [KEYS,'SELECT id,b FROM t FORCE INDEX(ub) WHERE b IN (100,200,300,400) ORDER BY id',
              'SELECT id,v FROM t FORCE INDEX(uv) WHERE v IN (11,22,33) ORDER BY id'])
    ]
    for n, cols in [(11,'b,v'),(12,'v,b')]:
        out.append(spec(n,'租户键、跨租户同值及部分空键 '+cols,'K03',['U28','U29'],'SCAN',
                        [('#','将 b 视为租户，v 视为业务键。'+GUARD)] +
                        tx("INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,11,'same')",
                           "INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,11,'other'),(5,50,100,NULL,'n1'),(6,60,100,NULL,'n2')",
                           'DELETE FROM t WHERE id=3'),
                        '仅 id=3 与 id=1 的完整键重复。MySQL 空值语义下 id=4、5、6 都保留。'
                        '两种列序的终态行相同，元数据的索引列顺序应与指定顺序一致。'+NET,
                        ['SELECT b,v,COUNT(*) FROM t GROUP BY b,v ORDER BY b,v'],
                        alter='ALTER TABLE t ADD UNIQUE KEY ubv('+cols+')'))
    out.extend([
        spec(13,'空串、零和 NULL 分别在唯一键下比较','K12',['U29'],'SCAN',
             [('#','在新规则生效前，第二个空串和第二个零分别造成独立冲突。'+GUARD)] +
             tx("INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,0,'')",
                "INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,NULL,'')",
                "INSERT INTO t(id,a,b,v,s) VALUES(5,50,500,0,'zero')",
                "UPDATE t SET s='null1' WHERE id=4",'UPDATE t SET v=NULL WHERE id=5'),
             '最终只有 id=3 的 s 为空串、v 为零。id=4、5 的 v 都是 NULL，s 各不相同。'
             '唯一索引应分别是 us(s) 和 uv(v)。'+NET,
             ['SELECT id,v,HEX(s) FROM t WHERE id>=3 ORDER BY id'],
             alter='ALTER TABLE t ADD UNIQUE KEY us(s), ADD UNIQUE KEY uv(v)'),

        spec(14,'排序规则转换下的大小写、重音和尾空格','K22',['U30'],'SCAN',
             [('#','本地参考构建不接受显式 INPLACE 加 LOCK=NONE，仅在目标确有并发转换路径执行。'
                   '先校验目标比较规则，再分别写入。尾空格如被原唯一键拒绝，记录后继续。'+GUARD),
              ('C',"SELECT _utf8mb4'alpha' COLLATE utf8mb4_0900_ai_ci = _utf8mb4'ALPHA',"
                   "_utf8mb4'alpha' COLLATE utf8mb4_0900_ai_ci = _utf8mb4'álpha',"
                   "_utf8mb4'alpha' COLLATE utf8mb4_0900_ai_ci = _utf8mb4'alpha '")]
             + tx("INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'ALPHA')",
                  "INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,44,'álpha')",
                  "INSERT INTO t(id,a,b,v,s) VALUES(5,50,500,55,'alpha ')",
                  "UPDATE t SET s='charlie' WHERE id=3","UPDATE t SET s='delta' WHERE id=4"),
             '比较列预期 1、1、0。id=3、4 修正后应分别是 charlie、delta。'
             '原 utf8mb4_bin 下尾空格若被拒绝，id=5 不得出现。若获准，HEX(s) 应以 20 结尾。'
             '核成功后的实际列排序规则与 us 所指对象。'+NET,
             ['SELECT id,HEX(s) FROM t ORDER BY id','SHOW FULL COLUMNS FROM t']),

        spec(15,'多字节唯一前缀的第三字符边界','K06',['U31'],'SCAN',
             [('#',GUARD)] + tx("INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'数据库甲')",
                                 "INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,44,'数据库乙')",
                                 "UPDATE t SET s='数据表乙' WHERE id=4"),
             '冲突时前 3 个字符同为数据库，修正后分别为数据库和数据表。'
             '两行均保留，索引前缀长度应为 3。'+NET,
             ['SELECT id,LEFT(s,3),CHAR_LENGTH(s),OCTET_LENGTH(s) FROM t WHERE id>=3 ORDER BY id',
              "SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' AND INDEX_NAME='us'"])
    ])
    for n, storage in [(16,'VIRTUAL'),(17,'STORED')]:
        out.append(spec(n,'不同基列生成同一键 '+storage,'K09',['U32'],'SCAN',
                        [('#',GUARD)] +
                        tx("INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,-11,'abs')",
                           'UPDATE t SET v=-33 WHERE id=3','SAVEPOINT repaired',
                           'UPDATE t SET v=-22 WHERE id=3','ROLLBACK TO SAVEPOINT repaired'),
                        'id=3 先与 id=1 同为 11，再与 id=2 同为 22，局部回滚后 (v,g)=(-33,33)。'
                        '三个 g 应为 11、22、33。核两种存储形式的列定义、索引值和直接 ABS 结果。'+NET,
                        ['SELECT id,v,g,ABS(v) FROM t ORDER BY id','SHOW CREATE TABLE t'],
                        init=[BASE,SEED,'ALTER TABLE t ADD g INT AS (ABS(v)) '+storage]))
    out.append(spec(18,'整数转 FLOAT 后相邻键折叠','K24',['U33'],'SCAN',
                    [('#','本地参考构建不接受显式 INPLACE 加 LOCK=NONE。只在支持并发转换时注入。'
                          '先验证目标转换结果，再写入，逐步保留诊断。无窗口则记未命中。'),
                     ('C','SELECT CAST(16777216 AS FLOAT)=CAST(16777217 AS FLOAT)')]
                    + tx("INSERT INTO t(id,a,b,v,s) VALUES(3,16777216,300,33,'exact')",
                         "INSERT INTO t(id,a,b,v,s) VALUES(4,16777217,400,44,'rounded')",
                         'UPDATE t SET a=16777218 WHERE id=4'),
                    '单精度对照应为 1。旧整数键不同，转换后中间值重合，修正后两个 a 分别为 16777216、16777218。'
                    '核转换警告与重复键错误来源。'+GUARD+NET,
                    ['SELECT id,CAST(a AS SIGNED) FROM t WHERE id>=3 ORDER BY id','SHOW CREATE TABLE t']))
    return out
