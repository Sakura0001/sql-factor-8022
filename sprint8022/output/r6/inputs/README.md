# MySQL 8.0.22 首周版 R5 独立验收

DeepSeek Harness「sql因子」原会话第六轮，2026-12-16 15:29 提交 [交接文档](delivery-r5.md)。R5 可以开始试用。核心证据与上轮纠错通过，模型自动引用前还有两处会影响结果的检索问题。R6 仅做一次小范围修复和交付。

## 现在怎么用

在解压后的 sprint8022 目录运行。第一条查二进制类型，第二条查 VARBINARY 去重的独立事实，第三、四条查 gbk 和本轮实际读回。第五条查 INSERT 遇到唯一键冲突时的变化。

```sh
python3 -B lookup.py 13-BINARY --branches --proof --citation behavior --step-limit 100
python3 -B lookup.py --factor V08b
python3 -B lookup.py gbk
python3 -B lookup.py --run probe-20261216T065558Z-3804bb --seq 111
python3 -B lookup.py "INSERT ON DUPLICATE KEY UPDATE" --branches --proof --citation behavior --step-limit 100
```

使用 R5 时，条目按分支 claim_review 的 target_facts 与 criteria_steps 取证，二进制事实单独核对 fact_citation 和 criteria_refs。仅引用 behavior 下有对应判据的具体事实。观察、候选、受限、待核可用于出题。不要仅凭 verified、同次运行的 referenced_by 或未筛选的候选 SQL 写断言。

## 已验收的范围

- [包和正向引用](proof.json) 与 [解压检查](checks.txt)。独立 R5 ZIP 的所有包内文件与当前工作树逐字节一致，19 项离线检查均退出 0。R4 ZIP 摘要与上轮相同，原 634 份证据均未改变。419 份基线无变化。636 份运行共 27,443 步，均记录同一 8.0.22 构建。19,730 个唯一分支步骤引用及 2,595 个行为判据引用能从正向查询全部取回。引用数按分支计，同一步可被多分支引用。
- [独立实测](replay.json) 与 [独立清单](inventory.json)。审阅并锁定 R5 两个新增 SQL 集合的摘要后，在新建、禁网、私有 socket 的核准 MySQL 8.0.22 上独立重放 250 + 27 步，返回行和错误码差异为 0。没有重跑其他 634 份历史证据。41 种字符集的列声明、ASCII 写入、HEX 和元数据对应。37 种 SET NAMES 成功，ucs2、utf16、utf16le、utf32 返回 1231。272 个排序规则的 ID、所属字符集、PAD 属性与清单一致，比较语义没有逐个实测。
- [专项复核](focus.json)、[因子与反查](verify.json)。41 条二进制事实的判据和观察引用均可取回，22 条 behavior、19 条 observed。VARBINARY#B4 当前写明 61、6100、6120 和重复 61 报 1062。二进制缺口和 ALTER TABLE、ODKU 指南已改正。25 个同 SQL 多种返回码的分支有逐项复核表，7 个改写了条件和结果。例子包括 INT#B6 严格模式改为无符号时报 1264，空模式下负值转为 0。未逐条复审其余 323 个自动生成的行为说明。
- [统计](summary.json)。258 个条目均有手册、语法、分支和因子字段。至少含一项可引用行为的有 133 个，类型 37/37、DDL 36/47、DML 42/42、其他 18/132。1,646 个分支里 669 个 behavior，777 个 observed、69 个 pending、12 个 restricted、119 个 candidate。11 个 DDL 缺口已单列。手册对照表列 293 项，260 项直接引用、28 项关联父子主题、5 项版本排除。未对照官方逐条穷尽所有语法，也不能把条目数当作独立命令数。

## R6 验收范围

[CLI 实际结果](cli.json) 由 [cli.py](cli.py) 产生。[verify.py](verify.py) 用原始分支引用和运行记录独立计算预期。以下命令在 sprint8022 目录执行。

### 1. 单步反查要精确

lookup.py 的 _run_result 先按路径聚合 referenced_by，之后仅对 steps 做序号过滤和分页。当前 referenced_by 实为整次运行的分支列表。按全量数据推算，若将其视作单步引用，27,443 步中有 22,443 步会多列分支，其中 5,948 步自身没有任何分支引用。此为集合推算，实查以下例子。原始证据本身未因此出错。

- `python3 -B lookup.py --run work/evidence/A/binary.json --seq 10` 返回 7 个分支，按原始 evidence 仅 13-BINARY#B1、#B2 两个。
- `python3 -B lookup.py --run work/evidence/R4/binary/binary-facts.json --seq 5` 显示 #B8/#B9/#B10，实际分支引用为空。此步是 B01 的独立事实判据，不能挂给三个分支。
- 修复后每步按 (run,seq) 关联，顶层 referenced_by 为返回页各步分支并集。若保留全运行汇总，请另命名并说明。独立因子判据与观察可另列 factor_refs，勿塞入分支。以分支 evidence 反向展开集合为准，全量校验。覆盖路径和 run_id、连续/非连续 seq、空页、多页、过滤组合。可在内存取索引批量比对，避免开数万个进程。

### 2. 按事实过滤不能悄悄失效

`python3 -B lookup.py --factor all --citation behavior` 退出 0，实际返回 41 行，含 19 行 observed。单查 `--factor V02 --citation behavior` 也会返回 observed。query 在 factor 分支提前返回。按 fact_citation 过滤，behavior 应为 22、observed 为 19、其他为 0，指定 ID 不匹配要明确空结果。与 --proof 组合后仍应一致。其余不适用的组合显式报错或告知，不能静默忽略。保留无筛选时 41 条及原分级。

### 3. 收尾修复同名歧义和回查

`BINARY --branches --proof --limit 1` 首项只有 charset:binary，缺少类型 detail。按 13-BINARY 能取正确结果。建议精确条目名优先，保留另两项并用 kind 区分。gbk 能查到 charset:gbk，但按返回 ID 或 gbk --category 字符集查询均为 0，排序规则也一样。支持两种 ID 回查及明确分类检索，41+272 个名称和 ID 应指向各自同一记录，未知名称返回空。无需新增搜索平台。

### 交付条件

限于上述检索改动、回归和短使用指南。保留 ZIP、历史交接、原始证据和评审目录，不做白盒、大范围升级或特殊环境操作。可复用实测证据，无需新数据库运行。交付独立 mysql-8022-sprint8022-r6.zip，在解压副本验证新用例和既有离线回归，给出真实退出码与未验证范围。完成后在原会话明确回复 sprint8022/output/delivery-r6.md。满足这些条件即申请首周基础版验收。
