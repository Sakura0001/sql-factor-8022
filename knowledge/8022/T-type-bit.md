# T-type-bit · BIT（numeric-bit）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：BIT
- **别名/同义词**：BIT
- **存储**：{"value": "(M+7)/8", "source": "manual"}
- **取值范围**：{"rule": "0..2^M-1", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "位数", "valid": [1, 64], "default": 1}]
- **修饰符**：NOT NULL、DEFAULT
- **字符集适用**：False
- **回读表达式**：`HEX(b)`
- **备注**：回读为二进制字符串，HEX 可得到十六进制
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/bit-type.html（BIT(M) M 1..64，默认 1）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| BIT | accept | {"data_type": "bit", "column_type": "bit(1)", "numeric_precision": 1} | 手册：默认 M=1 |
| BIT(8) | accept | {"data_type": "bit", "column_type": "bit(8)", "numeric_precision": 8} |  |
| BIT(64) | accept | {"data_type": "bit", "column_type": "bit(64)", "numeric_precision": 64} | M 上限 64 |
| BIT(65) | reject | — | M 上限 64 |
| BIT(0) | reject | — | M 下限 1 |
| BIT(8) NOT NULL | accept | {"data_type": "bit", "is_nullable": "NO"} |  |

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
| binary-literal | b'10101010' | strict | accept | "AA" | 位串按二进制写入，HEX 回读 |
| zero | b'0' | strict | accept | "00" | 手册：HEX 对字符串参数每字节返回两位十六进制；实测结果见分歧结论 |
| max-byte | b'11111111' | strict | accept | "FF" |  |
| null | NULL | strict | accept | — |  |
| integer-input | 5 | strict | accept | "5" | 手册 §11.1.5：写入 BIT(M) 的值不足 M 位时左补零（5 → 00000101）；回读 HEX(b) 走数值分支（8.0.22 源码 sql/item_strfunc.cc:3303-3317 + sql/field.h:4518，源码级候选判据），等价 CONV(5,10,16)='5'；已在 8.0.22 隔离实例实测确认 |
| too-wide | b'100000000' | strict | reject | — | 8.0.22 源码 sql/field.cc:8616-8637（Field_bit::store：值超过 M 位时 set_warning(ER_DATA_TOO_LONG) 并返回 TYPE_WARN_OUT_OF_RANGE）+ 手册 §5.1.11 （严格模式下该告警升级为错误）；错误类别 data_too_long = 1406；源码为候选判据，已在 8.0.22 隔离实例实测确认 |
| m64-max | b'1111111111111111111111111111111111111111111111111111111111111111' | strict | accept | "FFFFFFFFFFFFFFFF" |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-bit.compare | BIT 比较与排序 | none | 1 | `order-bit` | BIT 的比较与排序 |
| fac.T-type-bit.context | BIT 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | BIT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-bit.declaration | BIT 声明形式 | none | 6 | `bare`, `m0`, `m64`, `m65`, `m8`, `not-null` | BIT 列的声明写法 |
| fac.T-type-bit.special | BIT 特有行为 | none | 1 | `hex-vs-octet-length` | BIT 的类型特有行为 |
| fac.T-type-bit.value | BIT 写入值 | bit | 7 | `binary-literal`, `integer-input`, `m64-max`*, `max-byte`*, `null`*, `too-wide`*, `zero` | 写入 BIT 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-bit.bit-values | BIT(8) 可写入位串并按 HEX 回读：b'10101010' 回读为 AA，b'11111111' 回读为 FF。 | type=BIT(8)；declaration=BIT(8)（可空）；sql_mode=strict；inputs=b'10101010' / b'11111111'；readback=HEX(b) | `run.T-type-bit.20261215T024221Z.f763` | 2 | 4 | 支持 4 | `cas.T-type-bit.value-boundary.0007.s02`, `cas.T-type-bit.value-boundary.0007.s03`, `cas.T-type-bit.value-boundary.0009.s02` |
| clm.T-type-bit.bit-values-m64 | BIT(64) 可写入 64 位全 1 的位串，并按 HEX 回读为 FFFFFFFFFFFFFFFF。 | type=BIT(64)；declaration=BIT(64)（可空）；sql_mode=strict；input=b'1111…1'（64 位全 1）；readback=HEX(b) | `run.T-type-bit.20261215T024221Z.f763` | 1 | 2 | 支持 2 | `cas.T-type-bit.value-boundary.0013.s02`, `cas.T-type-bit.value-boundary.0013.s03` |
| clm.T-type-bit.charset-and-collation-binary | BIT(1)、BIT(8)、BIT(9) 与 BIT(64) 列的 CHARSET(b) 与 COLLATION(b) 均为 binary。 | declarations=BIT(1) / BIT(8) / BIT(9) / BIT(64)；sql=SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1；sql_mode=实例默认 | `run.T-type-bit.20261215T024221Z.f763` | 4 | 12 | 准备 8、支持 4 | `cas.T-type-bit.bit-hex-contrast-m1.2001.s01`, `cas.T-type-bit.bit-hex-contrast-m1.2001.s02`, `cas.T-type-bit.bit-hex-contrast-m1.2001.s04` |
| clm.T-type-bit.context-auto-increment | 声明 b BIT(8) NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=BIT；context=AUTO_INCREMENT；declaration=BIT(8) NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 1 | 支持 1 | `cas.T-type-bit.context-auto-increment.0025.s01` |
| clm.T-type-bit.context-default-and-key | BIT 列可使用 DEFAULT 字面量：CREATE TABLE t (b BIT(8) DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 1 | 支持 1 | `cas.T-type-bit.context-default-literal.0022.s01` |
| clm.T-type-bit.context-foreign-key | BIT 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 2 | 支持 2 | `cas.T-type-bit.context-foreign-key.0026.s01`, `cas.T-type-bit.context-foreign-key.0026.s02` |
| clm.T-type-bit.context-generated-columns | BIT 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-bit.20261215T024221Z.f763` | 3 | 9 | 支持 9 | `cas.T-type-bit.context-generated-source.0018.s01`, `cas.T-type-bit.context-generated-source.0018.s02`, `cas.T-type-bit.context-generated-source.0018.s03` |
| clm.T-type-bit.context-index-plain | BIT 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 3 | 支持 3 | `cas.T-type-bit.context-index-plain.0019.s01`, `cas.T-type-bit.context-index-plain.0019.s02`, `cas.T-type-bit.context-index-plain.0019.s03` |
| clm.T-type-bit.context-index-unique | BIT 列可作为唯一索引列：CREATE TABLE t (b BIT(8), UNIQUE KEY u(b)) 声明被接受。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 1 | 支持 1 | `cas.T-type-bit.context-index-unique.0021.s01` |
| clm.T-type-bit.context-partition-key | BIT 列可作为 KEY 分区键：CREATE TABLE t (b BIT(8)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 1 | 支持 1 | `cas.T-type-bit.context-partition-key.0027.s01` |
| clm.T-type-bit.context-prepare-binding | BIT 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-bit.20261215T024221Z.f763` | 1 | 3 | 支持 3 | `cas.T-type-bit.context-prepare-binding.0032.s02`, `cas.T-type-bit.context-prepare-binding.0032.s04`, `cas.T-type-bit.context-prepare-binding.0032.s05` |
| clm.T-type-bit.context-primary-key | BIT 列可作为主键：CREATE TABLE t (b BIT(8) NOT NULL PRIMARY KEY) 声明被接受。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 1 | 支持 1 | `cas.T-type-bit.context-primary-key.0024.s01` |
| clm.T-type-bit.context-routine-parameter | BIT 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 1 | 支持 1 | `cas.T-type-bit.context-routine-parameter.0031.s01` |
| clm.T-type-bit.context-temporary-table | BIT 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 3 | 支持 3 | `cas.T-type-bit.context-temporary-table.0030.s01`, `cas.T-type-bit.context-temporary-table.0030.s02`, `cas.T-type-bit.context-temporary-table.0030.s03` |
| clm.T-type-bit.context-trigger-new | BIT 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-bit.20261215T024221Z.f763` | 1 | 3 | 支持 3 | `cas.T-type-bit.context-trigger-new-old.0028.s02`, `cas.T-type-bit.context-trigger-new-old.0028.s03`, `cas.T-type-bit.context-trigger-new-old.0028.s04` |
| clm.T-type-bit.context-view-column | BIT 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=BIT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 2 | 支持 2 | `cas.T-type-bit.context-view-column.0029.s01`, `cas.T-type-bit.context-view-column.0029.s02` |
| clm.T-type-bit.declaration-forms | BIT 在 8.0.22 上可声明为 BIT、BIT(8) 与 BIT(64)：建表都被接受，information_schema 中 DATA_TYPE 为 bit，COLUMN_TYPE 分别为 bit(1)、bit(8)、bit(64)；BIT(0) 与 BIT(65) 被拒绝。 | type=BIT；declarations=BIT / BIT(8) / BIT(64) / BIT(0) / BIT(65)；sql_mode=instance-default | `run.T-type-bit.20261215T024221Z.f763` | 5 | 8 | 支持 8 | `cas.T-type-bit.declaration.0001.s01`, `cas.T-type-bit.declaration.0001.s02`, `cas.T-type-bit.declaration.0002.s01` |
| clm.T-type-bit.hex-branch-and-byte-length-by-width | 在 BIT(1)、BIT(8)、BIT(9) 与 BIT(64) 上，同一行的 HEX(b) 与 HEX(CAST(b AS BINARY)) 给出两种十六进制：前者按数值输出、没有前导零，后者按 (M+7)/8 字节逐字节输出两位十六进制。BIT(1) 的 b'0' 为 '0' 与 '00'；BIT(8) 的 b'0' 为 '0' 与 '00'、b'1' 为 '1' 与 '01'；BIT(9) 的 b'0' 为 '0' 与 '0000'、b'111111111' 为 '1FF' 与 '01FF'；BIT(64) 的 b'0' 为 '0' 与 '0000000000000000'、b'1' 为 '1' 与 '0000000000000001'。同一查询的 OCTET_LENGTH(b) 分别为 1、1、2、8，b + 0 为位串对应的数值。 | declarations=BIT(1) / BIT(8) / BIT(9) / BIT(64)；inputs=b'0'、b'1'、b'10101010'、b'11111111'、b'111111111'、64 位全 1；sql=SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t ORDER BY b + 0；sql_mode=实例默认 | `run.T-type-bit.20261215T024221Z.f763` | 4 | 12 | 准备 8、支持 4 | `cas.T-type-bit.bit-hex-contrast-m1.2001.s01`, `cas.T-type-bit.bit-hex-contrast-m1.2001.s02`, `cas.T-type-bit.bit-hex-contrast-m1.2001.s03` |
| clm.T-type-bit.integer-input-left-padded | 向 BIT(8) 写入整数 5（不足 8 位，左补零为 00000101）后，HEX(b) 回读为 '5'（数值分支，无前导零）；在 bit-integer-input-m8 用例中，同一查询还断言 HEX(CAST(b AS BINARY))='05'、OCTET_LENGTH(b)=1 与 b + 0 = 5。 | declaration=BIT(8)；input=5（整数）；sql_mode=strict；readback=HEX(b) / HEX(CAST(b AS BINARY)) / OCTET_LENGTH(b) / b + 0 | `run.T-type-bit.20261215T024221Z.f763` | 2 | 6 | 准备 4、支持 2 | `cas.T-type-bit.bit-integer-input-m8.2005.s01`, `cas.T-type-bit.bit-integer-input-m8.2005.s02`, `cas.T-type-bit.bit-integer-input-m8.2005.s03` |
| clm.T-type-bit.not-null-declaration | BIT(8) NOT NULL 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 bit、IS_NULLABLE 为 NO。 | type=BIT(8) NOT NULL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-bit.20261215T024221Z.f763` | 1 | 2 | 支持 2 | `cas.T-type-bit.declaration.0006.s01`, `cas.T-type-bit.declaration.0006.s02` |
| clm.T-type-bit.null-order | BIT(8) 列升序排序（ORDER BY b, id）时 NULL 排在最前，其余三行按位串值升序排列（b'0' < b'10101010' < b'11111111'），返回 id 1、3、4、2。 | type=BIT(8)；declaration=BIT(8)（可空）；order=ORDER BY b, id；sql_mode=instance-default；inputs=NULL / b'11111111' / b'0' / b'10101010' | `run.T-type-bit.20261215T024221Z.f763` | 1 | 2 | 支持 2 | `cas.T-type-bit.compare.0014.s02`, `cas.T-type-bit.compare.0014.s03` |
| clm.T-type-bit.null-value-functions-return-null | BIT(8) 列写入 NULL 后，HEX(b)、HEX(CAST(b AS BINARY))、OCTET_LENGTH(b) 与 b + 0 的结果均为 NULL，b IS NULL 为 1，CHARSET(b) 与 COLLATION(b) 仍为 binary。 | declaration=BIT(8)（可空）；input=NULL；sql_mode=实例默认 | `run.T-type-bit.20261215T024221Z.f763` | 2 | 6 | 观察 1、准备 4、支持 1 | `cas.T-type-bit.bit-null-m8.2007.s01`, `cas.T-type-bit.bit-null-m8.2007.s02`, `cas.T-type-bit.bit-null-m8.2007.s03` |
| clm.T-type-bit.octet-length-and-numeric-value | BIT(8) 列的字节长度为 1：OCTET_LENGTH(b) 对 b'0'、b'10101010'、b'11111111' 均返回 1；b + 0 返回位串对应的数值 0、170、255。 | type=BIT(8)；declaration=BIT(8)（可空）；inputs=b'0' / b'10101010' / b'11111111'；sql=SELECT OCTET_LENGTH(b), b + 0, HEX(b) FROM t ORDER BY b + 0 | `run.T-type-bit.20261215T024221Z.f763` | 1 | 2 | 支持 2 | `cas.T-type-bit.special-hex-vs-octet-length.0015.s02`, `cas.T-type-bit.special-hex-vs-octet-length.0015.s03` |
| clm.T-type-bit.too-wide-value-rejected | 向 BIT(8) 写入 9 位位串 b'100000000'（严格模式）被拒绝，错误类别为 data_too_long、错误号 1406，写入后表内为 0 行。 | declaration=BIT(8)；input=b'100000000'（9 位）；sql_mode=strict | `run.T-type-bit.20261215T024221Z.f763` | 2 | 6 | 准备 2、支持 4 | `cas.T-type-bit.bit-too-wide-m8.2006.s01`, `cas.T-type-bit.bit-too-wide-m8.2006.s02`, `cas.T-type-bit.bit-too-wide-m8.2006.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-bit.bit-values`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.value-boundary.0007` | `cas.T-type-bit.value-boundary.0007.s02` | write | INSERT INTO t VALUES (b'10101010') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.value-boundary.0007` | `cas.T-type-bit.value-boundary.0007.s03` | read | SELECT HEX(b) FROM t | {"rows": [[{"t": "str", "v": "AA"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "AA"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.value-boundary.0009` | `cas.T-type-bit.value-boundary.0009.s02` | write | INSERT INTO t VALUES (b'11111111') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.value-boundary.0009` | `cas.T-type-bit.value-boundary.0009.s03` | read | SELECT HEX(b) FROM t | {"rows": [[{"t": "str", "v": "FF"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "FF"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.bit-values-m64`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.value-boundary.0013` | `cas.T-type-bit.value-boundary.0013.s02` | write | INSERT INTO t VALUES (b'1111111111111111111111111111111111111111111111111111111111111111') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.value-boundary.0013` | `cas.T-type-bit.value-boundary.0013.s03` | read | SELECT HEX(b) FROM t | {"rows": [[{"t": "str", "v": "FFFFFFFFFFFFFFFF"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "FFFFFFFFFFFFFFFF"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.charset-and-collation-binary`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.bit-hex-contrast-m1.2001` | `cas.T-type-bit.bit-hex-contrast-m1.2001.s01` | define | CREATE TABLE t (b BIT(1)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m1.2001` | `cas.T-type-bit.bit-hex-contrast-m1.2001.s02` | write | INSERT INTO t VALUES (b'0'), (b'1') | {"affected": 2} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m1.2001` | `cas.T-type-bit.bit-hex-contrast-m1.2001.s04` | observe | SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1 | {"rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.bit-hex-contrast-m64.2004` | `cas.T-type-bit.bit-hex-contrast-m64.2004.s01` | define | CREATE TABLE t (b BIT(64)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m64.2004` | `cas.T-type-bit.bit-hex-contrast-m64.2004.s02` | write | INSERT INTO t VALUES (b'0'), (b'1'), (b'1111111111111111111111111111111111111111111111111111111111111111') | {"affected": 3} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m64.2004` | `cas.T-type-bit.bit-hex-contrast-m64.2004.s04` | observe | SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1 | {"rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.bit-hex-contrast-m8.2002` | `cas.T-type-bit.bit-hex-contrast-m8.2002.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m8.2002` | `cas.T-type-bit.bit-hex-contrast-m8.2002.s02` | write | INSERT INTO t VALUES (b'0'), (b'1'), (b'10101010'), (b'11111111') | {"affected": 4} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m8.2002` | `cas.T-type-bit.bit-hex-contrast-m8.2002.s04` | observe | SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1 | {"rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.bit-hex-contrast-m9.2003` | `cas.T-type-bit.bit-hex-contrast-m9.2003.s01` | define | CREATE TABLE t (b BIT(9)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m9.2003` | `cas.T-type-bit.bit-hex-contrast-m9.2003.s02` | write | INSERT INTO t VALUES (b'0'), (b'1'), (b'111111111') | {"affected": 3} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m9.2003` | `cas.T-type-bit.bit-hex-contrast-m9.2003.s04` | observe | SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1 | {"rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-auto-increment.0025` | `cas.T-type-bit.context-auto-increment.0025.s01` | define | CREATE TABLE t (b BIT(8) NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-bit.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-default-literal.0022` | `cas.T-type-bit.context-default-literal.0022.s01` | define | CREATE TABLE t (b BIT(8) DEFAULT b'10101010') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-foreign-key.0026` | `cas.T-type-bit.context-foreign-key.0026.s01` | define | CREATE TABLE p (b BIT(8) NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-foreign-key.0026` | `cas.T-type-bit.context-foreign-key.0026.s02` | define | CREATE TABLE t (b BIT(8), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-generated-source.0018` | `cas.T-type-bit.context-generated-source.0018.s01` | define | CREATE TABLE t (b BIT(8), g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-source.0018` | `cas.T-type-bit.context-generated-source.0018.s02` | write | INSERT INTO t(b) VALUES (b'10101010') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-source.0018` | `cas.T-type-bit.context-generated-source.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-stored-target.0017` | `cas.T-type-bit.context-generated-stored-target.0017.s01` | define | CREATE TABLE t (b BIT(8), g BIT(8) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-stored-target.0017` | `cas.T-type-bit.context-generated-stored-target.0017.s02` | write | INSERT INTO t(b) VALUES (b'10101010') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-stored-target.0017` | `cas.T-type-bit.context-generated-stored-target.0017.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-virtual-target.0016` | `cas.T-type-bit.context-generated-virtual-target.0016.s01` | define | CREATE TABLE t (b BIT(8), g BIT(8) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-virtual-target.0016` | `cas.T-type-bit.context-generated-virtual-target.0016.s02` | write | INSERT INTO t(b) VALUES (b'10101010') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-generated-virtual-target.0016` | `cas.T-type-bit.context-generated-virtual-target.0016.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-index-plain.0019` | `cas.T-type-bit.context-index-plain.0019.s01` | define | CREATE TABLE t (b BIT(8), KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-index-plain.0019` | `cas.T-type-bit.context-index-plain.0019.s02` | write | INSERT INTO t(b) VALUES (b'10101010') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-index-plain.0019` | `cas.T-type-bit.context-index-plain.0019.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-index-unique.0021` | `cas.T-type-bit.context-index-unique.0021.s01` | define | CREATE TABLE t (b BIT(8), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-partition-key.0027` | `cas.T-type-bit.context-partition-key.0027.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-prepare-binding.0032` | `cas.T-type-bit.context-prepare-binding.0032.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-prepare-binding.0032` | `cas.T-type-bit.context-prepare-binding.0032.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-prepare-binding.0032` | `cas.T-type-bit.context-prepare-binding.0032.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-primary-key.0024` | `cas.T-type-bit.context-primary-key.0024.s01` | define | CREATE TABLE t (b BIT(8) NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-routine-parameter.0031` | `cas.T-type-bit.context-routine-parameter.0031.s01` | define | CREATE PROCEDURE p(IN x BIT(8)) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-temporary-table.0030` | `cas.T-type-bit.context-temporary-table.0030.s01` | define | CREATE TEMPORARY TABLE tt (b BIT(8)) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-temporary-table.0030` | `cas.T-type-bit.context-temporary-table.0030.s02` | write | INSERT INTO tt VALUES (b'10101010') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-temporary-table.0030` | `cas.T-type-bit.context-temporary-table.0030.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-trigger-new-old.0028` | `cas.T-type-bit.context-trigger-new-old.0028.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-trigger-new-old.0028` | `cas.T-type-bit.context-trigger-new-old.0028.s03` | write | INSERT INTO t(b) VALUES (b'10101010') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-trigger-new-old.0028` | `cas.T-type-bit.context-trigger-new-old.0028.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.context-view-column.0029` | `cas.T-type-bit.context-view-column.0029.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.context-view-column.0029` | `cas.T-type-bit.context-view-column.0029.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.declaration.0001` | `cas.T-type-bit.declaration.0001.s01` | define | CREATE TABLE t (b BIT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.declaration.0001` | `cas.T-type-bit.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bit"}, {"t": "str", "v": "bit(1)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 1}, {"t": "any"}, {"t": "any"}, {" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bit"}, {"t": "str", "v": "bit(1)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 1}, {"t": "nu | match | 支持 |
| `cas.T-type-bit.declaration.0002` | `cas.T-type-bit.declaration.0002.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.declaration.0002` | `cas.T-type-bit.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bit"}, {"t": "str", "v": "bit(8)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 8}, {"t": "any"}, {"t": "any"}, {" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bit"}, {"t": "str", "v": "bit(8)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 8}, {"t": "nu | match | 支持 |
| `cas.T-type-bit.declaration.0003` | `cas.T-type-bit.declaration.0003.s01` | define | CREATE TABLE t (b BIT(64)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.declaration.0003` | `cas.T-type-bit.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bit"}, {"t": "str", "v": "bit(64)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 64}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bit"}, {"t": "str", "v": "bit(64)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 64}, {"t": " | match | 支持 |
| `cas.T-type-bit.declaration.0004` | `cas.T-type-bit.declaration.0004.s01` | define | CREATE TABLE t (b BIT(65)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "display_width"} | {"errno": 1439, "message": "Display width out of range for column 'b' (max = 64)", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1439, "Display width out of range  | match | 支持 |
| `cas.T-type-bit.declaration.0005` | `cas.T-type-bit.declaration.0005.s01` | define | CREATE TABLE t (b BIT(0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "invalid_size"} | {"errno": 3013, "message": "Invalid size for column 'b'.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 3013, "Invalid size for column 'b'."]]} | match | 支持 |

#### `clm.T-type-bit.hex-branch-and-byte-length-by-width`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.bit-hex-contrast-m1.2001` | `cas.T-type-bit.bit-hex-contrast-m1.2001.s01` | define | CREATE TABLE t (b BIT(1)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m1.2001` | `cas.T-type-bit.bit-hex-contrast-m1.2001.s02` | write | INSERT INTO t VALUES (b'0'), (b'1') | {"affected": 2} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m1.2001` | `cas.T-type-bit.bit-hex-contrast-m1.2001.s03` | read | SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t ORDER BY b + 0 | {"rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "00"}, {"t": "int", "v": 1}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "str", "v": "01"}, {"t": | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "00"}, {"t": "int", "v": 1}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "str", "v": "01"} | match | 支持 |
| `cas.T-type-bit.bit-hex-contrast-m64.2004` | `cas.T-type-bit.bit-hex-contrast-m64.2004.s01` | define | CREATE TABLE t (b BIT(64)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m64.2004` | `cas.T-type-bit.bit-hex-contrast-m64.2004.s02` | write | INSERT INTO t VALUES (b'0'), (b'1'), (b'1111111111111111111111111111111111111111111111111111111111111111') | {"affected": 3} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m64.2004` | `cas.T-type-bit.bit-hex-contrast-m64.2004.s03` | read | SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t ORDER BY b + 0 | {"rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "0000000000000000"}, {"t": "int", "v": 8}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "str", "v" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "0000000000000000"}, {"t": "int", "v": 8}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "st | match | 支持 |
| `cas.T-type-bit.bit-hex-contrast-m8.2002` | `cas.T-type-bit.bit-hex-contrast-m8.2002.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m8.2002` | `cas.T-type-bit.bit-hex-contrast-m8.2002.s02` | write | INSERT INTO t VALUES (b'0'), (b'1'), (b'10101010'), (b'11111111') | {"affected": 4} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m8.2002` | `cas.T-type-bit.bit-hex-contrast-m8.2002.s03` | read | SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t ORDER BY b + 0 | {"rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "00"}, {"t": "int", "v": 1}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "str", "v": "01"}, {"t": | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "00"}, {"t": "int", "v": 1}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "str", "v": "01"} | match | 支持 |
| `cas.T-type-bit.bit-hex-contrast-m9.2003` | `cas.T-type-bit.bit-hex-contrast-m9.2003.s01` | define | CREATE TABLE t (b BIT(9)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m9.2003` | `cas.T-type-bit.bit-hex-contrast-m9.2003.s02` | write | INSERT INTO t VALUES (b'0'), (b'1'), (b'111111111') | {"affected": 3} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-hex-contrast-m9.2003` | `cas.T-type-bit.bit-hex-contrast-m9.2003.s03` | read | SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t ORDER BY b + 0 | {"rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "0000"}, {"t": "int", "v": 2}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "str", "v": "0001"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "0"}, {"t": "str", "v": "0000"}, {"t": "int", "v": 2}, {"t": "int", "v": 0}], [{"t": "str", "v": "1"}, {"t": "str", "v": "00 | match | 支持 |

#### `clm.T-type-bit.integer-input-left-padded`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.bit-integer-input-m8.2005` | `cas.T-type-bit.bit-integer-input-m8.2005.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-integer-input-m8.2005` | `cas.T-type-bit.bit-integer-input-m8.2005.s02` | write | INSERT INTO t VALUES (5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-integer-input-m8.2005` | `cas.T-type-bit.bit-integer-input-m8.2005.s03` | read | SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t | {"rows": [[{"t": "str", "v": "5"}, {"t": "str", "v": "05"}, {"t": "int", "v": 1}, {"t": "int", "v": 5}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "5"}, {"t": "str", "v": "05"}, {"t": "int", "v": 1}, {"t": "int", "v": 5}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.value-boundary.0011` | `cas.T-type-bit.value-boundary.0011.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.value-boundary.0011` | `cas.T-type-bit.value-boundary.0011.s02` | write | INSERT INTO t VALUES (5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.value-boundary.0011` | `cas.T-type-bit.value-boundary.0011.s03` | read | SELECT HEX(b) FROM t | {"rows": [[{"t": "str", "v": "5"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "5"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.not-null-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.declaration.0006` | `cas.T-type-bit.declaration.0006.s01` | define | CREATE TABLE t (b BIT(8) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.declaration.0006` | `cas.T-type-bit.declaration.0006.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bit"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bit"}, {"t": "str", "v": "bit(8)"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 8}, {"t": "nul | match | 支持 |

#### `clm.T-type-bit.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.compare.0014` | `cas.T-type-bit.compare.0014.s02` | write | INSERT INTO t VALUES (1, NULL), (2, b'11111111'), (3, b'0'), (4, b'10101010') | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.compare.0014` | `cas.T-type-bit.compare.0014.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-bit.null-value-functions-return-null`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.bit-null-m8.2007` | `cas.T-type-bit.bit-null-m8.2007.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-null-m8.2007` | `cas.T-type-bit.bit-null-m8.2007.s02` | write | INSERT INTO t VALUES (NULL) | {"affected": 1} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-null-m8.2007` | `cas.T-type-bit.bit-null-m8.2007.s03` | read | SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0, b IS NULL, CHARSET(b), COLLATION(b) FROM t | {"rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 1}, {"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 1}, {"t": "str", "v": "binary"}, {"t": "str", "v": "binary"}]],  | match | 支持 |
| `cas.T-type-bit.value-boundary.0010` | `cas.T-type-bit.value-boundary.0010.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.value-boundary.0010` | `cas.T-type-bit.value-boundary.0010.s02` | write | INSERT INTO t VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.value-boundary.0010` | `cas.T-type-bit.value-boundary.0010.s03` | read | SELECT HEX(b) FROM t | null | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}]], "rows_truncated": false, "diagnostics": []} | observed | 观察 |

#### `clm.T-type-bit.octet-length-and-numeric-value`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.special-hex-vs-octet-length.0015` | `cas.T-type-bit.special-hex-vs-octet-length.0015.s02` | write | INSERT INTO t VALUES (b'0'), (b'10101010'), (b'11111111') | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.special-hex-vs-octet-length.0015` | `cas.T-type-bit.special-hex-vs-octet-length.0015.s03` | read | SELECT OCTET_LENGTH(b), b + 0, HEX(b) FROM t ORDER BY b + 0 | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 0}, {"t": "any"}], [{"t": "int", "v": 1}, {"t": "int", "v": 170}, {"t": "any"}], [{"t": "int", "v": 1}, {"t": | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 0}, {"t": "str", "v": "0"}], [{"t": "int", "v": 1}, {"t": "int", "v": 170}, {"t": "str", "v": "AA"}],  | match | 支持 |

#### `clm.T-type-bit.too-wide-value-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-bit.bit-too-wide-m8.2006` | `cas.T-type-bit.bit-too-wide-m8.2006.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.bit-too-wide-m8.2006` | `cas.T-type-bit.bit-too-wide-m8.2006.s02` | write | INSERT INTO t VALUES (b'100000000') | {"error_class": "data_too_long"} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-bit.bit-too-wide-m8.2006` | `cas.T-type-bit.bit-too-wide-m8.2006.s03` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-bit.value-boundary.0012` | `cas.T-type-bit.value-boundary.0012.s01` | define | CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 准备 |
| `cas.T-type-bit.value-boundary.0012` | `cas.T-type-bit.value-boundary.0012.s02` | write | INSERT INTO t VALUES (b'100000000') | {"error_class": "data_too_long"} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-bit.value-boundary.0012` | `cas.T-type-bit.value-boundary.0012.s03` | read | SELECT HEX(b) FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-bit.context-observed | BIT 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=BIT；contexts=default-expression / index-prefix | `run.T-type-bit.20261215T024221Z.f763` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |
| clm.T-type-bit.integer-and-overflow-observed | 整数写入 BIT 与超出 M 位的位串行为：fix-03 任务 23 已在 spec 中为 lvl.T-type-bit.value.integer-input 与 lvl.T-type-bit.value.too-wide 补上独立判据（HEX 数值分支回读 '5'；严格模式拒绝并报 data_too_long=1406）。本结论仍按 observed 登记，状态须由集成人重新生成 catalog/claims 并复跑后重判。 | type=BIT(8) | `run.T-type-bit.20261215T024221Z.f763` | 7 | 0 | 整例（未迁移） 7、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-bit.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-bit.integer-and-overflow-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-bit.hex-leading-zeros | HEX(BIT 列) 在 8.0.22 上返回不带前导零的十六进制：BIT(8) 写入 b'0' 后 HEX(b) 回读为 '0'，与按“字符串参数每字节两位十六进制”推出的 '00' 不一致（分歧）；字节长度改由 OCTET_LENGTH(b) 给出（见结论 octet-length-and-numeric-value）。 | type=BIT(8)；declaration=BIT(8)（可空）；sql_mode=strict；input=b'0'；readback=HEX(b) | `run.T-type-bit.20261215T024221Z.f763` | 1 | 1 | 反证 1、声明用途≠实际用途 1 | `cas.T-type-bit.value-boundary.0008.s03` |

- `clm.T-type-bit.hex-leading-zeros` 分歧依据：手册 HEX() 对字符串参数按字节输出两位十六进制；实测 BIT 列按数值输出且无前导零。

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-bit.context-default-expression.0023 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-bit.context-index-prefix.0020 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-bit.value-boundary.0008 | mismatch | success | SELECT HEX(b) FROM t -> [{'check': 'errno', 'expected': 0, 'actual': 0, 'ok': True}, {'check': 'rows |
| cas.T-type-bit.value-boundary.0010 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-bit
python3 -m lab.mysql8022.run --package T-type-bit
python3 -m tools.compare_runs --package T-type-bit
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-bit.20261213T142645Z.c485 | 2026-12-13T14:26:47Z | 2026-12-13T14:26:47Z | 32 |
| run.T-type-bit.20261213T142906Z.d369 | 2026-12-13T14:29:08Z | 2026-12-13T14:29:08Z | 32 |
| run.T-type-bit.20261213T150938Z.e165 | 2026-12-13T15:09:39Z | 2026-12-13T15:09:40Z | 32 |
| run.T-type-bit.20261213T151216Z.1793 | 2026-12-13T15:12:18Z | 2026-12-13T15:12:19Z | 32 |
| run.T-type-bit.20261213T153937Z.1e51 | 2026-12-13T15:39:38Z | 2026-12-13T15:39:39Z | 32 |
| run.T-type-bit.20261213T153940Z.f0bc | 2026-12-13T15:39:42Z | 2026-12-13T15:39:42Z | 32 |
| run.T-type-bit.20261214T040615Z.5356 | 2026-12-14T04:06:16Z | 2026-12-14T04:06:17Z | 32 |
| run.T-type-bit.20261214T040618Z.feb5 | 2026-12-14T04:06:19Z | 2026-12-14T04:06:20Z | 32 |
| run.T-type-bit.20261214T152755Z.60ed | 2026-12-14T15:27:57Z | 2026-12-14T15:27:58Z | 32 |
| run.T-type-bit.20261214T152759Z.49b1 | 2026-12-14T15:28:00Z | 2026-12-14T15:28:01Z | 32 |
| run.T-type-bit.20261215T024218Z.8c31 | 2026-12-15T02:42:19Z | 2026-12-15T02:42:20Z | 39 |
| run.T-type-bit.20261215T024221Z.f763 | 2026-12-15T02:42:23Z | 2026-12-15T02:42:24Z | 39 |
