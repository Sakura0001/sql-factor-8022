# T-binary-width · BINARY 声明宽度与写满

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：固定 InnoDB DYNAMIC 单列无显式主键，省略长度与显式长度分别建表
- **对照**：取 0、1、4、127、254、255、256 和缺省宽度，按有效声明写同宽 A
- **观察**：核对建表错误或列元数据、写满后的 OCTET_LENGTH 及与输入的等值性
- **排除**：历史 8.0.45 仅供选点，不沿用其上限结论

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-binary-width.declared-width | BINARY 声明宽度 | byte | 8 | `omitted`*, `w0`*, `w1`, `w127`, `w254`*, `w255`*, `w256`*, `w4` | 单列 InnoDB DYNAMIC 表的 BINARY(M) 声明 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.observer-function | 观察函数 | none | 5 | `octet-length` | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-binary-width.explicit-widths | BINARY(M) 在 M ∈ {0,1,4,127,254,255} 时可声明并写满：OCTET_LENGTH 等于 M、与同宽输入等值，COLUMN_TYPE 为 binary(M)。 | table=InnoDB DYNAMIC 单列无显式主键；sql_mode=实例默认；widths=0、1、4、127、254、255；nullability=NULL | `run.T-binary-width.20261215T024116Z.3105` | 6 | 24 | 支持 24 | `cas.T-binary-width.declared-width.0002.s01`, `cas.T-binary-width.declared-width.0002.s02`, `cas.T-binary-width.declared-width.0002.s03` |
| clm.T-binary-width.w256-rejected | BINARY(256) 在 8.0.22 上被拒绝，错误号为 1074。 | declared=BINARY(256)；table=InnoDB DYNAMIC 单列无显式主键；sql_mode=实例默认 | `run.T-binary-width.20261215T024116Z.3105` | 1 | 1 | 支持 1 | `cas.T-binary-width.declared-width.0008.s01` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-binary-width.explicit-widths`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-binary-width.declared-width.0002` | `cas.T-binary-width.declared-width.0002.s01` | define | CREATE TABLE t (b BINARY(0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0002` | `cas.T-binary-width.declared-width.0002.s02` | write | INSERT INTO t VALUES (REPEAT('A', 0)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0002` | `cas.T-binary-width.declared-width.0002.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0002` | `cas.T-binary-width.declared-width.0002.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "binary(0)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary(0)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics" | match | 支持 |
| `cas.T-binary-width.declared-width.0003` | `cas.T-binary-width.declared-width.0003.s01` | define | CREATE TABLE t (b BINARY(1)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0003` | `cas.T-binary-width.declared-width.0003.s02` | write | INSERT INTO t VALUES (REPEAT('A', 1)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0003` | `cas.T-binary-width.declared-width.0003.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0003` | `cas.T-binary-width.declared-width.0003.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "binary(1)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary(1)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 1}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics" | match | 支持 |
| `cas.T-binary-width.declared-width.0004` | `cas.T-binary-width.declared-width.0004.s01` | define | CREATE TABLE t (b BINARY(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0004` | `cas.T-binary-width.declared-width.0004.s02` | write | INSERT INTO t VALUES (REPEAT('A', 4)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0004` | `cas.T-binary-width.declared-width.0004.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 4}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 4}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0004` | `cas.T-binary-width.declared-width.0004.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "binary(4)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 4}, {"t": "int", "v": 4}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary(4)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 4}, {"t": "int", "v": 4}]], "rows_truncated": false, "diagnostics" | match | 支持 |
| `cas.T-binary-width.declared-width.0005` | `cas.T-binary-width.declared-width.0005.s01` | define | CREATE TABLE t (b BINARY(127)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0005` | `cas.T-binary-width.declared-width.0005.s02` | write | INSERT INTO t VALUES (REPEAT('A', 127)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0005` | `cas.T-binary-width.declared-width.0005.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 127}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 127}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0005` | `cas.T-binary-width.declared-width.0005.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "binary(127)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 127}, {"t": "int", "v": 127}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary(127)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 127}, {"t": "int", "v": 127}]], "rows_truncated": false, "diagno | match | 支持 |
| `cas.T-binary-width.declared-width.0006` | `cas.T-binary-width.declared-width.0006.s01` | define | CREATE TABLE t (b BINARY(254)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0006` | `cas.T-binary-width.declared-width.0006.s02` | write | INSERT INTO t VALUES (REPEAT('A', 254)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0006` | `cas.T-binary-width.declared-width.0006.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 254}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 254}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0006` | `cas.T-binary-width.declared-width.0006.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "binary(254)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 254}, {"t": "int", "v": 254}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary(254)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 254}, {"t": "int", "v": 254}]], "rows_truncated": false, "diagno | match | 支持 |
| `cas.T-binary-width.declared-width.0007` | `cas.T-binary-width.declared-width.0007.s01` | define | CREATE TABLE t (b BINARY(255)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0007` | `cas.T-binary-width.declared-width.0007.s02` | write | INSERT INTO t VALUES (REPEAT('A', 255)) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0007` | `cas.T-binary-width.declared-width.0007.s03` | read | SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t | {"rows": [[{"t": "int", "v": 255}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 255}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-binary-width.declared-width.0007` | `cas.T-binary-width.declared-width.0007.s04` | observe | SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS WHERE  | {"rows": [[{"t": "str", "v": "binary(255)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "binary(255)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 255}]], "rows_truncated": false, "diagno | match | 支持 |

#### `clm.T-binary-width.w256-rejected`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-binary-width.declared-width.0008` | `cas.T-binary-width.declared-width.0008.s01` | define | CREATE TABLE t (b BINARY(256)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"errno": 1074} | {"errno": 1074, "message": "Column length too big for column 'b' (max = 255); use BLOB or TEXT instead", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1074, "Colum | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-binary-width.omitted-defaults-to-one | 省略长度的 BINARY 声明在 8.0.22 上可建表，列类型为 binary(1)，写入 'A' 后 OCTET_LENGTH 为 1。 | declared=BINARY（省略 M）；table=InnoDB DYNAMIC 单列无显式主键；sql_mode=实例默认 | `run.T-binary-width.20261215T024116Z.3105` | 1 | 4 | 观察 4、声明用途≠实际用途 4 | `cas.T-binary-width.declared-width.0001.s01`, `cas.T-binary-width.declared-width.0001.s02`, `cas.T-binary-width.declared-width.0001.s03` |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-binary-width.declared-width.0001 | observed | success | 省略长度时的行为没有独立依据，先记录观察 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-binary-width
python3 -m lab.mysql8022.run --package T-binary-width
python3 -m tools.compare_runs --package T-binary-width
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-binary-width.20261213T123800Z.daff | 2026-12-13T12:38:01Z | 2026-12-13T12:38:02Z | 8 |
| run.T-binary-width.20261213T124507Z.b01b | 2026-12-13T12:45:09Z | 2026-12-13T12:45:10Z | 8 |
| run.T-binary-width.20261213T133221Z.5064 | 2026-12-13T13:32:23Z | 2026-12-13T13:32:23Z | 8 |
| run.T-binary-width.20261213T150917Z.0922 | 2026-12-13T15:09:18Z | 2026-12-13T15:09:19Z | 8 |
| run.T-binary-width.20261213T153835Z.287a | 2026-12-13T15:38:36Z | 2026-12-13T15:38:37Z | 8 |
| run.T-binary-width.20261213T153838Z.6456 | 2026-12-13T15:38:40Z | 2026-12-13T15:38:40Z | 8 |
| run.T-binary-width.20261214T035511Z.820f | 2026-12-14T03:55:13Z | 2026-12-14T03:55:13Z | 8 |
| run.T-binary-width.20261214T035514Z.d487 | 2026-12-14T03:55:16Z | 2026-12-14T03:55:17Z | 8 |
| run.T-binary-width.20261214T152652Z.43ea | 2026-12-14T15:26:54Z | 2026-12-14T15:26:54Z | 8 |
| run.T-binary-width.20261214T152655Z.17ad | 2026-12-14T15:26:57Z | 2026-12-14T15:26:58Z | 8 |
| run.T-binary-width.20261215T024113Z.1006 | 2026-12-15T02:41:14Z | 2026-12-15T02:41:15Z | 8 |
| run.T-binary-width.20261215T024116Z.3105 | 2026-12-15T02:41:18Z | 2026-12-15T02:41:19Z | 8 |
