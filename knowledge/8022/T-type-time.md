# T-type-time · TIME（datetime）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：TIME
- **别名/同义词**：TIME
- **存储**：{"value": "3 + fsp 存储", "source": "manual"}
- **取值范围**：{"min": "-838:59:59", "max": "838:59:59", "source": "manual"}
- **参数**：[{"name": "fsp", "meaning": "小数秒位数", "valid": [0, 6], "default": 0}]
- **修饰符**：NOT NULL、DEFAULT
- **字符集适用**：False
- **回读表达式**：`CAST(b AS CHAR)`
- **备注**：小时部分可超过 24
- **备注**：回读用 CAST(b AS CHAR) 以避免负时间的 timedelta 表示
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/date-and-time-types.html（取值范围、存储字节与 fsp 0..6）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| TIME | accept | {"data_type": "time", "column_type": "time", "datetime_precision": 0} |  |
| TIME(0) | accept | {"data_type": "time"} | fsp=0 的 COLUMN_TYPE 形式按观察记录 |
| TIME(6) | accept | {"data_type": "time", "column_type": "time(6)", "datetime_precision": 6} |  |
| TIME(7) | reject | — | fsp 上限 6 |
| TIME NOT NULL | accept | {"data_type": "time", "is_nullable": "NO"} |  |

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
| max | '838:59:59' | strict | accept | "838:59:59" | 手册：TIME 上界 |
| min | '-838:59:59' | strict | accept | "-838:59:59" |  |
| above-max | '839:00:00' | strict | reject（errno 1292） | — |  |
| normal | '10:00:00' | strict | accept | "10:00:00" |  |
| negative | '-10:00:00' | strict | accept | "-10:00:00" |  |
| loose-format | '1:2:3' | strict | accept | "01:02:03" | 非补零写法归一化 |
| over-24h | '24:00:00' | strict | accept | "24:00:00" | TIME 允许超过 24 小时 |
| fraction | '10:00:00.123456' | strict | accept | "10:00:00.123456" |  |
| null | NULL | strict | accept | — |  |
| invalid-text | 'abc' | strict | either | — | 非法时间文本的错误号按观察记录 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-time.compare | TIME 比较与排序 | none | 1 | `order-time` | TIME 的比较与排序 |
| fac.T-type-time.context | TIME 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | TIME 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-time.declaration | TIME 声明形式 | none | 5 | `bare`, `fsp0`, `fsp6`, `fsp7`, `not-null` | TIME 列的声明写法 |
| fac.T-type-time.value | TIME 写入值 | none | 10 | `above-max`*, `fraction`, `invalid-text`, `loose-format`, `max`*, `min`*, `negative`, `normal`, `null`*, `over-24h` | 写入 TIME 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-time.above-max-strict | 向 TIME 写入超过上界的 '839:00:00'，在严格模式下被拒绝并报 1292。 | type=TIME；declaration=TIME（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='839:00:00' | `run.T-type-time.20261215T024719Z.b891` | 1 | 1 | 支持 1 | `cas.T-type-time.value-boundary.0008.s02` |
| clm.T-type-time.basic-values | TIME 列在严格模式下写入 '10:00:00'、'-10:00:00' 与 '1:2:3' 均成功（语句未报错），CAST(b AS CHAR) 回读分别为 '10:00:00'、'-10:00:00' 与 '01:02:03'。 | type=TIME；declaration=TIME（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs='10:00:00' / '-10:00:00' / '1:2:3'；readback=CAST(b AS CHAR) | `run.T-type-time.20261215T024719Z.b891` | 3 | 6 | 支持 6 | `cas.T-type-time.value-boundary.0009.s02`, `cas.T-type-time.value-boundary.0009.s03`, `cas.T-type-time.value-boundary.0010.s02` |
| clm.T-type-time.context-auto-increment | 声明 b TIME NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=TIME；context=AUTO_INCREMENT；declaration=TIME NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-time.20261215T024719Z.b891` | 1 | 1 | 支持 1 | `cas.T-type-time.context-auto-increment.0026.s01` |
| clm.T-type-time.context-default-and-key | TIME 列可使用 DEFAULT 字面量：CREATE TABLE t (b TIME DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-time.20261215T024719Z.b891` | 1 | 1 | 支持 1 | `cas.T-type-time.context-default-literal.0023.s01` |
| clm.T-type-time.context-foreign-key | TIME 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-time.20261215T024719Z.b891` | 1 | 2 | 支持 2 | `cas.T-type-time.context-foreign-key.0027.s01`, `cas.T-type-time.context-foreign-key.0027.s02` |
| clm.T-type-time.context-generated-columns | TIME 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-time.20261215T024719Z.b891` | 3 | 9 | 支持 9 | `cas.T-type-time.context-generated-source.0019.s01`, `cas.T-type-time.context-generated-source.0019.s02`, `cas.T-type-time.context-generated-source.0019.s03` |
| clm.T-type-time.context-index-plain | TIME 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-time.20261215T024719Z.b891` | 1 | 3 | 支持 3 | `cas.T-type-time.context-index-plain.0020.s01`, `cas.T-type-time.context-index-plain.0020.s02`, `cas.T-type-time.context-index-plain.0020.s03` |
| clm.T-type-time.context-index-unique | TIME 列可作为唯一索引列：CREATE TABLE t (b TIME, UNIQUE KEY u(b)) 声明被接受。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-time.20261215T024719Z.b891` | 1 | 1 | 支持 1 | `cas.T-type-time.context-index-unique.0022.s01` |
| clm.T-type-time.context-partition-key | TIME 列可作为 KEY 分区键：CREATE TABLE t (b TIME) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-time.20261215T024719Z.b891` | 1 | 1 | 支持 1 | `cas.T-type-time.context-partition-key.0028.s01` |
| clm.T-type-time.context-prepare-binding | TIME 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-time.20261215T024719Z.b891` | 1 | 3 | 支持 3 | `cas.T-type-time.context-prepare-binding.0033.s02`, `cas.T-type-time.context-prepare-binding.0033.s04`, `cas.T-type-time.context-prepare-binding.0033.s05` |
| clm.T-type-time.context-primary-key | TIME 列可作为主键：CREATE TABLE t (b TIME NOT NULL PRIMARY KEY) 声明被接受。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-time.20261215T024719Z.b891` | 1 | 1 | 支持 1 | `cas.T-type-time.context-primary-key.0025.s01` |
| clm.T-type-time.context-routine-parameter | TIME 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-time.20261215T024719Z.b891` | 1 | 1 | 支持 1 | `cas.T-type-time.context-routine-parameter.0032.s01` |
| clm.T-type-time.context-temporary-table | TIME 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-time.20261215T024719Z.b891` | 1 | 3 | 支持 3 | `cas.T-type-time.context-temporary-table.0031.s01`, `cas.T-type-time.context-temporary-table.0031.s02`, `cas.T-type-time.context-temporary-table.0031.s03` |
| clm.T-type-time.context-trigger-new | TIME 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-time.20261215T024719Z.b891` | 1 | 3 | 支持 3 | `cas.T-type-time.context-trigger-new-old.0029.s02`, `cas.T-type-time.context-trigger-new-old.0029.s03`, `cas.T-type-time.context-trigger-new-old.0029.s04` |
| clm.T-type-time.context-view-column | TIME 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=TIME；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-time.20261215T024719Z.b891` | 1 | 2 | 支持 2 | `cas.T-type-time.context-view-column.0030.s01`, `cas.T-type-time.context-view-column.0030.s02` |
| clm.T-type-time.declaration-forms | TIME 在 8.0.22 上可声明为 TIME、TIME(0) 与 TIME(6)：建表都被接受；information_schema 中 DATA_TYPE 为 time，TIME 的 COLUMN_TYPE 为 time、DATETIME_PRECISION 为 0，TIME(6) 的 COLUMN_TYPE 为 time(6)、DATETIME_PRECISION 为 6；TIME(7) 被拒绝。 | type=TIME；declarations=TIME / TIME(0) / TIME(6) / TIME(7)；sql_mode=instance-default | `run.T-type-time.20261215T024719Z.b891` | 4 | 7 | 支持 7 | `cas.T-type-time.declaration.0001.s01`, `cas.T-type-time.declaration.0001.s02`, `cas.T-type-time.declaration.0002.s01` |
| clm.T-type-time.fraction | TIME(6) 可保存并回读 6 位小数：写入 '10:00:00.123456' 回读为 10:00:00.123456。 | type=TIME(6)；declaration=TIME(6)（可空）；sql_mode=strict；input='10:00:00.123456'；readback=CAST(b AS CHAR) | `run.T-type-time.20261215T024719Z.b891` | 1 | 2 | 支持 2 | `cas.T-type-time.value-boundary.0013.s02`, `cas.T-type-time.value-boundary.0013.s03` |
| clm.T-type-time.not-null-declaration | TIME NOT NULL 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 time、IS_NULLABLE 为 NO。 | type=TIME NOT NULL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-time.20261215T024719Z.b891` | 1 | 2 | 支持 2 | `cas.T-type-time.declaration.0005.s01`, `cas.T-type-time.declaration.0005.s02` |
| clm.T-type-time.null-order | TIME 列升序排序（ORDER BY b, id）时 NULL 排在最前，其余按时间值先后排列（-10:00:00 < 00:00:00 < 10:00:00），返回 id 1、3、4、2。 | type=TIME；declaration=TIME（可空）；order=ORDER BY b, id；sql_mode=instance-default；inputs=NULL / '10:00:00' / '-10:00:00' / '00:00:00' | `run.T-type-time.20261215T024719Z.b891` | 1 | 2 | 支持 2 | `cas.T-type-time.compare.0016.s02`, `cas.T-type-time.compare.0016.s03` |
| clm.T-type-time.over-24h | TIME 允许超过 24 小时：'24:00:00' 可写入并回读为 24:00:00。 | type=TIME；declaration=TIME（可空）；sql_mode=strict；input='24:00:00'；readback=CAST(b AS CHAR) | `run.T-type-time.20261215T024719Z.b891` | 1 | 2 | 支持 2 | `cas.T-type-time.value-boundary.0012.s02`, `cas.T-type-time.value-boundary.0012.s03` |
| clm.T-type-time.range | TIME 的手册下界 -838:59:59 与上界 838:59:59 均可写入，并按 CAST(b AS CHAR) 回读为同样的时间值。 | type=TIME；declaration=TIME（可空）；sql_mode=strict；inputs='-838:59:59' / '838:59:59'；readback=CAST(b AS CHAR) | `run.T-type-time.20261215T024719Z.b891` | 2 | 4 | 支持 4 | `cas.T-type-time.value-boundary.0006.s02`, `cas.T-type-time.value-boundary.0006.s03`, `cas.T-type-time.value-boundary.0007.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-time.above-max-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.value-boundary.0008` | `cas.T-type-time.value-boundary.0008.s02` | write | INSERT INTO t VALUES ('839:00:00') | {"error_class": "invalid_datetime"} | {"errno": 1292, "message": "Incorrect time value: '839:00:00' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1292, "Incorrect time value:  | match | 支持 |

#### `clm.T-type-time.basic-values`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.value-boundary.0009` | `cas.T-type-time.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('10:00:00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0009` | `cas.T-type-time.value-boundary.0009.s03` | read | SELECT CAST(b AS CHAR) FROM t | {"rows": [[{"t": "str", "v": "10:00:00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "10:00:00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0010` | `cas.T-type-time.value-boundary.0010.s02` | write | INSERT INTO t VALUES ('-10:00:00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0010` | `cas.T-type-time.value-boundary.0010.s03` | read | SELECT CAST(b AS CHAR) FROM t | {"rows": [[{"t": "str", "v": "-10:00:00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "-10:00:00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0011` | `cas.T-type-time.value-boundary.0011.s02` | write | INSERT INTO t VALUES ('1:2:3') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0011` | `cas.T-type-time.value-boundary.0011.s03` | read | SELECT CAST(b AS CHAR) FROM t | {"rows": [[{"t": "str", "v": "01:02:03"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "01:02:03"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-auto-increment.0026` | `cas.T-type-time.context-auto-increment.0026.s01` | define | CREATE TABLE t (b TIME NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-time.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-default-literal.0023` | `cas.T-type-time.context-default-literal.0023.s01` | define | CREATE TABLE t (b TIME DEFAULT '838:59:59') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-foreign-key.0027` | `cas.T-type-time.context-foreign-key.0027.s01` | define | CREATE TABLE p (b TIME NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-foreign-key.0027` | `cas.T-type-time.context-foreign-key.0027.s02` | define | CREATE TABLE t (b TIME, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-generated-source.0019` | `cas.T-type-time.context-generated-source.0019.s01` | define | CREATE TABLE t (b TIME, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-source.0019` | `cas.T-type-time.context-generated-source.0019.s02` | write | INSERT INTO t(b) VALUES ('838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-source.0019` | `cas.T-type-time.context-generated-source.0019.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-stored-target.0018` | `cas.T-type-time.context-generated-stored-target.0018.s01` | define | CREATE TABLE t (b TIME, g TIME GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-stored-target.0018` | `cas.T-type-time.context-generated-stored-target.0018.s02` | write | INSERT INTO t(b) VALUES ('838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-stored-target.0018` | `cas.T-type-time.context-generated-stored-target.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-virtual-target.0017` | `cas.T-type-time.context-generated-virtual-target.0017.s01` | define | CREATE TABLE t (b TIME, g TIME GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-virtual-target.0017` | `cas.T-type-time.context-generated-virtual-target.0017.s02` | write | INSERT INTO t(b) VALUES ('838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-generated-virtual-target.0017` | `cas.T-type-time.context-generated-virtual-target.0017.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-index-plain.0020` | `cas.T-type-time.context-index-plain.0020.s01` | define | CREATE TABLE t (b TIME, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-index-plain.0020` | `cas.T-type-time.context-index-plain.0020.s02` | write | INSERT INTO t(b) VALUES ('838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-index-plain.0020` | `cas.T-type-time.context-index-plain.0020.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-index-unique.0022` | `cas.T-type-time.context-index-unique.0022.s01` | define | CREATE TABLE t (b TIME, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-partition-key.0028` | `cas.T-type-time.context-partition-key.0028.s01` | define | CREATE TABLE t (b TIME) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-prepare-binding.0033` | `cas.T-type-time.context-prepare-binding.0033.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-prepare-binding.0033` | `cas.T-type-time.context-prepare-binding.0033.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-prepare-binding.0033` | `cas.T-type-time.context-prepare-binding.0033.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-primary-key.0025` | `cas.T-type-time.context-primary-key.0025.s01` | define | CREATE TABLE t (b TIME NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-routine-parameter.0032` | `cas.T-type-time.context-routine-parameter.0032.s01` | define | CREATE PROCEDURE p(IN x TIME) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-temporary-table.0031` | `cas.T-type-time.context-temporary-table.0031.s01` | define | CREATE TEMPORARY TABLE tt (b TIME) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-temporary-table.0031` | `cas.T-type-time.context-temporary-table.0031.s02` | write | INSERT INTO tt VALUES ('838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-temporary-table.0031` | `cas.T-type-time.context-temporary-table.0031.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-trigger-new-old.0029` | `cas.T-type-time.context-trigger-new-old.0029.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-trigger-new-old.0029` | `cas.T-type-time.context-trigger-new-old.0029.s03` | write | INSERT INTO t(b) VALUES ('838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-trigger-new-old.0029` | `cas.T-type-time.context-trigger-new-old.0029.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.context-view-column.0030` | `cas.T-type-time.context-view-column.0030.s01` | define | CREATE TABLE t (b TIME) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.context-view-column.0030` | `cas.T-type-time.context-view-column.0030.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.declaration.0001` | `cas.T-type-time.declaration.0001.s01` | define | CREATE TABLE t (b TIME) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.declaration.0001` | `cas.T-type-time.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "time"}, {"t": "str", "v": "time"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 0}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "time"}, {"t": "str", "v": "time"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {" | match | 支持 |
| `cas.T-type-time.declaration.0002` | `cas.T-type-time.declaration.0002.s01` | define | CREATE TABLE t (b TIME(0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.declaration.0002` | `cas.T-type-time.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "time"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "time"}, {"t": "str", "v": "time"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {" | match | 支持 |
| `cas.T-type-time.declaration.0003` | `cas.T-type-time.declaration.0003.s01` | define | CREATE TABLE t (b TIME(6)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.declaration.0003` | `cas.T-type-time.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "time"}, {"t": "str", "v": "time(6)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 6},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "time"}, {"t": "str", "v": "time(6)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, | match | 支持 |
| `cas.T-type-time.declaration.0004` | `cas.T-type-time.declaration.0004.s01` | define | CREATE TABLE t (b TIME(7)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "precision_too_big"} | {"errno": 1426, "message": "Too-big precision 7 specified for 'b'. Maximum is 6.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1426, "Too-big precision 7 specifi | match | 支持 |

#### `clm.T-type-time.fraction`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.value-boundary.0013` | `cas.T-type-time.value-boundary.0013.s02` | write | INSERT INTO t VALUES ('10:00:00.123456') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0013` | `cas.T-type-time.value-boundary.0013.s03` | read | SELECT CAST(b AS CHAR) FROM t | {"rows": [[{"t": "str", "v": "10:00:00.123456"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "10:00:00.123456"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.not-null-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.declaration.0005` | `cas.T-type-time.declaration.0005.s01` | define | CREATE TABLE t (b TIME NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.declaration.0005` | `cas.T-type-time.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "time"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "time"}, {"t": "str", "v": "time"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t | match | 支持 |

#### `clm.T-type-time.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.compare.0016` | `cas.T-type-time.compare.0016.s02` | write | INSERT INTO t VALUES (1, NULL), (2, '10:00:00'), (3, '-10:00:00'), (4, '00:00:00') | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.compare.0016` | `cas.T-type-time.compare.0016.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.over-24h`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.value-boundary.0012` | `cas.T-type-time.value-boundary.0012.s02` | write | INSERT INTO t VALUES ('24:00:00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0012` | `cas.T-type-time.value-boundary.0012.s03` | read | SELECT CAST(b AS CHAR) FROM t | {"rows": [[{"t": "str", "v": "24:00:00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "24:00:00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-time.range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-time.value-boundary.0006` | `cas.T-type-time.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0006` | `cas.T-type-time.value-boundary.0006.s03` | read | SELECT CAST(b AS CHAR) FROM t | {"rows": [[{"t": "str", "v": "838:59:59"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "838:59:59"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0007` | `cas.T-type-time.value-boundary.0007.s02` | write | INSERT INTO t VALUES ('-838:59:59') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-time.value-boundary.0007` | `cas.T-type-time.value-boundary.0007.s03` | read | SELECT CAST(b AS CHAR) FROM t | {"rows": [[{"t": "str", "v": "-838:59:59"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "-838:59:59"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-time.context-observed | TIME 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=TIME；contexts=default-expression / index-prefix | `run.T-type-time.20261215T024719Z.b891` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-time.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-time.context-default-expression.0024 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-time.context-index-prefix.0021 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-time.value-boundary.0014 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-time.value-boundary.0015 | observed | rejected | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-time
python3 -m lab.mysql8022.run --package T-type-time
python3 -m tools.compare_runs --package T-type-time
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-time.20261213T142824Z.0eb2 | 2026-12-13T14:28:26Z | 2026-12-13T14:28:26Z | 33 |
| run.T-type-time.20261213T143045Z.714f | 2026-12-13T14:30:47Z | 2026-12-13T14:30:47Z | 33 |
| run.T-type-time.20261213T151117Z.0d17 | 2026-12-13T15:11:18Z | 2026-12-13T15:11:19Z | 33 |
| run.T-type-time.20261213T154432Z.f1ba | 2026-12-13T15:44:33Z | 2026-12-13T15:44:34Z | 33 |
| run.T-type-time.20261213T154435Z.17a2 | 2026-12-13T15:44:37Z | 2026-12-13T15:44:37Z | 33 |
| run.T-type-time.20261214T053713Z.2d14 | 2026-12-14T05:37:15Z | 2026-12-14T05:37:16Z | 33 |
| run.T-type-time.20261214T053717Z.fd07 | 2026-12-14T05:37:18Z | 2026-12-14T05:37:19Z | 33 |
| run.T-type-time.20261214T153252Z.81c6 | 2026-12-14T15:32:53Z | 2026-12-14T15:32:54Z | 33 |
| run.T-type-time.20261214T153255Z.4fb9 | 2026-12-14T15:32:57Z | 2026-12-14T15:32:58Z | 33 |
| run.T-type-time.20261215T024715Z.373f | 2026-12-15T02:47:17Z | 2026-12-15T02:47:18Z | 33 |
| run.T-type-time.20261215T024719Z.b891 | 2026-12-15T02:47:20Z | 2026-12-15T02:47:21Z | 33 |
