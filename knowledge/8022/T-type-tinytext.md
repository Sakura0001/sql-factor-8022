# T-type-tinytext · TINYTEXT（text）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：TINYTEXT
- **别名/同义词**：TINYTEXT
- **存储**：{"value": "最多 255 字节 + 长度前缀", "source": "manual"}
- **取值范围**：{"rule": "最多 255 字节", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "映射到能容纳 M 字节的最小类型", "valid": null, "default": null}]
- **修饰符**：CHARACTER SET、COLLATE、NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`OCTET_LENGTH(b)`
- **备注**：上限 255 字节
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/blob.html（TEXT 系列上限以字节计并受字符集影响；TEXT(M) 映射到最小类型）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| TINYTEXT | accept | {"data_type": "tinytext", "column_type": "tinytext", "char_octet": 255, "charset": "utf8mb4"} | 手册：上限字节数 |
| TINYTEXT NOT NULL | accept | {"data_type": "tinytext", "is_nullable": "NO"} |  |
| TINYTEXT CHARACTER SET latin1 | accept | {"data_type": "tinytext", "charset": "latin1"} |  |
| TINYTEXT CHARACTER SET binary | accept | {"data_type": "tinyblob", "column_type": "tinyblob", "charset": null, "collation": null} | 手册：TEXT 指定 binary 字符集后等同对应的 BLOB 类型 |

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
| max | REPEAT('A', 255) | strict | accept | 255 | 手册：上限字节数 |
| over-max-strict | REPEAT('A', 256) | strict | reject（errno 1406） | — | 严格模式超长报 1406 |
| over-max-loose | REPEAT('A', 256) | loose | accept | 255 | 非严格模式截断到上限并告警 1265 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-tinytext.context | TINYTEXT 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | TINYTEXT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-tinytext.declaration | TINYTEXT 声明形式 | none | 4 | `bare`, `charset-binary`, `charset-latin1`, `not-null` | TINYTEXT 列的声明写法 |
| fac.T-type-tinytext.special | TINYTEXT 特有行为 | none | 1 | `content-and-lengths` | TINYTEXT 的类型特有行为 |
| fac.T-type-tinytext.value | TINYTEXT 写入值 | byte | 7 | `empty`*, `max`*, `null`*, `one-megabyte`, `over-max-loose`*, `over-max-strict`*, `small` | 写入 TINYTEXT 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-tinytext.charset-binary-normalization | TINYTEXT CHARACTER SET binary 在 8.0.22 上被接受并归一化为 tinyblob：information_schema.COLUMNS 中 DATA_TYPE 与 COLUMN_TYPE 均为 tinyblob，CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL。 | type=TINYTEXT CHARACTER SET binary | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 2 | 支持 2 | `cas.T-type-tinytext.declaration.0004.s01`, `cas.T-type-tinytext.declaration.0004.s02` |
| clm.T-type-tinytext.content-and-lengths | TINYTEXT 写入 '中' 后 OCTET_LENGTH 为 3、CHAR_LENGTH 为 1、HEX 为 E4B8AD。 | type=TINYTEXT | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 2 | 支持 2 | `cas.T-type-tinytext.special-content-and-lengths.0012.s02`, `cas.T-type-tinytext.special-content-and-lengths.0012.s03` |
| clm.T-type-tinytext.context-auto-increment | 声明 b TINYTEXT NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=TINYTEXT；context=AUTO_INCREMENT；declaration=TINYTEXT NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 1 | 支持 1 | `cas.T-type-tinytext.context-auto-increment.0022.s01` |
| clm.T-type-tinytext.context-foreign-key-rejected | TINYTEXT 本组 DDL 中父表创建成功，子表 CREATE TABLE t (b TINYTEXT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) 被拒绝，错误类别 blob_key_without_length。该结果限本组声明，未单独确定原因或覆盖其他索引和可空性组合。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键声明；error_class=blob_key_without_length；parent_sql=CREATE TABLE p (b TINYTEXT NOT NULL, KEY k(b(10))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC；child_nullable=True | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 2 | 支持 2 | `cas.T-type-tinytext.context-foreign-key.0023.s01`, `cas.T-type-tinytext.context-foreign-key.0023.s02` |
| clm.T-type-tinytext.context-generated-columns | TINYTEXT 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-tinytext.20261215T024800Z.6054` | 3 | 9 | 支持 9 | `cas.T-type-tinytext.context-generated-source.0015.s01`, `cas.T-type-tinytext.context-generated-source.0015.s02`, `cas.T-type-tinytext.context-generated-source.0015.s03` |
| clm.T-type-tinytext.context-index-plain-rejected | TINYTEXT 列不能直接作为不带前缀长度的普通索引列：CREATE TABLE t (b TINYTEXT, KEY i(b)) 被拒绝，错误类别 blob_key_without_length。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引；error_class=blob_key_without_length | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 1 | 支持 1 | `cas.T-type-tinytext.context-index-plain.0016.s01` |
| clm.T-type-tinytext.context-index-prefix | TINYTEXT 列可使用前缀长度 4 的索引：声明被接受，information_schema.STATISTICS.SUB_PART 记录为 4。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=前缀索引；prefix=4 | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 2 | 支持 2 | `cas.T-type-tinytext.context-index-prefix.0017.s01`, `cas.T-type-tinytext.context-index-prefix.0017.s02` |
| clm.T-type-tinytext.context-index-unique-rejected | TINYTEXT 列不能直接作为唯一索引列：CREATE TABLE t (b TINYTEXT, UNIQUE KEY u(b)) 被拒绝，错误类别 blob_key_without_length。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引；error_class=blob_key_without_length | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 1 | 支持 1 | `cas.T-type-tinytext.context-index-unique.0018.s01` |
| clm.T-type-tinytext.context-prepare-binding | TINYTEXT 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 3 | 支持 3 | `cas.T-type-tinytext.context-prepare-binding.0029.s02`, `cas.T-type-tinytext.context-prepare-binding.0029.s04`, `cas.T-type-tinytext.context-prepare-binding.0029.s05` |
| clm.T-type-tinytext.context-primary-key-rejected | TINYTEXT 列不能作为主键：CREATE TABLE t (b TINYTEXT NOT NULL PRIMARY KEY) 被拒绝，错误类别 blob_key_without_length。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键；error_class=blob_key_without_length | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 1 | 支持 1 | `cas.T-type-tinytext.context-primary-key.0021.s01` |
| clm.T-type-tinytext.context-restrictions | TINYTEXT 列不能有 DEFAULT 字面量：CREATE TABLE t (b TINYTEXT DEFAULT …) 被拒绝，错误类别 blob_default。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量；error_class=blob_default | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 1 | 支持 1 | `cas.T-type-tinytext.context-default-literal.0019.s01` |
| clm.T-type-tinytext.context-routine-parameter | TINYTEXT 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 1 | 支持 1 | `cas.T-type-tinytext.context-routine-parameter.0028.s01` |
| clm.T-type-tinytext.context-temporary-table | TINYTEXT 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 3 | 支持 3 | `cas.T-type-tinytext.context-temporary-table.0027.s01`, `cas.T-type-tinytext.context-temporary-table.0027.s02`, `cas.T-type-tinytext.context-temporary-table.0027.s03` |
| clm.T-type-tinytext.context-trigger-new | TINYTEXT 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 3 | 支持 3 | `cas.T-type-tinytext.context-trigger-new-old.0025.s02`, `cas.T-type-tinytext.context-trigger-new-old.0025.s03`, `cas.T-type-tinytext.context-trigger-new-old.0025.s04` |
| clm.T-type-tinytext.context-view-column | TINYTEXT 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=TINYTEXT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-tinytext.20261215T024800Z.6054` | 1 | 2 | 支持 2 | `cas.T-type-tinytext.context-view-column.0026.s01`, `cas.T-type-tinytext.context-view-column.0026.s02` |
| clm.T-type-tinytext.declaration-forms | TINYTEXT、TINYTEXT NOT NULL 与 TINYTEXT CHARACTER SET latin1 的声明均被接受：bare 形式 DATA_TYPE 与 COLUMN_TYPE 均为 tinytext，CHARACTER_OCTET_LENGTH 为 255，CHARACTER_SET_NAME 为 utf8mb4；NOT NULL 形式 IS_NULLABLE 为 NO；latin1 形式 DATA_TYPE 为 tinytext、CHARACTER_SET_NAME 为 latin1。 | type=TINYTEXT | `run.T-type-tinytext.20261215T024800Z.6054` | 3 | 6 | 支持 6 | `cas.T-type-tinytext.declaration.0001.s01`, `cas.T-type-tinytext.declaration.0001.s02`, `cas.T-type-tinytext.declaration.0002.s01` |
| clm.T-type-tinytext.length-small-and-empty | TINYTEXT 列在严格模式下写入 'A' 后 OCTET_LENGTH(b) 回读为 1，写入空串 '' 后 OCTET_LENGTH(b) 回读为 0。 | type=TINYTEXT；declaration=裸类型 TINYTEXT（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs='A' / ''；readback=OCTET_LENGTH(b)；charset=utf8mb4；connection_charset=utf8mb4（@@character_set_client / @@character_set_connection） | `run.T-type-tinytext.20261215T024800Z.6054` | 2 | 4 | 支持 4 | `cas.T-type-tinytext.value-boundary.0005.s02`, `cas.T-type-tinytext.value-boundary.0005.s03`, `cas.T-type-tinytext.value-boundary.0006.s02` |
| clm.T-type-tinytext.size-limit | TINYTEXT 在 8.0.22 上可写入恰好 255 字节（OCTET_LENGTH 回读为 255）；256 字节在严格模式被拒绝并报 1406（data_too_long），表保持为空；非严格模式写入 256 字节成功并产生告警 1265，OCTET_LENGTH 回读为 255；1,000,000 字节（远大于上限）在严格模式同样被拒绝并报 1406，表保持为空。 | type=TINYTEXT | `run.T-type-tinytext.20261215T024800Z.6054` | 4 | 8 | 支持 8 | `cas.T-type-tinytext.value-boundary.0008.s02`, `cas.T-type-tinytext.value-boundary.0008.s03`, `cas.T-type-tinytext.value-boundary.0009.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-tinytext.charset-binary-normalization`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.declaration.0004` | `cas.T-type-tinytext.declaration.0004.s01` | define | CREATE TABLE t (b TINYTEXT CHARACTER SET binary) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.declaration.0004` | `cas.T-type-tinytext.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyblob"}, {"t": "str", "v": "tinyblob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyblob"}, {"t": "str", "v": "tinyblob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t":  | match | 支持 |

#### `clm.T-type-tinytext.content-and-lengths`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.special-content-and-lengths.0012` | `cas.T-type-tinytext.special-content-and-lengths.0012.s02` | write | INSERT INTO t VALUES ('中') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.special-content-and-lengths.0012` | `cas.T-type-tinytext.special-content-and-lengths.0012.s03` | read | SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t | {"rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-auto-increment.0022` | `cas.T-type-tinytext.context-auto-increment.0022.s01` | define | CREATE TABLE t (b TINYTEXT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-tinytext.context-foreign-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-foreign-key.0023` | `cas.T-type-tinytext.context-foreign-key.0023.s01` | define | CREATE TABLE p (b TINYTEXT NOT NULL, KEY k(b(10))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-foreign-key.0023` | `cas.T-type-tinytext.context-foreign-key.0023.s02` | define | CREATE TABLE t (b TINYTEXT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-tinytext.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-generated-source.0015` | `cas.T-type-tinytext.context-generated-source.0015.s01` | define | CREATE TABLE t (b TINYTEXT, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-source.0015` | `cas.T-type-tinytext.context-generated-source.0015.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-source.0015` | `cas.T-type-tinytext.context-generated-source.0015.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-stored-target.0014` | `cas.T-type-tinytext.context-generated-stored-target.0014.s01` | define | CREATE TABLE t (b TINYTEXT, g TINYTEXT GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-stored-target.0014` | `cas.T-type-tinytext.context-generated-stored-target.0014.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-stored-target.0014` | `cas.T-type-tinytext.context-generated-stored-target.0014.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-virtual-target.0013` | `cas.T-type-tinytext.context-generated-virtual-target.0013.s01` | define | CREATE TABLE t (b TINYTEXT, g TINYTEXT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-virtual-target.0013` | `cas.T-type-tinytext.context-generated-virtual-target.0013.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-generated-virtual-target.0013` | `cas.T-type-tinytext.context-generated-virtual-target.0013.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.context-index-plain-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-index-plain.0016` | `cas.T-type-tinytext.context-index-plain.0016.s01` | define | CREATE TABLE t (b TINYTEXT, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-tinytext.context-index-prefix`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-index-prefix.0017` | `cas.T-type-tinytext.context-index-prefix.0017.s01` | define | CREATE TABLE t (b TINYTEXT, KEY i(b(4))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-index-prefix.0017` | `cas.T-type-tinytext.context-index-prefix.0017.s02` | observe | SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.context-index-unique-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-index-unique.0018` | `cas.T-type-tinytext.context-index-unique.0018.s01` | define | CREATE TABLE t (b TINYTEXT, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-tinytext.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-prepare-binding.0029` | `cas.T-type-tinytext.context-prepare-binding.0029.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-prepare-binding.0029` | `cas.T-type-tinytext.context-prepare-binding.0029.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-prepare-binding.0029` | `cas.T-type-tinytext.context-prepare-binding.0029.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.context-primary-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-primary-key.0021` | `cas.T-type-tinytext.context-primary-key.0021.s01` | define | CREATE TABLE t (b TINYTEXT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_key_without_length"} | {"errno": 1170, "message": "BLOB/TEXT column 'b' used in key specification without a key length", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1170, "BLOB/TEXT co | match | 支持 |

#### `clm.T-type-tinytext.context-restrictions`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-default-literal.0019` | `cas.T-type-tinytext.context-default-literal.0019.s01` | define | CREATE TABLE t (b TINYTEXT DEFAULT 'A') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_default"} | {"errno": 1101, "message": "BLOB, TEXT, GEOMETRY or JSON column 'b' can't have a default value", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1101, "BLOB, TEXT, G | match | 支持 |

#### `clm.T-type-tinytext.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-routine-parameter.0028` | `cas.T-type-tinytext.context-routine-parameter.0028.s01` | define | CREATE PROCEDURE p(IN x TINYTEXT) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-temporary-table.0027` | `cas.T-type-tinytext.context-temporary-table.0027.s01` | define | CREATE TEMPORARY TABLE tt (b TINYTEXT) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-temporary-table.0027` | `cas.T-type-tinytext.context-temporary-table.0027.s02` | write | INSERT INTO tt VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-temporary-table.0027` | `cas.T-type-tinytext.context-temporary-table.0027.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-trigger-new-old.0025` | `cas.T-type-tinytext.context-trigger-new-old.0025.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-trigger-new-old.0025` | `cas.T-type-tinytext.context-trigger-new-old.0025.s03` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-trigger-new-old.0025` | `cas.T-type-tinytext.context-trigger-new-old.0025.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.context-view-column.0026` | `cas.T-type-tinytext.context-view-column.0026.s01` | define | CREATE TABLE t (b TINYTEXT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.context-view-column.0026` | `cas.T-type-tinytext.context-view-column.0026.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.declaration.0001` | `cas.T-type-tinytext.declaration.0001.s01` | define | CREATE TABLE t (b TINYTEXT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.declaration.0001` | `cas.T-type-tinytext.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 255}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t":  | match | 支持 |
| `cas.T-type-tinytext.declaration.0002` | `cas.T-type-tinytext.declaration.0002.s01` | define | CREATE TABLE t (b TINYTEXT NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.declaration.0002` | `cas.T-type-tinytext.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinytext"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "an | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t": " | match | 支持 |
| `cas.T-type-tinytext.declaration.0003` | `cas.T-type-tinytext.declaration.0003.s01` | define | CREATE TABLE t (b TINYTEXT CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.declaration.0003` | `cas.T-type-tinytext.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinytext"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "str", "v": "l | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t":  | match | 支持 |

#### `clm.T-type-tinytext.length-small-and-empty`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.value-boundary.0005` | `cas.T-type-tinytext.value-boundary.0005.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0005` | `cas.T-type-tinytext.value-boundary.0005.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0006` | `cas.T-type-tinytext.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0006` | `cas.T-type-tinytext.value-boundary.0006.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinytext.size-limit`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinytext.value-boundary.0008` | `cas.T-type-tinytext.value-boundary.0008.s02` | write | INSERT INTO t VALUES (REPEAT('A', 1000000)) | {"errno": 1406} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0008` | `cas.T-type-tinytext.value-boundary.0008.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0009` | `cas.T-type-tinytext.value-boundary.0009.s02` | write | INSERT INTO t VALUES (REPEAT('A', 255)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0009` | `cas.T-type-tinytext.value-boundary.0009.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 255}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 255}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0010` | `cas.T-type-tinytext.value-boundary.0010.s02` | write | INSERT INTO t VALUES (REPEAT('A', 256)) | {"error_class": "data_too_long"} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0010` | `cas.T-type-tinytext.value-boundary.0010.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0011` | `cas.T-type-tinytext.value-boundary.0011.s02` | write | INSERT INTO t VALUES (REPEAT('A', 256)) | {"warning_subset": [1265]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1265, "Data truncated for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-tinytext.value-boundary.0011` | `cas.T-type-tinytext.value-boundary.0011.s03` | read | SELECT OCTET_LENGTH(b) FROM t | {"rows": [[{"t": "int", "v": 255}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 255}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-tinytext.context-observed | TINYTEXT 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、KEY 分区键。 | type=TINYTEXT；contexts=default-expression / partition-key | `run.T-type-tinytext.20261215T024800Z.6054` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-tinytext.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-tinytext.context-default-expression.0020 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-tinytext.context-partition-key.0024 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-tinytext.value-boundary.0007 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-tinytext
python3 -m lab.mysql8022.run --package T-type-tinytext
python3 -m tools.compare_runs --package T-type-tinytext
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-tinytext.20261213T142838Z.7495 | 2026-12-13T14:28:39Z | 2026-12-13T14:28:40Z | 29 |
| run.T-type-tinytext.20261213T143059Z.7eb3 | 2026-12-13T14:31:00Z | 2026-12-13T14:31:01Z | 29 |
| run.T-type-tinytext.20261213T151130Z.1135 | 2026-12-13T15:11:32Z | 2026-12-13T15:11:33Z | 29 |
| run.T-type-tinytext.20261213T154513Z.e641 | 2026-12-13T15:45:14Z | 2026-12-13T15:45:15Z | 29 |
| run.T-type-tinytext.20261213T154516Z.c6b1 | 2026-12-13T15:45:18Z | 2026-12-13T15:45:19Z | 29 |
| run.T-type-tinytext.20261214T055302Z.6e05 | 2026-12-14T05:53:04Z | 2026-12-14T05:53:04Z | 29 |
| run.T-type-tinytext.20261214T055306Z.6561 | 2026-12-14T05:53:07Z | 2026-12-14T05:53:08Z | 29 |
| run.T-type-tinytext.20261214T153333Z.9d5f | 2026-12-14T15:33:35Z | 2026-12-14T15:33:35Z | 29 |
| run.T-type-tinytext.20261214T153337Z.2cb8 | 2026-12-14T15:33:38Z | 2026-12-14T15:33:39Z | 29 |
| run.T-type-tinytext.20261215T024757Z.9bbb | 2026-12-15T02:47:58Z | 2026-12-15T02:47:59Z | 29 |
| run.T-type-tinytext.20261215T024800Z.6054 | 2026-12-15T02:48:02Z | 2026-12-15T02:48:03Z | 29 |
