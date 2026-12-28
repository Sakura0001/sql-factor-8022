"""Bounded spatial and full-text comparisons for isolated MySQL 8.0.22 schemas."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def triangle():
    polygon = "ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0)"
    rect = f'MBRContains({polygon},g)'
    inside = f'ST_Contains({polygon},g)'
    within = f'ST_Within(g,{polygon})'
    projection = (f'SELECT id,{rect},{inside},{within},ST_Intersects(g,{polygon}) '
                  'FROM sc_geo ORDER BY id')
    expected = [[1,1,1,1,1],[2,1,0,0,0],[3,1,0,0,1],[4,0,0,0,0]]
    exact = f'SELECT id FROM sc_geo WHERE {rect} AND {inside} ORDER BY id'
    return case('reg-sp-triangle','三角形的包围盒、斜边与精确关系',
                ['15.1-CREATE-INDEX','15.2-SELECT-WHERE','13-POINT','13-POLYGON',
                 'fn.MBRCONTAINS','fn.ST_CONTAINS','fn.ST_WITHIN','fn.ST_INTERSECTS'],
                'creating-spatial-indexes spatial-relation-functions-mbr spatial-relation-functions-object-shapes',
                '四个点分别位于三角形内、包围盒内但图形外、斜边上和包围盒外。斜边点相交但不在内部。'
                '对照建索引前后、显式忽略索引、移动点后及回滚后结果，不限定优化器实际访问路径。',
                [step('CREATE TABLE sc_geo(id INT PRIMARY KEY,g POINT NOT NULL SRID 0) ENGINE=InnoDB'),
                 step('INSERT INTO sc_geo VALUES (1,POINT(1,1)),(2,POINT(6,6)),(3,POINT(4,4)),(4,POINT(9,9))'),
                 step(projection,expected),step(exact,[[1]]),
                 step('CREATE SPATIAL INDEX ix_geo ON sc_geo(g)'),
                 step("SELECT INDEX_TYPE,COLUMN_NAME FROM information_schema.STATISTICS "
                      "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_geo' AND INDEX_NAME='ix_geo'",[['SPATIAL','g']]),
                 step(projection,expected),
                 step(f'SELECT id FROM sc_geo WHERE {rect} ORDER BY id',[[1],[2],[3]]),
                 step(exact,[[1]]),step(exact.replace(' WHERE ',' IGNORE INDEX(ix_geo) WHERE '),[[1]]),
                 step('START TRANSACTION'),step('UPDATE sc_geo SET g=POINT(2,2) WHERE id=2'),
                 step(exact,[[1],[2]]),step('ROLLBACK'),step(exact,[[1]]),step(projection,expected)],
                ['DROP TABLE sc_geo'],terms=['空间包围盒','三角形边界'])


def coordinates():
    read = 'SELECT id,ST_SRID(g),ST_X(g),ST_Y(g) FROM sc_srid ORDER BY id'
    rows = [[1,0,1,2],[2,0,2,1]]
    foreign = "ST_GeomFromText('POINT(1 2)',4326)"
    return case('reg-sp-srid','空间索引列的坐标系冲突与失败残留',
                ['15.1-CREATE-TABLE','15.1-CREATE-INDEX','15.2-INSERT','15.2-UPDATE','13-POINT','fn.ST_SRID'],
                'creating-spatial-columns creating-spatial-indexes spatial-reference-systems gis-general-property-functions',
                '分别检查写入列时的 SRID 约束和二元关系计算时的 SRID 一致性。'
                '混合批次的首行合法、第二行冲突，读取原行并确保合法前缀未残留。',
                [step('CREATE TABLE sc_srid(id INT PRIMARY KEY,g POINT NOT NULL SRID 0,SPATIAL INDEX ix(g)) ENGINE=InnoDB'),
                 step('INSERT INTO sc_srid VALUES (1,POINT(1,2)),(2,POINT(2,1))'),step(read,rows),
                 step(f'INSERT INTO sc_srid VALUES (3,POINT(3,3)),(4,{foreign})',error=3643),step(read,rows),
                 step(f'UPDATE sc_srid SET g={foreign} WHERE id=1',error=3643),step(read,rows),
                 step(f'SELECT ST_Intersects(g,{foreign}) FROM sc_srid WHERE id=1',error=3033),
                 step('SELECT id FROM sc_srid WHERE ST_Intersects(g,POINT(1,2)) ORDER BY id',[[1]]),
                 step(read,rows)],['DROP TABLE sc_srid'],terms=['空间坐标系冲突'])


PARSER = '内置全文解析器，英文种子词均在有效词长内且不在停用词表，使用 utf8mb4。'


def phrase():
    def hits(expr, cols='heading,body'):
        return f"SELECT id FROM sc_words WHERE MATCH({cols}) AGAINST('{expr}' IN BOOLEAN MODE) ORDER BY id"

    return case('reg-sp-phrase','全文布尔短语、前缀和复合列限制',
                ['15.1-CREATE-INDEX','15.2-SELECT-WHERE','fn.MATCH'],
                'fulltext-boolean fulltext-restrictions create-index',
                '相邻词、间隔词与逆序词分开。对照必含词、排除词、前缀和纯否定式。'
                '只剩复合全文索引时检查单列检索拒绝，单列索引加入和移除后再核同一查询。',
                [step('CREATE TABLE sc_words(id INT PRIMARY KEY,heading TEXT,body TEXT,'
                      'FULLTEXT INDEX ix_all(heading,body)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4'),
                 step("INSERT INTO sc_words VALUES (1,'alpha','violet orchid'),(2,'beta','violet cedar orchid'),"
                      "(3,'gamma','orchid violet'),(4,'delta','violet orchids'),(5,'violet','cedar')"),
                 step(hits('"violet orchid"'),[[1]]),
                 step(hits('+violet +orchid'),[[1],[2],[3]]),
                 step(hits('+violet +orchid -cedar'),[[1],[3]]),
                 step(hits('+violet +orchid*'),[[1],[2],[3],[4]]),
                 step(hits('-cedar'),[]),step(hits('violet','body'),error=1191),
                 step('CREATE FULLTEXT INDEX ix_body ON sc_words(body)'),
                 step(hits('violet','body'),[[1],[2],[3],[4]]),
                 step(hits('violet'),[[1],[2],[3],[4],[5]]),
                 step('DROP INDEX ix_body ON sc_words'),step(hits('violet','body'),error=1191),
                 step(hits('"violet orchid"'),[[1]])],
                ['DROP TABLE sc_words'],conditions=PARSER,terms=['全文短语','布尔前缀'])


def visibility():
    rows = "SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id"
    hits = "SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id"
    steps = [step('CREATE TABLE sc_pending(id INT PRIMARY KEY,body TEXT,FULLTEXT INDEX ix(body)) '
                  'ENGINE=InnoDB DEFAULT CHARSET=utf8mb4'),
             step("INSERT INTO sc_pending VALUES (1,'cypress'),(2,'maple')"),
             step(hits,[])]
    for end in ('ROLLBACK','COMMIT'):
        final = [] if end=='ROLLBACK' else [[3]]
        steps += [step('START TRANSACTION'),step("INSERT INTO sc_pending VALUES (3,'orchard')"),
                  step(rows,[[3]]),step(hits,[]),
                  dict(step(rows,[]),conn='B'),dict(step(hits,[]),conn='B'),
                  step(end),step(rows,final),step(hits,final),
                  dict(step(rows,final),conn='B'),dict(step(hits,final),conn='B')]
    for s in steps:
        s.setdefault('conn','A')
    item = case('reg-sp-visible','全文检索与普通谓词的事务可见性',
                ['15.2-INSERT','15.3-COMMIT','15.3-ROLLBACK','fn.MATCH'],
                'innodb-fulltext-index fulltext-boolean commit',
                'A 写入后能由普通谓词读到本事务新行，全文检索在提交前不命中。B 对照未提交、回滚与提交后结果。'
                '两轮复用同一主键，先回滚再提交，检查无残留和最终索引可见性。',
                steps,['DROP TABLE sc_pending'],terms=['全文事务可见性'])
    item['conditions'] = '会话 A 和 B 独占同一空测试库，自动提交，按会话标签串行执行。异常时回滚两侧后由 A 清理。'+PARSER
    return item


def cases():
    return [triangle(),coordinates(),phrase(),visibility()]
