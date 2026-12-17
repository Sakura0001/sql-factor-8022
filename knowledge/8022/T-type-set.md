# T-type-set · SET（set）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：SET
- **别名/同义词**：SET
- **存储**：{"value": "1..8 字节（按成员数）", "source": "manual"}
- **取值范围**：{"rule": "最多 64 个成员", "source": "manual"}
- **参数**：[{"name": "members", "meaning": "成员列表", "valid": [1, 64], "default": null}]
- **修饰符**：CHARACTER SET、COLLATE、NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`b`
- **备注**：按位图存储
- **备注**：值按成员定义顺序归一化
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/set.html（最多 64 个成员；按位图存储；值按定义顺序归一化）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| SET('a','b') | accept | {"data_type": "set", "column_type": "set('a','b')", "charset": "utf8mb4"} |  |
| SET('a','b','c') | accept | {"data_type": "set", "column_type": "set('a','b','c')"} |  |
| SET('a','b') CHARACTER SET latin1 | accept | {"data_type": "set", "charset": "latin1"} |  |
| SET() | reject | — | 成员列表不能为空 |
| SET('a','b') NOT NULL | accept | {"data_type": "set", "is_nullable": "NO"} |  |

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
| single | 'a' | strict | accept | "a" |  |
| two-in-order | 'a,b' | strict | accept | "a,b" |  |
| two-reversed | 'b,a' | strict | accept | "a,b" | 手册：SET 值按成员定义顺序归一化 |
| duplicate | 'a,a' | strict | accept | "a" | 重复成员只保留一次 |
| empty-set | '' | strict | accept | "" | 空串是合法的空集合 |
| invalid-strict | 'x' | strict | reject（errno 1265） | — |  |
| invalid-loose | 'x' | loose | either | — | 非严格模式非法成员的处理按观察记录 |
| bitmask | 3 | strict | accept | "a,b" | 数值按位图解释：3 = a|b |
| null | NULL | strict | accept | — |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-set.compare | SET 比较与排序 | none | 1 | `order-by-bitmask` | SET 的比较与排序 |
| fac.T-type-set.context | SET 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | SET 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-set.declaration | SET 声明形式 | none | 5 | `charset-latin1`, `empty-members`, `not-null`, `three-members`, `two-members` | SET 列的声明写法 |
| fac.T-type-set.special | SET 特有行为 | none | 1 | `bitmask-and-find-in-set` | SET 的类型特有行为 |
| fac.T-type-set.value | SET 写入值 | none | 9 | `bitmask`, `duplicate`, `empty-set`*, `invalid-loose`*, `invalid-strict`*, `null`*, `single`, `two-in-order`, `two-reversed` | 写入 SET 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-set.bitmask | SET 参与数值运算时取位图值（'a'→1、'a,b'→3），b+0 为浮点、CAST 后为整数；FIND_IN_SET('a', b) 返回成员位置 1。 | type=SET('a','b')；declaration=SET('a','b')（可空）；inputs='a,b' / 'a'；sql=SELECT b + 0, CAST(b + 0 AS UNSIGNED), FIND_IN_SET('a', b) FROM t ORDER BY b + 0 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.special-bitmask-and-find-in-set.0016.s02`, `cas.T-type-set.special-bitmask-and-find-in-set.0016.s03` |
| clm.T-type-set.context-auto-increment | 声明 b SET('a','b') NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=SET；context=AUTO_INCREMENT；declaration=SET('a','b') NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 1 | 支持 1 | `cas.T-type-set.context-auto-increment.0026.s01` |
| clm.T-type-set.context-default-and-key | SET 列可使用 DEFAULT 字面量：CREATE TABLE t (b SET('a','b') DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 1 | 支持 1 | `cas.T-type-set.context-default-literal.0023.s01` |
| clm.T-type-set.context-foreign-key | SET 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.context-foreign-key.0027.s01`, `cas.T-type-set.context-foreign-key.0027.s02` |
| clm.T-type-set.context-generated-columns | SET 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-set.20261215T024638Z.5e55` | 3 | 9 | 支持 9 | `cas.T-type-set.context-generated-source.0019.s01`, `cas.T-type-set.context-generated-source.0019.s02`, `cas.T-type-set.context-generated-source.0019.s03` |
| clm.T-type-set.context-index-plain | SET 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 3 | 支持 3 | `cas.T-type-set.context-index-plain.0020.s01`, `cas.T-type-set.context-index-plain.0020.s02`, `cas.T-type-set.context-index-plain.0020.s03` |
| clm.T-type-set.context-index-unique | SET 列可作为唯一索引列：CREATE TABLE t (b SET('a','b'), UNIQUE KEY u(b)) 声明被接受。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 1 | 支持 1 | `cas.T-type-set.context-index-unique.0022.s01` |
| clm.T-type-set.context-partition-key | SET 列可作为 KEY 分区键：CREATE TABLE t (b SET('a','b')) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 1 | 支持 1 | `cas.T-type-set.context-partition-key.0028.s01` |
| clm.T-type-set.context-prepare-binding | SET 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-set.20261215T024638Z.5e55` | 1 | 3 | 支持 3 | `cas.T-type-set.context-prepare-binding.0033.s02`, `cas.T-type-set.context-prepare-binding.0033.s04`, `cas.T-type-set.context-prepare-binding.0033.s05` |
| clm.T-type-set.context-primary-key | SET 列可作为主键：CREATE TABLE t (b SET('a','b') NOT NULL PRIMARY KEY) 声明被接受。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 1 | 支持 1 | `cas.T-type-set.context-primary-key.0025.s01` |
| clm.T-type-set.context-routine-parameter | SET 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 1 | 支持 1 | `cas.T-type-set.context-routine-parameter.0032.s01` |
| clm.T-type-set.context-temporary-table | SET 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 3 | 支持 3 | `cas.T-type-set.context-temporary-table.0031.s01`, `cas.T-type-set.context-temporary-table.0031.s02`, `cas.T-type-set.context-temporary-table.0031.s03` |
| clm.T-type-set.context-trigger-new | SET 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-set.20261215T024638Z.5e55` | 1 | 3 | 支持 3 | `cas.T-type-set.context-trigger-new-old.0029.s02`, `cas.T-type-set.context-trigger-new-old.0029.s03`, `cas.T-type-set.context-trigger-new-old.0029.s04` |
| clm.T-type-set.context-view-column | SET 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=SET；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.context-view-column.0030.s01`, `cas.T-type-set.context-view-column.0030.s02` |
| clm.T-type-set.declaration-forms | SET 在 8.0.22 上可声明为成员列表形式：SET('a','b') 与 SET('a','b','c') 的建表被接受，information_schema 中 DATA_TYPE 为 set、COLUMN_TYPE 保留成员列表（set('a','b')、set('a','b','c')），SET('a','b') 的 CHARACTER_SET_NAME 为 utf8mb4；带字符集的 SET('a','b') CHARACTER SET latin1 也被接受，DATA_TYPE 为 set、CHARACTER_SET_NAME 为 latin1；空成员列表 SET() 被拒绝。 | type=SET；declarations=SET('a','b') / SET('a','b','c') / SET('a','b') CHARACTER SET latin1 / SET()；sql_mode=instance-default | `run.T-type-set.20261215T024638Z.5e55` | 4 | 7 | 支持 7 | `cas.T-type-set.declaration.0001.s01`, `cas.T-type-set.declaration.0001.s02`, `cas.T-type-set.declaration.0002.s01` |
| clm.T-type-set.empty-set | SET('a','b') 接受空串 '' 作为空集合：写入 '' 回读为 ''。 | type=SET('a','b')；declaration=SET('a','b')（可空）；sql_mode=strict；input=''；readback=b | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.value-boundary.0010.s02`, `cas.T-type-set.value-boundary.0010.s03` |
| clm.T-type-set.invalid-value | 向 SET('a','b') 写入非法成员 'x'，在严格模式下被拒绝并报 1265。 | type=SET('a','b')；declaration=SET('a','b')（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='x' | `run.T-type-set.20261215T024638Z.5e55` | 1 | 1 | 支持 1 | `cas.T-type-set.value-boundary.0011.s02` |
| clm.T-type-set.normalization | SET('a','b') 的成员按定义顺序输出并去重：写入 'a,b' 与 'b,a' 均回读为 'a,b'，写入重复成员 'a,a' 回读为 'a'。 | type=SET('a','b')；declaration=SET('a','b')（可空）；sql_mode=strict；inputs='a,b' / 'b,a' / 'a,a'；readback=b | `run.T-type-set.20261215T024638Z.5e55` | 3 | 6 | 支持 6 | `cas.T-type-set.value-boundary.0007.s02`, `cas.T-type-set.value-boundary.0007.s03`, `cas.T-type-set.value-boundary.0008.s02` |
| clm.T-type-set.not-null-declaration | SET('a','b') NOT NULL 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 set、IS_NULLABLE 为 NO。 | type=SET('a','b') NOT NULL；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.declaration.0005.s01`, `cas.T-type-set.declaration.0005.s02` |
| clm.T-type-set.numeric-bitmask-input | SET('a','b') 按位图解释数值输入：写入 3 回读为 'a,b'。 | type=SET('a','b')；declaration=SET('a','b')（可空）；sql_mode=strict；input=3；readback=b | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.value-boundary.0013.s02`, `cas.T-type-set.value-boundary.0013.s03` |
| clm.T-type-set.order-by-bitmask | SET('a','b') 列按位图值升序排序（ORDER BY b + 0, id）：'' < 'a' < 'a,b'，返回 id 3、2、1。 | type=SET('a','b')；declaration=SET('a','b')（可空）；order=ORDER BY b + 0, id；sql_mode=instance-default；inputs='a,b' / 'a' / '' | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.compare.0015.s02`, `cas.T-type-set.compare.0015.s03` |
| clm.T-type-set.single-member-roundtrip | SET('a','b') 列在严格模式下写入单个成员 'a' 成功（语句未报错），回读为 'a'。 | type=SET('a','b')；declaration=SET('a','b')（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；input='a' | `run.T-type-set.20261215T024638Z.5e55` | 1 | 2 | 支持 2 | `cas.T-type-set.value-boundary.0006.s02`, `cas.T-type-set.value-boundary.0006.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-set.bitmask`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.special-bitmask-and-find-in-set.0016` | `cas.T-type-set.special-bitmask-and-find-in-set.0016.s02` | write | INSERT INTO t VALUES ('a,b'), ('a') | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.special-bitmask-and-find-in-set.0016` | `cas.T-type-set.special-bitmask-and-find-in-set.0016.s03` | read | SELECT b + 0, CAST(b + 0 AS UNSIGNED), FIND_IN_SET('a', b) FROM t ORDER BY b + 0 | {"rows": [[{"t": "float", "v": "1.0"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}], [{"t": "float", "v": "3.0"}, {"t": "int", "v": 3}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "float", "v": "1.0"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}], [{"t": "float", "v": "3.0"}, {"t": "int", "v": 3}, {"t": "int", "v":  | match | 支持 |

#### `clm.T-type-set.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-auto-increment.0026` | `cas.T-type-set.context-auto-increment.0026.s01` | define | CREATE TABLE t (b SET('a','b') NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-set.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-default-literal.0023` | `cas.T-type-set.context-default-literal.0023.s01` | define | CREATE TABLE t (b SET('a','b') DEFAULT 'a') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-foreign-key.0027` | `cas.T-type-set.context-foreign-key.0027.s01` | define | CREATE TABLE p (b SET('a','b') NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-foreign-key.0027` | `cas.T-type-set.context-foreign-key.0027.s02` | define | CREATE TABLE t (b SET('a','b'), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-generated-source.0019` | `cas.T-type-set.context-generated-source.0019.s01` | define | CREATE TABLE t (b SET('a','b'), g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-source.0019` | `cas.T-type-set.context-generated-source.0019.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-source.0019` | `cas.T-type-set.context-generated-source.0019.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-stored-target.0018` | `cas.T-type-set.context-generated-stored-target.0018.s01` | define | CREATE TABLE t (b SET('a','b'), g SET('a','b') GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-stored-target.0018` | `cas.T-type-set.context-generated-stored-target.0018.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-stored-target.0018` | `cas.T-type-set.context-generated-stored-target.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-virtual-target.0017` | `cas.T-type-set.context-generated-virtual-target.0017.s01` | define | CREATE TABLE t (b SET('a','b'), g SET('a','b') GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-virtual-target.0017` | `cas.T-type-set.context-generated-virtual-target.0017.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-generated-virtual-target.0017` | `cas.T-type-set.context-generated-virtual-target.0017.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-index-plain.0020` | `cas.T-type-set.context-index-plain.0020.s01` | define | CREATE TABLE t (b SET('a','b'), KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-index-plain.0020` | `cas.T-type-set.context-index-plain.0020.s02` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-index-plain.0020` | `cas.T-type-set.context-index-plain.0020.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-index-unique.0022` | `cas.T-type-set.context-index-unique.0022.s01` | define | CREATE TABLE t (b SET('a','b'), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-partition-key.0028` | `cas.T-type-set.context-partition-key.0028.s01` | define | CREATE TABLE t (b SET('a','b')) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-prepare-binding.0033` | `cas.T-type-set.context-prepare-binding.0033.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-prepare-binding.0033` | `cas.T-type-set.context-prepare-binding.0033.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-prepare-binding.0033` | `cas.T-type-set.context-prepare-binding.0033.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-primary-key.0025` | `cas.T-type-set.context-primary-key.0025.s01` | define | CREATE TABLE t (b SET('a','b') NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-routine-parameter.0032` | `cas.T-type-set.context-routine-parameter.0032.s01` | define | CREATE PROCEDURE p(IN x SET('a','b')) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-temporary-table.0031` | `cas.T-type-set.context-temporary-table.0031.s01` | define | CREATE TEMPORARY TABLE tt (b SET('a','b')) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-temporary-table.0031` | `cas.T-type-set.context-temporary-table.0031.s02` | write | INSERT INTO tt VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-temporary-table.0031` | `cas.T-type-set.context-temporary-table.0031.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-trigger-new-old.0029` | `cas.T-type-set.context-trigger-new-old.0029.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-trigger-new-old.0029` | `cas.T-type-set.context-trigger-new-old.0029.s03` | write | INSERT INTO t(b) VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-trigger-new-old.0029` | `cas.T-type-set.context-trigger-new-old.0029.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.context-view-column.0030` | `cas.T-type-set.context-view-column.0030.s01` | define | CREATE TABLE t (b SET('a','b')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.context-view-column.0030` | `cas.T-type-set.context-view-column.0030.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.declaration.0001` | `cas.T-type-set.declaration.0001.s01` | define | CREATE TABLE t (b SET('a','b')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.declaration.0001` | `cas.T-type-set.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "set"}, {"t": "str", "v": "set('a','b')"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "set"}, {"t": "str", "v": "set('a','b')"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 3}, {"t": "int", "v": 12}, {"t": "nul | match | 支持 |
| `cas.T-type-set.declaration.0002` | `cas.T-type-set.declaration.0002.s01` | define | CREATE TABLE t (b SET('a','b','c')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.declaration.0002` | `cas.T-type-set.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "set"}, {"t": "str", "v": "set('a','b','c')"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "set"}, {"t": "str", "v": "set('a','b','c')"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 5}, {"t": "int", "v": 20}, {"t":  | match | 支持 |
| `cas.T-type-set.declaration.0003` | `cas.T-type-set.declaration.0003.s01` | define | CREATE TABLE t (b SET('a','b') CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.declaration.0003` | `cas.T-type-set.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "set"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "str", "v": "latin1 | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "set"}, {"t": "str", "v": "set('a','b')"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 3}, {"t": "int", "v": 3}, {"t": "null | match | 支持 |
| `cas.T-type-set.declaration.0004` | `cas.T-type-set.declaration.0004.s01` | define | CREATE TABLE t (b SET()) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near ')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC'  | match | 支持 |

#### `clm.T-type-set.empty-set`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.value-boundary.0010` | `cas.T-type-set.value-boundary.0010.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0010` | `cas.T-type-set.value-boundary.0010.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": ""}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.invalid-value`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.value-boundary.0011` | `cas.T-type-set.value-boundary.0011.s02` | write | INSERT INTO t VALUES ('x') | {"error_class": "data_truncated"} | {"errno": 1265, "message": "Data truncated for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1265, "Data truncated for column 'b' at row 1"]] | match | 支持 |

#### `clm.T-type-set.normalization`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.value-boundary.0007` | `cas.T-type-set.value-boundary.0007.s02` | write | INSERT INTO t VALUES ('a,b') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0007` | `cas.T-type-set.value-boundary.0007.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a,b"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a,b"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0008` | `cas.T-type-set.value-boundary.0008.s02` | write | INSERT INTO t VALUES ('b,a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0008` | `cas.T-type-set.value-boundary.0008.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a,b"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a,b"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0009` | `cas.T-type-set.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('a,a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0009` | `cas.T-type-set.value-boundary.0009.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.not-null-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.declaration.0005` | `cas.T-type-set.declaration.0005.s01` | define | CREATE TABLE t (b SET('a','b') NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.declaration.0005` | `cas.T-type-set.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "set"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "set"}, {"t": "str", "v": "set('a','b')"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 3}, {"t": "int", "v": 12}, {"t": "null | match | 支持 |

#### `clm.T-type-set.numeric-bitmask-input`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.value-boundary.0013` | `cas.T-type-set.value-boundary.0013.s02` | write | INSERT INTO t VALUES (3) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0013` | `cas.T-type-set.value-boundary.0013.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a,b"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a,b"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.order-by-bitmask`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.compare.0015` | `cas.T-type-set.compare.0015.s02` | write | INSERT INTO t VALUES (1, 'a,b'), (2, 'a'), (3, '') | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.compare.0015` | `cas.T-type-set.compare.0015.s03` | read | SELECT id FROM t ORDER BY b + 0, id | {"rows": [[{"t": "int", "v": 3}], [{"t": "int", "v": 2}], [{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}], [{"t": "int", "v": 2}], [{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-set.single-member-roundtrip`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-set.value-boundary.0006` | `cas.T-type-set.value-boundary.0006.s02` | write | INSERT INTO t VALUES ('a') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-set.value-boundary.0006` | `cas.T-type-set.value-boundary.0006.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "a"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "a"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-set.context-observed | SET 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=SET；contexts=default-expression / index-prefix | `run.T-type-set.20261215T024638Z.5e55` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-set.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-set.context-default-expression.0024 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-set.context-index-prefix.0021 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-set.value-boundary.0012 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-set.value-boundary.0014 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-set
python3 -m lab.mysql8022.run --package T-type-set
python3 -m tools.compare_runs --package T-type-set
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-set.20261213T142810Z.b56e | 2026-12-13T14:28:12Z | 2026-12-13T14:28:13Z | 33 |
| run.T-type-set.20261213T143032Z.91e7 | 2026-12-13T14:30:33Z | 2026-12-13T14:30:34Z | 33 |
| run.T-type-set.20261213T151103Z.b746 | 2026-12-13T15:11:05Z | 2026-12-13T15:11:05Z | 33 |
| run.T-type-set.20261213T154351Z.ecb7 | 2026-12-13T15:43:53Z | 2026-12-13T15:43:53Z | 33 |
| run.T-type-set.20261213T154354Z.bfff | 2026-12-13T15:43:56Z | 2026-12-13T15:43:57Z | 33 |
| run.T-type-set.20261214T051504Z.1c8e | 2026-12-14T05:15:05Z | 2026-12-14T05:15:06Z | 33 |
| run.T-type-set.20261214T053131Z.9bf7 | 2026-12-14T05:31:33Z | 2026-12-14T05:31:33Z | 33 |
| run.T-type-set.20261214T153211Z.76e6 | 2026-12-14T15:32:12Z | 2026-12-14T15:32:13Z | 33 |
| run.T-type-set.20261214T153214Z.7aad | 2026-12-14T15:32:16Z | 2026-12-14T15:32:17Z | 33 |
| run.T-type-set.20261215T024634Z.58af | 2026-12-15T02:46:36Z | 2026-12-15T02:46:37Z | 33 |
| run.T-type-set.20261215T024638Z.5e55 | 2026-12-15T02:46:39Z | 2026-12-15T02:46:40Z | 33 |
