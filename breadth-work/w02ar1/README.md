# W02AR1 · MySQL 8.0.22 DDL 全量用法（返修）

W02AR1 保留 47 个 DDL 主题，修复 W02A 复核错误，独立枚举源语法选择，补互斥/顺序/默认值，强化查询与校验。全部内容仍为文档级；无 DB 执行、无行为升级、不复制手册/HELP 正文。旧版与证据只读。

## 数据与工具

- `data/topics.jsonl` 47；`branches.jsonl` **431**；`nodes.jsonl` **76**（15.1 53 + 跨节 23）。
- `data/source-choices.jsonl` / `syntax-choices.jsonl`：**104** 条独立源语法选择（HELP/Info token→多分支、共享、排除、忽略、引擎拒绝、内部或缺口），**不是**按分支自复制；`branches` 431 与 source choices 104 分母独立。
- `data/uncovered.jsonl` 12 项明确未拆/委托；`data/corrections.jsonl` 16 条纠正/版本/导航/语义差异。
- 工具：`spec.py`（分支规格）、`source_spec.py`（独立源选择清单）、`build_w02a.py`、`lookup_w02a.py`、`verify_w02a.py`、`negative_w02a.py`、`run_checks.py`、`clean_check.py`。
- 日志：build/verify/negative/commands/clean-verify/file-sha256、W00 verify/UI/frozen/census。

## W02AR1 主要修正

- **ALTER EVENT DEFINER**：`ALTER DEFINER = CURRENT_USER EVENT ...`，DEFINER 位于 ALTER 与 EVENT 之间；修复旧模板。
- **ALTER FUNCTION/PROCEDURE**：删除 `[NOT] DETERMINISTIC` 分支（HELP 498/501 不含）；CREATE 的确定性仍保留。
- **CREATE/ALTER EVENT**：创建/修改仅需 EVENT 权限；不再把事件调度器当作创建环境要求；调度器只影响事件执行。
- **ALTER TABLE VALIDATION**：删除独立 `ALTER TABLE t WITH VALIDATION`；改为虚拟生成列 `ADD/CHANGE/MODIFY` 上下文（默认 WITHOUT），分区 `EXCHANGE ... WITH/WITHOUT VALIDATION` 单列，CHECK 强制用 ENFORCED。
- **INSTANT**：单列 `ALGORITHM=INSTANT`，默认/仅允许 `LOCK=DEFAULT`，与 `LOCK` 分支互斥并注明 NDB 不支持。
- **CREATE TABLESPACE**：`ENGINE=NDB` 必须带 `USE LOGFILE GROUP`（`engine-ndb`）；InnoDB 分支用 `ENGINE=InnoDB`。`AUTOEXTEND_SIZE` 区分：CREATE TABLE / ALTER TABLESPACE 为 8.0.23+ 排除；CREATE TABLESPACE 的 NDB 子句在 8.0.22 可解析（`parsed_ignored`），InnoDB 效果 8.0.23+ 排除。
- **外键**：`SET DEFAULT` 标为 `engine_rejected`（解析器识别但 InnoDB/NDB 拒绝）；`MATCH` 标为 `parsed_ignored` 且与 ON DELETE/UPDATE 冲突（使用 MATCH 会使动作被忽略）；`NO ACTION` 为默认并等同 RESTRICT；补 `ON UPDATE RESTRICT/NO ACTION`。
- **补漏语法**：`CREATE TABLE` 增 `COLUMN_FORMAT`、`STORAGE`、`CONNECTION`、`PASSWORD`（unused）、`START TRANSACTION`（internal）、`TABLESPACE ... STORAGE`、`LINEAR`/`SUBPARTITION`/`MAXVALUE`/分区定义选项；`CREATE INDEX` 增 `SECONDARY_ENGINE_ATTRIBUTE`；`ALTER TABLE PARTITION` 增 `LINEAR`/`SUBPARTITION`/`MAXVALUE`；事件 `DISABLE ON SLAVE` 可按值查。
- **约束元数据**：`conflicts` 22、`order` 12、`default` 25 非空；`preconditions` 按语句/对象自动具体化，去掉旧泛化权限提示；显式 `options` 支持按值/同义写法查询。
- **查询**：`--section` 只相等或编号+点后代；`--status/--environment/--version` 对实际分支取交集并同时过滤嵌套；`--node` 只返回 source_node 命中分支，导航节点 branches=0；`--name` 精确（`CREA` 不再误中），`--search` 子串；`--option` 仅匹配语法字段（choice/name/key/options/values）；`--expand` 递归展开语法子主题（去重防环，保留路径；仅语法子关系）；`--statement/--name` 默认展开全部 branches。
- **校验**：源选择 token 必须存在于声明 HELP/Info；模板语义、冲突/依赖引用与 as-select 依赖语义、source_node 合法、节点反向挂接、导航不作为可执行来源；不固定 431/14 或固定源选择数。

## 用法

```sh
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --statement 'CREATE TABLE' --expand
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --name 'CREATE FUNCTION'
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --section 15.1.2
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --section 15.1.20.10 --full
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --node create-function
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --status version_excluded
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --environment ndb
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --version 8.0.29
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --option 'WITHOUT VALIDATION'
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --option 'DISABLE ON SLAVE'
python3 -B breadth-work/w02ar1/tools/lookup_w02a.py --search CREA
python3 -B breadth-work/w02ar1/tools/verify_w02a.py
python3 -B breadth-work/w02ar1/tools/negative_w02a.py
```

`--expand` 输出 `expanded`（子主题 id/name/path/branch_count/branches），`children` 为直接语法子主题 ID；不把普通参考（DML/视图/权限）当子语法。
