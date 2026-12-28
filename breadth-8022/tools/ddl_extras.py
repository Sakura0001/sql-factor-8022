"""Independent 8.0.22 DDL regressions using disposable InnoDB objects."""
if __package__:
    from .simple_cases import case, step
    from .regression_cases import sessions, write
else:
    from simple_cases import case, step
    from regression_cases import sessions, write


def cascade():
    parents = 'SELECT id FROM sc_parent ORDER BY id'
    children = 'SELECT id,pid FROM sc_child ORDER BY id'
    audit = 'SELECT id FROM sc_deleted ORDER BY id'
    original = [[10,1],[11,1],[20,2]]
    return case('reg-cascade-trigger', '外键级联、子表触发器与回滚',
                ['15.1-FOREIGN-KEY','15.1-CREATE-TRIGGER','15.3-ROLLBACK'],
                'create-table-foreign-keys create-trigger commit',
                '改父键时检查两个子行。级联删除后子表日志应为空，直接删除相同子行则写入两条日志。'
                '两次回滚分别核父表、子表和日志。',
                [step('CREATE TABLE sc_parent(id INT PRIMARY KEY) ENGINE=InnoDB'),
                 step('CREATE TABLE sc_child(id INT PRIMARY KEY,pid INT NOT NULL,'
                      'CONSTRAINT sc_fk FOREIGN KEY(pid) REFERENCES sc_parent(id) '
                      'ON UPDATE CASCADE ON DELETE CASCADE) ENGINE=InnoDB'),
                 step('CREATE TABLE sc_deleted(id INT PRIMARY KEY) ENGINE=InnoDB'),
                 step('CREATE TRIGGER sc_log_child AFTER DELETE ON sc_child '
                      'FOR EACH ROW INSERT INTO sc_deleted VALUES (OLD.id)'),
                 write('INSERT INTO sc_parent VALUES (1),(2)',2),
                 write('INSERT INTO sc_child VALUES (10,1),(11,1),(20,2)',3),
                 step('INSERT INTO sc_child VALUES (30,3)',error=1452),
                 step(children,original),
                 step('START TRANSACTION'),
                 write('UPDATE sc_parent SET id=3 WHERE id=1',1),
                 step(parents,[[2],[3]]),step(children,[[10,3],[11,3],[20,2]]),
                 write('DELETE FROM sc_parent WHERE id=3',1),
                 step(parents,[[2]]),step(children,[[20,2]]),step(audit,[]),
                 step('ROLLBACK'),step(parents,[[1],[2]]),step(children,original),step(audit,[]),
                 step('START TRANSACTION'),
                 write('DELETE FROM sc_child WHERE pid=1',2),
                 step(children,[[20,2]]),step(audit,[[10],[11]]),
                 step('ROLLBACK'),step(parents,[[1],[2]]),step(children,original),step(audit,[])],
                ['DROP TRIGGER sc_log_child','DROP TABLE sc_deleted','DROP TABLE sc_child','DROP TABLE sc_parent'],
                conditions='会话启用 foreign_key_checks。', terms=['ON UPDATE CASCADE','ON DELETE CASCADE'])


def check_toggle():
    enabled = ("SELECT ENFORCED FROM information_schema.TABLE_CONSTRAINTS "
               "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_check' AND CONSTRAINT_NAME='sc_pos'")
    enforce = 'ALTER TABLE sc_check ALTER CHECK sc_pos ENFORCED'
    read = 'SELECT id,v FROM sc_check ORDER BY id'
    valid = [[1,1],[2,None],[3,3]]
    return case('reg-check-toggle','CHECK 三值与存量违规行',
                ['15.1-CHECK','15.1-ALTER-TABLE'],'create-table-check-constraints alter-table',
                '关闭约束后写入正数、NULL 和负数。启用失败时核对数据与约束状态，修复后再启用。'
                '批量写入中途失败须保留原行，NULL 对应 UNKNOWN 仍可通过。',
                [step('CREATE TABLE sc_check(id INT PRIMARY KEY,v INT,'
                      'CONSTRAINT sc_pos CHECK(v>0) NOT ENFORCED) ENGINE=InnoDB'),
                 step(enabled,[['NO']]),
                 write('INSERT INTO sc_check VALUES (1,1),(2,NULL),(3,-1)',3),
                 step(enforce,error=3819),step(enabled,[['NO']]),step(read,[[1,1],[2,None],[3,-1]]),
                 write('UPDATE sc_check SET v=3 WHERE id=3',1),
                 step(enforce),step(enabled,[['YES']]),
                 step('INSERT INTO sc_check VALUES (4,4),(5,0)',error=3819),step(read,valid),
                 step('UPDATE sc_check SET v=-1 WHERE id=1',error=3819),step(read,valid),
                 write('INSERT INTO sc_check VALUES (6,NULL)',1),step(read,valid+[[6,None]])],
                ['DROP TABLE sc_check'],terms=['ALTER CHECK','CHECK NOT ENFORCED'])


def generated_indexes():
    read = 'SELECT id,v,g FROM sc_expr ORDER BY id'
    before = [[1,-3,-6],[2,3,6],[3,None,None]]
    def lookup(g, absolute):
        return [step('SELECT id FROM sc_expr FORCE INDEX(sc_g) WHERE g=-6 ORDER BY id',g),
                step('SELECT id FROM sc_expr FORCE INDEX(sc_abs) WHERE ABS(v)=3 ORDER BY id',absolute)]
    return case('reg-expression-index','虚拟列和函数索引的更新与回滚',
                ['15.1-GENERATED-COLUMN','15.1-CREATE-INDEX','15.2-UPDATE'],
                'create-table-generated-columns create-table-secondary-indexes create-index',
                '分别核生成列名和函数键表达式。基列改值后检查旧键消失、新键命中，再回滚并核对原行与重复匹配。',
                [step('CREATE TABLE sc_expr(id INT PRIMARY KEY,v INT,g INT AS (v*2) VIRTUAL) ENGINE=InnoDB'),
                 write('INSERT INTO sc_expr(id,v) VALUES (1,-3),(2,3),(3,NULL)',3),
                 step('CREATE INDEX sc_g ON sc_expr(g)'),
                 step('CREATE INDEX sc_abs ON sc_expr((ABS(v)))'),
                 step("SELECT INDEX_NAME,COLUMN_NAME,EXPRESSION IS NOT NULL FROM information_schema.STATISTICS "
                      "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_expr' AND INDEX_NAME IN ('sc_g','sc_abs') "
                      "ORDER BY INDEX_NAME",[['sc_abs',None,1],['sc_g','g',0]]),
                 step(read,before),*lookup([[1]],[[1],[2]]),
                 step('START TRANSACTION'),write('UPDATE sc_expr SET v=-4 WHERE id=1',1),
                 step(read,[[1,-4,-8],[2,3,6],[3,None,None]]),*lookup([],[[2]]),
                 step('SELECT id FROM sc_expr FORCE INDEX(sc_g) WHERE g=-8',[[1]]),
                 step('SELECT id FROM sc_expr FORCE INDEX(sc_abs) WHERE ABS(v)=4',[[1]]),
                 step('ROLLBACK'),step(read,before),*lookup([[1]],[[1],[2]])],
                ['DROP TABLE sc_expr'],terms=['函数索引','虚拟列索引'])


def temporary_scope():
    read = 'SELECT id,v FROM sc_scope ORDER BY id'
    final = 'SELECT id,v,tag FROM sc_scope ORDER BY id'
    other = lambda sql, rows: dict(step(sql,rows),conn='B')
    c = sessions('temporary-scope','同名临时表的会话隔离与 DDL 隐式提交',
                 ['15.1-CREATE-TEMPORARY-TABLE','15.1-ALTER-TABLE','15.3-COMMIT','15.3-ROLLBACK'],
                 'A 建同名临时表遮蔽普通表。B 只看到已提交的普通行。回滚撤销两表的数据变更，临时表仍存在。'
                 '删除临时表后普通表重新可见。另以普通 ALTER TABLE 核对前序写入隐式提交。',
                 [step('CREATE TABLE sc_scope(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
                  write('INSERT INTO sc_scope VALUES (1,10)',1),
                  step('START TRANSACTION'),write('UPDATE sc_scope SET v=11 WHERE id=1',1),
                  step('CREATE TEMPORARY TABLE sc_scope(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
                  write('INSERT INTO sc_scope VALUES (2,20)',1),
                  step(read,[[2,20]]),other(read,[[1,10]]),
                  dict(step('ROLLBACK'),expect_warning_codes=[1751]),step(read,[]),other(read,[[1,10]]),
                  step('DROP TEMPORARY TABLE sc_scope'),step(read,[[1,10]]),
                  step('START TRANSACTION'),write('UPDATE sc_scope SET v=12 WHERE id=1',1),
                  other(read,[[1,10]]),
                  step('ALTER TABLE sc_scope ADD COLUMN tag INT NOT NULL DEFAULT 9'),
                  step('ROLLBACK'),step(final,[[1,12,9]]),other(final,[[1,12,9]])],
                 ['DROP TEMPORARY TABLE IF EXISTS sc_scope','DROP TABLE sc_scope'])
    c['manual_nodes'] = ['create-temporary-table','implicit-commit','alter-table','commit']
    c['search_terms'] = ['临时表遮蔽','DDL 隐式提交']
    return c


def cases():
    return [cascade(),check_toggle(),generated_indexes(),temporary_scope()]
