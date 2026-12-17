# MySQL 8.0.22 SQL 测试因子知识库 · 首周基础版 R5 交付说明

2026-12-16。本轮按 `reviews/deepseek-loop/R4-43bca79e4a29/` 复核收口，交付首周基础版。R1–R4 版本包、历史交接、已登记证据、419 份复核基线和评审目录均保持原样；R5 只新增 2 个核准 8.0.22 隔离运行并修正当前结论/检索入口。历史 `delivery-r4.md` 不改，其中 CREATE LOGFILE GROUP / DROP TABLESPACE 的错列以本文件和数据生成的 [ddl-gaps.tsv](r5/ddl-gaps.tsv) 为准。

## 一、最终计数与 R4→R5 变化

| 指标 | R4（复核值） | R5 |
|---|---:|---:|
| 条目 | 258 | 258 |
| 语法分支 | 1,646 | 1,646 |
| 分支状态 verified / observed / candidate | 1,476 / 51 / 119 | **1,476 / 51 / 119** |
| 可引用分级 behavior / pending / observed / restricted / candidate | 669 / 69 / 777 / 12 / 119 | **669 / 69 / 777 / 12 / 119** |
| 有可引用行为条目的条目 | 133 | 133 |
| 证据文件 | 634 | **636** |
| R1/R2/R3/R4/R5 新运行登记 | 108 / 50 / 26 / 31 / 0 | **108 / 50 / 26 / 31 / 2** |
| 唯一分支步骤引用 | 19,730 | **19,730** |
| behavior 分支引用 | 10,296 | **10,296** |
| behavior 判据引用 | 2,564 | **2,595** |
| 规则来源 behavior 分支 | 330 | **323**（7 个自动表述手工复核改写） |
| 字符集 / 排序规则清单 | — | **41 / 272** |

- R5 新运行 2 个、共 277 步，均在核准构建的 MySQL 8.0.22 隔离实例执行：`charset-all` 250 步（`probe-20261216T065558Z-3804bb`）、`charset-boundaries` 27 步（`probe-20261216T065637Z-be9ace`），逐步 `errno_ok/rows_ok` 无异常。R5 没有新增或改级分支；criteria 增加 31 步，是 7 个多返回码分支补齐显式判据，不是批量升级。
- 419 份基线证据 SHA-256 未变；R5 运行在 [evidence-r5.tsv](evidence-r5.tsv) 独立登记；R1–R4 登记不变。

## 二、模型直接读到的错误修正

- **13-VARBINARY#B4**：`claim_review.target_facts` 已改为“唯一索引接受三行：`'a'`（HEX 61，长度 1）、`'a\\0'`（HEX 6100，长度 2）、`'a '`（HEX 6120，长度 2；第三项有尾空格）”；再写 `'a'`（HEX 61）报 1062。已同步 work、当前 branches/catalog、网页、R4/R5 模型指南、R2 claim/高/低频繁报告；检查确认旧“接受 a、a\\0、a 三行”不再出现在现行结论文档中，历史评审输入和原始证据保留。
- **BINARY / VARBINARY omissions**：已移除与 #B9/#B10/#B8 冲突的“未测前缀索引/生成列”旧说法，收窄为：唯一前缀索引冲突、生成列表达式/索引/分区组合、分区键语境、VARBINARY 长度前缀 1/2 字节差异、与 BLOB 比较/前缀规则等具体缺口；[r5_doc_check.py](../tools/r5_doc_check.py) 已核对。
- **模型使用说明**：[r5/model-usage-guide.md](r5/model-usage-guide.md)（工作树中的 R4 指南也已同步）修正 `13/15.1-ALTER-TABLE#B1` 为 `15.1-ALTER-TABLE#B1`；ODKU 改为完整查询 `python3 -B lookup.py "INSERT ON DUPLICATE KEY UPDATE" --branches --proof --citation behavior --step-limit 100`，并列出 `work/evidence/R2/dml-rest/r2-insert-odku.json#5`、`#6` 两个判据步骤。指南命令已实际回归。
- **README**：“其他 131 条”已改为“其他 132 条”（37 类型 + 47 DDL + 42 DML + 132 其他 = 258）；R5 指南、交付与 ZIP 入口已更新。
- **25 个同 SQL 多返回码分支**：全部逐项复核，见 [r5/ambiguous-review.tsv](r5/ambiguous-review.tsv)（25 行，7 行 changed）。7 个表述不足的自动分支补齐条件、实际结果和显式判据并改为 `source=review`：13-INT#B6、13-BLOB#B7、15.1-ALTER-TABLE#B1、#B19、15.1-ALTER-TABLE-PARTITION#B5、15.1-CREATE-TABLE-LIKE#B8、15.2-WITH-RECURSIVE#B3；未改其 citation。其余 18 项已能说明两次返回码的条件差异，未机械改级。剩余 323 个规则来源 behavior 分支在 [r5/rule-auto-branches.tsv](r5/rule-auto-branches.tsv) 标明“仅证明所列 SQL 在记录条件下的执行结果，不外推为通用语法结论”。
- **DDL 缺口口径**：从数据生成 [r5/ddl-gaps.tsv](r5/ddl-gaps.tsv)，11 个无 behavior 的 DDL 逐项列出 8.0.22 用法、主要变化、前置、已有安全证据边界或未测原因；当前列表不含 CREATE LOGFILE GROUP（它不是无 behavior 项），DROP TABLESPACE 只出现一次。11 项为 ALTER INSTANCE、ALTER/DROP LOGFILE GROUP、ALTER/CREATE/DROP SERVER、ALTER/CREATE/DROP TABLESPACE、DROP FUNCTION (LOADABLE)、DROP SPATIAL REFERENCE SYSTEM。

## 三、字符集与排序规则

- 依据历史 `work/evidence/R4/charset-collation.json` 第 4/20 步和独立库存复核，生成 [r5/charset-collation-inventory.json](r5/charset-collation-inventory.json)、[r5/charsets.tsv](r5/charsets.tsv)、[r5/collations.tsv](r5/collations.tsv)：41 个字符集、272 个排序规则，名称/默认排序规则/MAXLEN/ID/PAD_ATTRIBUTE 的集合差均为 0（[r5/inventory-crosscheck.txt](r5/inventory-crosscheck.txt)）。
- 41 个字符集逐名实测：小型 `VARCHAR(10) CHARACTER SET ...` 列定义、ASCII `'A'` 写入、HEX/CHAR_LENGTH/OCTET_LENGTH/COLLATION 读回、information_schema 元数据读回。结果 41/41 列可用、41/41 写入成功；固定宽度字符集读回为 0041/4100/00000041 等，未把它误写成 41。
- 连接状态分别记录：37 个字符集 `SET NAMES` 成功；`ucs2/utf16/utf16le/utf32` 4 个返回 1231，但作为列字符集仍可建表和写入。完整状态见 `charsets.tsv` 的 `enumerable`、`column_usable`、`connection_usable`、`insert_ok` 与 R5 步骤号。
- 六个对照：`utf8mb4` emoji 4 字节 F09F9880；`utf8` 中文 E4B8AD、emoji 拒绝 1366；`gbk` 中文 D6D0、emoji 拒绝 1366；`gb18030` emoji 9439FC36；`latin1` 的 `é`/`€` 映射 E9/80；`binary` 列元数据为 `varbinary(20)`，字符串 é 以 C3A9 字节读回。见 [r5/charset-boundaries.tsv](r5/charset-boundaries.tsv)、[r5/charset-check.txt](r5/charset-check.txt)。
- 按名检索双向可用：`python3 -B lookup.py gbk --search`、`gbk_chinese_ci --search`、`gb18030 --search` 及全部 41/272 名称均命中；未知字符集/排序规则返回 0，不生成结论。272 个排序规则只证明存在与元数据，不证明比较/排序语义。
- 历史 `work/evidence/R4/charset-collation.json` 属于档案证据，未被 R5 改写；R5 运行登记在独立目录 `work/evidence/R5/charset/`。

## 四、41 个二进制事实按 factor_id 回查

- `python3 -B lookup.py --factor B01` 返回短 JSON：条件、SQL、结果、`branch_citation`、`fact_citation`、`criteria_refs` 和原始判据步骤；`--factor all` 返回全部 41 行；加 `--proof` 才展开观察步骤。实现见 [lookup.py](../lookup.py)，校验见 [r5_factor_check.py](../tools/r5_factor_check.py) 和 [r5/factor-check.txt](r5/factor-check.txt)。
- 41 行全部回查通过：22 行 `fact_citation=behavior` 的每个 `criteria_refs` 都能打开原始步骤且显式预期匹配；19 行 observed 没有 criteria，保持 observed 不自动升级。
- B01、B09b、V01c、V08a、V08b 的事实判据已确认不属于其关联分支的 `criteria_steps`，两套口径分开保留；V08a/V08b 使用 R4 `varbinary-facts.json` 对 `v4` 的 ORDER BY / COUNT(DISTINCT) 判据，未挂到 `vu` 唯一键结论。完整 41 行表仍为 [r4/binary-varbinary-factors.tsv](r4/binary-varbinary-factors.tsv)。

## 五、验收命令、退出码与未验证内容

- 查询入口：`index.html`、`output/catalog.jsonl`、`output/branches.jsonl`、`lookup.py`（名称/ID、`--search`、`--branches`、`--proof`、`--factor`）；使用说明 [r5/model-usage-guide.md](r5/model-usage-guide.md)。
- 新运行证据：`work/evidence/R5/charset/charset-all.json`（250 步，run `probe-20261216T065558Z-3804bb`）、`work/evidence/R5/charset/charset-boundaries.json`（27 步，run `probe-20261216T065637Z-be9ace`）；spec 在 `work/specs/R5/charset/`；R5 登记 2 个运行，未覆盖 R3/R4 证据。
- [r5/commands.tsv](r5/commands.tsv) 共 32 条命令全部 **exit 0**，关键：`check.py` 0、`lint_work.py` 0、`r5_charset_check.py` 0、`r5_factor_check.py` 0、`r5_doc_check.py` 0、`r5_negative.py` 0、`r4_proof_flags.py` 0、`r3_evidence_coverage.py` 0、`r3_scenario_checks.py` 0、`r4_scenario_checks.py` 0、`r4_binary_factor_check.py` 0、R1/R2 回归 0。命令表包含 2 条 R5 probe 运行；R4 重放命令未在 R5 重跑。
- R5 ZIP 解压后的离线检查以 [r5/zip-verify.txt](r5/zip-verify.txt) 为准；独立包不包含项目 lab/PyMySQL，数据库运行/负测需在完整工作区执行。
- R4 重放使用的是封存的 R3 场景快照，spec `connect.autocommit=False`，而 R3 原 runner 使用 `True`；两批 137 步结果一致但会话条件不同，不能称为完全相同的执行环境。本说明保留该差异。
- 尚未验证：272 个排序规则的逐个比较/排序语义；41 个字符集仅 ASCII A 加六个边界/对照，未穷举多字节字符与客户端协议；19 个二进制 observed 事实未升级；69 个 pending（事务与锁 48、管理 15、预处理 6，涉及 30 条目）未清零；125 个条目无 behavior，其中 DDL 11、管理 70、复合语句 20、复制 10、事务与锁 8、工具 4、预处理 2。未开展白盒、复制拓扑、权限变更、实例启停、插件/密钥/外连或异常回放。

## 六、旧档案与交付包

- 保留：`mysql-8022-sprint8022-r1.zip`、`mysql-8022-sprint8022-r2.zip`、`mysql-8022-sprint8022-r3.zip`、`mysql-8022-sprint8022-r4.zip`；历史交接 `delivery-r1..r4.md`；`reviews/`；419 份基线；R1–R4 证据与登记；`work/evidence/R4/charset-collation.json`。
- 新包：`mysql-8022-sprint8022-r5.zip`；工作树中 `output/r4/model-usage-guide.md` 已修正当前指南，R4 ZIP 内保留历史版本。
