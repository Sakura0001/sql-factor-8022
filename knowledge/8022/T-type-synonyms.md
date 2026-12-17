# T-type-synonyms · 类型同义词（synonym）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：类型同义词
- **别名/同义词**：INTEGER、BOOL、BOOLEAN、SERIAL、REAL、DOUBLE PRECISION、DEC、FIXED、NUMERIC、CHARACTER、CHAR VARYING、CHARACTER VARYING、NCHAR、NVARCHAR、NATIONAL CHAR、NATIONAL VARCHAR
- **存储**：{"value": "取决于归一化后的类型", "source": "manual"}
- **取值范围**：{"rule": "取决于归一化后的类型", "source": "manual"}
- **参数**：[]
- **修饰符**：NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`b`
- **备注**：本包只验证声明归一化与两个代表性行为
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/data-types.html（类型同义词与别名；SERIAL = BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| INTEGER | accept | {"data_type": "int", "column_type": "int"} | INTEGER 是 INT 的同义词 |
| BOOL | accept | {"data_type": "tinyint", "column_type": "tinyint(1)"} | BOOL 是 TINYINT(1) 的同义词 |
| BOOLEAN | accept | {"data_type": "tinyint", "column_type": "tinyint(1)"} |  |
| SERIAL | accept | {"data_type": "bigint", "column_type": "bigint unsigned", "is_nullable": "NO", "extra": "auto_increment"} | SERIAL = BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE |
| REAL | accept | {"data_type": "double", "column_type": "double"} | REAL 默认等于 DOUBLE（REAL_AS_FLOAT 模式下等于 FLOAT） |
| DOUBLE PRECISION | accept | {"data_type": "double", "column_type": "double"} |  |
| DEC | accept | {"data_type": "decimal", "column_type": "decimal(10,0)"} |  |
| FIXED | accept | {"data_type": "decimal", "column_type": "decimal(10,0)"} |  |
| NUMERIC | accept | {"data_type": "decimal", "column_type": "decimal(10,0)"} |  |
| CHARACTER | accept | {"data_type": "char", "column_type": "char(1)"} | CHARACTER 是 CHAR 的同义词，省略长度等于 1 |
| CHAR VARYING(10) | accept | {"data_type": "varchar", "column_type": "varchar(10)"} |  |
| CHARACTER VARYING(10) | accept | {"data_type": "varchar", "column_type": "varchar(10)"} |  |
| NCHAR(10) | accept | {"data_type": "char", "column_type": "char(10)", "charset": "utf8"} | NCHAR 隐含 utf8mb3；8.0.22 中 utf8mb3 是 utf8 的输入别名 |
| NVARCHAR(10) | accept | {"data_type": "varchar", "column_type": "varchar(10)", "charset": "utf8"} |  |
| NATIONAL CHAR(10) | accept | {"data_type": "char", "column_type": "char(10)", "charset": "utf8"} |  |
| NATIONAL VARCHAR(10) | accept | {"data_type": "varchar", "column_type": "varchar(10)", "charset": "utf8"} |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-synonyms.declaration | 类型同义词 声明形式 | none | 16 | `bool`, `boolean`, `char-varying`, `character`, `character-varying`, `dec`, `double-precision`, `fixed`, `integer`, `national-char`, `national-varchar`, `nchar` … 共 16 个 | 类型同义词 列的声明写法 |
| fac.T-type-synonyms.special | 类型同义词 特有行为 | none | 2 | `bool-values`, `serial-auto-increment` | 类型同义词 的类型特有行为 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-synonyms.alias-normalization | 8.0.22 的类型同义词声明均被接受，并在 information_schema.COLUMNS 中归一化为：INTEGER→DATA_TYPE int、COLUMN_TYPE int；BOOL 与 BOOLEAN→tinyint / tinyint(1)；SERIAL→bigint / bigint unsigned，IS_NULLABLE 为 NO、EXTRA 为 auto_increment；REAL 与 DOUBLE PRECISION→double / double；DEC、FIXED 与 NUMERIC→decimal / decimal(10,0)；CHARACTER→char / char(1)；CHAR VARYING(10) 与 CHARACTER VARYING(10)→varchar / varchar(10)；NCHAR(10) 与 NATIONAL CHAR(10)→char / char(10) 且 CHARACTER_SET_NAME 为 utf8；NVARCHAR(10) 与 NATIONAL VARCHAR(10)→varchar / varchar(10) 且 CHARACTER_SET_NAME 为 utf8。 | declarations=类型同义词 | `run.T-type-synonyms.20261215T024658Z.f15b` | 16 | 32 | 支持 32 | `cas.T-type-synonyms.declaration.0001.s01`, `cas.T-type-synonyms.declaration.0001.s02`, `cas.T-type-synonyms.declaration.0002.s01` |
| clm.T-type-synonyms.bool-range | BOOL（TINYINT(1)）不限制取值：写入 0、1、2、-1 后，SELECT b FROM t ORDER BY b 按 -1、0、1、2 的顺序原样回读。 | type=BOOL | `run.T-type-synonyms.20261215T024658Z.f15b` | 1 | 2 | 支持 2 | `cas.T-type-synonyms.special-bool-values.0018.s02`, `cas.T-type-synonyms.special-bool-values.0018.s03` |
| clm.T-type-synonyms.serial-behaviour | SERIAL 列插入 NULL 两次后自增为 1、2；该列带有唯一索引（INDEX_NAME 为 b、NON_UNIQUE 为 0）。 | type=SERIAL | `run.T-type-synonyms.20261215T024658Z.f15b` | 1 | 3 | 支持 3 | `cas.T-type-synonyms.special-serial-auto-increment.0017.s02`, `cas.T-type-synonyms.special-serial-auto-increment.0017.s03`, `cas.T-type-synonyms.special-serial-auto-increment.0017.s04` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-synonyms.alias-normalization`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-synonyms.declaration.0001` | `cas.T-type-synonyms.declaration.0001.s01` | define | CREATE TABLE t (b INTEGER) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0001` | `cas.T-type-synonyms.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "int"}, {"t": "str", "v": "int"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "int"}, {"t": "str", "v": "int"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 10}, {"t": "int" | match | 支持 |
| `cas.T-type-synonyms.declaration.0002` | `cas.T-type-synonyms.declaration.0002.s01` | define | CREATE TABLE t (b BOOL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0002` | `cas.T-type-synonyms.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint(1)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint(1)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 3}, { | match | 支持 |
| `cas.T-type-synonyms.declaration.0003` | `cas.T-type-synonyms.declaration.0003.s01` | define | CREATE TABLE t (b BOOLEAN) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0003` | `cas.T-type-synonyms.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint(1)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyint"}, {"t": "str", "v": "tinyint(1)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 3}, { | match | 支持 |
| `cas.T-type-synonyms.declaration.0004` | `cas.T-type-synonyms.declaration.0004.s01` | define | CREATE TABLE t (b SERIAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0004` | `cas.T-type-synonyms.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint unsigned"}, {"t": "str", "v": "NO"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "bigint"}, {"t": "str", "v": "bigint unsigned"}, {"t": "str", "v": "NO"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 20 | match | 支持 |
| `cas.T-type-synonyms.declaration.0005` | `cas.T-type-synonyms.declaration.0005.s01` | define | CREATE TABLE t (b REAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0005` | `cas.T-type-synonyms.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 22}, {"t": | match | 支持 |
| `cas.T-type-synonyms.declaration.0006` | `cas.T-type-synonyms.declaration.0006.s01` | define | CREATE TABLE t (b DOUBLE PRECISION) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0006` | `cas.T-type-synonyms.declaration.0006.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "double"}, {"t": "str", "v": "double"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 22}, {"t": | match | 支持 |
| `cas.T-type-synonyms.declaration.0007` | `cas.T-type-synonyms.declaration.0007.s01` | define | CREATE TABLE t (b DEC) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0007` | `cas.T-type-synonyms.declaration.0007.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 10 | match | 支持 |
| `cas.T-type-synonyms.declaration.0008` | `cas.T-type-synonyms.declaration.0008.s01` | define | CREATE TABLE t (b FIXED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0008` | `cas.T-type-synonyms.declaration.0008.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 10 | match | 支持 |
| `cas.T-type-synonyms.declaration.0009` | `cas.T-type-synonyms.declaration.0009.s01` | define | CREATE TABLE t (b NUMERIC) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0009` | `cas.T-type-synonyms.declaration.0009.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "decimal"}, {"t": "str", "v": "decimal(10,0)"}, {"t": "str", "v": "YES"}, {"t": "null"}, {"t": "null"}, {"t": "int", "v": 10 | match | 支持 |
| `cas.T-type-synonyms.declaration.0010` | `cas.T-type-synonyms.declaration.0010.s01` | define | CREATE TABLE t (b CHARACTER) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0010` | `cas.T-type-synonyms.declaration.0010.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(1)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "a | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(1)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}, {"t": "null"},  | match | 支持 |
| `cas.T-type-synonyms.declaration.0011` | `cas.T-type-synonyms.declaration.0011.s01` | define | CREATE TABLE t (b CHAR VARYING(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0011` | `cas.T-type-synonyms.declaration.0011.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 40}, {"t":  | match | 支持 |
| `cas.T-type-synonyms.declaration.0012` | `cas.T-type-synonyms.declaration.0012.s01` | define | CREATE TABLE t (b CHARACTER VARYING(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.declaration.0012` | `cas.T-type-synonyms.declaration.0012.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 40}, {"t":  | match | 支持 |
| `cas.T-type-synonyms.declaration.0013` | `cas.T-type-synonyms.declaration.0013.s01` | define | CREATE TABLE t (b NCHAR(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3720, "NATIONAL/NCHAR/NVARCHAR implies the character set UTF8MB3, which will be replaced | match | 支持 |
| `cas.T-type-synonyms.declaration.0013` | `cas.T-type-synonyms.declaration.0013.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 30}, {"t": "null" | match | 支持 |
| `cas.T-type-synonyms.declaration.0014` | `cas.T-type-synonyms.declaration.0014.s01` | define | CREATE TABLE t (b NVARCHAR(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3720, "NATIONAL/NCHAR/NVARCHAR implies the character set UTF8MB3, which will be replaced | match | 支持 |
| `cas.T-type-synonyms.declaration.0014` | `cas.T-type-synonyms.declaration.0014.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 30}, {"t":  | match | 支持 |
| `cas.T-type-synonyms.declaration.0015` | `cas.T-type-synonyms.declaration.0015.s01` | define | CREATE TABLE t (b NATIONAL CHAR(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3720, "NATIONAL/NCHAR/NVARCHAR implies the character set UTF8MB3, which will be replaced | match | 支持 |
| `cas.T-type-synonyms.declaration.0015` | `cas.T-type-synonyms.declaration.0015.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "char"}, {"t": "str", "v": "char(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 30}, {"t": "null" | match | 支持 |
| `cas.T-type-synonyms.declaration.0016` | `cas.T-type-synonyms.declaration.0016.s01` | define | CREATE TABLE t (b NATIONAL VARCHAR(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3720, "NATIONAL/NCHAR/NVARCHAR implies the character set UTF8MB3, which will be replaced | match | 支持 |
| `cas.T-type-synonyms.declaration.0016` | `cas.T-type-synonyms.declaration.0016.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 30}, {"t":  | match | 支持 |

#### `clm.T-type-synonyms.bool-range`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-synonyms.special-bool-values.0018` | `cas.T-type-synonyms.special-bool-values.0018.s02` | write | INSERT INTO t VALUES (0), (1), (2), (-1) | {} | {"errno": 0, "message": null, "affected": 4, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.special-bool-values.0018` | `cas.T-type-synonyms.special-bool-values.0018.s03` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "int", "v": -1}], [{"t": "int", "v": 0}], [{"t": "int", "v": 1}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": -1}], [{"t": "int", "v": 0}], [{"t": "int", "v": 1}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-synonyms.serial-behaviour`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-synonyms.special-serial-auto-increment.0017` | `cas.T-type-synonyms.special-serial-auto-increment.0017.s02` | write | INSERT INTO t VALUES (NULL), (NULL) | {} | {"errno": 0, "message": null, "affected": 2, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.special-serial-auto-increment.0017` | `cas.T-type-synonyms.special-serial-auto-increment.0017.s03` | read | SELECT b FROM t ORDER BY b | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-synonyms.special-serial-auto-increment.0017` | `cas.T-type-synonyms.special-serial-auto-increment.0017.s04` | observe | SELECT INDEX_NAME, NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' | {"rows": [[{"t": "str", "v": "b"}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "b"}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

- 无

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-synonyms
python3 -m lab.mysql8022.run --package T-type-synonyms
python3 -m tools.compare_runs --package T-type-synonyms
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-synonyms.20261213T142817Z.d5b1 | 2026-12-13T14:28:19Z | 2026-12-13T14:28:20Z | 18 |
| run.T-type-synonyms.20261213T143038Z.6702 | 2026-12-13T14:30:40Z | 2026-12-13T14:30:41Z | 18 |
| run.T-type-synonyms.20261213T151110Z.1c91 | 2026-12-13T15:11:11Z | 2026-12-13T15:11:12Z | 18 |
| run.T-type-synonyms.20261213T154411Z.f69c | 2026-12-13T15:44:13Z | 2026-12-13T15:44:14Z | 18 |
| run.T-type-synonyms.20261213T154415Z.9f72 | 2026-12-13T15:44:16Z | 2026-12-13T15:44:17Z | 18 |
| run.T-type-synonyms.20261214T053653Z.30a5 | 2026-12-14T05:36:55Z | 2026-12-14T05:36:56Z | 18 |
| run.T-type-synonyms.20261214T053657Z.b50b | 2026-12-14T05:36:58Z | 2026-12-14T05:36:59Z | 18 |
| run.T-type-synonyms.20261214T153231Z.8c4d | 2026-12-14T15:32:33Z | 2026-12-14T15:32:34Z | 18 |
| run.T-type-synonyms.20261214T153235Z.4aa7 | 2026-12-14T15:32:36Z | 2026-12-14T15:32:37Z | 18 |
| run.T-type-synonyms.20261215T024655Z.2a19 | 2026-12-15T02:46:56Z | 2026-12-15T02:46:57Z | 18 |
| run.T-type-synonyms.20261215T024658Z.f15b | 2026-12-15T02:47:00Z | 2026-12-15T02:47:01Z | 18 |
