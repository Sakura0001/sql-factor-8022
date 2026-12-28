"""Postconditions for the original SQL checklist. Each design has a private schema."""
if __package__:
    from .simple_cases import case, step, partition
    from .regression_cases import write
else:
    from simple_cases import case, step, partition
    from regression_cases import write


def lifecycle():
    tables = ("SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() "
              "AND TABLE_NAME IN ('sc_old','sc_new') ORDER BY TABLE_NAME")
    read = 'SELECT id,a,b FROM sc_new ORDER BY id'
    return case('reg-check-table','普通表改名、删除列与条件写入',
                ['15.1-CREATE-TABLE','15.1-ALTER-TABLE','15.1-DROP-TABLE','15.2-UPDATE','15.2-DELETE'],
                'create-table alter-table drop-table data-type-defaults update delete',
                '改名后核对新旧表名和原行。严格模式下移除默认值，对照省略列与显式 NULL，核失败残留和新旧行，删除列后核列序。'
                '用不同赋值顺序更新两行，条件删除只移除命中行。删表后核目录与旧名称。',
                [step("SET SESSION sql_mode='STRICT_TRANS_TABLES'"),
                 step('CREATE TABLE sc_old(id INT PRIMARY KEY,a INT DEFAULT 5,b INT,spare INT) ENGINE=InnoDB'),
                 step(tables,[['sc_old','InnoDB']]),
                 write('INSERT INTO sc_old(id,b,spare) VALUES (1,10,90)',1),
                 step('ALTER TABLE sc_old RENAME TO sc_new'),step(tables,[['sc_new','InnoDB']]),
                 step('SELECT * FROM sc_new',[[1,5,10,90]]),
                 step('ALTER TABLE sc_new ALTER COLUMN a DROP DEFAULT'),
                 step("SELECT COLUMN_DEFAULT,IS_NULLABLE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
                      "AND TABLE_NAME='sc_new' AND COLUMN_NAME='a'",[[None,'YES']]),
                 step('INSERT INTO sc_new(id,b) VALUES (2,20)',error=1364),
                 step(read,[[1,5,10]]),
                 write('INSERT INTO sc_new(id,a,b) VALUES (2,NULL,20)',1),
                 step(read,[[1,5,10],[2,None,20]]),
                 step('ALTER TABLE sc_new DROP COLUMN spare'),
                 step("SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
                      "AND TABLE_NAME='sc_new' ORDER BY ORDINAL_POSITION",[['id'],['a'],['b']]),
                 step('SELECT * FROM sc_new ORDER BY id',[[1,5,10],[2,None,20]]),
                 write('UPDATE sc_new SET a=a+1,b=a WHERE id=1',1),
                 step(read,[[1,6,6],[2,None,20]]),
                 write('UPDATE sc_new SET a=b,b=b+1 WHERE id=2',1),
                 step(read,[[1,6,6],[2,20,21]]),
                 write('DELETE FROM sc_new WHERE b>10',1),step(read,[[1,6,6]]),
                 step('DROP TABLE sc_new'),step(tables,[]),step(read,error=1146)],
                ['DROP TABLE IF EXISTS sc_new','DROP TABLE IF EXISTS sc_old'])


def partition_types():
    steps = []
    cleanup = []
    methods = {
        'HASH': ('PARTITIONS 2',[[10],[12]],[[11],[13]]),
        'RANGE': ('(PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20))',
                  [[10],[11]],[[12],[13]]),
        'KEY': ('PARTITIONS 2',None,None),
        'LIST': ('(PARTITION p0 VALUES IN (8,11), PARTITION p1 VALUES IN (9,10))',
                 [[10],[13]],[[11],[12]]),
    }
    for method,(definition,first,second) in methods.items():
        name = 'sc_p_' + method.lower()
        read = f'SELECT id,k FROM {name} ORDER BY id'
        rows = [[10,8],[11,9],[12,10],[13,11]]
        steps += [step(f'CREATE TABLE {name}(id INT,k INT NOT NULL) ENGINE=InnoDB '
                       f'PARTITION BY {method}(k) {definition}'),
                  step("SELECT PARTITION_NAME,PARTITION_METHOD FROM information_schema.PARTITIONS "
                       f"WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='{name}' ORDER BY PARTITION_NAME",
                       [['p0',method],['p1',method]]),
                  write(f'INSERT INTO {name} VALUES (10,8),(11,9),(12,10),(13,11)',4),step(read,rows)]
        if method == 'KEY':
            steps += [write(f'INSERT INTO {name} VALUES (14,8),(15,11)',2),
                      step('SELECT k,COUNT(DISTINCT bucket),GROUP_CONCAT(id ORDER BY id) FROM ('
                           f'SELECT 0 AS bucket,id,k FROM {name} PARTITION(p0) UNION ALL '
                           f'SELECT 1,id,k FROM {name} PARTITION(p1)) AS routed GROUP BY k ORDER BY k',
                           [[8,1,'10,14'],[9,1,'11'],[10,1,'12'],[11,1,'13,15']])]
        else:
            steps += [step(f'SELECT id FROM {name} PARTITION(p0) ORDER BY id',first),
                      step(f'SELECT id FROM {name} PARTITION(p1) ORDER BY id',second)]
        if method in ('RANGE','LIST'):
            steps += [step(f'INSERT INTO {name} VALUES (14,20)',error=1526),step(read,rows)]
        cleanup.insert(0,'DROP TABLE ' + name)
    return case('reg-check-partitions','四种单层分区的行归属',
                ['15.1-CREATE-TABLE'],'partitioning-hash partitioning-range partitioning-key partitioning-list partitioning-selection',
                '同一组输入分别核分区名称、方法、全表和分区内主键。KEY 核同键同桶，RANGE 和 LIST 核越界失败后原表。',
                steps,cleanup)


def range_hash():
    item = partition('RANGE','HASH')
    item.update(case_id='reg-check-range-hash',path='docs/sql-8022/simple-cases/reg-check-range-hash.md')
    return item


def view_lifecycle():
    base = 'SELECT id,v FROM sc_vbase ORDER BY id'
    view = 'SELECT id,v FROM sc_vone ORDER BY id'
    return case('reg-check-view','单表视图增改查与删除',
                ['15.1-CREATE-VIEW','15.1-ALTER-VIEW','15.1-DROP-VIEW'],
                'create-view view-updatability alter-view drop-view',
                '先查单表视图，再经视图插入并读基表。收紧条件后核可见行，删除视图后基表及全部行仍在。',
                [step('CREATE TABLE sc_vbase(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
                 write('INSERT INTO sc_vbase VALUES (1,10),(2,20)',2),
                 step('CREATE VIEW sc_vone AS SELECT id,v FROM sc_vbase WHERE v>=20'),
                 step(view,[[2,20]]),write('INSERT INTO sc_vone VALUES (3,30)',1),
                 step(base,[[1,10],[2,20],[3,30]]),step(view,[[2,20],[3,30]]),
                 step('ALTER VIEW sc_vone AS SELECT id,v FROM sc_vbase WHERE v>20'),
                 step(view,[[3,30]]),step('DROP VIEW sc_vone'),
                 step("SELECT COUNT(*) FROM information_schema.VIEWS WHERE TABLE_SCHEMA=DATABASE() "
                      "AND TABLE_NAME='sc_vone'",[[0]]),
                 step(view,error=1146),step(base,[[1,10],[2,20],[3,30]])],
                ['DROP VIEW IF EXISTS sc_vone','DROP TABLE sc_vbase'])


def indexes():
    steps = [step('CREATE TABLE sc_keys(id INT NOT NULL,a INT,b INT,c INT) ENGINE=InnoDB'),
             write('INSERT INTO sc_keys VALUES (1,10,20,30),(2,11,21,31)',2)]
    keys = [
        ('PRIMARY','PRIMARY KEY (id)','ALTER TABLE sc_keys DROP PRIMARY KEY',['id'],0),
        ('ix_u','UNIQUE ix_u (a)','DROP INDEX ix_u ON sc_keys',['a'],0),
        ('ix_b','INDEX ix_b (b)','DROP INDEX ix_b ON sc_keys',['b'],1),
        ('ix_pair','INDEX ix_pair (c,b)','ALTER TABLE sc_keys DROP INDEX ix_pair',['c','b'],1),
    ]
    read = 'SELECT id,a,b,c FROM sc_keys ORDER BY id,a'
    original = [[1,10,20,30],[2,11,21,31]]
    for name,add,drop,columns,nonunique in keys:
        meta = ("SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS "
                f"WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='{name}' ORDER BY SEQ_IN_INDEX")
        steps += [step('ALTER TABLE sc_keys ADD '+add),
                  step(meta,[[col,i,nonunique] for i,col in enumerate(columns,1)])]
        if not nonunique:
            values = '(1,12,22,32)' if name == 'PRIMARY' else '(3,10,22,32)'
            steps += [step('INSERT INTO sc_keys VALUES '+values,error=1062),step(read,original)]
        steps += [step(drop),step(meta,[]),step(read,original)]
    steps += [write('INSERT INTO sc_keys VALUES (1,10,22,32)',1),
              step('SELECT id,a,b,c FROM sc_keys ORDER BY id,b',[[1,10,20,30],[1,10,22,32],[2,11,21,31]])]
    return case('reg-check-keys','主键、唯一、普通和组合索引的增删',
                ['15.1-ALTER-TABLE','15.1-DROP-INDEX'],'alter-table drop-index',
                '每次添加后核索引列顺序和唯一性。主键和唯一索引验证冲突拒绝。'
                '分别使用 DROP INDEX 与 ALTER TABLE 删除，核元数据消失、原行保留和约束解除。',
                steps,['DROP TABLE sc_keys'])


def fulltext():
    return case('reg-check-ft-add','已有数据上添加全文索引',['15.1-ALTER-TABLE'],
                'alter-table fulltext-search',
                '向已有两行的表添加全文索引，核索引类型、列名、布尔检索的命中行和原始文本。',
                [step('CREATE TABLE sc_text(id INT PRIMARY KEY,body TEXT) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4'),
                 write("INSERT INTO sc_text VALUES (1,'orchard'),(2,'meadow')",2),
                 dict(step('ALTER TABLE sc_text ADD FULLTEXT ft_body(body)'),expect_warning_codes=[124]),
                 step("SELECT INDEX_TYPE,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() "
                      "AND TABLE_NAME='sc_text' AND INDEX_NAME='ft_body'",[['FULLTEXT','body']]),
                 step("SELECT id FROM sc_text WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id",[[1]]),
                 step('SELECT id,body FROM sc_text ORDER BY id',[[1,'orchard'],[2,'meadow']])],
                ['DROP TABLE sc_text'],conditions='使用默认全文解析器，orchard 在词长范围内且未被停用。')


def cases():
    return [dict(build(),checklist_ids=ids) for build,ids in (
        (lifecycle,[6,15,16,18,19,20,55]),(partition_types,[7,8,9,10]),(range_hash,[11]),
        (view_lifecycle,[28,30,31,32,33]),(indexes,[38,39,40,42,44,45,46,47,49,51]),(fulltext,[41]))]
