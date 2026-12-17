# MySQL 8.0.22 SQL 测试因子知识库 · 首周深化版 R1 交付清单

- 条目总数：258；已深化条目：258；未开始：0
- 分支状态：verified 1476、observed 51、candidate 119
- 可引用分级：behavior 669、observed 777、pending 69、restricted 12、candidate 119
- 条目级：有可引用行为 133；有基础样例 93；有深化证据 252；无基础样例但有深化证据 159
- 版本排除项：171（条目内）+ 5（排除表）；已复核预期不符记录 57 条

> verified 只表示对应 SQL 在记录的 MySQL 8.0.22 条件下真实执行。只有 citation=behavior 的分支有显式行/错误码判据，可作为行为结论引用；pending 是待核、不得当作行为结论；observed/restricted 仅作执行观察。sample_steps 是旧 93 条基础样例，深化证据在 evidence 与 branches.jsonl。

## 任务完成清单

见 output/delivery-tasks.tsv

## 已验证清单

条目级见 output/delivery-verified.tsv；观察条目见 output/delivery-observed.tsv；分支级 verified/observed/candidate 见 delivery-branch-*.tsv

## 可引用行为清单

见 output/delivery-citation-behavior.tsv（条目与分支另见 delivery-tasks.tsv）

## 待核清单

见 output/delivery-citation-pending.tsv 与 output/delivery-pending.tsv

## 未验证 / 仅观察清单

候选条目见 output/delivery-unverified.tsv；仅观察/受限分支见 delivery-citation-observed.tsv 与 delivery-citation-restricted.tsv

## 版本排除清单

见 output/delivery-exclusions.tsv 与 output/excluded.jsonl

## 预期不符复核

见 output/delivery-mismatch-review.tsv；全库 141 条见 output/r1/disagreement-triage.tsv

## 手册与实测分歧 / 待复核

见 output/delivery-divergences.tsv

## 下一轮补充建议

见 output/delivery-next.tsv；集成备注见 output/delivery-integrator-notes.tsv

## 稳定性缺陷线索（隔离实例内复现，仅归档）

见 output/delivery-defects.tsv

