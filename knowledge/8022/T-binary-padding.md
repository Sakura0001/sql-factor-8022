# T-binary-padding · 定长与变长的短值保存

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：固定 BINARY(4)、VARBINARY(4) 只改变输入内容和实际长度
- **对照**：写 NULL、空串、空格、X'00'、'A'、X'4100'、X'4120'、X'410042' 和恰好四字节值
- **观察**：逐样本检查 IS NULL、HEX、OCTET_LENGTH 和末字节，验证填充值与源字节的区别
- **排除**：排除长度超过列宽和字符排序

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-binary-padding.sample | 短值样本 | byte | 9 | `embedded-zero`, `empty`*, `four-bytes`*, `letter-a`, `null`*, `space`, `trailing-space`, `trailing-zero`, `zero-byte`* | 写入 BINARY(4)/VARBINARY(4) 的样本 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.column-type | 列类型与声明 | none | 6 | `binary-4`, `varbinary-4` | 单列或生成列目标列的声明 |
| fac.shared.input-value | 写入值 | byte | 12 | `embedded-zero`, `empty`, `four-bytes`, `letter-a`, `null`, `space`, `trailing-space`, `trailing-zero`, `zero-byte` | 写入列或表达式位置的单个值 |
| fac.shared.observer-function | 观察函数 | none | 5 | `hex` | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-binary-padding.binary-pads | BINARY(4) 保存短于 4 字节的值时以 0x00 右补至 4 字节：OCTET_LENGTH 为 4，HEX 为输入字节后接 0x00 直至 4 字节，输入字节本身不变，补齐后末字节 HEX(SUBSTRING(b,-1,1)) 为 00；满 4 字节的输入原样保存。 | column_type=BINARY(4) NULL；samples=NULL、空串、空格、X'00'、'A'、X'4100'、X'4120'、X'410042'、X'41424344'；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-binary-padding.20261215T024056Z.1fdc` | 9 | 27 | 支持 27 | `cas.T-binary-padding.padding-binary-4.0001.s01`, `cas.T-binary-padding.padding-binary-4.0001.s02`, `cas.T-binary-padding.padding-binary-4.0001.s03` |
| clm.T-binary-padding.null-preserved | NULL 输入在 BINARY(4) 与 VARBINARY(4) 中均保持 SQL NULL：b IS NULL 为 1，OCTET_LENGTH、HEX 与末字节均为 NULL。 | input=NULL；column_type=BINARY(4) NULL / VARBINARY(4) NULL；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-binary-padding.20261215T024056Z.1fdc` | 2 | 4 | 支持 4 | `cas.T-binary-padding.padding-binary-4.0001.s02`, `cas.T-binary-padding.padding-binary-4.0001.s03`, `cas.T-binary-padding.padding-varbinary-4.0010.s02` |
| clm.T-binary-padding.varbinary-keeps | VARBINARY(4) 按原字节保存，不补齐：OCTET_LENGTH 等于输入字节数，HEX 等于输入字节；空串保存为零长度。 | column_type=VARBINARY(4) NULL；samples=NULL、空串、空格、X'00'、'A'、X'4100'、X'4120'、X'410042'、X'41424344'；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-binary-padding.20261215T024056Z.1fdc` | 9 | 27 | 支持 27 | `cas.T-binary-padding.padding-varbinary-4.0010.s01`, `cas.T-binary-padding.padding-varbinary-4.0010.s02`, `cas.T-binary-padding.padding-varbinary-4.0010.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-binary-padding.binary-pads`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-binary-padding.padding-binary-4.0001` | `cas.T-binary-padding.padding-binary-4.0001.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0001` | `cas.T-binary-padding.padding-binary-4.0001.s02` | write | INSERT INTO t VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0001` | `cas.T-binary-padding.padding-binary-4.0001.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0002` | `cas.T-binary-padding.padding-binary-4.0002.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0002` | `cas.T-binary-padding.padding-binary-4.0002.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0002` | `cas.T-binary-padding.padding-binary-4.0002.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "00000000"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "00000000"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0003` | `cas.T-binary-padding.padding-binary-4.0003.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0003` | `cas.T-binary-padding.padding-binary-4.0003.s02` | write | INSERT INTO t VALUES (' ') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0003` | `cas.T-binary-padding.padding-binary-4.0003.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "20000000"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "20000000"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0004` | `cas.T-binary-padding.padding-binary-4.0004.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0004` | `cas.T-binary-padding.padding-binary-4.0004.s02` | write | INSERT INTO t VALUES (X'00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0004` | `cas.T-binary-padding.padding-binary-4.0004.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "00000000"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "00000000"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0005` | `cas.T-binary-padding.padding-binary-4.0005.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0005` | `cas.T-binary-padding.padding-binary-4.0005.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0005` | `cas.T-binary-padding.padding-binary-4.0005.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41000000"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41000000"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0006` | `cas.T-binary-padding.padding-binary-4.0006.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0006` | `cas.T-binary-padding.padding-binary-4.0006.s02` | write | INSERT INTO t VALUES (X'4100') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0006` | `cas.T-binary-padding.padding-binary-4.0006.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41000000"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41000000"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0007` | `cas.T-binary-padding.padding-binary-4.0007.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0007` | `cas.T-binary-padding.padding-binary-4.0007.s02` | write | INSERT INTO t VALUES (X'4120') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0007` | `cas.T-binary-padding.padding-binary-4.0007.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41200000"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41200000"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0008` | `cas.T-binary-padding.padding-binary-4.0008.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0008` | `cas.T-binary-padding.padding-binary-4.0008.s02` | write | INSERT INTO t VALUES (X'410042') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0008` | `cas.T-binary-padding.padding-binary-4.0008.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41004200"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41004200"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0009` | `cas.T-binary-padding.padding-binary-4.0009.s01` | define | CREATE TABLE t (b BINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0009` | `cas.T-binary-padding.padding-binary-4.0009.s02` | write | INSERT INTO t VALUES (X'41424344') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0009` | `cas.T-binary-padding.padding-binary-4.0009.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41424344"}, {"t": "str", "v": "44"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41424344"}, {"t": "str", "v": "44"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |

#### `clm.T-binary-padding.null-preserved`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-binary-padding.padding-binary-4.0001` | `cas.T-binary-padding.padding-binary-4.0001.s02` | write | INSERT INTO t VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-binary-4.0001` | `cas.T-binary-padding.padding-binary-4.0001.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0010` | `cas.T-binary-padding.padding-varbinary-4.0010.s02` | write | INSERT INTO t VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0010` | `cas.T-binary-padding.padding-varbinary-4.0010.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-binary-padding.varbinary-keeps`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-binary-padding.padding-varbinary-4.0010` | `cas.T-binary-padding.padding-varbinary-4.0010.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0010` | `cas.T-binary-padding.padding-varbinary-4.0010.s02` | write | INSERT INTO t VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0010` | `cas.T-binary-padding.padding-varbinary-4.0010.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0011` | `cas.T-binary-padding.padding-varbinary-4.0011.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0011` | `cas.T-binary-padding.padding-varbinary-4.0011.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0011` | `cas.T-binary-padding.padding-varbinary-4.0011.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "str", "v": ""}, {"t": "str", "v": ""}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "str", "v": ""}, {"t": "str", "v": ""}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0012` | `cas.T-binary-padding.padding-varbinary-4.0012.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0012` | `cas.T-binary-padding.padding-varbinary-4.0012.s02` | write | INSERT INTO t VALUES (' ') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0012` | `cas.T-binary-padding.padding-varbinary-4.0012.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "20"}, {"t": "str", "v": "20"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "20"}, {"t": "str", "v": "20"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0013` | `cas.T-binary-padding.padding-varbinary-4.0013.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0013` | `cas.T-binary-padding.padding-varbinary-4.0013.s02` | write | INSERT INTO t VALUES (X'00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0013` | `cas.T-binary-padding.padding-varbinary-4.0013.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "00"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "00"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0014` | `cas.T-binary-padding.padding-varbinary-4.0014.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0014` | `cas.T-binary-padding.padding-varbinary-4.0014.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0014` | `cas.T-binary-padding.padding-varbinary-4.0014.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "41"}, {"t": "str", "v": "41"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "41"}, {"t": "str", "v": "41"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0015` | `cas.T-binary-padding.padding-varbinary-4.0015.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0015` | `cas.T-binary-padding.padding-varbinary-4.0015.s02` | write | INSERT INTO t VALUES (X'4100') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0015` | `cas.T-binary-padding.padding-varbinary-4.0015.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 2}, {"t": "str", "v": "4100"}, {"t": "str", "v": "00"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 2}, {"t": "str", "v": "4100"}, {"t": "str", "v": "00"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0016` | `cas.T-binary-padding.padding-varbinary-4.0016.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0016` | `cas.T-binary-padding.padding-varbinary-4.0016.s02` | write | INSERT INTO t VALUES (X'4120') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0016` | `cas.T-binary-padding.padding-varbinary-4.0016.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 2}, {"t": "str", "v": "4120"}, {"t": "str", "v": "20"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 2}, {"t": "str", "v": "4120"}, {"t": "str", "v": "20"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0017` | `cas.T-binary-padding.padding-varbinary-4.0017.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0017` | `cas.T-binary-padding.padding-varbinary-4.0017.s02` | write | INSERT INTO t VALUES (X'410042') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0017` | `cas.T-binary-padding.padding-varbinary-4.0017.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 3}, {"t": "str", "v": "410042"}, {"t": "str", "v": "42"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 3}, {"t": "str", "v": "410042"}, {"t": "str", "v": "42"}]], "rows_truncated": false, "diagnostics": [] | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0018` | `cas.T-binary-padding.padding-varbinary-4.0018.s01` | define | CREATE TABLE t (b VARBINARY(4) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0018` | `cas.T-binary-padding.padding-varbinary-4.0018.s02` | write | INSERT INTO t VALUES (X'41424344') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-padding.padding-varbinary-4.0018` | `cas.T-binary-padding.padding-varbinary-4.0018.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41424344"}, {"t": "str", "v": "44"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 4}, {"t": "str", "v": "41424344"}, {"t": "str", "v": "44"}]], "rows_truncated": false, "diagnostics":  | match | 支持 |

## 4. 观察（observed，无独立判据）

- 无

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-binary-padding
python3 -m lab.mysql8022.run --package T-binary-padding
python3 -m tools.compare_runs --package T-binary-padding
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-binary-padding.20261213T123756Z.cb01 | 2026-12-13T12:37:58Z | 2026-12-13T12:37:59Z | 18 |
| run.T-binary-padding.20261213T124504Z.33c5 | 2026-12-13T12:45:06Z | 2026-12-13T12:45:06Z | 18 |
| run.T-binary-padding.20261213T133214Z.0697 | 2026-12-13T13:32:16Z | 2026-12-13T13:32:17Z | 18 |
| run.T-binary-padding.20261213T150910Z.203f | 2026-12-13T15:09:12Z | 2026-12-13T15:09:12Z | 18 |
| run.T-binary-padding.20261213T153815Z.b042 | 2026-12-13T15:38:16Z | 2026-12-13T15:38:17Z | 18 |
| run.T-binary-padding.20261213T153818Z.0ff7 | 2026-12-13T15:38:20Z | 2026-12-13T15:38:20Z | 18 |
| run.T-binary-padding.20261214T033222Z.c732 | 2026-12-14T03:32:23Z | 2026-12-14T03:49:48Z | 18 |
| run.T-binary-padding.20261214T034949Z.62cc | 2026-12-14T03:49:51Z | 2026-12-14T03:49:52Z | 18 |
| run.T-binary-padding.20261214T152632Z.29bf | 2026-12-14T15:26:33Z | 2026-12-14T15:26:34Z | 18 |
| run.T-binary-padding.20261214T152635Z.671e | 2026-12-14T15:26:37Z | 2026-12-14T15:26:37Z | 18 |
| run.T-binary-padding.20261215T024053Z.b314 | 2026-12-15T02:40:54Z | 2026-12-15T02:40:55Z | 18 |
| run.T-binary-padding.20261215T024056Z.1fdc | 2026-12-15T02:40:58Z | 2026-12-15T02:40:58Z | 18 |
