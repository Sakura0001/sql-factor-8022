# T-type-date · DATE（datetime）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：DATE
- **别名/同义词**：DATE
- **存储**：{"value": 3, "source": "manual"}
- **取值范围**：{"min": "1000-01-01", "max": "9999-12-31", "source": "manual"}
- **参数**：[]
- **修饰符**：NOT NULL、DEFAULT
- **字符集适用**：False
- **回读表达式**：`b`
- **备注**：不接受 fsp 或长度参数
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/date-and-time-types.html（取值范围、存储字节与 fsp 0..6）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| DATE | accept | {"data_type": "date", "column_type": "date", "datetime_precision": null} | 手册：DATE 无参数；DATETIME_PRECISION 为 NULL |
| DATE NOT NULL | accept | {"data_type": "date", "is_nullable": "NO"} |  |
| DATE(6) | reject | — | DATE 不接受 fsp |
| DATE(10) | reject | — | DATE 不接受长度 |

### 对象上下文适用性（计划中的上下文与实测终态）

| 上下文 | 说明 | 预期 | 实测终态 | 实测结果 | 依据 |
|---|---|---|---|---|---|
| generated-virtual-target | 作为 VIRTUAL 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-stored-target | 作为 STORED 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-source | 作为生成列表达式的来源列 | accept | as_expected | success | 手册：生成列表达式可引用同表的其他列 |
| index-plain | 普通二级索引 | accept | as_expected | success | 手册：该类型可直接作为索引列 |
| index-prefix | 带前缀长度的索引 | either | observed | rejected | 前缀长度只适用于字符串与二进制列；其他类型的行为按观察记录 |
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
| min | '1000-01-01' | strict | accept | "1000-01-01" | 手册：DATE 下界 |
| max | '9999-12-31' | strict | accept | "9999-12-31" | 手册：DATE 上界 |
| below-min | '0999-12-31' | strict | either | — | 手册下界为 1000-01-01；实际是否强制按观察记录（见分歧结论） |
| above-max | '10000-01-01' | strict | reject（errno 1292） | — |  |
| invalid-day | '2020-02-30' | strict | reject（errno 1292） | — | 不存在的日期报 1292 |
| normal | '2020-01-01' | strict | accept | "2020-01-01" |  |
| loose-format | '2020-1-1' | strict | accept | "2020-01-01" | 非补零写法可被接受并归一化 |
| integer-input | 20200101 | strict | accept | "2020-01-01" |  |
| null | NULL | strict | accept | — |  |
| zero-date-strict | '0000-00-00' | strict | either | — | 零日期在严格模式（含 NO_ZERO_DATE）下的行为按观察记录 |
| zero-date-loose | '0000-00-00' | loose | either | — | 零日期在非严格模式下的行为按观察记录 |
| datetime-input | '2020-01-01 10:00:00' | strict | either | — | 带时间部分写入 DATE 的行为按观察记录 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-date.compare | DATE 比较与排序 | none | 1 | `order-date` | DATE 的比较与排序 |
| fac.T-type-date.context | DATE 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | DATE 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-date.declaration | DATE 声明形式 | none | 4 | `bare`, `not-null`, `with-fsp`, `with-length` | DATE 列的声明写法 |
| fac.T-type-date.value | DATE 写入值 | none | 12 | `above-max`*, `below-min`*, `datetime-input`, `integer-input`, `invalid-day`, `loose-format`, `max`*, `min`*, `normal`, `null`*, `zero-date-loose`*, `zero-date-strict`* | 写入 DATE 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-date.context-auto-increment | 声明 b DATE NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=DATE；context=AUTO_INCREMENT；declaration=DATE NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-date.20261215T024302Z.3739` | 1 | 1 | 支持 1 | `cas.T-type-date.context-auto-increment.0027.s01` |
| clm.T-type-date.context-default-and-key | DATE 列可使用 DEFAULT 字面量：CREATE TABLE t (b DATE DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-date.20261215T024302Z.3739` | 1 | 1 | 支持 1 | `cas.T-type-date.context-default-literal.0024.s01` |
| clm.T-type-date.context-foreign-key | DATE 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-date.20261215T024302Z.3739` | 1 | 2 | 支持 2 | `cas.T-type-date.context-foreign-key.0028.s01`, `cas.T-type-date.context-foreign-key.0028.s02` |
| clm.T-type-date.context-generated-columns | DATE 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-date.20261215T024302Z.3739` | 3 | 9 | 支持 9 | `cas.T-type-date.context-generated-source.0020.s01`, `cas.T-type-date.context-generated-source.0020.s02`, `cas.T-type-date.context-generated-source.0020.s03` |
| clm.T-type-date.context-index-plain | DATE 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-date.20261215T024302Z.3739` | 1 | 3 | 支持 3 | `cas.T-type-date.context-index-plain.0021.s01`, `cas.T-type-date.context-index-plain.0021.s02`, `cas.T-type-date.context-index-plain.0021.s03` |
| clm.T-type-date.context-index-unique | DATE 列可作为唯一索引列：CREATE TABLE t (b DATE, UNIQUE KEY u(b)) 声明被接受。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-date.20261215T024302Z.3739` | 1 | 1 | 支持 1 | `cas.T-type-date.context-index-unique.0023.s01` |
| clm.T-type-date.context-partition-key | DATE 列可作为 KEY 分区键：CREATE TABLE t (b DATE) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-date.20261215T024302Z.3739` | 1 | 1 | 支持 1 | `cas.T-type-date.context-partition-key.0029.s01` |
| clm.T-type-date.context-prepare-binding | DATE 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-date.20261215T024302Z.3739` | 1 | 3 | 支持 3 | `cas.T-type-date.context-prepare-binding.0034.s02`, `cas.T-type-date.context-prepare-binding.0034.s04`, `cas.T-type-date.context-prepare-binding.0034.s05` |
| clm.T-type-date.context-primary-key | DATE 列可作为主键：CREATE TABLE t (b DATE NOT NULL PRIMARY KEY) 声明被接受。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-date.20261215T024302Z.3739` | 1 | 1 | 支持 1 | `cas.T-type-date.context-primary-key.0026.s01` |
| clm.T-type-date.context-routine-parameter | DATE 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-date.20261215T024302Z.3739` | 1 | 1 | 支持 1 | `cas.T-type-date.context-routine-parameter.0033.s01` |
| clm.T-type-date.context-temporary-table | DATE 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-date.20261215T024302Z.3739` | 1 | 3 | 支持 3 | `cas.T-type-date.context-temporary-table.0032.s01`, `cas.T-type-date.context-temporary-table.0032.s02`, `cas.T-type-date.context-temporary-table.0032.s03` |
| clm.T-type-date.context-trigger-new | DATE 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-date.20261215T024302Z.3739` | 1 | 3 | 支持 3 | `cas.T-type-date.context-trigger-new-old.0030.s02`, `cas.T-type-date.context-trigger-new-old.0030.s03`, `cas.T-type-date.context-trigger-new-old.0030.s04` |
| clm.T-type-date.context-view-column | DATE 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=DATE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-date.20261215T024302Z.3739` | 1 | 2 | 支持 2 | `cas.T-type-date.context-view-column.0031.s01`, `cas.T-type-date.context-view-column.0031.s02` |
| clm.T-type-date.declaration-forms | DATE 在 8.0.22 上可声明为 DATE（无参数）：建表被接受，information_schema 中 DATA_TYPE 为 date、COLUMN_TYPE 为 date、DATETIME_PRECISION 为 NULL；DATE(6) 与 DATE(10) 被拒绝。 | type=DATE；declarations=DATE / DATE(6) / DATE(10)；sql_mode=instance-default | `run.T-type-date.20261215T024302Z.3739` | 3 | 4 | 支持 4 | `cas.T-type-date.declaration.0001.s01`, `cas.T-type-date.declaration.0001.s02`, `cas.T-type-date.declaration.0003.s01` |
| clm.T-type-date.input-formats | DATE 接受非补零写法 '2020-1-1' 与整数 20200101，两者回读均为 2020-01-01。 | type=DATE；declaration=DATE（可空）；sql_mode=strict；inputs='2020-1-1' / 20200101 | `run.T-type-date.20261215T024302Z.3739` | 2 | 4 | 支持 4 | `cas.T-type-date.value-boundary.0011.s02`, `cas.T-type-date.value-boundary.0011.s03`, `cas.T-type-date.value-boundary.0012.s02` |
| clm.T-type-date.invalid-date-strict | 向 DATE 写入超出上界的 '10000-01-01' 与不存在的日期 '2020-02-30'，在严格模式下被拒绝并报 1292。 | type=DATE；declaration=DATE（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs='10000-01-01' / '2020-02-30' | `run.T-type-date.20261215T024302Z.3739` | 2 | 2 | 支持 2 | `cas.T-type-date.value-boundary.0008.s02`, `cas.T-type-date.value-boundary.0009.s02` |
| clm.T-type-date.not-null-declaration | DATE NOT NULL 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 date、IS_NULLABLE 为 NO。 | type=DATE NOT NULL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-date.20261215T024302Z.3739` | 1 | 2 | 支持 2 | `cas.T-type-date.declaration.0002.s01`, `cas.T-type-date.declaration.0002.s02` |
| clm.T-type-date.null-order | DATE 列升序排序（ORDER BY b, id）时 NULL 排在最前，其余按日期先后排列（1000-01-01 < 2020-01-01 < 9999-12-31），返回 id 1、3、4、2。 | type=DATE；declaration=DATE（可空）；order=ORDER BY b, id；sql_mode=instance-default；inputs=NULL / '9999-12-31' / '1000-01-01' / '2020-01-01' | `run.T-type-date.20261215T024302Z.3739` | 1 | 2 | 支持 2 | `cas.T-type-date.compare.0017.s02`, `cas.T-type-date.compare.0017.s03` |
| clm.T-type-date.range | DATE 的手册下界 1000-01-01 与上界 9999-12-31 均可写入，并原样回读为同样的日期。（手册下界在 8.0.22 上的实际表现见结论 lower-bound-not-enforced；本结论不涉及。） | type=DATE；declaration=DATE（可空）；sql_mode=strict；inputs='1000-01-01' / '9999-12-31' | `run.T-type-date.20261215T024302Z.3739` | 2 | 4 | 支持 4 | `cas.T-type-date.value-boundary.0005.s02`, `cas.T-type-date.value-boundary.0005.s03`, `cas.T-type-date.value-boundary.0006.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-date.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-auto-increment.0027` | `cas.T-type-date.context-auto-increment.0027.s01` | define | CREATE TABLE t (b DATE NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-date.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-default-literal.0024` | `cas.T-type-date.context-default-literal.0024.s01` | define | CREATE TABLE t (b DATE DEFAULT '1000-01-01') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-foreign-key.0028` | `cas.T-type-date.context-foreign-key.0028.s01` | define | CREATE TABLE p (b DATE NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-foreign-key.0028` | `cas.T-type-date.context-foreign-key.0028.s02` | define | CREATE TABLE t (b DATE, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-generated-source.0020` | `cas.T-type-date.context-generated-source.0020.s01` | define | CREATE TABLE t (b DATE, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-source.0020` | `cas.T-type-date.context-generated-source.0020.s02` | write | INSERT INTO t(b) VALUES ('1000-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-source.0020` | `cas.T-type-date.context-generated-source.0020.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-stored-target.0019` | `cas.T-type-date.context-generated-stored-target.0019.s01` | define | CREATE TABLE t (b DATE, g DATE GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-stored-target.0019` | `cas.T-type-date.context-generated-stored-target.0019.s02` | write | INSERT INTO t(b) VALUES ('1000-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-stored-target.0019` | `cas.T-type-date.context-generated-stored-target.0019.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-virtual-target.0018` | `cas.T-type-date.context-generated-virtual-target.0018.s01` | define | CREATE TABLE t (b DATE, g DATE GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-virtual-target.0018` | `cas.T-type-date.context-generated-virtual-target.0018.s02` | write | INSERT INTO t(b) VALUES ('1000-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-generated-virtual-target.0018` | `cas.T-type-date.context-generated-virtual-target.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-index-plain.0021` | `cas.T-type-date.context-index-plain.0021.s01` | define | CREATE TABLE t (b DATE, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-index-plain.0021` | `cas.T-type-date.context-index-plain.0021.s02` | write | INSERT INTO t(b) VALUES ('1000-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-index-plain.0021` | `cas.T-type-date.context-index-plain.0021.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-index-unique.0023` | `cas.T-type-date.context-index-unique.0023.s01` | define | CREATE TABLE t (b DATE, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-partition-key.0029` | `cas.T-type-date.context-partition-key.0029.s01` | define | CREATE TABLE t (b DATE) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-prepare-binding.0034` | `cas.T-type-date.context-prepare-binding.0034.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-prepare-binding.0034` | `cas.T-type-date.context-prepare-binding.0034.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-prepare-binding.0034` | `cas.T-type-date.context-prepare-binding.0034.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-primary-key.0026` | `cas.T-type-date.context-primary-key.0026.s01` | define | CREATE TABLE t (b DATE NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-routine-parameter.0033` | `cas.T-type-date.context-routine-parameter.0033.s01` | define | CREATE PROCEDURE p(IN x DATE) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-temporary-table.0032` | `cas.T-type-date.context-temporary-table.0032.s01` | define | CREATE TEMPORARY TABLE tt (b DATE) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-temporary-table.0032` | `cas.T-type-date.context-temporary-table.0032.s02` | write | INSERT INTO tt VALUES ('1000-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-temporary-table.0032` | `cas.T-type-date.context-temporary-table.0032.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-trigger-new-old.0030` | `cas.T-type-date.context-trigger-new-old.0030.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-trigger-new-old.0030` | `cas.T-type-date.context-trigger-new-old.0030.s03` | write | INSERT INTO t(b) VALUES ('1000-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-trigger-new-old.0030` | `cas.T-type-date.context-trigger-new-old.0030.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.context-view-column.0031` | `cas.T-type-date.context-view-column.0031.s01` | define | CREATE TABLE t (b DATE) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.context-view-column.0031` | `cas.T-type-date.context-view-column.0031.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.declaration.0001` | `cas.T-type-date.declaration.0001.s01` | define | CREATE TABLE t (b DATE) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.declaration.0001` | `cas.T-type-date.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "date"}, {"t": "str", "v": "date"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "null"}, {"t": "any | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "date"}, {"t": "str", "v": "date"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {" | match | 支持 |
| `cas.T-type-date.declaration.0003` | `cas.T-type-date.declaration.0003.s01` | define | CREATE TABLE t (b DATE(6)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near '(6)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | match | 支持 |
| `cas.T-type-date.declaration.0004` | `cas.T-type-date.declaration.0004.s01` | define | CREATE TABLE t (b DATE(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near '(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMI | match | 支持 |

#### `clm.T-type-date.input-formats`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.value-boundary.0011` | `cas.T-type-date.value-boundary.0011.s02` | write | INSERT INTO t VALUES ('2020-1-1') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.value-boundary.0011` | `cas.T-type-date.value-boundary.0011.s03` | read | SELECT b FROM t | {"rows": [[{"t": "date", "v": "2020-01-01"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "date", "v": "2020-01-01"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.value-boundary.0012` | `cas.T-type-date.value-boundary.0012.s02` | write | INSERT INTO t VALUES (20200101) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.value-boundary.0012` | `cas.T-type-date.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows": [[{"t": "date", "v": "2020-01-01"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "date", "v": "2020-01-01"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.invalid-date-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.value-boundary.0008` | `cas.T-type-date.value-boundary.0008.s02` | write | INSERT INTO t VALUES ('10000-01-01') | {"error_class": "invalid_datetime"} | {"errno": 1292, "message": "Incorrect date value: '10000-01-01' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1292, "Incorrect date value | match | 支持 |
| `cas.T-type-date.value-boundary.0009` | `cas.T-type-date.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('2020-02-30') | {"error_class": "invalid_datetime"} | {"errno": 1292, "message": "Incorrect date value: '2020-02-30' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1292, "Incorrect date value: | match | 支持 |

#### `clm.T-type-date.not-null-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.declaration.0002` | `cas.T-type-date.declaration.0002.s01` | define | CREATE TABLE t (b DATE NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.declaration.0002` | `cas.T-type-date.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "date"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "date"}, {"t": "str", "v": "date"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t | match | 支持 |

#### `clm.T-type-date.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.compare.0017` | `cas.T-type-date.compare.0017.s02` | write | INSERT INTO t VALUES (1, NULL), (2, '9999-12-31'), (3, '1000-01-01'), (4, '2020-01-01') | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.compare.0017` | `cas.T-type-date.compare.0017.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-date.range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-date.value-boundary.0005` | `cas.T-type-date.value-boundary.0005.s02` | write | INSERT INTO t VALUES ('1000-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.value-boundary.0005` | `cas.T-type-date.value-boundary.0005.s03` | read | SELECT b FROM t | {"rows": [[{"t": "date", "v": "1000-01-01"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "date", "v": "1000-01-01"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.value-boundary.0006` | `cas.T-type-date.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('9999-12-31') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-date.value-boundary.0006` | `cas.T-type-date.value-boundary.0006.s03` | read | SELECT b FROM t | {"rows": [[{"t": "date", "v": "9999-12-31"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "date", "v": "9999-12-31"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-date.context-observed | DATE 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=DATE；contexts=default-expression / index-prefix | `run.T-type-date.20261215T024302Z.3739` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |
| clm.T-type-date.zero-date-observed | 零日期 0000-00-00 在严格与非严格模式下的行为已实测记录，本库未给出独立判据。 | type=DATE；input='0000-00-00' | `run.T-type-date.20261215T024302Z.3739` | 12 | 0 | 整例（未迁移） 12、反证 5 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-date.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-date.zero-date-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-date.lower-bound-not-enforced | DATE 的手册下界未被强制：0999-12-31 在 8.0.22 上可以写入。 | type=DATE；declaration=DATE（可空）；sql_mode=strict；input='0999-12-31' | `run.T-type-date.20261215T024302Z.3739` | 12 | 0 | 整例（未迁移） 12、反证 5 | — |

- `clm.T-type-date.lower-bound-not-enforced` 分歧依据：手册声明 DATE 支持范围为 1000-01-01..9999-12-31；实测 0999-12-31 可写入。

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-date.lower-bound-not-enforced` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-date.context-default-expression.0025 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-date.context-index-prefix.0022 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-date.value-boundary.0007 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-date.value-boundary.0013 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-date.value-boundary.0014 | observed | rejected | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-date.value-boundary.0015 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-date.value-boundary.0016 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-date
python3 -m lab.mysql8022.run --package T-type-date
python3 -m tools.compare_runs --package T-type-date
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-date.20261213T142659Z.f3b4 | 2026-12-13T14:27:00Z | 2026-12-13T14:27:01Z | 34 |
| run.T-type-date.20261213T142920Z.2681 | 2026-12-13T14:29:21Z | 2026-12-13T14:29:22Z | 34 |
| run.T-type-date.20261213T150951Z.9870 | 2026-12-13T15:09:53Z | 2026-12-13T15:09:54Z | 34 |
| run.T-type-date.20261213T154017Z.2eb7 | 2026-12-13T15:40:19Z | 2026-12-13T15:40:19Z | 34 |
| run.T-type-date.20261213T154020Z.9117 | 2026-12-13T15:40:22Z | 2026-12-13T15:40:23Z | 34 |
| run.T-type-date.20261214T041842Z.1c18 | 2026-12-14T04:18:43Z | 2026-12-14T04:18:44Z | 34 |
| run.T-type-date.20261214T041845Z.63b7 | 2026-12-14T04:18:46Z | 2026-12-14T04:18:47Z | 34 |
| run.T-type-date.20261214T152836Z.ce3f | 2026-12-14T15:28:38Z | 2026-12-14T15:28:38Z | 34 |
| run.T-type-date.20261214T152840Z.1a55 | 2026-12-14T15:28:41Z | 2026-12-14T15:28:42Z | 34 |
| run.T-type-date.20261215T024259Z.dc79 | 2026-12-15T02:43:00Z | 2026-12-15T02:43:01Z | 34 |
| run.T-type-date.20261215T024302Z.3739 | 2026-12-15T02:43:04Z | 2026-12-15T02:43:04Z | 34 |
