# MySQL 8.0.22 与 8.0.45 测试因子知识库

## 双版本测试因子

[覆盖审计与复跑结果](knowledge/sql-versions/README.md) · [8.0.45 新增与行为变化](knowledge/sql-versions/changes.md) · [8.0.22 目录](knowledge/sql-versions/8.0.22.jsonl) · [8.0.45 目录](knowledge/sql-versions/8.0.45.jsonl) · [逐步 SQL 与双端判据](knowledge/sql-versions/cases.jsonl)

**8.0.22** 的 244 个深度因子有 2,150 个取值，原计划直接绑定 2,146 个，剩余 4 个已独立补测。语句和类型的 1,646 个原分支中有 669 个具备行为级证据。[其余 977 个分支](knowledge/sql-versions/gaps.tsv)保留原等级。

**8.0.45 新增** 以 8.0.22 为比较基线。30 个新增因子中，27 个有执行用例，2 个只核对可加载函数注册与预编译，1 个需要 NDB。另列 10 个行为变化因子。只维护这两个目标版本。历史问题的版本号仅用于追溯。

```sh
python3 -B lookup.py versions --summary
python3 -B lookup.py versions --version 8.0.22 --kind factor
python3 -B lookup.py versions --version 8.0.45 --kind factor --new
python3 -B lookup.py versions --kind factor --changed
python3 -B lookup.py versions --kind case pair.invisible --full
python3 -B -m checks.sql_versions
```

## MySQL 8.0.22 至 8.0.41 历史问题

[开源问题触发场景简表](knowledge/mysql-history/bug-scenarios.tsv) · [逐单分析与范围](knowledge/mysql-history/README.md) · [离线检索页](knowledge/mysql-history/index.html) · [1,922 条逐单对照](knowledge/mysql-history/issues.tsv) · [组合因子](knowledge/mysql-history/cards.md) · [双轮差异与 SQL](knowledge/mysql-history/differences.md) · [并发与版本计划](knowledge/mysql-history/manual.md)

在仓库根目录执行 `python3 -B lookup.py history 106207` 可按编号查到原始条目、因子与用例。历史补充层独立记账，不改变下方封存结论。

## 封存基线

**以下封存结论仅适用于 MySQL 8.0.22。** 双版本复跑单独记账。

- **总目录**：[knowledge/8022/INDEX.md](knowledge/8022/INDEX.md)
- 主题知识文档 51 篇：`knowledge/8022/<主题>.md`（问题与范围、因子与取值、已验证结论、观察、分歧、缺口、复现）
- 汇总表：[因子总表](knowledge/8022/factors.md) · [结论总表](knowledge/8022/claims.md) · [缺口清单](knowledge/8022/gaps.md) · [证据索引](knowledge/8022/evidence.md)
- 机器可读汇总：[knowledge/8022/knowledge.json](knowledge/8022/knowledge.json)

当前覆盖：51 个主题、2219 个用例、627 次封存运行、1145 条结论（1032 verified、85 observed、28 conflict）；终态 2005 as_expected、210 observed、4 mismatch。

## SQL 组合测试

[在线 DDL 唯一键冲突计划 v1.1](reviews/breadth-8022/online-ddl-unique/v1.1/ddl-unique/PLAN.md) · [历史因子增补及判据](reviews/breadth-8022/online-ddl-unique/v1.1/ddl-unique/HISTORY.md) · [28 项新增 P0 操作卡](reviews/breadth-8022/online-ddl-unique/v1.1/ddl-unique/pack/first.md)

[数据库需求全量测试设计提示词](prompts/数据库需求全量测试设计.md) · [在线 DDL 唯一键冲突测试设计](reviews/breadth-8022/online-ddl-unique/README.md) · [89 个 DDL 变体与筛选结果](reviews/breadth-8022/online-ddl-unique/screen/paths.tsv)

[组合复测与差异报告](reviews/breadth-8022/combination-8022/README.md) · [离线查询](breadth-8022/index.html) · [逐步 SQL 与预期](docs/sql-8022/simple-cases/README.md) · [独立复跑包](reviews/breadth-8022/combination-8022/mysql-8022-combinations.zip)

从 GitHub 下载后，可直接阅读用例或解压独立复跑包，按包内说明离线校验。浏览器查询页依赖本地生成的资源，详见[广度版的构建说明](breadth-8022/README.md#文件与复核)。

广度版已为 DDL、DML、DQL 的 89 个主题关联实测用例，包含 140 组参数组合。247 组独立回归与 VALUES 差异观察分别统计。上方深度库的封存结论保留原等级。

## 分区

| 区域 | 目录 | 说明 |
|---|---|---|
| 知识区 | `knowledge/`、`catalog/`、`plans/`、`evidence/`、`claims/`、`reviews/` | 知识本身：因子、计划、实测证据、结论、复核记录 |
| 工具区 | `lab/`、`tools/`、`build/` | 生成、验证与检索知识的程序；可重建，**不承载知识** |

工具区负责隔离实例执行、校验、发布和检索。双版本对照用 `tools/sql_versions/` 复核。原 8.0.22 封存库继续使用 `tools/render_knowledge.py`。

## 8.0.22 封存库查询（模型优先）

```sh
python3 -m tools.factor_index.build          # 由文件重建只读索引 build/kb-8022.sqlite
python3 lookup.py summary
python3 lookup.py coverage --factor-id fac.T-type-tinyint.deep-gen --limit 2 --json
python3 lookup.py evidence --claim-id clm.T-type-tinyint.deep-gen-default-write --json
python3 lookup.py resolve SUBSTRING
python3 lookup.py factors --package F-str-substring --role subject
python3 lookup.py claims --status verified --limit 5
python3 lookup.py gaps --package T-charset-pairs
python3 lookup.py evidence --case-id cas.T-value-empty.single-value.0001
```

证据计数包含关联反例，用例按 ID 去重，步骤数单列。`contrary_cases` 包括未能作为正向支持的观察，须连同结论状态和步骤判定阅读。查询默认使用各主题最新的完整运行。用 `evidence --run-id` 可追溯历史，`--step-id` 可定位单步。按结论查询时，步骤级结论只返回引用的步骤，用例级观察返回用例上下文。响应只列相关运行，跨构建时不使用第一行代表全部。用 `--limit` 和 `--offset` 翻页。
    
`coverage` 可按主题、因子、等级或用例找到实测与相关结论。返回的 `claim_ids` 包含观察与分歧，引用前须用 `claims --claim-id` 查状态与前提。未关联结论不等同于未执行。

本轮[审计记录](reviews/audit-8022-20261214/README.md)和[下一阶段交接](handoff/audit-8022-20261214.md)保存了复验范围与尚未覆盖的部分。

## 当前覆盖

| 主题 | 用例 | 终态 | 结论 |
|---|---:|---|---|
| F-str-substring | 291 | 291 as_expected | 11 verified |
| O-gen-index-pilot | 4 | 4 as_expected | 1 verified |
| O-gen-target | 18 | 18 as_expected | 2 verified |
| O-trigger-read-new-gen | 8 | 8 as_expected | 1 verified、1 conflict |
| S-prepare-context | 18 | 15 as_expected、1 observed、2 mismatch | 8 verified、1 observed、1 conflict |
| T-binary-padding | 18 | 18 as_expected | 3 verified |
| T-binary-varwidth | 26 | 12 as_expected、14 observed | 1 verified、3 observed |
| T-binary-width | 8 | 7 as_expected、1 observed | 2 verified、1 observed |
| T-charset-alias | 9 | 9 as_expected | 5 verified、2 observed |
| T-charset-inventory | 5 | 4 as_expected、1 observed | 1 verified、2 observed |
| T-charset-pairs | 280 | 279 as_expected、1 mismatch | 1 verified、1 observed、1 conflict |
| T-type-bigint | 43 | 36 as_expected、7 observed | 26 verified、1 observed |
| T-type-binary | 161 | 153 as_expected、8 observed | 133 verified、7 observed、10 conflict |
| T-type-bit | 39 | 35 as_expected、3 observed、1 mismatch | 24 verified、2 observed、1 conflict |
| T-type-blob | 27 | 24 as_expected、3 observed | 17 verified、1 observed |
| T-type-blob-m-mapping | 13 | 13 as_expected | 2 verified |
| T-type-char | 36 | 34 as_expected、2 observed | 20 verified、1 observed |
| T-type-date | 34 | 27 as_expected、7 observed | 19 verified、2 observed、1 conflict |
| T-type-datetime | 33 | 29 as_expected、4 observed | 22 verified、1 observed、1 conflict |
| T-type-decimal | 42 | 37 as_expected、5 observed | 20 verified、2 observed |
| T-type-double | 31 | 26 as_expected、5 observed | 19 verified、3 observed |
| T-type-enum | 34 | 31 as_expected、3 observed | 19 verified、1 observed |
| T-type-float | 31 | 26 as_expected、5 observed | 19 verified、3 observed |
| T-type-geometry | 25 | 20 as_expected、5 observed | 16 verified、1 observed |
| T-type-geometrycollection | 26 | 19 as_expected、7 observed | 15 verified、2 observed |
| T-type-int | 43 | 36 as_expected、7 observed | 26 verified、1 observed |
| T-type-json | 32 | 26 as_expected、6 observed | 16 verified、3 observed |
| T-type-linestring | 26 | 20 as_expected、6 observed | 16 verified、1 observed |
| T-type-longblob | 24 | 21 as_expected、3 observed | 16 verified、2 observed |
| T-type-longtext | 26 | 23 as_expected、3 observed | 17 verified、2 observed |
| T-type-mediumblob | 27 | 24 as_expected、3 observed | 17 verified、1 observed |
| T-type-mediumint | 43 | 36 as_expected、7 observed | 26 verified、1 observed |
| T-type-mediumtext | 29 | 26 as_expected、3 observed | 18 verified、1 observed |
| T-type-multilinestring | 26 | 19 as_expected、7 observed | 15 verified、2 observed |
| T-type-multipoint | 26 | 19 as_expected、7 observed | 15 verified、2 observed |
| T-type-multipolygon | 26 | 19 as_expected、7 observed | 15 verified、2 observed |
| T-type-point | 26 | 20 as_expected、6 observed | 16 verified、1 observed |
| T-type-polygon | 26 | 20 as_expected、6 observed | 16 verified、1 observed |
| T-type-set | 33 | 29 as_expected、4 observed | 22 verified、1 observed |
| T-type-smallint | 43 | 36 as_expected、7 observed | 26 verified、1 observed |
| T-type-synonyms | 18 | 18 as_expected | 3 verified |
| T-type-text | 29 | 26 as_expected、3 observed | 18 verified、1 observed |
| T-type-time | 33 | 29 as_expected、4 observed | 21 verified、1 observed |
| T-type-timestamp | 33 | 30 as_expected、3 observed | 25 verified、1 observed |
| T-type-tinyblob | 27 | 24 as_expected、3 observed | 17 verified、1 observed |
| T-type-tinyint | 92 | 82 as_expected、10 observed | 70 verified、4 observed、2 conflict |
| T-type-tinytext | 29 | 26 as_expected、3 observed | 18 verified、1 observed |
| T-type-varbinary | 169 | 155 as_expected、14 observed | 134 verified、14 observed、10 conflict |
| T-type-varchar | 35 | 33 as_expected、2 observed | 20 verified、1 observed |
| T-type-year | 31 | 26 as_expected、5 observed | 19 verified、2 observed |
| T-value-empty | 7 | 7 as_expected | 3 verified |

合计 2219 例：2005 as_expected、210 observed、4 mismatch；结论 1032 verified、85 observed、28 conflict。

复跑核对：51 个主题中 51 个最近两次封存运行逐例一致（明细见 `reviews/rerun-compare-8022/summary.json`）。

## 复现与校验

```sh
python3 -m tools.plan_expand.expand --package T-value-empty   # 由插件生成冻结计划
python3 -m lab.mysql8022.run --package T-value-empty          # 在新实例上执行并封存
python3 -m lab.mysql8022.run --package T-value-empty          # 新实例再跑一次
python3 -m tools.compare_runs --package T-value-empty         # 两次运行逐例比对
python3 -m tools.claim_publish.publish                        # 由定义与证据生成结论
python3 -m tools.factor_index.build                           # 重建索引
python3 -m tools.collect_rerun_compare
python3 -m tools.render_knowledge
python3 -m tools.write_readme
python3 -m tools.factor_validate.validate                     # 跨记录校验
python3 -m checks.semantic
python3 -m checks.semantic_selftest
python3 -m checks.audit_regression
python3 -m checks.run_questions                               # 验收题集
python3 -m tools.qualify_target                               # 目标实例验收（两次新建）
```

只执行分片或抽样时默认写入 `evidence/samples-8.0.22/`，不参加发布。已封存目录不能续写。

实例要求：显式指定 8.0.22 发行版目录（`MYSQL8022_BASEDIR`，默认 `~/mysql8022/dist/mysql-8.0.22-macos10.15-x86_64`）；每次运行使用一次性数据目录与私有 socket，退出或中断即清理；**禁止回退到 PATH 中的 mysqld**，双版本复跑只使用 8.0.45 发行目录中的二进制另起临时实例，不连接本机已有服务。

## 历史样本（8.0.45，只读）

```sh
python3 lookup.py --dir evidence/mysql-8.0.45 function=SUBSTRING position=-1
python3 lookup.py --dir evidence/mysql-8.0.45 --jsonl family=charset charset=utf8mb3
python3 lookup.py --compare runs/<旧运行目录>
```

历史快照的冻结登记见 [migration/history.json](migration/history.json)，角色映射见 [migration/roles.jsonl](migration/roles.jsonl)，迁移对账见 [migration/port-matrix.tsv](migration/port-matrix.tsv)。旧原型的 `lab/run.py` 与 `lab/cases.py` 仍可复跑历史用例，但只能落在本机 8.0.45 上，**不得据此产生目标版本证据**。

## 目录

```text
knowledge/sql-versions/  双版本目录、差异因子、复跑记录及缺口
catalog/8022/      主题、因子、等级（候选）
scenarios/8022/    场景插件（确定性用例生成）
plans/8022/        冻结计划（分母与分片）
evidence/mysql-8.0.22/   逐步实测证据（run_id 目录）
claims/8022/       已发布结论；claims/definitions/ 为定义；claims/draft/ 为复核草案
reviews/8022/      自检复核记录
tools/             校验、计划展开、结论发布、索引与查询
lab/mysql8022/     实例适配器、版本检查、步骤采集、边界、封存与执行器
qualification/target/    目标实例验收记录
checks/questions/  验收题集
```
