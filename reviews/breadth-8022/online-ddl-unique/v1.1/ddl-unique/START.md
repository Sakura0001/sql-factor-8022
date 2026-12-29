# 在线 DDL 唯一键冲突测试计划 v1.1

**通过前必查**　按[逐项核对表](pack/validation.tsv)和[正确性核验](CORRECTNESS.md)对完整数据、索引定义与实际访问、约束写入、事务及重连结果。返回 OK 不能直接判通过。 本版修改了验收字段与计划摘要。用于新批次，运行中的批次使用原包。

[全量计划](PLAN.md) · [本次范围与调度](HISTORY.md) · [28 项优先操作卡](pack/first.md) · [384 项增补](pack/history.tsv) · [1,084 项总表](pack/jobs.tsv)

使用 Python 3.9+ 标准库，在解压后的 ddl-unique 目录工作。离线工具不连接数据库。只传设计和工具，所有执行记录留在内网。

## 先检查材料

```sh
python3 -B tools/desk.py verify
python3 -B tools/selftest.py
python3 -B tools/desk.py show HC04-tail-abort
python3 -B tools/desk.py ref natural-first-1-auto-rows
python3 -B tools/desk.py template HC04-full-abort --branch retained
python3 -B tools/desk.py check session/example/A02.json
```

## 主会话只选一个范围

|本次目的|首次初始化|A|B|C|D|合计|
|---|---|---:|---:|---:|---:|---:|
|保留昨天的批次，只跑新增任务|`python3 -B tools/desk.py init-extra du11h`|152|170|42|20|384|
|从头运行整份计划|`python3 -B tools/desk.py init du11`|369|483|171|61|1,084|

1. [主会话](session/MAIN.md)选未使用的批次号初始化，保留 STOP。不要把新包覆盖到旧执行目录。续跑只用原包和原批次，不重复初始化。
2. 把 [A](session/A.md)、[B](session/B.md)、[C](session/C.md)、[D](session/D.md) 分别交给四个执行会话，附共同批次号。按[契约](session/CONTRACT.md)确认专库、构建、证据和停止规则，再由主会话放行。
3. [结果格式](session/RESULTS.md)适用于两个范围。仅增补示例使用 `python3 -B tools/desk.py summary du11h` 和 `python3 -B tools/desk.py gate du11h`。全量模式换成自己的批次号。增补批次通过只说明本批记录已齐备，旧任务按原批次独立验收。

[资料预检边界](PREFLIGHT.md) · [初始主题及选项](source/factors.tsv) · [历史来源](pack/origins.tsv) · [组合覆盖](pack/matrix.tsv)
