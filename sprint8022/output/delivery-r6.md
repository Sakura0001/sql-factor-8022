# MySQL 8.0.22 SQL 测试因子知识库 · 首周基础版 R6 交付说明

2026-12-16。本轮按 `reviews/deepseek-loop/R5-1f2bf5731424/` 复核，只修复模型检索接口；不新增数据库运行，不扩展平台、白盒或实测范围。R1–R5 版本包、历史交接、636 份证据、419 份基线和评审目录保持原样。

## 一、最终状态

| 指标 | R5 | R6 |
|---|---:|---:|
| 条目 / 分支 | 258 / 1,646 | 258 / 1,646 |
| behavior / pending / observed / restricted / candidate | 669 / 69 / 777 / 12 / 119 | **669 / 69 / 777 / 12 / 119** |
| 证据文件 / 运行 | 636 / 636 | **636 / 636** |
| 证据步骤 | 27,443 | **27,443** |
| R1–R5 新运行登记 | 108 / 50 / 26 / 31 / 2 | 108 / 50 / 26 / 31 / 2 |
| 唯一分支步骤引用 / behavior 判据 | 19,730 / 2,595 | **19,730 / 2,595** |
| 二进制事实 | 22 behavior / 19 observed | **22 behavior / 19 observed** |
| 字符集 / 排序规则 | 41 / 272 | **41 / 272** |

R6 没有新增证据运行，没有改变分支或 citation 分级；419 份基线 SHA-256 未变。R6 新输出在 [r6/audit.json](r6/audit.json) 中记录为同一证据语料的检索修复。

## 二、三处检索修复

### 1. `--run` + `--seq` 按步精确反查

- `_run_result` 不再把整次运行的 `referenced_by` 当作单步引用。现在按 `(runpath, seq)` 建索引并缓存；顶层 `referenced_by` 是**返回页各步关联分支的并集**，另提供 `referenced_by_by_seq` 按步映射。
- 独立事实引用另列为 `factor_refs` / `factor_refs_by_seq`（含 `factor_id`、`fact_citation`、`role=criterion|observation`），不混入分支引用。`A/binary.json#10` 现在只有 `13-BINARY#B1`、`#B2`；`R4/binary/binary-facts.json#5` 的分支引用为空，`factor_refs` 中为 B01 的 criterion。
- 全量核验 [r6_run_reverse.py](../tools/r6_run_reverse.py)（exit 0）：27,443 个 `(run,seq)` 的分支引用与因子判据/观察引用全部与独立计算一致，0 差异；示例、路径/run_id、连续/非连续 seq、分页、过滤组合、空 seq 页、越界空页均通过。R5 复核中的 `probe-20261216T065558Z-3804bb#111` 分支引用为空。
- `--run` 的过滤仍同时作用于步骤、分支引用和分页；`factor_refs` 是独立事实层，不冒充分支。

### 2. `--factor` 事实过滤与互斥参数

- `--factor all --citation behavior` 现在按 `fact_citation` 过滤，返回 **22** 条；`--factor all --citation observed` 返回 **19** 条；`--factor all --citation candidate` 返回 0。无筛选仍返回 41 条并保留每行原分级。
- `--factor V02 --citation behavior` 返回 `factor_count=0`、`factors=[]`、`error` 与 `known_fact_citation=observed`，明确空结果；`--factor V02 --citation observed` 返回该 observed 事实。
- `--factor all --proof` 仍返回 41 条并展开观察步骤；`--factor all --citation behavior --proof` 返回 22 条且每条带 `observation_steps`，过滤与证明口径一致。
- `--factor` 只支持 `--citation` 与 `--proof`；传入 `--branch`、`--status`、`--search`、`--category`、`--run`、`--seq`、分页参数等不适用组合时返回 `error` / `unsupported`，不静默忽略。验证见 [r6_cli_checks.py](../tools/r6_cli_checks.py)（exit 0）。

### 3. 同名歧义、ID 与分类回查

- 精确条目名优先于字符集/排序规则同名项。`BINARY --branches --proof --limit 1` 返回 `count=3`，首项为有 `detail` 的 `13-BINARY`（数据类型），另两项 `charset:binary`、`collation:binary` 仍保留并用 `kind` 区分。
- 支持直接 ID 回查：`charset:gbk`、`collation:gbk_chinese_ci` 各自返回对应记录；也支持 `gbk --category 字符集`、`gbk_chinese_ci --category 排序规则`，以及 `--category 字符集`（41 条）/`--category 排序规则`（272 条，分页）。未知名称或 ID 返回 0。
- 41 个字符集与 272 个排序规则的名称、ID 都已逐项与同一记录核对（[r6_cli_checks.py](../tools/r6_cli_checks.py)），未新增搜索平台。
- 短使用指南已更新：[r6/model-usage-guide.md](r6/model-usage-guide.md)，并同步当前 [R5 指南](r5/model-usage-guide.md) / [R4 指南](r4/model-usage-guide.md)；包含五条快速查询、`referenced_by_by_seq` / `factor_refs`、fact_citation 过滤、ID/分类回查和精确名称优先说明。

## 三、验收命令与退出码

- [r6/commands.tsv](r6/commands.tsv) 共 28 条命令，全部 **exit 0**。关键命令：`r6_run_reverse.py` 0、`r6_cli_checks.py` 0、`r6_doc_check.py` 0、`r6_audit.py` 0、`check.py` 0、`lint_work.py` 0、`r5_charset_check.py` 0、`r5_factor_check.py` 0、`r5_doc_check.py` 0、`r4_proof_flags.py` 0、`r4_binary_factor_check.py` 0、`r3_evidence_coverage.py` 0、`r3/r4` 场景检查 0、`r1/r2` 回归 0。
- 结果日志：[r6/negative-tests.txt](r6/negative-tests.txt)（CLI 边例/负例、27,443 步全量反查、文档一致性）；[r6/zip-verify.txt](r6/zip-verify.txt) 记录解压后的离线回归。
- 解压验收覆盖：`check.py`、`lint_work.py`、R6 全量逆向引用、R6 CLI/过滤/同名/ID 检查、R5 字符集与因子检查、`r4_proof_flags`、`r4_binary_factor_check`、`r3_evidence_coverage`、场景检查、R1/R2 回归；结果均为 0。
- 本轮没有运行数据库；没有新增 probe 命令、没有新增 R6 证据登记，ZIP 中证据仍为 636 份同构建运行。

## 四、未验证范围与限制

- R6 仅修复检索接口；未重跑 R5 已独立复核的 277 步数据库实测，也未改变 41 字符集/272 排序规则的实测范围与限制。
- 272 个排序规则仍只证明存在与元数据，比较/排序语义未逐个实测；41 个字符集只有 ASCII 写入和六个边界/对照，未穷举多字节字符与客户端协议。
- 19 个二进制 observed 事实不自动升级；69 个 pending（事务与锁 48、管理 15、预处理 6，涉及 30 条目）未清零；125 个条目无 behavior（DDL 11、管理 70、复合语句 20、复制 10、事务与锁 8、工具 4、预处理 2）。
- 未开展白盒、复制拓扑、权限变更、实例启停、插件/密钥/外连或异常重放。
- 既有历史包 `r1.zip`–`r5.zip`、历史交接、原始证据、`work/evidence/R4/charset-collation.json` 和 `reviews/` 均保留；R6 新包不包含新证据运行。

## 五、交付包与入口

- 查询入口：`index.html`、`lookup.py`、`output/catalog.jsonl`、`output/branches.jsonl`；短指南 [r6/model-usage-guide.md](r6/model-usage-guide.md)。
- 新包：`mysql-8022-sprint8022-r6.zip`；R5/R4/R3/R2/R1 包保留不覆盖。
