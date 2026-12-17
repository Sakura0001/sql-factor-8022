# T-type-json · JSON（json）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：JSON
- **别名/同义词**：JSON
- **存储**：{"value": "二进制 JSON（变长）", "source": "manual"}
- **取值范围**：{"rule": "受 max_allowed_packet 与 LONGTEXT 上限约束", "source": "manual"}
- **参数**：[]
- **修饰符**：NOT NULL、DEFAULT
- **字符集适用**：False
- **回读表达式**：`JSON_TYPE(b)`
- **备注**：以二进制 JSON 存储
- **备注**：JSON null 与 SQL NULL 不同
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/json.html（JSON 以二进制存储；非法 JSON 文本在严格模式报 3140）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| JSON | accept | {"data_type": "json", "column_type": "json"} | 手册：JSON 无参数 |
| JSON(10) | reject | — | JSON 不接受长度 |
| JSON NOT NULL | accept | {"data_type": "json", "is_nullable": "NO"} |  |

### 对象上下文适用性（计划中的上下文与实测终态）

| 上下文 | 说明 | 预期 | 实测终态 | 实测结果 | 依据 |
|---|---|---|---|---|---|
| generated-virtual-target | 作为 VIRTUAL 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-stored-target | 作为 STORED 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-source | 作为生成列表达式的来源列 | accept | as_expected | success | 手册：生成列表达式可引用同表的其他列 |
| index-plain | 不带前缀长度的普通索引 | reject | as_expected | rejected | 手册：BLOB/TEXT 建索引必须指定前缀长度；JSON 只能通过生成列索引；空间索引要求列 NOT NULL |
| index-prefix | 带前缀长度的索引 | either | observed | rejected | 前缀长度只适用于字符串与二进制列；其他类型的行为按观察记录 |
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
| object | '{"a":1}' | strict | accept | "OBJECT" |  |
| array | '[1,2]' | strict | accept | "ARRAY" |  |
| integer | '1' | strict | accept | "INTEGER" |  |
| double | '1.5' | strict | accept | "DOUBLE" |  |
| string | '"s"' | strict | accept | "STRING" |  |
| boolean | 'true' | strict | accept | "BOOLEAN" |  |
| json-null | 'null' | strict | accept | "NULL" | JSON 字面量 null 与 SQL NULL 不同 |
| sql-null | NULL | strict | accept | — |  |
| invalid-strict | '{' | strict | reject（errno 3140） | — | 严格模式非法 JSON 报 3140 |
| invalid-loose | '{' | loose | either | — | 非严格模式非法 JSON 的行为按观察记录 |
| duplicate-keys | '{"a":1,"a":2}' | strict | either | — | 重复键的保留规则按观察记录 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-json.context | JSON 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | JSON 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-json.declaration | JSON 声明形式 | none | 3 | `bare`, `not-null`, `with-length` | JSON 列的声明写法 |
| fac.T-type-json.special | JSON 特有行为 | none | 1 | `storage-and-extract` | JSON 的类型特有行为 |
| fac.T-type-json.value | JSON 写入值 | none | 11 | `array`, `boolean`, `double`, `duplicate-keys`, `integer`, `invalid-loose`*, `invalid-strict`*, `json-null`*, `object`, `sql-null`*, `string` | 写入 JSON 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-json.context-auto-increment | 声明 b JSON NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=JSON；context=AUTO_INCREMENT；declaration=JSON NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-json.20261215T024434Z.1ead` | 1 | 1 | 支持 1 | `cas.T-type-json.context-auto-increment.0025.s01` |
| clm.T-type-json.context-foreign-key-rejected | JSON 本组 DDL 中父表创建成功，子表 CREATE TABLE t (b JSON, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) 被拒绝，错误类别 json_key。该结果限本组声明，未单独确定原因或覆盖其他索引和可空性组合。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键声明；error_class=json_key；parent_sql=CREATE TABLE p (b JSON NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC；child_nullable=True | `run.T-type-json.20261215T024434Z.1ead` | 1 | 2 | 支持 2 | `cas.T-type-json.context-foreign-key.0026.s01`, `cas.T-type-json.context-foreign-key.0026.s02` |
| clm.T-type-json.context-generated-columns | JSON 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-json.20261215T024434Z.1ead` | 3 | 9 | 支持 9 | `cas.T-type-json.context-generated-source.0018.s01`, `cas.T-type-json.context-generated-source.0018.s02`, `cas.T-type-json.context-generated-source.0018.s03` |
| clm.T-type-json.context-index-plain-rejected | JSON 列不能直接作为不带前缀长度的普通索引列：CREATE TABLE t (b JSON, KEY i(b)) 被拒绝，错误类别 json_key。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引；error_class=json_key | `run.T-type-json.20261215T024434Z.1ead` | 1 | 1 | 支持 1 | `cas.T-type-json.context-index-plain.0019.s01` |
| clm.T-type-json.context-index-unique-rejected | JSON 列不能直接作为唯一索引列：CREATE TABLE t (b JSON, UNIQUE KEY u(b)) 被拒绝，错误类别 json_key。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引；error_class=json_key | `run.T-type-json.20261215T024434Z.1ead` | 1 | 1 | 支持 1 | `cas.T-type-json.context-index-unique.0021.s01` |
| clm.T-type-json.context-prepare-binding | JSON 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-json.20261215T024434Z.1ead` | 1 | 3 | 支持 3 | `cas.T-type-json.context-prepare-binding.0032.s02`, `cas.T-type-json.context-prepare-binding.0032.s04`, `cas.T-type-json.context-prepare-binding.0032.s05` |
| clm.T-type-json.context-primary-key-rejected | JSON 列不能作为主键：CREATE TABLE t (b JSON NOT NULL PRIMARY KEY) 被拒绝，错误类别 json_key。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键；error_class=json_key | `run.T-type-json.20261215T024434Z.1ead` | 1 | 1 | 支持 1 | `cas.T-type-json.context-primary-key.0024.s01` |
| clm.T-type-json.context-restrictions | JSON 列不能有 DEFAULT 字面量：CREATE TABLE t (b JSON DEFAULT …) 被拒绝，错误类别 blob_default。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量；error_class=blob_default | `run.T-type-json.20261215T024434Z.1ead` | 1 | 1 | 支持 1 | `cas.T-type-json.context-default-literal.0022.s01` |
| clm.T-type-json.context-routine-parameter | JSON 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-json.20261215T024434Z.1ead` | 1 | 1 | 支持 1 | `cas.T-type-json.context-routine-parameter.0031.s01` |
| clm.T-type-json.context-temporary-table | JSON 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-json.20261215T024434Z.1ead` | 1 | 3 | 支持 3 | `cas.T-type-json.context-temporary-table.0030.s01`, `cas.T-type-json.context-temporary-table.0030.s02`, `cas.T-type-json.context-temporary-table.0030.s03` |
| clm.T-type-json.context-trigger-new | JSON 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-json.20261215T024434Z.1ead` | 1 | 3 | 支持 3 | `cas.T-type-json.context-trigger-new-old.0028.s02`, `cas.T-type-json.context-trigger-new-old.0028.s03`, `cas.T-type-json.context-trigger-new-old.0028.s04` |
| clm.T-type-json.context-view-column | JSON 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=JSON；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-json.20261215T024434Z.1ead` | 1 | 2 | 支持 2 | `cas.T-type-json.context-view-column.0029.s01`, `cas.T-type-json.context-view-column.0029.s02` |
| clm.T-type-json.declaration-forms | JSON 在 8.0.22 上：JSON 与 JSON NOT NULL 的建表声明被接受，information_schema.COLUMNS 中 DATA_TYPE 与 COLUMN_TYPE 均为 json，NOT NULL 形式 IS_NULLABLE 为 NO；带长度参数的 JSON(10) 被拒绝并报 1064（syntax）。 | type=JSON | `run.T-type-json.20261215T024434Z.1ead` | 3 | 5 | 支持 5 | `cas.T-type-json.declaration.0001.s01`, `cas.T-type-json.declaration.0001.s02`, `cas.T-type-json.declaration.0002.s01` |
| clm.T-type-json.invalid-json | 向 JSON 列写入非法 JSON 文本 '{'，在严格模式下被拒绝并报 3140。 | type=JSON；declaration=JSON（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='{' | `run.T-type-json.20261215T024434Z.1ead` | 1 | 1 | 支持 1 | `cas.T-type-json.value-boundary.0012.s02` |
| clm.T-type-json.storage-and-extract | JSON 列写入 '{"b":2,"a":1}' 后：JSON_EXTRACT(b, '$.a') 回读为 JSON 文本 1（客户端以字符串返回）；JSON_VALID(b) 为 1；JSON_STORAGE_SIZE(b) > 0 为 1。 | type=JSON；declaration=裸类型 JSON（可空）；sql_mode=instance-default；input='{"b":2,"a":1}'；client=PyMySQL（JSON 值以字符串返回） | `run.T-type-json.20261215T024434Z.1ead` | 1 | 3 | 支持 3 | `cas.T-type-json.special-storage-and-extract.0015.s02`, `cas.T-type-json.special-storage-and-extract.0015.s03`, `cas.T-type-json.special-storage-and-extract.0015.s04` |
| clm.T-type-json.type-detection | JSON 列按内容识别类型，JSON_TYPE(b) 回读为：对象→OBJECT、数组→ARRAY、整数→INTEGER、小数→DOUBLE、字符串→STRING、布尔→BOOLEAN、JSON 字面量 null→NULL。（SQL NULL 的回读没有独立判据，见 sql-null-observed。） | type=JSON；declaration=JSON（可空）；sql_mode=strict；inputs='{"a":1}' / '[1,2]' / '1' / '1.5' / '"s"' / 'true' / 'null'；readback=JSON_TYPE(b) | `run.T-type-json.20261215T024434Z.1ead` | 7 | 14 | 支持 14 | `cas.T-type-json.value-boundary.0004.s02`, `cas.T-type-json.value-boundary.0004.s03`, `cas.T-type-json.value-boundary.0005.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-json.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-auto-increment.0025` | `cas.T-type-json.context-auto-increment.0025.s01` | define | CREATE TABLE t (b JSON NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-json.context-foreign-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-foreign-key.0026` | `cas.T-type-json.context-foreign-key.0026.s01` | define | CREATE TABLE p (b JSON NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-foreign-key.0026` | `cas.T-type-json.context-foreign-key.0026.s02` | define | CREATE TABLE t (b JSON, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "json_key"} | {"errno": 3152, "message": "JSON column 'b' supports indexing only via generated columns on a specified JSON path.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error",  | match | 支持 |

#### `clm.T-type-json.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-generated-source.0018` | `cas.T-type-json.context-generated-source.0018.s01` | define | CREATE TABLE t (b JSON, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-source.0018` | `cas.T-type-json.context-generated-source.0018.s02` | write | INSERT INTO t(b) VALUES ('{"a":1}') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-source.0018` | `cas.T-type-json.context-generated-source.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-stored-target.0017` | `cas.T-type-json.context-generated-stored-target.0017.s01` | define | CREATE TABLE t (b JSON, g JSON GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-stored-target.0017` | `cas.T-type-json.context-generated-stored-target.0017.s02` | write | INSERT INTO t(b) VALUES ('{"a":1}') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-stored-target.0017` | `cas.T-type-json.context-generated-stored-target.0017.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-virtual-target.0016` | `cas.T-type-json.context-generated-virtual-target.0016.s01` | define | CREATE TABLE t (b JSON, g JSON GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-virtual-target.0016` | `cas.T-type-json.context-generated-virtual-target.0016.s02` | write | INSERT INTO t(b) VALUES ('{"a":1}') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-generated-virtual-target.0016` | `cas.T-type-json.context-generated-virtual-target.0016.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-json.context-index-plain-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-index-plain.0019` | `cas.T-type-json.context-index-plain.0019.s01` | define | CREATE TABLE t (b JSON, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "json_key"} | {"errno": 3152, "message": "JSON column 'b' supports indexing only via generated columns on a specified JSON path.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error",  | match | 支持 |

#### `clm.T-type-json.context-index-unique-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-index-unique.0021` | `cas.T-type-json.context-index-unique.0021.s01` | define | CREATE TABLE t (b JSON, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "json_key"} | {"errno": 3152, "message": "JSON column 'b' supports indexing only via generated columns on a specified JSON path.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error",  | match | 支持 |

#### `clm.T-type-json.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-prepare-binding.0032` | `cas.T-type-json.context-prepare-binding.0032.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-prepare-binding.0032` | `cas.T-type-json.context-prepare-binding.0032.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-prepare-binding.0032` | `cas.T-type-json.context-prepare-binding.0032.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-json.context-primary-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-primary-key.0024` | `cas.T-type-json.context-primary-key.0024.s01` | define | CREATE TABLE t (b JSON NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "json_key"} | {"errno": 3152, "message": "JSON column 'b' supports indexing only via generated columns on a specified JSON path.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error",  | match | 支持 |

#### `clm.T-type-json.context-restrictions`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-default-literal.0022` | `cas.T-type-json.context-default-literal.0022.s01` | define | CREATE TABLE t (b JSON DEFAULT '{"a":1}') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "blob_default"} | {"errno": 1101, "message": "BLOB, TEXT, GEOMETRY or JSON column 'b' can't have a default value", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1101, "BLOB, TEXT, G | match | 支持 |

#### `clm.T-type-json.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-routine-parameter.0031` | `cas.T-type-json.context-routine-parameter.0031.s01` | define | CREATE PROCEDURE p(IN x JSON) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-json.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-temporary-table.0030` | `cas.T-type-json.context-temporary-table.0030.s01` | define | CREATE TEMPORARY TABLE tt (b JSON) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-temporary-table.0030` | `cas.T-type-json.context-temporary-table.0030.s02` | write | INSERT INTO tt VALUES ('{"a":1}') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-temporary-table.0030` | `cas.T-type-json.context-temporary-table.0030.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-json.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-trigger-new-old.0028` | `cas.T-type-json.context-trigger-new-old.0028.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-trigger-new-old.0028` | `cas.T-type-json.context-trigger-new-old.0028.s03` | write | INSERT INTO t(b) VALUES ('{"a":1}') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-trigger-new-old.0028` | `cas.T-type-json.context-trigger-new-old.0028.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-json.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.context-view-column.0029` | `cas.T-type-json.context-view-column.0029.s01` | define | CREATE TABLE t (b JSON) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.context-view-column.0029` | `cas.T-type-json.context-view-column.0029.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-json.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.declaration.0001` | `cas.T-type-json.declaration.0001.s01` | define | CREATE TABLE t (b JSON) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.declaration.0001` | `cas.T-type-json.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "json"}, {"t": "str", "v": "json"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "json"}, {"t": "str", "v": "json"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {" | match | 支持 |
| `cas.T-type-json.declaration.0002` | `cas.T-type-json.declaration.0002.s01` | define | CREATE TABLE t (b JSON(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near '(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMI | match | 支持 |
| `cas.T-type-json.declaration.0003` | `cas.T-type-json.declaration.0003.s01` | define | CREATE TABLE t (b JSON NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.declaration.0003` | `cas.T-type-json.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "json"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "json"}, {"t": "str", "v": "json"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t | match | 支持 |

#### `clm.T-type-json.invalid-json`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.value-boundary.0012` | `cas.T-type-json.value-boundary.0012.s02` | write | INSERT INTO t VALUES ('{') | {"error_class": "invalid_json"} | {"errno": 3140, "message": "Invalid JSON text: \"Missing a name for object member.\" at position 1 in value for column 't.b'.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics":  | match | 支持 |

#### `clm.T-type-json.storage-and-extract`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.special-storage-and-extract.0015` | `cas.T-type-json.special-storage-and-extract.0015.s02` | write | INSERT INTO t VALUES ('{"b":2,"a":1}') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.special-storage-and-extract.0015` | `cas.T-type-json.special-storage-and-extract.0015.s03` | read | SELECT JSON_EXTRACT(b, '$.a'), JSON_KEYS(b) FROM t | {"rows": [[{"t": "str", "v": "1"}, {"t": "any"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "1"}, {"t": "str", "v": "[\"a\", \"b\"]"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.special-storage-and-extract.0015` | `cas.T-type-json.special-storage-and-extract.0015.s04` | read | SELECT JSON_VALID(b), JSON_STORAGE_SIZE(b) > 0 FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-json.type-detection`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-json.value-boundary.0004` | `cas.T-type-json.value-boundary.0004.s02` | write | INSERT INTO t VALUES ('{"a":1}') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0004` | `cas.T-type-json.value-boundary.0004.s03` | read | SELECT JSON_TYPE(b) FROM t | {"rows": [[{"t": "str", "v": "OBJECT"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "OBJECT"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0005` | `cas.T-type-json.value-boundary.0005.s02` | write | INSERT INTO t VALUES ('[1,2]') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0005` | `cas.T-type-json.value-boundary.0005.s03` | read | SELECT JSON_TYPE(b) FROM t | {"rows": [[{"t": "str", "v": "ARRAY"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "ARRAY"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0006` | `cas.T-type-json.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('1') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0006` | `cas.T-type-json.value-boundary.0006.s03` | read | SELECT JSON_TYPE(b) FROM t | {"rows": [[{"t": "str", "v": "INTEGER"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "INTEGER"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0007` | `cas.T-type-json.value-boundary.0007.s02` | write | INSERT INTO t VALUES ('1.5') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0007` | `cas.T-type-json.value-boundary.0007.s03` | read | SELECT JSON_TYPE(b) FROM t | {"rows": [[{"t": "str", "v": "DOUBLE"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "DOUBLE"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0008` | `cas.T-type-json.value-boundary.0008.s02` | write | INSERT INTO t VALUES ('"s"') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0008` | `cas.T-type-json.value-boundary.0008.s03` | read | SELECT JSON_TYPE(b) FROM t | {"rows": [[{"t": "str", "v": "STRING"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "STRING"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0009` | `cas.T-type-json.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('true') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0009` | `cas.T-type-json.value-boundary.0009.s03` | read | SELECT JSON_TYPE(b) FROM t | {"rows": [[{"t": "str", "v": "BOOLEAN"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "BOOLEAN"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0010` | `cas.T-type-json.value-boundary.0010.s02` | write | INSERT INTO t VALUES ('null') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-json.value-boundary.0010` | `cas.T-type-json.value-boundary.0010.s03` | read | SELECT JSON_TYPE(b) FROM t | {"rows": [[{"t": "str", "v": "NULL"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "NULL"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-json.context-observed | JSON 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引、KEY 分区键。 | type=JSON；contexts=default-expression / index-prefix / partition-key | `run.T-type-json.20261215T024434Z.1ead` | 3 | 0 | 整例（未迁移） 3、反证 3 | — |
| clm.T-type-json.key-order-observed | JSON 对象的键顺序与重复键处理已实测记录，本库未给出独立判据。 | type=JSON | `run.T-type-json.20261215T024434Z.1ead` | 11 | 0 | 整例（未迁移） 11、反证 3 | — |
| clm.T-type-json.sql-null-observed | 向 JSON 列写入 SQL NULL 时语句成功且不报错；回读为 NULL 的步骤没有独立判据，按观察记录，不作为已验证结论。 | type=JSON；declaration=JSON（可空）；sql_mode=strict；input=NULL；readback=JSON_TYPE(b) | `run.T-type-json.20261215T024434Z.1ead` | 1 | 2 | 观察 1、支持 1、声明用途≠实际用途 1 | `cas.T-type-json.value-boundary.0011.s02`, `cas.T-type-json.value-boundary.0011.s03` |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-json.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-json.key-order-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

#### `clm.T-type-json.sql-null-observed`

| 实际用途 | 声明用途 | 归档桶 | 用例 | 步骤 | 阶段 | SQL | 实际返回 | 判定 | 独立判据 | 是否已执行 |
|---|---|---|---|---|---|---|---|---|---|---|
| 支持 | 支持 | evidence | `cas.T-type-json.value-boundary.0011` | `cas.T-type-json.value-boundary.0011.s02` | write | INSERT INTO t VALUES (NULL) | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-json.context-default-expression.0023 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-json.context-index-prefix.0020 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-json.context-partition-key.0027 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-json.value-boundary.0011 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-json.value-boundary.0013 | observed | rejected | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-json.value-boundary.0014 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-json
python3 -m lab.mysql8022.run --package T-type-json
python3 -m tools.compare_runs --package T-type-json
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-json.20261213T142729Z.afed | 2026-12-13T14:27:31Z | 2026-12-13T14:27:32Z | 32 |
| run.T-type-json.20261213T142950Z.d3d6 | 2026-12-13T14:29:52Z | 2026-12-13T14:29:53Z | 32 |
| run.T-type-json.20261213T151022Z.522d | 2026-12-13T15:10:24Z | 2026-12-13T15:10:24Z | 32 |
| run.T-type-json.20261213T151220Z.21c7 | 2026-12-13T15:12:21Z | 2026-12-13T15:12:22Z | 32 |
| run.T-type-json.20261213T154149Z.4f0c | 2026-12-13T15:41:50Z | 2026-12-13T15:41:51Z | 32 |
| run.T-type-json.20261213T154152Z.8655 | 2026-12-13T15:41:54Z | 2026-12-13T15:41:54Z | 32 |
| run.T-type-json.20261214T045252Z.fb2e | 2026-12-14T04:52:53Z | 2026-12-14T04:52:54Z | 32 |
| run.T-type-json.20261214T045255Z.325e | 2026-12-14T04:52:57Z | 2026-12-14T04:52:57Z | 32 |
| run.T-type-json.20261214T153008Z.c2e4 | 2026-12-14T15:30:10Z | 2026-12-14T15:30:10Z | 32 |
| run.T-type-json.20261214T153012Z.0910 | 2026-12-14T15:30:13Z | 2026-12-14T15:30:14Z | 32 |
| run.T-type-json.20261215T024431Z.5d74 | 2026-12-15T02:44:32Z | 2026-12-15T02:44:33Z | 32 |
| run.T-type-json.20261215T024434Z.1ead | 2026-12-15T02:44:36Z | 2026-12-15T02:44:37Z | 32 |
