# T-type-blob-m-mapping · BLOB(M)/TEXT(M)（blob）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：BLOB(M)/TEXT(M)
- **别名/同义词**：BLOB(M)、TEXT(M)
- **存储**：{"value": "取决于映射到的类型", "source": "manual"}
- **取值范围**：{"rule": "映射到最小可容纳类型", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "字节数提示", "valid": null, "default": null}]
- **修饰符**：CHARACTER SET、NOT NULL
- **字符集适用**：True
- **回读表达式**：`OCTET_LENGTH(b)`
- **备注**：M 只是提示，实际类型由上限决定
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/blob.html（TINYBLOB 255、BLOB 65535、MEDIUMBLOB 16777215、LONGBLOB 4294967295 字节；BLOB(M) 映射到能容纳 M 字节的最小类型）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| BLOB(100) | accept | {"data_type": "tinyblob", "column_type": "tinyblob"} | 手册：BLOB(M) 映射到能容纳 M 字节的最小类型 |
| BLOB(1000) | accept | {"data_type": "blob", "column_type": "blob"} |  |
| BLOB(70000) | accept | {"data_type": "mediumblob", "column_type": "mediumblob"} |  |
| BLOB(20000000) | accept | {"data_type": "longblob", "column_type": "longblob"} |  |
| BLOB(255) | accept | {"data_type": "tinyblob", "column_type": "tinyblob"} |  |
| BLOB(256) | accept | {"data_type": "blob", "column_type": "blob"} |  |
| TEXT(60) | accept | {"data_type": "tinytext", "column_type": "tinytext"} | utf8mb4 下 60×4=240 字节 ≤ 255 |
| TEXT(63) | accept | {"data_type": "tinytext", "column_type": "tinytext"} | utf8mb4 下 63×4=252 字节 ≤ 255 |
| TEXT(64) | accept | {"data_type": "text", "column_type": "text"} | utf8mb4 下 64×4=256 字节 > 255，需要 TEXT |
| TEXT(100) | accept | {"data_type": "text", "column_type": "text"} | utf8mb4 下 100×4=400 字节 > 255 |
| TEXT(1000) | accept | {"data_type": "text", "column_type": "text"} |  |
| TEXT(70000) | accept | {"data_type": "mediumtext", "column_type": "mediumtext"} |  |
| TEXT(20000000) | accept | {"data_type": "longtext", "column_type": "longtext"} |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-blob-m-mapping.declaration | BLOB(M)/TEXT(M) 声明形式 | none | 13 | `blob-100`, `blob-1000`, `blob-20000000`, `blob-255`, `blob-256`, `blob-70000`, `text-100`, `text-1000`, `text-20000000`, `text-60`, `text-63`, `text-64` … 共 13 个 | BLOB(M)/TEXT(M) 列的声明写法 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-blob-m-mapping.m-mapping | BLOB(M) 在 8.0.22 上按字节数映射到具体类型：BLOB(100)、BLOB(255) 归一化为 tinyblob；BLOB(256)、BLOB(1000) 归一化为 blob；BLOB(70000) 归一化为 mediumblob；BLOB(20000000) 归一化为 longblob（各声明的 DATA_TYPE 与 COLUMN_TYPE 一致）。 | declarations=BLOB(M) | `run.T-type-blob-m-mapping.20261215T024231Z.f449` | 6 | 12 | 支持 12 | `cas.T-type-blob-m-mapping.declaration.0001.s01`, `cas.T-type-blob-m-mapping.declaration.0001.s02`, `cas.T-type-blob-m-mapping.declaration.0002.s01` |
| clm.T-type-blob-m-mapping.text-m-mapping | TEXT(M) 在 utf8mb4 下按 M×4 字节映射到具体类型：TEXT(60)、TEXT(63) 归一化为 tinytext；TEXT(64)、TEXT(100)、TEXT(1000) 归一化为 text；TEXT(70000) 归一化为 mediumtext；TEXT(20000000) 归一化为 longtext（各声明的 DATA_TYPE 与 COLUMN_TYPE 一致）。 | declarations=TEXT(M)；charset=utf8mb4 | `run.T-type-blob-m-mapping.20261215T024231Z.f449` | 7 | 14 | 支持 14 | `cas.T-type-blob-m-mapping.declaration.0007.s01`, `cas.T-type-blob-m-mapping.declaration.0007.s02`, `cas.T-type-blob-m-mapping.declaration.0008.s01` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-blob-m-mapping.m-mapping`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-blob-m-mapping.declaration.0001` | `cas.T-type-blob-m-mapping.declaration.0001.s01` | define | CREATE TABLE t (b BLOB(100)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0001` | `cas.T-type-blob-m-mapping.declaration.0001.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyblob"}, {"t": "str", "v": "tinyblob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyblob"}, {"t": "str", "v": "tinyblob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t":  | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0002` | `cas.T-type-blob-m-mapping.declaration.0002.s01` | define | CREATE TABLE t (b BLOB(1000)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0002` | `cas.T-type-blob-m-mapping.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "blob"}, {"t": "str", "v": "blob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "blob"}, {"t": "str", "v": "blob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0003` | `cas.T-type-blob-m-mapping.declaration.0003.s01` | define | CREATE TABLE t (b BLOB(70000)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0003` | `cas.T-type-blob-m-mapping.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "mediumblob"}, {"t": "str", "v": "mediumblob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "mediumblob"}, {"t": "str", "v": "mediumblob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 16777215}, {"t": "int", "v": 167 | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0004` | `cas.T-type-blob-m-mapping.declaration.0004.s01` | define | CREATE TABLE t (b BLOB(20000000)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0004` | `cas.T-type-blob-m-mapping.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "longblob"}, {"t": "str", "v": "longblob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "longblob"}, {"t": "str", "v": "longblob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 4294967295}, {"t": "int", "v": 42949 | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0005` | `cas.T-type-blob-m-mapping.declaration.0005.s01` | define | CREATE TABLE t (b BLOB(255)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0005` | `cas.T-type-blob-m-mapping.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinyblob"}, {"t": "str", "v": "tinyblob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinyblob"}, {"t": "str", "v": "tinyblob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t":  | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0006` | `cas.T-type-blob-m-mapping.declaration.0006.s01` | define | CREATE TABLE t (b BLOB(256)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0006` | `cas.T-type-blob-m-mapping.declaration.0006.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "blob"}, {"t": "str", "v": "blob"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "blob"}, {"t": "str", "v": "blob"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |

#### `clm.T-type-blob-m-mapping.text-m-mapping`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-blob-m-mapping.declaration.0007` | `cas.T-type-blob-m-mapping.declaration.0007.s01` | define | CREATE TABLE t (b TEXT(60)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0007` | `cas.T-type-blob-m-mapping.declaration.0007.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t":  | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0008` | `cas.T-type-blob-m-mapping.declaration.0008.s01` | define | CREATE TABLE t (b TEXT(63)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0008` | `cas.T-type-blob-m-mapping.declaration.0008.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "tinytext"}, {"t": "str", "v": "tinytext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}, {"t":  | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0009` | `cas.T-type-blob-m-mapping.declaration.0009.s01` | define | CREATE TABLE t (b TEXT(64)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0009` | `cas.T-type-blob-m-mapping.declaration.0009.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0010` | `cas.T-type-blob-m-mapping.declaration.0010.s01` | define | CREATE TABLE t (b TEXT(100)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0010` | `cas.T-type-blob-m-mapping.declaration.0010.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0011` | `cas.T-type-blob-m-mapping.declaration.0011.s01` | define | CREATE TABLE t (b TEXT(1000)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0011` | `cas.T-type-blob-m-mapping.declaration.0011.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "text"}, {"t": "str", "v": "text"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 65535}, {"t": "int", "v": 65535}, {"t": "nul | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0012` | `cas.T-type-blob-m-mapping.declaration.0012.s01` | define | CREATE TABLE t (b TEXT(70000)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0012` | `cas.T-type-blob-m-mapping.declaration.0012.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "mediumtext"}, {"t": "str", "v": "mediumtext"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "mediumtext"}, {"t": "str", "v": "mediumtext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 16777215}, {"t": "int", "v": 167 | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0013` | `cas.T-type-blob-m-mapping.declaration.0013.s01` | define | CREATE TABLE t (b TEXT(20000000)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-blob-m-mapping.declaration.0013` | `cas.T-type-blob-m-mapping.declaration.0013.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "longtext"}, {"t": "str", "v": "longtext"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "longtext"}, {"t": "str", "v": "longtext"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 4294967295}, {"t": "int", "v": 42949 | match | 支持 |

## 4. 观察（observed，无独立判据）

- 无

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-blob-m-mapping
python3 -m lab.mysql8022.run --package T-type-blob-m-mapping
python3 -m tools.compare_runs --package T-type-blob-m-mapping
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-blob-m-mapping.20261213T142649Z.f3b9 | 2026-12-13T14:26:50Z | 2026-12-13T14:26:51Z | 13 |
| run.T-type-blob-m-mapping.20261213T142909Z.c8f5 | 2026-12-13T14:29:11Z | 2026-12-13T14:29:12Z | 13 |
| run.T-type-blob-m-mapping.20261213T150941Z.b871 | 2026-12-13T15:09:43Z | 2026-12-13T15:09:44Z | 13 |
| run.T-type-blob-m-mapping.20261213T153947Z.2680 | 2026-12-13T15:39:48Z | 2026-12-13T15:39:49Z | 13 |
| run.T-type-blob-m-mapping.20261213T153950Z.2d0d | 2026-12-13T15:39:52Z | 2026-12-13T15:39:52Z | 13 |
| run.T-type-blob-m-mapping.20261214T040625Z.2837 | 2026-12-14T04:06:26Z | 2026-12-14T04:06:27Z | 13 |
| run.T-type-blob-m-mapping.20261214T040628Z.0dbf | 2026-12-14T04:06:29Z | 2026-12-14T04:06:30Z | 13 |
| run.T-type-blob-m-mapping.20261214T152806Z.2f5f | 2026-12-14T15:28:07Z | 2026-12-14T15:28:08Z | 13 |
| run.T-type-blob-m-mapping.20261214T152809Z.a352 | 2026-12-14T15:28:11Z | 2026-12-14T15:28:11Z | 13 |
| run.T-type-blob-m-mapping.20261215T024228Z.c1b9 | 2026-12-15T02:42:30Z | 2026-12-15T02:42:30Z | 13 |
| run.T-type-blob-m-mapping.20261215T024231Z.f449 | 2026-12-15T02:42:33Z | 2026-12-15T02:42:34Z | 13 |
