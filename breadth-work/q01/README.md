# Q01：MySQL 8.0.22 速查入口修正候选

**任务标记**　`SQL8022-CORE-Q01-d801a8a82ecc`

本目录只读引用本机数据，交付**可直接审查合入**的候选实现、共用修正数据、离线自测和合入说明；**未联网、未运行 SQL/数据库、未改原文件、未提交推送**。原 `breadth-8022/`、`docs/sql-8022/`、`reviews/`、证据与旧稿保持只读。

## 1. 交付布局（合入目标为 `breadth-8022/`）

| 本目录文件 | 合入目标 | 作用 |
|---|---|---|
| `corrections.json` | 审阅/归档（可放 `breadth-8022/data/` 或保留为源） | **唯一共用修正源**：5 个内容替换、17 条别名映射、221 条模块映射 |
| `sync_corrections.py` | 工具（按需） | 从 `corrections.json` 生成离线页 JS 与合入用 JSON 副本，并校验 17/12、DDL 47/DML 17/DQL 25 |
| `breadth-8022/data/q01-corrections.json` | `breadth-8022/data/q01-corrections.json` | 合入后 CLI 读取的共用数据副本（与源逐字节同源生成） |
| `breadth-8022/local/q01-corrections.js` | `breadth-8022/local/q01-corrections.js` | 离线页读取的 JS 包装（同一源生成；`local/` 被 `.gitignore` 忽略，合入/迁移时随页一起复制） |
| `breadth-8022/lookup.py` | `breadth-8022/lookup.py` | 候选 CLI：读时应用修正层；新增 `--module`；保留 `--category` |
| `breadth-8022/ui.js` | `breadth-8022/ui.js` | 候选离线页：同一修正层；新增模块筛选；保留原有搜索/渲染/同名消歧 |
| `breadth-8022/index.html` | `breadth-8022/index.html` | 新增 `<select id="module">` 与 `local/q01-corrections.js` 脚本 |
| `breadth-8022/verify.py` | `breadth-8022/verify.py` | 适配修正层：原始 `local/catalog.js` 与原始 catalog 对比，路由/别名用修正后条目校验 |
| `selftest.py` | 审阅/回归工具 | CLI + 网页 DOM + 1043 ID/证据等级/引用不变 + 临时重建保留修正 |
| `selftest_web.js` | 审阅/回归工具 | 离线 DOM 替身；20 个样本 + 旧 9 个渲染例 + 同名消歧 |

合入命令（审查通过后执行；本任务未执行）：

```sh
cp -R breadth-work/q01/breadth-8022/. breadth-8022/
# 如需重新生成 data/local 原始件，可运行原 build.py；q01-corrections.* 不会被覆盖
python3 -B breadth-8022/tools/build.py
python3 -B breadth-8022/verify.py
node breadth-8022/tools/test-ui.js
python3 -B breadth-work/q01/selftest.py
```

说明：原 `verify.py` 用 `index()`（修正后）与 `local/catalog.js`（原始）逐条相等比较；引入修正层后需合入本候选 `verify.py`，改为“原始 catalog ↔ 原始 local JS 相等、路由/别名用修正后条目校验”。`build.py` 不需要改：修正层在**读/渲染时**应用，重建原始 `data/`、`local/` 不会覆盖 `q01-corrections.json` / `q01-corrections.js`。

## 2. 共用修正层（保留原始证据与版本出处）

原始 `breadth-8022/data/catalog.jsonl`、`local/catalog.js` 和 `data/sections.jsonl` **不改**。`lookup.py` 与 `ui.js` 在读取/渲染时按稳定 ID 应用 `corrections.json`；因此：

- 1043 个 ID 不增不减；kind/category/name/verification 不变；分支 `branch_id`/`citation` 不变；
- 原始证据等级（如 `prepare_only`、`branch_specific` 等）与历史引用原样保留；
- 重建 `build.py` 后原始数据恢复 W00 文案，但修正层仍在，查询/网页仍得到修正结果（自测临时重建验证）；
- 未把修正写回原 catalog/旧稿，也未把阅读版全文复制进速查数据；只存 5 处短替换与检索/模块映射。

### 2.1 五处内容冲突（以 `docs/sql-8022` 阅读版为准）

| 稳定 ID | 字段/旧文案 | 修正后（摘要） | 阅读版依据 | 20 样本 |
|---|---|---|---|---|
| `15.1-CREATE-TABLE` | `limits`/`version_limits`/`options`/`factors` 等：`列数上限 4096、分区上限 1024`；`用户自定义分区上限 1024（含子分区）` 等 | 服务器列数上限 **4096**，InnoDB **1017** 列，行大小上限 65535 字节；**非 NDB 单表分区上限 8192（含子分区）**；NDB 另按版本/节点 | `docs/sql-8022/ddl/15.1-CREATE-TABLE.md` | `分区上限 1024` 旧文案消失，`非 NDB 单表分区上限 8192` 出现 |
| `15.2-UPDATE` | `form`：`t [[AS] a] [PARTITION (p)]` | `t [PARTITION (p)] [[AS] a]`（PARTITION 在别名前） | `docs/sql-8022/dml/15.2-UPDATE.md` | `[[AS] a] [PARTITION (p)]` 消失，`[PARTITION (p)] [[AS] a]` 出现 |
| `15.2-UPDATE-MULTI-TABLE` | `form`：`t1 [[AS] a] [PARTITION (p)]` | `t1 [PARTITION (p)] [[AS] a]` | `docs/sql-8022/dml/15.2-UPDATE-MULTI-TABLE.md` | 同上 |
| `15.2-SELECT-WINDOW` | `options`：`默认 RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | 省略帧时：**窗口内无 ORDER BY 则覆盖整个分区**；有 ORDER BY 时为 RANGE 分区起点到当前行最后一个同值行 | `docs/sql-8022/dml/15.2-SELECT-WINDOW.md` | 旧默认帧文案消失，新句出现 |
| `15.2-IN-SUBQUERY` | `limits`/`factors`：`NOT IN 恒为空集` | 固定单列右集含 NULL：标量 NOT IN 命中为 FALSE、未命中 UNKNOWN，唯一 WHERE 条件不保留行；空集即使左值 NULL 也为 TRUE；**行构造另判**；保留 LIMIT/TABLE/多行 VALUES 边界 | `docs/sql-8022/dml/15.2-IN-SUBQUERY.md` | `NOT IN 恒为空集` 消失，`行构造另判` 出现 |

替换以**精确 old→new 字符串**递归作用于该 ID 的条目（含 options/factors/branches 的显示文本；不含 `id/name/kind/category/verification/citation` 的判据值）。CREATE TABLE 的“列注释 1024 字符”等合法 1024 不误替换。

### 2.2 W01R2 的 12 个检索词、17 条映射

`corrections.json` 的 `alias_mappings` 逐条来自 `breadth-work/w01r2/data/corrections.jsonl` 的 `alias_add` 记录（**12 个不同检索词、17 条映射**），在精确查询中把词追加到对应稳定 ID 的 `aliases`；不新建条目：

- `BLOB DATA TYPE` → `13-BLOB`
- `XA` → 6 项：`15.3-XA-COMMIT`、`15.3-XA-END`、`15.3-XA-PREPARE`、`15.3-XA-RECOVER`、`15.3-XA-ROLLBACK`、`15.3-XA-START`
- `COUNT DISTINCT`、`COUNT(DISTINCT)` → `fn.COUNT`（2 条）
- `ASSIGN-EQUAL` → `op.operator_assign-equal.=`；`ASSIGN-VALUE` → `op.operator_assign-value.:=`
- `BETWEEN AND` → `op.operator_between.BETWEEN ... AND ...`；`NOT BETWEEN` → `op.operator_not-between.NOT BETWEEN ... AND ...`
- `BINARY OPERATOR` → `op.operator_binary.BINARY`；`CASE OPERATOR` → `op.operator_case.CASE`
- `- BINARY` → `op.operator_minus.-`；`- UNARY` → `op.operator_unary-minus.-`

**同名消歧保留**：仅追加别名，不改 `name/kind`；`lookup.py INSERT` 仍返回 function+statement，`DATE` 仍 function+type，`SET` 仍 statement+type，`JSON_TABLE` 仅 function；`XA` 精确命中 6 项（均为 XA 语句）。`--kind`、`--category`、`--module` 可继续组合。

### 2.3 模块筛选与旧分类兼容

`modules` 为 221 个 statement ID 到阅读模块的映射（来自 `docs/sql-8022/index.jsonl` 的 `module` 字段；与 W00 statement ID 集合完全一致）：

| 模块 | 数量 | 说明 |
|---|---:|---|
| `DDL` | 47 | 建表/改表/索引/视图/例程/表空间等 |
| `DML` | 17 | **写**：CALL/DO/INSERT/DELETE/UPDATE/REPLACE/LOAD/IMPORT/HANDLER 等 |
| `DQL` | 25 | **读**：SELECT/JOIN/子查询/WINDOW/UNION/WITH/VALUES 等 |
| 事务与锁 / 复制 / 预处理 / 复合语句 / 管理 / 工具 | 17 / 10 / 3 / 20 / 78 / 4 | 其余 statement 模块 |

CLI 新增 `--module`（值为阅读模块或标签，如 `DDL`、`DML`、`DQL`、`DML 写`、`DQL 读`；`--list --module DML`=17）。**旧 `--category` 完全保留**：`--category DML` 仍为 **42**（旧读+写分类），`--category DQL` 仍为 0，`--category DDL` 为 47；`--category` 与 `--module` 同时给时取交集。网页新增 `#module` 下拉（全部模块 / DDL / DML 写 / DQL 读 / 其余模块），在 catalog 分支过滤；manual/text/help 模式不受影响。

## 3. 离线自测（结果）

自测不联网、不运行 SQL/数据库；只读本机文件，重建测试在临时目录复制并软链 `official`/`sprint8022`/`exports`，结束删除临时目录。

```sh
python3 -B breadth-work/q01/selftest.py
```

实际结果（**PASS，exit 0**，摘要）：

```json
{"status":"PASS","cli_20":20,"web_20":{"web":"PASS","samples":20,"catalog":1043,"sameName":"ok"},"invariants":{"ids":1043,"modules":{"DDL":47,"DML":17,"DQL":25,"事务与锁":17,"复制":10,"预处理":3,"复合语句":20,"管理":78,"工具":4},"verification_unchanged":true,"citations_unchanged":true},"rebuild":{"cli_samples":20,"verify":{"routes":2669,"entries":1043,"branches":1646,"status":"PASS"},"web":{"web":"PASS","samples":20,"catalog":1043},"correction_artifacts_unchanged":true,"raw_old_text_retained":true}}
```

逐项覆盖：

- **20 个样本逐条**（`reviews/breadth-8022/gaps-20261225/queries.jsonl`）：12 个 exact_alias（含 XA 6 项、COUNT 2 词、运算符/别名）、3 个 module（DDL 47 / DML 17 / DQL 25，同时核对旧 --category DDL 47 / DML 42 / DQL 0）、5 个 content（旧文案不出现、阅读版新文案出现）。CLI 与网页各跑 20/20。
- **1043 个 ID 无增删**：原始 `catalog.jsonl` 与修正后 `index()` ID 集合完全一致（1043）；kind 统计函数 386、statement 221 等不变。
- **原证据等级不变**：逐条 `verification`、分支 `branch_id`/`citation` 与原始一致（`verification_unchanged:true`、`citations_unchanged:true`）；仅显示字段/别名/module 层变化。
- **重建后修正保留**：临时合入候选 + 运行 `tools/build.py` 后，原始 `data/catalog.jsonl` 仍保留 W00 旧文案（`raw_old_text_retained:true`），`data/q01-corrections.json` 与 `local/q01-corrections.js` 字节未变；随后 CLI 20 样本、候选 `verify.py`、网页 20 样本均 PASS。
- **原有渲染兼容**：`selftest_web.js` 重跑原 `tools/test-ui.js` 的 9 个渲染例（CREATE TABLE、VARBINARY、INSERT function/statement、manual、text、help、excluded、unknown）及 1043 全量渲染；合入后 `node breadth-8022/tools/test-ui.js` 也可运行（DOM 替身无 `#module` 时 UI 自动降级为无模块筛选）。
- **离线页共用源**：`selftest.py` 断言 `corrections.json` == `data/q01-corrections.json` == 解析后的 `local/q01-corrections.js`；web 与 CLI 均使用这组内容。

## 4. 合入边界与遗留

- **未执行合入/提交/推送**；`breadth-8022/` 原文件未被修改。候选 `breadth-8022/` 目录是待审 overlay，不是当前生效版本。
- 候选 `verify.py` 是合入必需项（原 `verify.py` 会因“修正后 index vs 原始 local JS”比较而失败）；`tools/test-ui.js` 原文件无需改（候选 ui.js 对缺失 `#module` 有降级），但正式合入后建议补一条模块筛选 DOM 断言。
- 若阅读版 `docs/sql-8022/index.jsonl` 的 module 或 W01R2 映射更新：改 `corrections.json` 后运行 `python3 -B breadth-work/q01/sync_corrections.py` 再跑自测；`modules` 当前为 221 个 statement 的快照，不自动跟随文档变化。
- 不新增 TRUE/FALSE 词条、不新增 ID、不扩写真实 HELP/手册正文、不修改原证据或版本排除；`queries.jsonl` 的 20 样本是本次静态回归，不替代人工语义复核。
- 未验证真实浏览器（仅 DOM 替身）；`file://` 直接打开 `index.html` 仍依赖 `local/` 文件与 `q01-corrections.js` 同目录加载；未启动服务器、未联网。
- 原 `lookup.py --full` 的 `official_8_0_series` 仍可能含后续版本手册章节，沿用既有规则；本修正只处理 5 处内容冲突、17 条别名、模块筛选，不重构全库。
