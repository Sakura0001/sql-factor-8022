# Q01 速查验收 · MySQL 8.0.22

2026-12-26 第 48 轮。对[交接](../../../../breadth-work/handoff/q01.md)及[交付清单](delivery.sha256)静态复核。审查方修订后本地接入通过。检索专项独立计数，不增加核心主题。未运行候选实现或候选自测，未连接数据库、发布或推送。

- 比对 W01R2 的 12 词 17 个目标、阅读版 221 项模块与 5 处文案，候选中的多份修正数据一致。候选替换范围会波及 15.2-IN-SUBQUERY#B2 的 observe，且网页另需同步副本。改用[单份修正数据](../../../../breadth-8022/data/q01.json)和[共用读取逻辑](../../../../breadth-8022/tools/reading.py)。限定 7 个阅读字段，同步处理别名与模块，原分支整对象不变。保留行大小限制，补齐 NOT IN 左值 NULL 和空集条件、窗口帧适用范围。网页由原构建器生成，首次切模块清除预填示例。
- [独立结果](verification.log)覆盖[对照集](../../gaps-20261225/queries.jsonl)。CLI 与网页各 20 项通过。XA 命中 6，DDL 47、DML 写 17、DQL 读 25，旧 category DML 42。1043 个 ID 顺序一致，1646 原分支和等级不变。隔离空目录重建后原始数据及网页资源逐字节一致。网页使用 DOM 模拟，未做真实浏览器交互与样式验收。未新增 TRUE/FALSE 独立词条。上游模块与别名如有变化需重核快照。
- 重查时在项目根执行下列命令。历史输入摘要限接入前使用，[接入快照](installed.sha256)只适用于本次版本。回退时在独立副本按 [before](before) 路径覆盖 7 份源文件，排除新增的 breadth-8022/tools/reading.py 和 data/q01.json，运行旧的 breadth-8022/tools/build.py 与 docs/sql-8022/build.py，再用 before.sha256 比对，避免覆盖后续批次。

```sh
r=reviews/breadth-8022/core-loop
shasum -a 256 -c "$r/Q01/delivery.sha256"
python3 -B "$r/Q01/rebuild_check.py"
python3 -B "$r/Q01/check_reading.py"
node breadth-8022/tools/test-ui.js
python3 -B breadth-8022/verify.py
python3 -B reviews/breadth-8022/reading-1221/check.py
python3 -B reviews/phase2-8022/check_frozen.py
```
