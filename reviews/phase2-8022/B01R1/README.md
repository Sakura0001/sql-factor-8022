# B01R1 独立复核 · 限定返修范围

2026-12-16 上海时间，第 12 轮。[原始交接](../../../phase2-work/handoff/p2-b01r1.md) · [交付包](../../../phase2-work/releases/mysql-8022-p2-b01r1.zip) · [双摘要](digests.txt) · [前轮要求](../B01/README.md)

**未放行。** 前轮的四张 E 卡条件错配已经纠正。X06 和 Q09 的原始数据可保留。新加的对照说明有无效分支、未发生的读回和类型错写，且汇总数字过期。问题集中在 8 张卡的对照信息和汇总，当前无需新增数据库实验。R6 继续供使用，G1 保持通过。

## B01R2 修改清单

以下行号指 phase2-work/b01r1/tools/b01r1_mappings.py。请只在新候选副本上修订。原始 SQL、实测值、已核实的事实与原始引用等级不要改动。同步生成包内记录、绑定、E 复核表、结果卡、日志和交接。参考 [SQL 对照与运行定位](trace.json)，其中 timeline、empty 和 comparisons 分别给出原步骤、实际返回以及本版检索文字。

| 任务 | 复现与依据 | 修复标准 |
|---|---|---|
| T-BLOB | 第 50 行 P2-T-BLOB.content-length 的 r6_comparison.fact_comparison 引用了 13-BLOB#7。实际 lookup.py --branch '13-BLOB#7' --proof 返回 0 条，13-BLOB#B7 返回 1 条。当前专项脚本只对照了数组长度。 | 修为 13-BLOB#B7，保持 related。校验每个对照的事实 ID 集合、去重、claim 和条件。每个分支须存在且属于对应类型。避免将 13-TEXT#B7 这类存在但异型的 ID 混入。加不存在、异型两个临时副本反例，专项检查应非零。 |
| E-B06 | 第 104、108 行。A/binary.json 的 #13 是写前 COUNT=5，#14 报 1406，#15 切空模式，#16 再写并警告 1265，#17 才查到 6 行。 | 去掉“读回仍 5 行”。标注严格失败后未独立读回，第二次写前无另一次 COUNT，明确最终读回位置。 |
| E-V06 | 第 175、179 行。A/varbinary.json 的 #11 写前 COUNT=6，#12 报 1406，#13 切空模式，#14 写入告警 1265，#15 才查到 7 行。 | 同上，去掉“读回仍 6 行”。不得借用 X06 中独立表的写后 SELECT。两卡维持 observed / related。 |
| E-B02、E-V03 | 第 90、161 行写成“空表仍 1 行”。两份深库 len-m0-empty-and-overlong.1001 均已先插入一行空串，再写大写 A，s06 的 COUNT 为 1。 | 写成“已有一行空串，写 A 被拒后 COUNT 为 1”。保留与 R6 混合写入和小写 a 的区别。 |
| T-TIMESTAMP | 第 34、35 行将深库声明写成 DATETIME，另称两边时区不同。已查 declaration-forms 的 TIMESTAMP、TIMESTAMP(6) 成功，TIMESTAMP(7) 报 1426。range 的深库 environment 及 R6 对应运行均为 +00:00。 | 按三种声明改写，去掉无依据的时区差异。区分范围用例与单独的时区切换对照。 |
| T-JSON | 第 66、69 行。深库 context-generated-columns 实际为 b JSON 配 g JSON VIRTUAL / STORED，及 b JSON 配 g BLOB VIRTUAL。R6 #B1 中非法 INSERT 报 3140，非法 CAST 报 3141。 | 去除 INT/BINARY 错误说明，按实际 DDL 写明源列与结果列。把 INSERT 与 CAST 拆开表述。 |
| T-CHAR | 第 42、43 行把裸 A 和带空格 A 混入同一组，尾随空格不易辨认。 | trailing-overflow 的深库输入为 A 后接 3 个空格和 ABCDE，comparison 为 A、a、A 后接 3 个空格，裸 A 的 PAD 对照另列。用 HEX 41202020 或写明空格数。 |

另请按实际 findings 汇总。原交接第 40、66 行写成 25 个判断、20 个观察。现包 17 张 E 卡中有 **26 个判断，5 个可引用的关联结论，21 个观察**。E-V03 已把声明和空串拆开。17 张原 R6 卡本身均保持 observed，不得把可引用的关联结论算成整卡升级。

从干净解压的 sprint8022 执行下列只读命令，路径变量指向项目根。当前 [实测结果](links.json) 为 exit 1，修后应为 exit 0。脚本不依赖固定的通过计数。不要向原库补一个错误编号的别名。

```sh
python3 -B "$PROJECT/reviews/phase2-8022/B01R1/check_links.py"
```

## 已核实并应保留的部分

- 本次 ZIP 共 1,427 个成员，检查路径、链接和重复项后解压到独立临时目录，较 B01 无删除项，包内文件与候选同名文件逐字节一致。R6 共 636 个运行、入口和分支索引未变。仅离线复核，未启动数据库。
- [卡与构建器](cards.json) 复查 27 卡任务、依赖、来源、85 条提交日志与包摘要。临时重建 27 卡与交付一致，缺命令、命令失败、旧 ZIP、旧摘要四种坏日志均拒绝生成。日志中的 85 项与独立复跑分开计数。
- [原始比对](independent.json) 和 [环境核对](source_checks.json) 覆盖 14 份深库运行清单、199 个用例、87 个 claim 和 460 个步骤，未发现步骤差异。5 组双跑的 208 步与原始规格、已核准 8.0.22 构建和前版运行一致。未要求 DeepSeek 新增 SQL。
- [逐卡证据](evidence.json) 核对 9 种类型的 46 个深库事实和 69 个 R6 分支、17 张 E 卡的 57 个步骤引用、X06 六组和 Q09。T-INT、DECIMAL、DATE、DATETIME、TEXT 的来源和差异说明未发现阻断问题，其余 4 种类型见上表。E-B04、B05、V02、V04 的关联范围限于声明、元数据或拒绝码，E-B11 仅关联 X02 字节对照。E-B10、B12、B13、B14、V05、V10、V12、V15 维持观察。前轮 4 个错误同条件标记均已消除。
- [正反向检索](roundtrip.json) 121 个事实逐一查证，其中 101 个可引用。87 个 claim 分为 78 个完整 verified、6 个仅作来源、2 个 conflict 和 1 个 observed。新增分支错误属于嵌套的对照引用，顶层 69 个分支存在不能替代这项校验。
- X06 两轮 probe-20261216T134759Z-d10878、probe-20261216T134807Z-c7f464 各 38 步。六组都能查到模式设置与读取、DDL、种子、写前、动作诊断和写后，清理存在。Q09 的 R5 运行 probe-20261216T065637Z-be9ace 可回查会话、列宽和字符集，GBK 表情 1366 未推断写后行。深库 VARCHAR(4) 与 R5 VARCHAR(20) 分列。仍不覆盖其他长度上限、非法编码或排序全量。

[独立反例](mutations.json) 分别在一次性副本中删除 X06 单轮第 19 步告警、把两轮第 31 步诊断级别均从 Warning 改为 Note、把 R5 第 4 步列宽 20 改为 2、把第 11 步 GBK 列改成 latin1。四次均能在默认检索中定位受影响事实且标为不可引用，behavior 无该事实，反查、审计、专项各退出 1。其余独立事实在默认查询保留可引用状态。

[建议改写](suggested-text.json) 给出最小修改参考。逐条按证据核准后合入，保留原有 SQL、完整模式等信息。下轮无需新增数据库测试，不扩展范围。

## 离线复跑与回退

[离线结果](offline.json) 包含 23 项原版回归、7 项 P2 检查和[原 7 例脚本](r6-examples.json)，均退出 0，覆盖 Q01–10 和反查 27,443 步。[随包 13 个负例](b01-negative.json) 也全部拒绝。它们未发现本版嵌套引用错误，需与 check_links.py 的失败结果一并解读。无须替换 R6，回退直接使用原稳定目录。

从项目根运行 `python3 -B reviews/phase2-8022/B01R1/verify_review.py` 可核对本次留档与失败记录。要独立重采，请将本轮脚本和 dispatch.json 复制到 reviews/phase2-8022 下的另一新目录，按 B01 复现方法准备干净临时解压和示例文件。在解压的 sprint8022 目录用 python3 -B 执行新目录中的 inspect_b01r1.py、source_checks.py、compare.py、cards.py、evidence.py、roundtrip.py、trace.py、mutations.py、offline.py 和包内 tools/p2_b01_negative.py。check_links.py 的标准输出另存为 links.json。请保留旧版与旧复核结果。
