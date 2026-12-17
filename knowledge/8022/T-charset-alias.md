# T-charset-alias · utf8、utf8mb3 和 utf8mb4 原名映射

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：对照三组字符集名称和对应的 general_ci 名称，保留用户拼写
- **对照**：按名称独立尝试列声明、指定排序规则和元数据查询，另以非别名字符集作对照
- **观察**：分别取 SHOW CREATE TABLE、列字符集、排序规则、CHARSET 值及诊断，建立 8.0.22 别名表
- **排除**：不预设 8.0.30 之后的输出规范，不合并 utf8mb4

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-charset-alias.charset-name | 字符集名称拼写 | none | 4 | `latin1`, `utf8`, `utf8mb3`, `utf8mb4` | 列声明中用户书写的字符集名 |
| fac.T-charset-alias.collation-name | 排序规则名称拼写 | none | 5 | `latin1-swedish-ci`, `none`, `utf8-general-ci`, `utf8mb3-general-ci`, `utf8mb4-general-ci` | 列声明中用户书写的排序规则名 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.observer-function | 观察函数 | none | 5 | `hex` | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-charset-alias.charset-warnings | 列声明中书写 CHARACTER SET utf8 产生警告 3719（ER_DEPRECATED_UTF8_ALIAS），书写 CHARACTER SET utf8mb3 产生警告 1287（ER_WARN_DEPRECATED_SYNTAX）。 | declared=VARCHAR(4) CHARACTER SET utf8 / VARCHAR(4) CHARACTER SET utf8mb3；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-charset-alias.20261215T024126Z.680e` | 2 | 2 | 支持 2 | `cas.T-charset-alias.charset-name.0001.s01`, `cas.T-charset-alias.charset-name.0002.s01` |
| clm.T-charset-alias.collation-alias | 书写 COLLATE utf8mb3_general_ci 时，建表被接受，information_schema.COLUMNS 报告该列排序规则为 utf8_general_ci；utf8mb3_ 前缀被映射为 utf8_。 | declared=VARCHAR(4) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-charset-alias.20261215T024126Z.680e` | 1 | 2 | 支持 2 | `cas.T-charset-alias.collation-name.0006.s01`, `cas.T-charset-alias.collation-name.0006.s04` |
| clm.T-charset-alias.collation-warnings | 显式指定 COLLATE utf8_general_ci 或 COLLATE utf8mb3_general_ci 时，列声明产生警告 3778（ER_WARN_DEPRECATED_UTF8MB3_COLLATION）。 | declared=VARCHAR(4) CHARACTER SET utf8 COLLATE utf8_general_ci / VARCHAR(4) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-charset-alias.20261215T024126Z.680e` | 2 | 2 | 支持 2 | `cas.T-charset-alias.collation-name.0005.s01`, `cas.T-charset-alias.collation-name.0006.s01` |
| clm.T-charset-alias.metadata-has-no-utf8mb3 | information_schema.CHARACTER_SETS 中没有 utf8mb3 条目（按 utf8/utf8mb3/utf8mb4/latin1 过滤后只返回 latin1、utf8、utf8mb4）；COLLATIONS 中没有 utf8mb3_ 前缀的排序规则（计数为 0）。 | query=information_schema.CHARACTER_SETS / COLLATIONS；target=8.0.22 实例 | `run.T-charset-alias.20261215T024126Z.680e` | 1 | 2 | 支持 2 | `cas.T-charset-alias.metadata-query.0009.s01`, `cas.T-charset-alias.metadata-query.0009.s02` |
| clm.T-charset-alias.utf8mb3-is-input-alias | 在 8.0.22 上书写 CHARACTER SET utf8mb3 时，建表被接受，information_schema.COLUMNS 报告该列的字符集与排序规则为 utf8 与 utf8_general_ci；utf8 是规范名，utf8mb3 只是输入别名。 | declared=VARCHAR(4) CHARACTER SET utf8mb3；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-charset-alias.20261215T024126Z.680e` | 1 | 2 | 支持 2 | `cas.T-charset-alias.charset-name.0002.s01`, `cas.T-charset-alias.charset-name.0002.s04` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-charset-alias.charset-warnings`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-charset-alias.charset-name.0001` | `cas.T-charset-alias.charset-name.0001.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"warning_subset": [3719]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3719, "'utf8' is currently an alias for the character set UTF8MB3, but will be an alias  | match | 支持 |
| `cas.T-charset-alias.charset-name.0002` | `cas.T-charset-alias.charset-name.0002.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8mb3) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"warning_subset": [1287]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1287, "'utf8mb3' is deprecated and will be removed in a future release. Please use utf8m | match | 支持 |

#### `clm.T-charset-alias.collation-alias`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-charset-alias.collation-name.0006` | `cas.T-charset-alias.collation-name.0006.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"warning_subset": [3778]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1287, "'utf8mb3' is deprecated and will be removed in a future release. Please use utf8m | match | 支持 |
| `cas.T-charset-alias.collation-name.0006` | `cas.T-charset-alias.collation-name.0006.s04` | observe | SELECT CHARACTER_SET_NAME, COLLATION_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME | {"rows": [[{"t": "str", "v": "utf8"}, {"t": "str", "v": "utf8_general_ci"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "utf8"}, {"t": "str", "v": "utf8_general_ci"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-charset-alias.collation-warnings`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-charset-alias.collation-name.0005` | `cas.T-charset-alias.collation-name.0005.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8 COLLATE utf8_general_ci) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"warning_subset": [3778]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3719, "'utf8' is currently an alias for the character set UTF8MB3, but will be an alias  | match | 支持 |
| `cas.T-charset-alias.collation-name.0006` | `cas.T-charset-alias.collation-name.0006.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"warning_subset": [3778]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1287, "'utf8mb3' is deprecated and will be removed in a future release. Please use utf8m | match | 支持 |

#### `clm.T-charset-alias.metadata-has-no-utf8mb3`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-charset-alias.metadata-query.0009` | `cas.T-charset-alias.metadata-query.0009.s01` | read | SELECT CHARACTER_SET_NAME FROM information_schema.CHARACTER_SETS WHERE CHARACTER_SET_NAME IN ('utf8','utf8mb3','utf8mb4' | {"rows": [[{"t": "str", "v": "latin1"}], [{"t": "str", "v": "utf8"}], [{"t": "str", "v": "utf8mb4"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "latin1"}], [{"t": "str", "v": "utf8"}], [{"t": "str", "v": "utf8mb4"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-charset-alias.metadata-query.0009` | `cas.T-charset-alias.metadata-query.0009.s02` | read | SELECT COUNT(*) FROM information_schema.COLLATIONS WHERE COLLATION_NAME LIKE 'utf8mb3%' | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-charset-alias.utf8mb3-is-input-alias`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-charset-alias.charset-name.0002` | `cas.T-charset-alias.charset-name.0002.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8mb3) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"warning_subset": [1287]} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1287, "'utf8mb3' is deprecated and will be removed in a future release. Please use utf8m | match | 支持 |
| `cas.T-charset-alias.charset-name.0002` | `cas.T-charset-alias.charset-name.0002.s04` | observe | SELECT CHARACTER_SET_NAME, COLLATION_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME | {"rows": [[{"t": "str", "v": "utf8"}, {"t": "str", "v": "utf8_general_ci"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "utf8"}, {"t": "str", "v": "utf8_general_ci"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-charset-alias.charset-no-warnings | 列声明中书写 CHARACTER SET utf8mb4 或 latin1 时，s01 建表成功且实测诊断为空（未出现 3719/1287 警告）；判据只断言 errno=0，未断言警告缺失，故仅记观察。 | declared=VARCHAR(4) CHARACTER SET utf8mb4 / VARCHAR(4) CHARACTER SET latin1；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-charset-alias.20261215T024126Z.680e` | 2 | 2 | 支持 2 | `cas.T-charset-alias.charset-name.0003.s01`, `cas.T-charset-alias.charset-name.0004.s01` |
| clm.T-charset-alias.collation-no-warnings | 列声明中显式指定 COLLATE utf8mb4_general_ci 或 latin1_swedish_ci 时，s01 建表成功且实测诊断为空（未出现 3778 警告）；判据只断言 errno=0，未断言警告缺失，故仅记观察。 | declared=VARCHAR(4) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci / VARCHAR(4) CHARACTER SET latin1 COLLATE latin1_swedish_ci；table=InnoDB ROW_FORMAT=DYNAMIC 单列；sql_mode=实例默认 | `run.T-charset-alias.20261215T024126Z.680e` | 2 | 2 | 支持 2 | `cas.T-charset-alias.collation-name.0007.s01`, `cas.T-charset-alias.collation-name.0008.s01` |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

#### `clm.T-charset-alias.charset-no-warnings`

| 实际用途 | 声明用途 | 归档桶 | 用例 | 步骤 | 阶段 | SQL | 实际返回 | 判定 | 独立判据 | 是否已执行 |
|---|---|---|---|---|---|---|---|---|---|---|
| 支持 | 支持 | evidence | `cas.T-charset-alias.charset-name.0003` | `cas.T-charset-alias.charset-name.0003.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8mb4) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |
| 支持 | 支持 | evidence | `cas.T-charset-alias.charset-name.0004` | `cas.T-charset-alias.charset-name.0004.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |

#### `clm.T-charset-alias.collation-no-warnings`

| 实际用途 | 声明用途 | 归档桶 | 用例 | 步骤 | 阶段 | SQL | 实际返回 | 判定 | 独立判据 | 是否已执行 |
|---|---|---|---|---|---|---|---|---|---|---|
| 支持 | 支持 | evidence | `cas.T-charset-alias.collation-name.0007` | `cas.T-charset-alias.collation-name.0007.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci) ENGINE=InnoDB ROW_FORMAT=DYNAMI | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |
| 支持 | 支持 | evidence | `cas.T-charset-alias.collation-name.0008` | `cas.T-charset-alias.collation-name.0008.s01` | define | CREATE TABLE t (b VARCHAR(4) CHARACTER SET latin1 COLLATE latin1_swedish_ci) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 步骤级 | 是 |

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-charset-alias
python3 -m lab.mysql8022.run --package T-charset-alias
python3 -m tools.compare_runs --package T-charset-alias
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-charset-alias.20261213T123806Z.9b2c | 2026-12-13T12:38:08Z | 2026-12-13T12:38:09Z | 9 |
| run.T-charset-alias.20261213T124514Z.2981 | 2026-12-13T12:45:16Z | 2026-12-13T12:45:16Z | 9 |
| run.T-charset-alias.20261213T133224Z.ecf9 | 2026-12-13T13:32:26Z | 2026-12-13T13:32:27Z | 9 |
| run.T-charset-alias.20261213T150920Z.f5dc | 2026-12-13T15:09:22Z | 2026-12-13T15:09:22Z | 9 |
| run.T-charset-alias.20261213T153845Z.ad6d | 2026-12-13T15:38:46Z | 2026-12-13T15:38:47Z | 9 |
| run.T-charset-alias.20261213T153848Z.e590 | 2026-12-13T15:38:50Z | 2026-12-13T15:38:50Z | 9 |
| run.T-charset-alias.20261214T035521Z.435e | 2026-12-14T03:55:22Z | 2026-12-14T03:55:23Z | 9 |
| run.T-charset-alias.20261214T035524Z.6802 | 2026-12-14T03:55:26Z | 2026-12-14T03:55:26Z | 9 |
| run.T-charset-alias.20261214T152702Z.7636 | 2026-12-14T15:27:04Z | 2026-12-14T15:27:04Z | 9 |
| run.T-charset-alias.20261214T152705Z.6f86 | 2026-12-14T15:27:07Z | 2026-12-14T15:27:08Z | 9 |
| run.T-charset-alias.20261215T024123Z.181b | 2026-12-15T02:41:25Z | 2026-12-15T02:41:25Z | 9 |
| run.T-charset-alias.20261215T024126Z.680e | 2026-12-15T02:41:28Z | 2026-12-15T02:41:29Z | 9 |
