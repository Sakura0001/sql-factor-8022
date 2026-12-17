# T-type-decimal · DECIMAL（numeric-fixed）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：DECIMAL
- **别名/同义词**：DECIMAL、NUMERIC、DEC、FIXED
- **存储**：{"value": "随精度变化（每 9 位十进制 4 字节，余数另计）", "source": "manual"}
- **取值范围**：{"rule": "±(10^(M-D) - 10^-D)", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "精度（十进制位数）", "valid": [1, 65], "default": 10}, {"name": "D", "meaning": "标度（小数位数）", "valid": [0, 30], "default": 0}]
- **修饰符**：UNSIGNED（弃用）、ZEROFILL、NOT NULL、DEFAULT
- **字符集适用**：False
- **回读表达式**：`b`
- **备注**：D 不得大于 M
- **备注**：UNSIGNED 对 DECIMAL 无实际意义且已弃用
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/fixed-point-types.html（M 1..65、D 0..30、D≤M；默认 (10,0)）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| DECIMAL | accept | {"data_type": "decimal", "column_type": "decimal(10,0)", "numeric_precision": 10, "numeric_scale": 0} | 手册：省略 M、D 时为 (10,0) |
| DECIMAL(5) | accept | {"data_type": "decimal", "column_type": "decimal(5,0)", "numeric_precision": 5, "numeric_scale": 0} |  |
| DECIMAL(5,2) | accept | {"data_type": "decimal", "column_type": "decimal(5,2)", "numeric_precision": 5, "numeric_scale": 2} |  |
| DECIMAL(65,30) | accept | {"data_type": "decimal", "column_type": "decimal(65,30)", "numeric_precision": 65, "numeric_scale": 30} | 手册：M 上限 65、D 上限 30 |
| DECIMAL(66,0) | reject | — | M 上限 65 |
| DECIMAL(5,6) | reject | — | D 不得大于 M |
| DECIMAL(40,31) | reject | — | D 上限 30 |
| NUMERIC(5,2) | accept | {"data_type": "decimal", "column_type": "decimal(5,2)"} | NUMERIC 是 DECIMAL 的同义词 |
| DEC(5,2) | accept | {"data_type": "decimal", "column_type": "decimal(5,2)"} |  |
| FIXED(5,2) | accept | {"data_type": "decimal", "column_type": "decimal(5,2)"} |  |
| DECIMAL(5,2) UNSIGNED | accept | {"data_type": "decimal"} | DECIMAL 的 UNSIGNED 已弃用；COLUMN_TYPE 形式按观察记录 |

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
| max | 999.99 | strict | accept | "999.99" | DECIMAL(5,2) 的上界 |
| min | -999.99 | strict | accept | "-999.99" |  |
| above-max | 1000.00 | strict | reject（errno 1264） | — | 严格模式越界报 1264 |
| below-min | -1000.00 | strict | reject（errno 1264） | — |  |
| zero | 0 | strict | accept | "0.00" | 按标度补零 |
| integer-input | 12 | strict | accept | "12.00" |  |
| text-input | '12.34' | strict | accept | "12.34" |  |
| null | NULL | strict | accept | — |  |
| rounding-half | 1.005 | strict | either | — | 超出标度的小数如何舍入按观察记录 |
| rounding-loose | 1.23456 | loose | either | — | 非严格模式下超出标度的处理按观察记录 |
| invalid-text | 'abc' | strict | reject | — | 手册 §5.1.11 Server SQL Modes：严格模式下无法转换为列类型的值被拒绝；错误类别 incorrect_value = 1366（ER_TRUNCATED_WRONG_VALUE_FOR_FIELD，服务端错误参考）；已在 8.0.22 隔离实例实测确认 |
| scale-zero-max | 99999 | strict | accept | "99999" |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-decimal.compare | DECIMAL 比较与排序 | none | 1 | `order-decimal` | DECIMAL 的比较与排序 |
| fac.T-type-decimal.context | DECIMAL 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | DECIMAL 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-decimal.declaration | DECIMAL 声明形式 | none | 11 | `alias-dec`, `alias-fixed`, `alias-numeric`, `bare`, `max`, `precision-only`, `precision-scale`, `precision-too-large`, `scale-gt-precision`, `scale-too-large`, `unsigned` | DECIMAL 列的声明写法 |
| fac.T-type-decimal.special | DECIMAL 特有行为 | none | 1 | `scale-padding` | DECIMAL 的类型特有行为 |
| fac.T-type-decimal.value | DECIMAL 写入值 | none | 12 | `above-max`*, `below-min`*, `integer-input`, `invalid-text`, `max`*, `min`*, `null`*, `rounding-half`, `rounding-loose`, `scale-zero-max`*, `text-input`, `zero` | 写入 DECIMAL 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-decimal.context-auto-increment | 声明 b DECIMAL(5,2) NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=DECIMAL；context=AUTO_INCREMENT；declaration=DECIMAL(5,2) NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 1 | 支持 1 | `cas.T-type-decimal.context-auto-increment.0035.s01` |
| clm.T-type-decimal.context-default-and-key | DECIMAL 列可使用 DEFAULT 字面量：CREATE TABLE t (b DECIMAL(5,2) DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 1 | 支持 1 | `cas.T-type-decimal.context-default-literal.0032.s01` |
| clm.T-type-decimal.context-foreign-key | DECIMAL 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 2 | 支持 2 | `cas.T-type-decimal.context-foreign-key.0036.s01`, `cas.T-type-decimal.context-foreign-key.0036.s02` |
| clm.T-type-decimal.context-generated-columns | DECIMAL 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-decimal.20261215T024323Z.1662` | 3 | 9 | 支持 9 | `cas.T-type-decimal.context-generated-source.0028.s01`, `cas.T-type-decimal.context-generated-source.0028.s02`, `cas.T-type-decimal.context-generated-source.0028.s03` |
| clm.T-type-decimal.context-index-plain | DECIMAL 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 3 | 支持 3 | `cas.T-type-decimal.context-index-plain.0029.s01`, `cas.T-type-decimal.context-index-plain.0029.s02`, `cas.T-type-decimal.context-index-plain.0029.s03` |
| clm.T-type-decimal.context-index-unique | DECIMAL 列可作为唯一索引列：CREATE TABLE t (b DECIMAL(5,2), UNIQUE KEY u(b)) 声明被接受。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 1 | 支持 1 | `cas.T-type-decimal.context-index-unique.0031.s01` |
| clm.T-type-decimal.context-partition-key | DECIMAL 列可作为 KEY 分区键：CREATE TABLE t (b DECIMAL(5,2)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 1 | 支持 1 | `cas.T-type-decimal.context-partition-key.0037.s01` |
| clm.T-type-decimal.context-prepare-binding | DECIMAL 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 3 | 支持 3 | `cas.T-type-decimal.context-prepare-binding.0042.s02`, `cas.T-type-decimal.context-prepare-binding.0042.s04`, `cas.T-type-decimal.context-prepare-binding.0042.s05` |
| clm.T-type-decimal.context-primary-key | DECIMAL 列可作为主键：CREATE TABLE t (b DECIMAL(5,2) NOT NULL PRIMARY KEY) 声明被接受。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 1 | 支持 1 | `cas.T-type-decimal.context-primary-key.0034.s01` |
| clm.T-type-decimal.context-routine-parameter | DECIMAL 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 1 | 支持 1 | `cas.T-type-decimal.context-routine-parameter.0041.s01` |
| clm.T-type-decimal.context-temporary-table | DECIMAL 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 3 | 支持 3 | `cas.T-type-decimal.context-temporary-table.0040.s01`, `cas.T-type-decimal.context-temporary-table.0040.s02`, `cas.T-type-decimal.context-temporary-table.0040.s03` |
| clm.T-type-decimal.context-trigger-new | DECIMAL 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 3 | 支持 3 | `cas.T-type-decimal.context-trigger-new-old.0038.s02`, `cas.T-type-decimal.context-trigger-new-old.0038.s03`, `cas.T-type-decimal.context-trigger-new-old.0038.s04` |
| clm.T-type-decimal.context-view-column | DECIMAL 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=DECIMAL；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 2 | 支持 2 | `cas.T-type-decimal.context-view-column.0039.s01`, `cas.T-type-decimal.context-view-column.0039.s02` |
| clm.T-type-decimal.declaration-forms | DECIMAL 在 8.0.22 上可声明为 DECIMAL、DECIMAL(M)、DECIMAL(M,D)：DECIMAL、DECIMAL(5)、DECIMAL(5,2)、DECIMAL(65,30) 的建表都被接受，information_schema 中 DATA_TYPE 为 decimal，COLUMN_TYPE 分别为 decimal(10,0)、decimal(5,0)、decimal(5,2)、decimal(65,30)；同义词 NUMERIC(5,2)、DEC(5,2)、FIXED(5,2) 同样被接受，DATA_TYPE 归一化为 decimal、COLUMN_TYPE 为 decimal(5,2)；DECIMAL(66,0)（M>65）、DECIMAL(5,6)（D>M）、DECIMAL(40,31)（D>30）被拒绝。 | type=DECIMAL；aliases=NUMERIC / DEC / FIXED；sql_mode=instance-default | `run.T-type-decimal.20261215T024323Z.1662` | 10 | 17 | 支持 17 | `cas.T-type-decimal.declaration.0001.s01`, `cas.T-type-decimal.declaration.0001.s02`, `cas.T-type-decimal.declaration.0002.s01` |
| clm.T-type-decimal.null-order | DECIMAL(5,2) 列升序排序（ORDER BY b, id）时 NULL 排在最前，其余按数值升序排列（-999.99 < 0 < 999.99），返回 id 1、3、4、2。 | type=DECIMAL(5,2)；declaration=DECIMAL(5,2)（可空）；order=ORDER BY b, id；sql_mode=instance-default；inputs=NULL / 999.99 / -999.99 / 0 | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 2 | 支持 2 | `cas.T-type-decimal.compare.0024.s02`, `cas.T-type-decimal.compare.0024.s03` |
| clm.T-type-decimal.out-of-range-strict | 向 DECIMAL(5,2) 写入越界值 1000.00 与 -1000.00，在严格模式下被拒绝并报 1264。 | type=DECIMAL(5,2)；declaration=DECIMAL(5,2)（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs=1000.00 / -1000.00 | `run.T-type-decimal.20261215T024323Z.1662` | 2 | 2 | 支持 2 | `cas.T-type-decimal.value-boundary.0014.s02`, `cas.T-type-decimal.value-boundary.0015.s02` |
| clm.T-type-decimal.range-and-scale | DECIMAL(5,2) 的手册边界值 999.99 与 -999.99 均可写入，并原样回读为同样的十进制数。 | type=DECIMAL(5,2)；declaration=DECIMAL(5,2)（可空）；sql_mode=strict；inputs=999.99 / -999.99 | `run.T-type-decimal.20261215T024323Z.1662` | 2 | 4 | 支持 4 | `cas.T-type-decimal.value-boundary.0012.s02`, `cas.T-type-decimal.value-boundary.0012.s03`, `cas.T-type-decimal.value-boundary.0013.s02` |
| clm.T-type-decimal.scale-padding | DECIMAL(5,2) 按标度补零：写入 0 回读为 0.00，写入整数 12 回读为 12.00。 | type=DECIMAL(5,2)；declaration=DECIMAL(5,2)（可空）；sql_mode=strict；inputs=0 / 12 | `run.T-type-decimal.20261215T024323Z.1662` | 2 | 4 | 支持 4 | `cas.T-type-decimal.value-boundary.0016.s02`, `cas.T-type-decimal.value-boundary.0016.s03`, `cas.T-type-decimal.value-boundary.0017.s02` |
| clm.T-type-decimal.scale-padding-and-order | DECIMAL(5,2) 对整数与小数输入按标度补零：写入 1、1.5、-0.5 后 ORDER BY b 回读依次为 -0.50、1.00、1.50（按数值升序）。 | type=DECIMAL(5,2)；declaration=DECIMAL(5,2)（可空）；sql_mode=instance-default；inputs=1 / 1.5 / -0.5；order=ORDER BY b | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 2 | 支持 2 | `cas.T-type-decimal.special-scale-padding.0025.s02`, `cas.T-type-decimal.special-scale-padding.0025.s03` |
| clm.T-type-decimal.unsigned-declaration | DECIMAL(5,2) UNSIGNED 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 decimal。 | type=DECIMAL(5,2) UNSIGNED；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-decimal.20261215T024323Z.1662` | 1 | 2 | 支持 2 | `cas.T-type-decimal.declaration.0011.s01`, `cas.T-type-decimal.declaration.0011.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-decimal.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-auto-increment.0035` | `cas.T-type-decimal.context-auto-increment.0035.s01` | define | CREATE TABLE t (b DECIMAL(5,2) NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-decimal.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-default-literal.0032` | `cas.T-type-decimal.context-default-literal.0032.s01` | define | CREATE TABLE t (b DECIMAL(5,2) DEFAULT 1.5) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-foreign-key.0036` | `cas.T-type-decimal.context-foreign-key.0036.s01` | define | CREATE TABLE p (b DECIMAL(5,2) NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-foreign-key.0036` | `cas.T-type-decimal.context-foreign-key.0036.s02` | define | CREATE TABLE t (b DECIMAL(5,2), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-generated-source.0028` | `cas.T-type-decimal.context-generated-source.0028.s01` | define | CREATE TABLE t (b DECIMAL(5,2), g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-source.0028` | `cas.T-type-decimal.context-generated-source.0028.s02` | write | INSERT INTO t(b) VALUES (1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-source.0028` | `cas.T-type-decimal.context-generated-source.0028.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-stored-target.0027` | `cas.T-type-decimal.context-generated-stored-target.0027.s01` | define | CREATE TABLE t (b DECIMAL(5,2), g DECIMAL(5,2) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-stored-target.0027` | `cas.T-type-decimal.context-generated-stored-target.0027.s02` | write | INSERT INTO t(b) VALUES (1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-stored-target.0027` | `cas.T-type-decimal.context-generated-stored-target.0027.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-virtual-target.0026` | `cas.T-type-decimal.context-generated-virtual-target.0026.s01` | define | CREATE TABLE t (b DECIMAL(5,2), g DECIMAL(5,2) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-virtual-target.0026` | `cas.T-type-decimal.context-generated-virtual-target.0026.s02` | write | INSERT INTO t(b) VALUES (1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-generated-virtual-target.0026` | `cas.T-type-decimal.context-generated-virtual-target.0026.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-index-plain.0029` | `cas.T-type-decimal.context-index-plain.0029.s01` | define | CREATE TABLE t (b DECIMAL(5,2), KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-index-plain.0029` | `cas.T-type-decimal.context-index-plain.0029.s02` | write | INSERT INTO t(b) VALUES (1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-index-plain.0029` | `cas.T-type-decimal.context-index-plain.0029.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-index-unique.0031` | `cas.T-type-decimal.context-index-unique.0031.s01` | define | CREATE TABLE t (b DECIMAL(5,2), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-partition-key.0037` | `cas.T-type-decimal.context-partition-key.0037.s01` | define | CREATE TABLE t (b DECIMAL(5,2)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-prepare-binding.0042` | `cas.T-type-decimal.context-prepare-binding.0042.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-prepare-binding.0042` | `cas.T-type-decimal.context-prepare-binding.0042.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-prepare-binding.0042` | `cas.T-type-decimal.context-prepare-binding.0042.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-primary-key.0034` | `cas.T-type-decimal.context-primary-key.0034.s01` | define | CREATE TABLE t (b DECIMAL(5,2) NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-routine-parameter.0041` | `cas.T-type-decimal.context-routine-parameter.0041.s01` | define | CREATE PROCEDURE p(IN x DECIMAL(5,2)) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-temporary-table.0040` | `cas.T-type-decimal.context-temporary-table.0040.s01` | define | CREATE TEMPORARY TABLE tt (b DECIMAL(5,2)) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-temporary-table.0040` | `cas.T-type-decimal.context-temporary-table.0040.s02` | write | INSERT INTO tt VALUES (1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-temporary-table.0040` | `cas.T-type-decimal.context-temporary-table.0040.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-trigger-new-old.0038` | `cas.T-type-decimal.context-trigger-new-old.0038.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-trigger-new-old.0038` | `cas.T-type-decimal.context-trigger-new-old.0038.s03` | write | INSERT INTO t(b) VALUES (1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-trigger-new-old.0038` | `cas.T-type-decimal.context-trigger-new-old.0038.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.context-view-column.0039` | `cas.T-type-decimal.context-view-column.0039.s01` | define | CREATE TABLE t (b DECIMAL(5,2)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.context-view-column.0039` | `cas.T-type-decimal.context-view-column.0039.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.declaration.0001` | `cas.T-type-decimal.declaration.0001.s01` | define | CREATE TABLE t (b DECIMAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.declaration.0001` | `cas.T-type-decimal.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 10}, {"t": "int", "v":  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 10 | match | 支持 |
| `cas.T-type-decimal.declaration.0002` | `cas.T-type-decimal.declaration.0002.s01` | define | CREATE TABLE t (b DECIMAL(5)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.declaration.0002` | `cas.T-type-decimal.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,0)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 5}, {"t": "int", "v": 0} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,0)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 5}, | match | 支持 |
| `cas.T-type-decimal.declaration.0003` | `cas.T-type-decimal.declaration.0003.s01` | define | CREATE TABLE t (b DECIMAL(5,2)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.declaration.0003` | `cas.T-type-decimal.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 5}, {"t": "int", "v": 2} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 5}, | match | 支持 |
| `cas.T-type-decimal.declaration.0004` | `cas.T-type-decimal.declaration.0004.s01` | define | CREATE TABLE t (b DECIMAL(65,30)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.declaration.0004` | `cas.T-type-decimal.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(65,30)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 65}, {"t": "int", "v": | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(65,30)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 6 | match | 支持 |
| `cas.T-type-decimal.declaration.0005` | `cas.T-type-decimal.declaration.0005.s01` | define | CREATE TABLE t (b DECIMAL(66,0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "precision_too_big"} | {"errno": 1426, "message": "Too-big precision 66 specified for 'b'. Maximum is 65.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1426, "Too-big precision 66 spec | match | 支持 |
| `cas.T-type-decimal.declaration.0006` | `cas.T-type-decimal.declaration.0006.s01` | define | CREATE TABLE t (b DECIMAL(5,6)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "m_ge_d"} | {"errno": 1427, "message": "For float(M,D), double(M,D) or decimal(M,D), M must be >= D (column 'b').", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1427, "For fl | match | 支持 |
| `cas.T-type-decimal.declaration.0007` | `cas.T-type-decimal.declaration.0007.s01` | define | CREATE TABLE t (b DECIMAL(40,31)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "scale_too_big"} | {"errno": 1425, "message": "Too big scale 31 specified for column 'b'. Maximum is 30.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1425, "Too big scale 31 speci | match | 支持 |
| `cas.T-type-decimal.declaration.0008` | `cas.T-type-decimal.declaration.0008.s01` | define | CREATE TABLE t (b NUMERIC(5,2)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.declaration.0008` | `cas.T-type-decimal.declaration.0008.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 5}, | match | 支持 |
| `cas.T-type-decimal.declaration.0009` | `cas.T-type-decimal.declaration.0009.s01` | define | CREATE TABLE t (b DEC(5,2)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.declaration.0009` | `cas.T-type-decimal.declaration.0009.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 5}, | match | 支持 |
| `cas.T-type-decimal.declaration.0010` | `cas.T-type-decimal.declaration.0010.s01` | define | CREATE TABLE t (b FIXED(5,2)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.declaration.0010` | `cas.T-type-decimal.declaration.0010.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 5}, | match | 支持 |

#### `clm.T-type-decimal.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.compare.0024` | `cas.T-type-decimal.compare.0024.s02` | write | INSERT INTO t VALUES (1, NULL), (2, 999.99), (3, -999.99), (4, 0) | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.compare.0024` | `cas.T-type-decimal.compare.0024.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.out-of-range-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.value-boundary.0014` | `cas.T-type-decimal.value-boundary.0014.s02` | write | INSERT INTO t VALUES (1000.00) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |
| `cas.T-type-decimal.value-boundary.0015` | `cas.T-type-decimal.value-boundary.0015.s02` | write | INSERT INTO t VALUES (-1000.00) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |

#### `clm.T-type-decimal.range-and-scale`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.value-boundary.0012` | `cas.T-type-decimal.value-boundary.0012.s02` | write | INSERT INTO t VALUES (999.99) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.value-boundary.0012` | `cas.T-type-decimal.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows": [[{"t": "decimal", "v": "999.99"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "decimal", "v": "999.99"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.value-boundary.0013` | `cas.T-type-decimal.value-boundary.0013.s02` | write | INSERT INTO t VALUES (-999.99) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.value-boundary.0013` | `cas.T-type-decimal.value-boundary.0013.s03` | read | SELECT b FROM t | {"rows": [[{"t": "decimal", "v": "-999.99"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "decimal", "v": "-999.99"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.scale-padding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.value-boundary.0016` | `cas.T-type-decimal.value-boundary.0016.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.value-boundary.0016` | `cas.T-type-decimal.value-boundary.0016.s03` | read | SELECT b FROM t | {"rows": [[{"t": "decimal", "v": "0.00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "decimal", "v": "0.00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.value-boundary.0017` | `cas.T-type-decimal.value-boundary.0017.s02` | write | INSERT INTO t VALUES (12) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.value-boundary.0017` | `cas.T-type-decimal.value-boundary.0017.s03` | read | SELECT b FROM t | {"rows": [[{"t": "decimal", "v": "12.00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "decimal", "v": "12.00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-decimal.scale-padding-and-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.special-scale-padding.0025` | `cas.T-type-decimal.special-scale-padding.0025.s02` | write | INSERT INTO t VALUES (1), (1.5), (-0.5) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-decimal.special-scale-padding.0025` | `cas.T-type-decimal.special-scale-padding.0025.s03` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "decimal", "v": "-0.50"}], [{"t": "decimal", "v": "1.00"}], [{"t": "decimal", "v": "1.50"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "decimal", "v": "-0.50"}], [{"t": "decimal", "v": "1.00"}], [{"t": "decimal", "v": "1.50"}]], "rows_truncated": false, "diagnostics": [] | match | 支持 |

#### `clm.T-type-decimal.unsigned-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-decimal.declaration.0011` | `cas.T-type-decimal.declaration.0011.s01` | define | CREATE TABLE t (b DECIMAL(5,2) UNSIGNED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "UNSIGNED for decimal and floating point data types is deprecated and support for  | match | 支持 |
| `cas.T-type-decimal.declaration.0011` | `cas.T-type-decimal.declaration.0011.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(5,2) unsigned"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-decimal.context-observed | DECIMAL 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=DECIMAL；contexts=default-expression / index-prefix | `run.T-type-decimal.20261215T024323Z.1662` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |
| clm.T-type-decimal.rounding-observed | 向 DECIMAL(5,2) 写入超出标度的小数（1.005、1.23456）时的舍入与告警行为已实测记录，本库未给出独立判据。 | type=DECIMAL(5,2)；inputs=1.005 / 1.23456 | `run.T-type-decimal.20261215T024323Z.1662` | 12 | 0 | 整例（未迁移） 12、反证 3 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-decimal.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-decimal.rounding-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-decimal.context-default-expression.0033 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-decimal.context-index-prefix.0030 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-decimal.value-boundary.0019 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-decimal.value-boundary.0020 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-decimal.value-boundary.0021 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-decimal
python3 -m lab.mysql8022.run --package T-type-decimal
python3 -m tools.compare_runs --package T-type-decimal
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-decimal.20261213T142706Z.f6d8 | 2026-12-13T14:27:07Z | 2026-12-13T14:27:08Z | 42 |
| run.T-type-decimal.20261213T142926Z.c1ef | 2026-12-13T14:29:28Z | 2026-12-13T14:29:29Z | 42 |
| run.T-type-decimal.20261213T150958Z.7ac6 | 2026-12-13T15:10:00Z | 2026-12-13T15:10:01Z | 42 |
| run.T-type-decimal.20261213T154037Z.f9d9 | 2026-12-13T15:40:39Z | 2026-12-13T15:40:40Z | 42 |
| run.T-type-decimal.20261213T154041Z.1219 | 2026-12-13T15:40:42Z | 2026-12-13T15:40:43Z | 42 |
| run.T-type-decimal.20261214T041902Z.f016 | 2026-12-14T04:19:03Z | 2026-12-14T04:19:04Z | 42 |
| run.T-type-decimal.20261214T041905Z.95c4 | 2026-12-14T04:30:30Z | 2026-12-14T04:30:31Z | 42 |
| run.T-type-decimal.20261214T152857Z.dc01 | 2026-12-14T15:28:58Z | 2026-12-14T15:28:59Z | 42 |
| run.T-type-decimal.20261214T152900Z.9ee6 | 2026-12-14T15:29:02Z | 2026-12-14T15:29:02Z | 42 |
| run.T-type-decimal.20261215T024319Z.d47f | 2026-12-15T02:43:21Z | 2026-12-15T02:43:21Z | 42 |
| run.T-type-decimal.20261215T024323Z.1662 | 2026-12-15T02:43:24Z | 2026-12-15T02:43:25Z | 42 |
