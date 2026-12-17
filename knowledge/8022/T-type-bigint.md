# T-type-bigint · BIGINT（numeric-integer）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：BIGINT
- **别名/同义词**：BIGINT
- **存储**：{"value": 8, "source": "manual"}
- **取值范围**：{"signed": [-9223372036854775808, 9223372036854775807], "unsigned": [0, 18446744073709551615], "source": "manual"}
- **参数**：[{"name": "M", "meaning": "显示宽度（8.0.17 起弃用）", "valid": [0, 255], "default": null}]
- **修饰符**：UNSIGNED、ZEROFILL、NOT NULL、DEFAULT、AUTO_INCREMENT
- **字符集适用**：False
- **回读表达式**：`b`
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/integer-types.html（取值范围与存储字节；8.0 手册跨补丁更新，仅作候选来源）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| BIGINT | accept | {"data_type": "bigint", "column_type": "bigint", "is_nullable": "YES", "numeric_precision": 19, "numeric_scale": 0} | 手册：默认有符号；NUMERIC_PRECISION 等于有符号最大值的十进制位数 |
| BIGINT UNSIGNED | accept | {"data_type": "bigint", "column_type": "bigint unsigned", "is_nullable": "YES"} | 手册：UNSIGNED 使下界为 0 |
| BIGINT(20) | accept | {"data_type": "bigint", "column_type": "bigint"} | 8.0.17 起显示宽度弃用，COLUMN_TYPE 不再显示宽度 |
| BIGINT NOT NULL | accept | {"data_type": "bigint", "is_nullable": "NO"} | NOT NULL 改变 IS_NULLABLE |
| BIGINT(20) ZEROFILL | accept | {"data_type": "bigint"} | ZEROFILL 隐含 UNSIGNED；COLUMN_TYPE 形式按观察记录 |
| BIGINT(999) | reject | — | 显示宽度上限 255 |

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
| auto-increment | AUTO_INCREMENT | accept | as_expected | success | MySQL 8.0 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，且自增列必须定义为键；浮点自 8.0.17 起弃用（浮点见另一分支） |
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
| min | -9223372036854775808 | strict | accept | -9223372036854775808 | 手册：有符号下界 |
| max | 9223372036854775807 | strict | accept | 9223372036854775807 | 手册：有符号上界 |
| below-min-strict | -9223372036854775809 | strict | reject（errno 1264） | — | 严格模式越界报 1264 Out of range value |
| below-min-loose | -9223372036854775809 | loose | accept | -9223372036854775808 | 非严格模式截断到边界并告警 |
| above-max-strict | 9223372036854775808 | strict | reject（errno 1264） | — | 严格模式越界报 1264 |
| above-max-loose | 9223372036854775808 | loose | accept | 9223372036854775807 | 非严格模式截断到边界并告警 |
| zero | 0 | strict | accept | 0 |  |
| negative-zero | -0 | strict | accept | 0 |  |
| null | NULL | strict | accept | — |  |
| text-numeric | '12' | strict | accept | 12 | 文本按隐式转换写入 |
| text-prefix-strict | '12abc' | strict | either | — | 前缀数字加非法尾部的严格模式行为按观察记录 |
| text-prefix-loose | '12abc' | loose | either | — | 前缀数字加非法尾部的非严格模式行为按观察记录 |
| text-invalid-strict | 'abc' | strict | reject（errno 1366） | — | 严格模式非法整数报 1366 |
| text-invalid-loose | 'abc' | loose | accept | 0 | 非严格模式写入 0 并告警 |
| decimal-input | 1.5 | strict | either | — | 小数写入整数列的行为按观察记录 |
| unsigned-max | 18446744073709551615 | strict | accept | 18446744073709551615 | 手册：无符号上界 |
| unsigned-min | 0 | strict | accept | 0 |  |
| unsigned-below-min | -1 | strict | reject（errno 1264） | — | 无符号下界为 0 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-bigint.compare | BIGINT 比较与排序 | none | 1 | `order-with-null` | BIGINT 的比较与排序 |
| fac.T-type-bigint.context | BIGINT 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | BIGINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-bigint.conversion | BIGINT 隐式转换 | none | 1 | `text-to-int-loose` | 写入 BIGINT 时的隐式转换 |
| fac.T-type-bigint.declaration | BIGINT 声明形式 | none | 6 | `bare`, `display-width`, `not-null`, `unsigned`, `width-too-large`, `zerofill` | BIGINT 列的声明写法 |
| fac.T-type-bigint.value | BIGINT 写入值 | none | 18 | `above-max-loose`*, `above-max-strict`*, `below-min-loose`*, `below-min-strict`*, `decimal-input`, `max`*, `min`*, `negative-zero`, `null`*, `text-invalid-loose`, `text-invalid-strict`, `text-numeric` … 共 18 个 | 写入 BIGINT 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-bigint.context-auto-increment | BIGINT 列可以声明 AUTO_INCREMENT：CREATE TABLE t (b BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC 在 8.0.22 上被接受（无错误）。本结论只覆盖声明本身，不涉及自增取值、索引或约束行为。 | type=BIGINT；context=AUTO_INCREMENT；declaration=BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.context-auto-increment.0036.s01` |
| clm.T-type-bigint.context-default-and-key | BIGINT 列可使用 DEFAULT 字面量：CREATE TABLE t (b BIGINT DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.context-default-literal.0033.s01` |
| clm.T-type-bigint.context-foreign-key | BIGINT 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 2 | 支持 2 | `cas.T-type-bigint.context-foreign-key.0037.s01`, `cas.T-type-bigint.context-foreign-key.0037.s02` |
| clm.T-type-bigint.context-generated-columns | BIGINT 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-bigint.20261215T024159Z.c96f` | 3 | 9 | 支持 9 | `cas.T-type-bigint.context-generated-source.0029.s01`, `cas.T-type-bigint.context-generated-source.0029.s02`, `cas.T-type-bigint.context-generated-source.0029.s03` |
| clm.T-type-bigint.context-index-plain | BIGINT 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 3 | 支持 3 | `cas.T-type-bigint.context-index-plain.0030.s01`, `cas.T-type-bigint.context-index-plain.0030.s02`, `cas.T-type-bigint.context-index-plain.0030.s03` |
| clm.T-type-bigint.context-index-unique | BIGINT 列可作为唯一索引列：CREATE TABLE t (b BIGINT, UNIQUE KEY u(b)) 声明被接受。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.context-index-unique.0032.s01` |
| clm.T-type-bigint.context-partition-key | BIGINT 列可作为 KEY 分区键：CREATE TABLE t (b BIGINT) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.context-partition-key.0038.s01` |
| clm.T-type-bigint.context-prepare-binding | BIGINT 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 3 | 支持 3 | `cas.T-type-bigint.context-prepare-binding.0043.s02`, `cas.T-type-bigint.context-prepare-binding.0043.s04`, `cas.T-type-bigint.context-prepare-binding.0043.s05` |
| clm.T-type-bigint.context-primary-key | BIGINT 列可作为主键：CREATE TABLE t (b BIGINT NOT NULL PRIMARY KEY) 声明被接受。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.context-primary-key.0035.s01` |
| clm.T-type-bigint.context-routine-parameter | BIGINT 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.context-routine-parameter.0042.s01` |
| clm.T-type-bigint.context-temporary-table | BIGINT 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 3 | 支持 3 | `cas.T-type-bigint.context-temporary-table.0041.s01`, `cas.T-type-bigint.context-temporary-table.0041.s02`, `cas.T-type-bigint.context-temporary-table.0041.s03` |
| clm.T-type-bigint.context-trigger-new | BIGINT 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 3 | 支持 3 | `cas.T-type-bigint.context-trigger-new-old.0039.s02`, `cas.T-type-bigint.context-trigger-new-old.0039.s03`, `cas.T-type-bigint.context-trigger-new-old.0039.s04` |
| clm.T-type-bigint.context-view-column | BIGINT 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=BIGINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 2 | 支持 2 | `cas.T-type-bigint.context-view-column.0040.s01`, `cas.T-type-bigint.context-view-column.0040.s02` |
| clm.T-type-bigint.declaration-forms | BIGINT 在 8.0.22 上可声明为裸类型、UNSIGNED、显示宽度与 NOT NULL：四种声明的建表都被接受；information_schema 中 DATA_TYPE 均为 bigint，BIGINT(20) 的 COLUMN_TYPE 为 bigint（不含显示宽度），UNSIGNED 形式的 COLUMN_TYPE 为 bigint unsigned，NOT NULL 形式的 IS_NULLABLE 为 NO。 | type=BIGINT；declarations=bare / unsigned / display-width / not-null；sql_mode=instance-default | `run.T-type-bigint.20261215T024159Z.c96f` | 4 | 8 | 支持 8 | `cas.T-type-bigint.declaration.0001.s01`, `cas.T-type-bigint.declaration.0001.s02`, `cas.T-type-bigint.declaration.0002.s01` |
| clm.T-type-bigint.display-width-too-large | BIGINT(999) 的建表在 8.0.22 上被拒绝：步骤 s01 的独立判据为 error_class=display_width（实测错误号 1439）。 | type=BIGINT(999)；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.declaration.0006.s01` |
| clm.T-type-bigint.invalid-text | 向 BIGINT 写入非数字文本 'abc'，在严格模式下被拒绝并报 1366。 | type=BIGINT；declaration=裸类型（默认有符号，可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='abc' | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.value-boundary.0019.s02` |
| clm.T-type-bigint.invalid-text-nonstrict | 在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下向 BIGINT 写入非数字文本 'abc'：语句成功并产生 1366 警告，列中实际保存的是 0。 | type=BIGINT；declaration=裸类型（默认有符号，可空）；sql_mode=NO_ENGINE_SUBSTITUTION；input='abc' | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 2 | 支持 2 | `cas.T-type-bigint.value-boundary.0020.s02`, `cas.T-type-bigint.value-boundary.0020.s03` |
| clm.T-type-bigint.null-order | BIGINT 升序排序（ORDER BY b, id）时 NULL 排在所有非 NULL 值之前，非 NULL 值按数值升序排列（-9223372036854775808 < 0 < 9223372036854775807）。 | type=BIGINT；declaration=裸类型 BIGINT（可空）；order=ORDER BY b, id；inputs=NULL / -9223372036854775808 / 0 / 9223372036854775807 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 2 | 支持 2 | `cas.T-type-bigint.compare.0025.s02`, `cas.T-type-bigint.compare.0025.s03` |
| clm.T-type-bigint.signed-out-of-range-nonstrict | 在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下向 BIGINT 写入越界值 -9223372036854775809、9223372036854775808：语句成功并产生 1264 警告，列中实际保存的是边界值 -9223372036854775808、9223372036854775807。 | type=BIGINT；declaration=裸类型（默认有符号，可空）；sql_mode=NO_ENGINE_SUBSTITUTION；inputs=-9223372036854775809 / 9223372036854775808 | `run.T-type-bigint.20261215T024159Z.c96f` | 2 | 4 | 支持 4 | `cas.T-type-bigint.value-boundary.0010.s02`, `cas.T-type-bigint.value-boundary.0010.s03`, `cas.T-type-bigint.value-boundary.0012.s02` |
| clm.T-type-bigint.signed-out-of-range-strict | 向 BIGINT 写入越过有符号边界 -9223372036854775808..9223372036854775807 的值（-9223372036854775809、9223372036854775808），在严格模式下被拒绝并报 1264。 | type=BIGINT；declaration=裸类型（默认有符号，可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs=-9223372036854775809 / 9223372036854775808 | `run.T-type-bigint.20261215T024159Z.c96f` | 2 | 2 | 支持 2 | `cas.T-type-bigint.value-boundary.0009.s02`, `cas.T-type-bigint.value-boundary.0011.s02` |
| clm.T-type-bigint.signed-range | BIGINT 的手册有符号下界 -9223372036854775808 与上界 9223372036854775807 均可写入，并原样回读为同样的整数。 | type=BIGINT；declaration=裸类型（默认有符号，可空）；sql_mode=strict；inputs=-9223372036854775808 / 9223372036854775807 | `run.T-type-bigint.20261215T024159Z.c96f` | 2 | 4 | 支持 4 | `cas.T-type-bigint.value-boundary.0007.s02`, `cas.T-type-bigint.value-boundary.0007.s03`, `cas.T-type-bigint.value-boundary.0008.s02` |
| clm.T-type-bigint.text-numeric-write | 严格模式下向 BIGINT 写入数字文本 '12' 成功（语句未报错），回读为整数 12。 | type=BIGINT；declaration=裸类型 BIGINT（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='12' | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 2 | 支持 2 | `cas.T-type-bigint.value-boundary.0016.s02`, `cas.T-type-bigint.value-boundary.0016.s03` |
| clm.T-type-bigint.unsigned-below-min-strict | 向 BIGINT UNSIGNED 写入低于下界 0 的值（-1），在严格模式下被拒绝并报 1264。 | type=BIGINT UNSIGNED；declaration=BIGINT UNSIGNED（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs=-1 | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 1 | 支持 1 | `cas.T-type-bigint.value-boundary.0024.s02` |
| clm.T-type-bigint.unsigned-range | BIGINT UNSIGNED 的手册下界 0 与上界 18446744073709551615 均可写入，并原样回读为同样的整数。 | type=BIGINT UNSIGNED；declaration=BIGINT UNSIGNED（可空）；sql_mode=strict；inputs=0 / 18446744073709551615 | `run.T-type-bigint.20261215T024159Z.c96f` | 2 | 4 | 支持 4 | `cas.T-type-bigint.value-boundary.0022.s02`, `cas.T-type-bigint.value-boundary.0022.s03`, `cas.T-type-bigint.value-boundary.0023.s02` |
| clm.T-type-bigint.zero-and-negative-zero | 严格模式下向 BIGINT 写入 0 与 -0 均成功（语句未报错），回读均为整数 0。 | type=BIGINT；declaration=裸类型 BIGINT（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs=0 / -0 | `run.T-type-bigint.20261215T024159Z.c96f` | 2 | 4 | 支持 4 | `cas.T-type-bigint.value-boundary.0013.s02`, `cas.T-type-bigint.value-boundary.0013.s03`, `cas.T-type-bigint.value-boundary.0014.s02` |
| clm.T-type-bigint.zerofill-declaration | BIGINT(20) ZEROFILL 的建表在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 bigint。 | type=BIGINT(20) ZEROFILL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-bigint.20261215T024159Z.c96f` | 1 | 2 | 支持 2 | `cas.T-type-bigint.declaration.0005.s01`, `cas.T-type-bigint.declaration.0005.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-bigint.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-auto-increment.0036` | `cas.T-type-bigint.context-auto-increment.0036.s01` | define | CREATE TABLE t (b BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-default-literal.0033` | `cas.T-type-bigint.context-default-literal.0033.s01` | define | CREATE TABLE t (b BIGINT DEFAULT -9223372036854775808) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-foreign-key.0037` | `cas.T-type-bigint.context-foreign-key.0037.s01` | define | CREATE TABLE p (b BIGINT NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-foreign-key.0037` | `cas.T-type-bigint.context-foreign-key.0037.s02` | define | CREATE TABLE t (b BIGINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-generated-source.0029` | `cas.T-type-bigint.context-generated-source.0029.s01` | define | CREATE TABLE t (b BIGINT, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-source.0029` | `cas.T-type-bigint.context-generated-source.0029.s02` | write | INSERT INTO t(b) VALUES (-9223372036854775808) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-source.0029` | `cas.T-type-bigint.context-generated-source.0029.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-stored-target.0028` | `cas.T-type-bigint.context-generated-stored-target.0028.s01` | define | CREATE TABLE t (b BIGINT, g BIGINT GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-stored-target.0028` | `cas.T-type-bigint.context-generated-stored-target.0028.s02` | write | INSERT INTO t(b) VALUES (-9223372036854775808) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-stored-target.0028` | `cas.T-type-bigint.context-generated-stored-target.0028.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-virtual-target.0027` | `cas.T-type-bigint.context-generated-virtual-target.0027.s01` | define | CREATE TABLE t (b BIGINT, g BIGINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-virtual-target.0027` | `cas.T-type-bigint.context-generated-virtual-target.0027.s02` | write | INSERT INTO t(b) VALUES (-9223372036854775808) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-generated-virtual-target.0027` | `cas.T-type-bigint.context-generated-virtual-target.0027.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-index-plain.0030` | `cas.T-type-bigint.context-index-plain.0030.s01` | define | CREATE TABLE t (b BIGINT, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-index-plain.0030` | `cas.T-type-bigint.context-index-plain.0030.s02` | write | INSERT INTO t(b) VALUES (-9223372036854775808) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-index-plain.0030` | `cas.T-type-bigint.context-index-plain.0030.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-index-unique.0032` | `cas.T-type-bigint.context-index-unique.0032.s01` | define | CREATE TABLE t (b BIGINT, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-partition-key.0038` | `cas.T-type-bigint.context-partition-key.0038.s01` | define | CREATE TABLE t (b BIGINT) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-prepare-binding.0043` | `cas.T-type-bigint.context-prepare-binding.0043.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-prepare-binding.0043` | `cas.T-type-bigint.context-prepare-binding.0043.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-prepare-binding.0043` | `cas.T-type-bigint.context-prepare-binding.0043.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-primary-key.0035` | `cas.T-type-bigint.context-primary-key.0035.s01` | define | CREATE TABLE t (b BIGINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-routine-parameter.0042` | `cas.T-type-bigint.context-routine-parameter.0042.s01` | define | CREATE PROCEDURE p(IN x BIGINT) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-temporary-table.0041` | `cas.T-type-bigint.context-temporary-table.0041.s01` | define | CREATE TEMPORARY TABLE tt (b BIGINT) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-temporary-table.0041` | `cas.T-type-bigint.context-temporary-table.0041.s02` | write | INSERT INTO tt VALUES (-9223372036854775808) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-temporary-table.0041` | `cas.T-type-bigint.context-temporary-table.0041.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-trigger-new-old.0039` | `cas.T-type-bigint.context-trigger-new-old.0039.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-trigger-new-old.0039` | `cas.T-type-bigint.context-trigger-new-old.0039.s03` | write | INSERT INTO t(b) VALUES (-9223372036854775808) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-trigger-new-old.0039` | `cas.T-type-bigint.context-trigger-new-old.0039.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.context-view-column.0040` | `cas.T-type-bigint.context-view-column.0040.s01` | define | CREATE TABLE t (b BIGINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.context-view-column.0040` | `cas.T-type-bigint.context-view-column.0040.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.declaration.0001` | `cas.T-type-bigint.declaration.0001.s01` | define | CREATE TABLE t (b BIGINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.declaration.0001` | `cas.T-type-bigint.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint"}, {"t": "str", "v": "YES"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 19}, {"t": "int", " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 19}, {"t": | match | 支持 |
| `cas.T-type-bigint.declaration.0002` | `cas.T-type-bigint.declaration.0002.s01` | define | CREATE TABLE t (b BIGINT UNSIGNED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.declaration.0002` | `cas.T-type-bigint.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint unsigned"}, {"t": "str", "v": "YES"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint unsigned"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 2 | match | 支持 |
| `cas.T-type-bigint.declaration.0003` | `cas.T-type-bigint.declaration.0003.s01` | define | CREATE TABLE t (b BIGINT(20)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "Integer display width is deprecated and will be removed in a future release."]]} | match | 支持 |
| `cas.T-type-bigint.declaration.0003` | `cas.T-type-bigint.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 19}, {"t": | match | 支持 |
| `cas.T-type-bigint.declaration.0004` | `cas.T-type-bigint.declaration.0004.s01` | define | CREATE TABLE t (b BIGINT NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.declaration.0004` | `cas.T-type-bigint.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bigint"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 19}, {"t":  | match | 支持 |

#### `clm.T-type-bigint.display-width-too-large`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.declaration.0006` | `cas.T-type-bigint.declaration.0006.s01` | define | CREATE TABLE t (b BIGINT(999)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "display_width"} | {"errno": 1439, "message": "Display width out of range for column 'b' (max = 255)", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "Integer display width is | match | 支持 |

#### `clm.T-type-bigint.invalid-text`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0019` | `cas.T-type-bigint.value-boundary.0019.s02` | write | INSERT INTO t VALUES ('abc') | {"error_class": "incorrect_value"} | {"errno": 1366, "message": "Incorrect integer value: 'abc' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1366, "Incorrect integer value:  | match | 支持 |

#### `clm.T-type-bigint.invalid-text-nonstrict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0020` | `cas.T-type-bigint.value-boundary.0020.s02` | write | INSERT INTO t VALUES ('abc') | {"warning_subset": [1366]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1366, "Incorrect integer value: 'abc' for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0020` | `cas.T-type-bigint.value-boundary.0020.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.compare.0025` | `cas.T-type-bigint.compare.0025.s02` | write | INSERT INTO t VALUES (1, NULL), (2, -9223372036854775808), (3, 0), (4, 9223372036854775807) | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.compare.0025` | `cas.T-type-bigint.compare.0025.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.signed-out-of-range-nonstrict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0010` | `cas.T-type-bigint.value-boundary.0010.s02` | write | INSERT INTO t VALUES (-9223372036854775809) | {"warning_subset": [1264]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1264, "Out of range value for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0010` | `cas.T-type-bigint.value-boundary.0010.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": -9223372036854775808}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -9223372036854775808}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0012` | `cas.T-type-bigint.value-boundary.0012.s02` | write | INSERT INTO t VALUES (9223372036854775808) | {"warning_subset": [1264]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1264, "Out of range value for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0012` | `cas.T-type-bigint.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 9223372036854775807}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 9223372036854775807}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.signed-out-of-range-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0009` | `cas.T-type-bigint.value-boundary.0009.s02` | write | INSERT INTO t VALUES (-9223372036854775809) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |
| `cas.T-type-bigint.value-boundary.0011` | `cas.T-type-bigint.value-boundary.0011.s02` | write | INSERT INTO t VALUES (9223372036854775808) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |

#### `clm.T-type-bigint.signed-range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0007` | `cas.T-type-bigint.value-boundary.0007.s02` | write | INSERT INTO t VALUES (-9223372036854775808) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0007` | `cas.T-type-bigint.value-boundary.0007.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": -9223372036854775808}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -9223372036854775808}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0008` | `cas.T-type-bigint.value-boundary.0008.s02` | write | INSERT INTO t VALUES (9223372036854775807) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0008` | `cas.T-type-bigint.value-boundary.0008.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 9223372036854775807}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 9223372036854775807}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.text-numeric-write`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0016` | `cas.T-type-bigint.value-boundary.0016.s02` | write | INSERT INTO t VALUES ('12') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0016` | `cas.T-type-bigint.value-boundary.0016.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 12}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 12}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.unsigned-below-min-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0024` | `cas.T-type-bigint.value-boundary.0024.s02` | write | INSERT INTO t VALUES (-1) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |

#### `clm.T-type-bigint.unsigned-range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0022` | `cas.T-type-bigint.value-boundary.0022.s02` | write | INSERT INTO t VALUES (18446744073709551615) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0022` | `cas.T-type-bigint.value-boundary.0022.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 18446744073709551615}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 18446744073709551615}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0023` | `cas.T-type-bigint.value-boundary.0023.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0023` | `cas.T-type-bigint.value-boundary.0023.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.zero-and-negative-zero`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.value-boundary.0013` | `cas.T-type-bigint.value-boundary.0013.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0013` | `cas.T-type-bigint.value-boundary.0013.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0014` | `cas.T-type-bigint.value-boundary.0014.s02` | write | INSERT INTO t VALUES (-0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bigint.value-boundary.0014` | `cas.T-type-bigint.value-boundary.0014.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bigint.zerofill-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bigint.declaration.0005` | `cas.T-type-bigint.declaration.0005.s01` | define | CREATE TABLE t (b BIGINT(20) ZEROFILL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "The ZEROFILL attribute is deprecated and will be removed in a future release. Use | match | 支持 |
| `cas.T-type-bigint.declaration.0005` | `cas.T-type-bigint.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bigint"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "a | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint(20) unsigned zerofill"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t":  | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-bigint.context-observed | BIGINT 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=BIGINT；contexts=default-expression / index-prefix | `run.T-type-bigint.20261215T024159Z.c96f` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-bigint.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-bigint.context-default-expression.0034 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-bigint.context-index-prefix.0031 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-bigint.conversion.0026 | observed | success | 转换结果无独立判据 |
| cas.T-type-bigint.value-boundary.0015 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-bigint.value-boundary.0017 | observed | rejected | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-bigint.value-boundary.0018 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-bigint.value-boundary.0021 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-bigint
python3 -m lab.mysql8022.run --package T-type-bigint
python3 -m tools.compare_runs --package T-type-bigint
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-bigint.20261213T142638Z.515e | 2026-12-13T14:26:40Z | 2026-12-13T14:26:41Z | 43 |
| run.T-type-bigint.20261213T142859Z.6c82 | 2026-12-13T14:29:01Z | 2026-12-13T14:29:01Z | 43 |
| run.T-type-bigint.20261213T150931Z.bc25 | 2026-12-13T15:09:33Z | 2026-12-13T15:09:33Z | 43 |
| run.T-type-bigint.20261213T153916Z.c000 | 2026-12-13T15:39:18Z | 2026-12-13T15:39:19Z | 43 |
| run.T-type-bigint.20261213T153920Z.3f16 | 2026-12-13T15:39:21Z | 2026-12-13T15:39:22Z | 43 |
| run.T-type-bigint.20261214T040554Z.e058 | 2026-12-14T04:05:56Z | 2026-12-14T04:05:56Z | 43 |
| run.T-type-bigint.20261214T040558Z.e681 | 2026-12-14T04:05:59Z | 2026-12-14T04:06:00Z | 43 |
| run.T-type-bigint.20261214T152734Z.2b15 | 2026-12-14T15:27:36Z | 2026-12-14T15:27:36Z | 43 |
| run.T-type-bigint.20261214T152737Z.16f8 | 2026-12-14T15:27:39Z | 2026-12-14T15:27:40Z | 43 |
| run.T-type-bigint.20261215T024155Z.b192 | 2026-12-15T02:41:57Z | 2026-12-15T02:41:58Z | 43 |
| run.T-type-bigint.20261215T024159Z.c96f | 2026-12-15T02:42:00Z | 2026-12-15T02:42:01Z | 43 |
