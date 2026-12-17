# O-gen-index-pilot · 二进制生成列普通二级索引四格试点

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：固定空表 b VARBINARY(4)、g BINARY(4) AS (b)，仅改变存储方式和建索引路径
- **对照**：VIRTUAL、STORED 各对照建表时 KEY i(g) 与建表后 ALTER ADD INDEX；成功后写 A 再改 B
- **观察**：逐格核对 STATISTICS、HEX(g)、新旧谓词匹配行，拒绝时核对失败阶段和残留定义
- **排除**：只用普通完整单列二级索引；不含已有数据、唯一性和是否选用索引

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.O-gen-index-pilot.index-path | 建索引路径 | none | 2 | `alter`, `create` | 建表时 KEY i(g) 或建表后 ALTER ADD INDEX |
| fac.O-gen-index-pilot.storage | 生成列存储方式 | none | 2 | `stored`, `virtual` | g BINARY(4) AS (b) 的存储方式 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-type | 列类型与声明 | none | 6 | `varbinary-4` | 单列或生成列目标列的声明 |
| fac.shared.input-value | 写入值 | byte | 12 | `letter-a` | 写入列或表达式位置的单个值 |
| fac.shared.observer-function | 观察函数 | none | 5 | `hex` | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.O-gen-index-pilot.four-cells | g BINARY(4) GENERATED ALWAYS AS (b) 在 VIRTUAL/STORED × 建表内 KEY i(g)/建表后 ALTER ADD INDEX 四格中均可建立普通单列二级索引（建表与建索引步骤 errno=0，STATISTICS 记录 i(g) 且 NON_UNIQUE=1）；写入 'A' 后改为 'B'，HEX(g) 由 41000000 变为 42000000；新谓词 g = X'42000000' 命中 1 行、旧谓词 g = X'41000000' 命中 0 行。 | table=空表 InnoDB DYNAMIC；b=VARBINARY(4)；g=BINARY(4) GENERATED ALWAYS AS (b)；index=普通完整单列二级索引 i(g)；storage=VIRTUAL / STORED；index_path=建表内 KEY i(g) / 建表后 ALTER TABLE t ADD INDEX i(g)；sql_mode=实例默认 | `run.O-gen-index-pilot.20261215T024016Z.81e5` | 4 | 34 | 支持 34 | `cas.O-gen-index-pilot.index-stored-alter.0004.s01`, `cas.O-gen-index-pilot.index-stored-alter.0004.s02`, `cas.O-gen-index-pilot.index-stored-alter.0004.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.O-gen-index-pilot.four-cells`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s02` | define | ALTER TABLE t ADD INDEX i(g) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s03` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s04` | read | SELECT HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s05` | write | UPDATE t SET b = 'B' | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s06` | read | SELECT HEX(g) FROM t | {"rows": [[{"t": "str", "v": "42000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "42000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s07` | read | SELECT COUNT(*) FROM t WHERE g = X'42000000' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s08` | read | SELECT COUNT(*) FROM t WHERE g = X'41000000' | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-alter.0004` | `cas.O-gen-index-pilot.index-stored-alter.0004.s09` | observe | SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_ | {"rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) STORED, KEY i(g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) STORED, KEY i(g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s03` | read | SELECT HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s04` | write | UPDATE t SET b = 'B' | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s05` | read | SELECT HEX(g) FROM t | {"rows": [[{"t": "str", "v": "42000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "42000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s06` | read | SELECT COUNT(*) FROM t WHERE g = X'42000000' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s07` | read | SELECT COUNT(*) FROM t WHERE g = X'41000000' | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-stored-create.0003` | `cas.O-gen-index-pilot.index-stored-create.0003.s08` | observe | SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_ | {"rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s02` | define | ALTER TABLE t ADD INDEX i(g) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s03` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s04` | read | SELECT HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s05` | write | UPDATE t SET b = 'B' | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s06` | read | SELECT HEX(g) FROM t | {"rows": [[{"t": "str", "v": "42000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "42000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s07` | read | SELECT COUNT(*) FROM t WHERE g = X'42000000' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s08` | read | SELECT COUNT(*) FROM t WHERE g = X'41000000' | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-alter.0002` | `cas.O-gen-index-pilot.index-virtual-alter.0002.s09` | observe | SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_ | {"rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL, KEY i(g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s01` | define | CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL, KEY i(g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s03` | read | SELECT HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s04` | write | UPDATE t SET b = 'B' | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s05` | read | SELECT HEX(g) FROM t | {"rows": [[{"t": "str", "v": "42000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "42000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s06` | read | SELECT COUNT(*) FROM t WHERE g = X'42000000' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s07` | read | SELECT COUNT(*) FROM t WHERE g = X'41000000' | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-gen-index-pilot.index-virtual-create.0001` | `cas.O-gen-index-pilot.index-virtual-create.0001.s08` | observe | SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_ | {"rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "i"}, {"t": "str", "v": "g"}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

- 无

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package O-gen-index-pilot
python3 -m lab.mysql8022.run --package O-gen-index-pilot
python3 -m tools.compare_runs --package O-gen-index-pilot
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.O-gen-index-pilot.20261213T123857Z.d7cb | 2026-12-13T12:38:59Z | 2026-12-13T12:39:00Z | 4 |
| run.O-gen-index-pilot.20261213T124533Z.e6da | 2026-12-13T12:45:35Z | 2026-12-13T12:45:36Z | 4 |
| run.O-gen-index-pilot.20261213T133201Z.e67c | 2026-12-13T13:32:03Z | 2026-12-13T13:32:03Z | 4 |
| run.O-gen-index-pilot.20261213T150857Z.f700 | 2026-12-13T15:08:58Z | 2026-12-13T15:08:59Z | 4 |
| run.O-gen-index-pilot.20261213T153735Z.92f5 | 2026-12-13T15:37:37Z | 2026-12-13T15:37:37Z | 4 |
| run.O-gen-index-pilot.20261213T153738Z.ca3b | 2026-12-13T15:37:40Z | 2026-12-13T15:37:41Z | 4 |
| run.O-gen-index-pilot.20261214T033142Z.4604 | 2026-12-14T03:31:44Z | 2026-12-14T03:31:44Z | 4 |
| run.O-gen-index-pilot.20261214T033145Z.1d97 | 2026-12-14T03:31:47Z | 2026-12-14T03:31:48Z | 4 |
| run.O-gen-index-pilot.20261214T152219Z.7da5 | 2026-12-14T15:22:21Z | 2026-12-14T15:22:22Z | 4 |
| run.O-gen-index-pilot.20261214T152223Z.3c49 | 2026-12-14T15:22:24Z | 2026-12-14T15:22:25Z | 4 |
| run.O-gen-index-pilot.20261214T152551Z.b094 | 2026-12-14T15:25:53Z | 2026-12-14T15:25:54Z | 4 |
| run.O-gen-index-pilot.20261214T152555Z.7a00 | 2026-12-14T15:25:56Z | 2026-12-14T15:25:57Z | 4 |
| run.O-gen-index-pilot.20261215T024013Z.7963 | 2026-12-15T02:40:14Z | 2026-12-15T02:40:15Z | 4 |
| run.O-gen-index-pilot.20261215T024016Z.81e5 | 2026-12-15T02:40:17Z | 2026-12-15T02:40:18Z | 4 |
