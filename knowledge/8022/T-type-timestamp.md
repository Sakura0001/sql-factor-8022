# T-type-timestamp · TIMESTAMP（datetime）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：TIMESTAMP
- **别名/同义词**：TIMESTAMP
- **存储**：{"value": "4 + fsp", "source": "manual"}
- **取值范围**：{"min": "1970-01-01 00:00:01", "max": "2038-01-19 03:14:07", "source": "manual"}
- **参数**：[{"name": "fsp", "meaning": "小数秒位数", "valid": [0, 6], "default": 0}]
- **修饰符**：NOT NULL、DEFAULT、ON UPDATE CURRENT_TIMESTAMP
- **字符集适用**：False
- **回读表达式**：`b`
- **备注**：按 UTC 存储，读写按会话 time_zone 转换
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/date-and-time-types.html（取值范围、存储字节与 fsp 0..6）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| TIMESTAMP | accept | {"data_type": "timestamp", "column_type": "timestamp", "datetime_precision": 0} |  |
| TIMESTAMP(6) | accept | {"data_type": "timestamp", "column_type": "timestamp(6)", "datetime_precision": 6} |  |
| TIMESTAMP(7) | reject | — | fsp 上限 6 |
| TIMESTAMP NOT NULL | accept | {"data_type": "timestamp", "is_nullable": "NO"} |  |

### 对象上下文适用性（计划中的上下文与实测终态）

| 上下文 | 说明 | 预期 | 实测终态 | 实测结果 | 依据 |
|---|---|---|---|---|---|
| generated-virtual-target | 作为 VIRTUAL 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-stored-target | 作为 STORED 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-source | 作为生成列表达式的来源列 | accept | as_expected | success | 手册：生成列表达式可引用同表的其他列 |
| index-plain | 普通二级索引 | accept | as_expected | success | 手册：该类型可直接作为索引列 |
| index-prefix | 带前缀长度的索引 | either | observed | success | 前缀长度只适用于字符串与二进制列；其他类型的行为按观察记录 |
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
| min | '1970-01-01 00:00:01' | strict | accept | "1970-01-01 00:00:01" | 手册：下界 |
| max | '2038-01-19 03:14:07' | strict | accept | "2038-01-19 03:14:07" | 手册：上界（含 6 位小数时需 fsp=6） |
| max-fsp0 | '2038-01-19 03:14:07' | strict | accept | "2038-01-19 03:14:07" | fsp=0 时的上界 |
| below-min | '1970-01-01 00:00:00' | strict | reject（errno 1292） | — | 手册下界被强制，越界报 1292 |
| above-max | '2038-01-19 03:14:08' | strict | reject（errno 1292） | — |  |
| normal | '2020-01-01 10:00:00' | strict | accept | "2020-01-01 10:00:00" |  |
| date-only | '2020-01-01' | strict | accept | "2020-01-01 00:00:00" | 仅日期时时间部分补 00:00:00 |
| fraction | '2020-01-01 10:00:00.123456' | strict | accept | "2020-01-01 10:00:00.123456" |  |
| null | NULL | strict | accept | — |  |
| invalid-second | '2020-01-01 10:00:60' | strict | reject（errno 1292） | — | 秒数越界报 1292 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-timestamp.compare | TIMESTAMP 比较与排序 | none | 1 | `order-datetime` | TIMESTAMP 的比较与排序 |
| fac.T-type-timestamp.context | TIMESTAMP 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | TIMESTAMP 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-timestamp.declaration | TIMESTAMP 声明形式 | none | 4 | `bare`, `fsp6`, `fsp7`, `not-null` | TIMESTAMP 列的声明写法 |
| fac.T-type-timestamp.special | TIMESTAMP 特有行为 | none | 1 | `timezone-conversion` | TIMESTAMP 的类型特有行为 |
| fac.T-type-timestamp.value | TIMESTAMP 写入值 | none | 10 | `above-max`*, `below-min`*, `date-only`, `fraction`, `invalid-second`, `max`*, `max-fsp0`*, `min`*, `normal`, `null`* | 写入 TIMESTAMP 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-timestamp.above-max-strict | 向 TIMESTAMP 写入超过上界的 '2038-01-19 03:14:08'，在严格模式下被拒绝并报 1292。 | type=TIMESTAMP；declaration=TIMESTAMP（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='2038-01-19 03:14:08' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 1 | 支持 1 | `cas.T-type-timestamp.value-boundary.0009.s02` |
| clm.T-type-timestamp.context-auto-increment | 声明 b TIMESTAMP NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=TIMESTAMP；context=AUTO_INCREMENT；declaration=TIMESTAMP NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 1 | 支持 1 | `cas.T-type-timestamp.context-auto-increment.0026.s01` |
| clm.T-type-timestamp.context-default-and-key | TIMESTAMP 列可使用 DEFAULT 字面量：CREATE TABLE t (b TIMESTAMP DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 1 | 支持 1 | `cas.T-type-timestamp.context-default-literal.0023.s01` |
| clm.T-type-timestamp.context-foreign-key | TIMESTAMP 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.context-foreign-key.0027.s01`, `cas.T-type-timestamp.context-foreign-key.0027.s02` |
| clm.T-type-timestamp.context-generated-columns | TIMESTAMP 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-timestamp.20261215T024729Z.27a6` | 3 | 9 | 支持 9 | `cas.T-type-timestamp.context-generated-source.0019.s01`, `cas.T-type-timestamp.context-generated-source.0019.s02`, `cas.T-type-timestamp.context-generated-source.0019.s03` |
| clm.T-type-timestamp.context-index-plain | TIMESTAMP 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 3 | 支持 3 | `cas.T-type-timestamp.context-index-plain.0020.s01`, `cas.T-type-timestamp.context-index-plain.0020.s02`, `cas.T-type-timestamp.context-index-plain.0020.s03` |
| clm.T-type-timestamp.context-index-unique | TIMESTAMP 列可作为唯一索引列：CREATE TABLE t (b TIMESTAMP, UNIQUE KEY u(b)) 声明被接受。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 1 | 支持 1 | `cas.T-type-timestamp.context-index-unique.0022.s01` |
| clm.T-type-timestamp.context-partition-key | TIMESTAMP 列可作为 KEY 分区键：CREATE TABLE t (b TIMESTAMP) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 1 | 支持 1 | `cas.T-type-timestamp.context-partition-key.0028.s01` |
| clm.T-type-timestamp.context-prepare-binding | TIMESTAMP 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 3 | 支持 3 | `cas.T-type-timestamp.context-prepare-binding.0033.s02`, `cas.T-type-timestamp.context-prepare-binding.0033.s04`, `cas.T-type-timestamp.context-prepare-binding.0033.s05` |
| clm.T-type-timestamp.context-primary-key | TIMESTAMP 列可作为主键：CREATE TABLE t (b TIMESTAMP NOT NULL PRIMARY KEY) 声明被接受。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 1 | 支持 1 | `cas.T-type-timestamp.context-primary-key.0025.s01` |
| clm.T-type-timestamp.context-routine-parameter | TIMESTAMP 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 1 | 支持 1 | `cas.T-type-timestamp.context-routine-parameter.0032.s01` |
| clm.T-type-timestamp.context-temporary-table | TIMESTAMP 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 3 | 支持 3 | `cas.T-type-timestamp.context-temporary-table.0031.s01`, `cas.T-type-timestamp.context-temporary-table.0031.s02`, `cas.T-type-timestamp.context-temporary-table.0031.s03` |
| clm.T-type-timestamp.context-trigger-new | TIMESTAMP 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 3 | 支持 3 | `cas.T-type-timestamp.context-trigger-new-old.0029.s02`, `cas.T-type-timestamp.context-trigger-new-old.0029.s03`, `cas.T-type-timestamp.context-trigger-new-old.0029.s04` |
| clm.T-type-timestamp.context-view-column | TIMESTAMP 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=TIMESTAMP；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.context-view-column.0030.s01`, `cas.T-type-timestamp.context-view-column.0030.s02` |
| clm.T-type-timestamp.date-only-fills-midnight | 向 TIMESTAMP 写入仅日期 '2020-01-01' 时，时间部分补为 00:00:00，回读为 2020-01-01 00:00:00。 | type=TIMESTAMP；declaration=TIMESTAMP（可空）；sql_mode=strict；input='2020-01-01' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.value-boundary.0011.s02`, `cas.T-type-timestamp.value-boundary.0011.s03` |
| clm.T-type-timestamp.declaration-forms | TIMESTAMP 在 8.0.22 上可声明为 TIMESTAMP 与 TIMESTAMP(6)：建表都被接受；information_schema 中 DATA_TYPE 为 timestamp，COLUMN_TYPE 分别为 timestamp 与 timestamp(6)（DATETIME_PRECISION 为 0 与 6）；TIMESTAMP(7) 被拒绝。 | type=TIMESTAMP；declarations=TIMESTAMP / TIMESTAMP(6) / TIMESTAMP(7)；sql_mode=instance-default | `run.T-type-timestamp.20261215T024729Z.27a6` | 3 | 5 | 支持 5 | `cas.T-type-timestamp.declaration.0001.s01`, `cas.T-type-timestamp.declaration.0001.s02`, `cas.T-type-timestamp.declaration.0002.s01` |
| clm.T-type-timestamp.fraction-and-date-only | TIMESTAMP(6) 可保存并回读 6 位小数：写入 '2020-01-01 10:00:00.123456' 回读为 2020-01-01 10:00:00.123456。 | type=TIMESTAMP(6)；declaration=TIMESTAMP(6)（可空）；sql_mode=strict；input='2020-01-01 10:00:00.123456' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.value-boundary.0012.s02`, `cas.T-type-timestamp.value-boundary.0012.s03` |
| clm.T-type-timestamp.invalid-second-strict | TIMESTAMP 列在严格模式下写入秒值为 60 的 '2020-01-01 10:00:60' 被拒绝：步骤 s02 的判据为 error_class=invalid_datetime（实测错误号 1292），被拒绝后表保持为空。 | type=TIMESTAMP；declaration=TIMESTAMP（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='2020-01-01 10:00:60' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.value-boundary.0014.s02`, `cas.T-type-timestamp.value-boundary.0014.s03` |
| clm.T-type-timestamp.lower-bound-enforced | TIMESTAMP 的下界被强制：向 TIMESTAMP 列写入 '1970-01-01 00:00:00' 在严格模式下被拒绝并报 1292，被拒绝后表中不产生该行。 | type=TIMESTAMP；declaration=TIMESTAMP（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='1970-01-01 00:00:00' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.value-boundary.0008.s02`, `cas.T-type-timestamp.value-boundary.0008.s03` |
| clm.T-type-timestamp.normal-write | TIMESTAMP 列在严格模式下写入 '2020-01-01 10:00:00' 成功（语句未报错），回读为 2020-01-01 10:00:00。 | type=TIMESTAMP；declaration=TIMESTAMP（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='2020-01-01 10:00:00'；session_time_zone=+00:00（实例默认 @@time_zone，用例未改时区） | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.value-boundary.0010.s02`, `cas.T-type-timestamp.value-boundary.0010.s03` |
| clm.T-type-timestamp.not-null-declaration | TIMESTAMP NOT NULL 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 timestamp、IS_NULLABLE 为 NO。 | type=TIMESTAMP NOT NULL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.declaration.0004.s01`, `cas.T-type-timestamp.declaration.0004.s02` |
| clm.T-type-timestamp.null-order | TIMESTAMP 列升序排序（ORDER BY b, id）时 NULL 排在最前，其余按日期时间先后排列（1970-01-01 00:00:01 < 2020-01-01 10:00:00 < 2038-01-19 03:14:07），返回 id 1、3、4、2。 | type=TIMESTAMP；declaration=TIMESTAMP（可空）；order=ORDER BY b, id；sql_mode=instance-default；inputs=NULL / '2038-01-19 03:14:07' / '1970-01-01 00:00:01' / '2020-01-01 10:00:00' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.compare.0015.s02`, `cas.T-type-timestamp.compare.0015.s03` |
| clm.T-type-timestamp.range | TIMESTAMP 的手册下界 1970-01-01 00:00:01 与上界 2038-01-19 03:14:07 均可写入，并原样回读为同样的值。 | type=TIMESTAMP；declarations=TIMESTAMP（下界）/ TIMESTAMP（上界）；sql_mode=strict；inputs='1970-01-01 00:00:01' / '2038-01-19 03:14:07' | `run.T-type-timestamp.20261215T024729Z.27a6` | 2 | 4 | 支持 4 | `cas.T-type-timestamp.value-boundary.0005.s02`, `cas.T-type-timestamp.value-boundary.0005.s03`, `cas.T-type-timestamp.value-boundary.0006.s02` |
| clm.T-type-timestamp.timezone-conversion | TIMESTAMP 列的读写按会话 time_zone 换算：会话 time_zone 为 +08:00 时写入 '2020-01-01 10:00:00' 并回读为 2020-01-01 10:00:00；同一行在会话 time_zone 改为 +00:00 后回读为 2020-01-01 02:00:00（相差 8 小时）。 | type=TIMESTAMP；declaration=TIMESTAMP（可空）；sql_mode=instance-default；session_time_zone=+08:00（写入与首次回读）→ +00:00（第二次回读）；input='2020-01-01 10:00:00' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 5 | 准备 1、支持 4 | `cas.T-type-timestamp.special-timezone-conversion.0016.s02`, `cas.T-type-timestamp.special-timezone-conversion.0016.s03`, `cas.T-type-timestamp.special-timezone-conversion.0016.s04` |
| clm.T-type-timestamp.upper-bound-fsp0 | 在 fsp=0 的 TIMESTAMP 列上，手册上界的整秒部分 2038-01-19 03:14:07 可写入并原样回读。 | type=TIMESTAMP；declaration=TIMESTAMP（fsp=0，可空）；sql_mode=strict；input='2038-01-19 03:14:07' | `run.T-type-timestamp.20261215T024729Z.27a6` | 1 | 2 | 支持 2 | `cas.T-type-timestamp.value-boundary.0007.s02`, `cas.T-type-timestamp.value-boundary.0007.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-timestamp.above-max-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0009` | `cas.T-type-timestamp.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('2038-01-19 03:14:08') | {"error_class": "invalid_datetime"} | {"errno": 1292, "message": "Incorrect datetime value: '2038-01-19 03:14:08' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1292, "Incorrec | match | 支持 |

#### `clm.T-type-timestamp.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-auto-increment.0026` | `cas.T-type-timestamp.context-auto-increment.0026.s01` | define | CREATE TABLE t (b TIMESTAMP NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-timestamp.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-default-literal.0023` | `cas.T-type-timestamp.context-default-literal.0023.s01` | define | CREATE TABLE t (b TIMESTAMP DEFAULT '1970-01-01 00:00:01') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-foreign-key.0027` | `cas.T-type-timestamp.context-foreign-key.0027.s01` | define | CREATE TABLE p (b TIMESTAMP NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-foreign-key.0027` | `cas.T-type-timestamp.context-foreign-key.0027.s02` | define | CREATE TABLE t (b TIMESTAMP, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-generated-source.0019` | `cas.T-type-timestamp.context-generated-source.0019.s01` | define | CREATE TABLE t (b TIMESTAMP, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-source.0019` | `cas.T-type-timestamp.context-generated-source.0019.s02` | write | INSERT INTO t(b) VALUES ('1970-01-01 00:00:01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-source.0019` | `cas.T-type-timestamp.context-generated-source.0019.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-stored-target.0018` | `cas.T-type-timestamp.context-generated-stored-target.0018.s01` | define | CREATE TABLE t (b TIMESTAMP, g TIMESTAMP GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-stored-target.0018` | `cas.T-type-timestamp.context-generated-stored-target.0018.s02` | write | INSERT INTO t(b) VALUES ('1970-01-01 00:00:01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-stored-target.0018` | `cas.T-type-timestamp.context-generated-stored-target.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-virtual-target.0017` | `cas.T-type-timestamp.context-generated-virtual-target.0017.s01` | define | CREATE TABLE t (b TIMESTAMP, g TIMESTAMP GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-virtual-target.0017` | `cas.T-type-timestamp.context-generated-virtual-target.0017.s02` | write | INSERT INTO t(b) VALUES ('1970-01-01 00:00:01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-generated-virtual-target.0017` | `cas.T-type-timestamp.context-generated-virtual-target.0017.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-index-plain.0020` | `cas.T-type-timestamp.context-index-plain.0020.s01` | define | CREATE TABLE t (b TIMESTAMP, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-index-plain.0020` | `cas.T-type-timestamp.context-index-plain.0020.s02` | write | INSERT INTO t(b) VALUES ('1970-01-01 00:00:01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-index-plain.0020` | `cas.T-type-timestamp.context-index-plain.0020.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-index-unique.0022` | `cas.T-type-timestamp.context-index-unique.0022.s01` | define | CREATE TABLE t (b TIMESTAMP, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-partition-key.0028` | `cas.T-type-timestamp.context-partition-key.0028.s01` | define | CREATE TABLE t (b TIMESTAMP) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-prepare-binding.0033` | `cas.T-type-timestamp.context-prepare-binding.0033.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-prepare-binding.0033` | `cas.T-type-timestamp.context-prepare-binding.0033.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-prepare-binding.0033` | `cas.T-type-timestamp.context-prepare-binding.0033.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-primary-key.0025` | `cas.T-type-timestamp.context-primary-key.0025.s01` | define | CREATE TABLE t (b TIMESTAMP NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-routine-parameter.0032` | `cas.T-type-timestamp.context-routine-parameter.0032.s01` | define | CREATE PROCEDURE p(IN x TIMESTAMP) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-temporary-table.0031` | `cas.T-type-timestamp.context-temporary-table.0031.s01` | define | CREATE TEMPORARY TABLE tt (b TIMESTAMP) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-temporary-table.0031` | `cas.T-type-timestamp.context-temporary-table.0031.s02` | write | INSERT INTO tt VALUES ('1970-01-01 00:00:01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-temporary-table.0031` | `cas.T-type-timestamp.context-temporary-table.0031.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-trigger-new-old.0029` | `cas.T-type-timestamp.context-trigger-new-old.0029.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-trigger-new-old.0029` | `cas.T-type-timestamp.context-trigger-new-old.0029.s03` | write | INSERT INTO t(b) VALUES ('1970-01-01 00:00:01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-trigger-new-old.0029` | `cas.T-type-timestamp.context-trigger-new-old.0029.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.context-view-column.0030` | `cas.T-type-timestamp.context-view-column.0030.s01` | define | CREATE TABLE t (b TIMESTAMP) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.context-view-column.0030` | `cas.T-type-timestamp.context-view-column.0030.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.date-only-fills-midnight`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0011` | `cas.T-type-timestamp.value-boundary.0011.s02` | write | INSERT INTO t VALUES ('2020-01-01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0011` | `cas.T-type-timestamp.value-boundary.0011.s03` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "2020-01-01 00:00:00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "2020-01-01 00:00:00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.declaration.0001` | `cas.T-type-timestamp.declaration.0001.s01` | define | CREATE TABLE t (b TIMESTAMP) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.declaration.0001` | `cas.T-type-timestamp.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "timestamp"}, {"t": "str", "v": "timestamp"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "timestamp"}, {"t": "str", "v": "timestamp"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": " | match | 支持 |
| `cas.T-type-timestamp.declaration.0002` | `cas.T-type-timestamp.declaration.0002.s01` | define | CREATE TABLE t (b TIMESTAMP(6)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.declaration.0002` | `cas.T-type-timestamp.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "timestamp"}, {"t": "str", "v": "timestamp(6)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "timestamp"}, {"t": "str", "v": "timestamp(6)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t" | match | 支持 |
| `cas.T-type-timestamp.declaration.0003` | `cas.T-type-timestamp.declaration.0003.s01` | define | CREATE TABLE t (b TIMESTAMP(7)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "precision_too_big"} | {"errno": 1426, "message": "Too-big precision 7 specified for 'b'. Maximum is 6.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1426, "Too-big precision 7 specifi | match | 支持 |

#### `clm.T-type-timestamp.fraction-and-date-only`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0012` | `cas.T-type-timestamp.value-boundary.0012.s02` | write | INSERT INTO t VALUES ('2020-01-01 10:00:00.123456') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0012` | `cas.T-type-timestamp.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "2020-01-01 10:00:00.123456"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "2020-01-01 10:00:00.123456"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.invalid-second-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0014` | `cas.T-type-timestamp.value-boundary.0014.s02` | write | INSERT INTO t VALUES ('2020-01-01 10:00:60') | {"error_class": "invalid_datetime"} | {"errno": 1292, "message": "Incorrect datetime value: '2020-01-01 10:00:60' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1292, "Incorrec | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0014` | `cas.T-type-timestamp.value-boundary.0014.s03` | read | SELECT b FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.lower-bound-enforced`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0008` | `cas.T-type-timestamp.value-boundary.0008.s02` | write | INSERT INTO t VALUES ('1970-01-01 00:00:00') | {"errno": 1292} | {"errno": 1292, "message": "Incorrect datetime value: '1970-01-01 00:00:00' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1292, "Incorrec | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0008` | `cas.T-type-timestamp.value-boundary.0008.s03` | read | SELECT b FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.normal-write`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0010` | `cas.T-type-timestamp.value-boundary.0010.s02` | write | INSERT INTO t VALUES ('2020-01-01 10:00:00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0010` | `cas.T-type-timestamp.value-boundary.0010.s03` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "2020-01-01 10:00:00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "2020-01-01 10:00:00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.not-null-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.declaration.0004` | `cas.T-type-timestamp.declaration.0004.s01` | define | CREATE TABLE t (b TIMESTAMP NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.declaration.0004` | `cas.T-type-timestamp.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "timestamp"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "a | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "timestamp"}, {"t": "str", "v": "timestamp"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "n | match | 支持 |

#### `clm.T-type-timestamp.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.compare.0015` | `cas.T-type-timestamp.compare.0015.s02` | write | INSERT INTO t VALUES (1, NULL), (2, '2038-01-19 03:14:07'), (3, '1970-01-01 00:00:01'), (4, '2020-01-01 10:00:00') | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.compare.0015` | `cas.T-type-timestamp.compare.0015.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0005` | `cas.T-type-timestamp.value-boundary.0005.s02` | write | INSERT INTO t VALUES ('1970-01-01 00:00:01') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0005` | `cas.T-type-timestamp.value-boundary.0005.s03` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "1970-01-01 00:00:01"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "1970-01-01 00:00:01"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0006` | `cas.T-type-timestamp.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('2038-01-19 03:14:07') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0006` | `cas.T-type-timestamp.value-boundary.0006.s03` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "2038-01-19 03:14:07"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "2038-01-19 03:14:07"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.timezone-conversion`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.special-timezone-conversion.0016` | `cas.T-type-timestamp.special-timezone-conversion.0016.s02` | write | SET SESSION time_zone = '+08:00' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-timestamp.special-timezone-conversion.0016` | `cas.T-type-timestamp.special-timezone-conversion.0016.s03` | write | INSERT INTO t VALUES ('2020-01-01 10:00:00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.special-timezone-conversion.0016` | `cas.T-type-timestamp.special-timezone-conversion.0016.s04` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "2020-01-01 10:00:00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "2020-01-01 10:00:00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.special-timezone-conversion.0016` | `cas.T-type-timestamp.special-timezone-conversion.0016.s05` | write | SET SESSION time_zone = '+00:00' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.special-timezone-conversion.0016` | `cas.T-type-timestamp.special-timezone-conversion.0016.s06` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "2020-01-01 02:00:00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "2020-01-01 02:00:00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-timestamp.upper-bound-fsp0`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-timestamp.value-boundary.0007` | `cas.T-type-timestamp.value-boundary.0007.s02` | write | INSERT INTO t VALUES ('2038-01-19 03:14:07') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-timestamp.value-boundary.0007` | `cas.T-type-timestamp.value-boundary.0007.s03` | read | SELECT b FROM t | {"rows": [[{"t": "datetime", "v": "2038-01-19 03:14:07"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "datetime", "v": "2038-01-19 03:14:07"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-timestamp.context-observed | TIMESTAMP 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=TIMESTAMP；contexts=default-expression / index-prefix | `run.T-type-timestamp.20261215T024729Z.27a6` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-timestamp.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-timestamp.context-default-expression.0024 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-timestamp.context-index-prefix.0021 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-timestamp.value-boundary.0013 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-timestamp
python3 -m lab.mysql8022.run --package T-type-timestamp
python3 -m tools.compare_runs --package T-type-timestamp
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-timestamp.20261213T142827Z.953b | 2026-12-13T14:28:29Z | 2026-12-13T14:28:30Z | 33 |
| run.T-type-timestamp.20261213T143049Z.f530 | 2026-12-13T14:30:50Z | 2026-12-13T14:30:51Z | 33 |
| run.T-type-timestamp.20261213T151120Z.f29e | 2026-12-13T15:11:22Z | 2026-12-13T15:11:22Z | 33 |
| run.T-type-timestamp.20261213T154442Z.8a4c | 2026-12-13T15:44:43Z | 2026-12-13T15:44:44Z | 33 |
| run.T-type-timestamp.20261213T154445Z.f8fb | 2026-12-13T15:44:47Z | 2026-12-13T15:44:48Z | 33 |
| run.T-type-timestamp.20261214T053724Z.9cd9 | 2026-12-14T05:37:25Z | 2026-12-14T05:37:26Z | 33 |
| run.T-type-timestamp.20261214T053727Z.9f27 | 2026-12-14T05:52:35Z | 2026-12-14T05:52:36Z | 33 |
| run.T-type-timestamp.20261214T153302Z.cbbb | 2026-12-14T15:33:04Z | 2026-12-14T15:33:04Z | 33 |
| run.T-type-timestamp.20261214T153305Z.7f3e | 2026-12-14T15:33:07Z | 2026-12-14T15:33:08Z | 33 |
| run.T-type-timestamp.20261215T024725Z.6c46 | 2026-12-15T02:47:27Z | 2026-12-15T02:47:28Z | 33 |
| run.T-type-timestamp.20261215T024729Z.27a6 | 2026-12-15T02:47:30Z | 2026-12-15T02:47:31Z | 33 |
