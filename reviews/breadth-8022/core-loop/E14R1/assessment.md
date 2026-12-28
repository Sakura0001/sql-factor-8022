# 第 93 轮 E14R1 · MySQL 8.0.22 XA COMMIT 与 XA ROLLBACK

[交接](../../../../breadth-work/handoff/e14r1.md) · [上轮五项](../E14/assessment.md) · [结构](check.log) · [历史](audit.log) · [返修筛查](design.log)

2 主题 10 分支、33 链接及 6 文件通过。9 个历史运行、174 次引用、123 个步骤。4 pending、4 observed、1 restricted、1 candidate。9 步有行值预期，共 11 次引用，均无分支绑定。原交付、证据和等级保留。仅审查静态文档，未运行数据库、SQL 或交付脚本。

1. COMMIT B3 的成功路径已有 END、PREPARE、COMMIT，已决重复负例另核键 1。无活动时分别对齐 xa-basic #44/46/47，#45 不增加绑定。
2. COMMIT B1 只对 5、6 过滤排序，排除了先前键 1、2。B2 同组回滚前后均查 RECOVER。阅读版补回滚前四列 [1,6,0,'e14_a3']，区分两份运行的 #25。xa-states #26 仍属于 ROLLBACK B1。
3. ROLLBACK B4 已修正 0078FF 的转换顺序，但第一组 7831 先回滚再期望查到分支。阅读版将两次读取移到回滚之前，给出二进制原始三字节预期。#17 解码异常与空集分开。核对 66 字节、最大 formatID、默认值和五个键。
4. ROLLBACK B1 已将空集放回已准备组。B2 的历史 #15 可见两分支，新设计仅准备一个，预测拒绝，具体错误码待验。核对拒绝前后和回滚后三次 CONVERT。B3 实查引擎的设计与按键对照齐备，1196 不证明行值。
5. 七组已补预检。阅读版观察者只查已有设置，最终 RECOVER 标明 c1，残留计数目标 0。受限与候选三组只保留必要历史、编号和返回码。8.0.29 的分离行为不用于本版。

[阅读入口](../../../../docs/sql-8022/core/e14r1/README.md) · [回归](verification.log)。根目录运行 python3 -B docs/sql-8022/build.py 及 python3 -B reviews/breadth-8022/core-loop/E14R1/regression.py，预期 7 组静态设计、174 次引用通过。回退先逆序还原后续批，核 installed.sha256，恢复 before 中的两份文件，将 xa_finish_cases.py 与 core/e14r1 移出归档，重建并核 before.sha256。

**修正后的本地阅读版通过文档验收。** 重建一致，418 个相对链接、20 条检索样本和 1043 项网页渲染通过，冻结 1394 项未变。累计 116/221 个主题、864/1381 个分支。未新增实测。
