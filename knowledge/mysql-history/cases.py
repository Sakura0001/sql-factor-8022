"""Original, small SQL controls derived from historical MySQL issue families."""
import itertools
import json


def s(sql, rows=None, err=0, conn='A', warnings=None):
    d = dict(sql=sql, expect_errno=err, conn=conn)
    if rows is not None:
        d['expect_rows'] = rows
    if warnings is not None:
        d['expect_warning_codes'] = warnings
    return d


def case(key, refs, steps, cleanup='DROP TABLE IF EXISTS t'):
    return dict(case_id=key, factors=refs.split(), target='8.0.22',
                conditions='独立测试库，InnoDB，utf8mb4，自动提交，显式事务和会话见步骤',
                steps=[s(x) if isinstance(x, str) else x for x in steps],
                cleanup=cleanup.split(';') if cleanup else [])


def ids(values):
    return [[x] for x in values]


def keydef(shape, kind='UNSIGNED'):
    expr = f"(CAST(j->'$.a' AS {kind} ARRAY))"
    return dict(solo=expr, first='tenant,' + expr, last=expr + ',tenant')[shape]


BASE = "CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON"
DOC = "j->'$.a'"
INIT = """INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}')"""
READ = "SELECT id,tenant,CAST(j->'$.a' AS CHAR) FROM t IGNORE INDEX(um) ORDER BY id"
OLD = [[1, 7, '[1, 2]'], [2, 7, '[4, 5]']]


def mvi_table(shape, kind='UNSIGNED', unique=True):
    prefix = 'UNIQUE ' if unique else ''
    return f"{BASE}, {prefix}KEY um({keydef(shape,kind)})) ENGINE=InnoDB"


def probe(element, owners):
    return [s(f"SELECT id FROM t {hint} INDEX(um) WHERE {element} MEMBER OF ({DOC}) ORDER BY id",
              ids(owners)) for hint in ['IGNORE', 'FORCE']]


def mvi_writes():
    for shape, ddl, op, outcome in itertools.product(
            ['solo', 'first', 'last'], ['none', 'force', 'secondary'],
            ['collision', 'repeat', 'append', 'move', 'reuse', 'ignore', 'other', 'remove'],
            ['commit', 'savepoint', 'abort']):
        steps = [mvi_table(shape), INIT]
        if ddl == 'force':
            steps.append("ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE")
        if ddl == 'secondary':
            steps.append("ALTER TABLE t ADD INDEX it(tenant), ALGORITHM=INPLACE, LOCK=NONE")
        steps += ['START TRANSACTION', 'SAVEPOINT before_write']
        fresh = OLD.copy()
        extra = ' M02' if ddl != 'none' else ''
        if op in ('collision', 'other'):
            tenant = 7 if op == 'collision' else 8
            allowed = shape != 'solo' and tenant == 8
            steps.append(s(f"""INSERT INTO t VALUES(3,{tenant},'{{"a":[3,2]}}')""", err=0 if allowed else 1062))
            if allowed:
                fresh.append([3, tenant, '[3, 2]'])
        elif op == 'repeat':
            steps.append("""INSERT INTO t VALUES(3,7,'{"a":[3,3]}')""")
            fresh.append([3, 7, '[3, 3]'])
        elif op == 'append':
            steps.append(s("UPDATE t SET j=JSON_ARRAY_APPEND(j,'$.a',2) WHERE id=2", err=1062))
        elif op == 'move':
            steps += ["UPDATE t SET j=JSON_REMOVE(j,'$.a[1]') WHERE id=1",
                      "UPDATE t SET j=JSON_SET(j,'$.a[0]',2) WHERE id=2"]
            fresh = [[1, 7, '[1]'], [2, 7, '[2, 5]']]
        elif op == 'reuse':
            steps += ["DELETE FROM t WHERE id=1", """INSERT INTO t VALUES(3,7,'{"a":[2,3]}')"""]
            fresh = [OLD[1], [3, 7, '[2, 3]']]
        elif op == 'ignore':
            steps.append(s("""INSERT IGNORE INTO t VALUES(3,7,'{"a":[3,2]}'),(4,7,'{"a":[6]}')""",
                           warnings=[1062]))
            fresh.append([4, 7, '[6]'])
        elif op == 'remove':
            steps.append("UPDATE t SET j=JSON_SET(j,'$.a',JSON_ARRAY()) WHERE id=1")
            fresh[0] = [1, 7, '[]']
        steps.append(s(READ, fresh))
        steps.extend(dict(commit=['COMMIT'], savepoint=['ROLLBACK TO SAVEPOINT before_write', 'COMMIT'],
                          abort=['ROLLBACK'])[outcome])
        final = fresh if outcome == 'commit' else OLD
        steps.append(s(READ, final, conn='B'))
        for x in (2, 3):
            steps += probe(x, [i for i, _, a in final if x in json.loads(a)])
        yield case(f"write-{shape}-{ddl}-{op}-{outcome}", 'M01 M03'+extra, steps)


def mvi_build():
    for shape, api, algo, state in itertools.product(
            ['solo', 'first', 'last'], ['alter', 'create'], ['default', 'copy', 'online'],
            ['overlap', 'cross', 'repeated', 'empty', 'missing', 'sqlnull']):
        u = keydef(shape)
        clause = f'ALTER TABLE t ADD UNIQUE KEY um({u})' if api == 'alter' else f'CREATE UNIQUE INDEX um ON t({u})'
        suffix = dict(default='', copy='ALGORITHM=COPY', online='ALGORITHM=INPLACE LOCK=NONE')[algo]
        if api == 'alter' and suffix:
            suffix = ', ' + suffix.replace(' LOCK', ', LOCK')
        tenant = 9 if state == 'cross' else 7
        doc = dict(overlap='\'{"a":[2,3]}\'', cross='\'{"a":[3,2]}\'', repeated='\'{"a":[3,3]}\'',
                   empty='\'{"a":[]}\'', missing="'{}'", sqlnull='NULL')[state]
        err = 1846 if algo == 'online' else 1062 if state == 'overlap' or (
            state == 'cross' and shape == 'solo') else 0
        sql = "SELECT COUNT(DISTINCT index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t' AND index_name='um'"
        steps = [BASE + ') ENGINE=InnoDB', INIT, f'INSERT INTO t VALUES(3,{tenant},{doc})',
                 s((clause + ' ' + suffix).strip(), err=err), s(sql, [[int(not err)]]),
                 s('SELECT id FROM t ORDER BY id', ids([1, 2, 3]))]
        if err:
            steps += ['DELETE FROM t WHERE id=3', clause, s(sql, [[1]])]
        steps += [s("""INSERT INTO t VALUES(4,7,'{"a":[8,1]}')""", err=1062)] + probe(1, [1])
        yield case(f'build-{shape}-{api}-{algo}-{state}', 'M01 M04', steps)


def mvi_reads():
    for shape, unique, path in itertools.product(['first', 'last', 'solo'], [True, False], ['empty', 'absent', 'null']):
        doc = dict(empty='\'{"a":[]}\'', absent="'{}'", null='NULL')[path]
        query = 'SELECT id FROM t {} WHERE tenant=7 ORDER BY id'
        steps = [mvi_table(shape, unique=unique), INIT, f'INSERT INTO t VALUES(3,7,{doc})',
                 s(query.format('IGNORE INDEX(um)'), ids([1, 2, 3])),
                 'EXPLAIN ' + query.format('FORCE INDEX(um)'), s(query.format('FORCE INDEX(um)'), ids([1, 2, 3]))]
        yield case(f'prefix-{shape}-{int(unique)}-{path}', 'M05', steps)

    for shape, unique, func, order, limit in itertools.product(
            ['solo', 'first'], [True, False], ['member', 'contains', 'overlaps'], ['ASC', 'DESC'], [1, 4, 99]):
        pred = dict(member=f"2 MEMBER OF ({DOC})", contains=f"JSON_CONTAINS({DOC},'2')",
                    overlaps=f"JSON_OVERLAPS({DOC},'[2,4]')")[func]
        indexes = [1, 2] if func == 'overlaps' else [1]
        if not unique:
            indexes += [3, 5]
        args = 'UNIQUE ' if unique else ''
        add = f'ALTER TABLE t ADD {args}INDEX um({keydef(shape)})'
        data = """INSERT INTO t VALUES(4,7,'{"a":[]}'),(6,8,'{"a":[6]}')"""
        steps = [BASE + ') ENGINE=InnoDB', INIT, data]
        if not unique:
            steps.append("""INSERT INTO t VALUES(3,7,'{"a":[2,2]}'),(5,7,'{"a":[2,4]}')""")
        tail = f' WHERE tenant=7 AND {pred}'
        page = f' ORDER BY id {order} LIMIT {limit}'
        query = 'SELECT id FROM t {}' + tail + page
        rows = ids(sorted(indexes, reverse=order == 'DESC')[:limit])
        steps += [s(query.format(''), rows), add, 'EXPLAIN ' + query.format('FORCE INDEX(um)')]
        for hint in ['IGNORE INDEX(um)', 'FORCE INDEX(um)']:
            steps += [s(query.format(hint), rows), s('SELECT COUNT(*) FROM t '+hint+tail, [[len(indexes)]]),
                      s('SELECT tenant,COUNT(*) FROM t '+hint+tail+' GROUP BY tenant', [[7, len(indexes)]])]
        yield case(f'page-{shape}-{int(unique)}-{func}-{order}-{limit}', 'M06 M07 M08', steps)

    for kind, func, op in itertools.product(['SIGNED', 'UNSIGNED'], ['member', 'contains', 'overlaps'], ['and', 'or', 'ps', 'view']):
        def pred(x):
            return dict(member=f"{x} MEMBER OF ({DOC})", contains=f"JSON_CONTAINS({DOC},JSON_ARRAY({x}))",
                        overlaps=f"JSON_OVERLAPS({DOC},JSON_ARRAY({x}))")[func]
        steps = [mvi_table('solo', kind), INIT]
        cleanup = 'DROP TABLE IF EXISTS t'
        if op == 'ps':
            steps += [f"PREPARE p FROM 'SELECT id FROM t WHERE {pred('?').replace(chr(39),chr(39)*2)} ORDER BY id'"]
            for i, expected in [(2, [1]), (4, [2]), (3, [])]:
                steps += [f'SET @x={i}', s('EXECUTE p USING @x', ids(expected))]
            steps.append('DEALLOCATE PREPARE p')
        elif op == 'view':
            steps += [f'CREATE VIEW v AS SELECT id FROM t WHERE {pred(2)}', s('SELECT * FROM v', [[1]])]
            cleanup = 'DROP VIEW IF EXISTS v;' + cleanup
        else:
            cond = pred(1) + ' ' + op.upper() + ' ' + pred(2 if op == 'and' else 4)
            for hint in ['IGNORE', 'FORCE']:
                steps += [f'EXPLAIN SELECT id FROM t {hint} INDEX(um) WHERE {cond} ORDER BY id', s(f'SELECT id FROM t {hint} INDEX(um) WHERE {cond} ORDER BY id',
                            ids([1] if op == 'and' else [1, 2]))]
        yield case(f'bool-{kind}-{func}-{op}', 'M09', steps, cleanup)


def designs():
    yield from mvi_writes()
    yield from mvi_build()
    yield from mvi_reads()
    yield from mvi_boundaries()
    yield from schema()
    yield from relational()
    yield from writes_and_locks()
    yield from extra()
    yield from targeted()


def mvi_boundaries():
    for kind, pair in itertools.product(['SIGNED', 'UNSIGNED'], ['2,6', '6,2', '2,5', '5,2']):
        # Two owners can trigger a rejection. Validate atomicity under either outcome.
        owners = '2' if '5' in pair else '1'
        q = f"""REPLACE INTO t VALUES(3,7,'{{"a":[{pair}]}}')"""
        after = '3' if owners == '2' else '2,3'
        steps = [mvi_table('solo', kind), INIT, 'SET @e=0',
                 f'CREATE PROCEDURE p() BEGIN DECLARE CONTINUE HANDLER FOR 1062 SET @e=1062; DECLARE CONTINUE HANDLER FOR 1032 SET @e=1032; {q}; END',
                 'CALL p()', 'SELECT @e', READ,
                 s(f"SELECT GROUP_CONCAT(id ORDER BY id)=IF(@e=0,'{after}','1,2') FROM t IGNORE INDEX(um)", [[1]]),
                 s(f"SELECT id=IF(@e=0,3,1) FROM t FORCE INDEX(um) WHERE 2 MEMBER OF ({DOC})", [[1]]),
                 s(f"SELECT id=IF(@e=0 AND {owners}=2,3,2) FROM t FORCE INDEX(um) WHERE 5 MEMBER OF ({DOC})", [[1]]),
                 s("SELECT @e IN (0,1062)", [[1]])]
        yield case(f"replace-{kind}-{pair.replace(',', '-')}", 'M10', steps,
                   'DROP PROCEDURE IF EXISTS p;DROP TABLE IF EXISTS t')
    for shape, unique, hint in itertools.product(['first', 'last', 'solo'], [True, False], ['', 'FORCE INDEX(um)']):
        setup = [mvi_table(shape, unique=unique), INIT, """INSERT INTO t VALUES (3,7,'{"a":[]}')"""]
        for what, select, rows in [('count', 'COUNT(*)', [[3]]), ('rows', 'id', ids([1, 2, 3]))]:
            q = f'SELECT {select} FROM t {{}} WHERE tenant=7' + (' ORDER BY id' if what == 'rows' else '')
            steps = setup + [s(q.format('IGNORE INDEX(um)'), rows), 'EXPLAIN '+q.format(hint), s(q.format(hint), rows)]
            yield case(f"natural-{shape}-{int(unique)}-{hint[:1] or 'auto'}-{what}", 'M05 M07', steps)
    for kind, val, op in itertools.product(['SIGNED', 'UNSIGNED'], ['1', '"1"', '1.5'], ['member', 'contains', 'delete']):
        n = 2 if val == '1.5' else 1
        expr = f"JSON_CONTAINS({DOC},'{n}')" if op == 'contains' else f"{n} MEMBER OF ({DOC})"
        rows = [[1]] if val == '1' else []
        steps = [mvi_table('solo', kind, False), f"""INSERT INTO t VALUES (1,7,'{{"a":[{val}]}}')""",
                 s(f'SELECT id FROM t IGNORE INDEX(um) WHERE {expr}', rows)]
        q = f'SELECT id FROM t FORCE INDEX(um) WHERE {expr}'
        steps += ['EXPLAIN '+q]
        if op == 'delete':
            steps += ['START TRANSACTION', f'EXPLAIN DELETE FROM t WHERE {expr}', f'DELETE FROM t WHERE {expr}',
                      'SELECT id FROM t', 'SELECT COUNT(*) INTO @left_n FROM t', 'ROLLBACK',
                      s('SELECT id FROM t', [[1]]), s('SELECT @left_n', [[0 if rows else 1]])]
        else:
            steps.append(s(q, rows))
        yield case(f"coerce-{kind}-{dict(zip(['1',chr(34)+'1'+chr(34),'1.5'],['num','str','frac']))[val]}-{op}", 'M11', steps)
    for kind, storage in itertools.product(['SIGNED', 'UNSIGNED'], ['VIRTUAL', 'STORED']):
        q = 'SELECT id FROM t {} INDEX(um) WHERE 1 MEMBER OF (g) ORDER BY id'
        yield case(f'jsoncolumn-{kind}-{storage}', 'M12', [
            f"CREATE TABLE t(id INT PRIMARY KEY,j JSON,g JSON GENERATED ALWAYS AS ({DOC}) {storage},KEY um((CAST(g AS {kind} ARRAY))))",
            """INSERT INTO t(id,j) VALUES(1,'{"a":[1]}'),(2,'{"a":[]}')""", s(q.format('IGNORE'), [[1]]),
            "UPDATE t SET j=JSON_ARRAY_APPEND(j,'$.a',1) WHERE id=2", s(q.format('FORCE'), [[1], [2]])])
    for path in ['$', '$[*]']:
        for a, result in [('[]', '[]' if path == '$' else None), ('[1]', '[1]'), ('[1,2]', '[1, 2]')]:
            yield case(f"path-{'root' if path=='$' else 'all'}-{len(a)}", 'M13', [
                f"CREATE TABLE t(id INT PRIMARY KEY,j JSON,KEY um((CAST(j->'{path}' AS UNSIGNED ARRAY))))",
                f"INSERT INTO t VALUES(1,'{a}')", s(f"SELECT CAST(j->'{path}' AS CHAR) FROM t", [[result]]),
                s(f"SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'{path}')", [] if a == '[]' else [[1]])])
    for source in ['literal', 'outer', 'scalar', 'var']:
        operand = dict(literal='2', outer='b.x', scalar='(SELECT MAX(x) FROM b)', var='@x')[source]
        q = 'SELECT t.id FROM t' + (',b' if source == 'outer' else '') + f' WHERE {operand} MEMBER OF ({DOC})'
        yield case('operand-'+source, 'M14', [mvi_table('solo'), INIT, 'CREATE TABLE b(x INT)',
                   'INSERT INTO b VALUES(2)', 'SET @x=2', 'EXPLAIN '+q, s(q, [[1]])], 'DROP TABLE IF EXISTS t,b')


def schema():
    for storage, expr, mode, hidden in itertools.product(
            ['VIRTUAL', 'STORED'], ['ABS(x)', 'IFNULL(x,0)', 'x DIV 10'], ['insert', 'update', 'ignore'], [True, False]):
        x = -11 if expr == 'ABS(x)' else 11 if expr == 'IFNULL(x,0)' else 19
        exp = 1 if 'DIV' in expr else 11
        create = f'CREATE TABLE t(id INT PRIMARY KEY,x INT,g INT GENERATED ALWAYS AS ({expr}) {storage}, UNIQUE KEY ug(g)' + (' INVISIBLE' if hidden else '') + ')'
        stmt = dict(insert=f'INSERT INTO t(id,x) VALUES(3,{x})', update=f'UPDATE t SET x={x} WHERE id=2',
                    ignore=f'UPDATE IGNORE t SET x={x} WHERE id=2')[mode]
        steps = [create, 'INSERT INTO t(id,x) VALUES(1,11),(2,32)',
                 s(stmt, err=0 if mode == 'ignore' else 1062, warnings=[1062] if mode == 'ignore' else None),
                 "SET optimizer_switch='use_invisible_indexes=on'",
                 s(f'SELECT id FROM t FORCE INDEX(ug) WHERE g={exp}', [[1]]),
                 'UPDATE t SET x=NULL WHERE id=1', f'INSERT INTO t(id,x) VALUES(3,{x})',
                 s(f'SELECT id FROM t FORCE INDEX(ug) WHERE g={exp}', [[3]]),
                 s(f'SELECT id FROM t IGNORE INDEX(ug) WHERE {expr}={exp}', [[3]])]
        yield case(f'gen-{storage}-{expr.split("(")[0].replace(" ","")}-{mode}-{int(hidden)}', 'D01'+(' D02' if hidden else ''), steps)
    for kind in ['VIRTUAL', 'STORED']:
        yield case('def-'+kind, 'D03', [
            f'CREATE TABLE t(id INT PRIMARY KEY,x INT NOT NULL DEFAULT 9,g INT AS (DEFAULT(x)) {kind},KEY ig(g))',
            'INSERT INTO t(id) VALUES(1)', 'ALTER TABLE t MODIFY x INT NULL DEFAULT 3',
            'INSERT INTO t(id) VALUES(2)', s('SELECT id,x,g FROM t ORDER BY id', [[1, 9, 3], [2, 3, 3]]),
            s('SELECT id FROM t FORCE INDEX(ig) WHERE g=3 ORDER BY id', ids([1, 2]))])
    for expr in ['ABS(x)', 'IFNULL(x,0)']:
        yield case('rename-'+expr[:2], 'D04', [
            f'CREATE TABLE t(id INT PRIMARY KEY,x INT,UNIQUE KEY u(({expr})),KEY k(x))',
            'INSERT INTO t VALUES(1,5)', s('ALTER TABLE t RENAME INDEX u TO k', err=1061),
            'ALTER TABLE t RENAME INDEX u TO ux', s('INSERT INTO t VALUES(2,5)', err=1062),
            s(f'SELECT id FROM t FORCE INDEX(ux) WHERE {expr}=5', [[1]])])
    for collation, witness, prefix in itertools.product(['utf8mb4_bin', 'utf8mb4_0900_ai_ci'],
                                                       ['a', 'Á', 'A ', 'AX'], [1, 8]):
        same = (witness == 'A ' and (prefix == 1 or collation == 'utf8mb4_bin')) or (
            witness in ('a', 'Á') and collation.endswith('_ci')) or (witness == 'AX' and prefix == 1)
        origin = 'utf8mb4_bin' if collation.endswith('_ci') else 'utf8mb4_0900_ai_ci'
        yield case(f"coll-{collation}-{witness.encode().hex()}-{prefix}", 'D05 D06', [
            f'CREATE TABLE t(id INT PRIMARY KEY,v VARCHAR(24) COLLATE {origin}, UNIQUE KEY u(v({prefix})))',
            "INSERT INTO t VALUES(1,'A')", f"ALTER TABLE t MODIFY v VARCHAR(24) COLLATE {collation}",
            s(f"INSERT INTO t VALUES(2,'{witness}')", err=1062 if same else 0),
            s("SELECT sub_part FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t' AND index_name='u'", [[prefix]]),
            s('SELECT id FROM t ORDER BY id', ids([1] if same else [1, 2]))])
    for col in ['utf8mb4_bin', 'utf8mb4_0900_ai_ci']:
        expr = f"(CAST(j->>'$.s' AS CHAR(8) CHARACTER SET utf8mb4) COLLATE {col})"
        q = f"SELECT id FROM t {{}} WHERE {expr}='a' ORDER BY id"
        rows = ids([2] if col.endswith('bin') else [1, 2])
        yield case('jcoll-'+col, 'D07', ["CREATE TABLE t(id INT PRIMARY KEY,j JSON)",
                   """INSERT INTO t VALUES(1,'{"s":"A"}'),(2,'{"s":"a"}')""", s(q.format(''), rows),
                   f'CREATE INDEX ix ON t(({expr}))', s(q.format('FORCE INDEX(ix)'), rows)])
    for action in ['CASCADE', 'SET NULL', 'RESTRICT']:
        yield case('fk-'+action.replace(' ', ''), 'D08', [
            'CREATE TABLE p(id INT PRIMARY KEY)', 'INSERT INTO p VALUES(1)',
            f'CREATE TABLE t(id INT PRIMARY KEY,x INT,KEY k(x),CONSTRAINT fk FOREIGN KEY(x) REFERENCES p(id) ON DELETE {action})',
            'INSERT INTO t VALUES(1,1)', s('ALTER TABLE t DROP INDEX k, ALGORITHM=INPLACE', err=1553),
            'RENAME TABLE p TO b', s('INSERT INTO t VALUES (2,2)', err=1452),
            s('DELETE FROM b WHERE id=1', err=1451 if action == 'RESTRICT' else 0),
            s('SELECT id,x FROM t', [] if action == 'CASCADE' else [[1, None if action == 'SET NULL' else 1]])],
            'DROP TABLE IF EXISTS t;DROP TABLE IF EXISTS b,p')
    for part in ['RANGE', 'LIST']:
        spec = ('p0 VALUES LESS THAN (10),PARTITION p1 VALUES LESS THAN MAXVALUE' if part == 'RANGE'
                else 'p0 VALUES IN(1,2),PARTITION p1 VALUES IN(11,12)')
        for val in [2, 12]:
            yield case(f'exchange-{part}-{val}', 'D09', [
                f'CREATE TABLE t(id INT PRIMARY KEY,x INT,UNIQUE KEY u(x,id)) PARTITION BY {part}(id)(PARTITION {spec})',
                'CREATE TABLE b(id INT PRIMARY KEY,x INT,UNIQUE KEY u(x,id))',
                'INSERT INTO t VALUES(1,8),(11,9)', f'INSERT INTO b VALUES({val},7)',
                s('ALTER TABLE t EXCHANGE PARTITION p0 WITH TABLE b WITH VALIDATION', err=0 if val == 2 else 1737),
                s('SELECT id FROM t FORCE INDEX(u) ORDER BY id', ids([2 if val == 2 else 1, 11])),
                s('SELECT id FROM b', [[1 if val == 2 else 12]])], 'DROP TABLE IF EXISTS t,b')
    for direction in ['ASC', 'DESC']:
        for op in ['>', '>=', '<', '<=']:
            val = {'>':[4], '>=':[3,4], '<':[1,2], '<=':[1,2,3]}[op]
            q = f'SELECT id FROM t {{}} WHERE a=1 AND id{op}3 ORDER BY a,id {direction} LIMIT 2'
            rows = ids(sorted(val, reverse=direction == 'DESC')[:2])
            yield case(f"sort-{direction}-{op.encode().hex()}", 'D10', [
                'CREATE TABLE t(id INT PRIMARY KEY,a INT,KEY k(a,id DESC))',
                'INSERT INTO t VALUES(1,1),(2,1),(3,1),(4,1),(5,2)',
                'EXPLAIN '+q.format('FORCE INDEX(k)'), s(q.format('IGNORE INDEX(k)'), rows),
                s(q.format('FORCE INDEX(k)'), rows)])
    for hint in ['on', 'off']:
        yield case('skip-'+hint, 'D11', ['CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT,KEY k(a,b))',
            'INSERT INTO t VALUES(1,1,1),(2,1,9),(3,2,2),(4,2,8),(5,3,3),(6,3,7)',
            f"SET optimizer_switch='skip_scan={hint}'",
            'EXPLAIN SELECT a,b FROM t FORCE INDEX(k) WHERE b BETWEEN 2 AND 8 ORDER BY a DESC,b DESC',
            s('SELECT a,b FROM t FORCE INDEX(k) WHERE b BETWEEN 2 AND 8 ORDER BY a DESC,b DESC', [[3,7],[3,3],[2,8],[2,2]])])
    for terms in [('orchard', 'marble'), ('marble', 'orchard')]:
        a,b = [f"MATCH(a,b) AGAINST('{t}' IN BOOLEAN MODE)" for t in terms]
        yield case('fts-'+terms[0], 'D12', [
            "CREATE TABLE t(id INT PRIMARY KEY,a TEXT,b TEXT)",
            "INSERT INTO t VALUES(1,'orchard','marble'),(2,NULL,NULL),(3,NULL,NULL),(4,'marble',NULL)",
            'ALTER TABLE t ADD FULLTEXT INDEX f(a,b)', s(f'SELECT id FROM t WHERE {a} AND {b} ORDER BY id', [[1]]),
            s(f'SELECT id FROM t WHERE {a} OR {b} ORDER BY id', [[1], [4]])])


def relational():
    init = ['CREATE TABLE t(id INT PRIMARY KEY,x INT,KEY k(x))',
            'INSERT INTO t VALUES(1,0),(2,1),(3,NULL),(4,2),(5,1)']
    for outer, mix, opt in itertools.product(['direct', 'derived', 'cte'], [True, False], ['on', 'off']):
        base = 'SELECT x FROM t WHERE id IN (2,3)' if mix else 'SELECT x FROM t WHERE id=2'
        sub = dict(direct=base, derived=f'SELECT x FROM ({base} LIMIT 3) d', cte='SELECT x FROM c')[outer]
        prefix = f'WITH c AS ({base}) ' if outer == 'cte' else ''
        for op, expected in [('= ANY', [2, 5]), ('<> ALL', [] if mix else [1, 4]),
                             ('NOT IN', [] if mix else [1, 4]), ('> SOME', [4])]:
            q = prefix + f'SELECT id FROM t WHERE x {op} ({sub}) ORDER BY id'
            yield case(f'quant-{outer}-{int(mix)}-{opt}-{op.encode().hex()}', 'Q01', init + [
                f"SET optimizer_switch='subquery_to_derived={opt}'", 'EXPLAIN '+q, s(q, ids(expected))])
    for toggle, nulls in itertools.product(['on', 'off'], [True, False]):
        sub = 'SELECT x FROM t WHERE id IN (2,3)' if nulls else 'SELECT x FROM t WHERE id=2'
        q = f'SELECT DISTINCT x FROM t WHERE x NOT IN ({sub}) ORDER BY x'
        yield case(f'anti-{toggle}-{int(nulls)}', 'Q02', init + [
            f"SET optimizer_switch='semijoin={toggle}'", 'EXPLAIN '+q, s(q, [] if nulls else ids([0, 2])),
            s(f'SELECT id FROM t a WHERE NOT EXISTS (SELECT 1 FROM ({sub}) b WHERE a.x=b.x) ORDER BY id',
              ids([1, 3, 4]))])
    for toggle, op in itertools.product(['on', 'off'], ['in', 'eq', 'outer', 'aggr']):
        inner = 'SELECT x FROM t WHERE id IN (SELECT id FROM t WHERE x=1)'
        q, rows = dict(
            outer=(f'SELECT a.id,d.x FROM t a LEFT JOIN ({inner} GROUP BY x) d ON d.x=a.x ORDER BY a.id',
                   [[1,None],[2,1],[3,None],[4,None],[5,1]]),
            eq=('SELECT id FROM t a WHERE (SELECT MAX(id) FROM t b WHERE b.x=a.x AND b.x=a.x)=5 ORDER BY id', ids([2,5])),
            aggr=('SELECT id,(SELECT COUNT(*) FROM t b WHERE b.x=a.x GROUP BY b.x) FROM t a ORDER BY id',
                  [[1,1],[2,2],[3,None],[4,1],[5,2]]),
            **{'in':(f'SELECT id FROM t WHERE x IN ({inner}) ORDER BY id', ids([2,5]) )})[op]
        ref = dict(eq='Q03', aggr='Q03', outer='Q04', **{'in':'Q04'})[op]
        yield case('nested-'+op+'-'+toggle, ref, init + [
            f"SET optimizer_switch='materialization={toggle},derived_merge={toggle}'", 'EXPLAIN '+q, s(q, rows)])
    for typ, switch in itertools.product(['DECIMAL(12,3)', 'VARCHAR(8) COLLATE utf8mb4_0900_ai_ci'], ['on', 'off']):
        zero = "''" if 'VARCHAR' in typ else '0.000'
        q = 'SELECT a.id,b.id FROM t a LEFT JOIN b ON a.x=b.x ORDER BY a.id'
        yield case('hash-'+typ[:3]+'-'+switch, 'Q05', [
            f'CREATE TABLE t(id INT PRIMARY KEY,x {typ})','CREATE TABLE b LIKE t',
            f"INSERT INTO t VALUES(1,NULL),(2,{zero}),(3,'1.20')", 'INSERT INTO b SELECT * FROM t',
            f"SET optimizer_switch='block_nested_loop={switch}'", 'EXPLAIN FORMAT=TREE '+q,
            s(q, [[1,None],[2,2],[3,3]]),
            s(q.replace(' ORDER BY', ' WHERE (b.id=2) IS NOT TRUE ORDER BY'), [[1,None],[3,3]])],
            'DROP TABLE IF EXISTS t,b')
    for mode in ['all', 'empty', 'partial']:
        src = dict(all='1', empty='0', partial='b.x=a.x')[mode]
        counts = dict(all=[5]*5, empty=[0]*5, partial=[1,2,0,1,2])[mode]
        q = ('SELECT a.id,d.n,e.r FROM t a JOIN LATERAL '
             f'(SELECT COUNT(*) AS n FROM t b WHERE {src}) d ON TRUE '
             'JOIN LATERAL (SELECT d.n+1 AS r) e ON TRUE ORDER BY a.id')
        yield case('lateral-'+mode, 'Q06', init + [s(q, [[i,n,n+1] for i,n in enumerate(counts,1)])])
    for n in [1, 3, 7]:
        q = (f'WITH RECURSIVE allowed(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM allowed WHERE n<{n}),'
             'walk(k) AS (SELECT 1 UNION ALL SELECT k+1 FROM walk WHERE k<10 AND k+1 IN (SELECT n FROM allowed)) '
             'SELECT k FROM walk ORDER BY k')
        yield case('rec-'+str(n), 'Q07', [s(q, ids(range(1, n+1)))], '')
    for op in ['IS NULL', 'IS NOT NULL']:
        q = f'SELECT x,GROUPING(x),SUM(x) FROM t GROUP BY x WITH ROLLUP HAVING SUM(x) {op} ORDER BY GROUPING(x),x'
        yield case('rollup-'+op.replace(' ', ''), 'Q08', init + [
            s(q, [[None,0,None]] if op == 'IS NULL' else [[0,0,0],[1,0,2],[2,0,2],[None,1,4]])])
    for mode in ['MIN', 'MAX']:
        for data, literal in [('DATE', "'2024-02-29'"), ('DATETIME', "'2024-02-29 12:34:56'")]:
            q = f'SELECT id,({mode}(x) OVER w) IS NULL FROM t WINDOW w AS (ORDER BY id) ORDER BY id'
            yield case('win-'+mode+'-'+data, 'Q09', [f'CREATE TABLE t(id INT PRIMARY KEY,x {data})',
                       f'INSERT INTO t VALUES(1,NULL),(2,{literal}),(3,NULL)', s(q, [[1,1],[2,0],[3,0]])])
        q = f'SELECT DISTINCT id,{mode}(x) OVER w+2 FROM t WINDOW base AS (ORDER BY id),w AS (base) ORDER BY id'
        rows = [[i,v] for i,v in enumerate([2,2,2,2,2] if mode=='MIN' else [2,3,3,4,4],1)]
        yield case('winproc-'+mode, 'Q10', init + [
            f'CREATE PROCEDURE p() {q}', s('CALL p()', rows), s('CALL p()', rows)],
            'DROP PROCEDURE IF EXISTS p;DROP TABLE IF EXISTS t')
    for op in ['UNION', 'UNION ALL']:
        for flag in ['on','off']:
            q = f"SELECT x FROM (SELECT x FROM t {op} SELECT x FROM t) d WHERE x LIKE '树%' ORDER BY x"
            expected = ids(['树a']*(1 if op=='UNION' else 2))
            yield case('push-'+op.replace(' ','')+'-'+flag, 'Q11', [
                'CREATE TABLE t(x VARCHAR(10))', "INSERT INTO t VALUES('树a'),('山b')",
                f"SET optimizer_switch='derived_condition_pushdown={flag}'", 'EXPLAIN '+q, s(q, expected),
                'CREATE TABLE b LIKE t', 'INSERT INTO b '+q, s('SELECT x FROM b ORDER BY x', expected)],
                'DROP TABLE IF EXISTS t,b')
    for esc in ['!', '~']:
        yield case('escape-'+esc.encode().hex(), 'Q12', [
            "CREATE TABLE t(id INT PRIMARY KEY,x VARCHAR(20))","INSERT INTO t VALUES(1,'a_'),(2,'ab')",
            s(f"SELECT id FROM t WHERE x LIKE 'a{esc}_' ESCAPE '{esc}'", [[1]]),
            f"CREATE VIEW v AS SELECT id FROM t WHERE x LIKE 'a{esc}_' ESCAPE '{esc}'", 'SHOW CREATE VIEW v',
            s('SELECT * FROM v', [[1]])], 'DROP VIEW IF EXISTS v;DROP TABLE IF EXISTS t')
    for error in ['NULL', 'DEFAULT \'"8"\'']:
        for val, out in [('null', None), ('{}', None if error=='NULL' else 8), ('2',2)]:
            q = f"""INSERT INTO t SELECT x FROM JSON_TABLE('[{val}]','$[*]' COLUMNS(x INT PATH '$' {error} ON ERROR)) AS j"""
            yield case(f"jt-{error[:1]}-{val.encode().hex()}", 'Q13', ['CREATE TABLE t(x INT)', q, s('SELECT x FROM t', [[out]])])
    for x in ['1','[1]','"a"']:
        yield case('jps-'+x.encode().hex(), 'Q14', [
            "PREPARE p FROM 'SELECT JSON_TYPE(?),JSON_TYPE(JSON_EXTRACT(JSON_ARRAY(?),''$[0]''))'",
            f"SET @v='{x}'", s('EXECUTE p USING @v,@v',
                [[{'1':'INTEGER','[1]':'ARRAY','"a"':'STRING'}[x], 'STRING']]),
            'DEALLOCATE PREPARE p'], '')


def writes_and_locks():
    for count, outcome, stmt in itertools.product([0, 1, 2], ['commit', 'undo'], ['upsert', 'ignore']):
        suffix = ' ON DUPLICATE KEY UPDATE n=t.n+1' if stmt == 'upsert' else ''
        prefix = 'INSERT INTO' if suffix else 'INSERT IGNORE INTO'
        result = [[1,10,int(count>0 and bool(suffix))]] + ([[3,30,0]] if count==2 else [])
        yield case(f'src-{count}-{outcome}-{stmt}', 'W01', [
            'CREATE TABLE t(id INT PRIMARY KEY,k INT UNIQUE,n INT)', 'CREATE TABLE b LIKE t',
            'INSERT INTO t VALUES(1,10,0)', 'INSERT INTO b VALUES(2,10,0),(3,30,0)',
            'START TRANSACTION','SAVEPOINT sp',
            f'{prefix} t SELECT * FROM b ORDER BY id LIMIT {count}{suffix}', s('SELECT * FROM t ORDER BY id', result),
            'ROLLBACK TO sp' if outcome=='undo' else 'RELEASE SAVEPOINT sp','COMMIT',
            s('SELECT * FROM t ORDER BY id', result if outcome=='commit' else [[1,10,0]],conn='B')],
            'DROP TABLE IF EXISTS t,b')
    for strict in ['STRICT_TRANS_TABLES', '']:
        yield case('trigger-'+(strict or 'loose'), 'W02', [
            f"SET sql_mode='{strict}'", 'CREATE TABLE t(id INT PRIMARY KEY,x INT NOT NULL DEFAULT 0)',
            'CREATE TRIGGER bi BEFORE INSERT ON t FOR EACH ROW SET NEW.x=COALESCE(NEW.x,7)',
            'INSERT INTO t VALUES(1,NULL)', 'UPDATE t SET x=2 WHERE id=1', s('SELECT x FROM t', [[2]])])
    for ignored in [True, False]:
        yield case('check-'+str(int(ignored)), 'W03', [
            'CREATE TABLE t(id INT PRIMARY KEY,x INT DEFAULT (1+2), CHECK(x>4))',
            s('INSERT '+('IGNORE ' if ignored else '')+'INTO t(id) VALUES(1)',err=0 if ignored else 3819,
              warnings=[3819] if ignored else None), s('SELECT * FROM t', []),
            'ALTER TABLE t ALTER COLUMN x SET DEFAULT (2+3)', 'INSERT INTO t(id) VALUES(2)',s('SELECT * FROM t',[[2,5]])])
    for limit, typ in [(127,'TINYINT'), (255,'TINYINT UNSIGNED')]:
        yield case('auto-'+str(limit), 'W04', [
            f'CREATE TABLE t(id {typ} AUTO_INCREMENT PRIMARY KEY)',
            f'INSERT INTO t VALUES({limit-1}),(NULL)', s('INSERT INTO t VALUES(NULL)',err=1062),
            s('SELECT * FROM t ORDER BY id',ids([limit-1,limit]))])
    init = ['CREATE TABLE t(id INT PRIMARY KEY,x INT,KEY k(x))','INSERT INTO t VALUES(1,1),(2,2),(3,3)']
    for iso in ['READ COMMITTED', 'REPEATABLE READ']:
        for lock in ['FOR UPDATE','FOR SHARE']:
            for wrap in [True, False]:
                q = 'SELECT id FROM t WHERE id=1 '+lock
                q = f'({q}) LIMIT 1' if wrap else q
                yield case('lock-'+iso[:3]+'-'+lock.split()[1]+'-'+str(int(wrap)), 'T01', init + [
                    'SET SESSION TRANSACTION ISOLATION LEVEL '+iso, 'START TRANSACTION',s(q, [[1]]),
                    s('START TRANSACTION',conn='B'),s('SELECT id FROM t WHERE id=1 FOR UPDATE NOWAIT',err=3572,conn='B'),
                    s('SELECT id FROM t ORDER BY id FOR UPDATE SKIP LOCKED',ids([2,3]),conn='B'),
                    'ROLLBACK',s('SELECT id FROM t WHERE id=1 FOR UPDATE NOWAIT',[[1]],conn='B'),s('COMMIT',conn='B')])
        for action in ['INSERT INTO t VALUES(4,4)', 'DELETE FROM t WHERE id=3', 'UPDATE t SET x=8 WHERE id=3']:
            vals = {'I':[1,2,3,4],'U':[1,2,8],'D':[1,2]}[action[0]]
            q = 'SELECT x FROM t FORCE INDEX(k) WHERE x BETWEEN 1 AND 8 ORDER BY x'
            yield case(f'snapshot-{iso[:3]}-{action[0]}', 'T02', init + [
                'SET SESSION TRANSACTION ISOLATION LEVEL '+iso,
                'START TRANSACTION WITH CONSISTENT SNAPSHOT' if iso.startswith('REP') else 'START TRANSACTION',
                s(q,ids([1,2,3])), s(action,conn='B'),s(q,ids([1,2,3] if iso.startswith('REP') else vals)),
                s(q+' FOR UPDATE',ids(vals)),'COMMIT',s(q,ids(vals))])


def extra():
    for shape, typ, ddl in itertools.product(['solo', 'first', 'last'], ['CHAR(12)', 'SIGNED', 'UNSIGNED'],
                                               ['none', 'rebuild']):
        doc = '["树","月"]' if typ.startswith('C') else '[1,2]'
        more = '["星","月"]' if typ.startswith('C') else '[3,2]'
        steps = [mvi_table(shape, typ), f"""INSERT INTO t VALUES(1,7,'{{"a":{doc}}}')"""]
        if ddl == 'rebuild':
            steps.append('ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE')
        steps += [s(f"""INSERT INTO t VALUES(2,7,'{{"a":{more}}}')""", err=1062),
                  f"""INSERT INTO t VALUES(3,7,'{{"a":{more}}}') ON DUPLICATE KEY UPDATE tenant=tenant+1""",
                  s('SELECT id,tenant FROM t ORDER BY id', [[1,8]]),
                  s(f"""INSERT INTO t VALUES(2,7,'{{"a":{more}}}')""", err=1062 if shape=='solo' else 0),
                  s('SELECT id,tenant FROM t IGNORE INDEX(um) ORDER BY id', [[1,8]] if shape=='solo' else [[1,8],[2,7]])]
        yield case(f"upsert-{shape}-{typ[:3]}-{ddl}", 'M15', steps)
    for shape, isolation, outcome in itertools.product(['solo','first','last'], ['READ COMMITTED','REPEATABLE READ'],
                                                        ['COMMIT','ROLLBACK']):
        steps = [mvi_table(shape), INIT, 'SET TRANSACTION ISOLATION LEVEL '+isolation,
                 'START TRANSACTION', "UPDATE t SET j=JSON_REMOVE(j,'$.a[1]') WHERE id=1",
                 s('SET innodb_lock_wait_timeout=1',conn='B'),
                 s('SET TRANSACTION ISOLATION LEVEL '+isolation,conn='B'),
                 s("""INSERT INTO t VALUES(3,7,'{"a":[2]}')""",err=1205,conn='B'),outcome,
                 s("""INSERT INTO t VALUES(3,7,'{"a":[2]}')""",err=1062 if outcome=='ROLLBACK' else 0,conn='B')]
        steps += probe(2,[1] if outcome=='ROLLBACK' else [3])
        yield case(f'wait-{shape}-{isolation[:3]}-{outcome}', 'M16', steps)
    for nullable, online, dup, reverse in itertools.product([True,False],[True,False],[True,False],[True,False]):
        x = 'NULL' if nullable else '3'
        y = x if dup else '4'
        ddl = 'ALTER TABLE t ADD UNIQUE KEY u('+('b,a' if reverse else 'a,b')+')'
        ddl += ', ALGORITHM=INPLACE, LOCK=NONE' if online else ', ALGORITHM=COPY'
        err = 1062 if dup and not nullable else 0
        steps = ['CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT)',
                 f'INSERT INTO t VALUES(1,1,{x}),(2,1,{y})',s(ddl,err=err),
                 s('SELECT id FROM t ORDER BY id',ids([1,2]))]
        if err:
            steps += ['DELETE FROM t WHERE id=2',ddl]
        steps += [s(f'INSERT INTO t VALUES(3,1,{x})',err=0 if nullable else 1062),
                  s('SELECT id FROM t FORCE INDEX(u) WHERE a=1 ORDER BY id',ids(
                      [1,2,3] if nullable else [1] if err else [1,2]))]
        yield case(f'nullable-{int(nullable)}-{int(online)}-{int(dup)}-{int(reverse)}','D13',steps)
    for mode, v in itertools.product(['strict','relaxed'], ['2024-02-29','0000-00-00']):
        yield case(f"date-{mode}-{v}",'D14',[
            f"""SET sql_mode='{"STRICT_TRANS_TABLES,NO_ZERO_DATE" if mode=="strict" else ""}'""",
            'CREATE TABLE t(id INT PRIMARY KEY)', 'INSERT INTO t VALUES(1)',
            s(f"ALTER TABLE t ADD COLUMN d DATE NOT NULL DEFAULT '{v}'",
              err=1067 if v.startswith('0000') and mode=='strict' else 0),
            s('SELECT id FROM t', [[1]])])
    for op, val in itertools.product(['INSERT', 'UPDATE'], ['hit', 'miss']):
        q = ('INSERT INTO t VALUES(3,1)' if op=='INSERT' else 'UPDATE t SET x=1 WHERE id=2')
        if val=='miss':
            q = q.replace('3,1','3,4').replace('x=1','x=4')
        ids1 = [1,2,3] if op=='INSERT' and val=='miss' else [1,2]
        yield case('same-'+op+'-'+val,'D15',[
            'CREATE TABLE t(id INT PRIMARY KEY,x INT,UNIQUE KEY ux(x))','INSERT INTO t VALUES(1,1),(2,2)',
            'ALTER TABLE t ADD UNIQUE KEY uy(x), ALGORITHM=INPLACE, LOCK=NONE',
            s(q, err=1062 if val=='hit' else 0), 'ALTER TABLE t DROP INDEX ux',
            s('SELECT id FROM t FORCE INDEX(uy) WHERE x>=1 ORDER BY id',ids(ids1))])
    for prefix in [1,8]:
        yield case('blob-'+str(prefix), 'D16', [
            f'CREATE TABLE t(id INT PRIMARY KEY,b BLOB,KEY ix(b({prefix})))',
            "INSERT INTO t VALUES(1,'aabcdefg1'),(2,'aabcdefg2'),(3,NULL)",
            s("SELECT id FROM t IGNORE INDEX(ix) WHERE b LIKE 'aabcdefg1%'", [[1]]),
            s("SELECT id FROM t FORCE INDEX(ix) WHERE b LIKE 'aabcdefg1%'", [[1]])])
    for sign in ['signed', 'unsigned']:
        yield case('spatial-'+sign, 'T03', [
            'CREATE TABLE t(id INT PRIMARY KEY,g POINT NOT NULL SRID 0,SPATIAL INDEX ix(g))',
            "INSERT INTO t VALUES(1,ST_GeomFromText('POINT(1 1)',0))",
            'START TRANSACTION', "SET @box=ST_GeomFromText('POLYGON((0 0,0 5,5 5,5 0,0 0))',0)",
            s('SELECT id FROM t FORCE INDEX(ix) WHERE MBRContains(@box,g) FOR UPDATE', [[1]]),
            s('SET innodb_lock_wait_timeout=1',conn='B'),
            s("INSERT INTO t VALUES(2,ST_GeomFromText('POINT(" + ('-1' if sign=='signed' else '2') + " 2)',0))",
              err=0 if sign=='signed' else 1205,conn='B'), 'ROLLBACK',
            s('SELECT id FROM t ORDER BY id',ids([1,2] if sign=='signed' else [1]))])


def targeted():
    # Vary the direction of the PK independently of the secondary ranges.
    for pk, comb, low in itertools.product(['ASC', 'DESC'], ['AND','OR'], [0,1,2]):
        tuples = [(i, i % 7, (i//4) % 6) for i in range(1,81)]
        expected = ids(i for i,a,b in tuples if ((a==low and b==1) if comb=='AND' else (a==low or b==1)))
        clause = f' FROM t WHERE a={low} {comb} b=1 ORDER BY id'
        query = 'SELECT /*+ INDEX_MERGE(t ia,ib) */ id' + clause
        yield case(f'merge-{pk}-{comb}-{low}', 'R01', [
            f'CREATE TABLE t(id INT,a INT,b INT, PRIMARY KEY(id {pk}), KEY ia(a),KEY ib(b))',
            'INSERT INTO t VALUES '+','.join(str(row) for row in tuples),
            s('SELECT /*+ NO_INDEX_MERGE(t) */ id'+clause,expected), 'EXPLAIN '+query, s(query,expected)])
    for kind, old in itertools.product(['VIRTUAL','STORED'], [True,False]):
        yield case(f'cascade-{kind}-{int(old)}','R02',[
            'CREATE TABLE p(id INT PRIMARY KEY)', 'INSERT INTO p VALUES(1),(2)',
            f'CREATE TABLE t(id INT PRIMARY KEY,pid INT, x INT, g INT GENERATED ALWAYS AS (ABS(x)) {kind},'
            ' KEY ig(g),FOREIGN KEY(pid) REFERENCES p(id) ON DELETE CASCADE)',
            'INSERT INTO t(id,pid,x) VALUES(1,1,7),(2,2,-7)', 'START TRANSACTION',
            'DELETE FROM p WHERE id=1',s('SELECT id FROM t FORCE INDEX(ig) WHERE g=7',[[2]]),
            'ROLLBACK' if old else 'COMMIT',
            s('SELECT id FROM t FORCE INDEX(ig) WHERE g=7 ORDER BY id',ids([1,2] if old else [2]),conn='B')],
            'DROP TABLE IF EXISTS t;DROP TABLE IF EXISTS p')
    for col, suffix in itertools.product(['a','b'], ['',', ALGORITHM=INPLACE']):
        yield case('fkcol-'+col+'-'+('explicit' if suffix else 'default'),'R03',[
            'CREATE TABLE p(a INT,b INT,PRIMARY KEY(a,b))',
            'CREATE TABLE t(x INT,y INT,FOREIGN KEY(x,y) REFERENCES p(a,b))',
            'INSERT INTO p VALUES(1,2)',f'ALTER TABLE p RENAME COLUMN {col} TO q'+suffix,
            s("SELECT referenced_column_name FROM information_schema.key_column_usage WHERE table_schema=DATABASE() AND table_name='t' AND referenced_table_name='p' ORDER BY ordinal_position",
              ids(['q','b'] if col=='a' else ['a','q'])), 'INSERT INTO t VALUES(1,2)',
            s('INSERT INTO t VALUES(1,3)',err=1452)],'DROP TABLE IF EXISTS t;DROP TABLE IF EXISTS p')
    for count, algo in itertools.product([0,1],['default','inplace','instant']):
        tail = dict(default='',inplace=', ALGORITHM=INPLACE',instant=', ALGORITHM=INSTANT')[algo]
        yield case(f'emptyddl-{count}-{algo}','R04',[
            'CREATE TABLE t(id INT PRIMARY KEY)', f'INSERT INTO t SELECT 1 WHERE {count}',
            'SELECT TABLE_ID INTO @id FROM information_schema.innodb_tables WHERE name=CONCAT(DATABASE(),"/t")',
            'ALTER TABLE t ADD COLUMN x INT DEFAULT 7'+tail,
            'SELECT TABLE_ID=@id FROM information_schema.innodb_tables WHERE name=CONCAT(DATABASE(),"/t")',
            s('SELECT * FROM t',[[1,7]]*count), 'ALTER TABLE t DROP COLUMN x', s('SELECT * FROM t',[[1]]*count)])
    for join in ['JOIN','LEFT JOIN']:
        expected = [[2 if join=='LEFT JOIN' else 1]]
        yield case('function-'+join.split()[0], 'R05', [
            'CREATE TABLE t(id INT PRIMARY KEY)', 'INSERT INTO t VALUES(1),(2)',
            'CREATE TABLE b(id INT PRIMARY KEY)', 'INSERT INTO b VALUES(2),(3),(4)',
            f'CREATE FUNCTION f() RETURNS INT DETERMINISTIC READS SQL DATA RETURN (SELECT COUNT(*) FROM t {join} b ON t.id=b.id)',
            s('SELECT f()',expected), 'ALTER TABLE b ADD COLUMN y INT',
            s(f'SELECT COUNT(*) FROM t {join} b ON t.id=b.id',expected), s('SELECT f()',expected)],
            'DROP FUNCTION IF EXISTS f;DROP TABLE IF EXISTS t,b')
    for p in ['OR', 'AND']:
        yield case('prepared-'+p, 'R06', [
            'CREATE TABLE t(id INT PRIMARY KEY,x INT)', 'INSERT INTO t VALUES(1,1),(2,2)',
            "PREPARE p FROM 'ALTER TABLE t ADD UNIQUE KEY ux(x)'", 'EXECUTE p',
            s('EXECUTE p',err=1061), 'ALTER TABLE t DROP INDEX ux',
            f'UPDATE t SET x=1 WHERE id=2 {p} x=9',
            s('EXECUTE p',err=1062 if p=='OR' else 0),'DEALLOCATE PREPARE p',
            s('SELECT id,x FROM t ORDER BY id',[[1,1],[2,1 if p=='OR' else 2]])])
    for mode in ['row','list']:
        for has_null in [True,False]:
            tail = ',NULL' if has_null else ''
            expr = f'x IN (1,2{tail})' if mode=='list' else '(id,x) IN ((1,1),(2,2)'+(',(3,NULL)' if has_null else '')+')'
            yield case(f'in-{mode}-{int(has_null)}','R07', [
                'CREATE TABLE t(id INT PRIMARY KEY,x INT,KEY ix(x,id))',
                'INSERT INTO t VALUES(1,1),(2,1),(3,3)',
                s(f'SELECT id,{expr} FROM t ORDER BY id',[[1,1],[2,int(mode=="list")],[3,None if has_null else 0]]),
                s(f'SELECT id FROM t FORCE INDEX(ix) WHERE {expr} ORDER BY id',ids([1,2] if mode=='list' else [1]))])
    for func in ['SUM','COUNT','GROUP_CONCAT']:
        q = f'SELECT {func}(id) FROM t WHERE id=?'
        yield case('emptyps-'+func, 'R08',[
            'CREATE TABLE t(id INT PRIMARY KEY)', 'INSERT INTO t VALUES(1)',
            f"PREPARE p FROM '{q}'", 'SET @x=3',s('EXECUTE p USING @x',[[0 if func=='COUNT' else None]]),
            'SET @x=1',s('EXECUTE p USING @x',[['1' if func=='GROUP_CONCAT' else 1]]),
            'SET @x=3',s(q.replace('?','3'),[[0 if func=='COUNT' else None]]),
            s('EXECUTE p USING @x',[[0 if func=='COUNT' else None]]), 'DEALLOCATE PREPARE p'])
