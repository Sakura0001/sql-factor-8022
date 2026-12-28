# B01R2 独立复核 · 仅修离线负例脚本

2026-12-17 上海时间，第 13 轮。[交接](../../../phase2-work/handoff/p2-b01r2.md) · [ZIP](../../../phase2-work/releases/mysql-8022-p2-b01r2.zip) · [SHA-256](digests.txt) · [58 份批次文件指纹](b01r2-pinned.txt) · [上轮要求](message.txt)

**27 卡内容核准，B01 暂缓放行。** 唯一阻塞是随包负例把检查器启动失败计为成功。R6 继续供使用。G1 通过，G2 未到验收点。本次未执行新 SQL。

## 复现和判定

- 解压到项目外临时目录后，包内 `tools/p2_b01_negative.py` 第 5、128–130 行用 `B.parents[2]` 猜项目根，向外调用 `reviews/phase2-8022/B01R1/check_links.py`，仅判断 `lc!=0`。临时目录里 Python 打不开这个文件。即便完全不改数据，这个子检查也会满足成功条件。
- [提交的干净复跑](../../../phase2-work/b01r2/logs/clean-artifacts/output__p2__b01-negative.json) 第 400、430 行两项均为 `check_links_exit=2` 且 `rejected=true`，与 [ZIP 内结果](b01-negative.json) 的 1、1 不同。正常包的独立 clean.check_links 成功，不能证明两次注入时该脚本也运行过。其余审计确实拒绝了这两项。
- [独立对照](clean-checker.json) 在同一临时副本分别使用原样、13-BLOB#7、13-TEXT#B7。原调用返回 2、2、2 且没有 JSON，正确路径返回 0、1、1，后两次准确指向 P2-T-BLOB.content-length 和注入分支。[另五项注入](branch-probes.json) 包括未登记分支、跨类型、错 claim、错条件、重复 ID，专项均按原因退出 1。[另四项注入](mutations.json) 涉及 X06 告警及 Q09 DDL，受影响事实无法作为行为引用，独立事实保留，反查、审计、专项均拒绝。
- 复现时在项目根设定 `R="$PWD/reviews/phase2-8022/B01R2"`，将 ZIP 解压到 /tmp 下新目录，进入其中的 sprint8022。为避免覆盖历史记录，将评审脚本复制到与 B01R2 同级的新复核目录，令 R 指向该目录，运行 `python3 -B "$R/clean_checker.py"`。脚本针对 B01R2 留证，修复版用下述新标准。

## B01R3 唯一修改项

保持 B01R2 数据与证据逐字节不变。在新副本中将独立检查器放进包内，引用相对包路径，保留独立实现。检查正常包时要求退出 0、JSON 可解析且 errors 为空。两种错误要求退出 1、JSON 命中具体 fact_id 和坏 branch，独立 TEXT 事实可引用。检查器缺失、返回 2、异常、无效 JSON、诊断无关均应让套件失败。加一条移走临时副本中检查器的自测，确认外层拒绝。不要动历史目录。

从项目外干净目录复跑 15 个负例、链接正例、B01 专项、反查和审计。对照新包与干净结果，留退出码、实际诊断、命令和摘要。只改负例脚本、包内检查器和必要的测试输出及摘要。提供 27 卡复用清单和新旧包差异，可引用原卡与历史日志，清楚区分本次重跑项，不必重做 27 卡或新增实测。下一轮仅复核此差异及必要回归，通过后派 B02。

## 内容核准依据

- 1,427 个 ZIP 条目与候选文件逐项一致，未丢上版文件。忽略 schema 版本号，records 的变更仅在 [上轮指出的 8 张卡](../B01R1/README.md)。[结果卡复核](cards.json) 对照 86 条命令，27 张重建一致，四种坏日志都未出卡。[原始比对](independent.json) 核对 199 例、87 条 claim 共 460 个证据步骤，未发现差异。5 对运行共 208 步，版本、构建与独立 run_id 已核。[旧库比对](compare.log) 636 个 R6 证据文件未变。
- [逐步比对](trace.json) 核实 E-B06、E-V06 仅在严格失败前计数，切换模式重试后才读回。E-B02、E-V03 写 A 前有一行空串。TIMESTAMP 精度 7 报 1426，两侧初始时区 +00:00。JSON 两种生成列及 BLOB VIRTUAL 与 DDL 一致，区分写入 3140 与 CAST 3141。CHAR 输入 HEX 41202020。BLOB 已改为 13-BLOB#B7。
- [链接复核](links.json) 共 9 类、46 项对照、60 次分支引用，错误为零。17 条旧观察保留，26 条明细中 5 条可引用关联、21 条观察。[双向检索](roundtrip.json) 121 个事实中 101 个可引用，未升级冲突或观察。
- [逐卡证据](evidence.json) 中 X06 两轮 probe-20261216T134759Z-d10878 与 probe-20261216T134807Z-c7f464，各 38 步，覆盖两种模式、三种写法、写前、诊断和写后。Q09 复核 probe-20261216T065637Z-be9ace，区分 VARCHAR(20) 与深库 VARCHAR(4)，未扩展到未测列宽或所有编码。
- [离线复跑](offline.json) 原版 23 项、P2 七项、原版 [7 个示例](r6-examples.json) 均退出 0。反查 27,443 步，P2 40 条记录无错误。原 15 项负例使用提交的两套日志逐项比对，差异仅上文两处，本轮独立验证使用九个定向注入及三组路径对照。1,394 个稳定文件未变。回退直接使用原 R6。

在项目根执行 `python3 -B reviews/phase2-8022/B01R2/verify_review.py` 可核验留档、摘要及阻塞证据。收到新包后执行 `python3 -B reviews/phase2-8022/B01R2/compare_patch.py phase2-work/releases/mysql-8022-p2-b01r3.zip` 列出逐文件差异，观察输出再复跑，命令成功只代表比对完成。
