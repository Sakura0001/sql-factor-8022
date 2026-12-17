# 模型使用说明（MySQL 8.0.22 · R6 首周基础版）

## 1. 先看什么

- `python3 -B lookup.py <名称|ID|别名>`：默认精确命中条目；`--search` 查中文因子/关键词；`--category` 过滤分类。
- `--branches`：返回条目的全部分支（含 `form/subject/preconditions/setup/action/observe/status/citation/claim_review/evidence`）。
- `--proof`：返回旧 `sample_steps`（93 个基础样例，单独标注）和 `evidence`（深化实测）。
  - `evidence.steps[]` 是扁平步骤，字段包括 `branch_id/run/seq`、原始 `step`（SQL/errno/warnings/rows/expect_*）、`role/proves/review`，以及 **`is_criterion`**、**`is_target`**。
  - `is_criterion=true` 只表示：该分支 `citation=behavior`、此步在 `claim_review.criteria_steps` 中、且有显式 `expect_errno/expect_rows` 并匹配。历史失败、前置、对照和候选分支不会成为有效判据。
  - `evidence.branches[]` 是紧凑入口：每个分支的 `claim_review`（`target_facts` / `target_steps` / `criteria_steps` / `basis` / `reviewed` / `source`）。先读这里，再下钻步骤。
- `--branch ID#B序号`、`--run <路径|run_id>`、`--seq`、`--status`、`--citation`、`--step-limit/--step-offset` 可组合；过滤同时作用于条目、`detail.branches`、证据和分页。无匹配会返回明确空结果与 `filter/note`。
- `--run` 与 `--seq`：顶层 `referenced_by` 是返回页各步分支的并集，`referenced_by_by_seq` 是按步映射；`factor_refs`/`factor_refs_by_seq` 单列事实级判据或观察，不混入分支引用。
- `--factor` 支持 `--citation`（按 `fact_citation` 过滤，如 `--factor all --citation behavior` 返回 22 行、`observed` 返回 19 行）和 `--proof`；单查不匹配 ID 返回明确空结果。其余与 `--factor` 不适用组合会返回 `error/unsupported`，不会静默忽略。
- 分级含义：`behavior` 的 claim 目标事实有显式判据，可作为行为结论；`observed` 只有执行观察；`pending` 待核，不得当行为结论；`candidate` 未执行；`restricted` 仅在受限条件记录。整条 branch 为 behavior 不等于该分支 `observe` 中的每一句都已验证，必须看 `target_facts` 与 `criteria_steps`。`claim_review.source=rule` 的自动条目只证明所列 SQL 在记录条件下的执行结果，不外推为通用语法结论；见 `output/r5/rule-auto-branches.tsv`。

## 2. 查询例子

### 类型：BINARY(4) 补齐与比较

```sh
python3 -B lookup.py BINARY --branches --proof --citation behavior --step-limit 200
python3 -B lookup.py --branch 13-BINARY#B1 --proof --step-limit 200
```

- 语法变化：`BINARY[(M)]`、`CHAR BYTE`、`CHARACTER SET binary`；输入 `X'41'`、`'a '`、`'a\0'`、`X'41424344'`、NULL。
- 适用条件：InnoDB、默认严格 sql_mode；读字节用 `HEX/OCTET_LENGTH`，比较按实际存储字节，短字面量不自动右补。
- 可引用结果（claim_review.target_facts）：BINARY(4) 的 `61000000` 对 `'a\0\0'` 为 0、对 `'a\0\0\0'` 为 1、NULL 比较为 NULL；判据见 `evidence.steps` 中 `is_criterion=true` 的步骤（R1/A 独立复测 #8/#9/#10 等）。
- 未测项/限制：唯一前缀索引冲突、生成列表达式/索引/分区组合、分区键、`max_allowed_packet` 等见 `detail.branches[].unknown` 与 `omissions`。
- 二进制因子速查表：`output/r4/binary-varbinary-factors.tsv`。注意 `branch_citation` 与 `fact_citation` 分开；事实级行为必须看 `criteria_refs`（同对象、同条件、同读回的显式判据）。原 8 个 behavior 行的差异见 `output/r4/binary-factor-differences.tsv`。按 `factor_id` 短查询：`python3 -B lookup.py --factor B01`（或 `--factor all`），默认返回条件、SQL、结果、`fact_citation`、`criteria_refs` 和原始判据步骤；加 `--proof` 展开观察步骤。过滤示例：`python3 -B lookup.py --factor all --citation behavior`（22 条事实）、`--factor V02 --citation behavior`（明确空结果）。

### 字符集与排序规则：按名双向查询

```sh
python3 -B lookup.py gbk --search
python3 -B lookup.py gbk_chinese_ci --search
python3 -B lookup.py gb18030 --search
```

- 完整库存：`output/r5/charset-collation-inventory.json`（41 个字符集、272 个排序规则）、`output/r5/charsets.tsv`、`output/r5/collations.tsv`。每项含默认排序规则、MAXLEN、ID、PAD_ATTRIBUTE、原始证据路径/步骤、R5 独立运行步骤。
- 分类清单：`python3 -B lookup.py --category 字符集 --limit 100` 返回 41 个字符集；`--category 排序规则 --limit 100` 返回 272 个排序规则（分页看 count/next）。
- 按名检索和 ID 回查：`gbk --search`、`charset:gbk`、`gbk --category 字符集` 指向同一字符集记录；`collation:gbk_chinese_ci`、`gbk_chinese_ci --category 排序规则` 指向同一排序规则记录。41 个字符集和 272 个排序规则的名称/ID 均已验证；未知名称/ID 返回 0。精确条目名优先（如 `BINARY --branches --proof --limit 1` 首项为 `13-BINARY`，另保留 `charset:binary`/`collation:binary` 并带 `kind`）。排序规则记录内含所属字符集、ID、是否默认、Compiled、Sortlen、PAD_ATTRIBUTE 与原始步骤。
- 状态分开：`enumerable`（可枚举）、`column_usable`（可定义列）、`connection_usable`（可 `SET NAMES`）、`insert_ok`（ASCII 值实际写入并读回）。当前 41/41 可枚举、可定义列并成功写入；`ucs2/utf16/utf16le/utf32` 4 个 `SET NAMES` 返回 1231，列写入仍成功。
- 排序规则存在不等于比较语义已验证；272 个排序规则目前只有清单/元数据，未逐个验证排序/比较。
- 特殊对照见 `output/r5/charset-boundaries.tsv`：utf8mb4 4 字节 emoji、utf8 3 字节中文与 4 字节拒绝 1366、gbk 2 字节中文与 emoji 1366、gb18030 4 字节 emoji `9439FC36`、latin1 的 `é`/`€` 映射 E9/80、binary 列的 `varbinary` 元数据与 C3A9 字节读回。

### DDL：ALTER TABLE 加列/改列

```sh
python3 -B lookup.py "ALTER TABLE" --branches --proof --citation behavior --step-limit 100
```

- 语法变化：`ADD COLUMN`、`FIRST/AFTER`、`MODIFY/CHANGE/RENAME COLUMN`、`ADD INDEX`、`ALGORITHM/LOCK` 等；负例包括重复列 1060、DROP 不存在列 1091。
- 适用条件：InnoDB、原表存在；DISCARD/IMPORT TABLESPACE、NDB/FEDERATED 不在常规范围。
- 可引用结果：分支 `15.1-ALTER-TABLE#B1` 等 `target_facts` + `criteria_steps`；例如 R1 `repl-alter-table-columns.json` 的显式 errno/rows 步骤。`ADD COLUMN` 首次添加成功、重复列名 1060 的条件已写在 claim facts；SQL 文本相同但对象状态不同，不能只看 SQL。
- 未测项：`unknown`/`omissions` 中的并发 MDL、特殊引擎/表空间文件闭环。

### DML：INSERT 默认值、自增与 ODKU

```sh
python3 -B lookup.py INSERT --branches --proof --citation behavior --step-limit 100
python3 -B lookup.py "INSERT ON DUPLICATE KEY UPDATE" --branches --proof --citation behavior --step-limit 100
```

- 语法变化：`INSERT VALUES/SET/SELECT/IGNORE/ODKU`、`DEFAULT`、生成列、`LAST_INSERT_ID()`。
- 适用条件：InnoDB、默认严格 sql_mode；ODKU 依赖主键/唯一键冲突；生成列不可显式赋值。
- 可引用结果：查询 ODKU 条目会返回 `15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B1..B14`；具体结果步骤例如 `work/evidence/R2/dml-rest/r2-insert-odku.json#5`（冲突时 `v=v+1`）与 `work/evidence/R2/dml-rest/r2-insert-odku.json#6`（读回 `[[1,11],[2,20]]`，显式 expect_rows）。先看 `evidence.branches[].claim_review.target_facts`，再核对 `is_criterion=true`。
- 未测项：`CLIENT_FOUND_ROWS`、批量包大小、触发器交互等。

### 版本排除：EXCEPT / INTERSECT

```sh
python3 -B lookup.py EXCEPT --proof
python3 -B lookup.py INTERSECT --proof
```

- `items` 为空；`excluded[]` 中 `introduced` 为 8.0.31，旧 samples 的解析错误码为 1064。它们不是 8.0.22 可用语法，也不能作为 behavior 引用。
- 其他版本排除见 `output/delivery-exclusions.tsv` 与 `output/excluded.jsonl`。

### 候选/环境受限：ALTER LOGFILE GROUP

```sh
python3 -B lookup.py "ALTER LOGFILE GROUP" --branches --proof
```

- 返回条目但 evidence 为空；分支 `citation=candidate`、`unknown` 说明依赖 NDB Cluster Disk Data；本轮没有执行受限操作。不能把“未报错/名称存在”当作支持。

## 3. 覆盖缺口与版本说明

- `output/r5/coverage-by-entry.tsv`：258 个条目的 behavior/pending/observed/restricted/candidate 计数与 omissions。
- `output/r5/coverage-gaps.tsv`：125 个当前没有 behavior 分支的条目（按目录/分类）；管理 70、复合语句 20、DDL 11、复制 10、事务与锁 8、工具 4、预处理 2。
- `output/r5/coverage-by-category.tsv`：分类覆盖汇总。当前类型 37/37、DML 42/42、DDL 36/47 有至少一个 behavior 分支；这只是“有条目例子”，不代表所有参数组合都已验证。
- `output/r5/ddl-gaps.tsv`：现有 11 个无 behavior DDL 的 8.0.22 用法、主要变化、前置、实测边界或未测原因。
- 手工 `manual` 链接只是官方章节线索，不是测试结果；覆盖以 `behavior` 分支及其 `claim_review.criteria_steps` 为准。
- 25 个同 SQL 多返回码分支的逐项复核见 `output/r5/ambiguous-review.tsv`；其中 7 个自动表述补了条件、实际结果和判据，未机械改级。
- R6 快速命令：`python3 -B lookup.py --run work/evidence/A/binary.json --seq 10`（分支引用仅 B1/B2）、`python3 -B lookup.py --run work/evidence/R4/binary/binary-facts.json --seq 5`（分支引用空、`factor_refs` 含 B01）、`python3 -B lookup.py --factor V08b`、`python3 -B lookup.py gbk`、`python3 -B lookup.py "INSERT ON DUPLICATE KEY UPDATE" --branches --proof --citation behavior --step-limit 100`。
- R3/R4 场景：`output/r3/scenarios.json`（S1–S12）、`output/r3/retrieval-scenarios.tsv/.md`；R4 在 `output/r4/inputs/r3-scenarios-snapshot.json` 上重放到 `work/evidence/R4/replay/`。注意 R4 重放 spec 使用 `connect.autocommit=False`，而 R3 原 runner 使用 `True`；结果一致但会话条件不同，不能称为完全相同执行环境。不要重跑写死 R3 封存路径的旧 `tools/r3_scenario_runner.py`。
