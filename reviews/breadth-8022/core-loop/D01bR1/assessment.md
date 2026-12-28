# D01bR1 文档复核 · MySQL 8.0.22

2026-12-26 第 50 轮。[交接](../../../../breadth-work/handoff/d01br1.md)与[交付清单](delivery.sha256)对应。D01b 和 D01bR1 两份交付各 14 个文件原样保留。[结构检查](check.log)通过 7 个主题、3 个专题、59 个分支、106 个本地链接，冻结 1394/1394。47 个 behavior 中 25 个仅绑定成功码，14 个含行集，8 个含错误码无行集。11 个 observed、1 个 restricted 均未升级。

**采用范围**　仅采用[审查方修订后的阅读版](../../../../docs/sql-8022/core/d01br1/README.md)。原件仍有下列问题，不能直接作为生成用例的依据。阅读版由 [core_notes.py](../../../../docs/sql-8022/core_notes.py) 按封存交付重建，保留所有引用等级与步骤。以下均为文档复核，本轮未执行 SQL。

| 主题 | 对照原始判据及修订 |
|---|---|
| 外键 | F1 显式和自动索引分开。F2 正文与 B12 已把 1、2、3 分作目标、被引用对照和未引用键，原页第 14 行仍误写未引用 2。阅读版同步修正，补两次回滚前后父子查询。R1/E-ddl/foreign-key-new 第 11 步只证明 c1 建表成功。 |
| 外键反例 | F3 的单列 99、F4 不再重复插父 2、F5 约束名、F6 具体定义均已核。R2/readback/foreign-key 第 15 步分区对象是子表。第 20、23、24 步是 child9 建成、删父键 30 报 1451、子键仍 30。阅读版区分该记录与使用键 1 的候选。B9 仅作受限引用。 |
| 维护分区 | P1 补齐 PARTITION，P2 分读 p2a 和 p2b。阅读版改用 p3 实际 COUNT，TABLE_ROWS 只参考。R1/E-ddl/repl-alter-table-exchange-partition 第 7–9 步核两侧行集，第 22 步是准备，23 才绑定 1736。repl-alter-table-partition-combos 第 26、27 步是另一个列匹配的 1731 场景。 |
| CREATE VIEW | V3 初态语法已改，repl-create-view 第 32 步只验更新成功。V4 和阅读版摘要指向 repl-core-ddl 第 65 步的 GROUP BY 加检查选项报 1368，另列简化候选。 |
| ALTER VIEW | A3c 以本地手册 view-check-option 第 27.5.4 节为据，三组 a=5 依次写入但不可见、拒绝、拒绝，a=15 为正例。A4 先清理首笔写入。repl-alter-view 第 23 步 1368 以第 12、19 步为前提。 |
| DROP VIEW | repl-drop-view 第 7 步已有依赖 v2，第 10 步为 B1/B4 共用的唯一成功码。无依赖另设库。D2 在 IF EXISTS 前读失败残留。 |
| CREATE TRIGGER | T1 三表分别插入一次，BEFORE 表匹配 B/create-trigger 第 10 步的 (1,11)。T2 单次插入，T3 保留 8.0.22 不支持 IF NOT EXISTS 的边界。原 T5 第 166 行按 tag 等于 update 统计，无法匹配 update 10->70。阅读版按 R2/readback/trigger 第 20–21 步使用前缀并核完整值。 |
| DROP TRIGGER | R2 与 R4/drop-trigger/trigger-tx 第 7、9、12、15、19 步一致。R3 已明确默认库、跨库限定名以及目标触发器删除前后的计数。 |

[联合检查](verification.log)和[阅读版摘要](installed.sha256)记录本次状态。回退时在独立副本采用 [before](before) 中原 build.py 和 ddl-scenarios.md，排除新增 core_notes.py 与 core/d01br1，重新生成阅读版并核 before.sha256。后续批次勿直接覆盖。

```sh
r=reviews/breadth-8022/core-loop
python3 -B "$r/check.py" D01bR1
python3 -B docs/sql-8022/build.py
python3 -B "$r/D01bR1/regression.py"
python3 -B reviews/breadth-8022/reading-1221/check.py
python3 -B reviews/phase2-8022/check_frozen.py
```
