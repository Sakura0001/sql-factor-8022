# B01R3 独立复核 · B01 通过

2026-12-17 上海时间，第 14 轮。[交接](../../../phase2-work/handoff/p2-b01r3.md) · [离线候选](../../../phase2-work/releases/mysql-8022-p2-b01r3.zip) · [SHA-256](digests.txt) · [上轮阻塞](../B01R2/README.md) · [B02 工作范围](B02.md)

**上轮的离线误判已消除。** B01 的 9 张类型卡、17 张观察复核卡和 X06 共 27 张通过。与 A 的 13 张合计 40/102。G2 仍待 B02 及 B03 完成后验收。R6 继续供使用，回退时直接使用原目录。

## 交付差异与复用

- 对照 [逐文件差异](diff.txt)，ZIP 从 1,325 个文件变为 1,329 个，1,319 个文件字节一致，未删除文件。只变动负例执行脚本、两份新增检查脚本、测试结果与摘要。新 ZIP 与候选文件逐一比对，包内 check_links.py 与前轮独立检查器一致。
- [复用复核](patch.json) 按派工 ID 和原计划逐一核对 27 张原卡路径、摘要、版本、状态和查询 ID。检查 17 份复用文件、448 份保留文件及提交的 88 条命令记录，13 份打包输出与提交的干净目录产物一致。另核对 1,394 份稳定文件及 [本轮 25 份批次文件](b01r3-pinned.txt)。
- [逐卡证据](evidence.json)、[运行和原始步骤](independent.json)、[8 卡对照](trace.json)、[双向查询](roundtrip.json) 均在本轮临时解压目录重采，与 B01R2 结果逐字节一致。核查 199 个原始用例、87 个 claim 的 460 步，以及 5 对 8.0.22 运行的 208 步。X06 沿用 probe-20261216T134759Z-d10878、probe-20261216T134807Z-c7f464，Q09 沿用 R5 和深库各自列宽及会话条件。未新增数据库实测。
- 121 个事实中 101 个可引用。87 个 claim 中 78 个 verified、6 个仅作来源、2 个冲突、1 个观察。17 张 E 卡原等级不变，26 个判断中 5 个为可引用关联，21 个为观察。X06 仍仅限 VARBINARY(4) 的本组写入，Q09 不外推至未测列宽和编码，日期边界冲突未升级。

## 离线判据复验

[15 项负例全量复跑](negative.log) 均按预期被拦截，套件退出 0。七份独立复跑结果与 ZIP 内输出逐字节一致，包含[两项分支诊断](b01r3-checker.json)。

在项目外临时目录解压，检查脚本后执行。先验正常包，再修改临时副本。新执行器按包内路径运行独立检查，按退出码、结构化诊断及查找结果判定。

- [链接检查](check_links.log) 正常退出 0、errors 为空，核实 46 项对照、60 次引用。不存在的 13-BLOB#7 与跨类型 13-TEXT#B7 均准确报出 P2-T-BLOB.content-length，独立 TEXT 事实仍可引用。
- [五项故障自测](b01r3-selftest.json) 中缺失、返回 2、异常、无效 JSON、无关诊断均使外层退出 1。[独立补测](independent-probe.json) 另用 13-BLOB#342 验证未预设的坏分支，正确指向该 ID。对负例检查器模拟缺失、有效诊断但退出 2、错分支、错事实、坏 JSON、错查找结果、空诊断，七种均不被记为通过。
- [专项](b01-checks.json)、[反查](reverse-validation.json)、[审计](r6-audit.json) 通过，反查 27,443 步，40 条记录和 87 个 claim 无错。原 23 项与 7 例沿用 B01R2 独立复验和本轮提交的干净日志。本轮仅独立复跑与补丁相关的检查、证据与检索。

## 交接摘要勘误

[原交接第 58 行](../../../phase2-work/handoff/p2-b01r3.md#L58) 和原复用清单的 reused_b01r2.handoff_sha256 误写为 8f146b8d…cf02。对 B01R2 交接原件重新计算得到 `507c02fc1b52327a199dfd8b44bd0097c5d2ad7a1cca8d3e74687fd66d6bb6a1`，与 [上轮留档](../B01R2/digests.txt)、派工及保留清单一致。已生成 [校正清单](reuse-manifest.corrected.json)，只改这一项。原件保留，未改任何证据、结论或 ZIP。此处为历史文档摘要抄录错误，不影响本次 ZIP 校验。后续交接从文件直接计算并核对。

## 复现

项目根运行 `python3 -B reviews/phase2-8022/B01R3/verify_review.py` 验证存档，另运行 `python3 -B reviews/phase2-8022/check_frozen.py` 核对稳定目录。独立重跑时先把本轮复核脚本和 dispatch.json 复制到同级新目录，避免覆盖本次记录。在临时目录解压并进入 sprint8022，使用 python3 -B 运行包内 tools/check_links.py、tools/b01r3_selftest.py、tools/p2_b01_checks.py、tools/p2_reverse_validation.py、tools/r6_audit.py、tools/p2_b01_negative.py。复核脚本 independent_probe.py、inspect_b01r2.py、evidence.py、roundtrip.py、trace.py 在同一临时工作目录使用绝对路径调用，复用的卡位于 b01r2。

下一批仅做 [B02 的 14 张卡](B02.md)，未启动 B03、G2、C 或 52 张后备卡。

保留清单含动态进度页。派发第 15 轮后，按交接时的哈希核对 [派发前快照](progress-before.md)，其余 447 份继续直接核对。
