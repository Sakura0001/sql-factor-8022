# T-type-tinyint · TINYINT（numeric-integer）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：TINYINT
- **别名/同义词**：TINYINT
- **存储**：{"value": 1, "source": "manual"}
- **取值范围**：{"signed": [-128, 127], "unsigned": [0, 255], "source": "manual"}
- **参数**：[{"name": "M", "meaning": "显示宽度（8.0.17 起弃用）", "valid": [0, 255], "default": null}]
- **修饰符**：UNSIGNED、ZEROFILL、NOT NULL、DEFAULT、AUTO_INCREMENT
- **字符集适用**：False
- **回读表达式**：`b`
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/integer-types.html（取值范围与存储字节；8.0 手册跨补丁更新，仅作候选来源）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| TINYINT | accept | {"data_type": "tinyint", "column_type": "tinyint", "is_nullable": "YES", "numeric_precision": 3, "numeric_scale": 0} | 手册：默认有符号；NUMERIC_PRECISION 等于有符号最大值的十进制位数 |
| TINYINT UNSIGNED | accept | {"data_type": "tinyint", "column_type": "tinyint unsigned", "is_nullable": "YES"} | 手册：UNSIGNED 使下界为 0 |
| TINYINT(4) | accept | {"data_type": "tinyint", "column_type": "tinyint"} | 8.0.17 起显示宽度弃用，COLUMN_TYPE 不再显示宽度 |
| TINYINT NOT NULL | accept | {"data_type": "tinyint", "is_nullable": "NO"} | NOT NULL 改变 IS_NULLABLE |
| TINYINT(4) ZEROFILL | accept | {"data_type": "tinyint"} | ZEROFILL 隐含 UNSIGNED；COLUMN_TYPE 形式按观察记录 |
| TINYINT(999) | reject | — | 显示宽度上限 255 |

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
| min | -128 | strict | accept | -128 | 手册：有符号下界 |
| max | 127 | strict | accept | 127 | 手册：有符号上界 |
| below-min-strict | -129 | strict | reject（errno 1264） | — | 严格模式越界报 1264 Out of range value |
| below-min-loose | -129 | loose | accept | -128 | 非严格模式截断到边界并告警 |
| above-max-strict | 128 | strict | reject（errno 1264） | — | 严格模式越界报 1264 |
| above-max-loose | 128 | loose | accept | 127 | 非严格模式截断到边界并告警 |
| zero | 0 | strict | accept | 0 |  |
| negative-zero | -0 | strict | accept | 0 |  |
| null | NULL | strict | accept | — |  |
| text-numeric | '12' | strict | accept | 12 | 文本按隐式转换写入 |
| text-prefix-strict | '12abc' | strict | either | — | 前缀数字加非法尾部的严格模式行为按观察记录 |
| text-prefix-loose | '12abc' | loose | either | — | 前缀数字加非法尾部的非严格模式行为按观察记录 |
| text-invalid-strict | 'abc' | strict | reject（errno 1366） | — | 严格模式非法整数报 1366 |
| text-invalid-loose | 'abc' | loose | accept | 0 | 非严格模式写入 0 并告警 |
| decimal-input | 1.5 | strict | either | — | 小数写入整数列的行为按观察记录 |
| unsigned-max | 255 | strict | accept | 255 | 手册：无符号上界 |
| unsigned-min | 0 | strict | accept | 0 |  |
| unsigned-below-min | -1 | strict | reject（errno 1264） | — | 无符号下界为 0 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-tinyint.compare | TINYINT 比较与排序 | none | 1 | `order-with-null` | TINYINT 的比较与排序 |
| fac.T-type-tinyint.context | TINYINT 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | TINYINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-tinyint.conversion | TINYINT 隐式转换 | none | 1 | `text-to-int-loose` | 写入 TINYINT 时的隐式转换 |
| fac.T-type-tinyint.declaration | TINYINT 声明形式 | none | 6 | `bare`, `display-width`, `not-null`, `unsigned`, `width-too-large`, `zerofill` | TINYINT 列的声明写法 |
| fac.T-type-tinyint.deep-auto-increment | TINYINT AUTO_INCREMENT 深度场景 | none | 8 | `ai-basic-sequence`, `ai-explicit-negative`, `ai-explicit-positive`, `ai-requires-key`, `ai-unsigned-upper-bound`, `ai-upper-bound`, `ai-zero-default`, `ai-zero-no-auto-value-on-zero` | TINYINT 自增列的声明、键要求、写入值与类型上界 |
| fac.T-type-tinyint.deep-context | TINYINT 其他上下文深度场景 | none | 10 | `ctx-check-constraint`, `ctx-default-expression`, `ctx-default-literal`, `ctx-function`, `ctx-not-null-null-rejected`, `ctx-partition-key`, `ctx-prepared-statement`, `ctx-procedure`, `ctx-temp-table`, `ctx-view` | TINYINT 在默认值、表达式默认值、CHECK、分区、视图、存储过程、存储函数、临时表、预处理语句中的行为 |
| fac.T-type-tinyint.deep-gen | TINYINT 生成列深度场景 | none | 9 | `gen-default-write`, `gen-explicit-write-insert-rejected`, `gen-explicit-write-update-rejected`, `gen-non-identity-overflow`, `gen-source-column`, `gen-stored-identity-signed`, `gen-stored-non-identity`, `gen-virtual-identity-signed`, `gen-virtual-identity-unsigned` | TINYINT 作为 VIRTUAL/STORED 生成列的结果类型，或作为生成列表达式的来源列 |
| fac.T-type-tinyint.deep-index | TINYINT 索引与约束深度场景 | none | 9 | `fk-parent-delete-restrict`, `fk-parent-missing`, `fk-parent-update-restrict`, `idx-composite`, `idx-plain-and-query`, `idx-prefix-not-applicable`, `idx-primary-duplicate`, `idx-primary-null`, `idx-unique-null` | TINYINT 在普通索引、主键、唯一索引、联合索引、前缀索引、外键中的行为 |
| fac.T-type-tinyint.deep-trigger | TINYINT 触发器深度场景 | none | 10 | `trg-after-insert`, `trg-after-update`, `trg-before-insert`, `trg-before-update`, `trg-before-update-assign`, `trg-delete`, `trg-generated-column-assign`, `trg-generated-column-read`, `trg-new-in-after-delete`, `trg-old-in-before-insert` | TINYINT 普通列或生成列在 BEFORE/AFTER INSERT/UPDATE/DELETE 触发器中的读写 |
| fac.T-type-tinyint.deep-value | TINYINT 取值与转换深度场景 | none | 3 | `val-decimal-rounding`, `val-invalid-text-loose`, `val-invalid-text-strict` | 向 TINYINT 写入非法文本、小数等需要转换的值时的实际行为 |
| fac.T-type-tinyint.value | TINYINT 写入值 | none | 18 | `above-max-loose`*, `above-max-strict`*, `below-min-loose`*, `below-min-strict`*, `decimal-input`, `max`*, `min`*, `negative-zero`, `null`*, `text-invalid-loose`, `text-invalid-strict`, `text-numeric` … 共 18 个 | 写入 TINYINT 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-tinyint.context-auto-increment | TINYINT 列可以声明 AUTO_INCREMENT：CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC 在 8.0.22 上被接受（无错误）。本结论只覆盖声明本身，不涉及自增取值、索引或约束行为。 | type=TINYINT；context=AUTO_INCREMENT；declaration=TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.context-auto-increment.0036.s01` |
| clm.T-type-tinyint.context-default-and-key | TINYINT 列可使用 DEFAULT 字面量：CREATE TABLE t (b TINYINT DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.context-default-literal.0033.s01` |
| clm.T-type-tinyint.context-foreign-key | TINYINT 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.context-foreign-key.0037.s01`, `cas.T-type-tinyint.context-foreign-key.0037.s02` |
| clm.T-type-tinyint.context-generated-columns | TINYINT 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-tinyint.20261215T051100Z.5f02` | 3 | 9 | 支持 9 | `cas.T-type-tinyint.context-generated-source.0029.s01`, `cas.T-type-tinyint.context-generated-source.0029.s02`, `cas.T-type-tinyint.context-generated-source.0029.s03` |
| clm.T-type-tinyint.context-index-plain | TINYINT 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.context-index-plain.0030.s01`, `cas.T-type-tinyint.context-index-plain.0030.s02`, `cas.T-type-tinyint.context-index-plain.0030.s03` |
| clm.T-type-tinyint.context-index-unique | TINYINT 列可作为唯一索引列：CREATE TABLE t (b TINYINT, UNIQUE KEY u(b)) 声明被接受。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.context-index-unique.0032.s01` |
| clm.T-type-tinyint.context-partition-key | TINYINT 列可作为 KEY 分区键：CREATE TABLE t (b TINYINT) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.context-partition-key.0038.s01` |
| clm.T-type-tinyint.context-prepare-binding | TINYINT 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.context-prepare-binding.0043.s02`, `cas.T-type-tinyint.context-prepare-binding.0043.s04`, `cas.T-type-tinyint.context-prepare-binding.0043.s05` |
| clm.T-type-tinyint.context-primary-key | TINYINT 列可作为主键：CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) 声明被接受。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.context-primary-key.0035.s01` |
| clm.T-type-tinyint.context-routine-parameter | TINYINT 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.context-routine-parameter.0042.s01` |
| clm.T-type-tinyint.context-temporary-table | TINYINT 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.context-temporary-table.0041.s01`, `cas.T-type-tinyint.context-temporary-table.0041.s02`, `cas.T-type-tinyint.context-temporary-table.0041.s03` |
| clm.T-type-tinyint.context-trigger-new | TINYINT 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.context-trigger-new-old.0039.s02`, `cas.T-type-tinyint.context-trigger-new-old.0039.s03`, `cas.T-type-tinyint.context-trigger-new-old.0039.s04` |
| clm.T-type-tinyint.context-view-column | TINYINT 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=TINYINT；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.context-view-column.0040.s01`, `cas.T-type-tinyint.context-view-column.0040.s02` |
| clm.T-type-tinyint.declaration-forms | TINYINT 在 8.0.22 上可声明为裸类型、UNSIGNED、显示宽度与 NOT NULL：四种声明的建表都被接受；information_schema 中 DATA_TYPE 均为 tinyint，TINYINT(4) 的 COLUMN_TYPE 为 tinyint（不含显示宽度），UNSIGNED 形式的 COLUMN_TYPE 为 tinyint unsigned，NOT NULL 形式的 IS_NULLABLE 为 NO。 | type=TINYINT；declarations=bare / unsigned / display-width / not-null；sql_mode=instance-default | `run.T-type-tinyint.20261215T051100Z.5f02` | 4 | 8 | 支持 8 | `cas.T-type-tinyint.declaration.0001.s01`, `cas.T-type-tinyint.declaration.0001.s02`, `cas.T-type-tinyint.declaration.0002.s01` |
| clm.T-type-tinyint.deep-ai-basic-sequence | TINYINT 样例中，空表自增主键一次插入三个 NULL，得到 1、2、3。 | case_id=cas.T-type-tinyint.ai-basic-sequence.1019；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.ai-basic-sequence.1019.s01`, `cas.T-type-tinyint.ai-basic-sequence.1019.s02`, `cas.T-type-tinyint.ai-basic-sequence.1019.s03` |
| clm.T-type-tinyint.deep-ai-explicit-positive | TINYINT 样例中，空表自增主键先写 10 再写 NULL，得到 10、11。 | case_id=cas.T-type-tinyint.ai-explicit-positive.1020；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.ai-explicit-positive.1020.s01`, `cas.T-type-tinyint.ai-explicit-positive.1020.s02`, `cas.T-type-tinyint.ai-explicit-positive.1020.s03` |
| clm.T-type-tinyint.deep-ai-requires-key | TINYINT 样例中，只声明一个无键的 NOT NULL AUTO_INCREMENT 列，建表被拒。 | case_id=cas.T-type-tinyint.ai-requires-key.1024；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.ai-requires-key.1024.s01` |
| clm.T-type-tinyint.deep-ai-zero-default | TINYINT 样例中，默认模式下向空表自增主键写 0，回读 1。 | case_id=cas.T-type-tinyint.ai-zero-default.1022；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.ai-zero-default.1022.s01`, `cas.T-type-tinyint.ai-zero-default.1022.s02`, `cas.T-type-tinyint.ai-zero-default.1022.s03` |
| clm.T-type-tinyint.deep-ai-zero-no-auto-value-on-zero | TINYINT 样例中，会话加入 NO_AUTO_VALUE_ON_ZERO 后向空表自增主键写 0，回读 0。 | case_id=cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023；sql_mode=instance-default + NO_AUTO_VALUE_ON_ZERO；definition=CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023.s01`, `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023.s02`, `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023.s03` |
| clm.T-type-tinyint.deep-ctx-check-constraint | TINYINT 样例中，CHECK (b >= 0) 接受 1，拒绝 -1，表内仍有一行，元数据包含约束 chk。 | case_id=cas.T-type-tinyint.ctx-check-constraint.1042；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, CONSTRAINT chk CHECK (b >= 0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 5 | 支持 5 | `cas.T-type-tinyint.ctx-check-constraint.1042.s01`, `cas.T-type-tinyint.ctx-check-constraint.1042.s02`, `cas.T-type-tinyint.ctx-check-constraint.1042.s03` |
| clm.T-type-tinyint.deep-ctx-default-expression | TINYINT 样例中，DEFAULT (-128) 在缺省写入时得到 -128，EXTRA 为 DEFAULT_GENERATED。 | case_id=cas.T-type-tinyint.ctx-default-expression.1040；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT DEFAULT (-128)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.ctx-default-expression.1040.s01`, `cas.T-type-tinyint.ctx-default-expression.1040.s02`, `cas.T-type-tinyint.ctx-default-expression.1040.s03` |
| clm.T-type-tinyint.deep-ctx-default-literal | TINYINT 样例中，DEFAULT -128 在缺省写入时得到 -128，元数据默认值为 -128，EXTRA 为空串。 | case_id=cas.T-type-tinyint.ctx-default-literal.1039；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT DEFAULT -128) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.ctx-default-literal.1039.s01`, `cas.T-type-tinyint.ctx-default-literal.1039.s02`, `cas.T-type-tinyint.ctx-default-literal.1039.s03` |
| clm.T-type-tinyint.deep-ctx-function | TINYINT 样例中，返回 TINYINT 的函数计算 x*2，f(63)=126，f(64) 越界被拒，之后 f(-64)=-128。 | case_id=cas.T-type-tinyint.ctx-function.1046；sql_mode=instance-default；definition=CREATE FUNCTION f(x TINYINT) RETURNS TINYINT DETERMINISTIC RETURN x * 2 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.ctx-function.1046.s01`, `cas.T-type-tinyint.ctx-function.1046.s02`, `cas.T-type-tinyint.ctx-function.1046.s03` |
| clm.T-type-tinyint.deep-ctx-not-null-null-rejected | TINYINT 样例中，NOT NULL DEFAULT 0 列已有一行，显式写 NULL 被拒，行数仍为 1。 | case_id=cas.T-type-tinyint.ctx-not-null-null-rejected.1041；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.ctx-not-null-null-rejected.1041.s01`, `cas.T-type-tinyint.ctx-not-null-null-rejected.1041.s02`, `cas.T-type-tinyint.ctx-not-null-null-rejected.1041.s03` |
| clm.T-type-tinyint.deep-ctx-partition-key | TINYINT 样例中，KEY(b) 两分区表接受 -128、0、127 三行，元数据列出两个分区。未验证行的分区归属。 | case_id=cas.T-type-tinyint.ctx-partition-key.1043；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.ctx-partition-key.1043.s01`, `cas.T-type-tinyint.ctx-partition-key.1043.s02`, `cas.T-type-tinyint.ctx-partition-key.1043.s03` |
| clm.T-type-tinyint.deep-ctx-prepared-statement | TINYINT 样例中，SQL 级 PREPARE 绑定两次插入后读回 -128、127。范围限 SQL 级会话变量绑定。 | case_id=cas.T-type-tinyint.ctx-prepared-statement.1048；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.ctx-prepared-statement.1048.s01`, `cas.T-type-tinyint.ctx-prepared-statement.1048.s02`, `cas.T-type-tinyint.ctx-prepared-statement.1048.s03` |
| clm.T-type-tinyint.deep-ctx-procedure | TINYINT 样例中，存储过程使用 TINYINT IN 和 OUT 参数，输入 126 执行加一后读回 127。 | case_id=cas.T-type-tinyint.ctx-procedure.1045；sql_mode=instance-default；definition=CREATE PROCEDURE sp(IN x TINYINT, OUT y TINYINT) BEGIN SET y = x + 1; END | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.ctx-procedure.1045.s01`, `cas.T-type-tinyint.ctx-procedure.1045.s02`, `cas.T-type-tinyint.ctx-procedure.1045.s03` |
| clm.T-type-tinyint.deep-ctx-temp-table | TINYINT 样例中，临时表 tt 的整数列可写入并回读 -128、127。 | case_id=cas.T-type-tinyint.ctx-temp-table.1047；sql_mode=instance-default；definition=CREATE TEMPORARY TABLE tt (b TINYINT) | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.ctx-temp-table.1047.s01`, `cas.T-type-tinyint.ctx-temp-table.1047.s02`, `cas.T-type-tinyint.ctx-temp-table.1047.s03` |
| clm.T-type-tinyint.deep-ctx-view | TINYINT 样例中，视图读回 -128、127，视图列 DATA_TYPE 为 tinyint。 | case_id=cas.T-type-tinyint.ctx-view.1044；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 5 | 支持 5 | `cas.T-type-tinyint.ctx-view.1044.s01`, `cas.T-type-tinyint.ctx-view.1044.s02`, `cas.T-type-tinyint.ctx-view.1044.s03` |
| clm.T-type-tinyint.deep-fk-parent-delete-restrict | TINYINT 样例中，子表引用父键 1，未指定级联动作时删除该父行被拒，父子表各保留一行。 | case_id=cas.T-type-tinyint.fk-parent-delete-restrict.1034；sql_mode=instance-default；definition=CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s01`, `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s02`, `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s03` |
| clm.T-type-tinyint.deep-fk-parent-missing | TINYINT 样例中，父表仅含 1，子表写 2 被拒且表仍为空，随后写 1 成功并回读为 1。 | case_id=cas.T-type-tinyint.fk-parent-missing.1033；sql_mode=instance-default；definition=CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.fk-parent-missing.1033.s01`, `cas.T-type-tinyint.fk-parent-missing.1033.s02`, `cas.T-type-tinyint.fk-parent-missing.1033.s03` |
| clm.T-type-tinyint.deep-fk-parent-update-restrict | TINYINT 样例中，子表引用父键 1，未指定级联动作时把父键更新为 2 被拒，父子表值仍为 1。 | case_id=cas.T-type-tinyint.fk-parent-update-restrict.1035；sql_mode=instance-default；definition=CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s01`, `cas.T-type-tinyint.fk-parent-update-restrict.1035.s02`, `cas.T-type-tinyint.fk-parent-update-restrict.1035.s03` |
| clm.T-type-tinyint.deep-gen-default-write | TINYINT 样例中，给 VIRTUAL g AS (b) 显式写 DEFAULT 且 b=5，回读 (b,g) 为 (5,5)。 | case_id=cas.T-type-tinyint.gen-default-write.1005；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.gen-default-write.1005.s01`, `cas.T-type-tinyint.gen-default-write.1005.s02`, `cas.T-type-tinyint.gen-default-write.1005.s03` |
| clm.T-type-tinyint.deep-gen-explicit-write-insert-rejected | TINYINT 样例中，向 VIRTUAL g AS (b) 显式 INSERT (b,g)=(1,2) 被拒，表仍为空。 | case_id=cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006.s01`, `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006.s02`, `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006.s03` |
| clm.T-type-tinyint.deep-gen-explicit-write-update-rejected | TINYINT 样例中，在 (b,g)=(5,5) 上显式 UPDATE 虚拟生成列 g=1 被拒，回读仍为 (5,5)。 | case_id=cas.T-type-tinyint.gen-explicit-write-update-rejected.1007；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007.s01`, `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007.s02`, `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007.s03` |
| clm.T-type-tinyint.deep-gen-non-identity-overflow | TINYINT 样例中，VIRTUAL g AS (b+1) 在 b=126 时得到 127。写入导致 g=128 的行被拒，表内仍为一行。 | case_id=cas.T-type-tinyint.gen-non-identity-overflow.1003；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b + 1) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 5 | 支持 5 | `cas.T-type-tinyint.gen-non-identity-overflow.1003.s01`, `cas.T-type-tinyint.gen-non-identity-overflow.1003.s02`, `cas.T-type-tinyint.gen-non-identity-overflow.1003.s03` |
| clm.T-type-tinyint.deep-gen-source-column | TINYINT 样例中，VIRTUAL g AS (b) 可供下一列 h AS (g*2) 引用。b 从 10 改成 -64 后 h 从 20 变为 -128。 | case_id=cas.T-type-tinyint.gen-source-column.1004；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL, h TINYINT GENERATED ALWAYS AS (g * 2) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 5 | 支持 5 | `cas.T-type-tinyint.gen-source-column.1004.s01`, `cas.T-type-tinyint.gen-source-column.1004.s02`, `cas.T-type-tinyint.gen-source-column.1004.s03` |
| clm.T-type-tinyint.deep-gen-stored-identity-signed | TINYINT 样例中，STORED g AS (b) 在 -128、0、127 三行上等于 b。将 0 更新为 1 后，g 也为 1。 | case_id=cas.T-type-tinyint.gen-stored-identity-signed.1001；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 6 | 支持 6 | `cas.T-type-tinyint.gen-stored-identity-signed.1001.s01`, `cas.T-type-tinyint.gen-stored-identity-signed.1001.s02`, `cas.T-type-tinyint.gen-stored-identity-signed.1001.s03` |
| clm.T-type-tinyint.deep-gen-stored-non-identity | TINYINT 样例中，STORED g AS (b*2) 在 b=63 时为 126，更新 b=-64 后为 -128。 | case_id=cas.T-type-tinyint.gen-stored-non-identity.1008；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b * 2) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 5 | 支持 5 | `cas.T-type-tinyint.gen-stored-non-identity.1008.s01`, `cas.T-type-tinyint.gen-stored-non-identity.1008.s02`, `cas.T-type-tinyint.gen-stored-non-identity.1008.s03` |
| clm.T-type-tinyint.deep-gen-virtual-identity-signed | TINYINT 样例中，VIRTUAL g AS (b) 随 b 从 -128 更新到 127，再更新到 NULL，每次 g 均与 b 相同。 | case_id=cas.T-type-tinyint.gen-virtual-identity-signed.1000；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 8 | 支持 8 | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s01`, `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s02`, `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s03` |
| clm.T-type-tinyint.deep-gen-virtual-identity-unsigned | TINYINT 样例中，无符号 VIRTUAL g AS (b) 对 0 和 255 原样返回，列类型包含 unsigned。 | case_id=cas.T-type-tinyint.gen-virtual-identity-unsigned.1002；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT UNSIGNED, g TINYINT UNSIGNED GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002.s01`, `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002.s02`, `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002.s03` |
| clm.T-type-tinyint.deep-idx-composite | TINYINT 样例中，联合索引元数据列序为 a、b。按 a=1 查询得到 (1,1) 和 (1,2)。未判定执行计划。 | case_id=cas.T-type-tinyint.idx-composite.1031；sql_mode=instance-default；definition=CREATE TABLE t (a TINYINT, b TINYINT, KEY i(a, b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.idx-composite.1031.s01`, `cas.T-type-tinyint.idx-composite.1031.s02`, `cas.T-type-tinyint.idx-composite.1031.s03` |
| clm.T-type-tinyint.deep-idx-plain-and-query | TINYINT 样例中，普通索引 i(b) 的 NON_UNIQUE=1，三行中按 b=0 查询得到 id=2。未判定执行计划。 | case_id=cas.T-type-tinyint.idx-plain-and-query.1027；sql_mode=instance-default；definition=CREATE TABLE t (id INT PRIMARY KEY, b TINYINT, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.idx-plain-and-query.1027.s01`, `cas.T-type-tinyint.idx-plain-and-query.1027.s02`, `cas.T-type-tinyint.idx-plain-and-query.1027.s03` |
| clm.T-type-tinyint.deep-idx-prefix-not-applicable | TINYINT 样例中，用 KEY i(b(4)) 为整数列定义前缀索引，建表被拒。 | case_id=cas.T-type-tinyint.idx-prefix-not-applicable.1032；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, KEY i(b(4))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.idx-prefix-not-applicable.1032.s01` |
| clm.T-type-tinyint.deep-idx-primary-duplicate | TINYINT 样例中，主键第二次写入 1 被拒，行数仍为 1。 | case_id=cas.T-type-tinyint.idx-primary-duplicate.1028；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 4 | 支持 4 | `cas.T-type-tinyint.idx-primary-duplicate.1028.s01`, `cas.T-type-tinyint.idx-primary-duplicate.1028.s02`, `cas.T-type-tinyint.idx-primary-duplicate.1028.s03` |
| clm.T-type-tinyint.deep-idx-primary-null | TINYINT 样例中，向非空主键写入 NULL 被拒，表仍为空。 | case_id=cas.T-type-tinyint.idx-primary-null.1029；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.idx-primary-null.1029.s01`, `cas.T-type-tinyint.idx-primary-null.1029.s02`, `cas.T-type-tinyint.idx-primary-null.1029.s03` |
| clm.T-type-tinyint.deep-idx-unique-null | TINYINT 样例中，唯一索引接受 1、NULL、NULL，重复写 1 被拒，表内仍有三行。 | case_id=cas.T-type-tinyint.idx-unique-null.1030；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 5 | 支持 5 | `cas.T-type-tinyint.idx-unique-null.1030.s01`, `cas.T-type-tinyint.idx-unique-null.1030.s02`, `cas.T-type-tinyint.idx-unique-null.1030.s03` |
| clm.T-type-tinyint.deep-trg-after-insert | TINYINT 样例中，AFTER INSERT 对 -128 和 127 各记一条 NEW.b，日志共两行。 | case_id=cas.T-type-tinyint.trg-after-insert.1010；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 6 | 支持 6 | `cas.T-type-tinyint.trg-after-insert.1010.s01`, `cas.T-type-tinyint.trg-after-insert.1010.s02`, `cas.T-type-tinyint.trg-after-insert.1010.s03` |
| clm.T-type-tinyint.deep-trg-after-update | TINYINT 样例中，AFTER UPDATE 将 OLD.b 与 NEW.b 记为 10 和 -128，更新后表值为 -128。 | case_id=cas.T-type-tinyint.trg-after-update.1012；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.trg-after-update.1012.s01`, `cas.T-type-tinyint.trg-after-update.1012.s02`, `cas.T-type-tinyint.trg-after-update.1012.s03` |
| clm.T-type-tinyint.deep-trg-before-insert | TINYINT 样例中，BEFORE INSERT 将 NEW.b 加 1。输入 10 后表值和日志值均为 11，日志一行。 | case_id=cas.T-type-tinyint.trg-before-insert.1009；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.trg-before-insert.1009.s01`, `cas.T-type-tinyint.trg-before-insert.1009.s02`, `cas.T-type-tinyint.trg-before-insert.1009.s03` |
| clm.T-type-tinyint.deep-trg-before-update | TINYINT 样例中，BEFORE UPDATE 将 OLD.b 与 NEW.b 记为 10 和 20，更新后表值为 20。 | case_id=cas.T-type-tinyint.trg-before-update.1011；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.trg-before-update.1011.s01`, `cas.T-type-tinyint.trg-before-update.1011.s02`, `cas.T-type-tinyint.trg-before-update.1011.s03` |
| clm.T-type-tinyint.deep-trg-before-update-assign | TINYINT 样例中，BEFORE UPDATE 将 NEW.b 翻倍，更新请求值 61，日志和表内值均为 122。 | case_id=cas.T-type-tinyint.trg-before-update-assign.1013；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 7 | 支持 7 | `cas.T-type-tinyint.trg-before-update-assign.1013.s01`, `cas.T-type-tinyint.trg-before-update-assign.1013.s02`, `cas.T-type-tinyint.trg-before-update-assign.1013.s03` |
| clm.T-type-tinyint.deep-trg-delete | TINYINT 样例中，删除值 7 时 BEFORE DELETE 和 AFTER DELETE 各记录一次 OLD.b=7，删除后表为空。 | case_id=cas.T-type-tinyint.trg-delete.1014；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 8 | 支持 8 | `cas.T-type-tinyint.trg-delete.1014.s01`, `cas.T-type-tinyint.trg-delete.1014.s02`, `cas.T-type-tinyint.trg-delete.1014.s03` |
| clm.T-type-tinyint.deep-trg-new-in-after-delete | TINYINT 样例中，AFTER DELETE 触发器引用 NEW.b，创建触发器时被拒。 | case_id=cas.T-type-tinyint.trg-new-in-after-delete.1016；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.trg-new-in-after-delete.1016.s01`, `cas.T-type-tinyint.trg-new-in-after-delete.1016.s02` |
| clm.T-type-tinyint.deep-trg-old-in-before-insert | TINYINT 样例中，BEFORE INSERT 触发器引用 OLD.b，创建触发器时被拒。 | case_id=cas.T-type-tinyint.trg-old-in-before-insert.1015；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.trg-old-in-before-insert.1015.s01`, `cas.T-type-tinyint.trg-old-in-before-insert.1015.s02` |
| clm.T-type-tinyint.deep-val-decimal-rounding | TINYINT 样例中，写入 1.5、-1.5、2.5 后，按值排序回读 -2、2、3。 | case_id=cas.T-type-tinyint.val-decimal-rounding.1038；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.val-decimal-rounding.1038.s01`, `cas.T-type-tinyint.val-decimal-rounding.1038.s02`, `cas.T-type-tinyint.val-decimal-rounding.1038.s03` |
| clm.T-type-tinyint.deep-val-invalid-text-loose | TINYINT 样例中，非严格模式写入 '12abc' 得到告警 1265，回读 12。 | case_id=cas.T-type-tinyint.val-invalid-text-loose.1037；sql_mode='NO_ENGINE_SUBSTITUTION'；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.val-invalid-text-loose.1037.s01`, `cas.T-type-tinyint.val-invalid-text-loose.1037.s02`, `cas.T-type-tinyint.val-invalid-text-loose.1037.s03` |
| clm.T-type-tinyint.deep-val-invalid-text-strict | TINYINT 样例中，严格模式向整数列写入 '12abc' 被拒，表仍为空。 | case_id=cas.T-type-tinyint.val-invalid-text-strict.1036；sql_mode='STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'；definition=CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 3 | 支持 3 | `cas.T-type-tinyint.val-invalid-text-strict.1036.s01`, `cas.T-type-tinyint.val-invalid-text-strict.1036.s02`, `cas.T-type-tinyint.val-invalid-text-strict.1036.s03` |
| clm.T-type-tinyint.display-width-too-large | TINYINT(999) 的建表在 8.0.22 上被拒绝：步骤 s01 的独立判据为 error_class=display_width（实测错误号 1439）。 | type=TINYINT(999)；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.declaration.0006.s01` |
| clm.T-type-tinyint.invalid-text | 向 TINYINT 写入非数字文本 'abc'，在严格模式下被拒绝并报 1366。 | type=TINYINT；declaration=裸类型（默认有符号，可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='abc' | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.value-boundary.0019.s02` |
| clm.T-type-tinyint.invalid-text-nonstrict | 在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下向 TINYINT 写入非数字文本 'abc'：语句成功并产生 1366 警告，列中实际保存的是 0。 | type=TINYINT；declaration=裸类型（默认有符号，可空）；sql_mode=NO_ENGINE_SUBSTITUTION；input='abc' | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.value-boundary.0020.s02`, `cas.T-type-tinyint.value-boundary.0020.s03` |
| clm.T-type-tinyint.null-order | TINYINT 升序排序（ORDER BY b, id）时 NULL 排在所有非 NULL 值之前，非 NULL 值按数值升序排列（-128 < 0 < 127）。 | type=TINYINT；declaration=裸类型 TINYINT（可空）；order=ORDER BY b, id；inputs=NULL / -128 / 0 / 127 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.compare.0025.s02`, `cas.T-type-tinyint.compare.0025.s03` |
| clm.T-type-tinyint.signed-out-of-range-nonstrict | 在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下向 TINYINT 写入越界值 -129、128：语句成功并产生 1264 警告，列中实际保存的是边界值 -128、127。 | type=TINYINT；declaration=裸类型（默认有符号，可空）；sql_mode=NO_ENGINE_SUBSTITUTION；inputs=-129 / 128 | `run.T-type-tinyint.20261215T051100Z.5f02` | 2 | 4 | 支持 4 | `cas.T-type-tinyint.value-boundary.0010.s02`, `cas.T-type-tinyint.value-boundary.0010.s03`, `cas.T-type-tinyint.value-boundary.0012.s02` |
| clm.T-type-tinyint.signed-out-of-range-strict | 向 TINYINT 写入越过有符号边界 -128..127 的值（-129、128），在严格模式下被拒绝并报 1264。 | type=TINYINT；declaration=裸类型（默认有符号，可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs=-129 / 128 | `run.T-type-tinyint.20261215T051100Z.5f02` | 2 | 2 | 支持 2 | `cas.T-type-tinyint.value-boundary.0009.s02`, `cas.T-type-tinyint.value-boundary.0011.s02` |
| clm.T-type-tinyint.signed-range | TINYINT 的手册有符号下界 -128 与上界 127 均可写入，并原样回读为同样的整数。 | type=TINYINT；declaration=裸类型（默认有符号，可空）；sql_mode=strict；inputs=-128 / 127 | `run.T-type-tinyint.20261215T051100Z.5f02` | 2 | 4 | 支持 4 | `cas.T-type-tinyint.value-boundary.0007.s02`, `cas.T-type-tinyint.value-boundary.0007.s03`, `cas.T-type-tinyint.value-boundary.0008.s02` |
| clm.T-type-tinyint.text-numeric-write | 严格模式下向 TINYINT 写入数字文本 '12' 成功（语句未报错），回读为整数 12。 | type=TINYINT；declaration=裸类型 TINYINT（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='12' | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.value-boundary.0016.s02`, `cas.T-type-tinyint.value-boundary.0016.s03` |
| clm.T-type-tinyint.unsigned-below-min-strict | 向 TINYINT UNSIGNED 写入低于下界 0 的值（-1），在严格模式下被拒绝并报 1264。 | type=TINYINT UNSIGNED；declaration=TINYINT UNSIGNED（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs=-1 | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 1 | 支持 1 | `cas.T-type-tinyint.value-boundary.0024.s02` |
| clm.T-type-tinyint.unsigned-range | TINYINT UNSIGNED 的手册下界 0 与上界 255 均可写入，并原样回读为同样的整数。 | type=TINYINT UNSIGNED；declaration=TINYINT UNSIGNED（可空）；sql_mode=strict；inputs=0 / 255 | `run.T-type-tinyint.20261215T051100Z.5f02` | 2 | 4 | 支持 4 | `cas.T-type-tinyint.value-boundary.0022.s02`, `cas.T-type-tinyint.value-boundary.0022.s03`, `cas.T-type-tinyint.value-boundary.0023.s02` |
| clm.T-type-tinyint.zero-and-negative-zero | 严格模式下向 TINYINT 写入 0 与 -0 均成功（语句未报错），回读均为整数 0。 | type=TINYINT；declaration=裸类型 TINYINT（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs=0 / -0 | `run.T-type-tinyint.20261215T051100Z.5f02` | 2 | 4 | 支持 4 | `cas.T-type-tinyint.value-boundary.0013.s02`, `cas.T-type-tinyint.value-boundary.0013.s03`, `cas.T-type-tinyint.value-boundary.0014.s02` |
| clm.T-type-tinyint.zerofill-declaration | TINYINT(4) ZEROFILL 的建表在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 tinyint。 | type=TINYINT(4) ZEROFILL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 2 | 支持 2 | `cas.T-type-tinyint.declaration.0005.s01`, `cas.T-type-tinyint.declaration.0005.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-tinyint.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-auto-increment.0036` | `cas.T-type-tinyint.context-auto-increment.0036.s01` | define | CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-default-literal.0033` | `cas.T-type-tinyint.context-default-literal.0033.s01` | define | CREATE TABLE t (b TINYINT DEFAULT -128) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-foreign-key.0037` | `cas.T-type-tinyint.context-foreign-key.0037.s01` | define | CREATE TABLE p (b TINYINT NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-foreign-key.0037` | `cas.T-type-tinyint.context-foreign-key.0037.s02` | define | CREATE TABLE t (b TINYINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-generated-source.0029` | `cas.T-type-tinyint.context-generated-source.0029.s01` | define | CREATE TABLE t (b TINYINT, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-source.0029` | `cas.T-type-tinyint.context-generated-source.0029.s02` | write | INSERT INTO t(b) VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-source.0029` | `cas.T-type-tinyint.context-generated-source.0029.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-stored-target.0028` | `cas.T-type-tinyint.context-generated-stored-target.0028.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-stored-target.0028` | `cas.T-type-tinyint.context-generated-stored-target.0028.s02` | write | INSERT INTO t(b) VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-stored-target.0028` | `cas.T-type-tinyint.context-generated-stored-target.0028.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-virtual-target.0027` | `cas.T-type-tinyint.context-generated-virtual-target.0027.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-virtual-target.0027` | `cas.T-type-tinyint.context-generated-virtual-target.0027.s02` | write | INSERT INTO t(b) VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-generated-virtual-target.0027` | `cas.T-type-tinyint.context-generated-virtual-target.0027.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-index-plain.0030` | `cas.T-type-tinyint.context-index-plain.0030.s01` | define | CREATE TABLE t (b TINYINT, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-index-plain.0030` | `cas.T-type-tinyint.context-index-plain.0030.s02` | write | INSERT INTO t(b) VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-index-plain.0030` | `cas.T-type-tinyint.context-index-plain.0030.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-index-unique.0032` | `cas.T-type-tinyint.context-index-unique.0032.s01` | define | CREATE TABLE t (b TINYINT, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-partition-key.0038` | `cas.T-type-tinyint.context-partition-key.0038.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-prepare-binding.0043` | `cas.T-type-tinyint.context-prepare-binding.0043.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-prepare-binding.0043` | `cas.T-type-tinyint.context-prepare-binding.0043.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-prepare-binding.0043` | `cas.T-type-tinyint.context-prepare-binding.0043.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-primary-key.0035` | `cas.T-type-tinyint.context-primary-key.0035.s01` | define | CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-routine-parameter.0042` | `cas.T-type-tinyint.context-routine-parameter.0042.s01` | define | CREATE PROCEDURE p(IN x TINYINT) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-temporary-table.0041` | `cas.T-type-tinyint.context-temporary-table.0041.s01` | define | CREATE TEMPORARY TABLE tt (b TINYINT) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-temporary-table.0041` | `cas.T-type-tinyint.context-temporary-table.0041.s02` | write | INSERT INTO tt VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-temporary-table.0041` | `cas.T-type-tinyint.context-temporary-table.0041.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-trigger-new-old.0039` | `cas.T-type-tinyint.context-trigger-new-old.0039.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-trigger-new-old.0039` | `cas.T-type-tinyint.context-trigger-new-old.0039.s03` | write | INSERT INTO t(b) VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-trigger-new-old.0039` | `cas.T-type-tinyint.context-trigger-new-old.0039.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.context-view-column.0040` | `cas.T-type-tinyint.context-view-column.0040.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.context-view-column.0040` | `cas.T-type-tinyint.context-view-column.0040.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.declaration.0001` | `cas.T-type-tinyint.declaration.0001.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.declaration.0001` | `cas.T-type-tinyint.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint"}, {"t": "str", "v": "YES"}, {"t": "any"}, {"t": "any"}, {"t": "int", "v": 3}, {"t": "int",  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 3}, {"t" | match | 支持 |
| `cas.T-type-tinyint.declaration.0002` | `cas.T-type-tinyint.declaration.0002.s01` | define | CREATE TABLE t (b TINYINT UNSIGNED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.declaration.0002` | `cas.T-type-tinyint.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint unsigned"}, {"t": "str", "v": "YES"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint unsigned"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": | match | 支持 |
| `cas.T-type-tinyint.declaration.0003` | `cas.T-type-tinyint.declaration.0003.s01` | define | CREATE TABLE t (b TINYINT(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "Integer display width is deprecated and will be removed in a future release."]]} | match | 支持 |
| `cas.T-type-tinyint.declaration.0003` | `cas.T-type-tinyint.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 3}, {"t" | match | 支持 |
| `cas.T-type-tinyint.declaration.0004` | `cas.T-type-tinyint.declaration.0004.s01` | define | CREATE TABLE t (b TINYINT NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.declaration.0004` | `cas.T-type-tinyint.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 3}, {"t": | match | 支持 |

#### `clm.T-type-tinyint.deep-ai-basic-sequence`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ai-basic-sequence.1019` | `cas.T-type-tinyint.ai-basic-sequence.1019.s01` | define | CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-basic-sequence.1019` | `cas.T-type-tinyint.ai-basic-sequence.1019.s02` | write | INSERT INTO t VALUES (NULL), (NULL), (NULL) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-basic-sequence.1019` | `cas.T-type-tinyint.ai-basic-sequence.1019.s03` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ai-explicit-positive`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ai-explicit-positive.1020` | `cas.T-type-tinyint.ai-explicit-positive.1020.s01` | define | CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-explicit-positive.1020` | `cas.T-type-tinyint.ai-explicit-positive.1020.s02` | write | INSERT INTO t VALUES (10) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-explicit-positive.1020` | `cas.T-type-tinyint.ai-explicit-positive.1020.s03` | write | INSERT INTO t VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-explicit-positive.1020` | `cas.T-type-tinyint.ai-explicit-positive.1020.s04` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "int", "v": 10}], [{"t": "int", "v": 11}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 10}], [{"t": "int", "v": 11}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ai-requires-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ai-requires-key.1024` | `cas.T-type-tinyint.ai-requires-key.1024.s01` | define | CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "auto_key_required"} | {"errno": 1075, "message": "Incorrect table definition; there can be only one auto column and it must be defined as a key", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["E | match | 支持 |

#### `clm.T-type-tinyint.deep-ai-zero-default`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ai-zero-default.1022` | `cas.T-type-tinyint.ai-zero-default.1022.s01` | define | CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-zero-default.1022` | `cas.T-type-tinyint.ai-zero-default.1022.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-zero-default.1022` | `cas.T-type-tinyint.ai-zero-default.1022.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ai-zero-no-auto-value-on-zero`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023` | `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023.s01` | define | CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023` | `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023.s02` | write | SET SESSION sql_mode = CONCAT_WS(',', @@SESSION.sql_mode, 'NO_AUTO_VALUE_ON_ZERO') | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023` | `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023.s03` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023` | `cas.T-type-tinyint.ai-zero-no-auto-value-on-zero.1023.s04` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-check-constraint`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-check-constraint.1042` | `cas.T-type-tinyint.ctx-check-constraint.1042.s01` | define | CREATE TABLE t (b TINYINT, CONSTRAINT chk CHECK (b >= 0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-check-constraint.1042` | `cas.T-type-tinyint.ctx-check-constraint.1042.s02` | write | INSERT INTO t VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-check-constraint.1042` | `cas.T-type-tinyint.ctx-check-constraint.1042.s03` | write | INSERT INTO t VALUES (-1) | {"error_class": "check_violation"} | {"errno": 3819, "message": "Check constraint 'chk' is violated.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 3819, "Check constraint 'chk' is violated."]]} | match | 支持 |
| `cas.T-type-tinyint.ctx-check-constraint.1042` | `cas.T-type-tinyint.ctx-check-constraint.1042.s04` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-check-constraint.1042` | `cas.T-type-tinyint.ctx-check-constraint.1042.s05` | observe | SELECT CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AN | {"rows": [[{"t": "str", "v": "chk"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "chk"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-default-expression`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-default-expression.1040` | `cas.T-type-tinyint.ctx-default-expression.1040.s01` | define | CREATE TABLE t (b TINYINT DEFAULT (-128)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-default-expression.1040` | `cas.T-type-tinyint.ctx-default-expression.1040.s02` | write | INSERT INTO t () VALUES () | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-default-expression.1040` | `cas.T-type-tinyint.ctx-default-expression.1040.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-default-expression.1040` | `cas.T-type-tinyint.ctx-default-expression.1040.s04` | observe | SELECT COLUMN_DEFAULT, EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND CO | {"rows": [[{"t": "str", "v": "-(128)"}, {"t": "str", "v": "DEFAULT_GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "-(128)"}, {"t": "str", "v": "DEFAULT_GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-default-literal`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-default-literal.1039` | `cas.T-type-tinyint.ctx-default-literal.1039.s01` | define | CREATE TABLE t (b TINYINT DEFAULT -128) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-default-literal.1039` | `cas.T-type-tinyint.ctx-default-literal.1039.s02` | write | INSERT INTO t () VALUES () | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-default-literal.1039` | `cas.T-type-tinyint.ctx-default-literal.1039.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-default-literal.1039` | `cas.T-type-tinyint.ctx-default-literal.1039.s04` | observe | SELECT COLUMN_DEFAULT, EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND CO | {"rows": [[{"t": "str", "v": "-128"}, {"t": "str", "v": ""}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "-128"}, {"t": "str", "v": ""}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-function`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-function.1046` | `cas.T-type-tinyint.ctx-function.1046.s01` | define | CREATE FUNCTION f(x TINYINT) RETURNS TINYINT DETERMINISTIC RETURN x * 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-function.1046` | `cas.T-type-tinyint.ctx-function.1046.s02` | read | SELECT f(63) | {"rows": [[{"t": "int", "v": 126}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 126}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-function.1046` | `cas.T-type-tinyint.ctx-function.1046.s03` | read | SELECT f(64) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'f(64)' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'f( | match | 支持 |
| `cas.T-type-tinyint.ctx-function.1046` | `cas.T-type-tinyint.ctx-function.1046.s04` | read | SELECT f(-64) | {"rows": [[{"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-not-null-null-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-not-null-null-rejected.1041` | `cas.T-type-tinyint.ctx-not-null-null-rejected.1041.s01` | define | CREATE TABLE t (b TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-not-null-null-rejected.1041` | `cas.T-type-tinyint.ctx-not-null-null-rejected.1041.s02` | write | INSERT INTO t VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-not-null-null-rejected.1041` | `cas.T-type-tinyint.ctx-not-null-null-rejected.1041.s03` | write | INSERT INTO t VALUES (NULL) | {"error_class": "not_null_violation"} | {"errno": 1048, "message": "Column 'b' cannot be null", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1048, "Column 'b' cannot be null"]]} | match | 支持 |
| `cas.T-type-tinyint.ctx-not-null-null-rejected.1041` | `cas.T-type-tinyint.ctx-not-null-null-rejected.1041.s04` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-partition-key.1043` | `cas.T-type-tinyint.ctx-partition-key.1043.s01` | define | CREATE TABLE t (b TINYINT NOT NULL) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-partition-key.1043` | `cas.T-type-tinyint.ctx-partition-key.1043.s02` | write | INSERT INTO t VALUES (-128), (0), (127) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-partition-key.1043` | `cas.T-type-tinyint.ctx-partition-key.1043.s03` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 3}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-partition-key.1043` | `cas.T-type-tinyint.ctx-partition-key.1043.s04` | observe | SELECT COUNT(DISTINCT PARTITION_NAME) FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME  | {"rows": [[{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-prepared-statement`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-prepared-statement.1048` | `cas.T-type-tinyint.ctx-prepared-statement.1048.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-prepared-statement.1048` | `cas.T-type-tinyint.ctx-prepared-statement.1048.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-prepared-statement.1048` | `cas.T-type-tinyint.ctx-prepared-statement.1048.s03` | write | SET @v = -128 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-prepared-statement.1048` | `cas.T-type-tinyint.ctx-prepared-statement.1048.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-prepared-statement.1048` | `cas.T-type-tinyint.ctx-prepared-statement.1048.s05` | write | SET @v = 127 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-prepared-statement.1048` | `cas.T-type-tinyint.ctx-prepared-statement.1048.s06` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-prepared-statement.1048` | `cas.T-type-tinyint.ctx-prepared-statement.1048.s07` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-procedure`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-procedure.1045` | `cas.T-type-tinyint.ctx-procedure.1045.s01` | define | CREATE PROCEDURE sp(IN x TINYINT, OUT y TINYINT) BEGIN SET y = x + 1; END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-procedure.1045` | `cas.T-type-tinyint.ctx-procedure.1045.s02` | write | CALL sp(126, @y) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-procedure.1045` | `cas.T-type-tinyint.ctx-procedure.1045.s03` | read | SELECT @y | {"rows": [[{"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-temp-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-temp-table.1047` | `cas.T-type-tinyint.ctx-temp-table.1047.s01` | define | CREATE TEMPORARY TABLE tt (b TINYINT) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-temp-table.1047` | `cas.T-type-tinyint.ctx-temp-table.1047.s02` | write | INSERT INTO tt VALUES (-128), (127) | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-temp-table.1047` | `cas.T-type-tinyint.ctx-temp-table.1047.s03` | read | SELECT b FROM tt ORDER BY b | {"rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-ctx-view`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.ctx-view.1044` | `cas.T-type-tinyint.ctx-view.1044.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-view.1044` | `cas.T-type-tinyint.ctx-view.1044.s02` | write | INSERT INTO t VALUES (-128), (127) | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-view.1044` | `cas.T-type-tinyint.ctx-view.1044.s03` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-view.1044` | `cas.T-type-tinyint.ctx-view.1044.s04` | read | SELECT b FROM v ORDER BY b | {"rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.ctx-view.1044` | `cas.T-type-tinyint.ctx-view.1044.s05` | observe | SELECT DATA_TYPE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'v' AND COLUMN_NAME =  | {"rows": [[{"t": "str", "v": "tinyint"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-fk-parent-delete-restrict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.fk-parent-delete-restrict.1034` | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s01` | define | CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-delete-restrict.1034` | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s02` | define | CREATE TABLE t (b TINYINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-delete-restrict.1034` | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s03` | write | INSERT INTO p VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-delete-restrict.1034` | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s04` | write | INSERT INTO t VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-delete-restrict.1034` | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s05` | write | DELETE FROM p WHERE b = 1 | {"error_class": "row_is_referenced"} | {"errno": 1451, "message": "Cannot delete or update a parent row: a foreign key constraint fails (`kb_run`.`t`, CONSTRAINT `fk` FOREIGN KEY (`b`) REFERENCES `p` (`b`))", "affected": null, "rows": null | match | 支持 |
| `cas.T-type-tinyint.fk-parent-delete-restrict.1034` | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s06` | read | SELECT COUNT(*) FROM p | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-delete-restrict.1034` | `cas.T-type-tinyint.fk-parent-delete-restrict.1034.s07` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-fk-parent-missing`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.fk-parent-missing.1033` | `cas.T-type-tinyint.fk-parent-missing.1033.s01` | define | CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-missing.1033` | `cas.T-type-tinyint.fk-parent-missing.1033.s02` | define | CREATE TABLE t (b TINYINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-missing.1033` | `cas.T-type-tinyint.fk-parent-missing.1033.s03` | write | INSERT INTO p VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-missing.1033` | `cas.T-type-tinyint.fk-parent-missing.1033.s04` | write | INSERT INTO t VALUES (2) | {"error_class": "no_referenced_row"} | {"errno": 1452, "message": "Cannot add or update a child row: a foreign key constraint fails (`kb_run`.`t`, CONSTRAINT `fk` FOREIGN KEY (`b`) REFERENCES `p` (`b`))", "affected": null, "rows": null, "r | match | 支持 |
| `cas.T-type-tinyint.fk-parent-missing.1033` | `cas.T-type-tinyint.fk-parent-missing.1033.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-missing.1033` | `cas.T-type-tinyint.fk-parent-missing.1033.s06` | write | INSERT INTO t VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-missing.1033` | `cas.T-type-tinyint.fk-parent-missing.1033.s07` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-fk-parent-update-restrict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.fk-parent-update-restrict.1035` | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s01` | define | CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-update-restrict.1035` | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s02` | define | CREATE TABLE t (b TINYINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-update-restrict.1035` | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s03` | write | INSERT INTO p VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-update-restrict.1035` | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s04` | write | INSERT INTO t VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-update-restrict.1035` | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s05` | write | UPDATE p SET b = 2 WHERE b = 1 | {"error_class": "row_is_referenced"} | {"errno": 1451, "message": "Cannot delete or update a parent row: a foreign key constraint fails (`kb_run`.`t`, CONSTRAINT `fk` FOREIGN KEY (`b`) REFERENCES `p` (`b`))", "affected": null, "rows": null | match | 支持 |
| `cas.T-type-tinyint.fk-parent-update-restrict.1035` | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s06` | read | SELECT b FROM p | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.fk-parent-update-restrict.1035` | `cas.T-type-tinyint.fk-parent-update-restrict.1035.s07` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-default-write`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-default-write.1005` | `cas.T-type-tinyint.gen-default-write.1005.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-default-write.1005` | `cas.T-type-tinyint.gen-default-write.1005.s02` | write | INSERT INTO t(b, g) VALUES (5, DEFAULT) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-default-write.1005` | `cas.T-type-tinyint.gen-default-write.1005.s03` | read | SELECT b, g FROM t | {"rows": [[{"t": "int", "v": 5}, {"t": "int", "v": 5}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 5}, {"t": "int", "v": 5}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-explicit-write-insert-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006` | `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006` | `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006.s02` | write | INSERT INTO t(b, g) VALUES (1, 2) | {"error_class": "generated_column_assign"} | {"errno": 3105, "message": "The value specified for generated column 'g' in table 't' is not allowed.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 3105, "The va | match | 支持 |
| `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006` | `cas.T-type-tinyint.gen-explicit-write-insert-rejected.1006.s03` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-explicit-write-update-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007` | `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007` | `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007.s02` | write | INSERT INTO t(b) VALUES (5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007` | `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007.s03` | write | UPDATE t SET g = 1 | {"error_class": "generated_column_assign"} | {"errno": 3105, "message": "The value specified for generated column 'g' in table 't' is not allowed.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 3105, "The va | match | 支持 |
| `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007` | `cas.T-type-tinyint.gen-explicit-write-update-rejected.1007.s04` | read | SELECT b, g FROM t | {"rows": [[{"t": "int", "v": 5}, {"t": "int", "v": 5}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 5}, {"t": "int", "v": 5}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-non-identity-overflow`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-non-identity-overflow.1003` | `cas.T-type-tinyint.gen-non-identity-overflow.1003.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b + 1) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-non-identity-overflow.1003` | `cas.T-type-tinyint.gen-non-identity-overflow.1003.s02` | write | INSERT INTO t(b) VALUES (126) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-non-identity-overflow.1003` | `cas.T-type-tinyint.gen-non-identity-overflow.1003.s03` | read | SELECT b, g FROM t | {"rows": [[{"t": "int", "v": 126}, {"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 126}, {"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-non-identity-overflow.1003` | `cas.T-type-tinyint.gen-non-identity-overflow.1003.s04` | write | INSERT INTO t(b) VALUES (127) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'g' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'g' at  | match | 支持 |
| `cas.T-type-tinyint.gen-non-identity-overflow.1003` | `cas.T-type-tinyint.gen-non-identity-overflow.1003.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-source-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-source-column.1004` | `cas.T-type-tinyint.gen-source-column.1004.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL, h TINYINT GENERATED ALWAYS AS (g * 2) VIRTUAL) ENG | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-source-column.1004` | `cas.T-type-tinyint.gen-source-column.1004.s02` | write | INSERT INTO t(b) VALUES (10) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-source-column.1004` | `cas.T-type-tinyint.gen-source-column.1004.s03` | read | SELECT b, g, h FROM t | {"rows": [[{"t": "int", "v": 10}, {"t": "int", "v": 10}, {"t": "int", "v": 20}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 10}, {"t": "int", "v": 10}, {"t": "int", "v": 20}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-source-column.1004` | `cas.T-type-tinyint.gen-source-column.1004.s04` | write | UPDATE t SET b = -64 | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-source-column.1004` | `cas.T-type-tinyint.gen-source-column.1004.s05` | read | SELECT b, g, h FROM t | {"rows": [[{"t": "int", "v": -64}, {"t": "int", "v": -64}, {"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -64}, {"t": "int", "v": -64}, {"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-stored-identity-signed`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-stored-identity-signed.1001` | `cas.T-type-tinyint.gen-stored-identity-signed.1001.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-identity-signed.1001` | `cas.T-type-tinyint.gen-stored-identity-signed.1001.s02` | write | INSERT INTO t(b) VALUES (-128), (0), (127) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-identity-signed.1001` | `cas.T-type-tinyint.gen-stored-identity-signed.1001.s03` | read | SELECT b, g FROM t ORDER BY b | {"rows": [[{"t": "int", "v": -128}, {"t": "int", "v": -128}], [{"t": "int", "v": 0}, {"t": "int", "v": 0}], [{"t": "int", "v": 127}, {"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}, {"t": "int", "v": -128}], [{"t": "int", "v": 0}, {"t": "int", "v": 0}], [{"t": "int", "v": 127}, {"t": "int", "v": 12 | match | 支持 |
| `cas.T-type-tinyint.gen-stored-identity-signed.1001` | `cas.T-type-tinyint.gen-stored-identity-signed.1001.s04` | write | UPDATE t SET b = 1 WHERE b = 0 | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-identity-signed.1001` | `cas.T-type-tinyint.gen-stored-identity-signed.1001.s05` | read | SELECT b, g FROM t WHERE b = 1 | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-identity-signed.1001` | `cas.T-type-tinyint.gen-stored-identity-signed.1001.s06` | observe | SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' | {"rows": [[{"t": "str", "v": "STORED GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "STORED GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-stored-non-identity`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-stored-non-identity.1008` | `cas.T-type-tinyint.gen-stored-non-identity.1008.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b * 2) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-non-identity.1008` | `cas.T-type-tinyint.gen-stored-non-identity.1008.s02` | write | INSERT INTO t(b) VALUES (63) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-non-identity.1008` | `cas.T-type-tinyint.gen-stored-non-identity.1008.s03` | read | SELECT b, g FROM t | {"rows": [[{"t": "int", "v": 63}, {"t": "int", "v": 126}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 63}, {"t": "int", "v": 126}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-non-identity.1008` | `cas.T-type-tinyint.gen-stored-non-identity.1008.s04` | write | UPDATE t SET b = -64 | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-stored-non-identity.1008` | `cas.T-type-tinyint.gen-stored-non-identity.1008.s05` | read | SELECT b, g FROM t | {"rows": [[{"t": "int", "v": -64}, {"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -64}, {"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-virtual-identity-signed`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s01` | define | CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s02` | write | INSERT INTO t(b) VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s03` | read | SELECT b, g FROM t | {"rows": [[{"t": "int", "v": -128}, {"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}, {"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s04` | write | UPDATE t SET b = 127 | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s05` | read | SELECT b, g FROM t | {"rows": [[{"t": "int", "v": 127}, {"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 127}, {"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s06` | write | UPDATE t SET b = NULL | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s07` | read | SELECT b IS NULL, g IS NULL FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-signed.1000` | `cas.T-type-tinyint.gen-virtual-identity-signed.1000.s08` | observe | SELECT DATA_TYPE, COLUMN_TYPE, EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint"}, {"t": "str", "v": "VIRTUAL GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint"}, {"t": "str", "v": "VIRTUAL GENERATED"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |

#### `clm.T-type-tinyint.deep-gen-virtual-identity-unsigned`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002` | `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002.s01` | define | CREATE TABLE t (b TINYINT UNSIGNED, g TINYINT UNSIGNED GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002` | `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002.s02` | write | INSERT INTO t(b) VALUES (0), (255) | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002` | `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002.s03` | read | SELECT b, g FROM t ORDER BY b | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}], [{"t": "int", "v": 255}, {"t": "int", "v": 255}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}], [{"t": "int", "v": 255}, {"t": "int", "v": 255}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002` | `cas.T-type-tinyint.gen-virtual-identity-unsigned.1002.s04` | observe | SELECT COLUMN_TYPE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME  | {"rows": [[{"t": "str", "v": "tinyint unsigned"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint unsigned"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-idx-composite`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.idx-composite.1031` | `cas.T-type-tinyint.idx-composite.1031.s01` | define | CREATE TABLE t (a TINYINT, b TINYINT, KEY i(a, b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-composite.1031` | `cas.T-type-tinyint.idx-composite.1031.s02` | write | INSERT INTO t VALUES (1, 1), (1, 2), (2, 1) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-composite.1031` | `cas.T-type-tinyint.idx-composite.1031.s03` | read | SELECT a, b FROM t WHERE a = 1 ORDER BY b | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}], [{"t": "int", "v": 1}, {"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}], [{"t": "int", "v": 1}, {"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-composite.1031` | `cas.T-type-tinyint.idx-composite.1031.s04` | observe | SELECT SEQ_IN_INDEX, COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' | {"rows": [[{"t": "int", "v": 1}, {"t": "str", "v": "a"}], [{"t": "int", "v": 2}, {"t": "str", "v": "b"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "str", "v": "a"}], [{"t": "int", "v": 2}, {"t": "str", "v": "b"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-idx-plain-and-query`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.idx-plain-and-query.1027` | `cas.T-type-tinyint.idx-plain-and-query.1027.s01` | define | CREATE TABLE t (id INT PRIMARY KEY, b TINYINT, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-plain-and-query.1027` | `cas.T-type-tinyint.idx-plain-and-query.1027.s02` | write | INSERT INTO t VALUES (1, -128), (2, 0), (3, 127) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-plain-and-query.1027` | `cas.T-type-tinyint.idx-plain-and-query.1027.s03` | read | SELECT id FROM t WHERE b = 0 ORDER BY id | {"rows": [[{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-plain-and-query.1027` | `cas.T-type-tinyint.idx-plain-and-query.1027.s04` | observe | SELECT INDEX_NAME, NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AN | {"rows": [[{"t": "str", "v": "i"}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "i"}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-idx-prefix-not-applicable`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.idx-prefix-not-applicable.1032` | `cas.T-type-tinyint.idx-prefix-not-applicable.1032.s01` | define | CREATE TABLE t (b TINYINT, KEY i(b(4))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "prefix_key"} | {"errno": 1089, "message": "Incorrect prefix key; the used key part isn't a string, the used length is longer than the key part, or the storage engine doesn't support unique prefix keys", "affected":  | match | 支持 |

#### `clm.T-type-tinyint.deep-idx-primary-duplicate`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.idx-primary-duplicate.1028` | `cas.T-type-tinyint.idx-primary-duplicate.1028.s01` | define | CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-primary-duplicate.1028` | `cas.T-type-tinyint.idx-primary-duplicate.1028.s02` | write | INSERT INTO t VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-primary-duplicate.1028` | `cas.T-type-tinyint.idx-primary-duplicate.1028.s03` | write | INSERT INTO t VALUES (1) | {"error_class": "duplicate_key"} | {"errno": 1062, "message": "Duplicate entry '1' for key 't.PRIMARY'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1062, "Duplicate entry '1' for key 't.PRIMARY'" | match | 支持 |
| `cas.T-type-tinyint.idx-primary-duplicate.1028` | `cas.T-type-tinyint.idx-primary-duplicate.1028.s04` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-idx-primary-null`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.idx-primary-null.1029` | `cas.T-type-tinyint.idx-primary-null.1029.s01` | define | CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-primary-null.1029` | `cas.T-type-tinyint.idx-primary-null.1029.s02` | write | INSERT INTO t VALUES (NULL) | {"error_class": "not_null_violation"} | {"errno": 1048, "message": "Column 'b' cannot be null", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1048, "Column 'b' cannot be null"]]} | match | 支持 |
| `cas.T-type-tinyint.idx-primary-null.1029` | `cas.T-type-tinyint.idx-primary-null.1029.s03` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-idx-unique-null`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.idx-unique-null.1030` | `cas.T-type-tinyint.idx-unique-null.1030.s01` | define | CREATE TABLE t (b TINYINT, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-unique-null.1030` | `cas.T-type-tinyint.idx-unique-null.1030.s02` | write | INSERT INTO t VALUES (1), (NULL), (NULL) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-unique-null.1030` | `cas.T-type-tinyint.idx-unique-null.1030.s03` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 3}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.idx-unique-null.1030` | `cas.T-type-tinyint.idx-unique-null.1030.s04` | write | INSERT INTO t VALUES (1) | {"error_class": "duplicate_key"} | {"errno": 1062, "message": "Duplicate entry '1' for key 't.u'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1062, "Duplicate entry '1' for key 't.u'"]]} | match | 支持 |
| `cas.T-type-tinyint.idx-unique-null.1030` | `cas.T-type-tinyint.idx-unique-null.1030.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 3}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-after-insert`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-after-insert.1010` | `cas.T-type-tinyint.trg-after-insert.1010.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-insert.1010` | `cas.T-type-tinyint.trg-after-insert.1010.s02` | define | CREATE TABLE log (v TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-insert.1010` | `cas.T-type-tinyint.trg-after-insert.1010.s03` | define | CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW INSERT INTO log(v) VALUES (NEW.b) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-insert.1010` | `cas.T-type-tinyint.trg-after-insert.1010.s04` | write | INSERT INTO t(b) VALUES (-128), (127) | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-insert.1010` | `cas.T-type-tinyint.trg-after-insert.1010.s05` | read | SELECT v FROM log ORDER BY v | {"rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}], [{"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-insert.1010` | `cas.T-type-tinyint.trg-after-insert.1010.s06` | read | SELECT COUNT(*) FROM log | {"rows": [[{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-after-update`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-after-update.1012` | `cas.T-type-tinyint.trg-after-update.1012.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-update.1012` | `cas.T-type-tinyint.trg-after-update.1012.s02` | define | CREATE TABLE log (oldv TINYINT, newv TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-update.1012` | `cas.T-type-tinyint.trg-after-update.1012.s03` | write | INSERT INTO t(b) VALUES (10) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-update.1012` | `cas.T-type-tinyint.trg-after-update.1012.s04` | define | CREATE TRIGGER tr AFTER UPDATE ON t FOR EACH ROW INSERT INTO log(oldv, newv) VALUES (OLD.b, NEW.b) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-update.1012` | `cas.T-type-tinyint.trg-after-update.1012.s05` | write | UPDATE t SET b = -128 | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-update.1012` | `cas.T-type-tinyint.trg-after-update.1012.s06` | read | SELECT oldv, newv FROM log | {"rows": [[{"t": "int", "v": 10}, {"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 10}, {"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-after-update.1012` | `cas.T-type-tinyint.trg-after-update.1012.s07` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-before-insert`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-before-insert.1009` | `cas.T-type-tinyint.trg-before-insert.1009.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-insert.1009` | `cas.T-type-tinyint.trg-before-insert.1009.s02` | define | CREATE TABLE log (id INT AUTO_INCREMENT PRIMARY KEY, v TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-insert.1009` | `cas.T-type-tinyint.trg-before-insert.1009.s03` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN SET NEW.b = NEW.b + 1; INSERT INTO log(v) VALUES (NEW.b); END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-insert.1009` | `cas.T-type-tinyint.trg-before-insert.1009.s04` | write | INSERT INTO t(b) VALUES (10) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-insert.1009` | `cas.T-type-tinyint.trg-before-insert.1009.s05` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 11}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 11}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-insert.1009` | `cas.T-type-tinyint.trg-before-insert.1009.s06` | read | SELECT v FROM log | {"rows": [[{"t": "int", "v": 11}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 11}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-insert.1009` | `cas.T-type-tinyint.trg-before-insert.1009.s07` | read | SELECT COUNT(*) FROM log | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-before-update`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-before-update.1011` | `cas.T-type-tinyint.trg-before-update.1011.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update.1011` | `cas.T-type-tinyint.trg-before-update.1011.s02` | define | CREATE TABLE log (oldv TINYINT, newv TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update.1011` | `cas.T-type-tinyint.trg-before-update.1011.s03` | write | INSERT INTO t(b) VALUES (10) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update.1011` | `cas.T-type-tinyint.trg-before-update.1011.s04` | define | CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW INSERT INTO log(oldv, newv) VALUES (OLD.b, NEW.b) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update.1011` | `cas.T-type-tinyint.trg-before-update.1011.s05` | write | UPDATE t SET b = 20 | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update.1011` | `cas.T-type-tinyint.trg-before-update.1011.s06` | read | SELECT oldv, newv FROM log | {"rows": [[{"t": "int", "v": 10}, {"t": "int", "v": 20}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 10}, {"t": "int", "v": 20}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update.1011` | `cas.T-type-tinyint.trg-before-update.1011.s07` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 20}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 20}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-before-update-assign`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-before-update-assign.1013` | `cas.T-type-tinyint.trg-before-update-assign.1013.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update-assign.1013` | `cas.T-type-tinyint.trg-before-update-assign.1013.s02` | define | CREATE TABLE log (v TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update-assign.1013` | `cas.T-type-tinyint.trg-before-update-assign.1013.s03` | write | INSERT INTO t(b) VALUES (60) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update-assign.1013` | `cas.T-type-tinyint.trg-before-update-assign.1013.s04` | define | CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW BEGIN SET NEW.b = NEW.b * 2; INSERT INTO log(v) VALUES (NEW.b); END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update-assign.1013` | `cas.T-type-tinyint.trg-before-update-assign.1013.s05` | write | UPDATE t SET b = 61 | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update-assign.1013` | `cas.T-type-tinyint.trg-before-update-assign.1013.s06` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 122}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 122}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-before-update-assign.1013` | `cas.T-type-tinyint.trg-before-update-assign.1013.s07` | read | SELECT v FROM log | {"rows": [[{"t": "int", "v": 122}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 122}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-delete`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s02` | define | CREATE TABLE log (phase VARCHAR(16), v TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s03` | write | INSERT INTO t(b) VALUES (7) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s04` | define | CREATE TRIGGER trb BEFORE DELETE ON t FOR EACH ROW INSERT INTO log(phase, v) VALUES ('before', OLD.b) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s05` | define | CREATE TRIGGER tra AFTER DELETE ON t FOR EACH ROW INSERT INTO log(phase, v) VALUES ('after', OLD.b) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s06` | write | DELETE FROM t | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s07` | read | SELECT phase, v FROM log ORDER BY phase | {"rows": [[{"t": "str", "v": "after"}, {"t": "int", "v": 7}], [{"t": "str", "v": "before"}, {"t": "int", "v": 7}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "after"}, {"t": "int", "v": 7}], [{"t": "str", "v": "before"}, {"t": "int", "v": 7}]], "rows_truncated": false, "diagnostics | match | 支持 |
| `cas.T-type-tinyint.trg-delete.1014` | `cas.T-type-tinyint.trg-delete.1014.s08` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-new-in-after-delete`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-new-in-after-delete.1016` | `cas.T-type-tinyint.trg-new-in-after-delete.1016.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-new-in-after-delete.1016` | `cas.T-type-tinyint.trg-new-in-after-delete.1016.s02` | define | CREATE TRIGGER tr AFTER DELETE ON t FOR EACH ROW SET @x = NEW.b | {"error_class": "trigger_row_reference"} | {"errno": 1363, "message": "There is no NEW row in on DELETE trigger", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1363, "There is no NEW row in on DELETE trigge | match | 支持 |

#### `clm.T-type-tinyint.deep-trg-old-in-before-insert`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.trg-old-in-before-insert.1015` | `cas.T-type-tinyint.trg-old-in-before-insert.1015.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.trg-old-in-before-insert.1015` | `cas.T-type-tinyint.trg-old-in-before-insert.1015.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @x = OLD.b | {"error_class": "trigger_row_reference"} | {"errno": 1363, "message": "There is no OLD row in on INSERT trigger", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1363, "There is no OLD row in on INSERT trigge | match | 支持 |

#### `clm.T-type-tinyint.deep-val-decimal-rounding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.val-decimal-rounding.1038` | `cas.T-type-tinyint.val-decimal-rounding.1038.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.val-decimal-rounding.1038` | `cas.T-type-tinyint.val-decimal-rounding.1038.s02` | write | INSERT INTO t VALUES (1.5), (-1.5), (2.5) | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.val-decimal-rounding.1038` | `cas.T-type-tinyint.val-decimal-rounding.1038.s03` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "int", "v": -2}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -2}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-val-invalid-text-loose`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.val-invalid-text-loose.1037` | `cas.T-type-tinyint.val-invalid-text-loose.1037.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.val-invalid-text-loose.1037` | `cas.T-type-tinyint.val-invalid-text-loose.1037.s02` | write | INSERT INTO t VALUES ('12abc') | {"warning_subset": [1265]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1265, "Data truncated for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-tinyint.val-invalid-text-loose.1037` | `cas.T-type-tinyint.val-invalid-text-loose.1037.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 12}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 12}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.deep-val-invalid-text-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.val-invalid-text-strict.1036` | `cas.T-type-tinyint.val-invalid-text-strict.1036.s01` | define | CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.val-invalid-text-strict.1036` | `cas.T-type-tinyint.val-invalid-text-strict.1036.s02` | write | INSERT INTO t VALUES ('12abc') | {"error_class": "data_truncated"} | {"errno": 1265, "message": "Data truncated for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1265, "Data truncated for column 'b' at row 1"]] | match | 支持 |
| `cas.T-type-tinyint.val-invalid-text-strict.1036` | `cas.T-type-tinyint.val-invalid-text-strict.1036.s03` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.display-width-too-large`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.declaration.0006` | `cas.T-type-tinyint.declaration.0006.s01` | define | CREATE TABLE t (b TINYINT(999)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "display_width"} | {"errno": 1439, "message": "Display width out of range for column 'b' (max = 255)", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "Integer display width is | match | 支持 |

#### `clm.T-type-tinyint.invalid-text`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0019` | `cas.T-type-tinyint.value-boundary.0019.s02` | write | INSERT INTO t VALUES ('abc') | {"error_class": "incorrect_value"} | {"errno": 1366, "message": "Incorrect integer value: 'abc' for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1366, "Incorrect integer value:  | match | 支持 |

#### `clm.T-type-tinyint.invalid-text-nonstrict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0020` | `cas.T-type-tinyint.value-boundary.0020.s02` | write | INSERT INTO t VALUES ('abc') | {"warning_subset": [1366]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1366, "Incorrect integer value: 'abc' for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0020` | `cas.T-type-tinyint.value-boundary.0020.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.compare.0025` | `cas.T-type-tinyint.compare.0025.s02` | write | INSERT INTO t VALUES (1, NULL), (2, -128), (3, 0), (4, 127) | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.compare.0025` | `cas.T-type-tinyint.compare.0025.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.signed-out-of-range-nonstrict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0010` | `cas.T-type-tinyint.value-boundary.0010.s02` | write | INSERT INTO t VALUES (-129) | {"warning_subset": [1264]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1264, "Out of range value for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0010` | `cas.T-type-tinyint.value-boundary.0010.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0012` | `cas.T-type-tinyint.value-boundary.0012.s02` | write | INSERT INTO t VALUES (128) | {"warning_subset": [1264]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1264, "Out of range value for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0012` | `cas.T-type-tinyint.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.signed-out-of-range-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0009` | `cas.T-type-tinyint.value-boundary.0009.s02` | write | INSERT INTO t VALUES (-129) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0011` | `cas.T-type-tinyint.value-boundary.0011.s02` | write | INSERT INTO t VALUES (128) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |

#### `clm.T-type-tinyint.signed-range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0007` | `cas.T-type-tinyint.value-boundary.0007.s02` | write | INSERT INTO t VALUES (-128) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0007` | `cas.T-type-tinyint.value-boundary.0007.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": -128}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -128}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0008` | `cas.T-type-tinyint.value-boundary.0008.s02` | write | INSERT INTO t VALUES (127) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0008` | `cas.T-type-tinyint.value-boundary.0008.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 127}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.text-numeric-write`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0016` | `cas.T-type-tinyint.value-boundary.0016.s02` | write | INSERT INTO t VALUES ('12') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0016` | `cas.T-type-tinyint.value-boundary.0016.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 12}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 12}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.unsigned-below-min-strict`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0024` | `cas.T-type-tinyint.value-boundary.0024.s02` | write | INSERT INTO t VALUES (-1) | {"error_class": "out_of_range"} | {"errno": 1264, "message": "Out of range value for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1264, "Out of range value for column 'b' at  | match | 支持 |

#### `clm.T-type-tinyint.unsigned-range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0022` | `cas.T-type-tinyint.value-boundary.0022.s02` | write | INSERT INTO t VALUES (255) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0022` | `cas.T-type-tinyint.value-boundary.0022.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 255}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 255}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0023` | `cas.T-type-tinyint.value-boundary.0023.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0023` | `cas.T-type-tinyint.value-boundary.0023.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.zero-and-negative-zero`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.value-boundary.0013` | `cas.T-type-tinyint.value-boundary.0013.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0013` | `cas.T-type-tinyint.value-boundary.0013.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0014` | `cas.T-type-tinyint.value-boundary.0014.s02` | write | INSERT INTO t VALUES (-0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-tinyint.value-boundary.0014` | `cas.T-type-tinyint.value-boundary.0014.s03` | read | SELECT b FROM t | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-tinyint.zerofill-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-tinyint.declaration.0005` | `cas.T-type-tinyint.declaration.0005.s01` | define | CREATE TABLE t (b TINYINT(4) ZEROFILL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "The ZEROFILL attribute is deprecated and will be removed in a future release. Use | match | 支持 |
| `cas.T-type-tinyint.declaration.0005` | `cas.T-type-tinyint.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint(4) unsigned zerofill"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-tinyint.context-observed | TINYINT 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=TINYINT；contexts=default-expression / index-prefix | `run.T-type-tinyint.20261215T051100Z.5f02` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |
| clm.T-type-tinyint.deep-ai-explicit-negative | TINYINT 样例中，自增主键先写 -5 再写 NULL，本次回读 -5、1。仅为观察。 | case_id=cas.T-type-tinyint.ai-explicit-negative.1021；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 0 | 整例（未迁移） 1、反证 1 | — |
| clm.T-type-tinyint.deep-ai-unsigned-upper-bound | TINYINT 样例中，无符号自增主键先写 255 再写 NULL，本次收到 1062，回读只有 255。仅为观察。 | case_id=cas.T-type-tinyint.ai-unsigned-upper-bound.1026；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 0 | 整例（未迁移） 1、反证 1 | — |
| clm.T-type-tinyint.deep-ai-upper-bound | TINYINT 样例中，有符号自增主键先写 127 再写 NULL，本次收到 1062，回读只有 127。仅为观察。 | case_id=cas.T-type-tinyint.ai-upper-bound.1025；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 0 | 整例（未迁移） 1、反证 1 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-tinyint.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-tinyint.deep-ai-explicit-negative` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-tinyint.deep-ai-unsigned-upper-bound` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-tinyint.deep-ai-upper-bound` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-tinyint.deep-trg-generated-column-assign | TINYINT 样例中，BEFORE INSERT 对虚拟生成列赋 NEW.g=1，插入 b=5 后回读 (5,5)。与手册限制冲突。 | case_id=cas.T-type-tinyint.trg-generated-column-assign.1018；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 0 | 整例（未迁移） 1 | — |
| clm.T-type-tinyint.deep-trg-generated-column-read | TINYINT 样例中，BEFORE INSERT 读取虚拟生成列 NEW.g，当前样例创建和插入成功，@seen 为 5。与手册限制冲突。 | case_id=cas.T-type-tinyint.trg-generated-column-read.1017；sql_mode=instance-default；definition=CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-tinyint.20261215T051100Z.5f02` | 1 | 0 | 整例（未迁移） 1 | — |

- `clm.T-type-tinyint.deep-trg-generated-column-assign` 分歧依据：手册限制对生成列赋值；8.0.22 实测触发器创建与插入均成功，按分歧登记；fix-04 A04 目标声明：目标步骤 s02 按 S1/S2 声明为 define 阶段 success（8.0.22 解析期不检查生成列）；手册 M1 主张限制，方向相反，按 R1 记为 direction_divergence。状态校验步骤：s03 affected=1 依据 S2/S4/R3；s05 写后回读 g=5 依据 M4/KB4/R2/R3。未声明 P2/P3/P6（无独立判据）

- `clm.T-type-tinyint.deep-trg-generated-column-read` 分歧依据：手册 CREATE TRIGGER 限制通过 NEW/OLD 引用生成列；8.0.22 实测触发器创建与插入均成功，按分歧登记，不改写为通过；fix-04 A04 目标声明：目标步骤 s02 按 S1/S2 声明为 define 阶段 success（8.0.22 解析期不检查生成列）；手册 M1 主张限制，方向相反，按 R1 记为 direction_divergence。状态校验步骤：s03 affected=1 依据 S2/S4/R3；s05 写后回读 g=5 依据 M4/KB4/R2/R3。未声明 P2/P3/P6（无独立判据）

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-tinyint.deep-trg-generated-column-assign` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

- `clm.T-type-tinyint.deep-trg-generated-column-read` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-tinyint.ai-explicit-negative.1021 | observed | success | InnoDB 对负数赋值或生成值超出列类型上限后的自增行为未作定义，仅记录当前构建。https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increm |
| cas.T-type-tinyint.ai-unsigned-upper-bound.1026 | observed | rejected | InnoDB 对负数赋值或生成值超出列类型上限后的自增行为未作定义，仅记录当前构建。https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increm |
| cas.T-type-tinyint.ai-upper-bound.1025 | observed | rejected | InnoDB 对负数赋值或生成值超出列类型上限后的自增行为未作定义，仅记录当前构建。https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increm |
| cas.T-type-tinyint.context-default-expression.0034 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-tinyint.context-index-prefix.0031 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-tinyint.conversion.0026 | observed | success | 转换结果无独立判据 |
| cas.T-type-tinyint.value-boundary.0015 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-tinyint.value-boundary.0017 | observed | rejected | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-tinyint.value-boundary.0018 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-tinyint.value-boundary.0021 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-tinyint
python3 -m lab.mysql8022.run --package T-type-tinyint
python3 -m tools.compare_runs --package T-type-tinyint
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-tinyint.20261213T142834Z.eabf | 2026-12-13T14:28:36Z | 2026-12-13T14:28:37Z | 43 |
| run.T-type-tinyint.20261213T143055Z.dfee | 2026-12-13T14:30:57Z | 2026-12-13T14:30:58Z | 43 |
| run.T-type-tinyint.20261213T151127Z.ada5 | 2026-12-13T15:11:29Z | 2026-12-13T15:11:29Z | 43 |
| run.T-type-tinyint.20261213T151545Z.9010 | 2026-12-13T15:15:46Z | 2026-12-13T15:15:47Z | 80 |
| run.T-type-tinyint.20261213T152534Z.0eee | 2026-12-13T15:25:35Z | 2026-12-13T15:25:36Z | 89 |
| run.T-type-tinyint.20261213T152727Z.ff70 | 2026-12-13T15:27:28Z | 2026-12-13T15:27:29Z | 89 |
| run.T-type-tinyint.20261213T152832Z.73dc | 2026-12-13T15:28:33Z | 2026-12-13T15:28:34Z | 92 |
| run.T-type-tinyint.20261213T152901Z.296e | 2026-12-13T15:29:03Z | 2026-12-13T15:29:04Z | 92 |
| run.T-type-tinyint.20261213T154502Z.ceed | 2026-12-13T15:45:04Z | 2026-12-13T15:45:05Z | 92 |
| run.T-type-tinyint.20261213T154506Z.6c38 | 2026-12-13T15:45:07Z | 2026-12-13T15:45:08Z | 92 |
| run.T-type-tinyint.20261214T055252Z.bda1 | 2026-12-14T05:52:53Z | 2026-12-14T05:52:54Z | 92 |
| run.T-type-tinyint.20261214T055255Z.dec4 | 2026-12-14T05:52:57Z | 2026-12-14T05:52:58Z | 92 |
| run.T-type-tinyint.20261214T144042Z.2917 | 2026-12-14T14:40:44Z | 2026-12-14T14:40:45Z | 92 |
| run.T-type-tinyint.20261214T144046Z.37d9 | 2026-12-14T14:40:48Z | 2026-12-14T14:40:49Z | 92 |
| run.T-type-tinyint.20261214T153322Z.9563 | 2026-12-14T15:33:24Z | 2026-12-14T15:33:25Z | 92 |
| run.T-type-tinyint.20261214T153326Z.b3fd | 2026-12-14T15:33:28Z | 2026-12-14T15:33:29Z | 92 |
| run.T-type-tinyint.20261215T024746Z.3a24 | 2026-12-15T02:47:48Z | 2026-12-15T02:47:49Z | 92 |
| run.T-type-tinyint.20261215T024750Z.1e0d | 2026-12-15T02:47:51Z | 2026-12-15T02:47:52Z | 92 |
| run.T-type-tinyint.20261215T050802Z.131a | 2026-12-15T05:08:04Z | 2026-12-15T05:08:05Z | 92 |
| run.T-type-tinyint.20261215T050806Z.c578 | 2026-12-15T05:08:07Z | 2026-12-15T05:08:09Z | 92 |
| run.T-type-tinyint.20261215T051057Z.413e | 2026-12-15T05:10:58Z | 2026-12-15T05:10:59Z | 92 |
| run.T-type-tinyint.20261215T051100Z.5f02 | 2026-12-15T05:11:02Z | 2026-12-15T05:11:03Z | 92 |
