"""Supplemental controls for branches absent from the original path matrix."""
def cases(lane,ddl):
    rows=[]
    def put(cid,title,key,u,prep,alter,steps,checks,expect,phase='SCAN'):
        if cid[0]!=lane:return
        rows.append(dict(id=cid,title=title,ddl=key,u=u.split(),priority='P1',phase=phase,
                         init=ddl[key]['init']+prep,alter=alter,steps=steps,checks=['SHOW CREATE TABLE t']+checks,expect=expect))
    base='SELECT id,a,b,v,s FROM t ORDER BY id'
    ins="INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'blocked')"
    valid="INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')"
    def tx(*q):
        return [('B',s) for s in ['START TRANSACTION',*q,'COMMIT']]
    put('A19','JSON 提取后不同文档撞同一生成键','K09','U32',[
        'ALTER TABLE t DROP COLUMN g, ADD doc JSON',
        """UPDATE t SET doc=JSON_OBJECT('code',s,'n',id)""",
        """ALTER TABLE t ADD gx VARCHAR(12) AS (JSON_UNQUOTE(JSON_EXTRACT(doc,'$.code'))) STORED"""],
        'ALTER TABLE t ADD UNIQUE KEY ux(gx)',
        tx("""INSERT INTO t(id,a,b,v,s,doc) VALUES(3,30,300,33,'third',JSON_OBJECT('code','alpha','n',3))""",
           """UPDATE t SET doc=JSON_SET(doc,'$.code','charlie') WHERE id=3"""),
        ["SELECT id,gx,JSON_UNQUOTE(JSON_EXTRACT(doc,'$.code')) FROM t ORDER BY id"],
        '两文档 code 均为 alpha 后修正。若获准提交，列与表达式应依次为 alpha、bravo、charlie。')
    put('A20','原生函数唯一键正负折叠','K08','U32',[],'',
        tx("INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,-11,'abs')",'UPDATE t SET v=-33 WHERE id=3'),
        ['SELECT id,v,ABS(v) FROM t ORDER BY id'],'命中并发写后最终绝对值为 11、22、33，不能漏判 -11。对照 A16 的预建虚拟列。')
    put('A21','新主键列含 NULL 与存量重复分开','K17','U14 U18',[
        'UPDATE t SET v=NULL WHERE id=1'],'ALTER TABLE t ADD PRIMARY KEY(v)',
        [('#','先记录 SQL 模式。此为 NULL 边界，禁止用冲突重试掩盖独立约束错误。')],
        [base],'严格模式拒绝时原两行和空值保留，无新增主键。若产品允许隐式转换，须有已批准规则才可裁定。','CONTROL')
    put('B19','可更新视图写入路径','R01','U03 U26',[
        'CREATE VIEW v_write AS SELECT id,a,b,v,s FROM t WHERE id>0 WITH CASCADED CHECK OPTION'],'',
        [('B',ins.replace('INTO t','INTO v_write')),('C',valid.replace('INTO t','INTO v_write'))],
        [base,'SELECT * FROM v_write ORDER BY id'],'旧键拒绝 3。若视图写入获准，表和视图只有 1、2、9，结构有效。')
    put('B20','存储过程异常处理后继续写','R02','U03 U22',[
        'CREATE PROCEDURE pr() BEGIN DECLARE CONTINUE HANDLER FOR 1062 SET @caught=1; SET @caught=0; '+ins+'; '+valid+'; END'],'',
        [('B','CALL pr()'),('B','SELECT @caught')],[base],'@caught=1，保留 1、2、9。SQL 通过驱动整句发送，处理器不得吞掉 DDL 的错误。')
    put('B21','外键级联迁移后复用旧值','R01','U36 U27',[
        'CREATE TABLE par(a INT PRIMARY KEY) ENGINE=InnoDB','INSERT INTO par VALUES(10),(20),(30)',
        'ALTER TABLE t ADD CONSTRAINT fk FOREIGN KEY(a) REFERENCES par(a) ON UPDATE CASCADE'],'',
        tx('UPDATE par SET a=40 WHERE a=10','INSERT INTO par VALUES(10)',ins),
        [base,'SELECT a FROM par ORDER BY a'],'级联释放旧值后允许插入。id=1 的 a=40，id=3 的 a=10。父表为 10、20、30、40。')
    put('B22','多表连接更新二次碰撞','R08','U26 U19',[
        'CREATE TABLE src(id INT PRIMARY KEY,n INT)','INSERT INTO src VALUES(1,20),(2,20)'],'',
        [('B','UPDATE t JOIN src USING(id) SET t.a=src.n WHERE t.id=1'),('C',valid)],
        [base,'SELECT * FROM src ORDER BY id'],'第一条撞 id=2，a=10、20 保留，src 不变，只有正常标记新增。')
    put('B23','预编译句柄跨列移动','R08','U03 U17',[],'',
        [('#','覆盖默认调度。A 启动前由 B 在同一连接预编译，保持连接。'),
         ('B',"PREPARE ps FROM 'INSERT INTO t(id,a,b,v,s) VALUES(3,?,300,33,CHAR(120))'"),
         ('#','启动 A，确认扫描阶段。'),('B','SET @a=10'),('B','EXECUTE ps USING @a'),
         ('#','释放 A 并等完成。'),('B','SET @a=30'),('B','EXECUTE ps USING @a'),('B','DEALLOCATE PREPARE ps')],
        [base],'首次撞 ua。第二次经重准备后执行成功，id=3 的 a=30、b=300、v=33、s=x，列顺序不能串位。')
    for n,op in [(18,'DROP'),(19,'TRUNCATE')]:
        put('C'+str(n),op+' 空分区与保留分区冲突','P01','U34 U03',[],
            'ALTER TABLE t '+op+' PARTITION p1',
            [('#','仅在本例可丢弃表确认 p1 为空后启动 A。'),('B',"INSERT INTO t(p,id,a,b,v,s) VALUES(1,3,10,300,33,'old')")],
            ['SELECT id,p,a FROM t ORDER BY id',"SELECT PARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY PARTITION_NAME"],
            'p0 的 1、2 均保留，3 因旧键被拒。'+('p1 已移除。' if n==18 else 'p1 仍存在且为空。')+'若无并发窗口，记录顺序对照。','PUBLISH')
    put('C20','跨区 UPDATE 真正撞目标分区的旧唯一键','P14','U34 U09',[
        "INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,10,300,33,'other')"],'',
        tx('SAVEPOINT sp','UPDATE t SET p=12 WHERE id=1 AND p=1','ROLLBACK TO SAVEPOINT sp','UPDATE t SET p=13 WHERE id=1 AND p=1'),
        ['SELECT id,p,a,b FROM t ORDER BY id','SELECT id FROM t PARTITION(p1) ORDER BY id'],
        '向 p=12 迁移撞 ua(10,12)。改向 13 成功。最终 (id,p) 为 (1,13)、(2,2)、(3,12)，p1 仅 1、3。')
    put('C21','交换前存在越界行的校验拒绝','P12','U34 U17',[
        'UPDATE swap_t SET p=12 WHERE id=3'],'',[('#','等待校验返回。')],
        ['SELECT id,p FROM t ORDER BY id','SELECT id,p FROM swap_t'],
        '要求 WITH VALIDATION 拒绝越界交换。原表保留 (1,1)、(2,2)，swap_t 仍为 (3,12)。','CONTROL')
    put('D14','客户端重试已提交合法业务写','R01','U43 U39',[],'',
        [('B',valid),('#','确认服务端已提交后，用 C 模拟客户端未记账而重复请求。'),('C',valid)],
        [base],'第一次写入 1 行，第二次按主键或 ua 拒绝，只有一行 9，不能因失败重试中止整表重建。')
    put('D15','索引名称冲突与行冲突隔离','K01','U43 U14',[
        'ALTER TABLE t ADD INDEX ub(v)'],'',[('#','只做名称冲突，不改变权限。')],
        ['SHOW INDEX FROM t',base],'同名普通索引已存在。命名错误单列，不应进入数据冲突重试。ub 仍只指向 v。','CONTROL')
    return rows
