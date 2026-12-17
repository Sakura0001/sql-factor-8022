# T-value-empty · NULL、空串和零字节的身份

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：用允许 NULL 的 VARBINARY(8) 保存单个值，固定列宽和会话模式
- **对照**：逐行写 NULL、''、X''、X'00'、'0'、0；保留每种输入语法
- **观察**：对照 IS NULL、字节数、HEX 和空串等值比较，核对 SQL NULL 未被客户端映射为空串
- **排除**：只建基础样本，不推断其他列类型的隐式转换

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-value-empty.input-syntax | 写入语法 | none | 6 | `digit-text`, `empty-hex`*, `empty-string`*, `integer-zero`, `null-literal`*, `zero-byte-hex`* | VARBINARY(8) 单列写入时使用的字面量语法 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.column-type | 列类型与声明 | none | 6 | `varbinary-8` | 单列或生成列目标列的声明 |
| fac.shared.input-value | 写入值 | byte | 12 | `digit-text`, `empty`, `integer-zero`, `null`, `zero-byte` | 写入列或表达式位置的单个值 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-value-empty.all-samples | 六个样本同表保存时，逐行身份与顺序稳定：id=1 为 NULL，id=2/3 为零长度，id=4 为 0x00，id=5/6 为文本 '0'。 | table=InnoDB DYNAMIC，id 主键 + VARBINARY(8) NULL；inputs=(1, NULL)、(2, '')、(3, X'')、(4, X'00')、(5, '0')、(6, 0)；sql_mode=实例默认 | `run.T-value-empty.20261215T024843Z.0551` | 1 | 2 | 支持 2 | `cas.T-value-empty.all-samples.0007.s02`, `cas.T-value-empty.all-samples.0007.s03` |
| clm.T-value-empty.identity | 在可空的 VARBINARY(8) 列中，SQL NULL、零长度字节串与单字节 0x00 可以通过 IS NULL、OCTET_LENGTH、HEX 与空串等值比较相互区分；回读结果中 SQL NULL 以 null 类型返回，不被映射为空串。 | column_type=VARBINARY(8) NULL；sql_mode=实例默认；table=InnoDB DYNAMIC 单列；inputs=NULL、''、X''、X'00'、'0'、0（逐例单值写入） | `run.T-value-empty.20261215T024843Z.0551` | 6 | 12 | 支持 12 | `cas.T-value-empty.single-value.0001.s02`, `cas.T-value-empty.single-value.0001.s03`, `cas.T-value-empty.single-value.0002.s02` |
| clm.T-value-empty.integer-zero | 整数 0 写入 VARBINARY(8) 后按文本保存：OCTET_LENGTH 为 1、HEX 为 30、与空串不等值。 | input_syntax=0；column_type=VARBINARY(8) NULL；table=InnoDB DYNAMIC 单列；sql_mode=实例默认 | `run.T-value-empty.20261215T024843Z.0551` | 1 | 2 | 支持 2 | `cas.T-value-empty.single-value.0006.s02`, `cas.T-value-empty.single-value.0006.s03` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-value-empty.all-samples`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-value-empty.all-samples.0007` | `cas.T-value-empty.all-samples.0007.s02` | write | INSERT INTO t VALUES (1, NULL), (2, ''), (3, X''), (4, X'00'), (5, '0'), (6, 0) | {} | {"errno": 0, "message": null, "affected": 6, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.all-samples.0007` | `cas.T-value-empty.all-samples.0007.s03` | read | SELECT id, b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t ORDER BY id | {"rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}], [{"t": "int", "v": 2}, {"t": "int", "v": 0}, {"t": "int", " | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}], [{"t": "int", "v": 2}, {"t": "int", "v": 0}, {"t": " | match | 支持 |

#### `clm.T-value-empty.identity`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-value-empty.single-value.0001` | `cas.T-value-empty.single-value.0001.s02` | write | INSERT INTO t VALUES (NULL) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0001` | `cas.T-value-empty.single-value.0001.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t | {"rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}, {"t": "null"}, {"t": "null"}, {"t": "null"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0002` | `cas.T-value-empty.single-value.0002.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0002` | `cas.T-value-empty.single-value.0002.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "str", "v": ""}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "str", "v": ""}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0003` | `cas.T-value-empty.single-value.0003.s02` | write | INSERT INTO t VALUES (X'') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0003` | `cas.T-value-empty.single-value.0003.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "str", "v": ""}, {"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "str", "v": ""}, {"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0004` | `cas.T-value-empty.single-value.0004.s02` | write | INSERT INTO t VALUES (X'00') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0004` | `cas.T-value-empty.single-value.0004.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "00"}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "00"}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0005` | `cas.T-value-empty.single-value.0005.s02` | write | INSERT INTO t VALUES ('0') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0005` | `cas.T-value-empty.single-value.0005.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "30"}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "30"}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0006` | `cas.T-value-empty.single-value.0006.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0006` | `cas.T-value-empty.single-value.0006.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "30"}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "30"}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-value-empty.integer-zero`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-value-empty.single-value.0006` | `cas.T-value-empty.single-value.0006.s02` | write | INSERT INTO t VALUES (0) | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-value-empty.single-value.0006` | `cas.T-value-empty.single-value.0006.s03` | read | SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t | {"rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "30"}, {"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}, {"t": "int", "v": 1}, {"t": "str", "v": "30"}, {"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

- 无

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-value-empty
python3 -m lab.mysql8022.run --package T-value-empty
python3 -m tools.compare_runs --package T-value-empty
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-value-empty.20261213T123753Z.0502 | 2026-12-13T12:37:54Z | 2026-12-13T12:37:55Z | 7 |
| run.T-value-empty.20261213T124501Z.1b8f | 2026-12-13T12:45:02Z | 2026-12-13T12:45:03Z | 7 |
| run.T-value-empty.20261213T133432Z.4b1b | 2026-12-13T13:34:34Z | 2026-12-13T13:34:35Z | 7 |
| run.T-value-empty.20261213T151144Z.f4d5 | 2026-12-13T15:11:46Z | 2026-12-13T15:11:46Z | 7 |
| run.T-value-empty.20261213T154554Z.4025 | 2026-12-13T15:45:55Z | 2026-12-13T15:45:56Z | 7 |
| run.T-value-empty.20261213T154557Z.8acf | 2026-12-13T15:45:58Z | 2026-12-13T15:45:59Z | 7 |
| run.T-value-empty.20261214T060759Z.6c85 | 2026-12-14T06:08:01Z | 2026-12-14T06:08:02Z | 7 |
| run.T-value-empty.20261214T060803Z.3ee2 | 2026-12-14T06:08:04Z | 2026-12-14T06:08:05Z | 7 |
| run.T-value-empty.20261214T153415Z.da4f | 2026-12-14T15:34:16Z | 2026-12-14T15:34:17Z | 7 |
| run.T-value-empty.20261214T153418Z.2d1a | 2026-12-14T15:34:20Z | 2026-12-14T15:34:20Z | 7 |
| run.T-value-empty.20261215T024840Z.edd7 | 2026-12-15T02:48:41Z | 2026-12-15T02:48:42Z | 7 |
| run.T-value-empty.20261215T024843Z.0551 | 2026-12-15T02:48:45Z | 2026-12-15T02:48:45Z | 7 |
