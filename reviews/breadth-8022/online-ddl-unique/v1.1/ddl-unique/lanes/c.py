"""C 组。仅生成合成测试设计，所有会话和同步点由内网执行端创建。"""


def cases():
    rows = []
    base = 'SELECT id,a,b,v,s FROM t ORDER BY id'
    route = 'SELECT id,p,a,b,v,s FROM t ORDER BY id,p'
    keys = 'SELECT b,p,COUNT(*) FROM t GROUP BY b,p HAVING COUNT(*)>1 ORDER BY b,p'
    unique = 'SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1 ORDER BY b'
    parts = ('SELECT PARTITION_NAME,SUBPARTITION_NAME FROM information_schema.PARTITIONS '
             "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' "
             'ORDER BY PARTITION_ORDINAL_POSITION,SUBPARTITION_ORDINAL_POSITION')
    owner = 'SELECT id,a,b FROM t FORCE INDEX(ua) WHERE a IN (10,20,30,40,90) ORDER BY id'
    online = ('仅在支持并发写的路径执行。若只允许阻塞写，以独立初态重放默认 DDL，'
              '先记录写入等待，再释放 A，待 A 完成才放行写入。此轮仅为阻塞对照。')
    def one(num, title, ddl, u, phase, steps, checks, expect, priority='P1'):
        rows.append(dict(id=f'C{num:02}', title=title, ddl=ddl, u=u.split(), priority=priority,
                         phase=phase, init=[], alter='', steps=steps,
                         checks=checks+['SHOW CREATE TABLE t'], expect=expect))

    one(1, '相同业务键跨物理分区，保存点撤销迁移', 'P14', 'U34 U09', 'SCAN', [
        ('B', 'START TRANSACTION'),
        ('B', "INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,30,100,33,'other')"),
        ('B', 'SAVEPOINT sp'),
        ('B', 'UPDATE t SET p=15 WHERE id=1 AND p=1'),
        ('B', 'SELECT id,p,b FROM t PARTITION(p1) ORDER BY id'),
        ('#', '事务内应为 (1,15,100)、(3,12,100)，两行同属 p1，但完整键都不同。'),
        ('B', 'ROLLBACK TO SAVEPOINT sp'),
        ('B', 'COMMIT')
    ], [route, 'SELECT id,p FROM t PARTITION(p0) ORDER BY id',
        'SELECT id,p FROM t PARTITION(p1) ORDER BY id', keys],
        '应成功发布 ub(b,p)。p0 保留 (1,1)、(2,2)，p1 仅 (3,12)，p=15 无残留。'
        '全表三行，按完整键分组无重复，同一 b 跨 p 合法。', 'P0')

    one(2, '跨区更新留下短暂重复后改键', 'P14', 'U34 U07', 'APPLY', [
        ('B', 'START TRANSACTION'),
        ('B', "INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,30,100,33,'move')"),
        ('B', 'SAVEPOINT oldpos'),
        ('B', 'UPDATE t SET p=1 WHERE p=12 AND id=3'),
        ('#', '若更新成功，下一查询须命中 (100,1,2)。若提前拦截，记录冲突键后按下方分支回到 oldpos，并在 p=12 改 b，不计暂态命中。'),
        ('B', keys),
        ('#', '仅提前拦截时执行下一步。成功迁移跳过该步。'),
        ('B', 'ROLLBACK TO SAVEPOINT oldpos'),
        ('B', 'UPDATE t SET b=300 WHERE id=3'),
        ('B', 'COMMIT')
    ], [route, keys, 'SELECT id,p,b FROM t PARTITION(p1) ORDER BY id'],
        '成功迁移时 p0 有三行，id=3 最终为 (p=1,b=300)，p1 为空。提前拦截时 id=3 在 p1，'
        'p=12 且 b=300。两种终态都无重复。核实迁移路径及最终态策略，不能发生主键双写。', 'P0')

    one(3, '分区键遗漏导致定义拒绝', 'P15', 'U34', 'CONTROL', [
        ('#', '等 A 返回后再操作。在本地分区唯一键模型下核错误 1503。支持独立全局唯一键的产品按已确认策略分支。'),
        ('B', 'SHOW INDEX FROM t'),
        ('B', 'START TRANSACTION'),
        ('B', "INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,30,100,33,'probe')"),
        ('B', 'ROLLBACK')
    ], [route, parts],
        '本地模型拒绝缺少 p 的唯一键，ub 不存在，探针写入可行且已撤销。若确有全局唯一键并发布，'
        '跨 p 重复 b 应被它拒绝。两种路径均只保留种子两行，定义拒绝不计并发命中。')

    for i, ddl, name in [(4,'P02','RANGE 拆分边界'),(5,'P08','复合分区拆分及子分区路由')]:
        one(i, name+'与旧键冲突', ddl, 'U34 U03', 'SCAN', [
            ('#', online),
            ('B', "INSERT INTO t(p,id,a,b,v,s) VALUES(2,3,20,300,33,'dup')"),
            ('#', '应命中旧键 ua(20,2)，主键 (3,2) 原本不存在。'),
            ('C', "INSERT INTO t(p,id,a,b,v,s) VALUES(3,4,20,400,44,'marker')")
        ], [route, parts, 'SELECT id,p FROM t PARTITION(pa) ORDER BY id',
            'SELECT id,p FROM t PARTITION(pb) ORDER BY id'],
            '默认拆分成功后 pa 只含 (1,1)，pb 为 (2,2)、(4,3)。旧 ua 仍有效，id=3 不存在。'
            + ('核新分区各有两个子分区，按 HASH(p) 复查两行分属不同余数。' if i==5 else 'p=2 位于新分区下界。')
            + '若显式指定在线算法被拒，保留原分区 p0、p1、pm，跳过 pa、pb 查询并另开默认路径对照。')

    one(6, 'HASH 扩容期间目标分区唯一键命中', 'P05', 'U34 U09', 'SCAN', [
        ('#', online),
        ('B', 'START TRANSACTION'),
        ('B', "INSERT INTO t(p,id,a,b,v,s) VALUES(5,3,10,300,33,'hash')"),
        ('B', 'SAVEPOINT sp'),
        ('B', 'UPDATE t SET p=1 WHERE id=3 AND p=5'),
        ('#', '预期旧键 (10,1) 拒绝更新。'),
        ('B', 'ROLLBACK TO SAVEPOINT sp'),
        ('B', 'COMMIT')
    ], [route, parts, 'SELECT id,p FROM t PARTITION(p5) ORDER BY id'],
        '扩容成功后共六个分区，p=5 的 id=3 只在 p5，p=1 的 id=1 仍在 p1，id=2 保持不变。'
        '若拒绝显式算法，跳过 p5 查询，核原四个分区未变，再做默认算法对照。')

    for i, ddl, name in [(7,'P12','校验'), (8,'P13','免校验')]:
        one(i, '分区交换'+name+'时同键由拒绝转可写', ddl, 'U17 U34', 'PUBLISH', [
            ('#', '两侧初态均满足分区范围。B 在交换切换点异步提交以下自动提交语句。'
                  '若排队，记录等待后立即放行 A，再等 B。无法定位切换点时改为前后顺序对照。'),
            ('B', "INSERT INTO t(p,id,a,b,v,s) VALUES(1,4,10,400,44,'race')"),
            ('#', '在 B 和 A 均返回且交换成功后，C 写入与原 swap_t 冲突的探针。'),
            ('C', "INSERT INTO t(p,id,a,b,v,s) VALUES(3,5,30,500,55,'oldswap')")
        ], [route, 'SELECT id,p,a,b FROM swap_t ORDER BY id,p',
            'SELECT id,p FROM t PARTITION(p0) ORDER BY id'],
            '交换成功时 swap_t 仅余 id=1、2，t 有 id=3。B 在交换前生效则冲突拒绝，'
            '交换后生效则允许 id=4 且只出现在 t。C 必须被 ua(30,3) 拒绝。'
            '交换不成立时保留原对象核查，不能按切换成功判定。')

    for i, short, level, winner, loser in [
        (9,'RC','READ COMMITTED','B','C'), (10,'RR','REPEATABLE READ','C','B'),
        (11,'RC','READ COMMITTED','C','B'), (12,'RR','REPEATABLE READ','B','C')]:
        win = 3 if winner=='B' else 4
        one(i, short+' 双会话写相同新键，'+winner+' 提交另一方回滚', 'K01', 'U15 U38', 'SCAN', [
            ('B','SET TRANSACTION ISOLATION LEVEL '+level),
            ('C','SET TRANSACTION ISOLATION LEVEL '+level),
            ('B','START TRANSACTION'),('C','START TRANSACTION'),
            ('B','SELECT id FROM t WHERE b=300'),('C','SELECT id FROM t WHERE b=300'),
            ('#','两侧都应为空。先发 '+winner+' 的 INSERT，再发另一侧，均未结束事务。'
                 '按会话执行下面两条，不依赖其文本排列顺序。等待者挂起时允许先推进持有者。'),
            (winner, "INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'writerB')" if winner=='B'
             else "INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,44,'writerC')"),
            (loser, "INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,44,'writerC')" if loser=='C'
             else "INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'writerB')"),
            ('#','第二侧异步发出后先提交持有者，再等第二侧语句结束，记录提前拦截、排队或写入成功。'),
            (winner,'COMMIT'),
            (loser,'SELECT id FROM t WHERE b=300 ORDER BY id'),
            ('#','如两侧都接受写入且事务仍在，普通读应包含本事务写入。RC 可读到已提交的另一侧，RR 保留初始快照。'),
            (loser,'ROLLBACK')
        ], [base, unique, 'SELECT id FROM t WHERE b=300 ORDER BY id'],
            f'首写会话成功提交、另一侧回滚后，仅有 id=1、2、{win}。b=300 唯一归属 id={win}。'
            '若两侧都写入后再回滚一方，应按最终态契约验收，提前拒绝另一侧须单列。'
            '用新会话读取终态，不用事务旧快照判断数据缺失。','P0')

    one(13, '发布边界同时发出重复写与正常写', 'K01', 'U17 U13', 'PUBLISH', [
        ('#','B、C 在同一屏障后分别自动提交，以下两条均异步。发出后立即释放 A，不等待 B 或 C 先返回。'),
        ('B',"INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'dup')"),
        ('C',"INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')"),
        ('#','对齐请求、返回和真实提交时点。若 B 已提交而 A 按契约等待清理，'
              '在超时前记录等待并用 C 修正，核影响一行。其余路径跳过下一步。'),
        ('C','UPDATE t SET b=300 WHERE id=3 AND b=100')
    ], [base, unique, 'SHOW INDEX FROM t'],
        'C 成功则 id=9 恰有一行。若先发布，B 必须冲突失败。若 B 先提交，A 仅能在重复解除后发布，'
        '或按约定退出且保留已提交行。未修正的两行 b=100 与有效 ub 绝不能共存。排队写须单列。','P0')

    for i, finish in [(14,'COMMIT'),(15,'ROLLBACK')]:
        one(i, '预置事务占有元数据锁后 '+finish, 'R01', 'U37 U03', 'WAIT', [
            ('#','覆盖默认顺序。暂不启动 A，先由 B 执行到下一处说明。'),
            ('B','START TRANSACTION'),('B','UPDATE t SET v=111 WHERE id=1'),
            ('B',"INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')"),
            ('#','确认旧键 ua 拒绝 INSERT 且事务仍在。现在启动 A，观察实际等待阶段。'
                 '若有支持的跟踪接口，核持有者 B 和等待者 A。观察最多 2 秒后解除 B 的事务。'),
            ('B',finish),
            ('#','等待 A 结束后，以 C 验证可以继续写入。'),
            ('C',"INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')")
        ], [base,owner],
            '初始锁等待与回放冲突分开记。锁释放后重建应可完成。'
            + ('id=1 的 v 为 111。' if finish=='COMMIT' else 'id=1 的 v 仍为 11。')
            + 'id=2 不变，id=3 不存在，id=9 仅一行，原 ua 有效。未确认等待阶段时不能计该时序通过。')

    one(16, '热点旧键反复冲突与独立合法写', 'R01', 'U39 U03', 'SCAN', [
        ('#','以下三对写入各执行一次。每对同时发出并等待两侧返回后再发下一对，总速率不超过每秒 4 条。'),
        *[(role, sql) for i in (1,2,3) for role,sql in [
            ('B',f"INSERT INTO t(id,a,b,v,s) VALUES({30+i},10,300,33,'dup{i}')"),
            ('C',f"INSERT INTO t(id,a,b,v,s) VALUES({40+i},{40+i},{400+i},44,'ok{i}')")]],
        ('#','冲突停止后恢复 A，核进度和等待链是否收敛。若阶段过短，只记录实际命中次数。')
    ], [base,'SELECT a,COUNT(*) FROM t GROUP BY a HAVING COUNT(*)>1'],
        '三次 ua(10) 冲突不应中断重建。合法提交均成功时精确保留 id=1、2、41、42、43，'
        '每个标记各一行，热点键所有者始终是 id=1。')

    one(17, '两个回放批次边缘，重复值转移与标记保留', 'K01', 'U40 U12 U39', 'APPLY', [
        ('#','在进入回放时暂停消费，允许增量写入。使用可观察批次边界控制放行，不能把事务边界当成回放批次。'),
        ('B',"INSERT INTO t(id,a,b,v,s) VALUES(8,80,800,88,'before')"),
        ('B',"INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'edge')"),
        ('#','确认重复行已提交并为批尾，再发下批首条修正。若已提前拒绝，跳过修正并记拦截。'
              '第二轮换独立初态，使前标记在上一批末、重复行为下一批首，再发修正。'),
        ('C','UPDATE t SET b=300 WHERE id=3 AND b=100'),
        ('C',"INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'after')")
    ], [base,unique,'SELECT id,b FROM t WHERE id IN (3,8,9) ORDER BY id'],
        '两次均核提交顺序。成功修正时应影响一行，id=3 对应 300，id=8、9 各一次，旧 id=1 仍为 100。'
        '按最终态契约检查 ub 发布。若无法证明批首尾，只计跨事务对照。','P0')
    return rows
