# W02A · MySQL 8.0.22 DDL 全量用法

W02A 只做 MySQL 8.0.22 的 47 个 DDL 主题（15.1 全部 53 个节点 + 23 个跨节依赖）。以 W01R2 只读为起点；新内容全部文档级（`documented_manual`），无 DB 执行、无行为升级、不复制手册/HELP 正文。旧版、W00/W01/W01R1/W01R2/R6 全部只读。

## 数据

- `data/topics.jsonl` — 47 个主题；稳定 ID=W00 entry ID；名称/别名与 tasks/W00 一致；`kind`（statement 38 / form 4 / clause 4 / concept 1）；`branch_ids`、`syntax_nodes`、`navigation_nodes`、`excluded_nodes`、`environment_limited`、`help_ids`。
- `data/branches.jsonl` — **411** 条子用法/选项分支；每条含 ID（`<entry>#<key>`）、choice、模板、前置条件、依赖、互斥、值域、可重复性/顺序、环境、版本、源节点/章节、核实等级（`documented_manual`）、`behavior_refs=[]`。
- `data/nodes.jsonl` — **76** 节点：53 个 15.1 节点（`ddl_15_1`）+ 23 个跨节节点（`cross_ref`）；role 分 `primary/concept/index/navigation/example/note/side_effect/environment_limited/version_excluded/cross_dependency`，含 `syntax_authority`、`later_mentions`、来源。
- `data/syntax-choices.jsonl` — 411 条源语法选择→分支去向/覆盖/版本排除。
- `data/uncovered.jsonl` — 12 项明确未拆/委托（列类型目录、分区定义细目、查询/复合语句/NDB/引擎属性/FEDERATED/SRS WKT/实例内部/少见表选项/标识符/权限矩阵）。
- `data/corrections.jsonl` — 14 条相对 W00/W01R2 的纠错/版本/导航差异（函数两义、不可见列 vs 索引、GIPK、AUTOEXTEND_SIZE、RELOAD KEYRING、IF NOT EXISTS、NDB 8.0.27/30/41、别名、示例/NDB 归位）。
- `logs/` — build/verify/negative/commands/clean-verify/file-sha256、W00 verify/UI/frozen/census。

## 关键判定

- **函数两义**：`CREATE FUNCTION` 拆 `15.1-CREATE-FUNCTION-STORED`（HELP 512；语法权威 `15.1.17 create-procedure`）与 `15.1-CREATE-FUNCTION-LOADABLE`（HELP 617；权威 `15.7.4.1 create-function-loadable`）。`DROP FUNCTION` 拆 stored（HELP 525；权威 `15.1.29 drop-procedure`）与 loadable（HELP 618；权威 `15.7.4.2 drop-function-loadable`）。`15.1.14`、`15.1.26` role=`navigation`、`syntax_authority=false`，保留旧链接只作导航；`15.7.4.2` 只作 loadable 权威，不把 W01R2 历史 stored 候选当存储语法。
- **后版本排除（14 分支）**：不可见列 `CREATE TABLE ... VISIBLE/INVISIBLE` 与 `ALTER COLUMN SET VISIBLE/INVISIBLE` 8.0.23；GIPK 8.0.30；`AUTOEXTEND_SIZE`（CREATE TABLE/CREATE TABLESPACE/ALTER TABLESPACE）8.0.23；`ALTER INSTANCE RELOAD KEYRING` 8.0.24；`CREATE PROCEDURE/FUNCTION IF NOT EXISTS`、`CREATE TRIGGER IF NOT EXISTS` 8.0.29；NDB `BLOB_INLINE_SIZE` 8.0.30、`ALTER TABLE` NDB copy check 8.0.27。保留为 `status=version_excluded`、`introduced`，不进入 8.0.22 可用结论。
- **不可见索引 vs 不可见列**：`CREATE INDEX ... INVISIBLE`、`ALTER TABLE ... ALTER INDEX ... INVISIBLE` 在 8.0.22 可用（supported）；不可见列 8.0.23+（excluded）。
- **版本/环境**：NDB 日志文件组/表空间/注释、FEDERATED server、事件调度器、密钥环/TLS、plugin_dir、SUPER 等以 `environment`/`preconditions` 明确标注；19 个主题含环境受限分支（122 条）。
- **CREATE TABLE 52 分支**：定义/LIKE/(LIKE)/临时表/AS SELECT/TABLE/VALUES/IGNORE|REPLACE/列属性/索引/主键/唯一/全文/空间/外键/CHECK/生成列/表选项/分区/NDB 注释/排除项；**ALTER TABLE 40 分支**：列、索引、约束、表选项、改名、字符集、算法/锁、分区、生成列、NDB/排除项；**ALTER TABLE PARTITION 16 分支**：增删/丢弃/导入/截断/合并/重组/交换/分析/检查/优化/重建/修复/移除/重分区/顺序。其余 DROP/ALTER/CREATE/RENAME/TRUNCATE/VIEW/TRIGGER/EVENT/TABLESPACE/SERVER/SRS 各自独立，不以两大模板代替。

## 用法

```sh
python3 -B breadth-work/w02a/tools/lookup_w02a.py --statement 'CREATE TABLE'
python3 -B breadth-work/w02a/tools/lookup_w02a.py --statement 'ALTER TABLE'
python3 -B breadth-work/w02a/tools/lookup_w02a.py --name 'CREATE FUNCTION'
python3 -B breadth-work/w02a/tools/lookup_w02a.py --name 'DROP FUNCTION'
python3 -B breadth-work/w02a/tools/lookup_w02a.py --name 'CREATE SCHEMA'
python3 -B breadth-work/w02a/tools/lookup_w02a.py --name TRUNCATE
python3 -B breadth-work/w02a/tools/lookup_w02a.py --branch '15.1-CREATE-TABLE#as-select'
python3 -B breadth-work/w02a/tools/lookup_w02a.py --section 15.1.20.10
python3 -B breadth-work/w02a/tools/lookup_w02a.py --node create-function
python3 -B breadth-work/w02a/tools/lookup_w02a.py --clause ALGORITHM
python3 -B breadth-work/w02a/tools/lookup_w02a.py --option AUTOEXTEND_SIZE
python3 -B breadth-work/w02a/tools/lookup_w02a.py --status version_excluded
python3 -B breadth-work/w02a/tools/lookup_w02a.py --environment ndb
python3 -B breadth-work/w02a/tools/lookup_w02a.py --name NOT_A_REAL_DDL
python3 -B breadth-work/w02a/tools/verify_w02a.py
python3 -B breadth-work/w02a/tools/negative_w02a.py
```

默认不截断：`--statement/--name/--id` 返回主题及全部 `branches`；未知返回 `unknown=true`；`--status`/`--environment` 过滤；`--branch` 按 ID；`--section`/`--node` 按来源。
