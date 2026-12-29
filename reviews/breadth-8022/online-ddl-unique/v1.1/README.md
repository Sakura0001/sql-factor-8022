# 在线 DDL 唯一键冲突测试计划 v1.1

**通过前必查**　按[逐项核对表](ddl-unique/pack/validation.tsv)和[正确性核验](ddl-unique/CORRECTNESS.md)对完整数据、索引定义与实际访问、约束写入、事务及重连结果。返回 OK 不能直接判通过。

[完整计划](ddl-unique/PLAN.md) · [变更与判据](ddl-unique/HISTORY.md) · [28 项优先操作卡](ddl-unique/pack/first.md) · [增补明细](ddl-unique/pack/history.tsv) · [分发说明](ddl-unique/START.md)

此目录是 2026-12-28 分发版 db-test-transfer@fb3ae4d 的独立增强副本。原始 700 项、四组分工和任务编号保留，新增 384 项。无需原分发仓库或网络即可查阅和自检。未改动原分发版或本仓库的 debug-v2 草稿。两份设计有重合，不能合计覆盖。

## 设计维护

`snapshot.py` 从本仓库读取历史表与基础目录，在此副本内更新源快照。`ddl-unique/tools/build.py` 使用快照生成清单。涉及来源、任务或编号变化时，在新副本中更新设计、分母、断言和说明，检查对比后再发新批次。已开始的旧批次保持不变。

在本目录执行以下命令即可校验现有版本并生成独立压缩包。压缩包只含 ddl-unique 目录下的设计、样例和离线工具，不含 work。

```sh
python3 -B ddl-unique/tools/desk.py verify
python3 -B ddl-unique/tools/selftest.py
python3 -B package_plan.py
```

包内的原始来源表是日期快照，后续库更新不会自动改变本次分母。重新取数时先在隔离副本执行 `python3 -B snapshot.py`，再执行 `python3 -B ddl-unique/tools/build.py --write`。按 23 个族复核新旧差异，不能直接沿用旧版本覆盖数字。
