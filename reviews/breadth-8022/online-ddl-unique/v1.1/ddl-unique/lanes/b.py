"""子会话 B。已有唯一键上的写入、整表重建和定义切换。仅生成设计。"""

_FIELDS = 'id,a,b,v,s'
_BASE = [
    "CREATE TABLE t(id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,"
    "s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,"
    "PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
    "INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo')"
]
_DUAL = _BASE + ['ALTER TABLE t ADD UNIQUE KEY uv(v)']
_READ = 'SELECT id,a,b,v,s FROM t ORDER BY id'
_META = ("SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE "
         "FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' "
         "ORDER BY INDEX_NAME,SEQ_IN_INDEX")
_OLD = "INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')"
_MARK = "INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')"
_MOVE = "INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'new')"
_DROP = 'DELETE FROM t WHERE id=1'
_AUDIT = _DUAL + [
    'CREATE TABLE trace_t(op CHAR(1),rid INT,aval INT,vval INT) ENGINE=InnoDB',
    "CREATE TRIGGER log_d AFTER DELETE ON t FOR EACH ROW INSERT INTO trace_t VALUES('D',OLD.id,OLD.a,OLD.v)",
    "CREATE TRIGGER log_i AFTER INSERT ON t FOR EACH ROW INSERT INTO trace_t VALUES('I',NEW.id,NEW.a,NEW.v)"
]


def _access(key):
    return ('SELECT '+_FIELDS+' FROM t FORCE INDEX('+key+') WHERE '+
            ('v' if key == 'uv' else 'a')+' IS NOT NULL ORDER BY id')


def _tx(*statements):
    return [('B','START TRANSACTION'), *[('B',q) for q in statements], ('B','COMMIT')]


def cases():
    out = []

    def make(title, ddl, u, phase, steps, expect, *, init=(), more=(), keys=('ua',), priority='P1'):
        checks = [_READ, _META]
        for key in keys:
            q = _access(key)
            checks.extend(['EXPLAIN '+q, q])
        checks.extend(more)
        out.append(dict(id=f'B{len(out)+1:02d}', title=title, ddl=ddl, u=u.split(),
                        priority=priority, phase=phase, init=list(init), alter='',
                        steps=[('#','B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。'
                                '预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。'),
                               *steps], checks=checks, expect=expect+
                        ' 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。'
                        '按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。'))

    make('普通索引构建期间拒绝原唯一键冲突','R14','U03','SCAN',
         [('B',_OLD),('B',_MARK)],
         '首句 1062 指向 ua，id=3 缺失。新索引 iv 存在，按 v 查到 (1,11),(2,22),(9,99)。',
         more=['SELECT id,v FROM t FORCE INDEX(iv) WHERE v IN (11,22,33,99) ORDER BY id'], priority='P0')

    make('强制重建期间分别冲突主键与二级键','R01','U04','SCAN',
         [('B',"INSERT INTO t(id,a,b,v,s) VALUES(1,30,300,33,'dup-id')"),
          ('B',_OLD),('B',_MARK)],
         '两次 1062 分别为 PRIMARY、ua。原行 id=1 的 a=10、s=alpha，id=2 的 a=20、s=bravo。其余仅 id=9。',
         priority='P0')

    make('一次插入分别碰撞两个所有者','R10','U19','SCAN',
         [('B',"INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,22,'both')"),
          ('B',"INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,22,'v-only')"),('B',_MARK)],
         '两次均 1062。首次报告键须为 ua 或 uv，与同定义无 DDL 基线对照，第二次只命中 uv。'
         '最终 (id,a,v) 为 (1,10,11),(2,20,22),(9,90,99)，v 已变为 NOT NULL。',
         keys=('ua','uv'), more=['SHOW CREATE TABLE t'], priority='P0')

    for pos, label in enumerate(('首行','中间行','末行')):
        values = ["(3,30,300,33,'ok3')","(4,40,400,44,'ok4')"]
        values.insert(pos,"(5,10,500,55,'dup')")
        make('批量写入'+label+'撞键与语句原子性','R04','U21','SCAN',
             _tx("INSERT INTO t(id,a,b,v,s) VALUES(8,80,800,88,'before')",
                 'INSERT INTO t(id,a,b,v,s) VALUES'+','.join(values),_MARK),
             '多行语句 1062，id=3、4、5 全部不存在。同事务 id=8、9 提交成功。最终 id=1、2、8、9 的 z 全为 7。',
             more=['SELECT id,z FROM t ORDER BY id'])

    make('忽略旧键重复与同批重复','R05','U22','SCAN',
         [('B',"INSERT IGNORE INTO t(id,a,b,v,s) VALUES(3,10,300,33,'existing'),"
               "(4,40,400,44,'winner'),(5,40,500,55,'same-batch'),(6,60,600,66,'last')"),
          ('B','SHOW WARNINGS'),('B',_MARK)],
         '影响 2 行，记录两条 1062 警告。最终 id=1、2、4、6、9。a=40 属于 id=4，s=winner，新增 z 均为 7。',
         more=['SELECT id,z FROM t ORDER BY id'])

    make('冲突转更新非键、迁移键、再次碰撞','R08','U23 U19','SCAN',
         [('B',_OLD+' ON DUPLICATE KEY UPDATE b=101'),
          ('B',_OLD+' ON DUPLICATE KEY UPDATE a=30'),
          ('B',"INSERT INTO t(id,a,b,v,s) VALUES(4,30,400,44,'next') "
               "ON DUPLICATE KEY UPDATE v=22,b=999"),
          ('B',_MARK)],
         '前两次依次更新 id=1 的 b、a，第三次因 uv 冲突报 1062，b=999 也不得残留。'
         '最终 (id,a,b,v) 为 (1,30,101,11),(2,20,200,22),(9,90,900,99)，列 a 已移至 b 后。',
         init=_DUAL,keys=('ua','uv'),more=['SHOW CREATE TABLE t'], priority='P0')

    make('REPLACE 命中两行及触发器业务副作用','R02','U19 U24','SCAN',
         [('B',"REPLACE INTO t(id,a,b,v,s) VALUES(3,10,300,22,'winner')"),('B',_MARK)],
         'REPLACE 影响 3 行。最终仅有 (3,10,300,22,winner) 和标记行。审计集合仅含 '
         '(D,1,10,11),(D,2,20,22),(I,3,10,22),(I,9,90,99)，各一次，不限定两次删除顺序。',
         init=_AUDIT,keys=('ua','uv'),more=['SELECT op,rid,aval,vval FROM trace_t ORDER BY op,rid'],priority='P0')

    make('INSERT SELECT 源内重复、跨批次及目标冲突','R03','U25','SCAN',
         [('B','INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (3,4) ORDER BY id'),
          ('B','INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (3,5) ORDER BY id'),
          ('B','INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (4,6) ORDER BY id'),
          ('B','INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (6,7) ORDER BY id'),
          ('B',_MARK)],
         '四批结果依次为源内 1062、成功写入 3 和 5、与前批 3 冲突 1062、与原行 1 冲突 1062。'
         '最终 id=1、2、3、5、9，失败批次的 id=6 不得留下，源表仍有 5 行，表行格式为 COMPACT。',
         init=_BASE+['CREATE TABLE src_t(id INT PRIMARY KEY,a INT,b INT,v INT,s VARCHAR(32)) ENGINE=InnoDB',
                     "INSERT INTO src_t VALUES (3,30,300,33,'x'),(4,30,400,44,'y'),(5,50,500,55,'z'),"
                     "(6,60,600,66,'w'),(7,10,700,77,'orig')"],
         more=['SELECT COUNT(*) FROM src_t','SHOW CREATE TABLE t'])

    make('临时改键再恢复，中间更新撞键','R09','U26','SCAN',
         _tx('UPDATE t SET a=30 WHERE id=1','UPDATE t SET a=20 WHERE id=1',
             'SELECT id,a FROM t ORDER BY id','UPDATE t SET a=10 WHERE id=1',_MARK),
         '第二次更新报 ua 冲突，事务内读到 (1,30),(2,20)。最终 a=30 不存在，a=10 和 20 各归原主，另有 id=9。')

    for reverse in (False, True):
        make('先撞键后释放并重试' if reverse else '先删除再移交唯一键',
             'R01','U27 U16','SCAN',_tx(*([_MOVE] if reverse else []),_DROP,_MOVE,_MARK),
             ('第一次写入报 1062，删除后重试成功。' if reverse else '两步均成功。')+
             '最终仅 id=2、3、9，a=10 的所有者为 id=3 且 s=new，与反向时序对照，旧删除不能误删新行。',
             priority='P0')

    make('完全合法的三步唯一键交换','R28','U26 U27','SCAN',
         _tx('UPDATE t SET a=99 WHERE id=1','UPDATE t SET a=10 WHERE id=2',
             'UPDATE t SET a=20 WHERE id=1',_MARK),
         '全过程不出现业务冲突。最终 (id,a) 为 (1,20),(2,10),(9,90)，a=99 无残留，'
         '新 iv 回读与基表相同；若仅 A 报冲突，保存回放顺序和索引名。',
         more=['SELECT id,a FROM t FORCE INDEX(iv) WHERE v IN (11,22,99) ORDER BY id'],priority='P0')

    make('扫描到回放，跨批次合法释放与复用','R02','U27 U40','SCAN',
         [('#','确认 A 已扫描 id=1，尚未完成源扫描，由 B 单独提交下方第一条，确保其进入增量队列。'),
          ('B',_DROP),
          ('#','允许 A 回放删除，确认删除已应用且批次边界已越过，切换前暂停下一批。无分批证据记未命中。'),
          ('C',_MOVE),('C',_MARK)],
         '删除和新写均成功，最终 id=2、3、9，a=10 只属于 id=3，标记不重放两次。'
         '若引擎不允许在批次间写入，按能力记录阻塞对照，不记命中。',priority='P0')

    make('唯一索引变为不可见时仍须判重','M02','U35 U17','PUBLISH',
         [('#','确认进入发布边界，B 异步发送冲突写；若写入被锁阻塞，立即释放 A 并记录真实生效顺序。'),
          ('B',_OLD),('#','释放 A，等 A 和 B 均结束。C 再写一条同键行。'),
          ('C',"INSERT INTO t(id,a,b,v,s) VALUES(4,10,400,44,'after')"),('C',_MARK)],
         '两次均应由 ua 拒绝，最终 id=1、2、9，目录中 ua 的 NON_UNIQUE=0、IS_VISIBLE=NO。'
         '若只观察到发布后的拒绝，记录后置验证通过但并发窗口未命中。',keys=())

    make('删除唯一索引前后约束生效时刻','M04','U35 U17','PUBLISH',
         [('#','B 在切换点异步提交，禁止客户端重试，记录写锁等待及实际生效时刻。'),
          ('B',_OLD),('#','释放 A 并等待 A、B 终态，C 在确认索引移除后写入。'),
          ('C',"INSERT INTO t(id,a,b,v,s) VALUES(4,10,400,44,'after')"),('C',_MARK)],
         'ua 已移除，id=4 和 9 写入成功。若 B 在旧定义下被拒，a=10 对应 1、4；若 B 排队到新定义后成功，'
         '则对应 1、3、4。不能按客户端返回先后推测生效顺序。没有窗口证据则仅作切换后对照。',keys=())

    make('BEFORE 触发器改键引发冲突及回滚','R01','U36','SCAN',
         [('B',"INSERT INTO t(id,a,b,v,s) VALUES(3,110,300,33,'mapped')"),
          *_tx("INSERT INTO t(id,a,b,v,s) VALUES(4,130,400,44,'mapped-ok')"),
          ('B','START TRANSACTION'),('B',"INSERT INTO t(id,a,b,v,s) VALUES(5,140,500,55,'undo')"),
          ('B','SELECT id,a FROM t WHERE id=5'),('B','ROLLBACK'),('B',_MARK)],
         '输入 110 被改写成 10 后触发 1062。输入 130 提交为 30；事务内 id=5 为 40，回滚后消失。'
         '最终 (id,a) 为 (1,10),(2,20),(4,30),(9,90)。若二次触发，a=30 会变成 31，必须判失败。',
         init=_BASE+['CREATE TRIGGER remap BEFORE INSERT ON t FOR EACH ROW SET NEW.a=IF(NEW.a=30,31,IF(NEW.a>=100,NEW.a-100,NEW.a))'])

    return out
