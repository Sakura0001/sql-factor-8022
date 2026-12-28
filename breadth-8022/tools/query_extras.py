"""Standalone 8.0.22 query and JSON regression designs."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def json_table():
    expand = ("SELECT d.id,j.pos,j.has_v,j.val,j.n,j.x FROM sc_jt AS d LEFT JOIN\n"
              "JSON_TABLE(d.doc,'$.items[*]' COLUMNS (pos FOR ORDINALITY,has_v INT EXISTS PATH '$.v',\n"
              "val INT PATH '$.v' DEFAULT '-2' ON EMPTY DEFAULT '-1' ON ERROR,\n"
              "NESTED PATH '$.nested[*]' COLUMNS(n FOR ORDINALITY,x INT PATH '$'))) AS j ON TRUE\n"
              "ORDER BY d.id,j.pos,j.n")
    return case('reg-json-table','JSON_TABLE 层级、空值与外连接',
                ['15.2-SELECT','15.2-JOIN','fn.JSON_TABLE','13-JSON'],'json-table-functions join',
                '展开数组并核父子序号。区分路径不存在、JSON null、对象无法写入整数列、空子数组和空父数组。'
                '外连接保留未展开的基表行，对照内连接的实际行数。',
                [step('CREATE TABLE sc_jt(id INT PRIMARY KEY,doc JSON) ENGINE=InnoDB'),
                 step("""INSERT INTO sc_jt VALUES
(1,'{"items":[{"v":4,"nested":[7,8]},{"v":null,"nested":[]},{},{"v":{"k":1}}]}'),
(2,'{"items":[]}'),(3,'{}')"""),
                 step(expand, [[1,1,1,4,1,7],[1,1,1,4,2,8],[1,2,1,None,None,None],
                               [1,3,0,-2,None,None],[1,4,1,-1,None,None],
                               [2,None,None,None,None,None],[3,None,None,None,None,None]]),
                 step("SELECT d.id,COUNT(*) FROM sc_jt AS d JOIN JSON_TABLE(d.doc,'$.items[*]' "
                      "COLUMNS(pos FOR ORDINALITY)) AS j ON TRUE GROUP BY d.id ORDER BY d.id", [[1,4]])],
                ['DROP TABLE sc_jt'],terms=['NESTED PATH','JSON_TABLE LEFT JOIN'])


def multivalue():
    def probes(member, contains, overlaps):
        return [step(f"SELECT id FROM sc_mv WHERE {predicate} ORDER BY id", [[i] for i in ids])
                for predicate, ids in [("2 MEMBER OF(doc->'$.tags')", member),
                                       ("JSON_CONTAINS(doc->'$.tags',JSON_ARRAY(1,2))", contains),
                                       ("JSON_OVERLAPS(doc->'$.tags',JSON_ARRAY(1,4))", overlaps)]]
    before = ([1,2],[1],[1])
    contents = "SELECT id,JSON_LENGTH(doc,'$.tags'),doc->>'$.tags[0]' FROM sc_mv ORDER BY id"
    return case('reg-json-mvi','多值索引的数组更新与回滚',
                ['15.1-CREATE-INDEX','15.2-UPDATE','13-JSON','fn.JSON_OVERLAPS','fn.JSON_SET',
                 'fn.JSON_CONTAINS','op.operator_member-of.MEMBER OF()'],
                'create-index json-search-functions json-modification-functions',
                '比较建索引前后、事务内修改数组后和回滚后的三组谓词。核重复元素、空数组转非空及旧元素消失。'
                '索引存在性和结果集分开检查，未限定优化器的访问路径。',
                [step('CREATE TABLE sc_mv(id INT PRIMARY KEY,doc JSON) ENGINE=InnoDB'),
                 step("""INSERT INTO sc_mv VALUES (1,'{"tags":[1,2,2]}'),(2,'{"tags":[2,3]}'),(3,'{"tags":[]}')"""),
                 *probes(*before),
                 step("ALTER TABLE sc_mv ADD INDEX ix_tags ((CAST(doc->'$.tags' AS UNSIGNED ARRAY)))"),
                 step("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() "
                      "AND TABLE_NAME='sc_mv' AND INDEX_NAME='ix_tags'", [[1]]),
                 *probes(*before),
                 step("START TRANSACTION"),
                 dict(step("UPDATE sc_mv SET doc=JSON_SET(doc,'$.tags',JSON_ARRAY(4)) WHERE id=1"),expect_affected=1),
                 dict(step("UPDATE sc_mv SET doc=JSON_SET(doc,'$.tags',JSON_ARRAY(1,2)) WHERE id=3"),expect_affected=1),
                 step(contents,[[1,1,'4'],[2,2,'2'],[3,2,'1']]),
                 *probes([2,3],[3],[1,3]),step('ROLLBACK'),
                 step(contents,[[1,3,'1'],[2,2,'2'],[3,0,None]]),
                 *probes(*before)],
                ['DROP TABLE sc_mv'],terms=['多值索引回滚','JSON_SET 更新索引'])


def concat_limit():
    query = "SELECT GROUP_CONCAT(DISTINCT v ORDER BY v SEPARATOR ':') FROM sc_gc"
    return case('reg-concat-limit','GROUP_CONCAT 排序、去重与截断',
                ['15.2-SELECT-GROUP-BY','fn.GROUP_CONCAT'],'aggregate-functions',
                '固定 ASCII 输入、排序与分隔符。逐步比较等长、截断和恢复后的字符串与警告码，并验证空输入。',
                [step('CREATE TABLE sc_gc(v VARCHAR(2) CHARACTER SET ascii) ENGINE=InnoDB'),
                 step("INSERT INTO sc_gc VALUES ('cc'),('bb'),(NULL),('aa'),('bb')"),
                 step('SET SESSION group_concat_max_len=8'),
                 dict(step(query,[['aa:bb:cc']]),expect_warning_codes=[]),
                 step('SET SESSION group_concat_max_len=5'),
                 dict(step(query,[['aa:bb']]),expect_warning_codes=[1260]),
                 step('SET SESSION group_concat_max_len=64'),
                 dict(step(query,[['aa:bb:cc']]),expect_warning_codes=[]),
                 step(query+' WHERE v IS NULL',[[None]]),
                 step(query+' WHERE FALSE',[[None]])],
                ['DROP TABLE sc_gc'],terms=['GROUP_CONCAT 截断','group_concat_max_len'])


def window_peers():
    return case('reg-window-peers','同值组、累计分布与窗口末值',
                ['15.2-SELECT-WINDOW','fn.LAST_VALUE','fn.CUME_DIST','fn.PERCENT_RANK'],
                'window-function-descriptions window-functions-frames',
                '按分区比较同值行、非同值行与单行分区。核默认帧和全分区帧的末值。分布和百分比排名乘一万并四舍五入至整数。',
                [step('CREATE TABLE sc_win(id INT PRIMARY KEY,g INT,v INT) ENGINE=InnoDB'),
                 step('INSERT INTO sc_win VALUES (1,1,10),(2,1,10),(3,1,20),(4,1,30),(5,2,7)'),
                 step("SELECT id,LAST_VALUE(v) OVER w,\n"
                      "LAST_VALUE(v) OVER (w ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING),\n"
                      "CAST(ROUND(10000*CUME_DIST() OVER w) AS SIGNED),\n"
                      "CAST(ROUND(10000*PERCENT_RANK() OVER w) AS SIGNED)\n"
                      "FROM sc_win WINDOW w AS (PARTITION BY g ORDER BY v) ORDER BY id",
                      [[1,10,30,5000,0],[2,10,30,5000,0],[3,20,30,7500,6667],
                       [4,30,30,10000,10000],[5,7,7,10000,0]])],
                ['DROP TABLE sc_win'], terms=['窗口末值','累计分布'])


def three_valued():
    expr = '(v NOT BETWEEN 1 AND 2)'
    steps = [step('CREATE TABLE sc_truth(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
             step('INSERT INTO sc_truth VALUES (1,0),(2,1),(3,2),(4,3),(5,NULL)'),
             step(f"SELECT id,{expr},{expr} IS UNKNOWN,{expr} IS NOT TRUE,{expr} IS NOT FALSE "
                  "FROM sc_truth ORDER BY id",
                  [[1,1,0,0,1],[2,0,0,1,0],[3,0,0,1,0],[4,1,0,0,1],[5,None,1,1,1]])]
    for suffix, ids in [('',[1,4]),(' IS UNKNOWN',[5]),(' IS NOT TRUE',[2,3,5]),(' IS NOT FALSE',[1,4,5])]:
        steps.append(step(f'SELECT id FROM sc_truth WHERE {expr}{suffix} ORDER BY id',[[i] for i in ids]))
    return case('reg-three-valued','NOT BETWEEN 与三值逻辑',
                ['op.operator_not-between.NOT BETWEEN ... AND ...','15.2-SELECT-WHERE'],'comparison-operators',
                '区间两端、区间外和 NULL 分别核投影真值，再检查四种 WHERE 过滤后的主键。',
                steps,['DROP TABLE sc_truth'],terms=['NOT BETWEEN','IS UNKNOWN','IS NOT TRUE','IS NOT FALSE'])


def cases():
    return [json_table(),multivalue(),concat_limit(),window_peers(),three_valued()]
