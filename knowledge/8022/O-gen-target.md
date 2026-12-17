# O-gen-target · 生成列结果类型和存储方式

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：固定源 b VARBINARY(4)，g AS (b) 在 BINARY(4) 与 VARBINARY(4) 间切换
- **对照**：两种结果类型各显式 VIRTUAL、STORED，并增加省略存储词的对照；输入 A、空串与 NULL
- **观察**：记录 EXTRA、GENERATION_EXPRESSION、HEX(b)、HEX(g)、字节数，分别对照补齐和空值
- **排除**：只做无索引的 CREATE 路径，不能复用 8.0.45 的判定为实测

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.O-gen-target.result-type | 生成列结果类型 | none | 2 | `binary-4`, `varbinary-4` | g 的声明类型，源列固定为 VARBINARY(4) |
| fac.O-gen-target.storage | 存储方式 | none | 3 | `omitted`, `stored`, `virtual` | 生成列的 VIRTUAL / STORED 或省略 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-type | 列类型与声明 | none | 6 | `varbinary-4` | 单列或生成列目标列的声明 |
| fac.shared.input-value | 写入值 | byte | 12 | `empty`, `letter-a`, `null` | 写入列或表达式位置的单个值 |
| fac.shared.observer-function | 观察函数 | none | 5 | `hex` | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.O-gen-target.omitted-is-virtual | 省略存储词时，建表被接受，且 information_schema.COLUMNS 中该生成列的 EXTRA 为 VIRTUAL GENERATED（默认 VIRTUAL）。 | storage=省略；g_decl=g BINARY(4) / VARBINARY(4) GENERATED ALWAYS AS (b)；table=InnoDB ROW_FORMAT=DYNAMIC | `run.O-gen-target.20261215T024026Z.259f` | 6 | 12 | 支持 12 | `cas.O-gen-target.target-binary-4.0007.s01`, `cas.O-gen-target.target-binary-4.0007.s04`, `cas.O-gen-target.target-binary-4.0008.s01` |
| clm.O-gen-target.types-and-storage | 源列 VARBINARY(4) 的生成列 g 在 BINARY(4) 与 VARBINARY(4) 两种结果类型、VIRTUAL/STORED/省略三种存储方式下均可建表并写入；输入 'A'、空串与 NULL 时，回读的 HEX(b)、HEX(g)、OCTET_LENGTH(b)、OCTET_LENGTH(g) 符合结果类型的补齐规则（BINARY(4) 右补 0x00 至 4 字节，VARBINARY(4) 按原字节），NULL 输入时四项均为 NULL。 | source_column=b VARBINARY(4)；expression=(b)；inputs='A'、''、NULL；result_types=BINARY(4) / VARBINARY(4)；storage=VIRTUAL / STORED / 省略；table=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=实例默认 | `run.O-gen-target.20261215T024026Z.259f` | 18 | 54 | 支持 54 | `cas.O-gen-target.target-binary-4.0001.s01`, `cas.O-gen-target.target-binary-4.0001.s02`, `cas.O-gen-target.target-binary-4.0001.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.O-gen-target.omitted-is-virtual`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.O-gen-target.target-binary-4.0007` | `cas.O-gen-target.target-binary-4.0007.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0007` | `cas.O-gen-target.target-binary-4.0007.s04` | observe | SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' | {"rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0008` | `cas.O-gen-target.target-binary-4.0008.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0008` | `cas.O-gen-target.target-binary-4.0008.s04` | observe | SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' | {"rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0009` | `cas.O-gen-target.target-binary-4.0009.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0009` | `cas.O-gen-target.target-binary-4.0009.s04` | observe | SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' | {"rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0016` | `cas.O-gen-target.target-varbinary-4.0016.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0016` | `cas.O-gen-target.target-varbinary-4.0016.s04` | observe | SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' | {"rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0017` | `cas.O-gen-target.target-varbinary-4.0017.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0017` | `cas.O-gen-target.target-varbinary-4.0017.s04` | observe | SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' | {"rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0018` | `cas.O-gen-target.target-varbinary-4.0018.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0018` | `cas.O-gen-target.target-varbinary-4.0018.s04` | observe | SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' | {"rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "VIRTUAL GENERATED"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.O-gen-target.types-and-storage`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.O-gen-target.target-binary-4.0001` | `cas.O-gen-target.target-binary-4.0001.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0001` | `cas.O-gen-target.target-binary-4.0001.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0001` | `cas.O-gen-target.target-binary-4.0001.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.O-gen-target.target-binary-4.0002` | `cas.O-gen-target.target-binary-4.0002.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0002` | `cas.O-gen-target.target-binary-4.0002.s02` | write | INSERT INTO t(b) VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0002` | `cas.O-gen-target.target-binary-4.0002.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": ""}, {"t": "str", "v": "00000000"}, {"t": "int", "v": 0}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}, {"t": "str", "v": "00000000"}, {"t": "int", "v": 0}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": [] | match | 支持 |
| `cas.O-gen-target.target-binary-4.0003` | `cas.O-gen-target.target-binary-4.0003.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0003` | `cas.O-gen-target.target-binary-4.0003.s02` | write | INSERT INTO t(b) VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0003` | `cas.O-gen-target.target-binary-4.0003.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0004` | `cas.O-gen-target.target-binary-4.0004.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0004` | `cas.O-gen-target.target-binary-4.0004.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0004` | `cas.O-gen-target.target-binary-4.0004.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.O-gen-target.target-binary-4.0005` | `cas.O-gen-target.target-binary-4.0005.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0005` | `cas.O-gen-target.target-binary-4.0005.s02` | write | INSERT INTO t(b) VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0005` | `cas.O-gen-target.target-binary-4.0005.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": ""}, {"t": "str", "v": "00000000"}, {"t": "int", "v": 0}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}, {"t": "str", "v": "00000000"}, {"t": "int", "v": 0}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": [] | match | 支持 |
| `cas.O-gen-target.target-binary-4.0006` | `cas.O-gen-target.target-binary-4.0006.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0006` | `cas.O-gen-target.target-binary-4.0006.s02` | write | INSERT INTO t(b) VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0006` | `cas.O-gen-target.target-binary-4.0006.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0007` | `cas.O-gen-target.target-binary-4.0007.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0007` | `cas.O-gen-target.target-binary-4.0007.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0007` | `cas.O-gen-target.target-binary-4.0007.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}, {"t": "int", "v": 1}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics":  | match | 支持 |
| `cas.O-gen-target.target-binary-4.0008` | `cas.O-gen-target.target-binary-4.0008.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0008` | `cas.O-gen-target.target-binary-4.0008.s02` | write | INSERT INTO t(b) VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0008` | `cas.O-gen-target.target-binary-4.0008.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": ""}, {"t": "str", "v": "00000000"}, {"t": "int", "v": 0}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}, {"t": "str", "v": "00000000"}, {"t": "int", "v": 0}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics": [] | match | 支持 |
| `cas.O-gen-target.target-binary-4.0009` | `cas.O-gen-target.target-binary-4.0009.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0009` | `cas.O-gen-target.target-binary-4.0009.s02` | write | INSERT INTO t(b) VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-binary-4.0009` | `cas.O-gen-target.target-binary-4.0009.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0010` | `cas.O-gen-target.target-varbinary-4.0010.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0010` | `cas.O-gen-target.target-varbinary-4.0010.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0010` | `cas.O-gen-target.target-varbinary-4.0010.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0011` | `cas.O-gen-target.target-varbinary-4.0011.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0011` | `cas.O-gen-target.target-varbinary-4.0011.s02` | write | INSERT INTO t(b) VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0011` | `cas.O-gen-target.target-varbinary-4.0011.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": ""}, {"t": "str", "v": ""}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}, {"t": "str", "v": ""}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0012` | `cas.O-gen-target.target-varbinary-4.0012.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0012` | `cas.O-gen-target.target-varbinary-4.0012.s02` | write | INSERT INTO t(b) VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0012` | `cas.O-gen-target.target-varbinary-4.0012.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0013` | `cas.O-gen-target.target-varbinary-4.0013.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0013` | `cas.O-gen-target.target-varbinary-4.0013.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0013` | `cas.O-gen-target.target-varbinary-4.0013.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0014` | `cas.O-gen-target.target-varbinary-4.0014.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0014` | `cas.O-gen-target.target-varbinary-4.0014.s02` | write | INSERT INTO t(b) VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0014` | `cas.O-gen-target.target-varbinary-4.0014.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": ""}, {"t": "str", "v": ""}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}, {"t": "str", "v": ""}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0015` | `cas.O-gen-target.target-varbinary-4.0015.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0015` | `cas.O-gen-target.target-varbinary-4.0015.s02` | write | INSERT INTO t(b) VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0015` | `cas.O-gen-target.target-varbinary-4.0015.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0016` | `cas.O-gen-target.target-varbinary-4.0016.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0016` | `cas.O-gen-target.target-varbinary-4.0016.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0016` | `cas.O-gen-target.target-varbinary-4.0016.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0017` | `cas.O-gen-target.target-varbinary-4.0017.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0017` | `cas.O-gen-target.target-varbinary-4.0017.s02` | write | INSERT INTO t(b) VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0017` | `cas.O-gen-target.target-varbinary-4.0017.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "str", "v": ""}, {"t": "str", "v": ""}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}, {"t": "str", "v": ""}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0018` | `cas.O-gen-target.target-varbinary-4.0018.s01` | define | CREATE TABLE t (b VARBINARY(4), g VARBINARY(4) GENERATED ALWAYS AS (b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0018` | `cas.O-gen-target.target-varbinary-4.0018.s02` | write | INSERT INTO t(b) VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-target.target-varbinary-4.0018` | `cas.O-gen-target.target-varbinary-4.0018.s03` | read | SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t | {"rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "null"}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

- 无

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package O-gen-target
python3 -m lab.mysql8022.run --package O-gen-target
python3 -m tools.compare_runs --package O-gen-target
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.O-gen-target.20261213T123822Z.fb54 | 2026-12-13T12:38:24Z | 2026-12-13T12:38:24Z | 18 |
| run.O-gen-target.20261213T124530Z.1dc1 | 2026-12-13T12:45:31Z | 2026-12-13T12:45:32Z | 18 |
| run.O-gen-target.20261213T133204Z.7ced | 2026-12-13T13:32:06Z | 2026-12-13T13:32:07Z | 18 |
| run.O-gen-target.20261213T150900Z.f212 | 2026-12-13T15:09:02Z | 2026-12-13T15:09:02Z | 18 |
| run.O-gen-target.20261213T153745Z.15d7 | 2026-12-13T15:37:47Z | 2026-12-13T15:37:47Z | 18 |
| run.O-gen-target.20261213T153748Z.fb5d | 2026-12-13T15:37:50Z | 2026-12-13T15:37:51Z | 18 |
| run.O-gen-target.20261214T033152Z.c643 | 2026-12-14T03:31:54Z | 2026-12-14T03:31:54Z | 18 |
| run.O-gen-target.20261214T033155Z.607d | 2026-12-14T03:31:57Z | 2026-12-14T03:31:58Z | 18 |
| run.O-gen-target.20261214T152601Z.202d | 2026-12-14T15:26:03Z | 2026-12-14T15:26:04Z | 18 |
| run.O-gen-target.20261214T152605Z.bc3c | 2026-12-14T15:26:06Z | 2026-12-14T15:26:07Z | 18 |
| run.O-gen-target.20261215T024023Z.790c | 2026-12-15T02:40:24Z | 2026-12-15T02:40:25Z | 18 |
| run.O-gen-target.20261215T024026Z.259f | 2026-12-15T02:40:28Z | 2026-12-15T02:40:28Z | 18 |
