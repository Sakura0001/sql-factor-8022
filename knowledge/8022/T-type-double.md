# T-type-double · DOUBLE（numeric-floating）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：DOUBLE
- **别名/同义词**：DOUBLE、DOUBLE PRECISION、REAL
- **存储**：{"value": 8, "source": "manual"}
- **取值范围**：{"note": "近似范围，见手册", "source": "manual"}
- **参数**：[{"name": "p", "meaning": "精度位数（0..53）", "valid": [0, 53], "default": null}, {"name": "M,D", "meaning": "已弃用的显示宽度与标度", "valid": null, "default": null}]
- **修饰符**：UNSIGNED（弃用）、ZEROFILL、NOT NULL、DEFAULT
- **字符集适用**：False
- **回读表达式**：`b`
- **备注**：REAL 默认等于 DOUBLE；REAL_AS_FLOAT 模式下等于 FLOAT
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/floating-point-types.html（FLOAT 4 字节、DOUBLE 8 字节；FLOAT(p) p>24 时为 DOUBLE）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| DOUBLE | accept | {"data_type": "double"} | 手册：默认声明 |
| DOUBLE(24) | reject | — | 手册：DOUBLE 只接受 (M,D)，不接受 (p) |
| DOUBLE(10,2) | accept | {"data_type": "double"} | M,D 形式已弃用但仍接受 |
| DOUBLE NOT NULL | accept | {"data_type": "double", "is_nullable": "NO"} |  |
| DOUBLE UNSIGNED | accept | {"data_type": "double"} | 浮点 UNSIGNED 已弃用 |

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
| auto-increment | AUTO_INCREMENT（浮点类型） | accept | as_expected | success | MySQL 8.0 CREATE TABLE 文档列出浮点类型并注明自 8.0.17 起弃用 |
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
| zero | 0 | strict | accept | 0.0 |  |
| one-half | 1.5 | strict | accept | 1.5 |  |
| negative | -1.5 | strict | accept | -1.5 |  |
| text | '1.5' | strict | accept | 1.5 |  |
| null | NULL | strict | accept | — |  |
| max | 1.7976931348623157e308 | strict | either | — | 上界值能否写入与回读形式按观察记录 |
| above-max | 1e400 | strict | reject（errno 1367） | — | 数学推导：1e400 超出 DOUBLE 可表示范围（DBL_MAX ≈ 1.7976931348623157e308），字面量在解析期即被拒绝，与列类型和 sql_mode 无关；错误号 1367 （ER_ILLEGAL_VALUE_FOR_TYPE，服务端错误参考）；已在 8.0.22 隔离实例实测确认（严格与非严格模式同为 1367） |
| precision-loss | 0.1 | strict | either | — | 二进制浮点无法精确表示 0.1，回读形式按观察记录 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-double.compare | DOUBLE 比较与排序 | none | 1 | `order-float` | DOUBLE 的比较与排序 |
| fac.T-type-double.context | DOUBLE 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | DOUBLE 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-double.declaration | DOUBLE 声明形式 | none | 5 | `bare`, `m-d`, `not-null`, `precision-not-allowed`, `unsigned` | DOUBLE 列的声明写法 |
| fac.T-type-double.value | DOUBLE 写入值 | none | 8 | `above-max`*, `max`*, `negative`, `null`*, `one-half`, `precision-loss`, `text`, `zero` | 写入 DOUBLE 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-double.basic-values | DOUBLE 可写入 0、1.5、-1.5 与文本 '1.5'，并按浮点回读为同样的数值。 | type=DOUBLE；declaration=裸类型 DOUBLE（可空）；sql_mode=strict；inputs=0 / 1.5 / -1.5 / '1.5' | `run.T-type-double.20261215T024333Z.9022` | 4 | 8 | 支持 8 | `cas.T-type-double.value-boundary.0006.s02`, `cas.T-type-double.value-boundary.0006.s03`, `cas.T-type-double.value-boundary.0007.s02` |
| clm.T-type-double.context-auto-increment | DOUBLE 列的 AUTO_INCREMENT 声明在 8.0.22 上仍被接受：CREATE TABLE t (b DOUBLE NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC 成功（无错误）。该用法自 MySQL 8.0.17 起弃用，本结论只覆盖声明被接受这一点。 | type=DOUBLE；context=AUTO_INCREMENT；declaration=DOUBLE NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC | `run.T-type-double.20261215T024333Z.9022` | 1 | 1 | 支持 1 | `cas.T-type-double.context-auto-increment.0024.s01` |
| clm.T-type-double.context-auto-increment-deprecated-warning | 上述 DOUBLE AUTO_INCREMENT 声明在 8.0.22 上立即产生弃用警告 3856：“AUTO_INCREMENT support for FLOAT/DOUBLE columns is deprecated and will be removed in a future release.” | type=DOUBLE；context=AUTO_INCREMENT；declaration=DOUBLE NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；diagnostic=Warning 3856 | `run.T-type-double.20261215T024333Z.9022` | 1 | 1 | 支持 1 | `cas.T-type-double.context-auto-increment.0024.s01` |
| clm.T-type-double.context-auto-increment-sequence | 在上述 DOUBLE AUTO_INCREMENT 表中连续插入两个 NULL 后，按 b 升序读回 1.0 与 2.0。 | type=DOUBLE；context=AUTO_INCREMENT；declaration=DOUBLE NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；inputs=NULL, NULL；readback=SELECT b FROM t ORDER BY b | `run.T-type-double.20261215T024333Z.9022` | 1 | 2 | 支持 2 | `cas.T-type-double.context-auto-increment.0024.s02`, `cas.T-type-double.context-auto-increment.0024.s03` |
| clm.T-type-double.context-default-and-key | DOUBLE 列可使用 DEFAULT 字面量：CREATE TABLE t (b DOUBLE DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-double.20261215T024333Z.9022` | 1 | 1 | 支持 1 | `cas.T-type-double.context-default-literal.0021.s01` |
| clm.T-type-double.context-foreign-key | DOUBLE 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-double.20261215T024333Z.9022` | 1 | 2 | 支持 2 | `cas.T-type-double.context-foreign-key.0025.s01`, `cas.T-type-double.context-foreign-key.0025.s02` |
| clm.T-type-double.context-generated-columns | DOUBLE 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-double.20261215T024333Z.9022` | 3 | 9 | 支持 9 | `cas.T-type-double.context-generated-source.0017.s01`, `cas.T-type-double.context-generated-source.0017.s02`, `cas.T-type-double.context-generated-source.0017.s03` |
| clm.T-type-double.context-index-plain | DOUBLE 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-double.20261215T024333Z.9022` | 1 | 3 | 支持 3 | `cas.T-type-double.context-index-plain.0018.s01`, `cas.T-type-double.context-index-plain.0018.s02`, `cas.T-type-double.context-index-plain.0018.s03` |
| clm.T-type-double.context-index-unique | DOUBLE 列可作为唯一索引列：CREATE TABLE t (b DOUBLE, UNIQUE KEY u(b)) 声明被接受。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-double.20261215T024333Z.9022` | 1 | 1 | 支持 1 | `cas.T-type-double.context-index-unique.0020.s01` |
| clm.T-type-double.context-partition-key | DOUBLE 列可作为 KEY 分区键：CREATE TABLE t (b DOUBLE) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-double.20261215T024333Z.9022` | 1 | 1 | 支持 1 | `cas.T-type-double.context-partition-key.0026.s01` |
| clm.T-type-double.context-prepare-binding | DOUBLE 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-double.20261215T024333Z.9022` | 1 | 3 | 支持 3 | `cas.T-type-double.context-prepare-binding.0031.s02`, `cas.T-type-double.context-prepare-binding.0031.s04`, `cas.T-type-double.context-prepare-binding.0031.s05` |
| clm.T-type-double.context-primary-key | DOUBLE 列可作为主键：CREATE TABLE t (b DOUBLE NOT NULL PRIMARY KEY) 声明被接受。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-double.20261215T024333Z.9022` | 1 | 1 | 支持 1 | `cas.T-type-double.context-primary-key.0023.s01` |
| clm.T-type-double.context-routine-parameter | DOUBLE 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-double.20261215T024333Z.9022` | 1 | 1 | 支持 1 | `cas.T-type-double.context-routine-parameter.0030.s01` |
| clm.T-type-double.context-temporary-table | DOUBLE 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-double.20261215T024333Z.9022` | 1 | 3 | 支持 3 | `cas.T-type-double.context-temporary-table.0029.s01`, `cas.T-type-double.context-temporary-table.0029.s02`, `cas.T-type-double.context-temporary-table.0029.s03` |
| clm.T-type-double.context-trigger-new | DOUBLE 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-double.20261215T024333Z.9022` | 1 | 3 | 支持 3 | `cas.T-type-double.context-trigger-new-old.0027.s02`, `cas.T-type-double.context-trigger-new-old.0027.s03`, `cas.T-type-double.context-trigger-new-old.0027.s04` |
| clm.T-type-double.context-view-column | DOUBLE 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=DOUBLE；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-double.20261215T024333Z.9022` | 1 | 2 | 支持 2 | `cas.T-type-double.context-view-column.0028.s01`, `cas.T-type-double.context-view-column.0028.s02` |
| clm.T-type-double.declaration-forms | DOUBLE 在 8.0.22 上可声明为裸类型、DOUBLE(10,2) 与 DOUBLE NOT NULL：三种声明的建表都被接受，information_schema 中 DATA_TYPE 均为 double（DOUBLE NOT NULL 的 IS_NULLABLE 为 NO）；DOUBLE(24)（(p) 形式）被拒绝。 | type=DOUBLE；sql_mode=instance-default | `run.T-type-double.20261215T024333Z.9022` | 4 | 7 | 支持 7 | `cas.T-type-double.declaration.0001.s01`, `cas.T-type-double.declaration.0001.s02`, `cas.T-type-double.declaration.0002.s01` |
| clm.T-type-double.null-order | DOUBLE 列升序排序（ORDER BY b, id）时 NULL 排在最前，其余按数值升序排列（-1.5 < 0 < 1.5），返回 id 1、3、4、2。 | type=DOUBLE；declaration=裸类型 DOUBLE（可空）；order=ORDER BY b, id；sql_mode=instance-default；inputs=NULL / 1.5 / -1.5 / 0 | `run.T-type-double.20261215T024333Z.9022` | 1 | 2 | 支持 2 | `cas.T-type-double.compare.0014.s02`, `cas.T-type-double.compare.0014.s03` |
| clm.T-type-double.unsigned-declaration | DOUBLE UNSIGNED 的声明在 8.0.22 上被接受：information_schema.COLUMNS 中 DATA_TYPE 为 double。 | type=DOUBLE UNSIGNED；engine=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=instance-default | `run.T-type-double.20261215T024333Z.9022` | 1 | 2 | 支持 2 | `cas.T-type-double.declaration.0005.s01`, `cas.T-type-double.declaration.0005.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-double.basic-values`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.value-boundary.0006` | `cas.T-type-double.value-boundary.0006.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.value-boundary.0006` | `cas.T-type-double.value-boundary.0006.s03` | read | SELECT b FROM t | {"rows": [[{"t": "float", "v": "0.0"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "float", "v": "0.0"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.value-boundary.0007` | `cas.T-type-double.value-boundary.0007.s02` | write | INSERT INTO t VALUES (1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.value-boundary.0007` | `cas.T-type-double.value-boundary.0007.s03` | read | SELECT b FROM t | {"rows": [[{"t": "float", "v": "1.5"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "float", "v": "1.5"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.value-boundary.0008` | `cas.T-type-double.value-boundary.0008.s02` | write | INSERT INTO t VALUES (-1.5) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.value-boundary.0008` | `cas.T-type-double.value-boundary.0008.s03` | read | SELECT b FROM t | {"rows": [[{"t": "float", "v": "-1.5"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "float", "v": "-1.5"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.value-boundary.0009` | `cas.T-type-double.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('1.5') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.value-boundary.0009` | `cas.T-type-double.value-boundary.0009.s03` | read | SELECT b FROM t | {"rows": [[{"t": "float", "v": "1.5"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "float", "v": "1.5"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-auto-increment.0024` | `cas.T-type-double.context-auto-increment.0024.s01` | define | CREATE TABLE t (b DOUBLE NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"diagnostic_codes": [3856]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3856, "AUTO_INCREMENT support for FLOAT/DOUBLE columns is deprecated and will be removed | match | 支持 |

#### `clm.T-type-double.context-auto-increment-deprecated-warning`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-auto-increment.0024` | `cas.T-type-double.context-auto-increment.0024.s01` | define | CREATE TABLE t (b DOUBLE NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"diagnostic_codes": [3856]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3856, "AUTO_INCREMENT support for FLOAT/DOUBLE columns is deprecated and will be removed | match | 支持 |

#### `clm.T-type-double.context-auto-increment-sequence`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-auto-increment.0024` | `cas.T-type-double.context-auto-increment.0024.s02` | write | INSERT INTO t VALUES (NULL), (NULL) | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-auto-increment.0024` | `cas.T-type-double.context-auto-increment.0024.s03` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "float", "v": "1.0"}], [{"t": "float", "v": "2.0"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "float", "v": "1.0"}], [{"t": "float", "v": "2.0"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-default-literal.0021` | `cas.T-type-double.context-default-literal.0021.s01` | define | CREATE TABLE t (b DOUBLE DEFAULT 0) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-foreign-key.0025` | `cas.T-type-double.context-foreign-key.0025.s01` | define | CREATE TABLE p (b DOUBLE NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-foreign-key.0025` | `cas.T-type-double.context-foreign-key.0025.s02` | define | CREATE TABLE t (b DOUBLE, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-generated-source.0017` | `cas.T-type-double.context-generated-source.0017.s01` | define | CREATE TABLE t (b DOUBLE, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-source.0017` | `cas.T-type-double.context-generated-source.0017.s02` | write | INSERT INTO t(b) VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-source.0017` | `cas.T-type-double.context-generated-source.0017.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-stored-target.0016` | `cas.T-type-double.context-generated-stored-target.0016.s01` | define | CREATE TABLE t (b DOUBLE, g DOUBLE GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-stored-target.0016` | `cas.T-type-double.context-generated-stored-target.0016.s02` | write | INSERT INTO t(b) VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-stored-target.0016` | `cas.T-type-double.context-generated-stored-target.0016.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-virtual-target.0015` | `cas.T-type-double.context-generated-virtual-target.0015.s01` | define | CREATE TABLE t (b DOUBLE, g DOUBLE GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-virtual-target.0015` | `cas.T-type-double.context-generated-virtual-target.0015.s02` | write | INSERT INTO t(b) VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-generated-virtual-target.0015` | `cas.T-type-double.context-generated-virtual-target.0015.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-index-plain.0018` | `cas.T-type-double.context-index-plain.0018.s01` | define | CREATE TABLE t (b DOUBLE, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-index-plain.0018` | `cas.T-type-double.context-index-plain.0018.s02` | write | INSERT INTO t(b) VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-index-plain.0018` | `cas.T-type-double.context-index-plain.0018.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-index-unique.0020` | `cas.T-type-double.context-index-unique.0020.s01` | define | CREATE TABLE t (b DOUBLE, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-partition-key.0026` | `cas.T-type-double.context-partition-key.0026.s01` | define | CREATE TABLE t (b DOUBLE) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-prepare-binding.0031` | `cas.T-type-double.context-prepare-binding.0031.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-prepare-binding.0031` | `cas.T-type-double.context-prepare-binding.0031.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-prepare-binding.0031` | `cas.T-type-double.context-prepare-binding.0031.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-primary-key.0023` | `cas.T-type-double.context-primary-key.0023.s01` | define | CREATE TABLE t (b DOUBLE NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-routine-parameter.0030` | `cas.T-type-double.context-routine-parameter.0030.s01` | define | CREATE PROCEDURE p(IN x DOUBLE) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-temporary-table.0029` | `cas.T-type-double.context-temporary-table.0029.s01` | define | CREATE TEMPORARY TABLE tt (b DOUBLE) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-temporary-table.0029` | `cas.T-type-double.context-temporary-table.0029.s02` | write | INSERT INTO tt VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-temporary-table.0029` | `cas.T-type-double.context-temporary-table.0029.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-trigger-new-old.0027` | `cas.T-type-double.context-trigger-new-old.0027.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-trigger-new-old.0027` | `cas.T-type-double.context-trigger-new-old.0027.s03` | write | INSERT INTO t(b) VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-trigger-new-old.0027` | `cas.T-type-double.context-trigger-new-old.0027.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.context-view-column.0028` | `cas.T-type-double.context-view-column.0028.s01` | define | CREATE TABLE t (b DOUBLE) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.context-view-column.0028` | `cas.T-type-double.context-view-column.0028.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.declaration.0001` | `cas.T-type-double.declaration.0001.s01` | define | CREATE TABLE t (b DOUBLE) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.declaration.0001` | `cas.T-type-double.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "double"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "a | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 22}, {"t": | match | 支持 |
| `cas.T-type-double.declaration.0002` | `cas.T-type-double.declaration.0002.s01` | define | CREATE TABLE t (b DOUBLE(24)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near ')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC'  | match | 支持 |
| `cas.T-type-double.declaration.0003` | `cas.T-type-double.declaration.0003.s01` | define | CREATE TABLE t (b DOUBLE(10,2)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "Specifying number of digits for floating point data types is deprecated and will  | match | 支持 |
| `cas.T-type-double.declaration.0003` | `cas.T-type-double.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "double"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "a | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double(10,2)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 10}, | match | 支持 |
| `cas.T-type-double.declaration.0004` | `cas.T-type-double.declaration.0004.s01` | define | CREATE TABLE t (b DOUBLE NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.declaration.0004` | `cas.T-type-double.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "double"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 22}, {"t":  | match | 支持 |

#### `clm.T-type-double.null-order`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.compare.0014` | `cas.T-type-double.compare.0014.s02` | write | INSERT INTO t VALUES (1, NULL), (2, 1.5), (3, -1.5), (4, 0) | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-double.compare.0014` | `cas.T-type-double.compare.0014.s03` | read | SELECT id FROM t ORDER BY b, id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}], [{"t": "int", "v": 4}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-double.unsigned-declaration`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-double.declaration.0005` | `cas.T-type-double.declaration.0005.s01` | define | CREATE TABLE t (b DOUBLE UNSIGNED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1681, "UNSIGNED for decimal and floating point data types is deprecated and support for  | match | 支持 |
| `cas.T-type-double.declaration.0005` | `cas.T-type-double.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "double"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "a | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double unsigned"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 2 | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-double.context-observed | DOUBLE 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引。 | type=DOUBLE；contexts=default-expression / index-prefix | `run.T-type-double.20261215T024333Z.9022` | 2 | 0 | 整例（未迁移） 2、反证 2 | — |
| clm.T-type-double.null-write-observed | 向 DOUBLE 写入 NULL 时语句成功且不报错；回读为 NULL 的步骤没有独立判据，按观察记录，不作为已验证结论。 | type=DOUBLE；declaration=裸类型 DOUBLE（可空）；sql_mode=strict；input=NULL | `run.T-type-double.20261215T024333Z.9022` | 1 | 2 | 观察 1、支持 1、声明用途≠实际用途 1 | `cas.T-type-double.value-boundary.0010.s02`, `cas.T-type-double.value-boundary.0010.s03` |
| clm.T-type-double.range-observed | DOUBLE 的上界与 0.1 的精度损失（1.7976931348623157e308、0.1）仍按观察记录；越界字面量 1e400 已在 fix-03 任务 23 中补上独立判据（超出 DOUBLE 可表示范围，解析期被拒，errno=1367）。 | type=DOUBLE | `run.T-type-double.20261215T024333Z.9022` | 8 | 0 | 整例（未迁移） 8、反证 3 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-double.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

#### `clm.T-type-double.null-write-observed`

| 实际用途 | 声明用途 | 归档桶 | 用例 | 步骤 | 阶段 | SQL | 实际返回 | 判定 | 独立判据 | 是否已执行 |
|---|---|---|---|---|---|---|---|---|---|---|
| 支持 | 支持 | evidence | `cas.T-type-double.value-boundary.0010` | `cas.T-type-double.value-boundary.0010.s02` | write | INSERT INTO t VALUES (NULL) | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |

- `clm.T-type-double.range-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-double.context-default-expression.0022 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-double.context-index-prefix.0019 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-double.value-boundary.0010 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-double.value-boundary.0011 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-double.value-boundary.0013 | observed | success | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-double
python3 -m lab.mysql8022.run --package T-type-double
python3 -m tools.compare_runs --package T-type-double
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-double.20261213T142709Z.f6d6 | 2026-12-13T14:27:10Z | 2026-12-13T14:27:11Z | 31 |
| run.T-type-double.20261213T142930Z.7709 | 2026-12-13T14:29:31Z | 2026-12-13T14:29:32Z | 31 |
| run.T-type-double.20261213T151002Z.f963 | 2026-12-13T15:10:03Z | 2026-12-13T15:10:04Z | 31 |
| run.T-type-double.20261213T154048Z.354e | 2026-12-13T15:40:49Z | 2026-12-13T15:40:50Z | 31 |
| run.T-type-double.20261213T154051Z.afb5 | 2026-12-13T15:40:52Z | 2026-12-13T15:40:53Z | 31 |
| run.T-type-double.20261214T043035Z.4cec | 2026-12-14T04:30:37Z | 2026-12-14T04:30:38Z | 31 |
| run.T-type-double.20261214T043039Z.7dd6 | 2026-12-14T04:30:40Z | 2026-12-14T04:30:41Z | 31 |
| run.T-type-double.20261214T152907Z.f1fd | 2026-12-14T15:29:09Z | 2026-12-14T15:29:09Z | 31 |
| run.T-type-double.20261214T152910Z.896d | 2026-12-14T15:29:12Z | 2026-12-14T15:29:13Z | 31 |
| run.T-type-double.20261215T024329Z.3445 | 2026-12-15T02:43:31Z | 2026-12-15T02:43:32Z | 31 |
| run.T-type-double.20261215T024333Z.9022 | 2026-12-15T02:43:34Z | 2026-12-15T02:43:35Z | 31 |
