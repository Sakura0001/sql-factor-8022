# T-charset-inventory · 目标实例字符集与排序规则全量清单

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：只认 MySQL 8.0.22 实例，记录构建及会话，独立抽取两类元数据
- **对照**：读取 CHARACTER_SETS、COLLATIONS 并用 SHOW CHARACTER SET 和 SHOW COLLATION 对照，保留原名与排序规则 ID
- **观察**：检查名称唯一性、MAXLEN、默认关系、PAD_ATTRIBUTE、编译状态和未配对项，输出实际分母
- **排除**：不使用 8.0.45 的名称、数量或弃用信息兜底

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-charset-inventory.invariant | 清单不变式 | none | 5 | `collation-charset-exists`, `default-collation-exists`, `no-unpaired`, `show-matches-is`, `unique-names` | 对目标实例清单成立的结构性约束 |
| fac.T-charset-inventory.metadata-source | 元数据来源 | none | 2 | `information-schema`, `show-statement` | 读取字符集/排序规则清单的来源 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-charset-inventory.invariants | 8.0.22 实例清单满足：字符集与排序规则名称唯一（COUNT(*) = COUNT(DISTINCT …) 均为 1）；每个字符集的默认排序规则存在于 COLLATIONS 且标记为默认（两项计数均为 0）；每个排序规则所属字符集存在于 CHARACTER_SETS（计数为 0）；不存在没有排序规则的字符集（计数为 0）。 | source=information_schema.CHARACTER_SETS / COLLATIONS；target=8.0.22；sql_mode=实例默认 | `run.T-charset-inventory.20261215T024136Z.c8bb` | 4 | 6 | 支持 6 | `cas.T-charset-inventory.collation-charset-exists.0003.s01`, `cas.T-charset-inventory.default-collation-exists.0002.s01`, `cas.T-charset-inventory.default-collation-exists.0002.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-charset-inventory.invariants`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-charset-inventory.collation-charset-exists.0003` | `cas.T-charset-inventory.collation-charset-exists.0003.s01` | read | SELECT COUNT(*) FROM information_schema.COLLATIONS c LEFT JOIN information_schema.CHARACTER_SETS cs ON cs.CHARACTER_SET_ | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-charset-inventory.default-collation-exists.0002` | `cas.T-charset-inventory.default-collation-exists.0002.s01` | read | SELECT COUNT(*) FROM information_schema.CHARACTER_SETS cs LEFT JOIN information_schema.COLLATIONS c ON c.COLLATION_NAME  | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-charset-inventory.default-collation-exists.0002` | `cas.T-charset-inventory.default-collation-exists.0002.s02` | read | SELECT COUNT(*) FROM information_schema.CHARACTER_SETS cs JOIN information_schema.COLLATIONS c ON c.COLLATION_NAME = cs. | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-charset-inventory.no-unpaired.0005` | `cas.T-charset-inventory.no-unpaired.0005.s01` | read | SELECT COUNT(*) FROM information_schema.CHARACTER_SETS cs WHERE NOT EXISTS (SELECT 1 FROM information_schema.COLLATIONS  | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-charset-inventory.unique-names.0001` | `cas.T-charset-inventory.unique-names.0001.s01` | read | SELECT COUNT(*) = COUNT(DISTINCT CHARACTER_SET_NAME) FROM information_schema.CHARACTER_SETS | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-charset-inventory.unique-names.0001` | `cas.T-charset-inventory.unique-names.0001.s02` | read | SELECT COUNT(*) = COUNT(DISTINCT COLLATION_NAME) FROM information_schema.COLLATIONS | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-charset-inventory.scale | 8.0.22 目标实例的清单规模：information_schema.CHARACTER_SETS 清单 41 行、information_schema.COLLATIONS 清单 272 行（由所引用步骤返回的行数计得，步骤本身无独立判据）；8.0.45 历史快照为 41 与 286，属版本差异。 | source=information_schema.CHARACTER_SETS / COLLATIONS；target=8.0.22 | `run.T-charset-inventory.20261215T024136Z.c8bb` | 2 | 4 | 观察 4、声明用途≠实际用途 4 | `cas.T-charset-inventory.show-matches-is.0004.s02`, `cas.T-charset-inventory.show-matches-is.0004.s03`, `cas.T-charset-inventory.show-matches-is.0004.s04` |
| clm.T-charset-inventory.show-vs-is | SHOW CHARACTER SET / SHOW COLLATION 与 information_schema 的名称清单已分别记录，尚未实现逐项相等的派生检查。 | source=SHOW 语句与 information_schema；target=8.0.22 | `run.T-charset-inventory.20261215T024136Z.c8bb` | 1 | 4 | 观察 4、声明用途≠实际用途 4 | `cas.T-charset-inventory.show-matches-is.0004.s01`, `cas.T-charset-inventory.show-matches-is.0004.s02`, `cas.T-charset-inventory.show-matches-is.0004.s03` |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-charset-inventory.show-matches-is.0004 | observed | success | 主步骤没有独立判据，仅记录实际表现 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-charset-inventory
python3 -m lab.mysql8022.run --package T-charset-inventory
python3 -m tools.compare_runs --package T-charset-inventory
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-charset-inventory.20261213T123810Z.e2e5 | 2026-12-13T12:38:11Z | 2026-12-13T12:38:12Z | 5 |
| run.T-charset-inventory.20261213T124517Z.70ba | 2026-12-13T12:45:19Z | 2026-12-13T12:45:20Z | 5 |
| run.T-charset-inventory.20261213T133228Z.7936 | 2026-12-13T13:32:29Z | 2026-12-13T13:32:30Z | 5 |
| run.T-charset-inventory.20261213T150923Z.95cc | 2026-12-13T15:09:25Z | 2026-12-13T15:09:26Z | 5 |
| run.T-charset-inventory.20261213T153855Z.7019 | 2026-12-13T15:38:56Z | 2026-12-13T15:38:57Z | 5 |
| run.T-charset-inventory.20261213T153858Z.acfb | 2026-12-13T15:38:59Z | 2026-12-13T15:39:00Z | 5 |
| run.T-charset-inventory.20261214T035531Z.a177 | 2026-12-14T03:55:32Z | 2026-12-14T03:55:33Z | 5 |
| run.T-charset-inventory.20261214T035534Z.2d07 | 2026-12-14T03:55:36Z | 2026-12-14T03:55:36Z | 5 |
| run.T-charset-inventory.20261214T152712Z.db12 | 2026-12-14T15:27:14Z | 2026-12-14T15:27:14Z | 5 |
| run.T-charset-inventory.20261214T152715Z.2e15 | 2026-12-14T15:27:17Z | 2026-12-14T15:27:18Z | 5 |
| run.T-charset-inventory.20261215T024133Z.8d50 | 2026-12-15T02:41:35Z | 2026-12-15T02:41:35Z | 5 |
| run.T-charset-inventory.20261215T024136Z.c8bb | 2026-12-15T02:41:38Z | 2026-12-15T02:41:39Z | 5 |
