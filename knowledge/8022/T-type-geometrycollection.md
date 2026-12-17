# T-type-geometrycollection · GEOMETRYCOLLECTION（spatial）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：GEOMETRYCOLLECTION
- **别名/同义词**：GEOMETRYCOLLECTION
- **存储**：{"value": "WKB 变长", "source": "manual"}
- **取值范围**：{"rule": "坐标范围取决于 SRID", "source": "manual"}
- **参数**：[{"name": "SRID", "meaning": "空间参考系", "valid": null, "default": 0}]
- **修饰符**：SRID、NOT NULL、DEFAULT
- **字符集适用**：False
- **回读表达式**：`ST_AsText(b)`
- **备注**：按 WKB 存储
- **备注**：可用 ST_GeomFromText / ST_AsText 读写
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/spatial-types.html（空间类型按 WKB 存储；可用 SRID 属性）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| GEOMETRYCOLLECTION | accept | {"data_type": "geomcollection", "column_type": "geomcollection"} | GEOMETRYCOLLECTION 的 DATA_TYPE 归一化为 geomcollection |
| GEOMETRYCOLLECTION SRID 4326 | accept | {"data_type": "geomcollection"} | 8.0 支持 SRID 列属性 |
| GEOMETRYCOLLECTION NOT NULL | accept | {"data_type": "geomcollection", "is_nullable": "NO"} |  |

### 对象上下文适用性（计划中的上下文与实测终态）

| 上下文 | 说明 | 预期 | 实测终态 | 实测结果 | 依据 |
|---|---|---|---|---|---|
| generated-virtual-target | 作为 VIRTUAL 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-stored-target | 作为 STORED 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-source | 作为生成列表达式的来源列 | accept | as_expected | success | 手册：生成列表达式可引用同表的其他列 |
| index-plain | 不带前缀长度的普通索引 | reject | as_expected | rejected | 手册：BLOB/TEXT 建索引必须指定前缀长度；JSON 只能通过生成列索引；空间索引要求列 NOT NULL |
| index-prefix | 带前缀长度的索引 | either | observed | rejected | 前缀长度只适用于字符串与二进制列；其他类型的行为按观察记录 |
| index-unique | 唯一索引 | reject | as_expected | rejected | 手册：唯一索引同样受前缀长度与类型限制；空间索引不能是唯一索引 |
| default-literal | DEFAULT 字面量 | reject | as_expected | rejected | 手册：BLOB、TEXT、GEOMETRY、JSON 列不能有字面量默认值；空间类型没有合法字面量 |
| default-expression | DEFAULT (表达式) | either | observed | success | 8.0.13 起支持表达式默认值；本类型是否接受按观察记录 |
| primary-key | 作为主键 | reject | as_expected | rejected | 手册：主键需要 NOT NULL 且可完整索引；BLOB/TEXT/JSON/空间类型不能作为主键 |
| auto-increment | AUTO_INCREMENT | reject | as_expected | rejected | MySQL 8.0 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，且自增列必须定义为键；浮点自 8.0.17 起弃用（浮点见另一分支） |
| foreign-key | 作为外键列 | reject | as_expected | rejected | 受限类型：父表先建成可用的索引形态，再单独验证**子表外键自身**的限制，避免把父表索引失败误当成子表外键的结论 |
| partition-key | 作为分区键 | either | observed | rejected | 手册：BLOB/TEXT/JSON/空间类型不能作为分区键；其余类型按观察记录 |
| trigger-new-old | 触发器中读取 NEW.b | accept | as_expected | success | 手册：触发器可通过 NEW/OLD 引用普通列 |
| view-column | 作为视图列 | accept | as_expected | success | 手册：视图列沿用基表列类型 |
| temporary-table | 作为临时表列 | accept | as_expected | success | 手册：临时表支持与普通表相同的列类型 |
| routine-parameter | 作为存储过程参数 | accept | as_expected | success | 手册：存储过程参数可使用任意数据类型 |
| prepare-binding | SQL 级 PREPARE/EXECUTE 绑定 | accept | as_expected | success | 手册：SQL 级预处理可用 USING 绑定用户变量 |

### 取值样本（计划中的输入与预期）

| 样本 | 字面量 | 模式 | 预期结果 | 预期回读 | 依据 |
|---|---|---|---|---|---|
| wkt | ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))') | strict | accept | — | WKT 往返的输出形式按观察记录 |
| null | NULL | strict | accept | — |  |
| invalid-wkt | ST_GeomFromText('NOT A GEOMETRY') | strict | either | — | 非法 WKT 的行为按观察记录 |
| wrong-geometry-type | ST_GeomFromText('LINESTRING(0 0,1 1)') | strict | either | — | 类型不匹配时的行为按观察记录 |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-geometrycollection.context | GEOMETRYCOLLECTION 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | GEOMETRYCOLLECTION 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-geometrycollection.declaration | GEOMETRYCOLLECTION 声明形式 | none | 3 | `bare`, `not-null`, `srid` | GEOMETRYCOLLECTION 列的声明写法 |
| fac.T-type-geometrycollection.special | GEOMETRYCOLLECTION 特有行为 | none | 2 | `geomtype-function-missing`, `srid-and-geomtype` | GEOMETRYCOLLECTION 的类型特有行为 |
| fac.T-type-geometrycollection.value | GEOMETRYCOLLECTION 写入值 | none | 4 | `invalid-wkt`*, `null`*, `wkt`, `wrong-geometry-type`* | 写入 GEOMETRYCOLLECTION 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-geometrycollection.context-auto-increment | 声明 b GEOMETRYCOLLECTION NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=GEOMETRYCOLLECTION；context=AUTO_INCREMENT；declaration=GEOMETRYCOLLECTION NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 1 | 支持 1 | `cas.T-type-geometrycollection.context-auto-increment.0019.s01` |
| clm.T-type-geometrycollection.context-foreign-key-rejected | GEOMETRYCOLLECTION 本组 DDL 中父表创建成功，子表 CREATE TABLE t (b GEOMETRYCOLLECTION, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) 被拒绝，错误类别 spatial_not_null。该结果限本组声明，未单独确定原因或覆盖其他索引和可空性组合。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键声明；error_class=spatial_not_null；parent_sql=CREATE TABLE p (b GEOMETRYCOLLECTION NOT NULL, SPATIAL KEY k(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC；child_nullable=True | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 2 | 支持 2 | `cas.T-type-geometrycollection.context-foreign-key.0020.s01`, `cas.T-type-geometrycollection.context-foreign-key.0020.s02` |
| clm.T-type-geometrycollection.context-generated-columns | GEOMETRYCOLLECTION 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 3 | 9 | 支持 9 | `cas.T-type-geometrycollection.context-generated-source.0012.s01`, `cas.T-type-geometrycollection.context-generated-source.0012.s02`, `cas.T-type-geometrycollection.context-generated-source.0012.s03` |
| clm.T-type-geometrycollection.context-index-plain-rejected | GEOMETRYCOLLECTION 列不能直接作为不带前缀长度的普通索引列：CREATE TABLE t (b GEOMETRYCOLLECTION, KEY i(b)) 被拒绝，错误类别 spatial_not_null。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引；error_class=spatial_not_null | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 1 | 支持 1 | `cas.T-type-geometrycollection.context-index-plain.0013.s01` |
| clm.T-type-geometrycollection.context-index-unique-rejected | GEOMETRYCOLLECTION 列不能直接作为唯一索引列：CREATE TABLE t (b GEOMETRYCOLLECTION, UNIQUE KEY u(b)) 被拒绝，错误类别 spatial_unique。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引；error_class=spatial_unique | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 1 | 支持 1 | `cas.T-type-geometrycollection.context-index-unique.0015.s01` |
| clm.T-type-geometrycollection.context-prepare-binding | GEOMETRYCOLLECTION 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 3 | 支持 3 | `cas.T-type-geometrycollection.context-prepare-binding.0026.s02`, `cas.T-type-geometrycollection.context-prepare-binding.0026.s04`, `cas.T-type-geometrycollection.context-prepare-binding.0026.s05` |
| clm.T-type-geometrycollection.context-primary-key-rejected | GEOMETRYCOLLECTION 列不能作为主键：CREATE TABLE t (b GEOMETRYCOLLECTION NOT NULL PRIMARY KEY) 被拒绝，错误类别 spatial_unique。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键；error_class=spatial_unique | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 1 | 支持 1 | `cas.T-type-geometrycollection.context-primary-key.0018.s01` |
| clm.T-type-geometrycollection.context-restrictions | GEOMETRYCOLLECTION 列不能有 DEFAULT 字面量：CREATE TABLE t (b GEOMETRYCOLLECTION DEFAULT …) 被拒绝，错误类别 syntax。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量；error_class=syntax | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 1 | 支持 1 | `cas.T-type-geometrycollection.context-default-literal.0016.s01` |
| clm.T-type-geometrycollection.context-routine-parameter | GEOMETRYCOLLECTION 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 1 | 支持 1 | `cas.T-type-geometrycollection.context-routine-parameter.0025.s01` |
| clm.T-type-geometrycollection.context-temporary-table | GEOMETRYCOLLECTION 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 3 | 支持 3 | `cas.T-type-geometrycollection.context-temporary-table.0024.s01`, `cas.T-type-geometrycollection.context-temporary-table.0024.s02`, `cas.T-type-geometrycollection.context-temporary-table.0024.s03` |
| clm.T-type-geometrycollection.context-trigger-new | GEOMETRYCOLLECTION 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 3 | 支持 3 | `cas.T-type-geometrycollection.context-trigger-new-old.0022.s02`, `cas.T-type-geometrycollection.context-trigger-new-old.0022.s03`, `cas.T-type-geometrycollection.context-trigger-new-old.0022.s04` |
| clm.T-type-geometrycollection.context-view-column | GEOMETRYCOLLECTION 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=GEOMETRYCOLLECTION；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 2 | 支持 2 | `cas.T-type-geometrycollection.context-view-column.0023.s01`, `cas.T-type-geometrycollection.context-view-column.0023.s02` |
| clm.T-type-geometrycollection.declaration-forms | GEOMETRYCOLLECTION、GEOMETRYCOLLECTION SRID 4326 与 GEOMETRYCOLLECTION NOT NULL 的建表声明均被接受：bare 形式 DATA_TYPE 与 COLUMN_TYPE 均为 geomcollection，SRID 形式 DATA_TYPE 为 geomcollection，NOT NULL 形式 DATA_TYPE 为 geomcollection 且 IS_NULLABLE 为 NO。 | type=GEOMETRYCOLLECTION | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 3 | 6 | 支持 6 | `cas.T-type-geometrycollection.declaration.0001.s01`, `cas.T-type-geometrycollection.declaration.0001.s02`, `cas.T-type-geometrycollection.declaration.0002.s01` |
| clm.T-type-geometrycollection.geomtype-function-missing | 在 GEOMETRYCOLLECTION 列上调用 ST_GeomType(b) 在 8.0.22 上报 1305（函数不存在）。 | type=GEOMETRYCOLLECTION；function=ST_GeomType | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 2 | 支持 2 | `cas.T-type-geometrycollection.special-geomtype-function-missing.0009.s02`, `cas.T-type-geometrycollection.special-geomtype-function-missing.0009.s03` |
| clm.T-type-geometrycollection.srid-default | GEOMETRYCOLLECTION 列写入 ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))') 后，ST_SRID(b) 为 0；同一查询中的 ST_GeometryType(b) 可被调用并返回一行（其返回值未设判据）。 | type=GEOMETRYCOLLECTION | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 2 | 支持 2 | `cas.T-type-geometrycollection.special-srid-and-geomtype.0008.s02`, `cas.T-type-geometrycollection.special-srid-and-geomtype.0008.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-geometrycollection.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-auto-increment.0019` | `cas.T-type-geometrycollection.context-auto-increment.0019.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-geometrycollection.context-foreign-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-foreign-key.0020` | `cas.T-type-geometrycollection.context-foreign-key.0020.s01` | define | CREATE TABLE p (b GEOMETRYCOLLECTION NOT NULL, SPATIAL KEY k(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3674, "The spatial index on column 'b' will not be used by the query optimizer since the | match | 支持 |
| `cas.T-type-geometrycollection.context-foreign-key.0020` | `cas.T-type-geometrycollection.context-foreign-key.0020.s02` | define | CREATE TABLE t (b GEOMETRYCOLLECTION, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "spatial_not_null"} | {"errno": 1252, "message": "All parts of a SPATIAL index must be NOT NULL", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3674, "The spatial index on column 'b'  | match | 支持 |

#### `clm.T-type-geometrycollection.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-generated-source.0012` | `cas.T-type-geometrycollection.context-generated-source.0012.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-source.0012` | `cas.T-type-geometrycollection.context-generated-source.0012.s02` | write | INSERT INTO t(b) VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-source.0012` | `cas.T-type-geometrycollection.context-generated-source.0012.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-stored-target.0011` | `cas.T-type-geometrycollection.context-generated-stored-target.0011.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION, g GEOMETRYCOLLECTION GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNA | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-stored-target.0011` | `cas.T-type-geometrycollection.context-generated-stored-target.0011.s02` | write | INSERT INTO t(b) VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-stored-target.0011` | `cas.T-type-geometrycollection.context-generated-stored-target.0011.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-virtual-target.0010` | `cas.T-type-geometrycollection.context-generated-virtual-target.0010.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION, g GEOMETRYCOLLECTION GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYN | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-virtual-target.0010` | `cas.T-type-geometrycollection.context-generated-virtual-target.0010.s02` | write | INSERT INTO t(b) VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-generated-virtual-target.0010` | `cas.T-type-geometrycollection.context-generated-virtual-target.0010.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-geometrycollection.context-index-plain-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-index-plain.0013` | `cas.T-type-geometrycollection.context-index-plain.0013.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "spatial_not_null"} | {"errno": 1252, "message": "All parts of a SPATIAL index must be NOT NULL", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3674, "The spatial index on column 'b'  | match | 支持 |

#### `clm.T-type-geometrycollection.context-index-unique-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-index-unique.0015` | `cas.T-type-geometrycollection.context-index-unique.0015.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "spatial_unique"} | {"errno": 3728, "message": "Spatial indexes can't be primary or unique indexes.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 3728, "Spatial indexes can't be pri | match | 支持 |

#### `clm.T-type-geometrycollection.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-prepare-binding.0026` | `cas.T-type-geometrycollection.context-prepare-binding.0026.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-prepare-binding.0026` | `cas.T-type-geometrycollection.context-prepare-binding.0026.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-prepare-binding.0026` | `cas.T-type-geometrycollection.context-prepare-binding.0026.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-geometrycollection.context-primary-key-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-primary-key.0018` | `cas.T-type-geometrycollection.context-primary-key.0018.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "spatial_unique"} | {"errno": 3728, "message": "Spatial indexes can't be primary or unique indexes.", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 3728, "Spatial indexes can't be pri | match | 支持 |

#### `clm.T-type-geometrycollection.context-restrictions`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-default-literal.0016` | `cas.T-type-geometrycollection.context-default-literal.0016.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION DEFAULT ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) ENGINE=InnoDB ROW_FORMAT | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near 'ST_GeomFromText('GEOMETRYCOLLECTION(P | match | 支持 |

#### `clm.T-type-geometrycollection.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-routine-parameter.0025` | `cas.T-type-geometrycollection.context-routine-parameter.0025.s01` | define | CREATE PROCEDURE p(IN x GEOMETRYCOLLECTION) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-geometrycollection.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-temporary-table.0024` | `cas.T-type-geometrycollection.context-temporary-table.0024.s01` | define | CREATE TEMPORARY TABLE tt (b GEOMETRYCOLLECTION) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-temporary-table.0024` | `cas.T-type-geometrycollection.context-temporary-table.0024.s02` | write | INSERT INTO tt VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-temporary-table.0024` | `cas.T-type-geometrycollection.context-temporary-table.0024.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-geometrycollection.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-trigger-new-old.0022` | `cas.T-type-geometrycollection.context-trigger-new-old.0022.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-trigger-new-old.0022` | `cas.T-type-geometrycollection.context-trigger-new-old.0022.s03` | write | INSERT INTO t(b) VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-trigger-new-old.0022` | `cas.T-type-geometrycollection.context-trigger-new-old.0022.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-geometrycollection.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.context-view-column.0023` | `cas.T-type-geometrycollection.context-view-column.0023.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.context-view-column.0023` | `cas.T-type-geometrycollection.context-view-column.0023.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-geometrycollection.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.declaration.0001` | `cas.T-type-geometrycollection.declaration.0001.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.declaration.0001` | `cas.T-type-geometrycollection.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "geomcollection"}, {"t": "str", "v": "geomcollection"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "geomcollection"}, {"t": "str", "v": "geomcollection"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null" | match | 支持 |
| `cas.T-type-geometrycollection.declaration.0002` | `cas.T-type-geometrycollection.declaration.0002.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION SRID 4326) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.declaration.0002` | `cas.T-type-geometrycollection.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "geomcollection"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"},  | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "geomcollection"}, {"t": "str", "v": "geomcollection"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "null" | match | 支持 |
| `cas.T-type-geometrycollection.declaration.0003` | `cas.T-type-geometrycollection.declaration.0003.s01` | define | CREATE TABLE t (b GEOMETRYCOLLECTION NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.declaration.0003` | `cas.T-type-geometrycollection.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "geomcollection"}, {"t": "any"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "geomcollection"}, {"t": "str", "v": "geomcollection"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "null"} | match | 支持 |

#### `clm.T-type-geometrycollection.geomtype-function-missing`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.special-geomtype-function-missing.0009` | `cas.T-type-geometrycollection.special-geomtype-function-missing.0009.s02` | write | INSERT INTO t VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.special-geomtype-function-missing.0009` | `cas.T-type-geometrycollection.special-geomtype-function-missing.0009.s03` | read | SELECT ST_GeomType(b) FROM t | {"errno": 1305} | {"errno": 1305, "message": "FUNCTION kb_run.ST_GeomType does not exist", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1305, "FUNCTION kb_run.ST_GeomType does not  | match | 支持 |

#### `clm.T-type-geometrycollection.srid-default`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-geometrycollection.special-srid-and-geomtype.0008` | `cas.T-type-geometrycollection.special-srid-and-geomtype.0008.s02` | write | INSERT INTO t VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-geometrycollection.special-srid-and-geomtype.0008` | `cas.T-type-geometrycollection.special-srid-and-geomtype.0008.s03` | read | SELECT ST_SRID(b), ST_GeometryType(b) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "any"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "str", "v": "GEOMCOLLECTION"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-geometrycollection.context-observed | GEOMETRYCOLLECTION 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值、前缀索引、KEY 分区键。 | type=GEOMETRYCOLLECTION；contexts=default-expression / index-prefix / partition-key | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 3 | 0 | 整例（未迁移） 3、反证 3 | — |
| clm.T-type-geometrycollection.wkt-roundtrip-observed | GEOMETRYCOLLECTION 的 WKT 往返输出形式已实测记录，本库未给出独立判据。 | type=GEOMETRYCOLLECTION | `run.T-type-geometrycollection.20261215T024414Z.0d1c` | 1 | 2 | 观察 1、支持 1、声明用途≠实际用途 1 | `cas.T-type-geometrycollection.value-boundary.0004.s02`, `cas.T-type-geometrycollection.value-boundary.0004.s03` |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-geometrycollection.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

#### `clm.T-type-geometrycollection.wkt-roundtrip-observed`

| 实际用途 | 声明用途 | 归档桶 | 用例 | 步骤 | 阶段 | SQL | 实际返回 | 判定 | 独立判据 | 是否已执行 |
|---|---|---|---|---|---|---|---|---|---|---|
| 支持 | 支持 | evidence | `cas.T-type-geometrycollection.value-boundary.0004` | `cas.T-type-geometrycollection.value-boundary.0004.s02` | write | INSERT INTO t VALUES (ST_GeomFromText('GEOMETRYCOLLECTION(POINT(1 1))')) | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-geometrycollection.context-default-expression.0017 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-geometrycollection.context-index-prefix.0014 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-geometrycollection.context-partition-key.0021 | observed | rejected | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-geometrycollection.value-boundary.0004 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-geometrycollection.value-boundary.0005 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |
| cas.T-type-geometrycollection.value-boundary.0006 | observed | rejected | 没有独立判据或未声明允许结果集合，仅记录实际表现 |
| cas.T-type-geometrycollection.value-boundary.0007 | observed | rejected | 没有独立判据或未声明允许结果集合，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-geometrycollection
python3 -m lab.mysql8022.run --package T-type-geometrycollection
python3 -m tools.compare_runs --package T-type-geometrycollection
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-geometrycollection.20261213T142723Z.2804 | 2026-12-13T14:27:24Z | 2026-12-13T14:27:25Z | 26 |
| run.T-type-geometrycollection.20261213T142944Z.3234 | 2026-12-13T14:29:45Z | 2026-12-13T14:29:46Z | 26 |
| run.T-type-geometrycollection.20261213T151015Z.2c3f | 2026-12-13T15:10:17Z | 2026-12-13T15:10:18Z | 26 |
| run.T-type-geometrycollection.20261213T151247Z.d245 | 2026-12-13T15:12:48Z | 2026-12-13T15:12:49Z | 26 |
| run.T-type-geometrycollection.20261213T154128Z.e40d | 2026-12-13T15:41:30Z | 2026-12-13T15:41:31Z | 26 |
| run.T-type-geometrycollection.20261213T154132Z.ae34 | 2026-12-13T15:41:33Z | 2026-12-13T15:41:34Z | 26 |
| run.T-type-geometrycollection.20261214T043116Z.401f | 2026-12-14T04:47:28Z | 2026-12-14T04:47:28Z | 26 |
| run.T-type-geometrycollection.20261214T044729Z.4812 | 2026-12-14T04:47:31Z | 2026-12-14T04:52:37Z | 26 |
| run.T-type-geometrycollection.20261214T152948Z.37d3 | 2026-12-14T15:29:49Z | 2026-12-14T15:29:50Z | 26 |
| run.T-type-geometrycollection.20261214T152951Z.ff8b | 2026-12-14T15:29:53Z | 2026-12-14T15:29:53Z | 26 |
| run.T-type-geometrycollection.20261215T024410Z.12d3 | 2026-12-15T02:44:12Z | 2026-12-15T02:44:13Z | 26 |
| run.T-type-geometrycollection.20261215T024414Z.0d1c | 2026-12-15T02:44:15Z | 2026-12-15T02:44:16Z | 26 |
