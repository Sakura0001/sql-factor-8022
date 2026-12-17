"""Build the R3 structured scenario source (output/r3/scenarios.json)."""
import json
from pathlib import Path

B = Path(__file__).resolve().parents[1]


def st(label, sql, err=0, rows=None):
    d = {'label': label, 'sql': sql, 'expect_errno': err}
    if rows is not None:
        d['expect_rows'] = rows
    return d


scenarios = []

# S1 BINARY / VARBINARY
scenarios.append({
    'id': 'S1',
    'mode': 'run',
    'user_question': "BINARY(4) 写入 'a' 后与 'a\\0\\0' 比较为真吗？VARBINARY 有什么不同？",
    'entry_ids': ['13-BINARY', '13-VARBINARY'],
    'branch_ids': ['13-BINARY#B1', '13-VARBINARY#B1', '13-VARBINARY#B4'],
    'variation_directions': '声明 BINARY(4)/VARBINARY(4)；输入 X\'41\'、\'a \'、\'a\\0\'、X\'41424344\'、空串、NULL；3 字节与 4 字节字面量比较；BINARY 尾部 0x00 补齐与 VARBINARY 不补齐。',
    'applicable_conditions': 'InnoDB；默认严格 sql_mode；用 HEX 读字节；比较按实际存储字节，较短字面量不自动右补；一次性隔离实例。',
    'result_summary': 'BINARY(4) 的 61000000 对 \'a\\0\\0\' 为 0、对 \'a\\0\\0\\0\' 为 1、对 X\'61000000\' 为 1；NULL 比较为 NULL。VARBINARY(4) 存 6100，对 \'a\\0\' 为 1、对 \'a\\0\\0\' 为 0；唯一索引三成员 HEX 61/6100/6120、OCTET_LENGTH 1/2/2 均可共存；重复写入 HEX 61 报 1062。',
    'gaps': '前缀索引、生成列、分区键、max_allowed_packet 未在本例验证。',
    'cleanup': '使用 tools/probe.py 的一次性隔离实例；手工复跑后 DROP DATABASE r3s1。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s1'),
        st('setup.use', 'USE r3s1'),
        st('setup.b4', 'CREATE TABLE b4(a BINARY(4)) ENGINE=InnoDB'),
        st('setup.v4', 'CREATE TABLE v4(a VARBINARY(4)) ENGINE=InnoDB'),
        st('action.b4', "INSERT INTO b4 VALUES (X'41'),('a '),('a\\0'),(X'41424344'),(NULL)"),
        st('action.v4', "INSERT INTO v4 VALUES (X'41'),('a '),('a\\0'),(X'41424344'),(X''),(NULL)"),
        st('assert.b4_compare', "SELECT HEX(a), a IS NULL, a = 'a', a = 'a\\0', a = 'a\\0\\0', a = 'a\\0\\0\\0', a = 'a ', a = X'61000000' FROM b4 ORDER BY a", rows=[
            [None, 1, None, None, None, None, None, None],
            ['41000000', 0, 0, 0, 0, 0, 0, 0],
            ['41424344', 0, 0, 0, 0, 0, 0, 0],
            ['61000000', 0, 0, 0, 0, 1, 0, 1],
            ['61200000', 0, 0, 0, 0, 0, 0, 0]]),
        st('assert.v4_compare', "SELECT HEX(a), a IS NULL, a = 'a', a = 'a\\0', a = 'a\\0\\0', a = 'a\\0\\0\\0', a = 'a ', a = X'6100' FROM v4 ORDER BY a", rows=[
            [None, 1, None, None, None, None, None, None],
            ['', 0, 0, 0, 0, 0, 0, 0],
            ['41', 0, 0, 0, 0, 0, 0, 0],
            ['41424344', 0, 0, 0, 0, 0, 0, 0],
            ['6100', 0, 0, 1, 0, 0, 0, 1],
            ['6120', 0, 0, 0, 0, 0, 1, 0]]),
        st('setup.vu', 'CREATE TABLE vu(a VARBINARY(3), UNIQUE KEY(a)) ENGINE=InnoDB'),
        st('action.vu', "INSERT INTO vu VALUES ('a'),('a\\0'),('a ')"),
        st('assert.vu', "SELECT HEX(a), OCTET_LENGTH(a) FROM vu ORDER BY a", rows=[['61', 1], ['6100', 2], ['6120', 2]]),
        st('assert.vu_dup', "INSERT INTO vu VALUES ('a')", err=1062),
    ],
    'lookup_command': 'python3 -B lookup.py BINARY --branches --proof --citation behavior; python3 -B lookup.py VARBINARY --branches --proof --citation behavior',
})

# S2 INT
scenarios.append({
    'id': 'S2',
    'mode': 'run',
    'user_question': 'INT 有符号和无符号的边界怎么写？写 2147483648 或 4294967296 会怎样？',
    'entry_ids': ['13-INT'],
    'branch_ids': ['13-INT#B1', '13-INT#B3'],
    'variation_directions': '有符号 INT 边界/越界；无符号 0 与 4294967295；4294967296 与 -1 负例；读回值与 HEX；严格 sql_mode。',
    'applicable_conditions': 'InnoDB；默认严格 sql_mode；一次性隔离实例。',
    'result_summary': 'INT 元数据 int/精度10；-2147483648、0、2147483647、NULL 写入并读回；2147483648 与 -2147483649 报 1264；INT UNSIGNED 接受 0/4294967295，4294967296 与 -1 报 1264。',
    'gaps': 'AUTO_INCREMENT 上界序列、LOAD DATA、分区键/外键语境未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s2。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s2'),
        st('setup.use', 'USE r3s2'),
        st('setup.t', 'CREATE TABLE t(a INT) ENGINE=InnoDB'),
        st('assert.t_meta', "SELECT COLUMN_TYPE, NUMERIC_PRECISION, IS_NULLABLE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='t'", rows=[['int', 10, 'YES']]),
        st('action.t_bounds', 'INSERT INTO t VALUES (-2147483648),(2147483647),(0),(NULL)'),
        st('assert.t_rows', 'SELECT a, CAST(a AS CHAR), HEX(a), a IS NULL FROM t ORDER BY a', rows=[
            [None, None, None, 1], [-2147483648, '-2147483648', 'FFFFFFFF80000000', 0],
            [0, '0', '0', 0], [2147483647, '2147483647', '7FFFFFFF', 0]]),
        st('action.t_over', 'INSERT INTO t VALUES (2147483648)', err=1264),
        st('action.t_under', 'INSERT INTO t VALUES (-2147483649)', err=1264),
        st('setup.u', 'CREATE TABLE u(a INT UNSIGNED) ENGINE=InnoDB'),
        st('assert.u_meta', "SELECT COLUMN_TYPE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='u'", rows=[['int unsigned']]),
        st('action.u_ok', 'INSERT INTO u VALUES (0),(4294967295)'),
        st('assert.u_rows', 'SELECT a, CAST(a AS CHAR) FROM u ORDER BY a', rows=[[0, '0'], [4294967295, '4294967295']]),
        st('action.u_over', 'INSERT INTO u VALUES (4294967296)', err=1264),
        st('action.u_neg', 'INSERT INTO u VALUES (-1)', err=1264),
    ],
    'lookup_command': 'python3 -B lookup.py INT --branches --proof --citation behavior',
})

# S3 DECIMAL
scenarios.append({
    'id': 'S3',
    'mode': 'run',
    'user_question': 'DECIMAL(5,2) 的舍入、严格模式越界和非严格模式写入怎么验证？',
    'entry_ids': ['13-DECIMAL'],
    'branch_ids': ['13-DECIMAL#B1', '13-DECIMAL#B3'],
    'variation_directions': 'DECIMAL(5,2) 元数据；1.005/1.004/-1.005 舍入；1000 与 999.995 严格模式报 1264；sql_mode=\'\' 下非严格写入并读回。',
    'applicable_conditions': '默认严格 sql_mode；DECIMAL 读回以字符串形式呈现；变化段显式切换到 sql_mode=\'\'；一次性隔离实例。',
    'result_summary': '元数据 decimal(5,2)/precision5/scale2；1.005→1.01、1.004→1.00、-1.005→-1.01；严格模式 1000 与 999.995 报 1264；非严格模式 1000/999.995 写入后两行读回 999.99。',
    'gaps': 'DECIMAL(65,30)、除法精度、与 FLOAT/DOUBLE 混合运算、LOAD DATA 未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s3。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s3'),
        st('setup.use', 'USE r3s3'),
        st('setup.d52', 'CREATE TABLE d52(a DECIMAL(5,2)) ENGINE=InnoDB'),
        st('assert.d52_meta', "SELECT COLUMN_TYPE, NUMERIC_PRECISION, NUMERIC_SCALE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='d52'", rows=[['decimal(5,2)', 5, 2]]),
        st('action.base', 'INSERT INTO d52 VALUES (-999.99),(999.99),(0),(NULL)'),
        st('action.round', 'INSERT INTO d52 VALUES (1.005),(1.004),(-1.005)'),
        st('assert.d52_rows', 'SELECT a, CAST(a AS CHAR), a IS NULL FROM d52 ORDER BY a', rows=[
            [None, None, 1], ['-999.99', '-999.99', 0], ['-1.01', '-1.01', 0], ['0.00', '0.00', 0],
            ['1.00', '1.00', 0], ['1.01', '1.01', 0], ['999.99', '999.99', 0]]),
        st('assert.d52_count', 'SELECT COUNT(*), COUNT(a), SUM(a IS NULL) FROM d52', rows=[[7, 6, '1']]),
        st('action.strict_1000', 'INSERT INTO d52 VALUES (1000)', err=1264),
        st('action.strict_over', 'INSERT INTO d52 VALUES (999.995)', err=1264),
        st('variation.nonstrict_mode', "SET SESSION sql_mode=''"),
        st('variation.ns_table', 'CREATE TABLE dec_ns(a DECIMAL(5,2)) ENGINE=InnoDB'),
        st('variation.ns_insert', 'INSERT INTO dec_ns VALUES (1000),(999.995)'),
        st('assert.ns_rows', 'SELECT a FROM dec_ns ORDER BY a', rows=[['999.99'], ['999.99']]),
    ],
    'lookup_command': 'python3 -B lookup.py DECIMAL --branches --proof --citation behavior',
})

# S4 CHAR / VARCHAR
scenarios.append({
    'id': 'S4',
    'mode': 'run',
    'user_question': "CHAR 和 VARCHAR 写入带尾部空格的值，读回有什么不同？中文和 emoji 怎么算字节？",
    'entry_ids': ['13-CHAR', '13-VARCHAR'],
    'branch_ids': ['13-CHAR#B1', '13-CHAR#B4', '13-VARCHAR#B1'],
    'variation_directions': 'CHAR(4)/VARCHAR(4)；值 \'ab\'、\'ab  \'、\'\'、\'abcd\'、NULL；utf8mb4 中文与 emoji；字符长度 CHAR_LENGTH 与字节长度 OCTET_LENGTH。',
    'applicable_conditions': '默认严格 sql_mode；utf8mb4；PAD_CHAR_TO_FULL_LENGTH 关闭；一次性隔离实例。',
    'result_summary': 'CHAR(4) 默认读回去掉尾部空格（\'ab  \'→\'ab\'，CHAR_LENGTH=2），VARCHAR(4) 保留（\'ab  \'，长度4，HEX 61622020）；中文和 emoji 的 CHAR(4) 占 12/16 字节。',
    'gaps': 'LOAD DATA、索引前缀、其他字符集转换、最值边界未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s4。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s4'),
        st('setup.use', 'USE r3s4'),
        st('setup.ch', 'CREATE TABLE ch(a CHAR(4)) ENGINE=InnoDB'),
        st('setup.vc', 'CREATE TABLE vc(a VARCHAR(4)) ENGINE=InnoDB'),
        st('setup.chmb', 'CREATE TABLE ch_mb(a CHAR(4) CHARACTER SET utf8mb4, b CHAR(1) CHARACTER SET utf8mb4) ENGINE=InnoDB'),
        st('action.ch', "INSERT INTO ch VALUES ('ab'),('ab  '),(''),('abcd'),(NULL)"),
        st('action.vc', "INSERT INTO vc VALUES ('ab'),('ab  '),(''),('abcd'),(NULL)"),
        st('action.chmb', "INSERT INTO ch_mb(a) VALUES ('你好世界'),('😀😀😀😀')"),
        st('assert.ch', "SELECT CONCAT('(',a,')'), CHAR_LENGTH(a), OCTET_LENGTH(a), HEX(a), a IS NULL FROM ch ORDER BY a", rows=[
            [None, None, None, None, 1], ['()', 0, 0, '', 0], ['(ab)', 2, 2, '6162', 0],
            ['(ab)', 2, 2, '6162', 0], ['(abcd)', 4, 4, '61626364', 0]]),
        st('assert.vc', "SELECT CONCAT('(',a,')'), CHAR_LENGTH(a), OCTET_LENGTH(a), HEX(a), a IS NULL FROM vc ORDER BY a", rows=[
            [None, None, None, None, 1], ['()', 0, 0, '', 0], ['(ab)', 2, 2, '6162', 0],
            ['(ab  )', 4, 4, '61622020', 0], ['(abcd)', 4, 4, '61626364', 0]]),
        st('assert.chmb', 'SELECT a, CHAR_LENGTH(a), OCTET_LENGTH(a), HEX(a) FROM ch_mb ORDER BY a', rows=[
            ['😀😀😀😀', 4, 16, 'F09F9880F09F9880F09F9880F09F9880'],
            ['你好世界', 4, 12, 'E4BDA0E5A5BDE4B896E7958C']]),
    ],
    'lookup_command': 'python3 -B lookup.py CHAR --branches --proof --citation behavior; python3 -B lookup.py VARCHAR --branches --proof --citation behavior',
})

# S5 CREATE TABLE
columns_s5 = [
    ['id', 'int', 'NO', None, 'auto_increment', None, None, 'id col'],
    ['b', 'int', 'YES', '5', '', None, None, ''],
    ['c', 'varchar(20)', 'NO', 'x', '', 'latin1', 'latin1_bin', 'c col'],
    ['d', 'timestamp', 'YES', 'CURRENT_TIMESTAMP', 'DEFAULT_GENERATED on update CURRENT_TIMESTAMP', None, None, ''],
    ['e', 'int', 'YES', '(1 + 2)', 'DEFAULT_GENERATED', None, None, ''],
    ['f', 'char(1)', 'YES', 'a', '', 'utf8mb4', 'utf8mb4_0900_ai_ci', ''],
    ['g', 'text', 'YES', None, '', 'utf8mb4', 'utf8mb4_0900_ai_ci', ''],
    ['h', 'json', 'YES', None, '', None, None, ''],
    ['i', 'decimal(10,2)', 'YES', '0.00', '', None, None, ''],
    ['j', "enum('a','b')", 'YES', 'a', '', 'utf8mb4', 'utf8mb4_0900_ai_ci', ''],
    ['k', 'blob', 'YES', None, '', None, None, ''],
    ['l', 'geometry', 'YES', None, '', None, None, ''],
    ['m', 'int', 'YES', None, '', None, None, ''],
    ['o', 'int', 'YES', None, '', None, None, ''],
]
scenarios.append({
    'id': 'S5',
    'mode': 'run',
    'user_question': 'CREATE TABLE 常用列属性、默认值、索引、CHECK 和外键怎么写在一起？',
    'entry_ids': ['15.1-CREATE-TABLE'],
    'branch_ids': ['15.1-CREATE-TABLE#B2'],
    'variation_directions': '列 NOT NULL/DEFAULT/AUTO_INCREMENT/COMMENT/字符集/排序；表达式默认值；NOT NULL 写 NULL 负例；父表 p 与外键 fk_b；CHECK。',
    'applicable_conditions': 'InnoDB；默认严格 sql_mode；父表 p 必须先存在；一次性隔离实例。',
    'result_summary': 't_col 的 14 个列属性按预期落入 information_schema.COLUMNS（含 c 的 latin1/latin1_bin/NOT NULL DEFAULT x、表达式默认值、时间自动更新）；向 NOT NULL 列 c 写 NULL 报 1048；fk_b 外键存在。',
    'gaps': '生成列、CHECK 违规、4096 列、行大小、NDB/FEDERATED、DATA DIRECTORY 成功路径未在本例覆盖。',
    'cleanup': '一次性隔离实例；手工复跑后可 DROP DATABASE r3s5。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s5'),
        st('setup.use', 'USE r3s5'),
        st('setup.parent', 'CREATE TABLE p(id INT PRIMARY KEY) ENGINE=InnoDB'),
        st('action.create', "CREATE TABLE t_col(id INT NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT 'id col', b INT NULL DEFAULT 5, c VARCHAR(20) CHARACTER SET latin1 COLLATE latin1_bin NOT NULL DEFAULT 'x' COMMENT 'c col', d TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, e INT DEFAULT (1+2), f CHAR(1) DEFAULT 'a', g TEXT, h JSON, i DECIMAL(10,2) DEFAULT 0.00, j ENUM('a','b') DEFAULT 'a', k BLOB, l GEOMETRY, m INT UNIQUE KEY, o INT COLUMN_FORMAT FIXED, CONSTRAINT fk_b FOREIGN KEY (b) REFERENCES p(id), CHECK (b >= 0)) ENGINE=InnoDB"),
        st('assert.columns', "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, EXTRA, CHARACTER_SET_NAME, COLLATION_NAME, COLUMN_COMMENT FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t_col' ORDER BY ORDINAL_POSITION", rows=columns_s5),
        st('assert.fk', "SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE() AND TABLE_NAME='t_col' AND CONSTRAINT_NAME='fk_b'", rows=[[1]]),
        st('assert.not_null', 'INSERT INTO t_col(c) VALUES (NULL)', err=1048),
    ],
    'lookup_command': 'python3 -B lookup.py "CREATE TABLE" --branches --proof --citation behavior',
})

# S6 ALTER TABLE
scenarios.append({
    'id': 'S6',
    'mode': 'run',
    'user_question': 'ALTER TABLE 加列、改列、加索引的常见组合和错误码？',
    'entry_ids': ['15.1-ALTER-TABLE'],
    'branch_ids': ['15.1-ALTER-TABLE#B1', '15.1-ALTER-TABLE#B2', '15.1-ALTER-TABLE#B3'],
    'variation_directions': 'ADD COLUMN；ADD COLUMN FIRST；MODIFY INT→BIGINT；ADD COLUMN ... ALGORITHM=INSTANT；重复列 1060。',
    'applicable_conditions': 'InnoDB；原有表 t 与两行种子数据；一次性隔离实例。',
    'result_summary': '列顺序为 z/a/b/d，a 类型变为 bigint；原有两行数据保留（z 与 d 为 NULL）；重复增加 d 报 1060；INSTANT 增加 c 成功。',
    'gaps': 'DISCARD/IMPORT TABLESPACE 文件闭环、并发 MDL 等待、NDB/FEDERATED 未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s6。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s6'),
        st('setup.use', 'USE r3s6'),
        st('setup.t', 'CREATE TABLE t(a INT PRIMARY KEY, b INT) ENGINE=InnoDB'),
        st('action.seed', 'INSERT INTO t VALUES (1,10),(2,20)'),
        st('action.add_d', 'ALTER TABLE t ADD COLUMN d INT'),
        st('action.add_z', 'ALTER TABLE t ADD COLUMN z INT FIRST'),
        st('action.modify_a', 'ALTER TABLE t MODIFY COLUMN a BIGINT'),
        st('assert.columns', "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT FROM information_schema.COLUMNS WHERE table_schema=DATABASE() AND table_name='t' ORDER BY ORDINAL_POSITION", rows=[
            ['z', 'int', 'YES', None], ['a', 'bigint', 'NO', None], ['b', 'int', 'YES', None], ['d', 'int', 'YES', None]]),
        st('assert.rows', 'SELECT z,a,b,d FROM t ORDER BY a', rows=[[None, 1, 10, None], [None, 2, 20, None]]),
        st('action.dup', 'ALTER TABLE t ADD COLUMN d INT', err=1060),
        st('variation.instant', 'ALTER TABLE t ADD COLUMN c INT, ALGORITHM=INSTANT'),
        st('assert.c', "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT FROM information_schema.COLUMNS WHERE table_schema=DATABASE() AND table_name='t' AND COLUMN_NAME='c'", rows=[['c', 'int', 'YES', None]]),
    ],
    'lookup_command': 'python3 -B lookup.py "ALTER TABLE" --branches --proof --citation behavior',
})

# S7 generated columns
scenarios.append({
    'id': 'S7',
    'mode': 'run',
    'user_question': '生成列 + 索引是否能用？VIRTUAL 和 STORED 的表达式怎么选？',
    'entry_ids': ['15.1-GENERATED-COLUMN', '15.1-CREATE-INDEX'],
    'branch_ids': ['15.1-GENERATED-COLUMN#B1', '15.1-GENERATED-COLUMN#B5'],
    'variation_directions': '默认 VIRTUAL 生成列；插入两行 (1,2),(3,4)；更新基列；显式写入/更新生成列 3105；STORED/VIRTUAL 对照；生成列上的索引。',
    'applicable_conditions': 'InnoDB；生成列表达式确定性；一次性隔离实例。',
    'result_summary': 't1 的 c 为 VIRTUAL GENERATED、表达式 (`a` + `b`)；插入后读回 [[1,2,3],[3,4,7]]；更新 a=10 后读回 [[10,2,12],[3,4,7]]；显式写 c 报 3105；t2 的 STORED/VIRTUAL 读回 [[5,10,6]]；t17 的 idx_g 索引列 g。',
    'gaps': '多值索引、JSON 函数索引、NDB/分区、版本和排序规则组合未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s7。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s7'),
        st('setup.use', 'USE r3s7'),
        st('setup.t1', 'CREATE TABLE t1(a INT, b INT, c INT AS (a+b)) ENGINE=InnoDB'),
        st('assert.t1_meta', "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, EXTRA, GENERATION_EXPRESSION FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t1' ORDER BY ORDINAL_POSITION", rows=[
            ['a', 'int', 'YES', None, '', ''], ['b', 'int', 'YES', None, '', ''],
            ['c', 'int', 'YES', None, 'VIRTUAL GENERATED', '(`a` + `b`)']]),
        st('action.t1_insert', 'INSERT INTO t1(a,b) VALUES (1,2),(3,4)'),
        st('assert.t1_rows', 'SELECT a,b,c FROM t1 ORDER BY a', rows=[[1, 2, 3], [3, 4, 7]]),
        st('action.write_gen', 'INSERT INTO t1(a,b,c) VALUES (1,1,99)', err=3105),
        st('action.update_gen', 'UPDATE t1 SET c=5 WHERE a=1', err=3105),
        st('action.update_base', 'UPDATE t1 SET a=10 WHERE b=2'),
        st('assert.t1_after_update', 'SELECT a,b,c FROM t1 ORDER BY b', rows=[[10, 2, 12], [3, 4, 7]]),
        st('variation.t2', 'CREATE TABLE t2(a INT, g INT GENERATED ALWAYS AS (a*2) STORED, v INT GENERATED ALWAYS AS (a+1) VIRTUAL) ENGINE=InnoDB'),
        st('action.t2_insert', 'INSERT INTO t2(a) VALUES (5)'),
        st('assert.t2_rows', 'SELECT a,g,v FROM t2', rows=[[5, 10, 6]]),
        st('variation.t17', 'CREATE TABLE t17(a INT, g INT AS (a+1) VIRTUAL, INDEX idx_g (g)) ENGINE=InnoDB'),
        st('assert.t17_index', "SELECT INDEX_NAME, COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t17' ORDER BY INDEX_NAME", rows=[['idx_g', 'g']]),
    ],
    'lookup_command': 'python3 -B lookup.py "GENERATED COLUMN" --branches --proof --citation behavior; python3 -B lookup.py "CREATE INDEX" --branches --proof --citation behavior',
})

# S8 INSERT / ODKU
scenarios.append({
    'id': 'S8',
    'mode': 'run',
    'user_question': 'INSERT 写默认值、生成列、自增和冲突更新怎么写？',
    'entry_ids': ['15.2-INSERT', '15.2-INSERT-ON-DUPLICATE-KEY-UPDATE'],
    'branch_ids': ['15.2-INSERT#B1', '15.2-INSERT#B5', '15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B1'],
    'variation_directions': 'INSERT VALUES 未指定列取默认；LAST_INSERT_ID；值个数不符 1136；生成列 DEFAULT；显式写生成列 3105；ODKU 冲突与插入。',
    'applicable_conditions': 'InnoDB；默认严格 sql_mode；ODKU 依赖主键/唯一键冲突；一次性隔离实例。',
    'result_summary': 'INSERT t(v) 写 1 行读回 [1,1,\'x\']、LAST_INSERT_ID=1；值个数不符报 1136；生成列 gc 写 DEFAULT 读回 10，显式写 99 报 3105；ODKU 冲突将 v 更新为 11，新键插入后读回 [[1,11],[2,20]]。',
    'gaps': 'CLIENT_FOUND_ROWS、批量行大小上限、触发器交互未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s8。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s8'),
        st('setup.use', 'USE r3s8'),
        st('setup.t', 'CREATE TABLE t(id INT PRIMARY KEY AUTO_INCREMENT, v INT NOT NULL DEFAULT 7, s VARCHAR(10) DEFAULT \'x\', KEY k(v)) ENGINE=InnoDB'),
        st('action.t_insert', 'INSERT INTO t(v) VALUES (1)'),
        st('assert.t_row', 'SELECT id, v, s FROM t ORDER BY id', rows=[[1, 1, 'x']]),
        st('assert.last_id', 'SELECT LAST_INSERT_ID()', rows=[[1]]),
        st('action.t_arity', 'INSERT INTO t(v) VALUES (1,2)', err=1136),
        st('setup.g', 'CREATE TABLE g(id INT PRIMARY KEY, v INT, gc INT AS (v*2) STORED) ENGINE=InnoDB'),
        st('action.g_default', 'INSERT INTO g(id,v,gc) VALUES (1, 5, DEFAULT)'),
        st('assert.g_row', 'SELECT id, v, gc FROM g ORDER BY id', rows=[[1, 5, 10]]),
        st('action.g_explicit', 'INSERT INTO g(id,v,gc) VALUES (2, 6, 99)', err=3105),
        st('setup.u', 'CREATE TABLE u(id INT PRIMARY KEY, v INT) ENGINE=InnoDB'),
        st('action.u_seed', 'INSERT INTO u VALUES (1,10)'),
        st('action.u_odku', 'INSERT INTO u VALUES (1,20) ON DUPLICATE KEY UPDATE v=v+1'),
        st('assert.u_row1', 'SELECT id,v FROM u ORDER BY id', rows=[[1, 11]]),
        st('variation.u_new', 'INSERT INTO u VALUES (2,20) ON DUPLICATE KEY UPDATE v=v+1'),
        st('assert.u_rows', 'SELECT id,v FROM u ORDER BY id', rows=[[1, 11], [2, 20]]),
    ],
    'lookup_command': 'python3 -B lookup.py INSERT --branches --proof --citation behavior; python3 -B lookup.py "INSERT ON DUPLICATE KEY UPDATE" --branches --proof --citation behavior',
})

# S9 UPDATE / DELETE
scenarios.append({
    'id': 'S9',
    'mode': 'run',
    'user_question': 'UPDATE/DELETE 带 ORDER BY/LIMIT、子查询和种子数据时要注意什么？',
    'entry_ids': ['15.2-UPDATE', '15.2-DELETE'],
    'branch_ids': ['15.2-UPDATE#B1', '15.2-UPDATE#B3', '15.2-DELETE#B1', '15.2-DELETE#B3', '15.2-DELETE#B4'],
    'variation_directions': 'UPDATE 单行；DELETE 单行/无行/IN 子查询/ORDER BY DESC LIMIT 1；同表子查询 1093；UPDATE ORDER BY LIMIT。',
    'applicable_conditions': 'InnoDB；表 t 有种子数据；单表 DELETE/UPDATE 允许 ORDER BY+LIMIT；同表子查询需派生表或 CTE 绕行；一次性隔离实例。',
    'result_summary': 'UPDATE id=1 后 v=11；DELETE id=1 后剩 2..6；建立 s 后 IN 子查询删除 5/6，剩 2/3/4；同表子查询报 1093；ORDER BY DESC LIMIT 1 删除 id=4；UPDATE ORDER BY DESC LIMIT 1 只把 id=3 的 v 增为 31。',
    'gaps': '并发锁等待/隔离级别可见性、触发器副作用、分区裁剪细节未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s9。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s9'),
        st('setup.use', 'USE r3s9'),
        st('setup.t', 'CREATE TABLE t(id INT PRIMARY KEY AUTO_INCREMENT, v INT, KEY k(v)) ENGINE=InnoDB'),
        st('action.seed', 'INSERT INTO t(v) VALUES (10),(20),(30),(40),(50),(60)'),
        st('action.update1', 'UPDATE t SET v=11 WHERE id=1'),
        st('assert.after_update1', 'SELECT id,v FROM t ORDER BY id', rows=[[1, 11], [2, 20], [3, 30], [4, 40], [5, 50], [6, 60]]),
        st('action.delete1', 'DELETE FROM t WHERE id=1'),
        st('assert.after_delete1', 'SELECT id,v FROM t ORDER BY id', rows=[[2, 20], [3, 30], [4, 40], [5, 50], [6, 60]]),
        st('setup.s', 'CREATE TABLE s(id INT PRIMARY KEY) ENGINE=InnoDB'),
        st('action.s_seed', 'INSERT INTO s VALUES (5),(6)'),
        st('action.delete_in', 'DELETE FROM t WHERE id IN (SELECT id FROM s)'),
        st('assert.after_delete_in', 'SELECT id,v FROM t ORDER BY id', rows=[[2, 20], [3, 30], [4, 40]]),
        st('action.delete_same_table', 'DELETE FROM t WHERE id IN (SELECT id FROM t)', err=1093),
        st('action.delete_limit', 'DELETE FROM t ORDER BY id DESC LIMIT 1'),
        st('assert.after_delete_limit', 'SELECT id,v FROM t ORDER BY id', rows=[[2, 20], [3, 30]]),
        st('variation.update_limit', 'UPDATE t SET v=v+1 ORDER BY id DESC LIMIT 1'),
        st('assert.after_update_limit', 'SELECT id,v FROM t ORDER BY id', rows=[[2, 20], [3, 31]]),
    ],
    'lookup_command': 'python3 -B lookup.py UPDATE --branches --proof --citation behavior; python3 -B lookup.py DELETE --branches --proof --citation behavior',
})

# S10 SELECT WHERE / JOIN
scenarios.append({
    'id': 'S10',
    'mode': 'run',
    'user_question': 'SELECT WHERE 的 NULL 比较、AND/OR 优先级和 JOIN 的类型/列展开怎么查？',
    'entry_ids': ['15.2-SELECT-WHERE', '15.2-JOIN'],
    'branch_ids': ['15.2-SELECT-WHERE#B1', '15.2-SELECT-WHERE#B2', '15.2-JOIN#B1', '15.2-JOIN#B3'],
    'variation_directions': 'WHERE v=10 / v=NULL / v<=>NULL / v IS NULL / IN；AND/OR 优先级；NATURAL JOIN；LEFT JOIN USING；NATURAL JOIN 后写 ON 报 1064。',
    'applicable_conditions': 'InnoDB；NULL 比较需用 IS NULL/<=>；NATURAL/USING 会合并同名列；一次性隔离实例。',
    'result_summary': 'WHERE v=10 返回 1/5；v=NULL 为空、v<=>NULL 返回 2；OR/AND 优先级返回 1/4/5；IN (10,20) 返回 1/4/5/6；NATURAL JOIN 返回 [[1,1,1]]；LEFT JOIN USING 返回合并列且无匹配行补 NULL；NATURAL JOIN ON 报 1064。',
    'gaps': '执行计划/物化、外连接优化、索引条件下推、复杂相关子查询未测。',
    'cleanup': '一次性隔离实例；手工复跑后 DROP DATABASE r3s10。',
    'steps': [
        st('setup.db', 'CREATE DATABASE r3s10'),
        st('setup.use', 'USE r3s10'),
        st('setup.t', 'CREATE TABLE t(id INT PRIMARY KEY, v INT, s VARCHAR(5)) ENGINE=InnoDB'),
        st('action.seed', "INSERT INTO t VALUES (1,10,'a'),(2,NULL,'b'),(3,5,''),(4,20,'A'),(5,10,'b'),(6,20,'b')"),
        st('assert.where_eq', 'SELECT id FROM t WHERE v=10 ORDER BY id', rows=[[1], [5]]),
        st('assert.where_null_eq', 'SELECT id FROM t WHERE v=NULL ORDER BY id', rows=[]),
        st('assert.where_null_safe', 'SELECT id FROM t WHERE v<=>NULL ORDER BY id', rows=[[2]]),
        st('assert.where_is_null', 'SELECT id FROM t WHERE v IS NULL ORDER BY id', rows=[[2]]),
        st('assert.where_in', 'SELECT id FROM t WHERE v IN (10,20) ORDER BY id', rows=[[1], [4], [5], [6]]),
        st('assert.where_precedence', "SELECT id FROM t WHERE v=10 OR v=20 AND s='a' ORDER BY id", rows=[[1], [4], [5]]),
        st('setup.n1', 'CREATE TABLE n1(i INT, j INT)'),
        st('setup.n2', 'CREATE TABLE n2(k INT, j INT)'),
        st('action.n1_seed', 'INSERT INTO n1 VALUES (1,1),(NULL,2)'),
        st('action.n2_seed', 'INSERT INTO n2 VALUES (1,1),(2,NULL)'),
        st('assert.natural_join', 'SELECT * FROM n1 NATURAL JOIN n2', rows=[[1, 1, 1]]),
        st('assert.left_using', 'SELECT * FROM n1 LEFT JOIN n2 USING (j)', rows=[[1, 1, 1], [2, None, None]]),
        st('assert.left_on', 'SELECT * FROM n1 LEFT JOIN n2 ON n1.j=n2.j', rows=[[1, 1, 1, 1], [None, 2, None, None]]),
        st('assert.natural_on_error', 'SELECT * FROM n1 NATURAL JOIN n2 ON n1.j=n2.j', err=1064),
    ],
    'lookup_command': 'python3 -B lookup.py "SELECT WHERE" --branches --proof --citation behavior; python3 -B lookup.py JOIN --branches --proof --citation behavior',
})

# S11 version exclusion
scenarios.append({
    'id': 'S11',
    'mode': 'version_exclusion',
    'user_question': 'MySQL 8.0.22 支持 EXCEPT/INTERSECT 吗？如果写会怎样？',
    'entry_ids': ['EXCEPT', 'INTERSECT'],
    'branch_ids': [],
    'variation_directions': '目标版本固定 MySQL 8.0.22；EXCEPT 与 INTERSECT 是两条独立版本排除，分别核对。',
    'applicable_conditions': '不执行受限操作；用 excluded.jsonl 与旧 samples 的解析错误步核对；两者均自 8.0.31 起。',
    'result_summary': '8.0.22 对 SELECT 1 EXCEPT SELECT 2 与 SELECT 1 INTERSECT SELECT 2 均报 1064；excluded.jsonl 记录 introduced=8.0.31。不能当作可用语法。',
    'gaps': '这是版本排除，不是可引用行为；需要后续目标版本才能验证语义。',
    'cleanup': '无需执行；仅做版本排除核对。',
    'sql_script': 'SELECT 1 EXCEPT SELECT 2; SELECT 1 INTERSECT SELECT 2;',
    'exclusions': ['EXCEPT', 'INTERSECT'],
    'lookup_command': 'python3 -B lookup.py EXCEPT --proof; python3 -B lookup.py INTERSECT --proof',
})

# S12 environment candidate
scenarios.append({
    'id': 'S12',
    'mode': 'environment_candidate',
    'user_question': 'ALTER LOGFILE GROUP 这类 NDB 语句在 8.0.22 能直接验证吗？',
    'entry_ids': ['15.1-ALTER-LOGFILE-GROUP'],
    'branch_ids': ['15.1-ALTER-LOGFILE-GROUP#B1', '15.1-ALTER-LOGFILE-GROUP#B2', '15.1-ALTER-LOGFILE-GROUP#B3'],
    'variation_directions': '环境依赖：NDB Cluster Disk Data；普通实例无 NDB 引擎；不运行受限操作，仅核对候选与未测原因。',
    'applicable_conditions': '需要真实 NDB Cluster；核准的普通隔离 8.0.22 实例未执行；不能把无 NDB 的错误替代 NDB 语义。',
    'result_summary': '3 个分支均为 candidate；unknown/omissions 明确记录依赖 NDB；本轮不执行。',
    'gaps': '真实 NDB Cluster 与多节点失败行为未验证，保留下一轮环境补测。',
    'cleanup': '不执行受限操作。',
    'sql_script': "ALTER LOGFILE GROUP lg_3 ADD UNDOFILE 'undo_10.dat' INITIAL_SIZE=32M ENGINE=NDBCLUSTER;",
    'lookup_command': 'python3 -B lookup.py "ALTER LOGFILE GROUP" --branches --proof',
})

out = B / 'output/r3/scenarios.json'
out.write_text(json.dumps({'version': '8.0.22', 'source': 'R3 structured scenario source', 'scenarios': scenarios},
                          ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'scenarios': len(scenarios), 'path': str(out.relative_to(B))}, ensure_ascii=False))
