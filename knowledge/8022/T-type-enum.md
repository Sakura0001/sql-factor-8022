# T-type-enum · ENUM（enum）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：ENUM
- **别名/同义词**：ENUM
- **存储**：{"value": "1 字节（≤255 成员）或 2 字节", "source": "manual"}
- **取值范围**：{"rule": "最多 65535 个成员", "source": "manual"}
- **参数**：[{"name": "members", "meaning": "成员列表", "valid": [1, 65535], "default": null}]
- **修饰符**：CHARACTER SET、COLLATE、NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`b`
- **备注**：按成员序号存储与排序
- **备注**：非法值在非严格模式写入空串
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/enum.html（最多 65535 个成员；按成员序号存储与排序；非法值在严格模式报错）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| ENUM('a','b') | accept | {"data_type": "enum", "column_type": "enum('a','b')", "charset": "utf8mb4"} | 手册：ENUM 成员列表 |
| ENUM('a') | accept | {"data_type": "enum", "column_type": "enum('a')"} |  |
| ENUM('a','b') CHARACTER SET latin1 | accept | {"data_type": "enum", "charset": "latin1"} |  |
| ENUM() | reject | — | 成员列表不能为空 |
| ENUM('a','b') NOT NULL | accept | {"data_type": "enum", "is_nullable": "NO"} |  |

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
| member-a | 'a' | strict | accept | "a" |  |
| member-b | 'b' | strict | accept | "b" |  |
| invalid-strict | 'c' | strict | reject（errno 1265） | — | 严格模式非法成员报 1265 |
| invalid-loose | 'c' | loose | accept | "" | 非严格模式写入空串并告警 |
| index-1 | 1 | strict | accept | "a" | 序号 1 对应第一个成员 |
| index-2 | 2 | strict | accept | "b" |  |
| index-0-strict | 0 | strict | reject（errno 1265） | — | 序号 0 为非法值 |
| empty-string-strict | '' | strict | reject（errno 1265） | — | 空串是非法成员 |
| case-variant | 'A' | strict | accept | "a" | 默认排序规则大小写不敏感，匹配成员 a 并回读规范值 |
| null | NULL | strict | accept | — |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-enum.compare | ENUM 比较与排序 | none | 1 | `order-by-index` | ENUM 的比较与排序 |
| fac.T-type-enum.context | ENUM 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | ENUM 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-enum.declaration | ENUM 声明形式 | none | 5 | `charset-latin1`, `empty-members`, `not-null`, `single-member`, `two-members` | ENUM 列的声明写法 |
| fac.T-type-enum.special | ENUM 特有行为 | none | 1 | `index-value` | ENUM 的类型特有行为 |
| fac.T-type-enum.value | ENUM 写入值 | none | 10 | `case-variant`, `empty-string-strict`*, `index-0-strict`*, `index-1`, `index-2`, `invalid-loose`*, `invalid-strict`*, `member-a`, `member-b`, `null`* | 写入 ENUM 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-enum.context-auto-increment | 声明 b ENUM('a','b') NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=ENUM；context=AUTO_INCREMENT；declaration=ENUM('a','b') NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 1 | 支持 1 | `cas.T-type-enum.context-auto-increment.0027.s01` |
| clm.T-type-enum.context-default-and-key | ENUM 列可使用 DEFAULT 字面量：CREATE TABLE t (b ENUM('a','b') DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 1 | 支持 1 | `cas.T-type-enum.context-default-literal.0024.s01` |
| clm.T-type-enum.context-foreign-key | ENUM 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 2 | 支持 2 | `cas.T-type-enum.context-foreign-key.0028.s01`, `cas.T-type-enum.context-foreign-key.0028.s02` |
| clm.T-type-enum.context-generated-columns | ENUM 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-enum.20261215T024343Z.5642` | 3 | 9 | 支持 9 | `cas.T-type-enum.context-generated-source.0020.s01`, `cas.T-type-enum.context-generated-source.0020.s02`, `cas.T-type-enum.context-generated-source.0020.s03` |
| clm.T-type-enum.context-index-plain | ENUM 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 3 | 支持 3 | `cas.T-type-enum.context-index-plain.0021.s01`, `cas.T-type-enum.context-index-plain.0021.s02`, `cas.T-type-enum.context-index-plain.0021.s03` |
| clm.T-type-enum.context-index-unique | ENUM 列可作为唯一索引列：CREATE TABLE t (b ENUM('a','b'), UNIQUE KEY u(b)) 声明被接受。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 1 | 支持 1 | `cas.T-type-enum.context-index-unique.0023.s01` |
| clm.T-type-enum.context-partition-key | ENUM 列可作为 KEY 分区键：CREATE TABLE t (b ENUM('a','b')) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 1 | 支持 1 | `cas.T-type-enum.context-partition-key.0029.s01` |
| clm.T-type-enum.context-prepare-binding | ENUM 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-enum.20261215T024343Z.5642` | 1 | 3 | 支持 3 | `cas.T-type-enum.context-prepare-binding.0034.s02`, `cas.T-type-enum.context-prepare-binding.0034.s04`, `cas.T-type-enum.context-prepare-binding.0034.s05` |
| clm.T-type-enum.context-primary-key | ENUM 列可作为主键：CREATE TABLE t (b ENUM('a','b') NOT NULL PRIMARY KEY) 声明被接受。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 1 | 支持 1 | `cas.T-type-enum.context-primary-key.0026.s01` |
| clm.T-type-enum.context-routine-parameter | ENUM 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 1 | 支持 1 | `cas.T-type-enum.context-routine-parameter.0033.s01` |
| clm.T-type-enum.context-temporary-table | ENUM 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 3 | 支持 3 | `cas.T-type-enum.context-temporary-table.0032.s01`, `cas.T-type-enum.context-temporary-table.0032.s02`, `cas.T-type-enum.context-temporary-table.0032.s03` |
| clm.T-type-enum.context-trigger-new | ENUM 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-enum.20261215T024343Z.5642` | 1 | 3 | 支持 3 | `cas.T-type-enum.context-trigger-new-old.0030.s02`, `cas.T-type-enum.context-trigger-new-old.0030.s03`, `cas.T-type-enum.context-trigger-new-old.0030.s04` |
| clm.T-type-enum.context-view-column | ENUM 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=ENUM；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 2 | 支持 2 | `cas.T-type-enum.context-view-column.0031.s01`, `cas.T-type-enum.context-view-column.0031.s02` |
| clm.T-type-enum.declaration-forms | ENUM 在 8.0.22 上可声明为成员列表形式：ENUM('a','b') 与 ENUM('a') 的建表被接受，information_schema 中 DATA_TYPE 为 enum、COLUMN_TYPE 保留成员列表（enum('a','b')、enum('a')），ENUM('a','b') 的 CHARACTER_SET_NAME 为 utf8mb4；带字符集的 ENUM('a','b') CHARACTER SET latin1 也被接受，DATA_TYPE 为 enum、CHARACTER_SET_NAME 为 latin1；空成员列表 ENUM() 被拒绝。 | type=ENUM；declarations=ENUM('a','b') / ENUM('a') / ENUM('a','b') CHARACTER SET latin1 / ENUM()；sql_mode=instance-default | `run.T-type-enum.20261215T024343Z.5642` | 4 | 7 | 支持 7 | `cas.T-type-enum.declaration.0001.s01`, `cas.T-type-enum.declaration.0001.s02`, `cas.T-type-enum.declaration.0002.s01` |
| clm.T-type-enum.invalid-value | ENUM('a','b') 的非法值在严格模式下被拒绝并报 1265：写入 'c'、序号 0 与空串 '' 均报 1265，且被拒绝后表中不产生行；在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下写入 'c'：语句成功并产生 1265 警告，列中保存的是空串。 | type=ENUM('a','b')；declaration=ENUM('a','b')（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION（严格）/ NO_ENGINE_SUBSTITUTION（非严格）；inputs='c' / 0 / ''；readback=b | `run.T-type-enum.20261215T024343Z.5642` | 4 | 8 | 支持 8 | `cas.T-type-enum.value-boundary.0008.s02`, `cas.T-type-enum.value-boundary.0008.s03`, `cas.T-type-enum.value-boundary.0009.s02` |
| clm.T-type-enum.member-selection | ENUM('a','b') 接受成员名与序号：写入 'a'、'b'、1、2 后回读分别为 a、b、a、b；大小写变体 'A' 写入后回读为成员规范值 'a'。 | type=ENUM('a','b')；declaration=ENUM('a','b')（可空）；sql_mode=strict；inputs='a' / 'b' / 1 / 2 / 'A'；readback=b | `run.T-type-enum.20261215T024343Z.5642` | 5 | 10 | 支持 10 | `cas.T-type-enum.value-boundary.0006.s02`, `cas.T-type-enum.value-boundary.0006.s03`, `cas.T-type-enum.value-boundary.0007.s02` |
| clm.T-type-enum.not-null-declaration | ENUM('a','b') NOT NULL 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 enum、IS_NULLABLE 为 NO。 | type=ENUM('a','b') NOT NULL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-enum.20261215T024343Z.5642` | 1 | 2 | 支持 2 | `cas.T-type-enum.declaration.0005.s01`, `cas.T-type-enum.declaration.0005.s02` |
| clm.T-type-enum.numeric-index | ENUM 参与数值运算时取成员序号（'a'→1、'b'→2）；b+0 的结果类型为浮点，CAST(b+0 AS UNSIGNED) 为整数。 | type=ENUM('a','b')；declaration=ENUM('a','b')（可空）；inputs='a' / 'b'；sql=SELECT b + 0, CAST(b + 0 AS UNSIGNED) FROM t ORDER BY b + 0 | `run.T-type-enum.20261215T024343Z.5642` | 1 | 2 | 支持 2 | `cas.T-type-enum.special-index-value.0017.s02`, `cas.T-type-enum.special-index-value.0017.s03` |
| clm.T-type-enum.order-by-index | ENUM('b','a') 按成员序号排序：ORDER BY b, id 时 'b'（第 1 个成员）排在 'a'（第 2 个成员）之前，与字典序相反。 | type=ENUM('b','a')；declaration=ENUM('b','a')（可空）；order=ORDER BY b, id；inputs='a' / 'b' | `run.T-type-enum.20261215T024343Z.5642` | 1 | 2 | 支持 2 | `cas.T-type-enum.compare.0016.s02`, `cas.T-type-enum.compare.0016.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-enum.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-auto-increment.0027` | `cas.T-type-enum.context-auto-increment.0027.s01` | define | CREATE TABLE t (b ENUM('a','b') NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-enum.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-default-literal.0024` | `cas.T-type-enum.context-default-literal.0024.s01` | define | CREATE TABLE t (b ENUM('a','b') DEFAULT 'a') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-foreign-key.0028` | `cas.T-type-enum.context-foreign-key.0028.s01` | define | CREATE TABLE p (b ENUM('a','b') NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-foreign-key.0028` | `cas.T-type-enum.context-foreign-key.0028.s02` | define | CREATE TABLE t (b ENUM('a','b'), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-generated-source.0020` | `cas.T-type-enum.context-generated-source.0020.s01` | define | CREATE TABLE t (b ENUM('a','b'), g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-source.0020` | `cas.T-type-enum.context-generated-source.0020.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-source.0020` | `cas.T-type-enum.context-generated-source.0020.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-stored-target.0019` | `cas.T-type-enum.context-generated-stored-target.0019.s01` | define | CREATE TABLE t (b ENUM('a','b'), g ENUM('a','b') GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-stored-target.0019` | `cas.T-type-enum.context-generated-stored-target.0019.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-stored-target.0019` | `cas.T-type-enum.context-generated-stored-target.0019.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-virtual-target.0018` | `cas.T-type-enum.context-generated-virtual-target.0018.s01` | define | CREATE TABLE t (b ENUM('a','b'), g ENUM('a','b') GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-virtual-target.0018` | `cas.T-type-enum.context-generated-virtual-target.0018.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-generated-virtual-target.0018` | `cas.T-type-enum.context-generated-virtual-target.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-index-plain.0021` | `cas.T-type-enum.context-index-plain.0021.s01` | define | CREATE TABLE t (b ENUM('a','b'), KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-index-plain.0021` | `cas.T-type-enum.context-index-plain.0021.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-index-plain.0021` | `cas.T-type-enum.context-index-plain.0021.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-index-unique.0023` | `cas.T-type-enum.context-index-unique.0023.s01` | define | CREATE TABLE t (b ENUM('a','b'), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-partition-key.0029` | `cas.T-type-enum.context-partition-key.0029.s01` | define | CREATE TABLE t (b ENUM('a','b')) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-prepare-binding.0034` | `cas.T-type-enum.context-prepare-binding.0034.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-prepare-binding.0034` | `cas.T-type-enum.context-prepare-binding.0034.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-prepare-binding.0034` | `cas.T-type-enum.context-prepare-binding.0034.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-primary-key.0026` | `cas.T-type-enum.context-primary-key.0026.s01` | define | CREATE TABLE t (b ENUM('a','b') NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-routine-parameter.0033` | `cas.T-type-enum.context-routine-parameter.0033.s01` | define | CREATE PROCEDURE p(IN x ENUM('a','b')) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-temporary-table.0032` | `cas.T-type-enum.context-temporary-table.0032.s01` | define | CREATE TEMPORARY TABLE tt (b ENUM('a','b')) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-temporary-table.0032` | `cas.T-type-enum.context-temporary-table.0032.s02` | write | INSERT INTO tt VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-temporary-table.0032` | `cas.T-type-enum.context-temporary-table.0032.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-trigger-new-old.0030` | `cas.T-type-enum.context-trigger-new-old.0030.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-trigger-new-old.0030` | `cas.T-type-enum.context-trigger-new-old.0030.s03` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-trigger-new-old.0030` | `cas.T-type-enum.context-trigger-new-old.0030.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.context-view-column.0031` | `cas.T-type-enum.context-view-column.0031.s01` | define | CREATE TABLE t (b ENUM('a','b')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.context-view-column.0031` | `cas.T-type-enum.context-view-column.0031.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.declaration.0001` | `cas.T-type-enum.declaration.0001.s01` | define | CREATE TABLE t (b ENUM('a','b')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.declaration.0001` | `cas.T-type-enum.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "enum"}, {"t": "str", "v": "enum('a','b')"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "enum"}, {"t": "str", "v": "enum('a','b')"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}, {"t": "nu | match | 支持 |
| `cas.T-type-enum.declaration.0002` | `cas.T-type-enum.declaration.0002.s01` | define | CREATE TABLE t (b ENUM('a')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.declaration.0002` | `cas.T-type-enum.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "enum"}, {"t": "str", "v": "enum('a')"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t":  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "enum"}, {"t": "str", "v": "enum('a')"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}, {"t": "null"} | match | 支持 |
| `cas.T-type-enum.declaration.0003` | `cas.T-type-enum.declaration.0003.s01` | define | CREATE TABLE t (b ENUM('a','b') CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.declaration.0003` | `cas.T-type-enum.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "enum"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "str", "v": "latin | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "enum"}, {"t": "str", "v": "enum('a','b')"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}, {"t": "nu | match | 支持 |
| `cas.T-type-enum.declaration.0004` | `cas.T-type-enum.declaration.0004.s01` | define | CREATE TABLE t (b ENUM()) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near ')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC'  | match | 支持 |

#### `clm.T-type-enum.invalid-value`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.value-boundary.0008` | `cas.T-type-enum.value-boundary.0008.s02` | write | INSERT INTO t VALUES ('c') | {"error_class": "data_truncated"} | {"errno": 1265, "message": "Data truncated for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1265, "Data truncated for column 'b' at row 1"]] | match | 支持 |
| `cas.T-type-enum.value-boundary.0008` | `cas.T-type-enum.value-boundary.0008.s03` | read | SELECT b FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0009` | `cas.T-type-enum.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('c') | {"warning_subset": [1265]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1265, "Data truncated for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-enum.value-boundary.0009` | `cas.T-type-enum.value-boundary.0009.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": ""}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0012` | `cas.T-type-enum.value-boundary.0012.s02` | write | INSERT INTO t VALUES (0) | {"error_class": "data_truncated"} | {"errno": 1265, "message": "Data truncated for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1265, "Data truncated for column 'b' at row 1"]] | match | 支持 |
| `cas.T-type-enum.value-boundary.0012` | `cas.T-type-enum.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0013` | `cas.T-type-enum.value-boundary.0013.s02` | write | INSERT INTO t VALUES ('') | {"error_class": "data_truncated"} | {"errno": 1265, "message": "Data truncated for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1265, "Data truncated for column 'b' at row 1"]] | match | 支持 |
| `cas.T-type-enum.value-boundary.0013` | `cas.T-type-enum.value-boundary.0013.s03` | read | SELECT b FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.member-selection`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.value-boundary.0006` | `cas.T-type-enum.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0006` | `cas.T-type-enum.value-boundary.0006.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0007` | `cas.T-type-enum.value-boundary.0007.s02` | write | INSERT INTO t VALUES ('b') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0007` | `cas.T-type-enum.value-boundary.0007.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "b"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "b"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0010` | `cas.T-type-enum.value-boundary.0010.s02` | write | INSERT INTO t VALUES (1) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0010` | `cas.T-type-enum.value-boundary.0010.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0011` | `cas.T-type-enum.value-boundary.0011.s02` | write | INSERT INTO t VALUES (2) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0011` | `cas.T-type-enum.value-boundary.0011.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "b"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "b"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0014` | `cas.T-type-enum.value-boundary.0014.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.value-boundary.0014` | `cas.T-type-enum.value-boundary.0014.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-enum.not-null-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.declaration.0005` | `cas.T-type-enum.declaration.0005.s01` | define | CREATE TABLE t (b ENUM('a','b') NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.declaration.0005` | `cas.T-type-enum.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "enum"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "enum"}, {"t": "str", "v": "enum('a','b')"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}, {"t": "nul | match | 支持 |

#### `clm.T-type-enum.numeric-index`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.special-index-value.0017` | `cas.T-type-enum.special-index-value.0017.s02` | write | INSERT INTO t VALUES ('a'), ('b') | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.special-index-value.0017` | `cas.T-type-enum.special-index-value.0017.s03` | read | SELECT b + 0, CAST(b + 0 AS UNSIGNED) FROM t ORDER BY b + 0 | {"rows": [[{"t": "float", "v": "1.0"}, {"t": "int", "v": 1}], [{"t": "float", "v": "2.0"}, {"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "float", "v": "1.0"}, {"t": "int", "v": 1}], [{"t": "float", "v": "2.0"}, {"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics" | match | 支持 |

#### `clm.T-type-enum.order-by-index`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-enum.compare.0016` | `cas.T-type-enum.compare.0016.s02` | write | INSERT INTO t VALUES (1, 'a'), (2, 'b') | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-enum.compare.0016` | `cas.T-type-enum.compare.0016.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 2}], [{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 2}], [{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-enum.context-observed | ENUM 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=ENUM；contexts=default-expression / index-prefix | `run.T-type-enum.20261215T024343Z.5642` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-enum.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-enum.context-default-expression.0025 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-enum.context-index-prefix.0022 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-enum.value-boundary.0015 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-enum
python3 -m lab.mysql8022.run --package T-type-enum
python3 -m tools.compare_runs --package T-type-enum
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-enum.20261213T142712Z.d6f8 | 2026-12-13T14:27:14Z | 2026-12-13T14:27:15Z | 34 |
| run.T-type-enum.20261213T142933Z.5950 | 2026-12-13T14:29:35Z | 2026-12-13T14:29:36Z | 34 |
| run.T-type-enum.20261213T151005Z.4ecb | 2026-12-13T15:10:07Z | 2026-12-13T15:10:08Z | 34 |
| run.T-type-enum.20261213T154058Z.8e36 | 2026-12-13T15:40:59Z | 2026-12-13T15:41:00Z | 34 |
| run.T-type-enum.20261213T154101Z.7a7b | 2026-12-13T15:41:03Z | 2026-12-13T15:41:03Z | 34 |
| run.T-type-enum.20261214T043046Z.8c26 | 2026-12-14T04:30:47Z | 2026-12-14T04:30:48Z | 34 |
| run.T-type-enum.20261214T043049Z.7f0d | 2026-12-14T04:30:50Z | 2026-12-14T04:30:51Z | 34 |
| run.T-type-enum.20261214T152917Z.8d0a | 2026-12-14T15:29:19Z | 2026-12-14T15:29:20Z | 34 |
| run.T-type-enum.20261214T152921Z.ef28 | 2026-12-14T15:29:22Z | 2026-12-14T15:29:23Z | 34 |
| run.T-type-enum.20261215T024340Z.6b12 | 2026-12-15T02:43:41Z | 2026-12-15T02:43:42Z | 34 |
| run.T-type-enum.20261215T024343Z.5642 | 2026-12-15T02:43:45Z | 2026-12-15T02:43:45Z | 34 |
