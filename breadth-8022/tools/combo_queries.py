"""Less common query forms with independent result, diagnostic and recovery checks."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def expressions():
    read = 'SELECT LAST_INSERT_ID(),NULL,2+3 FROM DUAL'
    return case('reg-rare-q-do','DO 表达式与 DUAL 会话读回',
                ['15.2-DO','15.2-DUAL'],'do select',
                '检查 DO 不返回行集但保留会话副作用。用带 DUAL 和省略 FROM 的投影互证，'
                '再检查空表达式列表被拒绝后的会话值。',[
        dict(step('DO NULL, LAST_INSERT_ID(7)'),expect_rows=None,expect_affected=0),
        step(read,[[7,None,5]]),step('SELECT LAST_INSERT_ID(),NULL,2+3',[[7,None,5]]),
        step('SELECT 1 FROM DUAL WHERE FALSE',[]),
        step('DO',error=1064),step(read,[[7,None,5]]),
        dict(step('DO LAST_INSERT_ID(0)'),expect_rows=None,expect_affected=0),
        step(read,[[0,None,5]])])


def assignments():
    read = 'SELECT id,a,b FROM sc_ins ORDER BY id'
    first = [[1,7,14]]
    both = first+[[2,9,4]]
    return case('reg-rare-q-set','SET 列间赋值与 DELAYED 写入诊断',
                ['15.2-INSERT-SET','15.2-INSERT-DELAYED'],'insert insert-delayed',
                '检查前列参与计算、默认值、DELAYED 兼容告警与事务可见性。'
                '严格模式缺列和重复键各自失败后核全表，最后回滚事务内的写入。',[
        step("SET SESSION sql_mode='STRICT_ALL_TABLES'"),
        step('CREATE TABLE sc_ins(id INT PRIMARY KEY,a INT NOT NULL,b INT DEFAULT 4) ENGINE=InnoDB'),
        dict(step('INSERT INTO sc_ins SET id=1,a=7,b=a*2'),expect_affected=1),step(read,first),
        step('START TRANSACTION'),
        dict(step('INSERT DELAYED INTO sc_ins SET id=2,a=9,b=DEFAULT'),expect_warning_codes=[3005],expect_affected=1),
        step(read,both),step('INSERT INTO sc_ins SET id=3',error=1364),step(read,both),
        step('INSERT INTO sc_ins SET id=2,a=0',error=1062),step(read,both),
        step('ROLLBACK'),step(read,first)],['DROP TABLE sc_ins'])


def into_vars():
    state = 'SELECT @i,@n'
    return case('reg-rare-q-into','SELECT INTO 行数边界与变量恢复',
                ['15.2-SELECT-INTO','15.2-TABLE'],'select-into table',
                '检查零行警告与变量保留、单行写入、列数不符和多行报错。'
                '多行错误后先核源表，再用 TABLE 的确定性首行覆盖会话变量。',[
        step('CREATE TABLE sc_into(id INT PRIMARY KEY,n INT) ENGINE=InnoDB'),
        step('INSERT INTO sc_into VALUES (1,10),(2,NULL)'),
        step('SET @i=-1,@n=-2'),
        dict(step('SELECT id,n INTO @i,@n FROM sc_into WHERE id=0'),expect_warning_codes=[1329]),
        step(state,[[-1,-2]]),step('SELECT id,n INTO @i,@n FROM sc_into WHERE id=1'),
        step(state,[[1,10]]),step('SELECT id,n INTO @i FROM sc_into WHERE id=2',error=1222),
        step(state,[[1,10]]),step('SELECT id,n INTO @i,@n FROM sc_into ORDER BY id',error=1172),
        step('TABLE sc_into ORDER BY id',[[1,10],[2,None]]),
        step('TABLE sc_into ORDER BY id DESC LIMIT 1 INTO @i,@n'),step(state,[[2,None]])],
        ['DROP TABLE sc_into'])


def row_subqueries():
    pair = '(SELECT id,n FROM sc_pair WHERE id=2)'
    read = 'SELECT id,n FROM sc_pair ORDER BY id'
    data = [[1,4],[2,None],[3,3]]
    return case('reg-rare-q-row','行子查询的空行、空值与多行错误',
                ['15.2-ROW-SUBQUERY'],'row-subqueries comparison-operators',
                '核字典序和普通等值、NULL 安全等值及空右集。用行子查询驱动更新，'
                '列数错误和多行错误分别检查无残留，再核正常更新与回滚。',[
        step('CREATE TABLE sc_pair(id INT PRIMARY KEY,n INT) ENGINE=InnoDB'),
        step('INSERT INTO sc_pair VALUES (1,4),(2,NULL),(3,3)'),
        step(f'SELECT id,(id,n)={pair},(id,n)<=>{pair},(id,n)>{pair} FROM sc_pair ORDER BY id',
             [[1,0,0,0],[2,None,1,None],[3,0,0,1]]),
        step('SELECT id FROM sc_pair WHERE (id,n)=(SELECT id,n FROM sc_pair WHERE id=9)',[]),
        step('CREATE TABLE sc_pairs_src LIKE sc_pair'),step('INSERT INTO sc_pairs_src SELECT * FROM sc_pair'),
        step('START TRANSACTION'),
        step('UPDATE sc_pair SET n=8 WHERE (id,n)=(SELECT id FROM sc_pairs_src WHERE id=1)',error=1241),
        step(read,data),
        step('UPDATE sc_pair SET n=8 WHERE (id,n)=(SELECT id,n FROM sc_pairs_src)',error=1242),
        step(read,data),
        dict(step('UPDATE sc_pair SET n=8 WHERE (id,n)=(SELECT id,n FROM sc_pairs_src WHERE id=1)'),expect_affected=1),
        step(read,[[1,8],[2,None],[3,3]]),step('ROLLBACK'),step(read,data)],
        ['DROP TABLE sc_pairs_src','DROP TABLE sc_pair'])


def sets():
    data = [[1,10],[2,20],[3,None]]
    read = 'TABLE sc_set ORDER BY id'
    left = '(TABLE sc_set ORDER BY id DESC LIMIT 2)'
    right = '(VALUES ROW(2,20),ROW(4,40))'
    return case('reg-rare-q-setops','括号分支、TABLE 和 VALUES 的集合分页',
                ['15.2-PARENTHESIZED-QUERY-EXPRESSIONS','15.2-SET-OPERATIONS','15.2-TABLE','15.2-VALUES'],
                'parenthesized-query-expressions set-operations table values',
                '在表分支倒序取两行，再与行构造器做并集。核重复次数、全局分页和零行边界。'
                '区分构造器列宽错误和并集两侧列宽错误，最后复查源表。',[
        step('CREATE TABLE sc_set(id INT PRIMARY KEY,n INT) ENGINE=InnoDB'),
        step('INSERT INTO sc_set VALUES (2,20),(3,NULL),(1,10)'),step(read,data),
        step('TABLE sc_set ORDER BY id LIMIT 0',[]),
        step('VALUES ROW(2,20),ROW(4,40) LIMIT 1 OFFSET 1',[[4,40]]),
        step('SELECT * FROM (VALUES ROW(2,20),ROW(4,40)) AS v ORDER BY column_0 DESC',[[4,40],[2,20]]),
        step(f'{left} UNION ALL {right} ORDER BY id',[[2,20],[2,20],[3,None],[4,40]]),
        step(f'{left} UNION {right} ORDER BY id',[[2,20],[3,None],[4,40]]),
        step(f'{left} UNION ALL {right} ORDER BY id LIMIT 2 OFFSET 1',[[2,20],[3,None]]),
        step('VALUES ROW(1,2),ROW(3)',error=1136),step('TABLE sc_set UNION VALUES ROW(0)',error=1222),
        step('(SELECT 1 INTO @a) INTO @b',error=3953),step(read,data)],
        ['DROP TABLE sc_set'])


def cases():
    return [expressions(),assignments(),into_vars(),row_subqueries(),sets()]
