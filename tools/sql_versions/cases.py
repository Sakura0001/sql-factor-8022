"""Explicit endpoint contracts. An integer denotes errno, a list denotes exact rows."""

from . import BASE, BREADTH, SIMPLE, TARGET, lines

NEW = "8.0.45 新增"
CHANGE = "8.0.45 变化"
COMMON = "两版共有"


def step(sql, old=0, new=None, conn="A"):
    return {"sql": sql, "conn": conn, "expect": {BASE: old, TARGET: old if new is None else new}}


def extra(sql, result=0, conn="A"):
    return step(sql, None, result, conn)


def case(key, name, module, refs, node, focus, *steps, label=NEW, condition=""):
    return {
        "id": "pair." + key,
        "name": name,
        "module": module,
        "refs": refs.split(),
        "label": label,
        "source": "https://dev.mysql.com/doc/refman/8.0/en/" + node + ".html",
        "condition": condition,
        "focus": focus,
        "steps": list(steps),
    }


def baseline():
    for name, expr, result in [
        ("char-length", "CHAR_LENGTH(b)", [[None], [0], [1]]),
        ("is-null", "b IS NULL", [[1], [0], [0]]),
    ]:
        yield case(
            name,
            expr,
            "类型",
            "lvl.shared.observer-function." + name,
            "string-functions",
            "同一观察列对照 NULL、空串和一个三字节字符，读取结果按主键排序。",
            step("CREATE TABLE t(id INT PRIMARY KEY,b VARCHAR(4))"),
            step("INSERT INTO t VALUES(1,NULL),(2,''),(3,'中')"),
            step(f"SELECT {expr} FROM t ORDER BY id", result),
            label=COMMON,
        )
    yield case(
        "warning",
        "IGNORE 后的 Warning 1048",
        "DML",
        "lvl.T-binary-varwidth.diagnostics-capture.warning-1048 15.2-INSERT-IGNORE",
        "show-warnings",
        "空值写入 NOT NULL 与 IGNORE 组合，核告警级别、代码与实际存储字节。",
        step("CREATE TABLE t(b VARBINARY(4) NOT NULL)"),
        step("INSERT IGNORE INTO t VALUES(NULL)", {"diagnostics": [["Warning", 1048]]}),
        step("SELECT HEX(b),b IS NULL FROM t", [["", 0]]),
        label=COMMON,
    )
    yield case(
        "error",
        "缺表的 Error 1146",
        "DQL",
        "lvl.T-binary-varwidth.diagnostics-capture.error-1146 15.7-SHOW-WARNINGS",
        "show-warnings",
        "拒绝访问缺失表，区分错误与同会话的诊断记录。",
        step("SELECT * FROM absent", {"errno": 1146, "diagnostics": [["Error", 1146]]}),
        label=COMMON,
    )
    # Distinguish binary/unary minus and assignment/comparison, even for the same spelling.
    examples = [
        ("6 & 3", 2),
        ("2>1", 1),
        ("8 >> 2", 2),
        ("2>=2", 1),
        ("2<1", 0),
        ("1<>2,1!=2", (1, 1)),
        ("1 << 3", 8),
        ("1<=2", 1),
        ("NULL <=> NULL", 1),
        ("7 % 4,7 MOD 4", (3, 3)),
        ("2*3", 6),
        ("2+3", 5),
        ("2-3", -1),
        ("-2", -2),
        ("j->'$.x' FROM t", '"a"'),
        ("j->>'$.x' FROM t", "a"),
        ("6/2", 3),
        ("@v:=7", 7),
        ("@v", 7),
        ("7=8", 0),
        ("3 ^ 5", 6),
        ("1 AND 0,1 && 0", (0, 0)),
        ("2 BETWEEN 1 AND 2", 1),
        ("HEX(BINARY 'A')", "41"),
        ("CASE WHEN 1 THEN 3 END", 3),
        ("7 DIV 3", 2),
        ("EXISTS(SELECT 1)", 1),
        ("2 IN(1,NULL)", None),
        ("1 IS TRUE", 1),
        ("0 IS NOT TRUE", 1),
        ("0 IS NOT NULL", 1),
        ("NULL IS NULL", 1),
        ("'ab' LIKE 'a_'", 1),
        ("1 MEMBER OF(JSON_ARRAY(1,2))", 1),
        ("NOT 0,!0", (1, 1)),
        ("3 NOT BETWEEN 1 AND 2", 1),
        ("NOT EXISTS(SELECT 1 WHERE FALSE)", 1),
        ("2 NOT IN(1,NULL)", None),
        ("'a' NOT LIKE 'b'", 1),
        ("'a' NOT REGEXP '^b'", 1),
        ("0 OR 1,0 || 1", (1, 1)),
        ("'a' REGEXP '^a'", 1),
        ("'a' RLIKE '^a'", 1),
        ("'Smith' SOUNDS LIKE 'Smyth'", 1),
        ("1 XOR 1", 0),
        ("2 | 1", 3),
        ("~0", 18446744073709551615),
    ]
    operators = [x for x in lines(BREADTH) if x["kind"] == "operator"]
    if len(operators) != len(examples):
        raise ValueError("Check operator cases")
    for op, (expr, value) in zip(operators, examples):
        setup = []
        if "FROM t" in expr:
            setup = [step("CREATE TABLE t(j JSON)"), step("INSERT INTO t VALUES(JSON_OBJECT('x','a'))")]
        if expr == "@v":
            setup = [step("SET @v=7")]
        row = list(value) if isinstance(value, tuple) else [value]
        item = case(
            op["id"],
            op["name"],
            "运算符",
            "",
            op["manual_nodes"][0],
            "默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。",
            *setup,
            step("SELECT " + expr, [row]),
            label=COMMON,
        )
        item.update(refs=[op["id"]], source=op["official"])
        yield item


def ddl():
    create = "15.1-CREATE-TABLE"
    alter = "15.1-ALTER-TABLE"
    inv = "excluded.15.1.20.10"
    yield case(
        "invisible",
        "INVISIBLE COLUMNS",
        "DDL",
        f"{inv} {create} {create}#column-visible 15.2-INSERT 15.2-SELECT",
        "invisible-columns",
        "列清单省略时取默认值，星号隐藏列，显式读取和唯一键仍生效。",
        step("CREATE TABLE t(id INT PRIMARY KEY, k INT INVISIBLE DEFAULT 7 UNIQUE)", 1064, 0),
        extra("INSERT INTO t VALUES(1)"),
        extra("SELECT * FROM t", [[1]]),
        extra("SELECT id,k FROM t", [[1, 7]]),
        extra("INSERT INTO t VALUES(2)", 1062),
        extra("SELECT id,k FROM t", [[1, 7]]),
    )
    yield case(
        "visibility",
        "ALTER COLUMN SET INVISIBLE / VISIBLE",
        "DDL",
        f"{inv} {alter} {alter}#set-visible 15.1-CREATE-TABLE-LIKE",
        "invisible-columns",
        "隐藏后 LIKE 副本保留属性，原表恢复可见时旧值不变。全表列均隐藏应拒绝。",
        step("CREATE TABLE t(a INT,b INT)"),
        step("INSERT INTO t VALUES(1,2)"),
        step("ALTER TABLE t ALTER COLUMN b SET INVISIBLE", 1064, 0),
        extra("ALTER TABLE t ALTER COLUMN a SET INVISIBLE", 4028),
        extra("CREATE TABLE u LIKE t"),
        extra("INSERT INTO u VALUES(3)"),
        extra("SELECT * FROM u", [[3]]),
        extra("ALTER TABLE t ALTER COLUMN b SET VISIBLE"),
        extra("SELECT * FROM t", [[1, 2]]),
    )
    gipk = f"excluded.15.1.20.11 {create} {create}#gipk"
    enable = step("SET SESSION sql_generate_invisible_primary_key=ON", 1193, 0)
    yield case(
        "gipk",
        "GENERATED INVISIBLE PRIMARY KEYS",
        "DDL",
        gipk + " 15.7-SHOW-INDEX 15.7-SHOW-COLUMNS",
        "create-table-gipks",
        "开关开启后核无主键表的自增主键、星号投影和元数据隐藏开关，物理列仍可显式访问。",
        enable,
        extra("CREATE TABLE t(v INT) ENGINE=InnoDB"),
        extra("INSERT INTO t VALUES(8),(9)"),
        extra("SELECT * FROM t ORDER BY v", [[8], [9]]),
        extra("SELECT my_row_id,v FROM t ORDER BY v", [[1, 8], [2, 9]]),
        extra(
            "SELECT column_name,column_key,extra FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='t' ORDER BY ordinal_position",
            [["my_row_id", "PRI", "auto_increment INVISIBLE"], ["v", "", ""]],
        ),
        extra("SET SESSION show_gipk_in_create_table_and_information_schema=OFF"),
        extra(
            "SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t'",
            [[0]],
        ),
        extra("SELECT my_row_id FROM t ORDER BY 1", [[1], [2]]),
    )
    yield case(
        "gipk-control",
        "GIPK 主键与保留名冲突",
        "DDL",
        gipk,
        "create-table-gipks",
        "已有显式主键时不再生成。没有主键但 my_row_id 被占用时核建表失败。",
        enable,
        extra("CREATE TABLE t(id INT PRIMARY KEY) ENGINE=InnoDB"),
        extra(
            "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='t'",
            [[1]],
        ),
        extra("CREATE TABLE u(my_row_id INT) ENGINE=InnoDB", 4108),
    )
    for key, operation, read, expected in [
        ("first", "ADD COLUMN k INT DEFAULT 3 FIRST", "SELECT * FROM t", [[3, 1, 2]]),
        ("after", "ADD COLUMN k INT DEFAULT 3 AFTER id", "SELECT * FROM t", [[1, 3, 2]]),
        ("drop", "DROP COLUMN v", "SELECT * FROM t", [[1]]),
        ("mixed", "DROP COLUMN v, ADD COLUMN k INT DEFAULT 4 FIRST", "SELECT * FROM t", [[4, 1]]),
    ]:
        yield case(
            "instant-" + key,
            operation + " ALGORITHM=INSTANT",
            "DDL",
            alter,
            "innodb-online-ddl-operations",
            "旧行留存，显式禁止算法回退，单次 ALTER 增加一个行版本。重建后行版本归零。",
            step("CREATE TABLE t(id INT PRIMARY KEY,v INT) ENGINE=InnoDB"),
            step("INSERT INTO t VALUES(1,2)"),
            step(f"ALTER TABLE t {operation}, ALGORITHM=INSTANT", 1845, 0),
            step(read, [[1, 2]], expected),
            extra(
                "SELECT TOTAL_ROW_VERSIONS FROM information_schema.innodb_tables WHERE name=CONCAT(DATABASE(),'/t')",
                [[1]],
            ),
            extra("ALTER TABLE t FORCE, ALGORITHM=INPLACE"),
            extra(
                "SELECT TOTAL_ROW_VERSIONS FROM information_schema.innodb_tables WHERE name=CONCAT(DATABASE(),'/t')",
                [[0]],
            ),
        )
    yield case(
        "instant-end",
        "INSTANT 末尾加列",
        "DDL",
        alter,
        "innodb-online-ddl-operations",
        "对照非末尾加列和删列，检查旧行的新增默认值。",
        step("CREATE TABLE t(a INT)"),
        step("INSERT INTO t VALUES(1)"),
        step("ALTER TABLE t ADD COLUMN b INT DEFAULT 5, ALGORITHM=INSTANT"),
        step("SELECT * FROM t", [[1, 5]]),
        label=COMMON,
    )
    yield case(
        "instant-limit",
        "INSTANT 行版本上限 64 / 65",
        "DDL",
        alter,
        "innodb-online-ddl-operations",
        "交替加删列累计 64 次。第 65 次显式 INSTANT 失败后检查行，重建清零并重试。",
        step("CREATE TABLE t(id INT PRIMARY KEY)"),
        step("INSERT INTO t VALUES(1)"),
        step(
            "SELECT TOTAL_ROW_VERSIONS FROM information_schema.innodb_tables WHERE name=CONCAT(DATABASE(),'/t')",
            1054,
            [[0]],
        ),
        *(
            extra(
                "ALTER TABLE t "
                + ("DROP COLUMN k" if i % 2 else "ADD COLUMN k INT FIRST")
                + ", ALGORITHM=INSTANT"
            )
            for i in range(64)
        ),
        extra(
            "SELECT TOTAL_ROW_VERSIONS FROM information_schema.innodb_tables WHERE name=CONCAT(DATABASE(),'/t')",
            [[64]],
        ),
        extra("ALTER TABLE t ADD COLUMN k INT FIRST, ALGORITHM=INSTANT", 4092),
        extra("SELECT * FROM t", [[1]]),
        extra("ALTER TABLE t FORCE, ALGORITHM=INPLACE"),
        extra("ALTER TABLE t ADD COLUMN k INT FIRST, ALGORITHM=INSTANT"),
        extra("SELECT * FROM t", [[None, 1]]),
    )
    for obj, ref, setup, definition, after in [
        (
            "PROCEDURE",
            "CREATE-PROCEDURE",
            (),
            "PROCEDURE p() SELECT 1",
            [
                extra(
                    "SELECT ROUTINE_DEFINITION FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_NAME='p'",
                    [["SELECT 1"]],
                )
            ],
        ),
        (
            "FUNCTION",
            "CREATE-FUNCTION-STORED",
            (),
            "FUNCTION f() RETURNS INT DETERMINISTIC RETURN 1",
            [extra("SELECT f()", [[1]])],
        ),
        (
            "TRIGGER",
            "CREATE-TRIGGER",
            [step("CREATE TABLE t(a INT)")],
            "TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET NEW.a=1",
            [extra("INSERT INTO t VALUES(3)"), extra("SELECT a FROM t", [[1]])],
        ),
    ]:
        sql = definition.replace(obj + " ", obj + " IF NOT EXISTS ", 1)
        yield case(
            "if-" + obj.lower(),
            f"CREATE {obj} IF NOT EXISTS",
            "DDL",
            f"15.1-{ref} 15.1-{ref}#if-not-exists",
            "create-trigger" if obj == "TRIGGER" else "create-procedure",
            "首次创建后以不同定义重试，读取原定义或执行原逻辑，不能静默替换。",
            *setup,
            step("CREATE " + sql, 1064, 0),
            extra("CREATE " + sql[:-1] + "2"),
            *after,
        )
    yield case(
        "if-udf",
        "CREATE FUNCTION IF NOT EXISTS … SONAME",
        "DDL",
        "15.1-CREATE-FUNCTION-LOADABLE 15.1-CREATE-FUNCTION-LOADABLE#if-not-exists",
        "create-function-loadable",
        "指定不存在的库文件，核语法拒绝与进入加载阶段的错误，确认未登记函数。未验证加载成功。",
        step(
            "CREATE FUNCTION IF NOT EXISTS missing_pair RETURNS STRING SONAME 'missing_pair.so'", 1064, 1126
        ),
        step(
            "SELECT COUNT(*) FROM performance_schema.user_defined_functions WHERE UDF_NAME='missing_pair'",
            [[0]],
        ),
    )
    original = next(c for c in lines(SIMPLE) if c["case_id"] == "reg-rare-engine")
    yield case(
        "keyring",
        "ALTER INSTANCE RELOAD KEYRING",
        "DDL",
        "15.1-ALTER-INSTANCE 15.1-ALTER-INSTANCE#reload-keyring",
        "alter-instance",
        "沿用 reg-rare-engine 的全部 SQL。区分语法不识别和未配置组件，最后核目标版本。未验证重载成功。",
        *(step(s["sql"], s.get("expect_rows", s["expect_errno"])) for s in original["steps"][:-2]),
        step(original["steps"][-2]["sql"], 1064, 4035),
        step("SELECT VERSION()", [[BASE]], [[TARGET]]),
        condition="无 NDB、无已配置的 keyring 组件",
    )
    for key, ref, setup, sql, name in [
        (
            "table",
            "CREATE-TABLE",
            [],
            "CREATE TABLE t(id INT) ENGINE=InnoDB AUTOEXTEND_SIZE=8M",
            "CONCAT(DATABASE(),'/t')",
        ),
        (
            "create",
            "CREATE-TABLESPACE",
            [],
            "CREATE TABLESPACE tsnew ADD DATAFILE 'tsnew.ibd' AUTOEXTEND_SIZE=8M ENGINE=InnoDB",
            "'tsnew'",
        ),
        (
            "alter",
            "ALTER-TABLESPACE",
            [step("CREATE TABLESPACE tsold ADD DATAFILE 'tsold.ibd' ENGINE=InnoDB")],
            "ALTER TABLESPACE tsold AUTOEXTEND_SIZE=8M",
            "'tsold'",
        ),
    ]:
        option = "table-autoextend" if key == "table" else "autoextend"
        yield case(
            "autoextend-" + key,
            ref.replace("-", " ") + " AUTOEXTEND_SIZE",
            "DDL",
            f"15.1-{ref} 15.1-{ref}#{option}",
            "innodb-tablespace-autoextend-size",
            "8 MiB 步长按字节回查元数据。旧端建表空间已可解析，ALTER 受密钥环环境影响，不推断物理扩容时机。",
            *setup,
            step(sql, {"create": 0, "alter": 3185, "table": 1064}[key], 0),
            step(
                f"SELECT AUTOEXTEND_SIZE FROM information_schema.innodb_tablespaces WHERE NAME={name}",
                1054,
                [[8388608]],
            ),
        )
    for name in ("USER", "CURRENT_USER", "SESSION_USER", "SYSTEM_USER"):
        yield case(
            "default-" + name,
            "DEFAULT (" + name + "())",
            "DDL",
            f"{create} fn.{name}",
            "information-functions",
            "VARCHAR 表达式默认值省略写，比较存储值与同会话调用，不记录账户字面值。",
            step(f"CREATE TABLE t(v VARCHAR(128) DEFAULT ({name}()))", 3770, 0),
            extra("INSERT INTO t VALUES()"),
            extra(f"SELECT v={name}() FROM t", [[1]]),
        )


def queries():
    left = "VALUES ROW(1),ROW(1),ROW(1),ROW(2),ROW(NULL)"
    right = "VALUES ROW(1),ROW(1),ROW(NULL)"
    for op, ref, rows, multiset in [
        ("INTERSECT", "excluded.15.2.8", [[None], [1]], [[None], [1], [1]]),
        ("EXCEPT", "excluded.15.2.4", [[2]], [[1], [2]]),
    ]:
        for mode, result in [("", rows), (" DISTINCT", rows), (" ALL", multiset)]:
            yield case(
                op + mode.strip(),
                op + mode,
                "DQL",
                f"{ref} 15.2-SET-OPERATIONS 15.2-VALUES",
                "set-operations",
                "两侧含重复值和 NULL，按序核每个值的重数。ALL 分别取最小重数或非负差。",
                step(f"{left} {op}{mode} {right} ORDER BY column_0", 1064, result),
            )
    yield case(
        "precedence",
        "INTERSECT 与 UNION 优先级",
        "DQL",
        "15.2-UNION excluded.15.2.8",
        "set-operations",
        "只加括号改变结合顺序，比较完整行集。",
        step("SELECT 1 UNION SELECT 2 INTERSECT SELECT 2 ORDER BY 1", 1064, [[1], [2]]),
        step("(SELECT 1 UNION SELECT 2) INTERSECT SELECT 2", 1064, [[2]]),
    )
    yield case(
        "insert-set",
        "INSERT SELECT 与 TABLE / EXCEPT",
        "DML",
        "15.2-INSERT-SELECT 15.2-TABLE excluded.15.2.4",
        "set-operations",
        "写入集合差后校验主键，回滚后检查未残留。",
        step("CREATE TABLE t(id INT PRIMARY KEY)"),
        step("CREATE TABLE u LIKE t"),
        step("INSERT INTO t VALUES(1),(2)"),
        step("START TRANSACTION"),
        step("INSERT INTO u TABLE t EXCEPT SELECT 1", 1064, 0),
        step("TABLE u", [], [[2]]),
        step("ROLLBACK"),
        step("TABLE u", []),
    )
    yield case(
        "nest",
        "括号查询嵌套 ORDER BY / LIMIT",
        "DQL",
        "15.2-PARENTHESIZED-QUERY-EXPRESSIONS 15.2-SELECT-ORDER-BY-LIMIT",
        "parenthesized-query-expressions",
        "内层降序取两行，外层再升序取一行。",
        step(
            "(SELECT 1 AS v UNION SELECT 3 UNION SELECT 2 ORDER BY v DESC LIMIT 2) ORDER BY v LIMIT 1",
            1235,
            [[2]],
        ),
    )
    yield case(
        "keyword",
        "INTERSECT 保留字",
        "DQL",
        "excluded.15.2.8 15.2-SELECT",
        "keywords",
        "同名别名加引号与裸写对照，升级时检查已有标识符。",
        step("SELECT 1 AS intersect", [[1]], 1064),
        step("SELECT 1 AS `intersect`", [[1]]),
        label=CHANGE,
    )
    tables = [
        step("CREATE TABLE t(i INT)"),
        step("CREATE TABLE u(i INT)"),
        step("INSERT INTO t VALUES(1),(2)"),
        step("INSERT INTO u VALUES(2),(3)"),
    ]
    sql = "SELECT i,(SELECT u.i FROM u WHERE u.i=t.i) FROM t ORDER BY i"
    yield case(
        "correlated",
        "相关标量子查询转派生表",
        "DQL",
        "15.2-CORRELATED-SUBQUERY 15.2-DERIVED-TABLE 15.8-EXPLAIN",
        "correlated-subqueries",
        "开关开启后核执行计划和外行 NULL 补齐。重复匹配仍须报 1242。",
        *tables,
        step("SET optimizer_switch='subquery_to_derived=on'"),
        step("EXPLAIN " + sql, {"contains": ["DEPENDENT SUBQUERY"]}, {"contains": ["DERIVED"]}),
        step(sql, [[1, None], [2, 2]]),
        step("INSERT INTO u VALUES(2)"),
        step(sql, 1242),
    )
    sql = "SELECT i FROM (SELECT i FROM t UNION ALL SELECT i FROM u) d WHERE i=2"
    yield case(
        "union-push",
        "UNION ALL 派生条件下推",
        "DQL",
        "15.2-UNION 15.2-DERIVED-TABLE 15.8-EXPLAIN",
        "derived-condition-pushdown-optimization",
        "检查分支自身是否出现过滤条件，开关前后保留两条重复行。",
        *tables,
        step("SET optimizer_switch='derived_condition_pushdown=on'"),
        step(
            "EXPLAIN FORMAT=TREE " + sql,
            {"contains": ["Index lookup on d", "i=2"]},
            {"contains": ["t.i = 2", "u.i = 2"]},
        ),
        step(sql, [[2], [2]]),
        step("SET optimizer_switch='derived_condition_pushdown=off'"),
        step("EXPLAIN FORMAT=TREE " + sql, {"contains": ["lookup on d", "i=2"]}),
        step(sql, [[2], [2]]),
    )
    sql = "SELECT MATCH(s) AGAINST('word') FROM t GROUP BY s WITH ROLLUP"
    yield case(
        "rollup",
        "MATCH 与 ROLLUP 列",
        "DQL",
        "15.2-SELECT-GROUP-BY fn.MATCH",
        "fulltext-restrictions",
        "移除 ROLLUP 后应能查询。记录启用 ROLLUP 后的拒绝路径。",
        step("CREATE TABLE t(s VARCHAR(30), FULLTEXT(s))"),
        step(sql.replace(" WITH ROLLUP", ""), []),
        extra(sql, 4075),
        label=CHANGE,
        condition="ROLLUP 拒绝路径仅在目标端验证",
    )
    for n in (127, 128):
        sql = "SELECT " + ",".join(f"ROW_NUMBER() OVER (ORDER BY {i}+0)" for i in range(n))
        yield case(
            f"window-{n}",
            f"窗口数量 {n}",
            "DQL",
            "15.2-SELECT-WINDOW fn.ROW_NUMBER",
            "window-function-restrictions",
            "单个查询块内独立窗口数量的边界。",
            extra(sql, [[1] * n] if n == 127 else 4086),
            label=CHANGE,
            condition="仅在目标端验证窗口数量边界",
        )


def functions():
    p = "ST_GeomFromText('LINESTRING(0 0,4 0)')"
    q = "ST_GeomFromText('LINESTRING(0 1,4 1)')"
    for name, expr, expected, node in [
        (
            "ST_COLLECT",
            "ST_NumGeometries(ST_Collect(p)) FROM (SELECT POINT(1,1) p UNION ALL SELECT POINT(1,1) UNION ALL SELECT NULL) d",
            2,
            "aggregate-functions",
        ),
        ("ST_FRECHETDISTANCE", f"ST_FrechetDistance({p},{q})", 1, "relation-functions-object-shapes"),
        ("ST_HAUSDORFFDISTANCE", f"ST_HausdorffDistance({p},{q})", 1, "relation-functions-object-shapes"),
        (
            "ST_LINEINTERPOLATEPOINT",
            f"ST_AsText(ST_LineInterpolatePoint({p},0.5))",
            "POINT(2 0)",
            "operator-functions",
        ),
        (
            "ST_LINEINTERPOLATEPOINTS",
            f"ST_NumGeometries(ST_LineInterpolatePoints({p},0.5))",
            2,
            "operator-functions",
        ),
        ("ST_POINTATDISTANCE", f"ST_AsText(ST_PointAtDistance({p},3))", "POINT(3 0)", "operator-functions"),
    ]:
        yield case(
            name,
            name,
            "函数",
            "unresolved." + name,
            "spatial-" + node,
            "使用 SRID 0 的确定坐标，核距离、插值位置或聚合后的成员数。",
            step("SELECT " + expr, 1305, [[expected]]),
        )
    yield case(
        "source-wait",
        "SOURCE_POS_WAIT",
        "函数",
        "unresolved.SOURCE_POS_WAIT",
        "replication-functions-synchronization",
        "未启动复制线程，NULL 参数立即返回，不验证同步或等待时长。",
        step("SELECT SOURCE_POS_WAIT(NULL,NULL)", 1305, [[None]]),
    )
    for name, expr in [
        ("CAST", "CAST(POINT(1,2) AS MULTIPOINT)"),
        ("CONVERT", "CONVERT(POINT(1,2),MULTIPOINT)"),
    ]:
        yield case(
            name,
            name + " 空间类型转换",
            "函数",
            f"fn.{name} 13-MULTIPOINT",
            "cast-functions",
            "单点转换后检查几何类型和首个成员。",
            step(
                f"SELECT ST_GeometryType({expr}), ST_AsText(ST_GeometryN({expr},1))",
                1064,
                [["MULTIPOINT", "POINT(1 2)"]],
            ),
        )
    point = "ST_GeomFromText('POINT(0 0)',4326)"
    other = "ST_GeomFromText('POINT(1 1)',4326)"
    for op, params in [("ST_BUFFER", point + ",1")] + [
        (name, point + "," + other)
        for name in ("ST_DIFFERENCE", "ST_INTERSECTION", "ST_SYMDIFFERENCE", "ST_UNION")
    ]:
        yield case(
            op,
            op + " 地理坐标系",
            "函数",
            f"fn.{op} 13-POINT",
            "spatial-operator-functions",
            "在 SRID 4326 下执行，检查输出仍使用同一坐标系。不推断任意几何组合。",
            step(f"SELECT ST_SRID({op}({params}))", 3618, [[4326]]),
        )
    yield case(
        "json-length",
        "JSON_LENGTH 通配符路径",
        "函数",
        "fn.JSON_LENGTH 13-JSON",
        "json-attribute-functions",
        "对照普通下标与数组星号，核多匹配的长度。",
        step("SELECT JSON_LENGTH('[1,2]','$[0]')", [[1]]),
        step("SELECT JSON_LENGTH('[1,2]','$[*]')", 3149, [[2]]),
    )
    yield case(
        "json-table",
        "JSON_TABLE 列名大小写",
        "DQL",
        "fn.JSON_TABLE 13-JSON",
        "json-table-functions",
        "两个投影列仅大小写不同。检查重复列拒绝与改名后的合法结果。",
        step(
            "SELECT * FROM JSON_TABLE('[1]','$[*]' COLUMNS(x INT PATH '$', X INT PATH '$')) j", [[1, 1]], 1060
        ),
        step("SELECT * FROM JSON_TABLE('[1]','$[*]' COLUMNS(x INT PATH '$', y INT PATH '$')) j", [[1, 1]]),
        label=CHANGE,
    )
    for kdf, arg in [("hkdf", "'context'"), ("pbkdf2_hmac", "1000")]:
        params = f"'sample-key','0123456789abcdef','{kdf}','salt',{arg}"
        yield case(
            kdf,
            "AES_ENCRYPT / AES_DECRYPT 参数 " + kdf,
            "函数",
            "fn.AES_ENCRYPT fn.AES_DECRYPT",
            "encryption-functions",
            "用固定测试字串校验扩展签名及往返值，不存储密钥材料或密文。",
            step("SET SESSION block_encryption_mode='aes-128-cbc'"),
            step(f"SELECT HEX(AES_DECRYPT(AES_ENCRYPT('abc',{params}),{params}))", 1582, [["616263"]]),
        )
    yield case(
        "epoch",
        "64 位 UNIX 时间范围",
        "函数",
        "fn.FROM_UNIXTIME fn.UNIX_TIMESTAMP",
        "date-and-time-functions",
        "在 UTC 时区比较 2038 边界前后及扩大后的上界。",
        step(
            "SELECT UNIX_TIMESTAMP('2038-01-19 03:14:08'), FROM_UNIXTIME(2147483648), FROM_UNIXTIME(32536771200)",
            [[0, None, None]],
            [[2147483648, "2038-01-19 03:14:08", None]],
        ),
        condition="64 位，+00:00",
    )
    yield case(
        "date-add",
        "DATE_ADD 参数返回类型",
        "预处理",
        "15.5-PREPARE fn.DATE_ADD",
        "date-and-time-functions",
        "按天加一，比较结果与协议列类型 DATETIME / DATE。",
        step("PREPARE s FROM 'SELECT DATE_ADD(?,INTERVAL 1 DAY)'"),
        step("SET @v='2020-02-28'"),
        step(
            "EXECUTE s USING @v",
            {"rows": [["2020-02-29 00:00:00"]], "types": [12]},
            {"rows": [["2020-02-29"]], "types": [10]},
        ),
        step("DEALLOCATE PREPARE s"),
        label=CHANGE,
    )
    yield case(
        "str-date",
        "STR_TO_DATE 非法月日",
        "函数",
        "fn.STR_TO_DATE",
        "date-and-time-functions",
        "同一模式检查 11 月 31 日，单独记录构建实测与系列手册的适用边界。",
        step(
            "SELECT CAST(STR_TO_DATE('2021-11-31','%Y-%m-%d') AS CHAR)",
            [["2021-11-31"]],
            {"rows": [[None]], "diagnostics": [["Warning", 1411]]},
        ),
        label=CHANGE,
    )
    yield case(
        "binary",
        "BINARY 前缀告警",
        "运算符",
        "op.operator_binary.BINARY",
        "cast-functions",
        "比较前缀与显式 CAST，单独核对弃用诊断。",
        step(
            "SELECT HEX(BINARY 'a')",
            {"rows": [["61"]], "diagnostics": []},
            {"rows": [["61"]], "diagnostics": [["Warning", 1287]]},
        ),
        step("SELECT HEX(CAST('a' AS BINARY))", {"rows": [["61"]], "diagnostics": []}),
        label=CHANGE,
    )


def management():
    yield case(
        "source",
        "CHANGE REPLICATION SOURCE TO",
        "复制",
        "excluded.15.4.2.3 15.4-CHANGE-MASTER-TO",
        "change-replication-source-to",
        "只配置临时通道，读取配置并重置。无 START，不连接来源。",
        step(
            "CHANGE REPLICATION SOURCE TO SOURCE_HOST='example.invalid', SOURCE_PORT=3311, SOURCE_DELAY=3 FOR CHANNEL 'pair'",
            1064,
            0,
        ),
        extra(
            "SELECT HOST,PORT FROM performance_schema.replication_connection_configuration WHERE CHANNEL_NAME='pair'",
            [["example.invalid", 3311]],
        ),
        extra("RESET REPLICA ALL FOR CHANNEL 'pair'"),
        extra(
            "SELECT COUNT(*) FROM performance_schema.replication_connection_configuration WHERE CHANNEL_NAME='pair'",
            [[0]],
        ),
    )
    yield case(
        "gtid",
        "GTID_ONLY 与定位前置条件",
        "复制",
        "excluded.15.4.2.3",
        "change-replication-source-to",
        "默认 gtid_mode=OFF，检查仅 GTID 复制配置被拒，不能当作复制验证。",
        step("SELECT @@gtid_mode", [["OFF"]]),
        step(
            "CHANGE REPLICATION SOURCE TO SOURCE_HOST='example.invalid',GTID_ONLY=1 FOR CHANNEL 'gtidpair'",
            1064,
            4065,
        ),
    )
    for action in ("COMMIT", "ROLLBACK"):
        yield case(
            "xa-" + action,
            "XA PREPARE 跨会话 " + action,
            "事务与锁",
            "15.3-XA-PREPARE 15.3-XA-" + action,
            "xa-states",
            "A 准备事务，B 先读不可见，再结束事务。核最终提交或回滚，旧端由 A 结束。",
            step("CREATE TABLE t(id INT PRIMARY KEY)"),
            step("XA START 'tx'"),
            step("INSERT INTO t VALUES(1)"),
            step("XA END 'tx'"),
            step("XA PREPARE 'tx'"),
            step("SELECT * FROM t", [], conn="B"),
            step(f"XA {action} 'tx'", 1397, 0, conn="B"),
            {"sql": f"XA {action} 'tx'", "conn": "A", "expect": {BASE: 0, TARGET: None}},
            step("SELECT * FROM t", [[1]] if action == "COMMIT" else [], conn="B"),
        )
    yield case(
        "explain",
        "explain_format 默认计划格式",
        "工具",
        "15.8-EXPLAIN",
        "explain",
        "改为 JSON 后核隐式格式和显式 TREE，ANALYZE 与 JSON 冲突时检查拒绝。",
        step("SET SESSION explain_format=JSON", 1193, 0),
        extra("EXPLAIN SELECT 1", {"contains": ["query_block"]}),
        extra("EXPLAIN ANALYZE SELECT 1", 1235),
        extra("EXPLAIN ANALYZE FORMAT=TREE SELECT 1", {"contains": ["actual time"]}),
    )
    hist = '{"buckets":[[1,0.5],[2,1.0]],"null-values":0.0,"sampling-rate":1.0,"histogram-type":"singleton","data-type":"int","number-of-buckets-specified":2,"collation-id":8,"last-updated":"2024-01-01 00:00:00.000000"}'
    yield case(
        "histogram",
        "ANALYZE TABLE UPDATE HISTOGRAM USING DATA",
        "管理",
        "15.7-ANALYZE-TABLE",
        "analyze-table",
        "指定两桶 JSON，同时核对状态行和字典回读，防止把执行返回码当作直方图已生效。",
        step("CREATE TABLE t(i INT)"),
        step(f"ANALYZE TABLE t UPDATE HISTOGRAM ON i USING DATA '{hist}'", 1064, {"contains": ["status"]}),
        step(
            "SELECT JSON_EXTRACT(HISTOGRAM,'$.buckets') FROM information_schema.column_statistics WHERE schema_name=DATABASE() AND table_name='t'",
            [],
            [["[[1, 0.5], [2, 1.0]]"]],
        ),
    )
    yield case(
        "bulk",
        "LOAD DATA ALGORITHM=BULK",
        "DML",
        "15.2-LOAD-DATA",
        "load-data",
        "仅测隔离实例禁止文件导入时的解析及拒绝阶段，验证未写行。不能推断支持批量导入。",
        step("CREATE TABLE t(i INT)"),
        step("LOAD DATA INFILE 'absent' INTO TABLE t ALGORITHM=BULK", 1064, 1290),
        step("SELECT COUNT(*) FROM t", [[0]]),
        label=CHANGE,
    )
    yield case(
        "reset",
        "RESET PERSIST IF EXISTS 组件变量",
        "管理",
        "15.7-RESET-PERSIST",
        "reset-persist",
        "仅在一次性实例尝试清除不存在的带点变量，观察语法和诊断。",
        step("RESET PERSIST IF EXISTS missing_pair.setting", 1064, 0),
    )


def collations():
    for language in ("nb", "nn", "sr_latn", "bs", "bg", "gl", "mn_cyrl"):
        for sensitivity, equal in (("ai_ci", 1), ("as_cs", 0)):
            name = f"utf8mb4_{language}_0900_{sensitivity}"
            yield case(
                name,
                name,
                "排序规则",
                "15.7-SHOW-COLLATION charset.utf8mb4",
                "charset-unicode-sets",
                "同一排序规则对比大小写和尾空格，另查 NO PAD。",
                step(
                    f"SELECT _utf8mb4'a' COLLATE {name}='A', _utf8mb4'a' COLLATE {name}='a '",
                    1273,
                    [[equal, 0]],
                ),
                step(
                    f"SELECT PAD_ATTRIBUTE FROM information_schema.collations WHERE collation_name='{name}'",
                    [],
                    [["NO PAD"]],
                ),
            )
    yield case(
        "utf8",
        "utf8 / utf8mb3 元数据名称",
        "字符集",
        "charset.utf8 15.7-SHOW-CHARACTER-SET",
        "charset-unicode-utf8mb3",
        "用旧名和别名声明同一字符集。核规范输出和实际字节，按排序规则编号对齐两端。",
        step("CREATE TABLE t(a VARCHAR(4) CHARACTER SET utf8,b VARCHAR(4) CHARACTER SET utf8mb3)"),
        step("INSERT INTO t VALUES('中','中')"),
        step(
            "SELECT CHARSET(a),CHARSET(b),COLLATION(a),COLLATION(b),HEX(a)=HEX(b) FROM t",
            [["utf8", "utf8", "utf8_general_ci", "utf8_general_ci", 1]],
            [["utf8mb3", "utf8mb3", "utf8mb3_general_ci", "utf8mb3_general_ci", 1]],
        ),
        label=CHANGE,
    )


def other_options():
    yield case(
        "autoextend-change",
        "ALTER TABLE AUTOEXTEND_SIZE",
        "DDL",
        "15.1-ALTER-TABLE",
        "innodb-tablespace-autoextend-size",
        "独立表空间调整步长后，按表名核字典值与表数据。",
        step("CREATE TABLE t(i INT) ENGINE=InnoDB"),
        step("INSERT INTO t VALUES(1)"),
        step("ALTER TABLE t AUTOEXTEND_SIZE=8M", 1064, 0),
        extra(
            "SELECT AUTOEXTEND_SIZE FROM information_schema.innodb_tablespaces WHERE NAME=CONCAT(DATABASE(),'/t')",
            [[8388608]],
        ),
        step("TABLE t", [[1]]),
    )
    yield case(
        "component",
        "INSTALL COMPONENT SET",
        "管理",
        "15.7-INSTALL-COMPONENT",
        "install-component",
        "指定不存在的组件，区分语法拒绝和加载拒绝，确认安装表没有残留。",
        step("INSTALL COMPONENT 'file://component_pair_absent' SET GLOBAL pair_option=1", 1064, 1126),
        step(
            "SELECT COUNT(*) FROM mysql.component WHERE component_urn='file://component_pair_absent'", [[0]]
        ),
    )
    for t in ("CHAR", "VARCHAR"):
        for attr in ("ASCII", "UNICODE"):
            yield case(
                t + attr,
                t + " " + attr + " 属性",
                "类型",
                "13-" + t,
                "string-type-syntax",
                "检查简写属性的诊断变化和落盘字符集。",
                step(
                    f"CREATE TABLE t(a {t}(4) {attr})",
                    {"diagnostics": []},
                    {"diagnostics": [["Warning", 1287]]},
                ),
                step(
                    "SELECT CHARACTER_SET_NAME FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='t'",
                    [["latin1" if attr == "ASCII" else "ucs2"]],
                ),
                label=CHANGE,
            )
