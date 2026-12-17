# T-type-text · TEXT（text）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：TEXT
- **别名/同义词**：TEXT
- **存储**：{"value": "最多 65535 字节 + 长度前缀", "source": "manual"}
- **取值范围**：{"rule": "最多 65535 字节", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "映射到能容纳 M 字节的最小类型", "valid": null, "default": null}]
- **修饰符**：CHARACTER SET、COLLATE、NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`OCTET_LENGTH(b)`
- **备注**：上限 65535 字节
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/blob.html（TEXT 系列上限以字节计并受字符集影响；TEXT(M) 映射到最小类型）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| TEXT | accept | {"data_type": "text", "column_type": "text", "char_octet": 65535, "charset": "utf8mb4"} | 手册：上限字节数 |
| TEXT NOT NULL | accept | {"data_type": "text", "is_nullable": "NO"} |  |
| TEXT CHARACTER SET latin1 | accept | {"data_type": "text", "charset": "latin1"} |  |
| TEXT CHARACTER SET binary | accept | {"data_type": "blob", "column_type": "blob", "charset": null, "collation": null} | 手册：TEXT 指定 binary 字符集后等同对应的 BLOB 类型 |

### 对象上下文适用性（计划中的上下文与实测终态）

| 上下文 | 说明 | 预期 | 实测终态 | 实测结果 | 依据 |
|---|---|---|---|---|---|
| generated-virtual-target | 作为 VIRTUAL 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-stored-target | 作为 STORED 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-source | 作为生成列表达式的来源列 | accept | as_expected | success | 手册：生成列表达式可引用同表的其他列 |
| index-plain | 不带前缀长度的普通索引 | reject | as_expected | rejected | 手册：BLOB/TEXT 建索引必须指定前缀长度；JSON 只能通过生成列索引；空间索引要求列 NOT NULL |
| index-prefix | 带前缀长度 4 的索引 | accept | as_expected | success | 手册：字符串与 BLOB/TEXT 可使用前缀索引；前缀短于列长时 STATISTICS.SUB_PART 记录该长度 |
| index-unique | 唯一索引 | reject | as_expected | rejected | 手册：唯一索引同样受前缀长度与类型限制；空间索引不能是唯一索引 |
| default-literal | DEFAULT 字面量 | reject | as_expected | rejected | 手册：BLOB、TEXT、GEOMETRY、JSON 列不能有字面量默认值；空间类型没有合法字面量 |
| default-expression | DEFAULT (表达式) | either | observed | success | 8.0.13 起支持表达式默认值；本类型是否接受按观察记录 |
| primary-key | 作为主键 | reject | as_expected | rejected | 手册：主键需要 NOT NULL 且可完整索引；BLOB/TEXT/JSON/空间类型不能作为主键 |
| auto-increment | AUTO_INCREMENT | reject | as_expected | rejected | MySQL 8.0 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，且自增列必须定义为键；浮点自 8.0.17 起弃用（浮点见另一分支） |
| foreign-key | 作为外键列 | reject | as_expected | rejected | 受限类型：父表先建成可用的索引形态，再单独验证**子表外键自身**的限制，避免把父表索引失败误当成子表外键的结论 |
| partition-key | 作为分区键 | either | observed | rejected | 手册：BLOB/TEXT/JSON/空间类型不能作为分区键；其余类型按观察记录 |
| trigger-new-old | 触发器中读取 NEW.b | accept | as_expected | success | 手册：触发器可通过 NEW/OLD 引用普通列 |
| view-column | 作为视图列 | accept | as_expected | success | 手册：视图列沿用基表列类型 |
| temporary-table | 作为临时表列 | accept | as_expected | success | 手册：临时表支持与普通表相同的列类型 |
| routine-parameter | 作为存储过程参数 | accept | as_expected | success | 手册：存储过程参数可使用任意数据类型 |
| prepare-binding | SQL 级 PREPARE/EXECUTE 绑定 | accept | as_expected | success | 手册：SQL 级预处理可用 USING 绑定用户变量 |

### 取值样本（计划中的输入与预期）

| 样本 | 字面量 | 模式 | 预期结果 | 预期回读 | 依据 |
|---|---|---|---|---|---|
| small | 'A' | strict | accept | 1 |  |
| empty | '' | strict | accept | 0 |  |
| null | NULL | strict | accept | — |  |
| one-megabyte | REPEAT('A', 1000000) | strict | reject（errno 1406） | — | 上限小于 1 MB |
| max | REPEAT('A', 65535) | strict | accept | 65535 | 手册：上限字节数 |
| over-max-strict | REPEAT('A', 65536) | strict | reject（errno 1406） | — | 严格模式超长报 1406 |
| over-max-loose | REPEAT('A', 65536) | loose | accept | 65535 | 非严格模式截断到上限并告警 1265 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-text.context | TEXT 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | TEXT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-text.declaration | TEXT 声明形式 | none | 4 | `bare`, `charset-binary`, `charset-latin1`, `not-null` | TEXT 列的声明写法 |
| fac.T-type-text.special | TEXT 特有行为 | none | 1 | `content-and-lengths` | TEXT 的类型特有行为 |
| fac.T-type-text.value | TEXT 写入值 | byte | 7 | `empty`*, `max`*, `null`*, `one-megabyte`, `over-max-loose`*, `over-max-strict`*, `small` | 写入 TEXT 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-text.charset-binary-normalization | TEXT CHARACTER SET binary 在 8.0.22 上被接受并归一化为 blob：information_schema.COLUMNS 中 DATA_TYPE 与 COLUMN_TYPE 均为 blob，CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL。 | type=TEXT CHARACTER SET binary | `run.T-type-text.20261215T024708Z.40c3` | 1 | 2 | 支持 2 | `cas.T-type-text.declaration.0004.s01`, `cas.T-type-text.declaration.0004.s02` |
| clm.T-type-text.content-and-lengths | TEXT 写入 '中' 后 OCTET_LENGTH 为 3、CHAR_LENGTH 为 1、HEX 为 E4B8AD。 | type=TEXT | `run.T-type-text.20261215T024708Z.40c3` | 1 | 2 | 支持 2 | `cas.T-type-text.special-content-and-lengths.0012.s02`, `cas.T-type-text.special-content-and-lengths.0012.s03` |
| clm.T-type-text.context-auto-increment | 声明 b TEXT NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=TEXT；context=AUTO_INCREMENT；declaration=TEXT NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-text.20261215T024708Z.40c3` | 1 | 1 | 支持 1 | `cas.T-type-text.context-auto-increment.0022.s01` |
| clm.T-type-text.context-foreign-key-rejected | TEXT 本组 DDL 中父表创建成功，子表 CREATE TABLE t (b TEXT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) 被拒绝，错误类别 blob_key_without_length。该结果限本组声明，未单独确定原因或覆盖其他索引和可空性组合。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键声明；error_class=blob_key_without_length；parent_sql=CREATE TABLE p (b TEXT NOT NULL, KEY k(b(10))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC；child_nullable=True | `run.T-type-text.20261215T024708Z.40c3` | 1 | 2 | 支持 2 | `cas.T-type-text.context-foreign-key.0023.s01`, `cas.T-type-text.context-foreign-key.0023.s02` |
| clm.T-type-text.context-generated-columns | TEXT 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-text.20261215T024708Z.40c3` | 3 | 9 | 支持 9 | `cas.T-type-text.context-generated-source.0015.s01`, `cas.T-type-text.context-generated-source.0015.s02`, `cas.T-type-text.context-generated-source.0015.s03` |
| clm.T-type-text.context-index-plain-rejected | TEXT 列不能直接作为不带前缀长度的普通索引列：CREATE TABLE t (b TEXT, KEY i(b)) 被拒绝，错误类别 blob_key_without_length。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引；error_class=blob_key_without_length | `run.T-type-text.20261215T024708Z.40c3` | 1 | 1 | 支持 1 | `cas.T-type-text.context-index-plain.0016.s01` |
| clm.T-type-text.context-index-prefix | TEXT 列可使用前缀长度 4 的索引：声明被接受，information_schema.STATISTICS.SUB_PART 记录为 4。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=前缀索引；prefix=4 | `run.T-type-text.20261215T024708Z.40c3` | 1 | 2 | 支持 2 | `cas.T-type-text.context-index-prefix.0017.s01`, `cas.T-type-text.context-index-prefix.0017.s02` |
| clm.T-type-text.context-index-unique-rejected | TEXT 列不能直接作为唯一索引列：CREATE TABLE t (b TEXT, UNIQUE KEY u(b)) 被拒绝，错误类别 blob_key_without_length。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引；error_class=blob_key_without_length | `run.T-type-text.20261215T024708Z.40c3` | 1 | 1 | 支持 1 | `cas.T-type-text.context-index-unique.0018.s01` |
| clm.T-type-text.context-prepare-binding | TEXT 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-text.20261215T024708Z.40c3` | 1 | 3 | 支持 3 | `cas.T-type-text.context-prepare-binding.0029.s02`, `cas.T-type-text.context-prepare-binding.0029.s04`, `cas.T-type-text.context-prepare-binding.0029.s05` |
| clm.T-type-text.context-primary-key-rejected | TEXT 列不能作为主键：CREATE TABLE t (b TEXT NOT NULL PRIMARY KEY) 被拒绝，错误类别 blob_key_without_length。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键；error_class=blob_key_without_length | `run.T-type-text.20261215T024708Z.40c3` | 1 | 1 | 支持 1 | `cas.T-type-text.context-primary-key.0021.s01` |
| clm.T-type-text.context-restrictions | TEXT 列不能有 DEFAULT 字面量：CREATE TABLE t (b TEXT DEFAULT …) 被拒绝，错误类别 blob_default。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量；error_class=blob_default | `run.T-type-text.20261215T024708Z.40c3` | 1 | 1 | 支持 1 | `cas.T-type-text.context-default-literal.0019.s01` |
| clm.T-type-text.context-routine-parameter | TEXT 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-text.20261215T024708Z.40c3` | 1 | 1 | 支持 1 | `cas.T-type-text.context-routine-parameter.0028.s01` |
| clm.T-type-text.context-temporary-table | TEXT 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-text.20261215T024708Z.40c3` | 1 | 3 | 支持 3 | `cas.T-type-text.context-temporary-table.0027.s01`, `cas.T-type-text.context-temporary-table.0027.s02`, `cas.T-type-text.context-temporary-table.0027.s03` |
| clm.T-type-text.context-trigger-new | TEXT 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-text.20261215T024708Z.40c3` | 1 | 3 | 支持 3 | `cas.T-type-text.context-trigger-new-old.0025.s02`, `cas.T-type-text.context-trigger-new-old.0025.s03`, `cas.T-type-text.context-trigger-new-old.0025.s04` |
| clm.T-type-text.context-view-column | TEXT 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=TEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-text.20261215T024708Z.40c3` | 1 | 2 | 支持 2 | `cas.T-type-text.context-view-column.0026.s01`, `cas.T-type-text.context-view-column.0026.s02` |
| clm.T-type-text.declaration-forms | TEXT、TEXT NOT NULL 与 TEXT CHARACTER SET latin1 的声明均被接受：bare 形式 DATA_TYPE 与 COLUMN_TYPE 均为 text，CHARACTER_OCTET_LENGTH 为 65535，CHARACTER_SET_NAME 为 utf8mb4；NOT NULL 形式 IS_NULLABLE 为 NO；latin1 形式 DATA_TYPE 为 text、CHARACTER_SET_NAME 为 latin1。 | type=TEXT | `run.T-type-text.20261215T024708Z.40c3` | 3 | 6 | 支持 6 | `cas.T-type-text.declaration.0001.s01`, `cas.T-type-text.declaration.0001.s02`, `cas.T-type-text.declaration.0002.s01` |
| clm.T-type-text.length-small-and-empty | TEXT 列在严格模式下写入 'A' 后 OCTET_LENGTH(b) 回读为 1，写入空串 '' 后 OCTET_LENGTH(b) 回读为 0。 | type=TEXT；declaration=裸类型 TEXT（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs='A' / ''；readback=OCTET_LENGTH(b)；charset=utf8mb4；connection_charset=utf8mb4（@@character_set_client / @@character_set_connection） | `run.T-type-text.20261215T024708Z.40c3` | 2 | 4 | 支持 4 | `cas.T-type-text.value-boundary.0005.s02`, `cas.T-type-text.value-boundary.0005.s03`, `cas.T-type-text.value-boundary.0006.s02` |
| clm.T-type-text.size-limit | TEXT 在 8.0.22 上可写入恰好 65535 字节（OCTET_LENGTH 回读为 65535）；65536 字节在严格模式被拒绝并报 1406（data_too_long），表保持为空；非严格模式写入 65536 字节成功并产生告警 1265，OCTET_LENGTH 回读为 65535；1,000,000 字节（远大于上限）在严格模式同样被拒绝并报 1406，表保持为空。 | type=TEXT | `run.T-type-text.20261215T024708Z.40c3` | 4 | 8 | 支持 8 | `cas.T-type-text.value-boundary.0008.s02`, `cas.T-type-text.value-boundary.0008.s03`, `cas.T-type-text.value-boundary.0009.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-text.charset-binary-normalization`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.declaration.0004` | `cas.T-type-text.declaration.0004.s01` | define | CREATE TABLE t (b TEXT CHARACTER SET binary) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.declaration.0004` | `cas.T-type-text.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "blob"}, {"t": "str", "v": "blob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "null | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "blob"}, {"t": "str", "v": "blob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |

#### `clm.T-type-text.content-and-lengths`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.special-content-and-lengths.0012` | `cas.T-type-text.special-content-and-lengths.0012.s02` | write | INSERT INTO t VALUES ('中') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.special-content-and-lengths.0012` | `cas.T-type-text.special-content-and-lengths.0012.s03` | read | SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t | {"rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-auto-increment.0022` | `cas.T-type-text.context-auto-increment.0022.s01` | define | CREATE TABLE t (b TEXT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-text.context-foreign-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-foreign-key.0023` | `cas.T-type-text.context-foreign-key.0023.s01` | define | CREATE TABLE p (b TEXT NOT NULL, KEY k(b(10))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-foreign-key.0023` | `cas.T-type-text.context-foreign-key.0023.s02` | define | CREATE TABLE t (b TEXT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-text.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-generated-source.0015` | `cas.T-type-text.context-generated-source.0015.s01` | define | CREATE TABLE t (b TEXT, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-source.0015` | `cas.T-type-text.context-generated-source.0015.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-source.0015` | `cas.T-type-text.context-generated-source.0015.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-stored-target.0014` | `cas.T-type-text.context-generated-stored-target.0014.s01` | define | CREATE TABLE t (b TEXT, g TEXT GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-stored-target.0014` | `cas.T-type-text.context-generated-stored-target.0014.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-stored-target.0014` | `cas.T-type-text.context-generated-stored-target.0014.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-virtual-target.0013` | `cas.T-type-text.context-generated-virtual-target.0013.s01` | define | CREATE TABLE t (b TEXT, g TEXT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-virtual-target.0013` | `cas.T-type-text.context-generated-virtual-target.0013.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-generated-virtual-target.0013` | `cas.T-type-text.context-generated-virtual-target.0013.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.context-index-plain-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-index-plain.0016` | `cas.T-type-text.context-index-plain.0016.s01` | define | CREATE TABLE t (b TEXT, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-text.context-index-prefix`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-index-prefix.0017` | `cas.T-type-text.context-index-prefix.0017.s01` | define | CREATE TABLE t (b TEXT, KEY i(b(4))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-index-prefix.0017` | `cas.T-type-text.context-index-prefix.0017.s02` | observe | SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.context-index-unique-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-index-unique.0018` | `cas.T-type-text.context-index-unique.0018.s01` | define | CREATE TABLE t (b TEXT, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-text.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-prepare-binding.0029` | `cas.T-type-text.context-prepare-binding.0029.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-prepare-binding.0029` | `cas.T-type-text.context-prepare-binding.0029.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-prepare-binding.0029` | `cas.T-type-text.context-prepare-binding.0029.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.context-primary-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-primary-key.0021` | `cas.T-type-text.context-primary-key.0021.s01` | define | CREATE TABLE t (b TEXT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-text.context-restrictions`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-default-literal.0019` | `cas.T-type-text.context-default-literal.0019.s01` | define | CREATE TABLE t (b TEXT DEFAULT 'A') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_default"} | {"errno": 1101, "message": "BLOB, TEXT, GEOMETRY or JSON column 'b' can't have a default value", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1101, "BLOB, TEXT, G | match | 支持 |

#### `clm.T-type-text.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-routine-parameter.0028` | `cas.T-type-text.context-routine-parameter.0028.s01` | define | CREATE PROCEDURE p(IN x TEXT) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-temporary-table.0027` | `cas.T-type-text.context-temporary-table.0027.s01` | define | CREATE TEMPORARY TABLE tt (b TEXT) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-temporary-table.0027` | `cas.T-type-text.context-temporary-table.0027.s02` | write | INSERT INTO tt VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-temporary-table.0027` | `cas.T-type-text.context-temporary-table.0027.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-trigger-new-old.0025` | `cas.T-type-text.context-trigger-new-old.0025.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-trigger-new-old.0025` | `cas.T-type-text.context-trigger-new-old.0025.s03` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-trigger-new-old.0025` | `cas.T-type-text.context-trigger-new-old.0025.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.context-view-column.0026` | `cas.T-type-text.context-view-column.0026.s01` | define | CREATE TABLE t (b TEXT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.context-view-column.0026` | `cas.T-type-text.context-view-column.0026.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.declaration.0001` | `cas.T-type-text.declaration.0001.s01` | define | CREATE TABLE t (b TEXT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.declaration.0001` | `cas.T-type-text.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 65535}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |
| `cas.T-type-text.declaration.0002` | `cas.T-type-text.declaration.0002.s01` | define | CREATE TABLE t (b TEXT NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.declaration.0002` | `cas.T-type-text.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "text"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "null | match | 支持 |
| `cas.T-type-text.declaration.0003` | `cas.T-type-text.declaration.0003.s01` | define | CREATE TABLE t (b TEXT CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.declaration.0003` | `cas.T-type-text.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "text"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "str", "v": "latin | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |

#### `clm.T-type-text.length-small-and-empty`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.value-boundary.0005` | `cas.T-type-text.value-boundary.0005.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.value-boundary.0005` | `cas.T-type-text.value-boundary.0005.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.value-boundary.0006` | `cas.T-type-text.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.value-boundary.0006` | `cas.T-type-text.value-boundary.0006.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-text.size-limit`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-text.value-boundary.0008` | `cas.T-type-text.value-boundary.0008.s02` | write | INSERT INTO t VALUES (REPEAT('A', 1000000)) | {"errno": 1406} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-text.value-boundary.0008` | `cas.T-type-text.value-boundary.0008.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.value-boundary.0009` | `cas.T-type-text.value-boundary.0009.s02` | write | INSERT INTO t VALUES (REPEAT('A', 65535)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.value-boundary.0009` | `cas.T-type-text.value-boundary.0009.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 65535}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 65535}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.value-boundary.0010` | `cas.T-type-text.value-boundary.0010.s02` | write | INSERT INTO t VALUES (REPEAT('A', 65536)) | {"error_class": "data_too_long"} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-text.value-boundary.0010` | `cas.T-type-text.value-boundary.0010.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-text.value-boundary.0011` | `cas.T-type-text.value-boundary.0011.s02` | write | INSERT INTO t VALUES (REPEAT('A', 65536)) | {"warning_subset": [1265]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1265, "Data truncated for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-text.value-boundary.0011` | `cas.T-type-text.value-boundary.0011.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 65535}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 65535}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-text.context-observed | TEXT 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、KEY 分区键。 | type=TEXT；contexts=default-expression / partition-key | `run.T-type-text.20261215T024708Z.40c3` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-text.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-text.context-default-expression.0020 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-text.context-partition-key.0024 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-text.value-boundary.0007 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-text
python3 -m lab.mysql8022.run --package T-type-text
python3 -m tools.compare_runs --package T-type-text
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-text.20261213T142821Z.d2e3 | 2026-12-13T14:28:22Z | 2026-12-13T14:28:23Z | 29 |
| run.T-type-text.20261213T143042Z.6f7a | 2026-12-13T14:30:43Z | 2026-12-13T14:30:44Z | 29 |
| run.T-type-text.20261213T151113Z.e9c7 | 2026-12-13T15:11:15Z | 2026-12-13T15:11:16Z | 29 |
| run.T-type-text.20261213T154421Z.e608 | 2026-12-13T15:44:23Z | 2026-12-13T15:44:24Z | 29 |
| run.T-type-text.20261213T154425Z.6086 | 2026-12-13T15:44:26Z | 2026-12-13T15:44:27Z | 29 |
| run.T-type-text.20261214T053703Z.df03 | 2026-12-14T05:37:05Z | 2026-12-14T05:37:06Z | 29 |
| run.T-type-text.20261214T053707Z.7f41 | 2026-12-14T05:37:08Z | 2026-12-14T05:37:09Z | 29 |
| run.T-type-text.20261214T153242Z.aaae | 2026-12-14T15:32:43Z | 2026-12-14T15:32:44Z | 29 |
| run.T-type-text.20261214T153245Z.87df | 2026-12-14T15:32:47Z | 2026-12-14T15:32:47Z | 29 |
| run.T-type-text.20261215T024705Z.feea | 2026-12-15T02:47:07Z | 2026-12-15T02:47:07Z | 29 |
| run.T-type-text.20261215T024708Z.40c3 | 2026-12-15T02:47:10Z | 2026-12-15T02:47:11Z | 29 |
