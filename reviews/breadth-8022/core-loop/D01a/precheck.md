# D01a 独立验收基准

2026-12-21 · 本页在交接前从 W00、R6 和阅读版独立核出，用于审查交付。未验收 DeepSeek 成品，未运行 SQL。

[阅读版修正回归](../../reading-1221/check.py)通过，221 主题、核心 164 个本地链接、115 个辅助主题快照，9 个主题文档抽查有明确范围。建表边界、UPDATE 语序、窗口默认帧和三条判据说明已在阅读层纠正。冻结基线 1394/1394。结构检查器用临时夹具做过正常输入、缺分支、重复分支、篡改等级、篡改判据共五种检查。

| 主题 | 行为分支数 / 总数 | 只绑定成功码 | 必核证据及判定边界 |
|---|---:|---:|---|
| CREATE TABLE | 17/19 | 6 | B1 的 B/create-table-columns.json 第 64 步只绑定 1050，首次成功建表与列定义需另核。B16 为候选，区分服务器和引擎限制。 |
| ALTER TABLE | 19/24 | 16 | B1 的 R1/E-ddl/repl-alter-table-columns.json 第 5、9 步分别为 0 和 1060。B2 的 INSTANT 成功码不能证明没有等待或原数据正确。B13 保持候选。 |
| CREATE INDEX | 10/10 | 1 | B1 的 B/create-index.json 第 83 步仅绑定 1061。B8 成功码不能证明前缀长度读回。 |
| DROP INDEX | 2/7 | 0 | B6 的 R3/ddl/drop-index-basic.json 第 5 至 7 步核对目标索引计数 1、删除成功、计数 0。B1 至 B5 只保留观察。 |
| GENERATED COLUMN | 7/9 | 3 | B1 的 R2/readback/generated.json 第 4、6 步核对 VIRTUAL GENERATED 和行值。B9 仅确认 ALTER 成功。 |
| CHECK | 10/10 | 2 | B1 的 R1/E-ddl/repl-check.json 第 5 步核对 SHOW CREATE TABLE。B10 只绑定成功码，不能代替读回或证明所有 NULL 组合。 |
| AUTO_INCREMENT | 4/7 | 0 | B1 的 R2/ddl/auto-increment.json 第 4 步核验列属性。区分自增值分配、最终存储、连接状态与回滚。 |

验收时用原始步骤和对照数据核实各行，保留历史观测与绑定判据的区别。不得把上表当作交付通过记录。
