# B01 独立复核 · 退回局部修正

2026-12-16 上海时间，DeepSeek Harness 第 11 轮。[交接](../../../phase2-work/handoff/p2-b01.md) · [预览包](../../../phase2-work/releases/mysql-8022-p2-b01.zip) · [交接和 ZIP 摘要](digests.txt) · [56 个批次文件摘要](b01-pinned.txt)

**B01 暂不放行。** 27 张卡都有交付，当前包有四张 E 卡把不同条件标为同条件，且两个独立反例可使检索在依据失效后仍推荐断言。A03 的 13 张卡保持通过，R6 继续供使用。仅返修 B01，暂缓 B02、B03 和 G2。

## 要求 B01R1 修复的三项

1. **E 卡同条件判断错误。** [逐卡原始记录与匹配依据](evidence.json) 中，E-B06 的 A/binary.json 第 15–17 步、E-V06 的 A/varbinary.json 第 13–15 步明确设置空 sql_mode。两份深库 deep-len-m4-overlong-loose 的原始用例第 7 步都设为 NO_ENGINE_SUBSTITUTION。两个会话都观察到 1265，不能由此标记 same_condition_deep。严格组也要核对完整模式、已有行和输入形式，例如 R6 的 v4 写前有 6 行，而深库在空表中写入。E-B02 第 20 步与 E-V03 第 18 步写小写 'a'，深库写大写 'A'，字节 61 与 41 不同。R6 是混合写入空串和 NULL 后有两行，深库是单行空串。现有记录顶层 citable=false 正确，但下游会读取 findings、verdict 和 citable_claim_ids，不能只改文案。
   
   对照 B01 的 build_b01_data.py 和 phase2.py 的 E 复核逻辑，逐项显式列两侧模式、列定义、输入、前置行、操作和读回范围。不同或未知的条件保留 observed / related，仍可按深库自身条件单独检索原结论。拆开 DDL、写入、告警和行集，避免扩大可引用范围。E-B11 如只引用 X02 的字节重复键对照，保留额外主键、写入序列与字面量差异说明。同步从明细计算汇总和绑定，以真实反例阻止相近条件重获同条件标记。不要求为提高可引用率新增实验。

2. **X06 告警未参与检索和通用审计。** 在一次性复制件 phase2/evidence/runs/x06-overlong-b.json 的第 19 步去掉 warnings，将 warning_count 设为 0。查询 P2-X06.ignore-strict 加 --phase2 --proof --citation behavior 仍返回该事实且 citable=true。先反查再审计都退出 0，只有 p2_b01_checks.py 正确退出 1。phase2.py 的 _validate_p2 和 tools/p2_reverse_validation.py 的 norm 漏查告警。两轮各自与独立 criteria 核对操作、sql_mode、建表、写前、错误码、即时诊断级别与代码、写后，并比较两轮关键结果。不要将模式设置时的 3135 当作写入告警。需覆盖单侧告警消失和双侧同时改错。保留原始实测不改写。

3. **Q09 缺少会话和建表证据绑定。** 在另一复制件的 work/evidence/R5/charset/charset-boundaries.json 第 4 步仅把 VARCHAR(20) 改为 VARCHAR(2)，不动第 5、6 步。P2-Q09.utf8mb4-emoji 仍以 VARCHAR(20) 可引用，反查、审计、专项检查均退出 0。请从冻结 R5 原始来源核定 run_id、构建、SQL 与预期，关联第 3 步 SET NAMES、第 4 或 11 步 DDL、相应写入与读回。第 14 步已有 GBK 中文行，限定 1366 的语境，不补写失败后的未知行集。深库 VARCHAR(4) 要能追到自己的建表环境。X06 同样绑定建表和种子步骤。

后两项见 [反例脚本](mutations.py) 和 [真实结果](mutations.json)。验收应在默认 --proof 下明确点出失效事实、禁止引用，behavior 不得返回该事实，反查、r6_audit 和专项检查均退出非零。未受影响的其他事实可独立保留。负例只在临时副本执行，禁止按记录总数或特定错误输入硬编码成功。

## 逐卡复核

- 9 张类型卡共 46 个完整事实，核对 69 个 R6 分支 ID、名称、状态和引用等级，逐事实比对深库原文与全部选中步骤。边界与对象组合已具备。小修建议把 9 张卡的 gaps 首项从嵌套数组展平为字符串，便于与 A03 的字符串列表一起读取。r6_comparison 目前主要列出分支及通用说明，建议补上对应事实的条件差异和可复用范围。

| 类型卡 | 事实 | 对照重点 |
|---|---:|---|
| T-INT | 4 | 严格越界、非数值、生成列 |
| T-DECIMAL | 5 | 精度、范围、标度与生成列 |
| T-DATE | 4 | 范围、非法日期与生成列，下界分歧单列 |
| T-DATETIME | 5 | 上界、小数秒与生成列，下界分歧单列 |
| T-TIMESTAMP | 5 | 范围、时区与生成列 |
| T-CHAR | 6 | 尾空格、比较、二进制映射与生成列 |
| T-BLOB | 5 | 长度、上限、前缀索引与生成列 |
| T-TEXT | 6 | 长度、上限、前缀索引、字符集与生成列 |
| T-JSON | 6 | 非法输入、类型、提取、限制与生成列，SQL NULL 和 JSON null 未升级 |

- 17 张 E 卡逐项核对 57 个卡内步骤引用、25 个判断，均可回到 R6 原始 SQL。E-B02、E-B06、E-V03、E-V06 按问题 1 返修。E-B04、E-B05、E-V02、E-V04 限于声明、元数据或拒绝码。E-B11 限重复键对照。E-B10、E-B12、E-B13、E-B14、E-V05、E-V10、E-V12、E-V15 保留观察，尤其不得由 V05 推出其他行格式的容量结论。
- X06 / Q10 的 probe-20261216T134759Z-d10878 与 probe-20261216T134807Z-c7f464 各 38 步。原件六组结果符合判据。严格 INSERT、UPDATE 报 1406 且保留原行，严格 INSERT IGNORE 及空模式三组均警告 1265 并写入 41424344。两轮均有清理。问题 2 涉及判据执行。
- Q09 原件中 UTF-8 表情为 1 字符 4 字节，GBK 中文为 1 字符 2 字节，GBK 表情报 1366，另有深库 utf8mb4 VARCHAR(4) 中文 1 字符 3 字节。列宽和缺口须分列。问题 3 涉及引用条件。

## 核验依据与复现

ZIP 1,426 个成员，路径和链接检查通过，无 A03 成员丢失，所有文件与候选目录同名文件逐字节相同。A03 旧证据、R6 636 个运行和入口索引保持不变，1,394 项冻结文件未变。本轮未启动新数据库，使用已有封存记录和交付的双跑资料。

- [原始比对](independent.json) 与 [来源环境](source_checks.json) 核对 14 个深库运行的封存清单和 8.0.22 构建，199 个用例、87 条 claim、460 个步骤均无原文差异。5 组 P2 双跑共 208 步，按规格和两次实际结果核对。
- [结果卡](cards.json) 复核 84 条提交日志和 27 张卡的来源、依赖、退出码、摘要。重建与原卡一致，缺命令、失败命令、旧 ZIP 或过期摘要全部拒绝。[双向查询](roundtrip.json) 覆盖 121 个事实，其中 101 个标为可引用。87 条 claim 中 78 条完整 verified，6 条仅作来源，2 条 conflict，1 条 observed。[自带 6 项负例](b01-negative.json) 全部通过，未覆盖新增反例。
- [离线复跑](offline.json) 独立执行 R6 的 23 个检查、P2 的 7 个检查和[七例脚本](r6-examples.json)，全部退出 0。Q01–08 的原回归通过，Q09、Q10 原件可检索，仍须修复证据缺失时的行为。反查覆盖 27,443 步。提交的 84 条日志与本次独立运行分开统计。

从项目根执行 `python3 -B reviews/phase2-8022/B01/verify_review.py` 检查存档和已复现的失败。重新采集时复制本目录脚本和 dispatch.json 到同级新目录，勿覆盖评审原件。解压 B01 到 /tmp 下的新目录，把 reviews/deepseek-loop/R6-77f2be41b546/ 中的 examples.py、quickstart.md 放在解压出的 sprint8022 上一级。进入该 sprint8022 后用 python3 -B 依次执行新评审目录下的 inspect_b01.py、source_checks.py、compare.py、cards.py、roundtrip.py、evidence.py、mutations.py、offline.py 和包内 tools/p2_b01_negative.py。mutations.py 会生成两个临时副本并记录反例，脚本退出成功只表示采集完成，需看 mutations.json 的各项结果。回退直接使用原 R6。
