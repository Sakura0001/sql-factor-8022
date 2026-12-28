"""Target-build controls for past disagreements and cross-feature checks."""
if __package__:
    from .simple_cases import case,step
    from .regression_cases import sessions
else:
    from simple_cases import case,step
    from regression_cases import sessions


def binds(reuse):
    steps=[]
    for i,v in enumerate(('1',"'a'",'NULL')):
        if not i or not reuse:
            steps.append(step("PREPARE ps FROM 'SELECT ? AS p'"))
        steps.append(step('SET @p='+v))
        conversion = i==1 and reuse
        result = [1,0 if reuse else 'a',None][i]
        s=dict(step('EXECUTE ps USING @p',[[result]]),expect_warning_codes=[1292] if conversion else [])
        if i<2:
            s['expect_types'] = [8 if not i or reuse else 253]
        steps.append(s)
        if i==2 or not reuse:
            steps.append(step('DEALLOCATE PREPARE ps'))
    return case('reg-edge-bind-'+('reuse' if reuse else 'fresh'),
                '无类型参数 · '+('复用句柄' if reuse else '逐值重新预编译'),
                ['15.5-PREPARE','15.5-EXECUTE','15.5-DEALLOCATE-PREPARE'],'prepare execute',
                '以 1、文本 a、NULL 顺序绑定。核前两次返回的字段类型码、值及转换警告。历史不匹配另行保留。',steps)


def binary():
    return case('reg-edge-binary','二进制元数据、位宽与日期下界',
                ['13-BIT','13-BINARY','13-VARBINARY','13-DATE','13-DATETIME'],
                'bit-type binary-varbinary datetime',
                '核显式 binary 字符集列的实际列类型、元数据与表达式字符集。对比位值和字节的十六进制表示，核 0999 与 1000 年边界。',[
        step("SET SESSION sql_mode='STRICT_ALL_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO'"),
        step('CREATE TABLE sc_edge(id INT PRIMARY KEY,b BIT(8),v VARCHAR(4) CHARACTER SET binary COLLATE binary,d DATE,dt DATETIME) ENGINE=InnoDB'),
        step("INSERT INTO sc_edge VALUES(1,b'0',X'00','0999-12-31','0999-12-31 23:59:59'),(2,b'00001111',X'0F','1000-01-01','1000-01-01 00:00:00')"),
        step("SELECT COLUMN_TYPE,CHARACTER_SET_NAME,COLLATION_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_edge' AND COLUMN_NAME='v'",[['varbinary(4)',None,None]]),
        step('SELECT id,HEX(b),OCTET_LENGTH(b),HEX(v),CHARSET(v),COLLATION(v) FROM sc_edge ORDER BY id',
             [[1,'0',1,'00','binary','binary'],[2,'F',1,'0F','binary','binary']]),
        step('SELECT id,CAST(d AS CHAR),CAST(dt AS CHAR),DATEDIFF(d,\'1000-01-01\') FROM sc_edge ORDER BY id',
             [[1,'0999-12-31','0999-12-31 23:59:59',-1],[2,'1000-01-01','1000-01-01 00:00:00',0]])
    ],['DROP TABLE sc_edge'])


def reprepare():
    run = 'EXECUTE ps USING @k'
    return sessions('edge-reprepare','跨会话 DDL、预处理结果形状与对象重建',
        ['15.5-PREPARE','15.5-EXECUTE','15.1-ALTER-TABLE','15.1-DROP-TABLE'],
        'A 只准备一次。B 加生成列、删除和重建同名表。核列形状变化、缺表错误和新对象的值。',[
        step('CREATE TABLE sc_p(id INT PRIMARY KEY,n INT) ENGINE=InnoDB'),step('INSERT INTO sc_p VALUES(1,4)'),
        step("PREPARE ps FROM 'SELECT * FROM sc_p WHERE id=?'"),step('SET @k=1'),step(run,[[1,4]]),
        dict(step('ALTER TABLE sc_p ADD g INT AS(n+10) VIRTUAL'),conn='B'),step(run,[[1,4,14]]),
        dict(step('DROP TABLE sc_p'),conn='B'),step(run,error=1146),
        dict(step('CREATE TABLE sc_p(id INT PRIMARY KEY,s VARCHAR(8)) ENGINE=InnoDB'),conn='B'),
        dict(step("INSERT INTO sc_p VALUES (1,'again')"),conn='B'),step(run,[[1,'again']]),step('DEALLOCATE PREPARE ps')
    ],['DROP TABLE IF EXISTS sc_p'])


def lateral():
    return case('reg-edge-lateral','横向派生表、每组首行与窗口等价性',
                ['15.2-LATERAL-DERIVED-TABLE','15.2-SELECT-WINDOW','15.2-JOIN'],
                'lateral-derived-tables select',
                '每组按分数倒序、主键升序取首行。用窗口和相关横向派生表交叉验证同分、全空和无匹配的父键。',
                [step('CREATE TABLE sc_l(id INT PRIMARY KEY)'),step('CREATE TABLE sc_r(id INT PRIMARY KEY,k INT,v INT, KEY ix(k,v DESC,id))'),
                 step('INSERT INTO sc_l VALUES(1),(2),(3)'),step('INSERT INTO sc_r VALUES(1,1,7),(2,1,7),(3,1,NULL),(4,2,NULL)'),
                 step('SELECT a.id,b.id,b.v FROM sc_l a LEFT JOIN LATERAL (SELECT id,v FROM sc_r WHERE k=a.id ORDER BY v DESC,id LIMIT 1) b ON TRUE ORDER BY a.id',[[1,1,7],[2,4,None],[3,None,None]]),
                 step('SELECT a.id,b.id,b.v FROM sc_l a LEFT JOIN (SELECT id,k,v,ROW_NUMBER() OVER (PARTITION BY k ORDER BY v DESC,id) rn FROM sc_r) b ON b.k=a.id AND b.rn=1 ORDER BY a.id',[[1,1,7],[2,4,None],[3,None,None]])],
                ['DROP TABLE sc_r','DROP TABLE sc_l'])


def views():
    return case('reg-edge-view','两层视图 LOCAL 与 CASCADED 写入路径',
                ['15.1-CREATE-VIEW','15.2-UPDATE','15.2-INSERT'],'create-view',
                '内层筛正值但不设置检查选项。外层 LOCAL 可写入内层不可见行，CASCADED 拒绝。更新和回滚后核基表。',
                [step('CREATE TABLE sc_t(id INT PRIMARY KEY,n INT) ENGINE=InnoDB'),
                 step('CREATE VIEW sc_p AS SELECT * FROM sc_t WHERE n>0'),
                 step('CREATE VIEW sc_l AS SELECT * FROM sc_p WHERE n<10 WITH LOCAL CHECK OPTION'),
                 step('CREATE VIEW sc_c AS SELECT * FROM sc_p WHERE n<10 WITH CASCADED CHECK OPTION'),
                 step('START TRANSACTION'),step('INSERT INTO sc_l VALUES(1,-1),(2,3)'),
                 step('SELECT * FROM sc_l ORDER BY id',[[2,3]]),step('INSERT INTO sc_c VALUES(3,-1)',error=1369),
                 step('UPDATE sc_c SET n=-2 WHERE id=2',error=1369),step('SELECT * FROM sc_t ORDER BY id',[[1,-1],[2,3]]),
                 step('UPDATE sc_l SET n=-2 WHERE id=2'),step('SELECT * FROM sc_c',[]),
                 step('SELECT * FROM sc_t ORDER BY id',[[1,-1],[2,-2]]),step('ROLLBACK'),step('SELECT * FROM sc_t',[])],
                 ['DROP VIEW sc_c','DROP VIEW sc_l','DROP VIEW sc_p','DROP TABLE sc_t'])


def derived():
    q = ('SELECT g,s FROM (SELECT g,SUM(v) s FROM sc_d GROUP BY g) t '
         'WHERE g>1 AND s>=5 ORDER BY g')
    steps=[step('CREATE TABLE sc_d(g INT,v INT, KEY ix(g,v)) ENGINE=InnoDB'),
           step('INSERT INTO sc_d VALUES (1,20),(2,2),(2,3),(3,NULL),(4,4),(5,10)')]
    for mode in ('on','off'):
        steps += [step(f"SET optimizer_switch='derived_condition_pushdown={mode}'"),
                  step('EXPLAIN FORMAT=TREE '+q,observe='记录分组前后过滤位置，不比较成本或限定访问路径。'),
                  step(q,[[2,5],[5,10]])]
    return case('reg-edge-pushdown','派生条件下推与聚合空组',
                ['15.2-DERIVED-TABLE','15.2-SELECT-GROUP-BY','15.8-EXPLAIN'],'derived-tables select',
                '不可合并派生表同时过滤分组键和聚合值。开关两侧核行集，另记过滤节点。',steps,['DROP TABLE sc_d'])


def handler():
    first = 'HANDLER h READ `PRIMARY` FIRST'
    nxt = 'HANDLER h READ `PRIMARY` NEXT'
    return case('reg-edge-handler','句柄位置、刷新读锁与解锁后继续读取',
                ['15.2-HANDLER','15.7-FLUSH'],'handler flush',
                '比较正常推进、普通刷新和持锁期间报错。解锁后用同一句柄连续读两次，再核关闭状态。',
                [step('CREATE TABLE sc_h(id INT PRIMARY KEY) ENGINE=InnoDB'),
                 step('INSERT INTO sc_h VALUES (3),(1),(2)'),step('HANDLER sc_h OPEN AS h'),
                 step(first,[[1]]),step(nxt,[[2]]),step('FLUSH TABLES sc_h'),
                 step(nxt,[[1]]),step(nxt,[[2]]),step('FLUSH TABLES sc_h WITH READ LOCK'),
                 step(nxt,error=1192),step('UNLOCK TABLES'),step(nxt,[[1]]),step(nxt,[[2]]),
                 step('HANDLER h CLOSE'),step(nxt,error=1109)],
                ['UNLOCK TABLES','DROP TABLE sc_h'])


def atomic():
    names = ('SELECT TABLE_NAME,INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS '
             'WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,INDEX_NAME')
    keys = [[t,i,k] for t in ('sc_a','sc_b') for i,k in [('ix','n'),('PRIMARY','id')]]
    read = "SELECT 'a',id,n FROM sc_a UNION ALL SELECT 'b',id,n FROM sc_b ORDER BY id"
    intact = [['a',1,10],['b',2,20]]
    return case('reg-edge-atomic','多对象改名失败、原子删除与隐式提交',
                ['15.1-ATOMIC-DDL','15.1-RENAME-TABLE','15.1-DROP-TABLE'],'atomic-ddl rename-table drop-table',
                '先制造改名目的表冲突。随后在事务中更新一行，再发含缺失表的 DROP。检查表名、索引和两个表的数据，区分语句原子性与先前事务的提交。',
                [step('CREATE TABLE sc_a(id INT PRIMARY KEY,n INT,KEY ix(n)) ENGINE=InnoDB'),
                 step('CREATE TABLE sc_b LIKE sc_a'),step('INSERT INTO sc_a VALUES(1,10)'),
                 step('INSERT INTO sc_b VALUES(2,20)'),step(names,keys),
                 step('RENAME TABLE sc_a TO sc_tmp, sc_b TO sc_tmp',error=1050),step(names,keys),step(read,intact),
                 step('START TRANSACTION'),step('UPDATE sc_a SET n=11'),step('DROP TABLE sc_a,sc_missing',error=1051),
                 step('ROLLBACK'),step(names,keys),step(read,[['a',1,11],['b',2,20]])],
                ['DROP TABLE IF EXISTS sc_a,sc_b,sc_tmp'])


def move():
    read = ("SELECT 'lo',id,n,g FROM sc_p PARTITION(lo) UNION ALL "
            "SELECT 'hi',id,n,g FROM sc_p PARTITION(hi) ORDER BY id")
    seed = [['lo',1,2,4],['hi',11,3,6]]
    return case('reg-edge-move','分区内冲突更新、跨区迁移与保存点',
                ['15.2-INSERT-ON-DUPLICATE-KEY-UPDATE','15.2-REPLACE','15.2-UPDATE','15.1-GENERATED-COLUMN'],
                'insert replace update',
                '冲突更新试图迁移到已有主键，随后成功跨区。替换写再回滚，逐分区核主键、生成列和索引查找。',
                [step('CREATE TABLE sc_p(id INT PRIMARY KEY,n INT,g INT AS (n*2) STORED,KEY ix(g)) ENGINE=InnoDB PARTITION BY RANGE(id)(PARTITION lo VALUES LESS THAN (10),PARTITION hi VALUES LESS THAN MAXVALUE)'),
                 step('INSERT INTO sc_p(id,n) VALUES(1,2),(11,3)'),step('START TRANSACTION'),step('SAVEPOINT s'),
                 step('INSERT INTO sc_p(id,n) VALUES(1,9) ON DUPLICATE KEY UPDATE id=11,n=9',error=1062),step(read,seed),
                 step('INSERT INTO sc_p(id,n) VALUES(1,9) ON DUPLICATE KEY UPDATE id=10,n=9'),
                 step(read,[['hi',10,9,18],['hi',11,3,6]]),step('REPLACE INTO sc_p(id,n) VALUES(10,4)'),
                 step('SELECT id,g FROM sc_p FORCE INDEX(ix) WHERE g IN (4,8,18) ORDER BY id',[[10,8]]),
                 step('ROLLBACK TO s'),step(read,seed),
                 step('SELECT id,g FROM sc_p FORCE INDEX(ix) WHERE g IN (4,8,18) ORDER BY id',[[1,4]]),step('COMMIT')],
                ['DROP TABLE sc_p'])


def cases():
    return [binds(True),binds(False),binary(),reprepare(),lateral(),views(),derived(),handler(),atomic(),move()]
