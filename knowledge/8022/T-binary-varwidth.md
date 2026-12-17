# T-binary-varwidth · VARBINARY 行宽上界与可空性

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：固定单列无显式主键的 DYNAMIC 表，仅改变 M 与 NULL 属性
- **对照**：先测缺省、0、1、255、256、32766，再逐一试 65531 至 65536；成功项同宽写入
- **观察**：记录 SQL 模式、声明诊断、真实类型与回读长度，分别定位可空和非空的相邻成败点
- **排除**：若边界不在此区间则记录未知，不推及多列表

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-binary-varwidth.declared-width | VARBINARY 声明宽度 | byte | 12 | `omitted`*, `w0`*, `w1`, `w255`, `w256`, `w32766`, `w65531`*, `w65532`*, `w65533`*, `w65534`*, `w65535`*, `w65536`* | 单列 InnoDB DYNAMIC 表的 VARBINARY(M) 声明 |
| fac.T-binary-varwidth.diagnostics-capture | 诊断观测形态 | none | 4 | `error-1146`, `note-1051`, `warning-1048`, `zero-after-plain` | 单条非诊断语句执行后，本会话诊断区（错误/警告/提示）的形态 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `not-null`, `nullable` | 列声明是否带 NOT NULL |
| fac.shared.observer-function | 观察函数 | none | 5 | `octet-length` | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-binary-varwidth.small-widths | VARBINARY(M) 在 M ∈ {0,1,255,256,32766} 时，可空与非空声明均可建表并写满，OCTET_LENGTH 等于 M 且与同宽输入等值，COLUMN_TYPE 为 varbinary(M)。 | table=InnoDB DYNAMIC 单列无显式主键；widths=0、1、255、256、32766；nullability=NULL / NOT NULL；sql_mode=实例默认 | `run.T-binary-varwidth.20261215T050841Z.501b` | 10 | 40 | 支持 40 | `cas.T-binary-varwidth.varwidth-not-null.0014.s01`, `cas.T-binary-varwidth.varwidth-not-null.0014.s02`, `cas.T-binary-varwidth.varwidth-not-null.0014.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-binary-varwidth.small-widths`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-binary-varwidth.varwidth-not-null.0014` | `cas.T-binary-varwidth.varwidth-not-null.0014.s01` | define | CREATE TABLE t (b VARBINARY(0) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0014` | `cas.T-binary-varwidth.varwidth-not-null.0014.s02` | write | INSERT INTO t VALUES (REPEAT('A', 0)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0014` | `cas.T-binary-varwidth.varwidth-not-null.0014.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0014` | `cas.T-binary-varwidth.varwidth-not-null.0014.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(0)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(0)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostic | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0015` | `cas.T-binary-varwidth.varwidth-not-null.0015.s01` | define | CREATE TABLE t (b VARBINARY(1) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0015` | `cas.T-binary-varwidth.varwidth-not-null.0015.s02` | write | INSERT INTO t VALUES (REPEAT('A', 1)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0015` | `cas.T-binary-varwidth.varwidth-not-null.0015.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0015` | `cas.T-binary-varwidth.varwidth-not-null.0015.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(1)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(1)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostic | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0016` | `cas.T-binary-varwidth.varwidth-not-null.0016.s01` | define | CREATE TABLE t (b VARBINARY(255) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0016` | `cas.T-binary-varwidth.varwidth-not-null.0016.s02` | write | INSERT INTO t VALUES (REPEAT('A', 255)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0016` | `cas.T-binary-varwidth.varwidth-not-null.0016.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 255}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 255}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0016` | `cas.T-binary-varwidth.varwidth-not-null.0016.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(255)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(255)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}]], "rows_truncated": false, "diag | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0017` | `cas.T-binary-varwidth.varwidth-not-null.0017.s01` | define | CREATE TABLE t (b VARBINARY(256) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0017` | `cas.T-binary-varwidth.varwidth-not-null.0017.s02` | write | INSERT INTO t VALUES (REPEAT('A', 256)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0017` | `cas.T-binary-varwidth.varwidth-not-null.0017.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 256}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 256}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0017` | `cas.T-binary-varwidth.varwidth-not-null.0017.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(256)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 256}, {"t": "int", "v": 256}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(256)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 256}, {"t": "int", "v": 256}]], "rows_truncated": false, "diag | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0018` | `cas.T-binary-varwidth.varwidth-not-null.0018.s01` | define | CREATE TABLE t (b VARBINARY(32766) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0018` | `cas.T-binary-varwidth.varwidth-not-null.0018.s02` | write | INSERT INTO t VALUES (REPEAT('A', 32766)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0018` | `cas.T-binary-varwidth.varwidth-not-null.0018.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 32766}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 32766}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-not-null.0018` | `cas.T-binary-varwidth.varwidth-not-null.0018.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(32766)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 32766}, {"t": "int", "v": 32766}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(32766)"}, {"t": "str", "v": "NO"}, {"t": "int", "v": 32766}, {"t": "int", "v": 32766}]], "rows_truncated": false, | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0002` | `cas.T-binary-varwidth.varwidth-nullable.0002.s01` | define | CREATE TABLE t (b VARBINARY(0) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0002` | `cas.T-binary-varwidth.varwidth-nullable.0002.s02` | write | INSERT INTO t VALUES (REPEAT('A', 0)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0002` | `cas.T-binary-varwidth.varwidth-nullable.0002.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0002` | `cas.T-binary-varwidth.varwidth-nullable.0002.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(0)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(0)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnosti | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0003` | `cas.T-binary-varwidth.varwidth-nullable.0003.s01` | define | CREATE TABLE t (b VARBINARY(1) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0003` | `cas.T-binary-varwidth.varwidth-nullable.0003.s02` | write | INSERT INTO t VALUES (REPEAT('A', 1)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0003` | `cas.T-binary-varwidth.varwidth-nullable.0003.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0003` | `cas.T-binary-varwidth.varwidth-nullable.0003.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(1)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(1)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnosti | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0004` | `cas.T-binary-varwidth.varwidth-nullable.0004.s01` | define | CREATE TABLE t (b VARBINARY(255) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0004` | `cas.T-binary-varwidth.varwidth-nullable.0004.s02` | write | INSERT INTO t VALUES (REPEAT('A', 255)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0004` | `cas.T-binary-varwidth.varwidth-nullable.0004.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 255}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 255}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0004` | `cas.T-binary-varwidth.varwidth-nullable.0004.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(255)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(255)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}]], "rows_truncated": false, "dia | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0005` | `cas.T-binary-varwidth.varwidth-nullable.0005.s01` | define | CREATE TABLE t (b VARBINARY(256) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0005` | `cas.T-binary-varwidth.varwidth-nullable.0005.s02` | write | INSERT INTO t VALUES (REPEAT('A', 256)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0005` | `cas.T-binary-varwidth.varwidth-nullable.0005.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 256}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 256}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0005` | `cas.T-binary-varwidth.varwidth-nullable.0005.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(256)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 256}, {"t": "int", "v": 256}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(256)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 256}, {"t": "int", "v": 256}]], "rows_truncated": false, "dia | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0006` | `cas.T-binary-varwidth.varwidth-nullable.0006.s01` | define | CREATE TABLE t (b VARBINARY(32766) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0006` | `cas.T-binary-varwidth.varwidth-nullable.0006.s02` | write | INSERT INTO t VALUES (REPEAT('A', 32766)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0006` | `cas.T-binary-varwidth.varwidth-nullable.0006.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 32766}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 32766}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-varwidth.varwidth-nullable.0006` | `cas.T-binary-varwidth.varwidth-nullable.0006.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "varbinary(32766)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 32766}, {"t": "int", "v": 32766}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varbinary(32766)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 32766}, {"t": "int", "v": 32766}]], "rows_truncated": false | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-binary-varwidth.boundary-not-null | 非空 VARBINARY 在 8.0.22 上的边界观察：65531、65532、65533 的建表与写满成功（errno=0，回读 OCTET_LENGTH 为 65531/65532/65533）；65534、65535 的建表被拒绝（1118）；65536 报 1074。可空与非空的成败点相差一位（65533）。 | nullability=NOT NULL；widths=65531–65536；table=InnoDB DYNAMIC 单列无显式主键 | `run.T-binary-varwidth.20261215T050841Z.501b` | 7 | 10 | 观察 10、声明用途≠实际用途 10 | `cas.T-binary-varwidth.varwidth-not-null.0019.s01`, `cas.T-binary-varwidth.varwidth-not-null.0019.s03`, `cas.T-binary-varwidth.varwidth-not-null.0020.s01` |
| clm.T-binary-varwidth.boundary-nullable | 可空 VARBINARY 在 8.0.22 上的边界观察：65531、65532 的建表与写满成功（errno=0，回读 OCTET_LENGTH 为 65531/65532）；65533、65534、65535 的建表被拒绝（1118 Row size too large）；65536 报 1074（max = 65535）。 | nullability=NULL；widths=65531–65536；table=InnoDB DYNAMIC 单列无显式主键 | `run.T-binary-varwidth.20261215T050841Z.501b` | 6 | 8 | 观察 8、声明用途≠实际用途 8 | `cas.T-binary-varwidth.varwidth-nullable.0007.s01`, `cas.T-binary-varwidth.varwidth-nullable.0007.s03`, `cas.T-binary-varwidth.varwidth-nullable.0008.s01` |
| clm.T-binary-varwidth.omitted-rejected | 省略长度的 VARBINARY 声明在 8.0.22 上被语法拒绝（错误号 1064），可空与非空均如此。 | declared=VARBINARY（省略 M）；nullability=NULL / NOT NULL；table=InnoDB DYNAMIC 单列 | `run.T-binary-varwidth.20261215T050841Z.501b` | 2 | 2 | 观察 2、声明用途≠实际用途 2 | `cas.T-binary-varwidth.varwidth-not-null.0013.s01`, `cas.T-binary-varwidth.varwidth-nullable.0001.s01` |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-binary-varwidth.varwidth-not-null.0013 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-not-null.0019 | observed | success | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-not-null.0020 | observed | success | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-not-null.0021 | observed | success | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-not-null.0022 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-not-null.0023 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-not-null.0024 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-nullable.0001 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-nullable.0007 | observed | success | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-nullable.0008 | observed | success | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-nullable.0009 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-nullable.0010 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-nullable.0011 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |
| cas.T-binary-varwidth.varwidth-nullable.0012 | observed | rejected | 边界点无独立判据：记录实际成败、错误号与元数据 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-binary-varwidth
python3 -m lab.mysql8022.run --package T-binary-varwidth
python3 -m tools.compare_runs --package T-binary-varwidth
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-binary-varwidth.20261213T123803Z.46eb | 2026-12-13T12:38:05Z | 2026-12-13T12:38:05Z | 24 |
| run.T-binary-varwidth.20261213T124511Z.288f | 2026-12-13T12:45:12Z | 2026-12-13T12:45:13Z | 24 |
| run.T-binary-varwidth.20261213T133218Z.2485 | 2026-12-13T13:32:19Z | 2026-12-13T13:32:20Z | 24 |
| run.T-binary-varwidth.20261213T150913Z.c534 | 2026-12-13T15:09:15Z | 2026-12-13T15:09:16Z | 24 |
| run.T-binary-varwidth.20261213T153825Z.ffa5 | 2026-12-13T15:38:26Z | 2026-12-13T15:38:27Z | 24 |
| run.T-binary-varwidth.20261213T153828Z.e872 | 2026-12-13T15:38:30Z | 2026-12-13T15:38:30Z | 24 |
| run.T-binary-varwidth.20261214T035501Z.0488 | 2026-12-14T03:55:03Z | 2026-12-14T03:55:03Z | 24 |
| run.T-binary-varwidth.20261214T035504Z.e6e4 | 2026-12-14T03:55:06Z | 2026-12-14T03:55:07Z | 24 |
| run.T-binary-varwidth.20261214T152642Z.c5ea | 2026-12-14T15:26:43Z | 2026-12-14T15:26:44Z | 24 |
| run.T-binary-varwidth.20261214T152645Z.c155 | 2026-12-14T15:26:47Z | 2026-12-14T15:26:47Z | 24 |
| run.T-binary-varwidth.20261215T024103Z.5751 | 2026-12-15T02:41:04Z | 2026-12-15T02:41:05Z | 24 |
| run.T-binary-varwidth.20261215T024106Z.79db | 2026-12-15T02:41:08Z | 2026-12-15T02:41:08Z | 24 |
| run.T-binary-varwidth.20261215T045429Z.385c | 2026-12-15T04:54:30Z | 2026-12-15T04:54:31Z | 26 |
| run.T-binary-varwidth.20261215T045446Z.6fa0 | 2026-12-15T04:54:48Z | 2026-12-15T04:54:49Z | 26 |
| run.T-binary-varwidth.20261215T045450Z.e0aa | 2026-12-15T04:54:51Z | 2026-12-15T04:54:52Z | 26 |
| run.T-binary-varwidth.20261215T045510Z.1d62 | 2026-12-15T04:55:12Z | 2026-12-15T04:55:12Z | 26 |
| run.T-binary-varwidth.20261215T045514Z.6164 | 2026-12-15T04:55:15Z | 2026-12-15T04:55:16Z | 26 |
| run.T-binary-varwidth.20261215T050838Z.3b26 | 2026-12-15T05:08:39Z | 2026-12-15T05:08:40Z | 26 |
| run.T-binary-varwidth.20261215T050841Z.501b | 2026-12-15T05:08:43Z | 2026-12-15T05:08:43Z | 26 |
