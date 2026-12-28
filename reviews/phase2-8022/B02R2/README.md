# 第 17 轮 B02R2 独立验收

**通过 14 卡。** B01R3 与本轮合计 41/55，含 A 的主线累计 54/102。B03 尚需 13 个组合和 G2，未验收 B 整批。用户继续用 R6。[本轮交接](../../../phase2-work/handoff/p2-b02r2.md) · [交接和 ZIP 的 SHA-256](digests.txt) · [后续范围](B03.md)

## 问题闭环

- [版本差异](delta.json) 对比两版所有事实，保留原别名，新增的 6 个 ID 与 [前轮失败集合](../B02R1/roundtrip.json) 完全一致。代码按最终 facts 追加去重。[独立精确查询](routes.json) 普通与 behavior 共 348/348 符合预期。例 `python3 -B lookup.py --phase2 P2-F-HEX.internal-zero --citation behavior --proof` 可直接取到父卡的该事实与双侧步骤。复核提交的移除 1 个及 6 个映射日志，分别出现 2 和 12 个预期错误。
- [独立双向查询](roundtrip.json) 174 个事实中可引用 154，受限 20。87 个 claim 中 78 可引用、6 仅作来源、2 冲突、1 观察。限制没有被放开。
- [旧反例重跑](b02-negative.json) 错绑按 hex.basic 从 #5 改为 #6，确实发生变化。错绑、缺侧、错版本、错排序规则均拦截。[另做四项破坏测试](mutations.json) 改种子、删警告、改会话、同时篡改规格与双跑预期及结果，目标均失效，反查、审计、专项分别退出 1，独立 C00.binary 正常。另核提交的 11 项反例结果。保守限制保留，COUNT.total 失效后普通查询仍可判断 COUNT.group 有效，behavior 整卡过滤为空，指南已说明。
- [14 卡逐条复核](cards.json) 与 [53 项判据](criteria.json) 均通过。HEX 和 CONCAT 分清原函数组 #5–6、#12 与增量 #5、#6 的输入和引用。IFNULL 原 #34–38 与增量 #8–10 确为不同表、同构同种子，方括号来自 CONCAT。SUM #68 的 COUNT(*) 和 COUNT(n) 在 A 组为 3 和 2，在 B 组为 2 和 1。其余卡的核查沿用[上轮逐卡记录](../B02R1/README.md)，核实引用、SQL 和步骤没有变化。C00 仍限 8/272 个规则。

## 复核边界与复现

检查脚本后在项目外全新解压，1,352 个文件与候选逐字节相同，相较前包新增 5、变化 16、删除 0。旧记录和本轮文件分别核对 669 和 [52 项](b02r2-pinned.txt)，可变进度页使用[派工时快照](progress-before.md)。R6 冻结清单 1,394/1,394 未变。

[独立核验](independent.json) 比对 199 例、87 个 claim、460 步，差异 0。16 次既有运行共 586 步，版本、构建、步骤、条件、诊断及成对结果沿用，运行文件逐字节相同。本次无新数据库实测。复核 [Q01–08 相关结果](independent.json) 与 [旧主题及 Q09–10](evidence.json)，Q11–20 留待 G2 联合验收。[本轮离线调用](offline.json) 包含 [R6 七例](r6-examples.json)、审计、反查、A 和 B 专项与链接检查，均退出 0。未独立重跑全部 23 项旧回归，参考 [B02R1 完整记录](../B02R1/offline.json)，G2 再跑全套。核对本轮交接的 108 条日志记录及退出码，未把它们计为独立执行。

项目根运行 `python3 -B reviews/phase2-8022/B02R2/verify_review.py` 只读复查，预期退出 0。精确路由可在新解压的 sprint8022 下运行上一轮的 [check_routes.py](../B02R1/check_routes.py)。其余审查脚本会写同目录产物，后续轮次应复制再运行。回退可继续使用原 R6，B02R1 仍留档。
