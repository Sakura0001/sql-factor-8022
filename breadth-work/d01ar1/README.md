# MySQL 8.0.22 核心因子 D01aR1：CREATE/ALTER TABLE、CREATE/DROP INDEX、GENERATED COLUMN、CHECK、AUTO_INCREMENT（首轮返修）

**任务标记**　`SQL8022-CORE-D01aR1-0ca4965243ef`（D01a 首轮返修；完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D01a 验收基准](../../reviews/breadth-8022/core-loop/D01a/precheck.md) · [D01a 首轮验收/返修项](../../reviews/breadth-8022/core-loop/D01a/assessment.md) · [本批交接](../handoff/d01ar1.md)

本目录是 **D01a 首轮返修（D01aR1）完整替代件**，只做 D01a 七项：建表、改表、创建索引、删除索引、生成列、CHECK、自增，并附索引专题（`indexes.md`，不新增 statement ID）。原件 `breadth-work/d01a/` 保持不变（`delivery.sha256` 12/12 未变）。**仅静态审查和文档，未运行数据库、未执行页内 SQL、不提交推送、不改其他文件。**

## 交付文件（仅 `breadth-work/d01ar1/`）

- `README.md`（本文件）
- `topics/15.1-CREATE-TABLE.md`、`topics/15.1-ALTER-TABLE.md`、`topics/15.1-CREATE-INDEX.md`、`topics/15.1-DROP-INDEX.md`、`topics/15.1-GENERATED-COLUMN.md`、`topics/15.1-CHECK.md`、`topics/15.1-AUTO-INCREMENT.md`
- `indexes.md`（索引专题，交叉引用，不增加 ID）
- `index.jsonl`（7 行；主题稳定 ID、名称、分类、别名、相对路径、版本、nodes 数组、sections 节点→章节字典、risk、status、gaps）
- `branches.jsonl`（**86 行**；每个 W00 原 branch_id 恰好一行：branch_id、citation、scope、gap、next_check、criteria_steps）
- 交接：`breadth-work/handoff/d01a.md`

## D01aR1 五组必修项对应

1. **种子类型/初态**：ALTER A1/A2、CREATE INDEX I1、索引 X1 的 `v` 改为 `VARCHAR`（`'x'/'y'` 与类型匹配）；X1 改为三个空库分别建表一次再插同样数据，A 路径不再重复建表。
2. **独立 I2 与 B1 判据**：CREATE INDEX I2 独立用 `d01a_idx2` 完成准备/首建/重名/回读/清理；B1 只绑定 1061，删除“1061 证明残留”的过度表述，残留单独查；B3 的 next_check 先定义 `a` 列。
3. **CHECK 元数据**：CHECK K2 改用 `CHECK_CONSTRAINTS cc JOIN TABLE_CONSTRAINTS tc` 按库/约束名再按表过滤（`CHECK_CONSTRAINTS` 无 `TABLE_NAME` 列）；按约束名/CHECK_CLAUSE 集合核验，不依赖 `SHOW CREATE` 输出顺序。
4. **自增证据**：AUTO N4 按 R2 步骤 3–20 固定初态：t1 先 `(1,1)`，increment=2/offset=1 下写 v=2 得 `(3,2)`，关闭后计数 0，并保存/恢复变量；N5 把 MyISAM/InnoDB 的 `KEY(b)` 与无 `KEY(b)` 分开验证，B6 保留 observed，不再声称分组编号；新增 N6 覆盖 TABLES 缓存/回滚空洞；B6 scope/gap/next 同步修正。
5. **生成列/单因素/参数恢复**：GENERATED G4 不再预建失败的 `g_c2`，明确 `gp`/`tg` 种子，(3104) 失败后先查 `TABLES` 残留再继续/DROP；CREATE TABLE C4 去掉无关 `KEY k_b (b(4))`，只留 FULLTEXT 类型单因素；ALTER A5 保存/恢复 `sql_require_primary_key`；AUTO/C5 等会话变量均注明保存恢复或独立连接。

## 本批修正（P0/P1）

1. **分区上限**：非 NDB 单表最多 **8192** 个分区，**包含子分区**（手册 26.6 / 8.0.22 源码）；旧 W00/旧阅读版的 **1024** 不再作为 8.0.22 结论。NDB 上限取决于 NDB 版本/数据节点/节点组，本批无 NDB，只标引用边界。
2. **列数边界**：服务器硬上限 **4096** 列；**InnoDB 每表最多 1017 列**；实际可建列数还受行大小（内部上限 65535 字节）、列类型/字符集/存储需求、行格式影响；函数式键项是隐藏虚拟生成列，也计入列数。**4096 不是 InnoDB 上限**；不构造 4096/1017 列或 8192 分区大对象，资源不足不得报成语法上限。
3. **CREATE INDEX B1 拆分**：B1 的唯一绑定判据是 `B/create-index.json#83` 的**重名 1061**；同 run `#8` 的成功建索引、`#9` STATISTICS、`#10` SHOW CREATE 是历史观察，未绑定显式预期。本批把“成功建索引（索引计数/列序/可见性/行数不变）”与“重名 1061（失败后无重复残留）”分成独立案例/独立预期（`topics/15.1-CREATE-INDEX.md` 的 I1/I2、`indexes.md` 的 X2）；分支 B1 的 citation/criteria_steps 保持原值，不升级。
4. **28 个只绑定成功码分支**：在 `branches.jsonl` 的 scope 明确写“仅绑定成功码”，gap 写“成功码不证明结构/行/警告/并发”，next_check 给出 COLUMNS/STATISTICS/约束/行/失败残留的独立检查；主题文档各自列出清单与专门案例。不把 `errno=0` 当列/索引/约束/行/锁已正确。
5. **失败残留**：每个负例/失败分支给出“失败后查 TABLES/COLUMNS/STATISTICS/约束/SHOW CREATE/行数”的检查；详见各主题“失败残留检查”和案例。B1 的 1050、B6 的 1091/1146/1347/1064、CHECK 的 3819、AUTO_INCREMENT 的 1075 等负例只证明指定错误，不扩证明成功路径。
6. **受限/候选不扩写**：ALTER TABLE B13（非分区 DISCARD/IMPORT TABLESPACE）保持 candidate，不写复现步骤；CREATE TABLE B16（4096 列/NDB/FEDERATED/DATA DIRECTORY 成功路径）仅静态/引用边界；不构造破坏性或超大对象。

## 七主题与分支总览

| 主题 | 稳定 ID | 原分支 | 仅成功码 |
|---|---|---:|---:|
| [CREATE TABLE](topics/15.1-CREATE-TABLE.md) | `15.1-CREATE-TABLE` | 19 | 6 |
| [ALTER TABLE](topics/15.1-ALTER-TABLE.md) | `15.1-ALTER-TABLE` | 24 | 16 |
| [CREATE INDEX](topics/15.1-CREATE-INDEX.md) | `15.1-CREATE-INDEX` | 10 | 1 |
| [DROP INDEX](topics/15.1-DROP-INDEX.md) | `15.1-DROP-INDEX` | 7 | 0 |
| [GENERATED COLUMN](topics/15.1-GENERATED-COLUMN.md) | `15.1-GENERATED-COLUMN` | 9 | 3 |
| [CHECK](topics/15.1-CHECK.md) | `15.1-CHECK` | 10 | 2 |
| [AUTO_INCREMENT](topics/15.1-AUTO-INCREMENT.md) | `15.1-AUTO-INCREMENT` | 7 | 0 |
| **合计** |  | **86** | **28** |

**28 个只绑定成功码的分支**：15.1-ALTER-TABLE#B2、15.1-ALTER-TABLE#B3、15.1-ALTER-TABLE#B4、15.1-ALTER-TABLE#B5、15.1-ALTER-TABLE#B6、15.1-ALTER-TABLE#B7、15.1-ALTER-TABLE#B8、15.1-ALTER-TABLE#B10、15.1-ALTER-TABLE#B14、15.1-ALTER-TABLE#B15、15.1-ALTER-TABLE#B16、15.1-ALTER-TABLE#B17、15.1-ALTER-TABLE#B21、15.1-ALTER-TABLE#B22、15.1-ALTER-TABLE#B23、15.1-ALTER-TABLE#B24、15.1-CHECK#B9、15.1-CHECK#B10、15.1-CREATE-INDEX#B8、15.1-CREATE-TABLE#B5、15.1-CREATE-TABLE#B7、15.1-CREATE-TABLE#B8、15.1-CREATE-TABLE#B12、15.1-CREATE-TABLE#B17、15.1-CREATE-TABLE#B19、15.1-GENERATED-COLUMN#B2、15.1-GENERATED-COLUMN#B5、15.1-GENERATED-COLUMN#B9。

- 管理/风险：CREATE TABLE、CREATE INDEX、GENERATED COLUMN、CHECK、AUTO_INCREMENT 为**中**；ALTER TABLE、DROP INDEX 为**高**（可能重写/锁表、删索引/主键/唯一约束）。
- 状态：全部 `document_checked`（静态文档核对；不是行为验收）。`index.jsonl` 的 `gaps` 为各主题缺口字符串数组；`branches.jsonl` 的 `scope/gap/next_check` 逐分支记录证据能证明什么、缺什么、下一步独立检查。
- `indexes.md` 串联 CREATE TABLE 内联 / CREATE INDEX / DROP INDEX / ALTER TABLE，含 B1 拆分、前缀/表达式/降序/可见性/FULLTEXT/SPATIAL/生成列索引与失败残留；不新增 statement ID，不进入 `index.jsonl` 的 7 行。

## 证据与判据规则

- **citation**：逐分支照录 W00 `citation`；`criteria_steps` 逐分支照录 `claim_review.criteria_steps`（缺省空数组）；`branch_id` 与 W00 完全一致，共 86 行，无增删。
- **scope**：说明现有证据实际能证明什么；绑定成功码的只写“仅绑定成功码”，绑定错误码的只证明该负例，绑定行/元数据的才写对应预期；`observed/candidate` 无 claim_review 的只作历史观察/候选，不升级。
- **gap**：分支级未知项 + 明确缺项；无未知项的也记录需要独立复验的结构/行/失败残留，不写“无缺口即通过”。
- **next_check**：可独立判定的具体检查（对象/断言/查询/失败残留/清理）；不把“再跑一次”当检查。
- **历史观察 vs 本批判据**：本批只做静态复核，未运行数据库；W00/R1/R2/R3/R6 的步骤/期望是历史证据，不是本批新实测；所有示例 SQL 只是待验证设计，不能直接当已通过结果。
- **版本**：目标 8.0.22；8.0.23+ 不可见列/AUTOEXTEND_SIZE、8.0.30+ GIPK、8.0.28+ INSTANT 改列名、8.0.29+ INSTANT 任意位置加列/删列/行大小 4092 等按版本排除/边界处理（详见各页）；不以 8.0.46 手册覆盖 8.0.22。

## 对照 SQL 约定（各主题页）

每篇给出常规、边界、异常/失败残留、单因素对照；每个案例含**独立空库初态、动作 SQL、独立预期（错误码/期望行/元数据，不只观察）、观察方式、失败残留检查、清理、依据/等级**。典型：

- CREATE TABLE：最小表 + 列/索引元数据；小分区 + 8192/4096/1017 静态边界；静默列变更；非法索引失败残留；LIKE + sql_mode。
- ALTER TABLE：ADD COLUMN 成功+重名 1060；INSTANT 成功码专项（结构/行/INSTANT_COLS，不推断锁）；INSTANT+LOCK 1221、VARCHAR 255 字节 1846；ADD INDEX/FK/CHECK 成功码专项；DROP PRIMARY KEY 3750、RENAME/DROP 连带。
- CREATE INDEX：B1 成功 vs 重名 1061；前缀/唯一前缀/TEXT/768/769；选项/可见性/ALGORITHM；PRIMARY 1064 + 函数式隐藏列。
- DROP INDEX：普通索引 1→0 + 行保留；视图 1347/缺 ON 1064/IF EXISTS 1064/PRIMARY 引号；唯一索引删除后重复可插；外键依赖 1553（observed）。
- GENERATED COLUMN：VIRTUAL 元数据/读回/3105/DEFAULT；依赖/索引成功码专项；NOW() 3763、1048、虚拟 PK 3106；外键 3104、ALTER 3106/3105；触发器和 TIMESTAMP 差异只列缺口。
- CHECK：表级/列级/自动名/前向引用；ENFORCED vs NOT ENFORCED、ALTER CHECK 3819；表达式限制 3815/3816/3814/3818；临时表同名/MyISAM 部分写入/多列 NULL/UPDATE 成功码专项。
- AUTO_INCREMENT：列/表/行/LAST_INSERT_ID 分开核对；1075/1067/1063/3856；AUTO_INCREMENT=1000/ALTER 重置；increment/offset/sql_auto_is_null；TABLES 缓存/复合键/回滚空洞仅观察。

## 自检与缺口

- 交付自检：`python3 -B reviews/breadth-8022/core-loop/check.py D01aR1` 输出 `topics 7, branches 86, links 91, files 12, evidence {behavior 69, with_rows 27, error_no_rows 14, success_only 28, candidate 2, observed 15}`，exit 0；结构/路径/nodes/sections/citation/criteria 均通过。另做只读内容检查：成功码 28 与 CSV 完全一致、B1 criteria 只有 seq 83、P0 文本含 8192/1017/4096 且无错误 1024 上限、7 篇含语法/互斥/版本/来源/分支复核/对照 SQL/失败残留/缺口、相对链接全部可解析。
- D01aR1 定向回归：`python3 -B reviews/breadth-8022/core-loop/D01a/regression.py D01aR1` 输出 `0 review flags. A clean scan still needs manual review.`，exit 0；仍需人工复核 13 个原位置。本批**未运行数据库**；未做行为验收；没有新实测证据；`branches.jsonl` 的 scope/gap/next_check 是独立验收/后续隔离验证的输入，不是通过记录。
- 主要缺口：并发 DDL 锁/等待/元数据锁；8.0.22 行大小/列数/分区大对象；NDB/FEDERATED/表空间/密钥环；B5/B7/B8/B12/B17/B19 与 CHECK B9/B10 等 6+2 个成功码专项的独立预期；CREATE INDEX B8 前缀读回；B1 成功路径与 1061 分开复验；CHECK 触发器/外键/命名大小写；GENERATED 触发器/TIMESTAMP/外键动作；AUTO_INCREMENT 并发/批量分配；DROP INDEX B1–B5 observed。逐项见各页 `缺口` 与 `branches.jsonl`。
