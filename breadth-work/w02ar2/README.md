# W02AR2 · MySQL 8.0.22 DDL 广度返修

保留 47 个 DDL 主题；修复全层过滤、来源对账、ALTER TABLE 逗号/锁、临时表分区、外键 NO ACTION 引擎差异；新增 4 项漏检反例。全部文档级，无 DB 执行/行为升级，无手册/HELP 正文。

## 数据与工具

- `data/topics.jsonl` 47；`branches.jsonl` 431；`nodes.jsonl` 76（15.1 53 + 跨节 23）；`source-choices.jsonl`/`syntax-choices.jsonl` **147** = 104 条原始 clause-level 源选择 + 43 条 topic-family fallback（逐主题覆盖此前无来源的 28 主题/219 分支；fallback 仅把剩余分支按 HELP/Info 主题名与 source_node 归档，不冒称逐 token 枚举，剩余粒度缺口见 `uncovered`/交接）。
- `uncovered.jsonl` 12；`corrections.jsonl` 16；`logs/` 含 build/verify/negative/commands/clean-verify/file-sha256、W00 verify/UI/frozen/census。
- 工具 `spec.py`、`source_spec.py`、`build_w02a.py`、`lookup_w02a.py`、`verify_w02a.py`、`negative_w02a.py`、`run_checks.py`、`clean_check.py`。

## W02AR2 修复

1. **全层过滤**：`--full` 不再自动混入未过滤 `expanded`；`--statement/--name/--id/--branch/--section/--node/--option` 与 `--status/--environment/--version` 组合时对所有命中层（topics/branches/expanded/children/计数）应用同一谓词。
   - `--status version_excluded --full` → 14 分支；`--section 15.1.20.10 --full` / `--node invisible-columns --full` → 各 2 分支（均 excluded）；`--statement 'CREATE TABLE' --status version_excluded --expand` → 4；`--id 15.1-CREATE-TABLE --status version_excluded` → 4；`--branch '15.1-CREATE-TABLE#base' --status version_excluded` → 空交集 `empty=true`；`--statement 'ALTER TABLE' --option ALGORITHM` → 2 分支；`--version 8.0.29 --full` → 4；`--environment ndb --full` → 32 条全 ndb；`--status version_excluded --environment ndb` → 3 交集。
   - 空交集明确 `empty=true`；不兼容定位器（如 `--id`+`--section`、`--section`+`--node`）exit 2 并报 `incompatible selectors`。
   - `--expand` 只递归语法 `children`，过滤后为空则省略；去重防环、保留 path。
2. **来源对账**：104 条 primary 选择 + 43 条 topic-family fallback，覆盖 47 主题、431 分支（无未解释差集）；source token 仍须在声明 HELP/Info 正文；fallback 明确 `fallback=true` 与理由。
3. **内容纠正**：
   - `ALTER-TABLE#algorithm/#lock/#algorithm-instant` 模板补逗号（`ALGORITHM=INPLACE, ADD INDEX`、`LOCK=NONE, ADD INDEX`、`ALGORITHM=INSTANT, ADD COLUMN`）；`#validation-generated-*` 改 `ADD/CHANGE/MODIFY ... VIRTUAL, WITH/WITHOUT VALIDATION`；`#partition-option-order` 改无逗号 `ADD COLUMN c2 INT PARTITION BY ...`，并区分独立分区子句与 alter_option。
   - `INSTANT` 不再笼统冲突 `#lock`：`conflicts=[]`、`default=LOCK=DEFAULT`、note 仅禁止 NONE/SHARED/EXCLUSIVE；`#lock` 同步。
   - `CREATE-TEMPORARY-TABLE#partition` 改 `status=unsupported`（partitioning-limitations：临时表不能分区），保留语法写法与依据。
   - FK `#on-delete-restrict/#on-update-restrict`：InnoDB NO ACTION=RESTRICT 立即；NDB 手册 deferred 与 treated-as-RESTRICT 两种表述冲突，8.0.22 目标补丁未另证，NDB 检查时机标 unknown/待核实；`engine_semantics` 字段记录。
4. **反例**：原 10 例保留；新增 `delete_choice`（同步删两 choices 表 `create-table.forms`）、`mislink`（挂到真实 `15.1-DROP-VIEW#drop-one`）、`template_other`（`CREATE-TABLE#like` 模板 `SELECT 1`）、`wrong_dep_other`（like 依赖 `15.1-DROP-VIEW`）。**14/14** 拒绝，`CREATE VIEW` 对照正常。

## 用法

```sh
python3 -B breadth-work/w02ar2/tools/lookup_w02a.py --status version_excluded --full
python3 -B breadth-work/w02ar2/tools/lookup_w02a.py --section 15.1.20.10 --full
python3 -B breadth-work/w02ar2/tools/lookup_w02a.py --node invisible-columns --full
python3 -B breadth-work/w02ar2/tools/lookup_w02a.py --statement 'CREATE TABLE' --status version_excluded --expand
python3 -B breadth-work/w02ar2/tools/lookup_w02a.py --id 15.1-CREATE-TABLE --status version_excluded
python3 -B breadth-work/w02ar2/tools/lookup_w02a.py --branch '15.1-CREATE-TABLE#base' --status version_excluded
python3 -B breadth-work/w02ar2/tools/lookup_w02a.py --statement 'ALTER TABLE' --option ALGORITHM
python3 -B breadth-work/w02ar2/tools/verify_w02a.py
python3 -B breadth-work/w02ar2/tools/negative_w02a.py
```
