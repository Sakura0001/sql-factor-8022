"""DDL combinations on an isolated empty schema. Events remain disabled throughout."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def defaults():
    meta = ("SELECT DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA "
            "WHERE SCHEMA_NAME=DATABASE()")
    cols = ("SELECT TABLE_NAME,COLLATION_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=DATABASE() AND COLUMN_NAME='s' ORDER BY TABLE_NAME")
    return case('reg-rare-o-database','库默认排序规则切换与新旧表比较',
                ['15.1-ALTER-DATABASE','15.1-CREATE-TABLE'],'alter-database create-table',
                '在专用库内交替设置不区分大小写与二进制排序规则。错误的字符集组合须保留原默认值。恢复默认值后分别验证列元数据和等值匹配。',
                [step('ALTER DATABASE DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci'),
                 step('CREATE TABLE sc_before(s VARCHAR(8)) ENGINE=InnoDB'),
                 step("INSERT INTO sc_before VALUES ('Ab')"),
                 step('ALTER DATABASE DEFAULT COLLATE utf8mb4_bin'),
                 step(meta,[['utf8mb4_bin']]),
                 step('ALTER DATABASE CHARACTER SET latin1 COLLATE utf8mb4_bin',error=1253),
                 step(meta,[['utf8mb4_bin']]),
                 step('CREATE TABLE sc_after(s VARCHAR(8)) ENGINE=InnoDB'),
                 step('INSERT INTO sc_after SELECT s FROM sc_before'),
                 step('ALTER DATABASE DEFAULT COLLATE utf8mb4_0900_ai_ci'),
                 step(meta,[['utf8mb4_0900_ai_ci']]),
                 step(cols,[['sc_after','utf8mb4_bin'],['sc_before','utf8mb4_0900_ai_ci']]),
                 step("SELECT (SELECT COUNT(*) FROM sc_before WHERE s='ab'),"
                      "(SELECT COUNT(*) FROM sc_after WHERE s='ab')",[[1,0]])],
                ['DROP TABLE IF EXISTS sc_after','DROP TABLE IF EXISTS sc_before'],
                conditions='仅对本例独占、可丢弃的空测试库修改默认值。初始库排序规则为 utf8mb4_0900_ai_ci。')


def events():
    meta = ("SELECT EVENT_NAME,STATUS,EVENT_TYPE,EVENT_COMMENT,LAST_EXECUTED IS NULL "
            "FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() ORDER BY EVENT_NAME")
    create = ("CREATE EVENT sc_once ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 DAY "
              "ON COMPLETION PRESERVE DISABLE COMMENT 'one' DO SET @sc_unused=1")
    a = ['sc_once','DISABLED','ONE TIME','one',1]
    b = ['sc_repeat','DISABLED','RECURRING','two',1]
    return case('reg-rare-o-events','禁用事件的重名冲突、调度类型转换及删除',
                ['15.1-CREATE-EVENT','15.1-ALTER-EVENT','15.1-DROP-EVENT'],
                'create-event alter-event drop-event information-schema-events-table',
                '所有事件从创建到删除均禁用，开始时间在未来。对比重复创建和改为另一已占用名称的 1537 与原地同名的 1551，释放目标名后改名并改周期，再核重复删除。只核目录。',
                [step(create),step(create,error=1537),step('ALTER EVENT sc_once RENAME TO sc_once DISABLE',error=1551),step(meta,[a]),
                 step("CREATE EVENT sc_repeat ON SCHEDULE EVERY 1 DAY STARTS CURRENT_TIMESTAMP + INTERVAL 1 DAY "
                      "DISABLE COMMENT 'two' DO SET @sc_unused=2"),
                 step('ALTER EVENT sc_once RENAME TO sc_repeat DISABLE',error=1537),step(meta,[a,b]),
                 step('DROP EVENT sc_repeat'),step(meta,[a]),
                 step("ALTER EVENT sc_once ON SCHEDULE EVERY 2 HOUR STARTS CURRENT_TIMESTAMP + INTERVAL 1 DAY "
                      "RENAME TO sc_repeat DISABLE COMMENT 'merged'"),
                 step(meta,[['sc_repeat','DISABLED','RECURRING','merged',1]]),
                 step("SELECT INTERVAL_VALUE,INTERVAL_FIELD,EXECUTE_AT IS NULL FROM information_schema.EVENTS "
                      "WHERE EVENT_SCHEMA=DATABASE() AND EVENT_NAME='sc_repeat'",[['2','HOUR',1]]),
                 step('DROP EVENT sc_once',error=1539),step('DROP EVENT sc_repeat'),
                 step('DROP EVENT sc_repeat',error=1539),step(meta,[])],
                ['DROP EVENT IF EXISTS sc_repeat','DROP EVENT IF EXISTS sc_once'])


def routines():
    meta = ("SELECT ROUTINE_COMMENT,SQL_DATA_ACCESS,IS_DETERMINISTIC FROM information_schema.ROUTINES "
            "WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_NAME='sc_scalar'")
    read = 'SELECT sc_scalar(-2),sc_scalar(NULL)'
    changed = [['next','READS SQL DATA','YES']]
    return case('reg-rare-o-routine','修改函数特征、拒绝替换函数体与事务边界',
                ['15.1-ALTER-FUNCTION','15.1-CREATE-FUNCTION-STORED','15.3-ROLLBACK'],
                'alter-function create-procedure implicit-commit',
                '先写事务标记再修改函数注释和数据访问特征。回滚后检查标记与计算结果，再单独拒绝修改函数体，确认定义与调用保持一致。',
                [step('CREATE TABLE sc_marker(id INT PRIMARY KEY) ENGINE=InnoDB'),
                 step("CREATE FUNCTION sc_scalar(i INT) RETURNS INT DETERMINISTIC NO SQL COMMENT 'first' RETURN i*3"),
                 step(meta,[['first','NO SQL','YES']]),step(read,[[-6,None]]),
                 step('START TRANSACTION'),step('INSERT INTO sc_marker VALUES (1)'),
                 step("ALTER FUNCTION sc_scalar READS SQL DATA COMMENT 'next'"),step('ROLLBACK'),
                 step('SELECT id FROM sc_marker',[[1]]),step(meta,changed),
                 step('ALTER FUNCTION sc_scalar RETURN 0',error=1064),step(meta,changed),step(read,[[-6,None]])],
                ['DROP FUNCTION IF EXISTS sc_scalar','DROP TABLE IF EXISTS sc_marker'])


def copies():
    shape = ("SELECT TABLE_NAME,COLUMN_NAME,COLUMN_KEY,EXTRA FROM information_schema.COLUMNS "
             "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_like','sc_copy') "
             "ORDER BY TABLE_NAME,ORDINAL_POSITION")
    expected = [['sc_copy','id','',''],['sc_copy','v','',''],['sc_copy','g','',''],
                ['sc_like','id','PRI','auto_increment'],['sc_like','v','',''],['sc_like','g','','STORED GENERATED']]
    return case('reg-rare-o-copy','LIKE、查询建表与截断的约束和行值差异',
                ['15.1-CREATE-TABLE-LIKE','15.1-CREATE-TABLE-SELECT','15.1-TRUNCATE-TABLE',
                 '15.1-GENERATED-COLUMN','15.1-CHECK','15.1-AUTO-INCREMENT'],
                'create-table-like create-table-select truncate-table implicit-commit',
                '同源两种复制方式分别核主键、自增、检查约束及存储生成列。查询建表中途唯一冲突不留目标表。截断后回滚，核另一表的提交标记与生成列再次计算。',
                [step('CREATE TABLE sc_src(id INT AUTO_INCREMENT PRIMARY KEY,v INT CHECK(v>0),'
                      'g INT AS (v*2) STORED) ENGINE=InnoDB'),
                 step('INSERT INTO sc_src(v) VALUES (4),(4)'),
                 step('CREATE TABLE sc_like LIKE sc_src'),
                 step('CREATE TABLE sc_copy AS SELECT id,v,g FROM sc_src'),
                 step(shape,expected),step('SELECT * FROM sc_like',[]),
                 step('SELECT * FROM sc_copy ORDER BY id',[[1,4,8],[2,4,8]]),
                 step('CREATE TABLE sc_bad(v INT UNIQUE) AS SELECT v FROM sc_src',error=1062),
                 step("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_bad'",[[0]]),
                 step('INSERT INTO sc_like(id,v) VALUES (7,-1)',error=3819),step('SELECT * FROM sc_like',[]),
                 step('INSERT INTO sc_like(id,v) VALUES (7,3)'),step('SELECT * FROM sc_like',[[7,3,6]]),
                 step('START TRANSACTION'),step('UPDATE sc_copy SET v=-1 WHERE id=1'),
                 step('TRUNCATE TABLE sc_like'),step('ROLLBACK'),step('SELECT * FROM sc_like',[]),
                 step('SELECT * FROM sc_copy ORDER BY id',[[1,-1,8],[2,4,8]]),
                 step('INSERT INTO sc_like(v) VALUES (5)'),step('SELECT * FROM sc_like',[[1,5,10]]),
                 step(shape,expected),step('SELECT * FROM sc_src ORDER BY id',[[1,4,8],[2,4,8]])],
                ['DROP TABLE IF EXISTS sc_bad','DROP TABLE IF EXISTS sc_copy',
                 'DROP TABLE IF EXISTS sc_like','DROP TABLE IF EXISTS sc_src'])


def cases():
    return [defaults(),events(),routines(),copies()]
