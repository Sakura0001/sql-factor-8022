"""Unique-key equality and MVI controls, in independent disposable schemas.

Build descriptions only. No SQL is sent. SQL blocks in steps belong to the
preceding writer; do not implement scheduling by splitting narrative on ';'.
"""
from itertools import product

ONLINE = ", ALGORITHM=INPLACE, LOCK=NONE"
META = "SHOW CREATE TABLE t; SHOW INDEX FROM t; "
BEFORE = "O 确认 D 暂停且可写。"
AFTER = " O 放行 D 并等终态。"
NEW = "按最终态契约应发布，若提前拦截或实际仅排队则另记未命中。"
OLD = "D 应继续完成，旧约束仍生效。"
KEEP = "若两行均已提交且仍冲突，不得发布有效唯一键或静默删行。"
MVI = "(CAST(j AS SIGNED ARRAY))"
MI = {"单段": MVI, "租户在前": "a," + MVI, "租户在后": MVI + ",a"}
DDLS = {"重建": "ALTER TABLE t FORCE" + ONLINE,
        "普通索引": "ALTER TABLE t ADD KEY ix(v)" + ONLINE}


def _checks(index, predicate, cols="*", base="FORCE INDEX(PRIMARY)"):
    scan = f"SELECT {cols} FROM t {base}"
    key = f"SELECT {cols} FROM t FORCE INDEX({index})"
    tail = f" WHERE {predicate} ORDER BY id"
    return (META + scan + " ORDER BY id; EXPLAIN " + scan + tail + "; " +
            scan + tail + "; EXPLAIN " + key + tail + "; " + key + tail)


def _m_setup(shape, primary=True, old=True):
    pk = " PRIMARY KEY" if primary else " NOT NULL"
    uk = f", UNIQUE KEY um({MI[shape]})" if old else ""
    return (f"CREATE TABLE t(id INT{pk},a INT,j JSON,v INT{uk}) ENGINE=InnoDB; "
            "INSERT INTO t VALUES(1,7,'[10,20]',11),(2,7,'[14,24]',22)")


def _m_check(primary=True, element=10):
    base = "FORCE INDEX(PRIMARY)" if primary else "IGNORE INDEX(um)"
    q = _checks("um", f"a=7 AND {element} MEMBER OF(j)", base=base)
    for hint in (base, "FORCE INDEX(um)"):
        query = (f"SELECT id FROM t {hint} WHERE a=7 AND JSON_OVERLAPS(j,'[10,14,20,24]') "
                 "ORDER BY id DESC LIMIT 99")
        q += "; EXPLAIN " + query + "; " + query
    return q


def _mvi(add):
    for (path, ddl), pk, arr in product(DDLS.items(), (True, False),
                                        ("10,2", "2,10", "10,14", "14,10")):
        title = ("多值唯一索引 × REPLACE × [" + arr + "] × " + path +
                 (" × 显式主键" if pk else " × 无显式主键"))
        owners = "只剩 2、3" if "14" not in arr else "只剩 3"
        note = {"10,2": "1032", "2,10": "成功并影响 2 行"}.get(arr, "1062")
        add("MVI-REPLACE", title, _m_setup("单段", pk), ddl, "BUILD",
            BEFORE + f"W1 自动提交 `REPLACE INTO t VALUES(3,7,'[{arr}]',33)`，立即留存诊断。"
            "W2 自动提交 `INSERT INTO t VALUES(9,7,'[90]',99)`。" + AFTER,
            f"8.0.22 串行参照为{note}。按同版本无 DDL 基线比对。除标记 9，失败应原样保留 1、2，"
            f"成功应{owners}，3 的数组保持输入顺序。原行独占元素不得残留。标记仅一份。" + OLD,
            _m_check(pk), "MySQL #109544 Not a Bug，M01/M02，双所有者与隐藏主键为推导", "P0")

    variants = [
        ("单元素重合", "INSERT INTO t VALUES(3,7,'[2,10]',33)",
         "旧 um 重复，拒绝整行，只有 1、2，元素 2 不存在。", "P0"),
        ("追加到旧数组", "UPDATE t SET j=JSON_ARRAY_APPEND(j,'$',10) WHERE id=2",
         "旧 um 拒绝，2 仍为 [14,24]，10 仅归 1。", "P0"),
        ("一行内重复", "INSERT INTO t VALUES(3,7,'[2,2]',33)",
         "保留 1、2、3。文档有两个 2，成员查询仅返回一次 3。", "P1"),
        ("空集移交所有者", "UPDATE t SET j=JSON_ARRAY() WHERE id=1; "
         "INSERT INTO t VALUES(3,7,'[20,10]',33)",
         "1 为空集，2 不变，10 和 20 均仅归 3。a=7 仍含 1、2、3。", "P0"),
        ("撤销移交后再写", "SAVEPOINT s; UPDATE t SET j=JSON_ARRAY() WHERE id=1; "
         "INSERT INTO t VALUES(3,7,'[10]',33); ROLLBACK TO s; INSERT INTO t VALUES(4,7,'[40]',44)",
         "仅 1、2、4。10 归 1，40 归 4，没有 3。", "P0"),
        ("跨租户局部重合", "INSERT INTO t VALUES(3,8,'[10]',33)",
         "单段应拒绝，租户复合键保留 1、2、3。租户 7 下的 10 只归 1。", "P1"),
        ("SQL NULL 与空数组", "INSERT INTO t VALUES(3,7,NULL,33),(4,7,'[]',44),(5,7,NULL,55)",
         "共 5 行，3、5 为 SQL NULL，4 为空数组，a=7 查全，不得遗漏 4。", "P1"),
        ("IGNORE 中间行冲突", "INSERT IGNORE INTO t VALUES(3,7,'[30]',33),(4,7,'[40,10]',44),(5,7,'[50]',55)",
         "留 1、2、3、5，跳过 4 并报重复警告，元素 40 不出现。", "P1"),
    ]
    for shape, (path, ddl), (op, change, oracle, p) in product(MI, DDLS.items(), variants):
        check = _m_check(element=2 if op=="一行内重复" else 10)
        if op in ("空集移交所有者", "SQL NULL 与空数组"):
            check += ("; SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=7 ORDER BY id; "
                      "EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE a=7 ORDER BY id; "
                      "SELECT id FROM t FORCE INDEX(um) WHERE a=7 ORDER BY id")
        add("MVI-OLD", f"既有多值唯一键 × {shape} × {op} × {path}", _m_setup(shape), ddl,
            "BUILD" if path=="重建" else "REPLAY",
            BEFORE + f"W1 `START TRANSACTION; {change}`。留诊断，预期旧键错误则 W1 回滚，"
            "合法路径及 IGNORE 则 W1 提交。" + AFTER, oracle + OLD, check,
            "MySQL 8.0.22-F010，#115511 Closed，#113557 Verified，#118299 Duplicate，M01–M05 扩展", p)

    for shape, api, mode in product(MI, ("ALTER", "CREATE"), ("禁用在线", "重叠", "空集", "同文档重复")):
        keys = MI[shape]
        ddl = (f"ALTER TABLE t ADD UNIQUE KEY um({keys})" if api=="ALTER"
               else f"CREATE UNIQUE INDEX um ON t({keys})")
        setup = _m_setup(shape, old=False)
        retry = ddl
        if mode == "禁用在线":
            ddl += ONLINE if api=="ALTER" else " ALGORITHM=INPLACE LOCK=NONE"
            steps = "D 单独执行，立即记录诊断，O 核字典。若 1846，另存证据后 D 用默认算法重试 " + f"`{retry}`。"
            expect = "原生 8.0.22 拒绝 1846，无并发命中。默认重试后只有 1、2。若定制支持，单独重开在线轮。"
        else:
            doc = {"重叠":"[30,10]", "空集":"[]", "同文档重复":"[30,30]"}[mode]
            setup += f"; INSERT INTO t VALUES(3,7,'{doc}',33)"
            ddl += (", " if api=="ALTER" else " ") + "ALGORITHM=COPY"
            steps = "D 单独执行，无写入。O 核字典及三行。"
            if mode=="重叠":
                steps += ("预期重复失败后 W1 自动提交 `UPDATE t SET j='[30]' WHERE id=3`。"
                          "D 重试原 COPY DDL。")
                expect = "初次 1062，um 不存在，三行不变。修正后发布，10 只归 1，30 只归 3。"
            else:
                expect = "建键成功，保留 1、2、3 和原文档。10 仅归 1，30 " + ("无人持有。" if mode=="空集" else "仅查出一次 3。")
        add("MVI-BUILD", f"新建多值唯一键 × {shape} × {api} × {mode}", setup, ddl, "OFFLINE",
            steps + "仅最终发布后 W1 `START TRANSACTION; INSERT INTO t VALUES(8,7,'[10]',88)`，应重复，W1 回滚。",
            expect + "8 不可见。", _m_check(element=30 if mode not in ("禁用在线", "重叠") else 10),
            "MySQL #106621 Closed，M04，CREATE INDEX 多值索引算法边界", "P1")


EXT = "仅当目标支持所列在线路径才执行。"
def _online_mvi(add):
    variants = [
        ("首元素撞键后换位", "INSERT INTO t VALUES(3,7,'[10,2]',33); UPDATE t SET j='[2,30]' WHERE id=3",
         "1、2、3 在，10 只归 1，3 拥有 2 和 30。", "temp"),
        ("尾元素撞键后换位", "INSERT INTO t VALUES(3,7,'[2,10]',33); UPDATE t SET j='[30,2]' WHERE id=3",
         "1、2、3 在，10 只归 1，3 拥有 2 和 30。", "temp"),
        ("撞两主键只解一处", "INSERT INTO t VALUES(3,7,'[10,14]',33); UPDATE t SET j='[10,30]' WHERE id=3",
         "14 只归 2，但 10 仍由 1、3 共享。", "keep"),
        ("撞两主键反向解冲", "INSERT INTO t VALUES(3,7,'[10,14]',33); UPDATE t SET j='[10,30]' WHERE id=3; "
         "UPDATE t SET j='[20]' WHERE id=1", "1、2、3 在，10 转归 3，14 只归 2，20 只归 1。", "temp"),
        ("自重复后剔除一个副本", "INSERT INTO t VALUES(3,7,'[10,10]',33); "
         "UPDATE t SET j=JSON_REMOVE(j,'$[1]') WHERE id=3",
         "1、2、3 在，3 的数组仍含一个 10，不能按删除次数抵消冲突。", "keep"),
        ("清空旧集合并重用", "INSERT INTO t VALUES(3,7,'[10,20]',33); UPDATE t SET j='[]' WHERE id=1",
         "1、2、3 在，1 仍属租户 7 但不含元素。10、20 全部转给 3。", "temp"),
        ("局部冲突回到保存点", "SAVEPOINT s; UPDATE t SET j=JSON_ARRAY_APPEND(j,'$',10) WHERE id=2; "
         "ROLLBACK TO s; UPDATE t SET v=10 WHERE id=1", "1、2 的数组原样，只有 1.v 变为 10。", "temp"),
        ("主键迁移并清空重复", "INSERT INTO t VALUES(3,7,'[10,30]',33); UPDATE t SET id=4 WHERE id=3; "
         "UPDATE t SET j='[30]' WHERE id=4", "只有 1、2、4，10 归 1，30 归 4，无 id=3 残项。", "temp"),
        ("数组内自重复", "INSERT INTO t VALUES(3,7,'[30,30]',33)",
         "1、2、3 在。文档保留双 30，成员查询仅返回一次 3。", "ok"),
        ("SQL NULL 与空数组", "INSERT INTO t VALUES(3,7,NULL,33),(4,7,'[]',44),(5,7,NULL,55)",
         "1 至 5 全在，同租户查询不能漏掉空数组或两个 NULL 行。", "ok"),
        ("同值迁租户", "INSERT INTO t VALUES(3,7,'[10,20]',33); UPDATE t SET a=8 WHERE id=3",
         "1、2、3 在，10 与 20 在租户 7 归 1，在租户 8 归 3。", "tenant"),
        ("租户 NULL 共存", "INSERT INTO t VALUES(3,NULL,'[10]',33),(4,NULL,'[10]',44)",
         "1 至 4 在，3、4 均为 NULL 租户，两行均含 10。", "tenant"),
        ("REPLACE 新键尚未生效", "REPLACE INTO t VALUES(3,7,'[2,10]',33); DELETE FROM t WHERE id=3",
         "REPLACE 此时应为普通插入，影响 1 行，原所有者 1 不被替换。最终仅 1、2。若已提前判重立即回滚并单列。", "temp"),
        ("同主键 ODKU 更新数组", "INSERT INTO t VALUES(2,7,'[10,14]',55) ON DUPLICATE KEY UPDATE "
         "j=VALUES(j),v=VALUES(v); UPDATE t SET j='[14,24]' WHERE id=2",
         "1、2 仍在，数组恢复原值，2.v=55。区分 VALUES 弃用警告与重复错误。", "temp"),
    ]
    for shape, (name, sql, oracle, kind) in product(MI, variants):
        if kind=="tenant" and shape=="单段":
            kind = "keep"
        check = _m_check(element=30 if name=="数组内自重复" else 10)
        check += ("; SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=7 ORDER BY id; "
                  "EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE a=7 ORDER BY id; "
                  "SELECT id FROM t FORCE INDEX(um) WHERE a=7 ORDER BY id")
        online = f"ALTER TABLE t ADD UNIQUE KEY um({MI[shape]})" + ONLINE
        add("MVI-NEW", f"在线新增多值唯一键 × {shape} × {name}",
            _m_setup(shape, old=False), online, "REPLAY",
            EXT + BEFORE + f"W1 `START TRANSACTION; {sql}; COMMIT`。" + AFTER,
            oracle + (KEEP if kind=="keep" else NEW), check,
            "MySQL M01/M03/M04，#109544 Not a Bug，#113557 Verified，定制在线路径推导",
            "P1" if kind=="ok" else "P0")

    for shape, mode in product(MI, ("缺失路径", "数值字符串", "JSON null", "局部更新")):
        key = MI[shape].replace("j AS SIGNED", "j->'$.items' AS UNSIGNED")
        setup = _m_setup(shape, old=False).split(";")[0] + (
            """; INSERT INTO t VALUES(1,7,'{"items":[10,20]}',11),(2,7,'{"items":[14]}',22)""")
        ddl = f"CREATE UNIQUE INDEX um ON t({key}) ALGORITHM=INPLACE LOCK=NONE"
        if mode == "缺失路径":
            sql = """INSERT INTO t VALUES(3,7,'{"items":[10]}',33); UPDATE t SET j=JSON_REMOVE(j,'$.items') WHERE id=3"""
            oracle = "3 的文档变为 {}，1、2 仍在，10 只归 1。" + NEW
        elif mode == "数值字符串":
            sql = """INSERT INTO t VALUES(3,7,'{"items":["10"]}',33)"""
            oracle = ("先用同版本无并发建键基线确定字符串类型转换或拒绝。若转换后与 1 的整数 10 同键，" + KEEP +
                      "按 JSON 文档类型另核成员谓词，禁止用谓词不等推断不存在键冲突。")
        elif mode == "JSON null":
            sql = """INSERT INTO t VALUES(3,7,'{"items":[null,10]}',33)"""
            oracle = ("按同版本无 DDL 转换基线区分数组含 JSON null 的类型拒绝与重复。若已提交无效数组，"
                      "不得发布不可维护的键，原表仍需保留提交结果。")
        else:
            sql = ("UPDATE t SET j=JSON_SET(j,'$.items[0]',10) WHERE id=2; "
                   "UPDATE t SET j=JSON_SET(j,'$.items[0]',30) WHERE id=2")
            oracle = "10 归 1，14 不再出现，30 归 2。" + NEW
        check = _checks("um", "a=7 AND 10 MEMBER OF(j->'$.items')")
        add("MVI-PATH", f"CREATE UNIQUE INDEX × 子路径 × {shape} × {mode}", setup, ddl,
            "BUILD", EXT + BEFORE + f"W1 自动提交逐条执行 `{sql}`，仅上一步成功才继续。" + AFTER,
            oracle, check, "MySQL #108659 Verified，8.0.24-F052，M04，子路径推导", "P1")


# Label, input type, computed column, key, input, collision, neighbor, predicate.
def _shapes():
    return [
        ("大小写重音折叠", "VARCHAR(16) COLLATE utf8mb4_0900_ai_ci", "", "k",
         "'École'", "'ecole'", "'ecoles'", "k='ecole'"),
        ("预组合与分解重音", "VARCHAR(16) COLLATE utf8mb4_0900_as_cs", "", "k",
         "'é'", "_utf8mb4 0x65CC81", "'e'", "k='é'"),
        ("PAD SPACE 尾空格", "VARCHAR(8) COLLATE utf8mb4_bin", "", "k",
         "'K'", "'K '", "'K!'", "k='K'"),
        ("NO PAD 尾空格差一位", "VARCHAR(8) COLLATE utf8mb4_0900_bin", "", "k",
         "'K'", "'K'", "'K '", "k='K'"),
        ("多字节复合前缀", "VARCHAR(16) COLLATE utf8mb4_bin", "", "a,k(2)",
         "'🍐甲a'", "'🍐甲b'", "'🍐乙a'", "a=7 AND k LIKE '🍐甲%'"),
        ("二进制前缀跨字符", "VARBINARY(16)", "", "a,k(3)",
         "X'F09F8D90'", "X'F09F8D91'", "X'F09F8C90'", "a=7 AND k>=X'F09F8D' AND k<X'F09F8E'"),
        ("二进制定长零填充", "BINARY(3)", "", "k",
         "X'41'", "X'4100'", "X'4101'", "k=X'410000'"),
        ("BLOB 长前缀", "BLOB", "", "k(1024)",
         "CONCAT(REPEAT('a',1024),'x')", "CONCAT(REPEAT('a',1024),'y')",
         "CONCAT(REPEAT('a',1023),'b','x')", "k>=REPEAT('a',1024) AND k<CONCAT(REPEAT('a',1023),'b')"),
        ("DECIMAL 舍入", "DECIMAL(8,2)", "", "k",
         "1.23", "1.234", "1.235", "k=1.23"),
        ("FLOAT 精度边界", "FLOAT", "", "k DESC",
         "16777216", "16777217", "16777218", "k=16777216"),
        ("时间舍入跨天", "DATETIME(3)", "", "k",
         "'2024-03-01 00:00:00'", "'2024-02-29 23:59:59.999501'",
         "'2024-02-29 23:59:59.999499'", "k='2024-03-01 00:00:00'"),
        ("时间戳不同时区同瞬间", "TIMESTAMP(6)", "", "k",
         "'2024-06-01 00:00:00+00:00'", "'2024-06-01 08:00:00+08:00'",
         "'2024-06-01 08:00:00.000001+08:00'", "k='2024-06-01 00:00:00+00:00'"),
        ("集合元素顺序", "SET('a','b','c')", "", "k",
         "'a,b'", "'b,a'", "'a,c'", "k='a,b'"),
        ("跨字节位串", "BIT(9)", "", "k",
         "b'100000001'", "257", "b'100000000'", "k=b'100000001'"),
        ("存储列正负折叠", "INT", "g INT AS (ABS(k)) STORED", "g",
         "7", "-7", "-8", "g=7"),
        ("虚拟列正负折叠", "INT", "g INT AS (ABS(k)) VIRTUAL", "g",
         "7", "-7", "-8", "g=7"),
        ("虚拟列多列依赖", "INT", "g INT AS (ABS(k-a)) VIRTUAL", "g,a",
         "10", "4", "3", "g=3 AND a=7"),
        ("JSON 标量数字与字符串", "JSON", "g BIGINT AS (CAST(k->>'$.n' AS SIGNED)) VIRTUAL", "a,g",
         """'{"n":7}'""", """'{"n":"07"}'""", """'{"n":8}'""", "a=7 AND g=7"),
        ("虚拟列依赖链", "INT", "x INT AS (ABS(k)) VIRTUAL,g INT AS (x DIV 10) VIRTUAL", "g DESC,a",
         "72", "-79", "80", "g=7 AND a=7"),
        ("虚拟列 NULL 分支", "INT", "g INT AS (IF(k<0,NULL,k DIV 10)) VIRTUAL", "g",
         "72", "79", "-8", "g=7"),
        ("虚拟列排序规则折叠", "VARCHAR(24) COLLATE utf8mb4_bin",
         "g VARCHAR(24) COLLATE utf8mb4_0900_ai_ci AS (TRIM(k)) VIRTUAL", "a,g",
         "'École'", "' ecole '", "'ecoles'", "a=7 AND g='ecole'"),
        ("虚拟列字符前缀", "VARCHAR(24) COLLATE utf8mb4_bin",
         "g VARCHAR(24) COLLATE utf8mb4_bin AS (LOWER(k)) VIRTUAL", "g(2),a",
         "'Ab1'", "'aB2'", "'aC1'", "a=7 AND g LIKE 'ab%'"),
        ("虚拟列微秒日期截断", "DATETIME(6)", "g DATE AS (DATE(k)) VIRTUAL", "g",
         "'2024-02-29 00:00:00'", "'2024-02-29 23:59:59.999999'", "'2024-03-01 00:00:00'",
         "g='2024-02-29'"),
        ("虚拟列定点舍入", "DECIMAL(9,3)", "g DECIMAL(9,2) AS (ROUND(k,2)) VIRTUAL", "a,g DESC",
         "1.230", "1.234", "1.235", "a=7 AND g=1.23"),
        ("原生函数正负折叠", "INT", "", "(ABS(k))", "7", "-7", "-8", "ABS(k)=7"),
        ("原生函数字符转换", "VARCHAR(16) COLLATE utf8mb4_bin", "", "(LOWER(k))",
         "'AB'", "'ab'", "'ac'", "LOWER(k)='ab'"),
        ("原生函数 JSON", "JSON", "", "(CAST(k->>'$.n' AS SIGNED))",
         """'{"n":7}'""", """'{"n":"07"}'""", """'{"n":8}'""", "CAST(k->>'$.n' AS SIGNED)=7"),
    ]


def _scalar(add):
    for name, typ, gen, key, val, equal, diff, pred in _shapes():
        virt = "VIRTUAL" in gen
        func = key.startswith("(")
        for mode in ("暂重改键", "相邻合法", "旧键拒绝后移交", "持续冲突", "同句加列建键", "拒绝对照"):
            if mode=="同句加列建键" and not virt:
                continue
            if mode=="拒绝对照" and not (virt or func):
                continue
            combined = virt and mode in ("同句加列建键", "拒绝对照")
            old = mode == "旧键拒绝后移交"
            setup = ("CREATE TABLE t(id INT PRIMARY KEY,a INT,k " + typ +
                     (", "+gen if gen and not combined else "") +
                     (f", UNIQUE KEY uk({key})" if old else "") +
                     ") ENGINE=InnoDB ROW_FORMAT=DYNAMIC DEFAULT CHARSET=utf8mb4; "
                     f"INSERT INTO t(id,a,k) VALUES(1,7,{val})")
            addcols = "ADD COLUMN " + gen.replace("VIRTUAL,g ", "VIRTUAL, ADD COLUMN g ") + ", " if combined else ""
            raw = "ALTER TABLE t " + addcols + f"ADD UNIQUE KEY uk({key})"
            ddl = ("ALTER TABLE t FORCE" if old else raw) + ONLINE
            window = "BUILD" if old or mode=="相邻合法" else "REPLAY"
            write = f"INSERT INTO t(id,a,k) VALUES(3,7,{equal})"
            temp = "W1 内原值先匹配 1、3，后仅匹配 1。"
            if old:
                act = (f"W1 自动提交 `{write}`，必须被拒绝。W2 `START TRANSACTION; "
                       f"DELETE FROM t WHERE id=1; {write}; COMMIT`。")
                oracle = "W1 旧键 uk 重复，W2 所有者变更，仅 id=3，查原值指向 3。" + OLD
            elif mode=="相邻合法":
                act = f"W1 自动提交 `INSERT INTO t(id,a,k) VALUES(3,7,{diff})`。"
                oracle = "无冲突，D 应成功，保留 1、3。查原值只有 1。"
            elif mode in ("暂重改键", "同句加列建键"):
                # W1 cannot name a column that has not yet been published.
                probe = "SELECT id,k FROM t ORDER BY id" if combined else f"SELECT id FROM t WHERE {pred} ORDER BY id"
                act = (f"W1 `START TRANSACTION; {write}; {probe}; "
                       f"UPDATE t SET k={diff} WHERE id=3; COMMIT`。")
                oracle = ("W1 按旧结构写入。新列和新键必须原子发布。" if combined else temp) + (
                          "终态与相邻合法对照一致，保留 1、3，原值只归 1。" + NEW)
            elif mode=="拒绝对照":
                window = "OFFLINE"
                act = f"D 单独执行。若 1846，O 保留旧定义后 D 用默认算法重试 `{raw}`。"
                oracle = "8.0.22 参考 1846，无新键或半套定义。默认算法重试成功，仅有 1。"
            else:
                act = f"W1 自动提交 `{write}`。"
                oracle = "若写成功，查原值须见 1、3。若拦截，只有 1，记提前拒绝。" + KEEP
            if window!="OFFLINE":
                act = EXT + BEFORE + act + AFTER
            source = ("MySQL 8.0.24-F008 生成列邻接变体" if gen else
                      "MySQL 8.0.35-F008 多列前缀邻接变体" if "前缀" in name and "a," in key else
                      "v1 A14–A20 边界推导，单变量对照")
            family = "VIRTUAL" if virt else "FUNCTION" if func else "KEY-EQUALITY"
            add(family, f"{name} × {key} × {mode}", setup, ddl, window, act, oracle,
                _checks("uk", pred, "t.*,HEX(CAST(k AS BINARY)) AS raw_value"), source,
                "P0" if (virt or func) and mode in ("暂重改键","同句加列建键") else "P1")


def cases():
    rows = []

    def add(family, title, setup, ddl, window, steps, expect, check_sql, source, priority):
        rows.append(dict(id=f"Z{len(rows)+1:03}", lane="B", priority=priority, family=family,
                         title=title, setup=setup, ddl=ddl, window=window, steps=steps,
                         expect=expect, check_sql=check_sql, source=source))
    _mvi(add)
    _online_mvi(add)
    _scalar(add)
    _mix(add)
    return rows


def _mix(add):
    defs = [
        ("虚拟列在前", "um(g,"+MVI+")", 1, 0),
        ("虚拟列在后", "um("+MVI+",g)", 1, 0),
        ("同句双唯一键", "um("+MVI+"), ADD UNIQUE KEY ug(g)", 0, 1),
        ("从 JSON 虚拟列建多值键", "um((CAST(ja AS SIGNED ARRAY)))", 0, 0),
    ]
    mutations = [
        ("仅解除表达式冲突", "UPDATE t SET k=-9 WHERE id=3", "3.g=9，3 保留 [30,10]。", "g"),
        ("仅解除数组冲突", "UPDATE t SET j='[30]' WHERE id=3", "3.g=7，3 仅含 30。", "m"),
        ("先改表达式再改数组", "UPDATE t SET k=-9 WHERE id=3; UPDATE t SET j='[30]' WHERE id=3",
         "3.g=9，3 仅含 30。", "both"),
        ("先改数组再改表达式", "UPDATE t SET j='[30]' WHERE id=3; UPDATE t SET k=-9 WHERE id=3",
         "3.g=9，3 仅含 30。", "both"),
        ("一次改两项", "UPDATE t SET k=-9,j='[30]' WHERE id=3", "3.g=9，3 仅含 30。", "both"),
        ("撤销两项修正", "SAVEPOINT s; UPDATE t SET k=-9,j='[30]' WHERE id=3; ROLLBACK TO s",
         "3.g=7，3 保留 [30,10]，和 1 仍冲突。", "none"),
        ("不同旧行各撞一处", None, "3.g=7，3 含 [30,14]，与 1 的 g 和 2 的元素分别重合。", "split"),
    ]
    setup = ("CREATE TABLE t(id INT PRIMARY KEY,k INT,j JSON,g INT AS (ABS(k)) VIRTUAL,"
             "ja JSON AS (j) VIRTUAL) ENGINE=InnoDB; "
             "INSERT INTO t(id,k,j) VALUES(1,7,'[10,20]'),(2,8,'[14,24]')")
    for (shape, key, compound, dual), (name, sql, note, fix) in product(defs, mutations):
        write = "INSERT INTO t(id,k,j) VALUES(3,-7,'[30," + ("14" if fix=="split" else "10") + "]')"
        if sql:
            write += "; " + sql
        ddl = "ALTER TABLE t ADD UNIQUE KEY "+key+ONLINE
        conflict = fix=="none" or (not compound and fix in ("split","g")) or (dual and fix=="m")
        pred = "10 MEMBER OF(ja)" if "CAST(ja" in key else "10 MEMBER OF(j)"
        check = _checks("um", ("g=7 AND " if compound else "") + pred)
        if dual:
            check += "; SELECT id FROM t FORCE INDEX(ug) WHERE g=7 ORDER BY id; SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=7 ORDER BY id"
        rule = ("两行完整复合键不同，应无冲突。" if compound and fix=="split" else "")
        add("MVI-VIRTUAL", f"在线新增 × {shape} × {name}", setup, ddl, "REPLAY",
            EXT + BEFORE + f"W1 `START TRANSACTION; {write}; COMMIT`。" + AFTER,
            "若获准提交，保留 1、2 原行及 3。" + note + rule + (KEEP if conflict else NEW) +
            ("um 和 ug 必须同时发布或同时撤销。" if dual else ""), check,
            "MySQL #119742 Open 功能请求，8.0.30-F019 邻接推导，目标须实测能力", "P0")

