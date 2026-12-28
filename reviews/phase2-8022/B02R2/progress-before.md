# MySQL 8.0.22 第二阶段实施记录

[建设范围](../../docs/phase2-8022/README.md) · [任务卡](../../docs/phase2-8022/tasks.tsv) · [验收题](../../docs/phase2-8022/questions.tsv) · [稳定版 R6 用法](../deepseek-loop/R6-77f2be41b546/quickstart.md)

计划文档保留提案时的原文。实施状态以本目录的派工与独立验收为准。用户继续使用 R6，候选交付单列在 `phase2-work/`。

| 批次 | 主线任务 | 验收 | 最近状态 |
|---|---:|---|---|
| A | 13 | G1，Q01–08 | 2026-12-16 21:40 上海时间 [A03 独立验收通过](A03/README.md)，13/13。保留 [A01](A01/README.md)、[A02](A02/README.md) 复核记录。 |
| B | 55 | G2，累计 Q01–20 | [分批范围](A03/b-scope.json)。[B01R3 独立复核通过](B01R3/README.md)，B01 已验收 27/55，累计 40/102。保留 [B01](B01/README.md)、[B01R1](B01R1/README.md)、[B01R2](B01R2/README.md)。第 15 轮 [B02 复核退回](B02/README.md)，[14 卡范围](B01R3/B02.md)。第 16 轮 [B02R1 四类漏检已修，6 个 ID 反查待修](B02R1/README.md)。2026-12-17 04:43 上海时间已派第 17 轮 [B02R2 离线小修](B02R2/dispatch.json)，待 phase2-work/handoff/p2-b02r2.md。B03 未派。 |
| C | 34 | G3，累计 Q01–24，题外至少 4/5，原版 23 项及 7 例，离线包与回退 | 待 G2 通过 |

[首轮指令](A01/message.txt) 要求交接至 `phase2-work/handoff/p2-a01.md`。每轮记录派工、交付摘要、复验结果与返修项。检测到旧版漂移先调查，不直接覆盖。只验主线 102 张，后备 52 张另计。

从项目根执行以下只读检查。第一条比较派工时已有文件的内容，不检查新增文件。第二条检查计划自身，两者均不能代替候选包验收。

```sh
python3 -B reviews/phase2-8022/check_frozen.py
python3 -B docs/phase2-8022/check.py
```
