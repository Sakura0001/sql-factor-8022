"""Additional independent checks. Preserve original R6 branch classifications."""
import json
from pathlib import Path
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def query_cases():
    for d in json.loads((Path(__file__).parent / 'fixtures/group-window.json').read_text(encoding='utf8')):
        topic = d['branch_id'].split('#')[0]
        c = case('reg-' + d['case_id'], d['title'], [topic], 'select', d['focus'],
                 d['steps'], d['cleanup'], terms=[d['branch_id']])
        c['source_branch'] = d['branch_id']
        yield c



def write(sql, affected, warnings=()):
    return dict(step(sql), expect_affected=affected, expect_warning_codes=list(warnings))


def conflicts():
    read = 'SELECT id,k,v FROM sc_write ORDER BY id'
    before = [[1,11,10],[2,22,20]]
    updated = [[1,11,30],[2,22,20]]
    return case('reg-conflicts','重复键冲突与事务回读',
                ['15.2-INSERT-ON-DUPLICATE-KEY-UPDATE','15.2-INSERT-IGNORE','15.2-REPLACE'],
                'insert replace',
                '区分改值、同值与忽略。两唯一键分别命中不同旧行时检查失败原子性，REPLACE 核两删一插，回滚后核原表。',
                [step('CREATE TABLE sc_write(id INT PRIMARY KEY,k INT UNIQUE,v INT) ENGINE=InnoDB'),
                 write('INSERT INTO sc_write VALUES (1,11,10),(2,22,20)',2),
                 step('START TRANSACTION'),
                 write('INSERT INTO sc_write VALUES (1,11,30) ON DUPLICATE KEY UPDATE v=30',2),
                 step(read,updated),
                 write('INSERT INTO sc_write VALUES (1,11,30) ON DUPLICATE KEY UPDATE v=30',0),
                 step(read,updated),
                 step('INSERT INTO sc_write VALUES (3,33,30),(1,22,40) ON DUPLICATE KEY UPDATE k=22',error=1062),
                 step(read,updated),
                 write('INSERT IGNORE INTO sc_write VALUES (1,33,99),(3,33,30)',1,[1062]),
                 step(read,updated+[[3,33,30]]),
                 write('REPLACE INTO sc_write VALUES (1,22,40)',3),
                 step(read,[[1,22,40],[3,33,30]]),step('ROLLBACK'),step(read,before)],
                ['DROP TABLE sc_write'],conditions='客户端关闭 CLIENT_FOUND_ROWS。')


def multi():
    left='SELECT id,v FROM sc_left ORDER BY id'
    right='SELECT id,pid,v FROM sc_right ORDER BY id'
    return case('reg-multi','一对多匹配的更新与删除',
                ['15.2-UPDATE-MULTI-TABLE','15.2-DELETE-MULTI-TABLE'],'update delete',
                '同一左行匹配两条右行，左侧只递增一次。逐表验证双目标更新、单目标删除、双目标删除和回滚。',
                [step('CREATE TABLE sc_left(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
                 step('CREATE TABLE sc_right(id INT PRIMARY KEY,pid INT,v INT) ENGINE=InnoDB'),
                 write('INSERT INTO sc_left VALUES (1,5),(2,8)',2),
                 write('INSERT INTO sc_right VALUES (11,1,2),(12,1,4),(13,9,6)',3),
                 step('START TRANSACTION'),
                 write('UPDATE sc_left l JOIN sc_right r ON r.pid=l.id SET l.v=l.v+1,r.v=r.v+2',3),
                 step(left,[[1,6],[2,8]]), step(right,[[11,1,4],[12,1,6],[13,9,6]]),
                 step('SAVEPOINT changed'),
                 write('DELETE l FROM sc_left l JOIN sc_right r ON l.id=r.pid',1),
                 step(left,[[2,8]]), step(right,[[11,1,4],[12,1,6],[13,9,6]]),
                 step('ROLLBACK TO changed'),
                 write('DELETE l,r FROM sc_left l JOIN sc_right r ON l.id=r.pid',3),
                 step(left,[[2,8]]),step(right,[[13,9,6]]),
                 step('ROLLBACK'),step(left,[[1,5],[2,8]]),step(right,[[11,1,2],[12,1,4],[13,9,6]])],
                ['DROP TABLE sc_right','DROP TABLE sc_left'])


def index_view():
    return case('reg-idx-view','重复索引警告和视图删除回读',
                ['15.1-CREATE-INDEX','15.1-CREATE-VIEW','15.2-DELETE'],'create-index create-view delete',
                '同一列添加两个不同名普通索引，显式核警告码和两条元数据。通过视图删除后检查基表与过滤视图。',
                [step('CREATE TABLE sc_base(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
                 write('INSERT INTO sc_base VALUES (1,1),(2,2),(3,3)',3),
                 write('CREATE INDEX ix1 ON sc_base(v)',0),
                 write('CREATE INDEX ix2 ON sc_base(v)',0,[1831]),
                 step("SELECT INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() "
                      "AND TABLE_NAME='sc_base' AND COLUMN_NAME='v' ORDER BY INDEX_NAME",[['ix1','v'],['ix2','v']]),
                 step('CREATE VIEW sc_visible AS SELECT id,v FROM sc_base WHERE v>1'),
                 write('DELETE FROM sc_visible WHERE id IN (1,2)',1),
                 step('SELECT * FROM sc_base ORDER BY id',[[1,1],[3,3]]),
                 step('SELECT * FROM sc_visible ORDER BY id',[[3,3]])],
                ['DROP VIEW sc_visible','DROP TABLE sc_base'])


def alter():
    cols = ("SELECT COLUMN_NAME,COLUMN_DEFAULT,ORDINAL_POSITION FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_ddl' ORDER BY ORDINAL_POSITION")
    base = [['id',None,1],['v','5',2]]
    return case('reg-alter','在线加列、建索引和复制重建',
                ['15.1-ALTER-TABLE','15.1-CREATE-INDEX'],'alter-table create-index',
                '分别核 INSTANT、INPLACE、COPY 成功路径。拒绝不兼容的 LOCK 或算法后核列、索引和旧行。不可见唯一索引仍拒绝重复值。',
                [step('CREATE TABLE sc_ddl(id INT PRIMARY KEY,v INT DEFAULT 5) ENGINE=InnoDB'),
                 write('INSERT INTO sc_ddl(id) VALUES (1)',1),
                 step('ALTER TABLE sc_ddl ADD COLUMN tag INT DEFAULT 7, ALGORITHM=INSTANT, LOCK=NONE',error=1221),
                 step(cols,base),
                 step('ALTER TABLE sc_ddl ADD COLUMN tag INT DEFAULT 7, ALGORITHM=INSTANT'),
                 step(cols,base+[['tag','7',3]]),
                 step('SELECT * FROM sc_ddl ORDER BY id',[[1,5,7]]),
                 step('ALTER TABLE sc_ddl ADD INDEX bad(v), ALGORITHM=INSTANT',error=1845),
                 step("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() "
                      "AND TABLE_NAME='sc_ddl' AND INDEX_NAME='bad'",[[0]]),
                 step('ALTER TABLE sc_ddl ADD UNIQUE INDEX ix(v,tag) INVISIBLE, ALGORITHM=INPLACE, LOCK=NONE'),
                 step("SELECT COLUMN_NAME,SEQ_IN_INDEX,IS_VISIBLE FROM information_schema.STATISTICS "
                      "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_ddl' AND INDEX_NAME='ix' ORDER BY SEQ_IN_INDEX",
                      [['v',1,'NO'],['tag',2,'NO']]),
                 step("SET SESSION optimizer_switch='use_invisible_indexes=off'"),
                 step('SELECT id FROM sc_ddl FORCE INDEX(ix) WHERE v=5',error=1176),
                 step("SET SESSION optimizer_switch='use_invisible_indexes=on'"),
                 step('SELECT id FROM sc_ddl FORCE INDEX(ix) WHERE v=5',[[1]]),
                 step('INSERT INTO sc_ddl(id) VALUES (2)',error=1062),
                 step('ALTER TABLE sc_ddl MODIFY COLUMN v BIGINT DEFAULT 6, ALGORITHM=COPY, LOCK=SHARED'),
                 step(cols,[['id',None,1],['v','6',2],['tag','7',3]]),
                 write('INSERT INTO sc_ddl(id) VALUES (2)',1),
                 step('SELECT * FROM sc_ddl ORDER BY id',[[1,5,7],[2,6,7]])],
                ['DROP TABLE sc_ddl'])


def partition_changes():
    before = [[1,2],[2,5]]
    read = 'SELECT id,k FROM sc_partition ORDER BY id'
    return case('reg-partition','分区边界、重组与交换',
                ['15.1-ALTER-TABLE-PARTITION','15.2-UPDATE','15.2-DELETE'],'alter-table-partition-operations update delete',
                '先用上界 6 拒绝越界值，随后加入 MAXVALUE，再对照跨区更新、分区重组、验证交换及截断前后的主键集合。',
                [step('CREATE TABLE sc_partition(id INT NOT NULL,k INT NOT NULL, PRIMARY KEY(id,k)) ENGINE=InnoDB '
                      'PARTITION BY RANGE(k) (PARTITION p0 VALUES LESS THAN (3), PARTITION p1 VALUES LESS THAN (6))'),
                 write('INSERT INTO sc_partition VALUES (1,2),(2,5)',2),
                 step('UPDATE sc_partition SET k=6 WHERE id=2',error=1526),step(read,before),
                 step('ALTER TABLE sc_partition ADD PARTITION (PARTITION p2 VALUES LESS THAN MAXVALUE)'),
                 write('UPDATE sc_partition SET k=6 WHERE id=2',1),
                 step('SELECT * FROM sc_partition PARTITION (p1)',[]),
                 step('SELECT * FROM sc_partition PARTITION (p2)',[[2,6]]),
                 step('ALTER TABLE sc_partition REORGANIZE PARTITION p2 INTO '
                      '(PARTITION p6 VALUES LESS THAN (7), PARTITION p7 VALUES LESS THAN MAXVALUE)'),
                 step('SELECT * FROM sc_partition PARTITION (p6)',[[2,6]]),
                 step('CREATE TABLE sc_swap(id INT NOT NULL,k INT NOT NULL, PRIMARY KEY(id,k)) ENGINE=InnoDB'),
                 write('INSERT INTO sc_swap VALUES (3,7)',1),
                 step('ALTER TABLE sc_partition EXCHANGE PARTITION p6 WITH TABLE sc_swap WITH VALIDATION',error=1737),
                 step(read,[[1,2],[2,6]]),step('SELECT * FROM sc_swap',[[3,7]]),
                 write('UPDATE sc_swap SET k=6',1),
                 step('ALTER TABLE sc_partition EXCHANGE PARTITION p6 WITH TABLE sc_swap WITH VALIDATION'),
                 step(read,[[1,2],[3,6]]),step('SELECT * FROM sc_swap',[[2,6]]),
                 step('ALTER TABLE sc_partition TRUNCATE PARTITION p6'),step(read,[[1,2]])],
                ['DROP TABLE sc_swap','DROP TABLE sc_partition'])


def sessions(key,title,topics,focus,steps,cleanup):
    c = case('reg-'+key,title,topics,'select update insert',focus,steps,cleanup)
    c['conditions'] = ('两个独立会话 A、B 使用同一个空测试库，utf8mb4、InnoDB、自动提交。'
                       '按标注的会话逐步串行执行，设置 innodb_lock_wait_timeout=2，等待耗时单独记录。异常时先回滚两侧，再由 A 清理。')
    for s in c['steps']:
        s.setdefault('conn','A')
    return c


def locking():
    query='SELECT id FROM sc_locks ORDER BY id FOR UPDATE'
    return sessions('locking','持锁行、跳锁与释放后重试',['15.2-SELECT-LOCKING-READ','15.2-UPDATE'],
                    'A 持有主键 2 的行锁。B 依次检查立即失败、跳过、普通等待超时。释放后必须读回全表。',
                    [step('CREATE TABLE sc_locks(id INT PRIMARY KEY) ENGINE=InnoDB'),
                     write('INSERT INTO sc_locks VALUES (1),(2),(3)',3),
                     step('START TRANSACTION'),step('SELECT id FROM sc_locks WHERE id=2 FOR UPDATE',[[2]]),
                     dict(step('SET SESSION innodb_lock_wait_timeout=2'),conn='B'),
                     dict(step('START TRANSACTION'),conn='B'),
                     dict(step(query+' NOWAIT',error=3572),conn='B'),
                     dict(step(query+' SKIP LOCKED',[[1],[3]]),conn='B'),
                     dict(step(query,error=1205),conn='B'),
                     step('ROLLBACK'),dict(step(query+' NOWAIT',[[1],[2],[3]]),conn='B'),
                     dict(step('COMMIT'),conn='B')],['DROP TABLE sc_locks'])


def insert_select():
    steps = [step('CREATE TABLE sc_src(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
             step('CREATE TABLE sc_dst(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
             write('INSERT INTO sc_src VALUES (1,10),(2,20)',2),
             dict(step('SET SESSION innodb_lock_wait_timeout=2'),conn='B')]
    for i,level in enumerate(('READ COMMITTED','REPEATABLE READ')):
        sql='UPDATE sc_src SET v=v+1 WHERE id=1'
        steps += [step('SET SESSION TRANSACTION ISOLATION LEVEL '+level),
                  step('START TRANSACTION'),
                  write(f'INSERT INTO sc_dst SELECT id+{i},v FROM sc_src WHERE id=1',1),
                  dict(write('UPDATE sc_src SET v=v+1 WHERE id=2',1),conn='B'),
                  dict(step(sql,error=1205) if i else write(sql,1),conn='B'),
                  step('COMMIT')]
        if i:
            steps.append(dict(write(sql,1),conn='B'))
        steps += [step('SELECT * FROM sc_src ORDER BY id',[[1,11+i],[2,21+i]]),
                  step('SELECT * FROM sc_dst ORDER BY id',[[1,10],[2,11]][:i+1])]
    return sessions('source-lock','插入查询的源行锁对照',['15.2-INSERT-SELECT','15.2-UPDATE'],
                    '固定独立源表、目标表与主键等值访问。对比 RC 和 RR 下命中行与无关行的更新、超时、提交后重试和复制值。',
                    steps,['DROP TABLE sc_dst','DROP TABLE sc_src'])


def identity():
    meta = ("SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() "
            "AND TABLE_NAME IN ('sc_a','sc_b','sc_mid') ORDER BY TABLE_NAME")
    return case('reg-identity','表引擎转换与换名后的身份验证',
                ['15.1-ALTER-TABLE','15.1-RENAME-TABLE'],'alter-table rename-table',
                '用 ENGINE 核实引擎转换。用不同标记行区分同结构表交换，另查中间名称无残留。对应历史回读第 5、47 对。',
                [step('CREATE TABLE sc_a(id INT PRIMARY KEY) ENGINE=MyISAM'),
                 step('CREATE TABLE sc_b(id INT PRIMARY KEY) ENGINE=InnoDB'),
                 step('INSERT INTO sc_a VALUES (11)'),step('INSERT INTO sc_b VALUES (22)'),
                 step(meta,[['sc_a','MyISAM'],['sc_b','InnoDB']]),
                 step('ALTER TABLE sc_a ENGINE=InnoDB'),
                 step(meta,[['sc_a','InnoDB'],['sc_b','InnoDB']]),
                 step('SELECT id FROM sc_a',[[11]]),step('SELECT id FROM sc_b',[[22]]),
                 step('RENAME TABLE sc_a TO sc_mid,sc_b TO sc_a,sc_mid TO sc_b'),
                 step(meta,[['sc_a','InnoDB'],['sc_b','InnoDB']]),
                 step('SELECT id FROM sc_a',[[22]]),step('SELECT id FROM sc_b',[[11]])],
                ['DROP TABLE sc_b','DROP TABLE sc_a'],conditions='sc_a 初始显式指定 MyISAM。')


def recursion():
    prefix='WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c'
    return case('reg-recursion','递归内部行数与会话深度',
                ['15.2-WITH-RECURSIVE'],'with',
                '固定会话深度为 5，用内层 LIMIT 控制生成。另测带显式上界的超深递归与外层取行。',
                [step('SET SESSION cte_max_recursion_depth=5'),
                 step(prefix+' LIMIT 2) SELECT n FROM c ORDER BY n',[[1],[2]]),
                 step(prefix+' WHERE n<10) SELECT n FROM c ORDER BY n',error=3636),
                 step(prefix+' WHERE n<4) SELECT n FROM c ORDER BY n DESC LIMIT 2',[[4],[3]])])


def cases():
    if __package__:
        from . import query_extras, ddl_extras, checklist_objects, checklist_ddl, checklist_query, checklist_types
        from . import combo_matrix, combo_edges, combo_spatial, combo_compound, combo_maintenance, combo_storage, combo_queries, combo_objects
    else:
        import query_extras, ddl_extras, checklist_objects, checklist_ddl, checklist_query, checklist_types
        import combo_matrix, combo_edges, combo_spatial, combo_compound, combo_maintenance, combo_storage, combo_queries, combo_objects
    return [*query_cases(),conflicts(),multi(),index_view(),alter(),partition_changes(),
            identity(),recursion(),*query_extras.cases(),*ddl_extras.cases(),*checklist_objects.cases(),
            *checklist_ddl.cases(),*checklist_query.cases(),*checklist_types.cases(),locking(),insert_select(),
            *combo_matrix.cases(),*combo_edges.cases(),*combo_spatial.cases(),
            *combo_compound.cases(),*combo_maintenance.cases(),
            *combo_storage.cases(),*combo_queries.cases(),*combo_objects.cases()]
