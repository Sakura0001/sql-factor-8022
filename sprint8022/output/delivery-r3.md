# MySQL 8.0.22 SQL 测试因子知识库 · 首周深化版 R3 交付说明

2026-12-16。本轮按 `reviews/deepseek-loop/R2-968ba9358b3e/` 复核返工。只修改 `sprint8022/` 并新增 R3 版本化交付包；R1/R2 旧包、历史证据、独立评审目录和既有 419 份基线均未修改。

## 一、最终计数与前后对照

| 指标 | R2 | R3 |
|---|---:|---:|
| 条目 | 258 | 258 |
| 语法分支 | 1,598 | **1,618** |
| 分支状态 verified / observed / candidate | 1,428 / 51 / 119 | **1,448 / 51 / 119** |
| 可引用分级 behavior / pending / observed / restricted / candidate | 620 / 69 / 778 / 12 / 119 | **640 / 69 / 778 / 12 / 119** |
| 有可引用行为条目的条目 | 112 | **122** |
| 证据文件 | 577 | **603** |
| 证据步骤 | 26,231 | **26,664** |
| R1/R2/R3 新运行登记 | 108 / 50 / 0 | **108 / 50 / 26** |
| 唯一分支步骤引用 | 19,206 | **19,414** |
| behavior 分支引用 | 9,765 | **9,973** |
| behavior 判据引用 | 2,118 | **2,325** |

- 419 份独立复核基线证据逐份 SHA-256 未变；R2 的 69 个 pending 原样保留，本轮不以清零为目标。R3 新增 20 个 behavior 分支（4 个空间集合类型、DROP INDEX/TRIGGER、4 类子查询各 2 个），其余分支分级未批量变动。
- R3 证据增量为 26 个运行：10 个 S1–S10 独立场景、16 个 P1 内容运行；均在核准的 MySQL 8.0.22 隔离实例（构建哈希一致）执行，R3 运行登记在 [evidence-r3.tsv](evidence-r3.tsv)。

## 二、P0：跨运行证据取回修复

- 根因：`lookup.py` 的 `_evidence_lines` 在同一分支内只按 `seq` 去重；不同 run 有相同序号时，后出现的步骤被丢弃。R2 全量 19,206 个引用中漏 2,531 个，涉及 329 个分支，其中 178 个 behavior 分支的 455 个判据引用丢失，111 个 behavior 分支的所有判据在扁平列表中消失。
- 修复：分支内部去重键改为 `(runpath, seq)`；同一 run 内重复引用仍只返回一次，跨 run 同序号全部保留。filter、分页、branch/run 反查均使用同一修复逻辑。
- 全量验收 `tools/r3_evidence_coverage.py`（exit 0）：
  - 当前 19,414 个唯一 `(branch_id, run, seq)` 引用与 `_evidence_lines` 输出集合完全一致；无缺失、无多出、无重复。
  - 2,531 个 R2 报告缺失项全部可取回；2,325 个 behavior 判据引用逐项可取回。
  - 全部 1,505 个有 evidence 的分支以 `step_limit=3` 分页取齐；`13-BINARY#B1` 12 步、`13-DECIMAL#B1` 16 步、`13-TINYINT#B3` 26 步均完整。
  - 同 run 重复引用（合成副本）、filter 空结果、run+branch+seq 反查、空结果均已测试。

## 三、P0：TINYINT#B3 勘误与场景修复

- **勘误**：R2 交接第三节和桌面回复曾把 `13-TINYINT#B3` 写成 pending。实际 work、分支索引、claim-review 和查询均为 **behavior**；`R2/types/tinyint.json` 第 10–15 步提供显式判据：元数据、写入 5/127、`CAST(a AS CHAR)` 读回 `005/127`、写 -1 报 1264、`a+0`/UNION 不补零、`CONCAT(a,'')` 补零。旧 R2 交接文件保留不改，R3 勘误见 [tinyint-b3-erratum.md](r3/tinyint-b3-erratum.md)。
- **S1–S12 重建**：旧 R2 场景的 S3 错列、S4 缺表、S5 缺父表/列声明不符、S7 缺行和更新、S6/S9/S10 缺独立前置与种子数据均已修正。S1–S10 现在各是一段完整、独立、可在空白隔离 8.0.22 库执行的小例子（建库/建表/种子/动作/断言/负例），S11 分别核对 EXCEPT 与 INTERSECT 的版本排除（8.0.31、1064），S12 只核对 NDB 候选、依赖与未测原因。
- 同一结构化来源 [scenarios.json](r3/scenarios.json) 生成 [retrieval-scenarios.tsv](r3/retrieval-scenarios.tsv) 与 [retrieval-scenarios.md](r3/retrieval-scenarios.md)。每例有 R3 独立运行、run_id、步号映射、预期错误码、证据、缺口和一次性隔离/清理策略；10 个 run 场景各自在空白实例执行，全部步骤 `errno_ok/rows_ok` 匹配。
- 重要发现：`tools/probe.py` 在预期不符时只打印 `MISMATCHES`，进程退出码仍为 0。R3 的 runner、scenario check 和负测均改为显式检查每步 `errno_ok`/`rows_ok`（及 aborted），不再把退出码 0 当作通过。负测 [negative-tests.txt](r3/negative-tests.txt) 的“错列、缺前置表、预期行数不符”三类改动均被检出并拒绝（各用例 mismatched_steps 1/5/1；外层脚本 exit 0）。
- R2 旧场景文件的错误描述已在工作树中由 R3 同源生成物替换（`output/r2/retrieval-scenarios.tsv/.md`），R2 ZIP 本身保留不改，历史交接可追溯。

## 四、P1：内容补强与 BINARY/VARBINARY 因子

- 4 个空间集合类型（MULTIPOINT、MULTILINESTRING、MULTIPOLYGON、GEOMETRYCOLLECTION）各新增基础 + 变化 2 个 behavior 分支，覆盖声明、WKT/WKB、成员访问、ST_IsSimple/ST_IsValid/ST_Valid、长度/面积、空集合与负例；旧 observed 分支未批量升级。
- DROP INDEX 和 DROP TRIGGER 各新增基础 + 变化 2 个 behavior 分支，覆盖元数据消失、行数据保留、重复删除错误码、IF EXISTS、ALGORITHM/LOCK、跨库限定、触发器随表删除等。DROP TRIGGER#B5 的旧“隐式提交”证据与步骤 47 返回不符，已记录并保持 observed，下一轮需重测。
- SCALAR、ROW、IN、EXISTS 四个子查询条目各新增基础 + 变化 2 个 behavior 分支，覆盖 NULL/空集、多行 1242/多列 1241、NOT IN 含 NULL、EXISTS/NOT EXISTS、相关与非相关、行构造和 ALL/ANY。
- 新增分支与判据共 20 条，见 [new-branches.tsv](r3/new-branches.tsv)；每条均带官方章节/8.0.22 适用条件/显式预期/R3 证据。
- BINARY/VARBINARY 因子整理为 32 行、13 列的 [binary-varbinary-factors.tsv](r3/binary-varbinary-factors.tsv) 与 [Markdown 版](r3/binary-varbinary-factors.md)：覆盖长度、空串/NULL、空格与尾零、比较、唯一/普通/前缀索引、生成列、CAST、LOAD DATA；其中 8 行 behavior、27 行有实测、5 行候选未测，未改任何知识库分级，保留 69 个待核边界。

## 五、验收命令与退出码

完整命令记录见 [commands.tsv](r3/commands.tsv)，22 条命令全部 exit 0。关键结果：

- `python3 -B tools/check.py` → **0**（258 cards、1,618 branches、603 evidence、419 baseline + 184 new R1/R2/R3）
- `python3 -B tools/lint_work.py` → **0**（problems 0，warnings 0）
- `python3 -B tools/r3_evidence_coverage.py` → **0**（19,414 unique refs，2,531 R2 缺失项全部取回）
- `python3 -B tools/r3_scenario_checks.py` → **0**（12 场景，10 个独立运行）
- `python3 -B tools/r3_scenario_negative.py` → **0**（三类错误场景均在完整工作区用项目 lab/PyMySQL 复跑并被拒绝；独立 ZIP 不包含数据库与 lab，解压副本不执行该项）
- `python3 -B tools/r3_binary_factor_check.py` → **0**（32 行，证据/分支状态一致）
- `python3 -B tools/r2_filter_checks.py` → **0**
- `python3 -B tools/r2_classify_negative.py` → **0**
- `python3 -B tools/r2_scenario_checks.py` → **0**
- `python3 -B tools/r1_cli_checks.py` → **0**
- `python3 -B tools/r1_question_checks.py` → **0**
- `python3 -B tools/r1_negative.py` → **0**
- R3 新包解压后 check、lint、覆盖、场景校验、BINARY 因子、R2/R1 离线回归检查均通过，记录见 [zip-verify.txt](r3/zip-verify.txt)。场景负测和场景重新运行需要项目 lab/PyMySQL，已在完整工作区执行，见 [commands.tsv](r3/commands.tsv)；独立 ZIP 只支持离线检索、检查和已有证据校验。

## 六、交付包、待办与未完成项

- 新包：`mysql-8022-sprint8022-r3.zip`；R1/R2 包和更早的完整包保留不覆盖。
- 未完成/遗留：
  - 69 个 pending 分支（事务与锁 48、管理 15、预处理 6；涉及 30 个条目）保持待核，不作行为结论；未以清零为目标。
  - 778 个 observed、12 个 restricted、119 个 candidate 保持原级；6 个条目仍只有候选（ALTER/DROP LOGFILE GROUP、ALTER/DROP SERVER、RESTART、SHUTDOWN）。
  - 空间集合类型其余旧 observed 分支、DROP INDEX/TRIGGER 旧 observed 分支、四个子查询条目的旧 20 个 observed 分支仍未升级；需要逐条目补显式判据或重新取证。
  - DROP TRIGGER#B5 的隐式提交证据可疑（旧步骤 47 因触发器改写值返回 0），保留 observed 待重测；其他 old unknown/omissions 保留。
  - 未扩展白盒、非 root 权限、复制/组复制、实例启停、插件/组件安装或异常退出回放；R3 场景均为常规安全 SQL。
  - 复核用 R2 场景文件已被 R3 修正，但 R2 ZIP 中的旧场景仍是历史版本，后续引用请以 R3 路径为准。
- 下一轮建议：优先补 pending 69 的独立判据，再清理 DROP TRIGGER#B5 等旧 observed 分支；为空间集合类型的成员数/嵌套深度/地理 SRS 语义补测；继续补 BINARY/VARBINARY 的生成列、前缀索引、分区和 LOAD DATA 边界；把 R3 场景来源作为回归基线，新增脚本必须显式检查 `errno_ok`/`rows_ok`。
