# T-type-char · CHAR（string-fixed）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：CHAR
- **别名/同义词**：CHAR、NCHAR、NATIONAL CHAR
- **存储**：{"value": "M × 字符集最大字节数（定长）", "source": "manual"}
- **取值范围**：{"rule": "最多 M 个字符", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "字符数", "valid": [0, 255], "default": 1}]
- **修饰符**：CHARACTER SET、COLLATE、BINARY、NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`b`
- **备注**：检索时去除尾随空格，除非 sql_mode 含 PAD_CHAR_TO_FULL_LENGTH
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/char.html（CHAR(M) M 0..255；CHAR 省略长度等于 CHAR(1)；检索时去除尾随空格）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| CHAR | accept | {"data_type": "char", "column_type": "char(1)", "char_max": 1} | 手册：省略长度等于 CHAR(1) |
| CHAR(0) | accept | {"data_type": "char", "column_type": "char(0)", "char_max": 0} |  |
| CHAR(255) | accept | {"data_type": "char", "column_type": "char(255)", "char_max": 255} | M 上限 255 |
| CHAR(256) | reject | — | M 上限 255 |
| CHAR(10) CHARACTER SET utf8mb4 | accept | {"data_type": "char", "column_type": "char(10)", "charset": "utf8mb4"} |  |
| CHAR(10) CHARACTER SET latin1 | accept | {"data_type": "char", "charset": "latin1"} |  |
| NCHAR(10) | accept | {"data_type": "char", "column_type": "char(10)"} | NCHAR 是 CHAR 的同义词并隐含 utf8mb3 |
| CHAR(10) BINARY | accept | {"data_type": "char"} | BINARY 属性改变排序规则；具体形式按观察记录 |
| CHAR(10) CHARACTER SET binary | accept | {"data_type": "binary", "column_type": "binary(10)", "char_max": 10, "char_octet": 10, "charset": null, "collation": null} | 手册：CHAR 指定 binary 字符集后等同 BINARY |

### 对象上下文适用性（计划中的上下文与实测终态）

| 上下文 | 说明 | 预期 | 实测终态 | 实测结果 | 依据 |
|---|---|---|---|---|---|
| generated-virtual-target | 作为 VIRTUAL 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-stored-target | 作为 STORED 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-source | 作为生成列表达式的来源列 | accept | as_expected | success | 手册：生成列表达式可引用同表的其他列 |
| index-plain | 普通二级索引 | accept | as_expected | success | 手册：该类型可直接作为索引列 |
| index-prefix | 带前缀长度 2 的索引 | accept | as_expected | success | 手册：字符串与 BLOB/TEXT 可使用前缀索引；前缀短于列长时 STATISTICS.SUB_PART 记录该长度 |
| index-unique | 唯一索引 | accept | as_expected | success | 手册：唯一索引同样受前缀长度与类型限制；空间索引不能是唯一索引 |
| default-literal | DEFAULT 字面量 | accept | as_expected | success | 手册：BLOB、TEXT、GEOMETRY、JSON 列不能有字面量默认值；空间类型没有合法字面量 |
| default-expression | DEFAULT (表达式) | either | observed | success | 8.0.13 起支持表达式默认值；本类型是否接受按观察记录 |
| primary-key | 作为主键 | accept | as_expected | success | 手册：主键需要 NOT NULL 且可完整索引；BLOB/TEXT/JSON/空间类型不能作为主键 |
| auto-increment | AUTO_INCREMENT | reject | as_expected | rejected | MySQL 8.0 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，且自增列必须定义为键；浮点自 8.0.17 起弃用（浮点见另一分支） |
| foreign-key | 作为外键列 | accept | as_expected | success | 外键要求两端类型一致且父表有索引。 |
| partition-key | 作为分区键 | accept | as_expected | success | 手册：BLOB/TEXT/JSON/空间类型不能作为分区键；其余类型按观察记录 |
| trigger-new-old | 触发器中读取 NEW.b | accept | as_expected | success | 手册：触发器可通过 NEW/OLD 引用普通列 |
| view-column | 作为视图列 | accept | as_expected | success | 手册：视图列沿用基表列类型 |
| temporary-table | 作为临时表列 | accept | as_expected | success | 手册：临时表支持与普通表相同的列类型 |
| routine-parameter | 作为存储过程参数 | accept | as_expected | success | 手册：存储过程参数可使用任意数据类型 |
| prepare-binding | SQL 级 PREPARE/EXECUTE 绑定 | accept | as_expected | success | 手册：SQL 级预处理可用 USING 绑定用户变量 |

### 取值样本（计划中的输入与预期）

| 样本 | 字面量 | 模式 | 预期结果 | 预期回读 | 依据 |
|---|---|---|---|---|---|
| letter | 'A' | strict | accept | "A" |  |
| empty | '' | strict | accept | "" |  |
| trailing-spaces | 'A   ' | strict | accept | "A" | 手册：CHAR 检索时去除尾随空格 |
| exact | 'ABCD' | strict | accept | "ABCD" |  |
| over-strict | 'ABCDE' | strict | reject（errno 1406） | — | 严格模式超长报 1406 |
| over-loose | 'ABCDE' | loose | accept | "ABCD" | 非严格模式截断并告警 1265 |
| multibyte | '中' | strict | accept | "中" |  |
| null | NULL | strict | accept | — |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-char.compare | CHAR 比较与排序 | none | 1 | `case-and-pad` | CHAR 的比较与排序 |
| fac.T-type-char.context | CHAR 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | CHAR 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-char.declaration | CHAR 声明形式 | none | 9 | `bare`, `binary-attribute`, `charset-binary`, `charset-latin1`, `charset-utf8mb4`, `m0`, `m255`, `m256`, `nchar` | CHAR 列的声明写法 |
| fac.T-type-char.special | CHAR 特有行为 | none | 1 | `pad-char-to-full-length` | CHAR 的类型特有行为 |
| fac.T-type-char.value | CHAR 写入值 | char | 8 | `empty`*, `exact`*, `letter`, `multibyte`, `null`*, `over-loose`*, `over-strict`*, `trailing-spaces`* | 写入 CHAR 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-char.charset-binary-normalization | CHAR(10) CHARACTER SET binary 在 8.0.22 上被接受并归一化为 binary(10)：information_schema.COLUMNS 中 DATA_TYPE 为 binary、COLUMN_TYPE 为 binary(10)，CHARACTER_MAXIMUM_LENGTH 与 CHARACTER_OCTET_LENGTH 均为 10，CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL。 | type=CHAR(10) CHARACTER SET binary | `run.T-type-char.20261215T024252Z.27ad` | 1 | 2 | 支持 2 | `cas.T-type-char.declaration.0009.s01`, `cas.T-type-char.declaration.0009.s02` |
| clm.T-type-char.comparison | CHAR(4) 在默认排序规则 utf8mb4_0900_ai_ci 下：写入 'A'、'a'、'A   ' 三行后，SELECT id FROM t WHERE b = 'A' ORDER BY id 返回 id 1、2、3（大小写不敏感且忽略尾随空格）。 | type=CHAR(4)；collation=utf8mb4_0900_ai_ci | `run.T-type-char.20261215T024252Z.27ad` | 1 | 2 | 支持 2 | `cas.T-type-char.compare.0018.s02`, `cas.T-type-char.compare.0018.s03` |
| clm.T-type-char.context-auto-increment | 声明 b CHAR(4) NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=CHAR；context=AUTO_INCREMENT；declaration=CHAR(4) NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 1 | 支持 1 | `cas.T-type-char.context-auto-increment.0029.s01` |
| clm.T-type-char.context-default-and-key | CHAR 列可使用 DEFAULT 字面量：CREATE TABLE t (b CHAR(4) DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 1 | 支持 1 | `cas.T-type-char.context-default-literal.0026.s01` |
| clm.T-type-char.context-foreign-key | CHAR 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 2 | 支持 2 | `cas.T-type-char.context-foreign-key.0030.s01`, `cas.T-type-char.context-foreign-key.0030.s02` |
| clm.T-type-char.context-generated-columns | CHAR 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-char.20261215T024252Z.27ad` | 3 | 9 | 支持 9 | `cas.T-type-char.context-generated-source.0022.s01`, `cas.T-type-char.context-generated-source.0022.s02`, `cas.T-type-char.context-generated-source.0022.s03` |
| clm.T-type-char.context-index-plain | CHAR 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 3 | 支持 3 | `cas.T-type-char.context-index-plain.0023.s01`, `cas.T-type-char.context-index-plain.0023.s02`, `cas.T-type-char.context-index-plain.0023.s03` |
| clm.T-type-char.context-index-prefix | CHAR 列可使用前缀长度 2 的索引：声明被接受，information_schema.STATISTICS.SUB_PART 记录为 2。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=前缀索引；prefix=2 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 2 | 支持 2 | `cas.T-type-char.context-index-prefix.0024.s01`, `cas.T-type-char.context-index-prefix.0024.s02` |
| clm.T-type-char.context-index-unique | CHAR 列可作为唯一索引列：CREATE TABLE t (b CHAR(4), UNIQUE KEY u(b)) 声明被接受。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 1 | 支持 1 | `cas.T-type-char.context-index-unique.0025.s01` |
| clm.T-type-char.context-partition-key | CHAR 列可作为 KEY 分区键：CREATE TABLE t (b CHAR(4)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 1 | 支持 1 | `cas.T-type-char.context-partition-key.0031.s01` |
| clm.T-type-char.context-prepare-binding | CHAR 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-char.20261215T024252Z.27ad` | 1 | 3 | 支持 3 | `cas.T-type-char.context-prepare-binding.0036.s02`, `cas.T-type-char.context-prepare-binding.0036.s04`, `cas.T-type-char.context-prepare-binding.0036.s05` |
| clm.T-type-char.context-primary-key | CHAR 列可作为主键：CREATE TABLE t (b CHAR(4) NOT NULL PRIMARY KEY) 声明被接受。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 1 | 支持 1 | `cas.T-type-char.context-primary-key.0028.s01` |
| clm.T-type-char.context-routine-parameter | CHAR 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 1 | 支持 1 | `cas.T-type-char.context-routine-parameter.0035.s01` |
| clm.T-type-char.context-temporary-table | CHAR 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 3 | 支持 3 | `cas.T-type-char.context-temporary-table.0034.s01`, `cas.T-type-char.context-temporary-table.0034.s02`, `cas.T-type-char.context-temporary-table.0034.s03` |
| clm.T-type-char.context-trigger-new | CHAR 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-char.20261215T024252Z.27ad` | 1 | 3 | 支持 3 | `cas.T-type-char.context-trigger-new-old.0032.s02`, `cas.T-type-char.context-trigger-new-old.0032.s03`, `cas.T-type-char.context-trigger-new-old.0032.s04` |
| clm.T-type-char.context-view-column | CHAR 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=CHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-char.20261215T024252Z.27ad` | 1 | 2 | 支持 2 | `cas.T-type-char.context-view-column.0033.s01`, `cas.T-type-char.context-view-column.0033.s02` |
| clm.T-type-char.declaration-forms | CHAR 在 8.0.22 上的声明：CHAR（省略长度）、CHAR(0)、CHAR(255)、CHAR(10) CHARACTER SET utf8mb4、CHAR(10) CHARACTER SET latin1、CHAR(10) BINARY 与 NCHAR(10) 的建表语句均被接受；省略长度时 COLUMN_TYPE 为 char(1)，CHAR(0)、CHAR(255) 的 COLUMN_TYPE 分别为 char(0)、char(255)，NCHAR(10) 归一化为 char(10)，两种 CHARACTER SET 形式的 CHARACTER_SET_NAME 分别为 utf8mb4 与 latin1；CHAR(256) 被拒绝并报 1074（column_length）。 | type=CHAR | `run.T-type-char.20261215T024252Z.27ad` | 8 | 15 | 支持 15 | `cas.T-type-char.declaration.0001.s01`, `cas.T-type-char.declaration.0001.s02`, `cas.T-type-char.declaration.0002.s01` |
| clm.T-type-char.pad-to-full-length | CHAR(4) 列写入 'A' 后，默认回读 HEX 为 41、OCTET_LENGTH 为 1；会话 sql_mode 加入 PAD_CHAR_TO_FULL_LENGTH 后，回读 HEX 为 41202020、OCTET_LENGTH 为 4。 | type=CHAR(4)；sql_mode=PAD_CHAR_TO_FULL_LENGTH | `run.T-type-char.20261215T024252Z.27ad` | 1 | 4 | 支持 4 | `cas.T-type-char.special-pad-char-to-full-length.0019.s02`, `cas.T-type-char.special-pad-char-to-full-length.0019.s03`, `cas.T-type-char.special-pad-char-to-full-length.0019.s04` |
| clm.T-type-char.short-values-roundtrip | CHAR(4) 列在严格模式下写入 'A'、''、'ABCD' 与 '中' 均成功（语句未报错），回读分别为 'A'、''、'ABCD' 与 '中'。 | type=CHAR(4)；declaration=CHAR(4)（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs='A' / '' / 'ABCD' / '中'；charset=utf8mb4；collation=utf8mb4_0900_ai_ci；connection_charset=utf8mb4（@@character_set_client / @@character_set_connection） | `run.T-type-char.20261215T024252Z.27ad` | 4 | 8 | 支持 8 | `cas.T-type-char.value-boundary.0010.s02`, `cas.T-type-char.value-boundary.0010.s03`, `cas.T-type-char.value-boundary.0011.s02` |
| clm.T-type-char.trailing-space-and-overflow | CHAR(4) 在 8.0.22 上：写入 'A   ' 后回读为 'A'（检索时去除尾随空格）；严格模式下写入 'ABCDE' 被拒绝并报 1406（data_too_long），表保持为空；非严格模式下写入 'ABCDE' 成功并产生告警 1265，回读为 'ABCD'。 | type=CHAR(4) | `run.T-type-char.20261215T024252Z.27ad` | 3 | 6 | 支持 6 | `cas.T-type-char.value-boundary.0012.s02`, `cas.T-type-char.value-boundary.0012.s03`, `cas.T-type-char.value-boundary.0014.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-char.charset-binary-normalization`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.declaration.0009` | `cas.T-type-char.declaration.0009.s01` | define | CREATE TABLE t (b CHAR(10) CHARACTER SET binary) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.declaration.0009` | `cas.T-type-char.declaration.0009.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary(10)"}, {"t": "any"}, {"t": "int", "v": 10}, {"t": "int", "v": 10}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 10}, {"t": "n | match | 支持 |

#### `clm.T-type-char.comparison`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.compare.0018` | `cas.T-type-char.compare.0018.s02` | write | INSERT INTO t VALUES (1, 'A'), (2, 'a'), (3, 'A   ') | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.compare.0018` | `cas.T-type-char.compare.0018.s03` | read | SELECT id FROM t WHERE b = 'A' ORDER BY id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-auto-increment.0029` | `cas.T-type-char.context-auto-increment.0029.s01` | define | CREATE TABLE t (b CHAR(4) NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-char.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-default-literal.0026` | `cas.T-type-char.context-default-literal.0026.s01` | define | CREATE TABLE t (b CHAR(4) DEFAULT 'A') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-foreign-key.0030` | `cas.T-type-char.context-foreign-key.0030.s01` | define | CREATE TABLE p (b CHAR(4) NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-foreign-key.0030` | `cas.T-type-char.context-foreign-key.0030.s02` | define | CREATE TABLE t (b CHAR(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-generated-source.0022` | `cas.T-type-char.context-generated-source.0022.s01` | define | CREATE TABLE t (b CHAR(4), g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-source.0022` | `cas.T-type-char.context-generated-source.0022.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-source.0022` | `cas.T-type-char.context-generated-source.0022.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-stored-target.0021` | `cas.T-type-char.context-generated-stored-target.0021.s01` | define | CREATE TABLE t (b CHAR(4), g CHAR(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-stored-target.0021` | `cas.T-type-char.context-generated-stored-target.0021.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-stored-target.0021` | `cas.T-type-char.context-generated-stored-target.0021.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-virtual-target.0020` | `cas.T-type-char.context-generated-virtual-target.0020.s01` | define | CREATE TABLE t (b CHAR(4), g CHAR(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-virtual-target.0020` | `cas.T-type-char.context-generated-virtual-target.0020.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-generated-virtual-target.0020` | `cas.T-type-char.context-generated-virtual-target.0020.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-index-plain.0023` | `cas.T-type-char.context-index-plain.0023.s01` | define | CREATE TABLE t (b CHAR(4), KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-index-plain.0023` | `cas.T-type-char.context-index-plain.0023.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-index-plain.0023` | `cas.T-type-char.context-index-plain.0023.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-index-prefix`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-index-prefix.0024` | `cas.T-type-char.context-index-prefix.0024.s01` | define | CREATE TABLE t (b CHAR(4), KEY i(b(2))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-index-prefix.0024` | `cas.T-type-char.context-index-prefix.0024.s02` | observe | SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-index-unique.0025` | `cas.T-type-char.context-index-unique.0025.s01` | define | CREATE TABLE t (b CHAR(4), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-partition-key.0031` | `cas.T-type-char.context-partition-key.0031.s01` | define | CREATE TABLE t (b CHAR(4)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-prepare-binding.0036` | `cas.T-type-char.context-prepare-binding.0036.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-prepare-binding.0036` | `cas.T-type-char.context-prepare-binding.0036.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-prepare-binding.0036` | `cas.T-type-char.context-prepare-binding.0036.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-primary-key.0028` | `cas.T-type-char.context-primary-key.0028.s01` | define | CREATE TABLE t (b CHAR(4) NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-routine-parameter.0035` | `cas.T-type-char.context-routine-parameter.0035.s01` | define | CREATE PROCEDURE p(IN x CHAR(4)) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-temporary-table.0034` | `cas.T-type-char.context-temporary-table.0034.s01` | define | CREATE TEMPORARY TABLE tt (b CHAR(4)) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-temporary-table.0034` | `cas.T-type-char.context-temporary-table.0034.s02` | write | INSERT INTO tt VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-temporary-table.0034` | `cas.T-type-char.context-temporary-table.0034.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-trigger-new-old.0032` | `cas.T-type-char.context-trigger-new-old.0032.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-trigger-new-old.0032` | `cas.T-type-char.context-trigger-new-old.0032.s03` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-trigger-new-old.0032` | `cas.T-type-char.context-trigger-new-old.0032.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.context-view-column.0033` | `cas.T-type-char.context-view-column.0033.s01` | define | CREATE TABLE t (b CHAR(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.context-view-column.0033` | `cas.T-type-char.context-view-column.0033.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.declaration.0001` | `cas.T-type-char.declaration.0001.s01` | define | CREATE TABLE t (b CHAR) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.declaration.0001` | `cas.T-type-char.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(1)"}, {"t": "any"}, {"t": "int", "v": 1}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(1)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}, {"t": "null"},  | match | 支持 |
| `cas.T-type-char.declaration.0002` | `cas.T-type-char.declaration.0002.s01` | define | CREATE TABLE t (b CHAR(0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.declaration.0002` | `cas.T-type-char.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(0)"}, {"t": "any"}, {"t": "int", "v": 0}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(0)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "null"},  | match | 支持 |
| `cas.T-type-char.declaration.0003` | `cas.T-type-char.declaration.0003.s01` | define | CREATE TABLE t (b CHAR(255)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.declaration.0003` | `cas.T-type-char.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(255)"}, {"t": "any"}, {"t": "int", "v": 255}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(255)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 1020}, {"t": "n | match | 支持 |
| `cas.T-type-char.declaration.0004` | `cas.T-type-char.declaration.0004.s01` | define | CREATE TABLE t (b CHAR(256)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_length"} | {"errno": 1074, "message": "Column length too big for column 'b' (max = 255); use BLOB or TEXT instead", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1074, "Colum | match | 支持 |
| `cas.T-type-char.declaration.0005` | `cas.T-type-char.declaration.0005.s01` | define | CREATE TABLE t (b CHAR(10) CHARACTER SET utf8mb4) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.declaration.0005` | `cas.T-type-char.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 40}, {"t": "null" | match | 支持 |
| `cas.T-type-char.declaration.0006` | `cas.T-type-char.declaration.0006.s01` | define | CREATE TABLE t (b CHAR(10) CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.declaration.0006` | `cas.T-type-char.declaration.0006.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "str", "v": "latin | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 10}, {"t": "null" | match | 支持 |
| `cas.T-type-char.declaration.0007` | `cas.T-type-char.declaration.0007.s01` | define | CREATE TABLE t (b NCHAR(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3720, "NATIONAL/NCHAR/NVARCHAR implies the character set UTF8MB3, which will be replaced | match | 支持 |
| `cas.T-type-char.declaration.0007` | `cas.T-type-char.declaration.0007.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 30}, {"t": "null" | match | 支持 |
| `cas.T-type-char.declaration.0008` | `cas.T-type-char.declaration.0008.s01` | define | CREATE TABLE t (b CHAR(10) BINARY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1287, "'BINARY as attribute of a type' is deprecated and will be removed in a future rel | match | 支持 |
| `cas.T-type-char.declaration.0008` | `cas.T-type-char.declaration.0008.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 40}, {"t": "null" | match | 支持 |

#### `clm.T-type-char.pad-to-full-length`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.special-pad-char-to-full-length.0019` | `cas.T-type-char.special-pad-char-to-full-length.0019.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.special-pad-char-to-full-length.0019` | `cas.T-type-char.special-pad-char-to-full-length.0019.s03` | read | SELECT HEX(b), OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.special-pad-char-to-full-length.0019` | `cas.T-type-char.special-pad-char-to-full-length.0019.s04` | write | SET SESSION sql_mode = CONCAT_WS(',', @@SESSION.sql_mode, 'PAD_CHAR_TO_FULL_LENGTH') | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3090, "Changing sql mode 'PAD_CHAR_TO_FULL_LENGTH' is deprecated. It will be removed in  | match | 支持 |
| `cas.T-type-char.special-pad-char-to-full-length.0019` | `cas.T-type-char.special-pad-char-to-full-length.0019.s05` | read | SELECT HEX(b), OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "str", "v": "41202020"}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41202020"}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.short-values-roundtrip`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.value-boundary.0010` | `cas.T-type-char.value-boundary.0010.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0010` | `cas.T-type-char.value-boundary.0010.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "A"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "A"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0011` | `cas.T-type-char.value-boundary.0011.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0011` | `cas.T-type-char.value-boundary.0011.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": ""}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0013` | `cas.T-type-char.value-boundary.0013.s02` | write | INSERT INTO t VALUES ('ABCD') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0013` | `cas.T-type-char.value-boundary.0013.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "ABCD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "ABCD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0016` | `cas.T-type-char.value-boundary.0016.s02` | write | INSERT INTO t VALUES ('中') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0016` | `cas.T-type-char.value-boundary.0016.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "中"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "中"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-char.trailing-space-and-overflow`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-char.value-boundary.0012` | `cas.T-type-char.value-boundary.0012.s02` | write | INSERT INTO t VALUES ('A   ') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0012` | `cas.T-type-char.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "A"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "A"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0014` | `cas.T-type-char.value-boundary.0014.s02` | write | INSERT INTO t VALUES ('ABCDE') | {"error_class": "data_too_long"} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-char.value-boundary.0014` | `cas.T-type-char.value-boundary.0014.s03` | read | SELECT b FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-char.value-boundary.0015` | `cas.T-type-char.value-boundary.0015.s02` | write | INSERT INTO t VALUES ('ABCDE') | {"warning_subset": [1265]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1265, "Data truncated for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-char.value-boundary.0015` | `cas.T-type-char.value-boundary.0015.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "ABCD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "ABCD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-char.context-observed | CHAR 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值。 | type=CHAR；contexts=default-expression | `run.T-type-char.20261215T024252Z.27ad` | 1 | 0 | 整例（未迁移） 1、反证 1 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-char.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-char.context-default-expression.0027 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-char.value-boundary.0017 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-char
python3 -m lab.mysql8022.run --package T-type-char
python3 -m tools.compare_runs --package T-type-char
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-char.20261213T142655Z.7420 | 2026-12-13T14:26:57Z | 2026-12-13T14:26:58Z | 36 |
| run.T-type-char.20261213T142916Z.0e0c | 2026-12-13T14:29:18Z | 2026-12-13T14:29:18Z | 36 |
| run.T-type-char.20261213T150948Z.a878 | 2026-12-13T15:09:50Z | 2026-12-13T15:09:50Z | 36 |
| run.T-type-char.20261213T154007Z.154f | 2026-12-13T15:40:08Z | 2026-12-13T15:40:09Z | 36 |
| run.T-type-char.20261213T154010Z.03dd | 2026-12-13T15:40:12Z | 2026-12-13T15:40:13Z | 36 |
| run.T-type-char.20261214T041831Z.fbf4 | 2026-12-14T04:18:33Z | 2026-12-14T04:18:34Z | 36 |
| run.T-type-char.20261214T041835Z.7e09 | 2026-12-14T04:18:36Z | 2026-12-14T04:18:37Z | 36 |
| run.T-type-char.20261214T152826Z.e175 | 2026-12-14T15:28:27Z | 2026-12-14T15:28:28Z | 36 |
| run.T-type-char.20261214T152829Z.19b7 | 2026-12-14T15:28:31Z | 2026-12-14T15:28:32Z | 36 |
| run.T-type-char.20261215T024248Z.2edf | 2026-12-15T02:42:50Z | 2026-12-15T02:42:51Z | 36 |
| run.T-type-char.20261215T024252Z.27ad | 2026-12-15T02:42:53Z | 2026-12-15T02:42:54Z | 36 |
