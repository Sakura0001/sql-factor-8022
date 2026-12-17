# T-type-longtext · LONGTEXT（text）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：LONGTEXT
- **别名/同义词**：LONGTEXT
- **存储**：{"value": "最多 4294967295 字节 + 长度前缀", "source": "manual"}
- **取值范围**：{"rule": "最多 4294967295 字节", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "映射到能容纳 M 字节的最小类型", "valid": null, "default": null}]
- **修饰符**：CHARACTER SET、COLLATE、NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`OCTET_LENGTH(b)`
- **备注**：上限 4294967295 字节
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/blob.html（TEXT 系列上限以字节计并受字符集影响；TEXT(M) 映射到最小类型）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| LONGTEXT | accept | {"data_type": "longtext", "column_type": "longtext", "char_octet": 4294967295, "charset": "utf8mb4"} | 手册：上限字节数 |
| LONGTEXT NOT NULL | accept | {"data_type": "longtext", "is_nullable": "NO"} |  |
| LONGTEXT CHARACTER SET latin1 | accept | {"data_type": "longtext", "charset": "latin1"} |  |
| LONGTEXT CHARACTER SET binary | accept | {"data_type": "longblob", "column_type": "longblob", "charset": null, "collation": null} | 手册：TEXT 指定 binary 字符集后等同对应的 BLOB 类型 |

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
| one-megabyte | REPEAT('A', 1000000) | strict | accept | 1000000 | 1 MB 写入用于确认大对象路径 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-longtext.context | LONGTEXT 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | LONGTEXT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-longtext.declaration | LONGTEXT 声明形式 | none | 4 | `bare`, `charset-binary`, `charset-latin1`, `not-null` | LONGTEXT 列的声明写法 |
| fac.T-type-longtext.special | LONGTEXT 特有行为 | none | 1 | `content-and-lengths` | LONGTEXT 的类型特有行为 |
| fac.T-type-longtext.value | LONGTEXT 写入值 | byte | 4 | `empty`*, `null`*, `one-megabyte`, `small` | 写入 LONGTEXT 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-longtext.charset-binary-normalization | LONGTEXT CHARACTER SET binary 在 8.0.22 上被接受并归一化为 longblob：information_schema.COLUMNS 中 DATA_TYPE 与 COLUMN_TYPE 均为 longblob，CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL。 | type=LONGTEXT CHARACTER SET binary | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 2 | 支持 2 | `cas.T-type-longtext.declaration.0004.s01`, `cas.T-type-longtext.declaration.0004.s02` |
| clm.T-type-longtext.content-and-lengths | LONGTEXT 写入 '中' 后 OCTET_LENGTH 为 3、CHAR_LENGTH 为 1、HEX 为 E4B8AD。 | type=LONGTEXT | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 2 | 支持 2 | `cas.T-type-longtext.special-content-and-lengths.0009.s02`, `cas.T-type-longtext.special-content-and-lengths.0009.s03` |
| clm.T-type-longtext.context-auto-increment | 声明 b LONGTEXT NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=LONGTEXT；context=AUTO_INCREMENT；declaration=LONGTEXT NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 1 | 支持 1 | `cas.T-type-longtext.context-auto-increment.0019.s01` |
| clm.T-type-longtext.context-foreign-key-rejected | LONGTEXT 本组 DDL 中父表创建成功，子表 CREATE TABLE t (b LONGTEXT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) 被拒绝，错误类别 blob_key_without_length。该结果限本组声明，未单独确定原因或覆盖其他索引和可空性组合。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键声明；error_class=blob_key_without_length；parent_sql=CREATE TABLE p (b LONGTEXT NOT NULL, KEY k(b(10))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC；child_nullable=True | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 2 | 支持 2 | `cas.T-type-longtext.context-foreign-key.0020.s01`, `cas.T-type-longtext.context-foreign-key.0020.s02` |
| clm.T-type-longtext.context-generated-columns | LONGTEXT 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-longtext.20261215T024505Z.763c` | 3 | 9 | 支持 9 | `cas.T-type-longtext.context-generated-source.0012.s01`, `cas.T-type-longtext.context-generated-source.0012.s02`, `cas.T-type-longtext.context-generated-source.0012.s03` |
| clm.T-type-longtext.context-index-plain-rejected | LONGTEXT 列不能直接作为不带前缀长度的普通索引列：CREATE TABLE t (b LONGTEXT, KEY i(b)) 被拒绝，错误类别 blob_key_without_length。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引；error_class=blob_key_without_length | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 1 | 支持 1 | `cas.T-type-longtext.context-index-plain.0013.s01` |
| clm.T-type-longtext.context-index-prefix | LONGTEXT 列可使用前缀长度 4 的索引：声明被接受，information_schema.STATISTICS.SUB_PART 记录为 4。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=前缀索引；prefix=4 | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 2 | 支持 2 | `cas.T-type-longtext.context-index-prefix.0014.s01`, `cas.T-type-longtext.context-index-prefix.0014.s02` |
| clm.T-type-longtext.context-index-unique-rejected | LONGTEXT 列不能直接作为唯一索引列：CREATE TABLE t (b LONGTEXT, UNIQUE KEY u(b)) 被拒绝，错误类别 blob_key_without_length。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引；error_class=blob_key_without_length | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 1 | 支持 1 | `cas.T-type-longtext.context-index-unique.0015.s01` |
| clm.T-type-longtext.context-prepare-binding | LONGTEXT 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 3 | 支持 3 | `cas.T-type-longtext.context-prepare-binding.0026.s02`, `cas.T-type-longtext.context-prepare-binding.0026.s04`, `cas.T-type-longtext.context-prepare-binding.0026.s05` |
| clm.T-type-longtext.context-primary-key-rejected | LONGTEXT 列不能作为主键：CREATE TABLE t (b LONGTEXT NOT NULL PRIMARY KEY) 被拒绝，错误类别 blob_key_without_length。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键；error_class=blob_key_without_length | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 1 | 支持 1 | `cas.T-type-longtext.context-primary-key.0018.s01` |
| clm.T-type-longtext.context-restrictions | LONGTEXT 列不能有 DEFAULT 字面量：CREATE TABLE t (b LONGTEXT DEFAULT …) 被拒绝，错误类别 blob_default。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量；error_class=blob_default | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 1 | 支持 1 | `cas.T-type-longtext.context-default-literal.0016.s01` |
| clm.T-type-longtext.context-routine-parameter | LONGTEXT 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 1 | 支持 1 | `cas.T-type-longtext.context-routine-parameter.0025.s01` |
| clm.T-type-longtext.context-temporary-table | LONGTEXT 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 3 | 支持 3 | `cas.T-type-longtext.context-temporary-table.0024.s01`, `cas.T-type-longtext.context-temporary-table.0024.s02`, `cas.T-type-longtext.context-temporary-table.0024.s03` |
| clm.T-type-longtext.context-trigger-new | LONGTEXT 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 3 | 支持 3 | `cas.T-type-longtext.context-trigger-new-old.0022.s02`, `cas.T-type-longtext.context-trigger-new-old.0022.s03`, `cas.T-type-longtext.context-trigger-new-old.0022.s04` |
| clm.T-type-longtext.context-view-column | LONGTEXT 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=LONGTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 2 | 支持 2 | `cas.T-type-longtext.context-view-column.0023.s01`, `cas.T-type-longtext.context-view-column.0023.s02` |
| clm.T-type-longtext.declaration-forms | LONGTEXT、LONGTEXT NOT NULL 与 LONGTEXT CHARACTER SET latin1 的声明均被接受：bare 形式 DATA_TYPE 与 COLUMN_TYPE 均为 longtext，CHARACTER_OCTET_LENGTH 为 4294967295，CHARACTER_SET_NAME 为 utf8mb4；NOT NULL 形式 IS_NULLABLE 为 NO；latin1 形式 DATA_TYPE 为 longtext、CHARACTER_SET_NAME 为 latin1。 | type=LONGTEXT | `run.T-type-longtext.20261215T024505Z.763c` | 3 | 6 | 支持 6 | `cas.T-type-longtext.declaration.0001.s01`, `cas.T-type-longtext.declaration.0001.s02`, `cas.T-type-longtext.declaration.0002.s01` |
| clm.T-type-longtext.length-small-and-empty | LONGTEXT 列在严格模式下写入 'A' 后 OCTET_LENGTH(b) 回读为 1，写入空串 '' 后 OCTET_LENGTH(b) 回读为 0。 | type=LONGTEXT；declaration=裸类型 LONGTEXT（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs='A' / ''；readback=OCTET_LENGTH(b)；charset=utf8mb4；connection_charset=utf8mb4（@@character_set_client / @@character_set_connection） | `run.T-type-longtext.20261215T024505Z.763c` | 2 | 4 | 支持 4 | `cas.T-type-longtext.value-boundary.0005.s02`, `cas.T-type-longtext.value-boundary.0005.s03`, `cas.T-type-longtext.value-boundary.0006.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-longtext.charset-binary-normalization`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.declaration.0004` | `cas.T-type-longtext.declaration.0004.s01` | define | CREATE TABLE t (b LONGTEXT CHARACTER SET binary) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.declaration.0004` | `cas.T-type-longtext.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "longblob"}, {"t": "str", "v": "longblob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "longblob"}, {"t": "str", "v": "longblob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 4294967295}, {"t": "int", "v": 42949 | match | 支持 |

#### `clm.T-type-longtext.content-and-lengths`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.special-content-and-lengths.0009` | `cas.T-type-longtext.special-content-and-lengths.0009.s02` | write | INSERT INTO t VALUES ('中') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.special-content-and-lengths.0009` | `cas.T-type-longtext.special-content-and-lengths.0009.s03` | read | SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t | {"rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-auto-increment.0019` | `cas.T-type-longtext.context-auto-increment.0019.s01` | define | CREATE TABLE t (b LONGTEXT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-longtext.context-foreign-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-foreign-key.0020` | `cas.T-type-longtext.context-foreign-key.0020.s01` | define | CREATE TABLE p (b LONGTEXT NOT NULL, KEY k(b(10))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-foreign-key.0020` | `cas.T-type-longtext.context-foreign-key.0020.s02` | define | CREATE TABLE t (b LONGTEXT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-longtext.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-generated-source.0012` | `cas.T-type-longtext.context-generated-source.0012.s01` | define | CREATE TABLE t (b LONGTEXT, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-source.0012` | `cas.T-type-longtext.context-generated-source.0012.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-source.0012` | `cas.T-type-longtext.context-generated-source.0012.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-stored-target.0011` | `cas.T-type-longtext.context-generated-stored-target.0011.s01` | define | CREATE TABLE t (b LONGTEXT, g LONGTEXT GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-stored-target.0011` | `cas.T-type-longtext.context-generated-stored-target.0011.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-stored-target.0011` | `cas.T-type-longtext.context-generated-stored-target.0011.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-virtual-target.0010` | `cas.T-type-longtext.context-generated-virtual-target.0010.s01` | define | CREATE TABLE t (b LONGTEXT, g LONGTEXT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-virtual-target.0010` | `cas.T-type-longtext.context-generated-virtual-target.0010.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-generated-virtual-target.0010` | `cas.T-type-longtext.context-generated-virtual-target.0010.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.context-index-plain-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-index-plain.0013` | `cas.T-type-longtext.context-index-plain.0013.s01` | define | CREATE TABLE t (b LONGTEXT, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-longtext.context-index-prefix`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-index-prefix.0014` | `cas.T-type-longtext.context-index-prefix.0014.s01` | define | CREATE TABLE t (b LONGTEXT, KEY i(b(4))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-index-prefix.0014` | `cas.T-type-longtext.context-index-prefix.0014.s02` | observe | SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.context-index-unique-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-index-unique.0015` | `cas.T-type-longtext.context-index-unique.0015.s01` | define | CREATE TABLE t (b LONGTEXT, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-longtext.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-prepare-binding.0026` | `cas.T-type-longtext.context-prepare-binding.0026.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-prepare-binding.0026` | `cas.T-type-longtext.context-prepare-binding.0026.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-prepare-binding.0026` | `cas.T-type-longtext.context-prepare-binding.0026.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.context-primary-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-primary-key.0018` | `cas.T-type-longtext.context-primary-key.0018.s01` | define | CREATE TABLE t (b LONGTEXT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-longtext.context-restrictions`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-default-literal.0016` | `cas.T-type-longtext.context-default-literal.0016.s01` | define | CREATE TABLE t (b LONGTEXT DEFAULT 'A') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_default"} | {"errno": 1101, "message": "BLOB, TEXT, GEOMETRY or JSON column 'b' can't have a default value", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1101, "BLOB, TEXT, G | match | 支持 |

#### `clm.T-type-longtext.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-routine-parameter.0025` | `cas.T-type-longtext.context-routine-parameter.0025.s01` | define | CREATE PROCEDURE p(IN x LONGTEXT) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-temporary-table.0024` | `cas.T-type-longtext.context-temporary-table.0024.s01` | define | CREATE TEMPORARY TABLE tt (b LONGTEXT) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-temporary-table.0024` | `cas.T-type-longtext.context-temporary-table.0024.s02` | write | INSERT INTO tt VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-temporary-table.0024` | `cas.T-type-longtext.context-temporary-table.0024.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-trigger-new-old.0022` | `cas.T-type-longtext.context-trigger-new-old.0022.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-trigger-new-old.0022` | `cas.T-type-longtext.context-trigger-new-old.0022.s03` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-trigger-new-old.0022` | `cas.T-type-longtext.context-trigger-new-old.0022.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.context-view-column.0023` | `cas.T-type-longtext.context-view-column.0023.s01` | define | CREATE TABLE t (b LONGTEXT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.context-view-column.0023` | `cas.T-type-longtext.context-view-column.0023.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-longtext.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.declaration.0001` | `cas.T-type-longtext.declaration.0001.s01` | define | CREATE TABLE t (b LONGTEXT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.declaration.0001` | `cas.T-type-longtext.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "longtext"}, {"t": "str", "v": "longtext"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 4294967295}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "longtext"}, {"t": "str", "v": "longtext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 4294967295}, {"t": "int", "v": 42949 | match | 支持 |
| `cas.T-type-longtext.declaration.0002` | `cas.T-type-longtext.declaration.0002.s01` | define | CREATE TABLE t (b LONGTEXT NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.declaration.0002` | `cas.T-type-longtext.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "longtext"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "an | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "longtext"}, {"t": "str", "v": "longtext"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 4294967295}, {"t": "int", "v": 429496 | match | 支持 |
| `cas.T-type-longtext.declaration.0003` | `cas.T-type-longtext.declaration.0003.s01` | define | CREATE TABLE t (b LONGTEXT CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.declaration.0003` | `cas.T-type-longtext.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "longtext"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "str", "v": "l | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "longtext"}, {"t": "str", "v": "longtext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 4294967295}, {"t": "int", "v": 42949 | match | 支持 |

#### `clm.T-type-longtext.length-small-and-empty`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-longtext.value-boundary.0005` | `cas.T-type-longtext.value-boundary.0005.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.value-boundary.0005` | `cas.T-type-longtext.value-boundary.0005.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.value-boundary.0006` | `cas.T-type-longtext.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-longtext.value-boundary.0006` | `cas.T-type-longtext.value-boundary.0006.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-longtext.context-observed | LONGTEXT 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、KEY 分区键。 | type=LONGTEXT；contexts=default-expression / partition-key | `run.T-type-longtext.20261215T024505Z.763c` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |
| clm.T-type-longtext.size-limit-not-executed | LONGTEXT 的上限（4294967295 字节）未在本库执行：1 MB 写入已验证，上限边界属于未覆盖。 | type=LONGTEXT | `run.T-type-longtext.20261215T024505Z.763c` | 1 | 2 | 支持 2 | `cas.T-type-longtext.value-boundary.0008.s02`, `cas.T-type-longtext.value-boundary.0008.s03` |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-longtext.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

#### `clm.T-type-longtext.size-limit-not-executed`

| 实际用途 | 声明用途 | 归档桶 | 用例 | 步骤 | 阶段 | SQL | 实际返回 | 判定 | 独立判据 | 是否已执行 |
|---|---|---|---|---|---|---|---|---|---|---|
| 支持 | 支持 | evidence | `cas.T-type-longtext.value-boundary.0008` | `cas.T-type-longtext.value-boundary.0008.s02` | write | INSERT INTO t VALUES (REPEAT('A', 1000000)) | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |
| 支持 | 支持 | evidence | `cas.T-type-longtext.value-boundary.0008` | `cas.T-type-longtext.value-boundary.0008.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1000000}]], "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-longtext.context-default-expression.0017 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-longtext.context-partition-key.0021 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-longtext.value-boundary.0007 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-longtext
python3 -m lab.mysql8022.run --package T-type-longtext
python3 -m tools.compare_runs --package T-type-longtext
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-longtext.20261213T142740Z.def6 | 2026-12-13T14:27:41Z | 2026-12-13T14:27:42Z | 26 |
| run.T-type-longtext.20261213T143001Z.52ec | 2026-12-13T14:30:02Z | 2026-12-13T14:30:03Z | 26 |
| run.T-type-longtext.20261213T151032Z.5081 | 2026-12-13T15:10:34Z | 2026-12-13T15:10:35Z | 26 |
| run.T-type-longtext.20261213T154219Z.bd98 | 2026-12-13T15:42:21Z | 2026-12-13T15:42:21Z | 26 |
| run.T-type-longtext.20261213T154222Z.adef | 2026-12-13T15:42:24Z | 2026-12-13T15:42:25Z | 26 |
| run.T-type-longtext.20261214T045322Z.5efe | 2026-12-14T05:06:45Z | 2026-12-14T05:06:46Z | 26 |
| run.T-type-longtext.20261214T050647Z.981b | 2026-12-14T05:06:49Z | 2026-12-14T05:06:50Z | 26 |
| run.T-type-longtext.20261214T153039Z.1edf | 2026-12-14T15:30:40Z | 2026-12-14T15:30:41Z | 26 |
| run.T-type-longtext.20261214T153042Z.cbb7 | 2026-12-14T15:30:44Z | 2026-12-14T15:30:44Z | 26 |
| run.T-type-longtext.20261215T024502Z.5fe4 | 2026-12-15T02:45:03Z | 2026-12-15T02:45:04Z | 26 |
| run.T-type-longtext.20261215T024505Z.763c | 2026-12-15T02:45:06Z | 2026-12-15T02:45:07Z | 26 |
