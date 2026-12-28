"""8.0.22 case designs with an optional, separate local verification record."""
import re


def step(sql, rows=None, *, error=0, observe=None):
    item = {"sql": sql, "expect_errno": error}
    if rows is not None:
        item["expect_rows"] = rows
    if observe:
        item["observe"] = observe
    return item


def case(key, title, topics, nodes, focus, steps, cleanup=(), *, conditions="", terms=()):
    return dict(
        case_id=key, title=title, target="8.0.22", status="document_candidate",
        executed=False, topic_ids=topics, manual_nodes=nodes.split(), search_terms=list(terms),
        conditions="每例独占新会话，连接字符集 utf8mb4。" +
                   ("使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。" if cleanup else "") +
                   conditions,
        focus=focus, steps=steps, cleanup=list(cleanup),
        path=f"docs/sql-8022/simple-cases/{key}.md",
    )


def partition(parent, child):
    code = parent[0].lower() + child[0].lower()
    table = "sc_" + code
    bounds = (["LESS THAN (10)", "LESS THAN (20)"] if parent == "RANGE"
              else ["IN (1,9)", "IN (10,19)"])
    defs = ",\n ".join(f"PARTITION p{i} VALUES {b} (SUBPARTITION s{i}0, SUBPARTITION s{i}1)"
                      for i, b in enumerate(bounds))
    rows = [[1, 1, 2], [2, 9, 3], [3, 10, 4], [4, 19, 5]]
    read = f"SELECT id,k,b FROM {table} ORDER BY id"
    subs = " UNION ALL ".join(
        f"SELECT '{i}' AS parent_id,id FROM {table} PARTITION(s{i}{j})"
        for i in range(2) for j in range(2))
    check = f"SELECT parent_id,id FROM ({subs}) AS hits ORDER BY parent_id,id"
    before = [["0", 1], ["0", 2], ["1", 3], ["1", 4]]
    steps = [
        step(f"CREATE TABLE {table}(id INT NOT NULL,k INT NOT NULL,b INT NOT NULL) ENGINE=InnoDB\n"
             f"PARTITION BY {parent}(k) SUBPARTITION BY {child}(b) (\n {defs}\n)"),
        step("SELECT PARTITION_NAME,SUBPARTITION_NAME,PARTITION_METHOD,SUBPARTITION_METHOD\n"
             "FROM information_schema.PARTITIONS\n"
             f"WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='{table}' ORDER BY 1,2",
             [[f"p{i}", f"s{i}{j}", parent, child] for i in range(2) for j in range(2)]),
        step(f"INSERT INTO {table} VALUES (1,1,2),(2,9,3),(3,10,4),(4,19,5)"),
        step(read, rows), step(check, before),
    ]
    if child == "HASH":
        steps.append(step(f"SELECT id FROM {table} PARTITION(s00,s10) ORDER BY id", [[1], [3]]))
    else:
        steps.append(step(f"SELECT id FROM {table} PARTITION(s00,s01) ORDER BY id", [[1], [2]]))
    steps.extend([
        step(f"EXPLAIN SELECT id FROM {table} WHERE k=10 AND b=4",
             observe="记录 partitions 和访问方式，另查真实命中行。KEY 的桶号不作常量。"),
        step(f"SELECT id FROM {table} WHERE k=10 AND b=4", [[3]]),
        step(f"INSERT INTO {table} VALUES (5,20,6)", error=1526),
        step(read, rows),
        step(f"UPDATE {table} SET k=10 WHERE id=2"),  # cross a parent boundary
        step(check, [["0", 1], ["1", 2], ["1", 3], ["1", 4]]),
        step(f"DELETE FROM {table} WHERE id=3"),
        step(read, [[1, 1, 2], [2, 10, 3], [4, 19, 5]]),
    ])
    if child == "KEY":
        buckets = "\nUNION ALL ".join(
            f"SELECT {i} AS p,{j} AS bucket,id,b FROM {table} PARTITION(s{i}{j})"
            for i in range(2) for j in range(2))
        steps.extend([
            step(f"INSERT INTO {table} VALUES (6,9,2),(7,19,3),(8,10,5)"),
            step("SELECT p,b,COUNT(DISTINCT bucket),GROUP_CONCAT(id ORDER BY id)\n"
                 f"FROM ({buckets}) AS routed GROUP BY p,b ORDER BY p,b",
                 [[0,2,1,"1,6"], [1,3,1,"2,7"], [1,5,1,"4,8"]]),
        ])
    return case("part-" + code, f"{parent} + {child}", ["15.1-CREATE-TABLE", "15.1-ALTER-TABLE-PARTITION"],
                f"partitioning-subpartitions partitioning-{parent.lower()} partitioning-{child.lower()} partitioning-selection",
                "按 k 定父分区，按 b 定子分区。四个子分区用 UNION ALL 保留重数，核每个 id 恰好出现一次。"
                "对比 9 与 10、未覆盖的 20、跨区更新与删除。"
                + ("两个 HASH 子分区以非负整数的奇偶分桶。" if child == "HASH" else
                   "同一父分区中给相同 b 插入不同 k 的配对行。按父分区与 b 核主键集合和命中的子分区数，"
                   "包括跨区更新的 id=2。KEY 桶号不写死。"),
                steps, [f"DROP TABLE {table}"], terms=[f"{parent}-{child}", f"{parent} {child}", "复合分区"])


def view():
    read = "SELECT id,label,qty FROM sc_v ORDER BY id"
    return case("view-join", "创建多表视图", ["15.1-CREATE-VIEW", "15.2-JOIN"],
                "create-view view-updatability",
                "两张不同的基表，一对多内连接。未匹配的两侧行均不展示。只更新明细一侧，分别核两表和视图。",
                [
                    step("CREATE TABLE sc_parent(id INT PRIMARY KEY,label VARCHAR(8)) ENGINE=InnoDB"),
                    step("CREATE TABLE sc_line(id INT PRIMARY KEY,pid INT,qty INT) ENGINE=InnoDB"),
                    step("INSERT INTO sc_parent VALUES (1,'A'),(2,'B')"),
                    step("INSERT INTO sc_line VALUES (11,1,3),(12,1,4),(13,9,5)"),
                    step("CREATE ALGORITHM=MERGE VIEW sc_v AS SELECT l.id,p.label,l.qty\n"
                         "FROM sc_line AS l JOIN sc_parent AS p ON p.id=l.pid"),
                    step(read, [[11, "A", 3], [12, "A", 4]]),
                    step("UPDATE sc_v SET qty=qty+2 WHERE id=11"),
                    step("SELECT id,pid,qty FROM sc_line ORDER BY id", [[11,1,5],[12,1,4],[13,9,5]]),
                    step("SELECT id,label FROM sc_parent ORDER BY id", [[1,"A"],[2,"B"]]),
                    step(read, [[11, "A", 5], [12, "A", 4]]),
                ], ["DROP VIEW sc_v", "DROP TABLE sc_line", "DROP TABLE sc_parent"],
                terms=["多表视图", "JOIN VIEW"])


def fulltext():
    count = ("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE()\n"
             "AND TABLE_NAME='sc_ft' AND INDEX_NAME='ft_body' AND INDEX_TYPE='FULLTEXT'")
    read = "SELECT id,body FROM sc_ft ORDER BY id"
    match = "SELECT id FROM sc_ft WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id"
    data = [[1, "orchard"], [2, "meadow"]]
    return case("drop-fulltext", "删除全文索引", ["15.1-DROP-INDEX", "15.1-ALTER-TABLE"],
                "drop-index fulltext-search alter-table",
                "分别走 DROP INDEX 与 ALTER TABLE。每次从索引存在开始，核元数据、全文匹配和原始行。"
                "删除后无其他全文索引，再删除与再搜索分别判错。",
                [step("CREATE TABLE sc_ft(id INT PRIMARY KEY,body TEXT, FULLTEXT INDEX ft_body(body)) "
                      "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"),
                 step("INSERT INTO sc_ft VALUES (1,'orchard'),(2,'meadow')"),
                 step(count, [[1]]), step(match, [[1]]),
                 step("DROP INDEX ft_body ON sc_ft"), step(count, [[0]]), step(read, data),
                 step(match, error=1191), step("DROP INDEX ft_body ON sc_ft", error=1091),
                 step("ALTER TABLE sc_ft ADD FULLTEXT INDEX ft_body(body)"),
                 step(count, [[1]]), step(match, [[1]]),
                 step("ALTER TABLE sc_ft DROP INDEX ft_body"), step(count, [[0]]), step(read, data)],
                ["DROP TABLE sc_ft"], conditions="使用内置全文解析器，orchard 在词长范围内且不在停用词表中。",
                terms=["DROP FULLTEXT", "FULLTEXT 删除"])


def defaults():
    read = ("SELECT COLUMN_DEFAULT,CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS\n"
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_def' AND COLUMN_NAME='v'")
    return case("default-width", "默认值大小边界", ["15.1-ALTER-TABLE", "15.1-CREATE-TABLE"],
                "alter-table data-type-defaults sql-mode",
                "VARCHAR(3) 的默认值依次取 2、3、4 个字符。用中文区分字符数与字节数。超限后重新读元数据、写入并核旧行。",
                [step("SET SESSION sql_mode='STRICT_ALL_TABLES'"),
                 step("CREATE TABLE sc_def(id INT PRIMARY KEY,v VARCHAR(3) NOT NULL DEFAULT 'ab') "
                      "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"),
                 step("INSERT INTO sc_def(id) VALUES (1)"),
                 step("ALTER TABLE sc_def ALTER COLUMN v SET DEFAULT '一二三'"),
                 step(read, [["一二三", 3]]), step("INSERT INTO sc_def(id) VALUES (2)"),
                 step("ALTER TABLE sc_def ALTER COLUMN v SET DEFAULT '一二三四'", error=1067),
                 step(read, [["一二三", 3]]), step("INSERT INTO sc_def(id) VALUES (3)"),
                 step("SELECT id,v,CHAR_LENGTH(v),OCTET_LENGTH(v) FROM sc_def ORDER BY id",
                      [[1,"ab",2,2],[2,"一二三",3,9],[3,"一二三",3,9]])],
                ["DROP TABLE sc_def"], terms=["DEFAULT 长度", "SET DEFAULT"])


def has_hash_join(rows):
    """Return None for a missing or unrecognised join node in EXPLAIN FORMAT=TREE."""
    nodes = [line.strip().lower() for row in rows for cell in row
             for line in str(cell).splitlines() if line.strip().startswith("->")]
    if any(re.match(r"->\s+(?:(?:inner|left|right|outer)\s+)*hash join\b", s) for s in nodes):
        return True
    if any(re.match(r"->\s+nested loop\b.*\bjoin\b", s) for s in nodes):
        return False
    return None


def hash_join():
    query = "SELECT a.id,b.id FROM sc_ha a JOIN sc_hb b ON a.k=b.k ORDER BY a.id,b.id"
    rows = [[1,11],[1,12],[2,11],[2,12]]
    steps = [step(f"CREATE TABLE sc_h{x}(id INT PRIMARY KEY,k INT) ENGINE=InnoDB") for x in "ab"]
    steps += [step("INSERT INTO sc_ha VALUES (1,7),(2,7),(3,NULL),(4,8)"),
              step("INSERT INTO sc_hb VALUES (11,7),(12,7),(13,NULL),(14,9)")]
    for switch in ["on", "off"]:
        steps += [step(f"SET SESSION optimizer_switch='block_nested_loop={switch}'"),
                  dict(step("EXPLAIN FORMAT=TREE " + query,
                            observe="核对树形计划的 " + ("hash join" if switch == "on" else "nested loop join")
                                    + " 节点。忽略成本数字，缺失连接节点时记录未命中。"),
                       expect_hash_join=(switch == "on")),
                  step(query, rows)]
    return case("hash-join", "Hash Join", ["15.8-EXPLAIN", "15.2-JOIN"], "hash-joins join",
                "连接键无索引。开关两侧都应保留 2×2 次匹配，NULL 不等值连接。计划和行集分开判。"
                "仅 on 侧出现哈希连接且 off 侧未出现时，才算计划对照命中。否则记录计划差异或未命中，不能只凭开关宣称覆盖。",
                steps, ["DROP TABLE sc_hb","DROP TABLE sc_ha"], terms=["哈希连接", "HASH JOIN"])


def group_by():
    expr = "(SELECT MAX(b.score) FROM sc_gb b WHERE b.k=a.k)"
    return case("group-correlated", "GROUP BY 相关子查询",
                ["15.2-CORRELATED-SUBQUERY","15.2-SELECT-GROUP-BY"], "correlated-subqueries group-by-handling",
                "相关子查询把不同的 k 映到同一个最大值，缺失键映到 NULL。先核映射，再按组大小与组内主键集合对照预聚合左连接。"
                "负例投影未分组且不由组键决定的 id。",
                [step("SET SESSION sql_mode='STRICT_TRANS_TABLES,ONLY_FULL_GROUP_BY'"),
                 step("CREATE TABLE sc_ga(id INT PRIMARY KEY,k INT) ENGINE=InnoDB"),
                 step("CREATE TABLE sc_gb(k INT,score INT) ENGINE=InnoDB"),
                 step("INSERT INTO sc_ga VALUES (1,1),(2,1),(3,2),(4,3),(5,4),(6,4)"),
                 step("INSERT INTO sc_gb VALUES (1,5),(1,9),(2,9),(3,6)"),
                 step(f"SELECT a.id,{expr} AS g FROM sc_ga a ORDER BY a.id",
                      [[1,9],[2,9],[3,9],[4,6],[5,None],[6,None]]),
                 step(f"SELECT COUNT(*) AS n FROM sc_ga a GROUP BY {expr} ORDER BY n", [[1],[2],[3]]),
                 step(f"SELECT COUNT(*) AS n,GROUP_CONCAT(a.id ORDER BY a.id) FROM sc_ga a GROUP BY {expr} ORDER BY n",
                      [[1,"4"],[2,"5,6"],[3,"1,2,3"]]),
                 step("SELECT b.g,COUNT(*) AS n,GROUP_CONCAT(a.id ORDER BY a.id) FROM sc_ga a LEFT JOIN\n"
                      "(SELECT k,MAX(score) AS g FROM sc_gb GROUP BY k) b ON b.k=a.k GROUP BY b.g ORDER BY n",
                      [[6,1,"4"],[None,2,"5,6"],[9,3,"1,2,3"]]),
                 step(f"SELECT a.id,COUNT(*) AS n FROM sc_ga a GROUP BY {expr} ORDER BY n", error=1055)],
                ["DROP TABLE sc_gb","DROP TABLE sc_ga"], terms=["相关分组"])


def not_like():
    expr = "v NOT LIKE 'a!_%' ESCAPE '!'"
    return case("not-like", "NOT LIKE", ["op.operator_not-like.NOT LIKE","15.2-SELECT-WHERE"],
                "string-comparison-functions",
                "显式转义下划线，百分号仍是通配符。比较投影三值和 WHERE 的保留行，再与不转义的写法对照。",
                [step("CREATE TABLE sc_pat(id INT PRIMARY KEY,v VARCHAR(12) CHARACTER SET utf8mb4 "
                      "COLLATE utf8mb4_bin) ENGINE=InnoDB"),
                 step("INSERT INTO sc_pat VALUES (1,'a_x'),(2,'ab'),(3,'A_x'),(4,''),(5,NULL),(6,'a_')"),
                 step(f"SELECT id,{expr} FROM sc_pat ORDER BY id", [[1,0],[2,1],[3,1],[4,1],[5,None],[6,0]]),
                 step(f"SELECT id FROM sc_pat WHERE {expr} ORDER BY id", [[2],[3],[4]]),
                 step("SELECT id FROM sc_pat WHERE v NOT LIKE 'a_%' ORDER BY id", [[3],[4]])],
                ["DROP TABLE sc_pat"])


def functions():
    dates = "date-and-time-functions"
    math = "mathematical-functions"
    return [
        case("week", "WEEK", ["fn.WEEK"], dates,
             "显式指定周模式，避免依赖 default_week_format。跨年周对照允许第 0 周的模式 1 与 ISO 模式 3。",
             [step("SELECT WEEK('2021-01-01',1),WEEK('2021-01-01',3),WEEK('2021-01-04',3),WEEK(NULL,3)",
                   [[0,53,1,None]]),
              step("SELECT WEEK('2023-01-01',0),WEEK('2023-01-01',1)", [[1,0]])]),
        case("dayofyear", "DAYOFYEAR", ["fn.DAYOFYEAR"], dates,
             "比较平年与闰年的三月一日，并核闰日、年首、年末和 NULL。",
             [step("SELECT DAYOFYEAR('2024-01-01'),DAYOFYEAR('2024-02-29'),DAYOFYEAR('2024-03-01'),"
                   "DAYOFYEAR('2023-03-01'),DAYOFYEAR('2024-12-31'),DAYOFYEAR(NULL)", [[1,60,61,60,366,None]])]),
        case("replace-str", "REPLACE 字符串函数", ["fn.REPLACE"], "string-functions",
             "区分大小写，替换所有不重叠的匹配，含多字节、删除与 NULL。与写表语句 REPLACE 分开。",
             [step("SELECT REPLACE('aAa','a','x'),REPLACE('aaaa','aa','b'),REPLACE('甲乙甲','甲','丙')",
                   [["xAx","bb","丙乙丙"]]),
              step("SELECT REPLACE('aba','b',''),REPLACE('abc','z','x'),REPLACE('abc',NULL,'x')",
                   [["aa","abc",None]])]),
        case("floor", "FLOOR", ["fn.FLOOR"], math,
             "负小数向负无穷取整。用精确十进制比较向下取整和向零截断。",
             [step("SELECT FLOOR(-1.01),TRUNCATE(-1.01,0),FLOOR(-1.00),FLOOR(0),FLOOR(1.99),FLOOR(NULL)",
                   [[-2,-1,-1,0,1,None]])]),
        case("rand", "RAND", ["fn.RAND"], math,
             "一次生成后保存样本，再判断同种子同位置复现和半开区间。只比较同一版本内的结果，不要求不同种子必然互异，也不据此推断均匀性。",
             [step("SET @sc_a=RAND(17),@sc_b=RAND(17),@sc_c=RAND(23),@sc_d=RAND()"),
              step("SELECT @sc_a=@sc_b, @sc_a>=0 AND @sc_a<1, @sc_b>=0 AND @sc_b<1, "
                   "@sc_c>=0 AND @sc_c<1, @sc_d>=0 AND @sc_d<1", [[1,1,1,1,1]]),
              step("SELECT RAND(17)=@sc_a", [[1]])]),
    ]


def add_varchar():
    read = "SELECT id,v,CHAR_LENGTH(v),OCTET_LENGTH(v) FROM sc_add ORDER BY id"
    old = [[1,"",0,0],[2,"",0,0]]
    return case("add-varchar-not-null", "增加 VARCHAR(20) NOT NULL 列", ["15.1-ALTER-TABLE"],
                "alter-table data-type-defaults sql-mode",
                "向非空表追加无显式默认值的非空列。核对已有两行、列定义、20 个汉字的写入与字节数。"
                "严格模式下分别省略该列、写入 NULL 或超长字符串，失败后核对行集。",
                [step("SET SESSION sql_mode='STRICT_ALL_TABLES'"),
                 step("CREATE TABLE sc_add(id INT PRIMARY KEY) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"),
                 step("INSERT INTO sc_add VALUES (1),(2)"),
                 step("ALTER TABLE sc_add ADD COLUMN v VARCHAR(20) NOT NULL"),
                 step("SELECT ORDINAL_POSITION,COLUMN_TYPE,IS_NULLABLE,COLUMN_DEFAULT,CHARACTER_MAXIMUM_LENGTH\n"
                      "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_add' "
                      "AND COLUMN_NAME='v'", [[2,"varchar(20)","NO",None,20]]),
                 step(read, old),
                 step("INSERT INTO sc_add VALUES (3,REPEAT('字',20))"),
                 step("INSERT INTO sc_add(id) VALUES (4)", error=1364),
                 step("INSERT INTO sc_add VALUES (5,NULL)", error=1048),
                 step("INSERT INTO sc_add VALUES (6,REPEAT('字',21))", error=1406),
                 step(read, old + [[3,"字"*20,20,60]])],
                ["DROP TABLE sc_add"], terms=["ADD COLUMN VARCHAR(20) NOT NULL"])


def quantified_comparisons():
    ops = ["=", ">", "<", ">=", "<=", "<>", "!="]
    # Expected vectors in projection order, independent of the target server.
    mixed = [[1,0,0,1,0,1,1,1], [2,1,0,1,1,1,1,1], [3,0,1,1,1,1,1,1],
             [4,1,1,0,1,1,1,1], [5,0,1,0,1,0,1,1], [None]*8]
    duplicate = [[1,0,0,1,0,1,1,1], [2,1,0,0,1,1,0,0], [3,0,1,0,1,0,1,1],
                 [4,0,1,0,1,0,1,1], [5,0,1,0,1,0,1,1], [None]*8]
    nullable = [[v, *(None if b == 0 else b for b in bits)] for v, *bits in mixed]
    empty = [[v] + [0]*7 for v,*_ in mixed]
    steps = [
        step("CREATE TABLE sc_cmp_l(id INT PRIMARY KEY,s1 INT) ENGINE=InnoDB"),
        step("CREATE TABLE sc_cmp_r(s1 INT) ENGINE=InnoDB"),
        step("INSERT INTO sc_cmp_l VALUES (1,1),(2,2),(3,3),(4,4),(5,5),(6,NULL)"),
        step("INSERT INTO sc_cmp_r VALUES (2),(2),(4),(NULL)"),
    ]
    for q in ("ANY", "SOME"):
        for clause, expected in [(" WHERE s1=2",duplicate), (" WHERE s1 IS NOT NULL",mixed),
                                 ("",nullable), (" WHERE s1<0",empty)]:
            columns = ",\n ".join(f"s1 {op} {q} (SELECT s1 FROM sc_cmp_r{clause})" for op in ops)
            steps.append(step(f"SELECT s1,\n {columns}\nFROM sc_cmp_l ORDER BY id", expected))
        steps.append(step(f"SELECT s1 FROM sc_cmp_l WHERE s1 <> {q} (SELECT s1 FROM sc_cmp_r) ORDER BY s1",
                          [[1],[2],[3],[4],[5]]))
    return case("quantified-comparisons", "ANY 与 SOME 七种比较", ["15.2-QUANTIFIED-SUBQUERY"],
                "any-in-some-subqueries comparisons-using-subqueries",
                "首列为左值，随后依次为 =、>、<、>=、<=、<>、!=。对照重复值、不同值、含 NULL 和空集，"
                "同时核三值投影与 <> ANY、<> SOME 的过滤结果。右侧含 2 和 4 时，左值 2 仍满足至少一次不等。",
                steps, ["DROP TABLE sc_cmp_r","DROP TABLE sc_cmp_l"], terms=["<> SOME","<> ANY","ANY SOME"])


def limit_subquery():
    steps = [
        step("CREATE TABLE sc_lim_l(id INT PRIMARY KEY) ENGINE=InnoDB"),
        step("CREATE TABLE sc_lim_r(id INT PRIMARY KEY) ENGINE=InnoDB"),
        step("INSERT INTO sc_lim_l VALUES (1),(2),(3),(4)"),
        step("INSERT INTO sc_lim_r VALUES (2),(4)"),
    ]
    source = "SELECT id FROM sc_lim_r"
    limited = source + " ORDER BY id LIMIT 1"
    for op, full, first in [("IN",[2,4],[2]), ("NOT IN",[1,3],[1,3,4]),
                            ("< ANY",[1,2,3],[1]), ("> ALL",[],[3,4])]:
        prefix = f"SELECT id FROM sc_lim_l WHERE id {op} ("
        steps += [step(prefix + source + ") ORDER BY id", [[v] for v in full]),
                  step(prefix + limited + ") ORDER BY id", error=1235),
                  step(prefix + f"SELECT id FROM ({limited}) AS picked) ORDER BY id", [[v] for v in first])]
    return case("limit-subquery", "子查询内 LIMIT 对照",
                ["15.2-SUBQUERIES","15.2-IN-SUBQUERY","15.2-QUANTIFIED-SUBQUERY"],
                "subquery-restrictions derived-tables any-in-some-subqueries all-subqueries",
                "分别对 IN、NOT IN、ANY、ALL 比较完整右集、直接 LIMIT 负例和派生表内排序取首行。"
                "完整右集是 2 和 4，派生表只返回 2。检查空结果和失败后的下一条查询。",
                steps, ["DROP TABLE sc_lim_r","DROP TABLE sc_lim_l"],
                terms=["NOT IN LIMIT","IN LIMIT","ANY LIMIT","ALL LIMIT"])


def designs():
    return [partition("RANGE","KEY"), partition("LIST","HASH"), partition("LIST","KEY"),
            view(), fulltext(), defaults(), hash_join(), group_by(), not_like(), *functions(),
            add_varchar(), quantified_comparisons(), limit_subquery()]


def cases():
    if __package__:
        from . import regression_cases
        from .simple_results import annotate
    else:
        import regression_cases
        from simple_results import annotate
    return annotate(designs() + regression_cases.cases())


def by_topic():
    result = {}
    for item in cases():
        for topic in item["topic_ids"]:
            result.setdefault(topic, []).append(item)
    return result


def revise_gaps(entry):
    if entry["id"] == "15.1-DROP-INDEX":
        entry["omissions"] = ["FULLTEXT 删除已补双写法，验证状态见补充用例 drop-fulltext。SPATIAL 删除仍待展开。"
                              if g == "未展开：FULLTEXT 与 SPATIAL 索引的删除" else g
                              for g in entry["omissions"]]
