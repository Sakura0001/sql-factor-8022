# W01 · 全量名称与手册入口对账（MySQL 8.0.22）

W01 在 W00 只读基础上补充 **名称/别名 → 逐名检索**、**HELP 8.0.22 → 条目/章节**、**第 13–15 章节点 → 条目** 的增量对账。只写 `breadth-work/w01/`；不改 W00、R6、计划、reviews 或官方原件。本轮无数据库测试，无 Git 提交/推送。

## 文件

- `data/sections.jsonl` — 第 13/14/15 章全部 402 个 Info 节点（55/93/251 下级 + 3 章根）；含直接引用、相关链接、R6 manual-check 状态、版本排除、HELP 主题、未映射原因、实例/证据层。
- `data/help-map.jsonl` — 8.0.22 HELP 全部 688 主题；primary / alias_secondary / manual_only / 实例外 / 元数据 / 缺口分组；只含名称、分类、URL、定位和链接，不含 HELP 描述原文。
- `data/corrections.jsonl` — 16 条别名增补（17 个别名）+ 64 条 HELP 次级映射纠正；不覆盖 W00 原条目。
- `data/gaps.jsonl` — 64 个未直接映射的 13–15 节点 + 49 个未解决 HELP 主题 + HELP 日期、预编译/行为分层说明、版本排除核对；共 117 条。
- `tools/build_w01.py` — 独立从本地 Info/HELP/R6 manual-check/函数快照/W00 计算并写入本目录 data/ 与 logs/build.json。
- `tools/lookup_w01.py` — 只读增量查询入口：按名、ID、kind、category、section、HELP 主题、gaps、search、list；未知返回 `unknown` 并附 `gap_hits`。
- `tools/verify_w01.py` — 独立重算与逐名逐别名路由、探针、分层、HELP/章节/缺口断言。
- `tools/negative_w01.py` — 副本反例：漏别名、错绑、文档误升行为、错 HELP 链接；无关 SUBSTRING/ABS 正常。
- `logs/` — build/verify/negative/commands、W00 verify/UI、冻结清单、独立 census、查询 smoke 和干净解压 clean-verify。

## 用法

```sh
python3 -B breadth-work/w01/tools/lookup_w01.py 'COUNT DISTINCT'
python3 -B breadth-work/w01/tools/lookup_w01.py --id 13-BLOB
python3 -B breadth-work/w01/tools/lookup_w01.py --kind type BLOB
python3 -B breadth-work/w01/tools/lookup_w01.py --category 数据类型 --list
python3 -B breadth-work/w01/tools/lookup_w01.py --section 15.1.20.8
python3 -B breadth-work/w01/tools/lookup_w01.py --help-topic 'COUNT DISTINCT'
python3 -B breadth-work/w01/tools/lookup_w01.py --gaps MERGE
python3 -B breadth-work/w01/tools/lookup_w01.py --stats
python3 -B breadth-work/w01/tools/verify_w01.py
python3 -B breadth-work/w01/tools/negative_w01.py
```

## 来源分层

- **8.0 系列手册**：本地 Info 覆盖至 8.0.46；`sections`/`gaps`/`corrections` 记录 manual_index/documented_manual，不代表 8.0.22 行为。
- **8.0.22 HELP**：688 主题，生成日期 2020-09-04；仅作文档名称/别名/定位，日期早于 8.0.22 发布 2020-10-19，存在晚到变更缺口。
- **预编译**：386 个公开函数保持 W00 的 `prepare_only`，`executed=false`；W01 不新增执行。
- **行为实测**：仅 W00/R6 已有 `citation=behavior` 分支且 `proof_scope` 条件吻合时可引用；W01 不升格任何文档条目。

## 结果摘要

- Info 全库 2,426 节点；13/14/15 共 402（55/93/251）；W00 逐字节一致。
- HELP 688：primary 575；无 primary 113；其中 64 由别名/名称次级映射覆盖并生成 64 条 correction；49 保持缺口（29 内部函数、9 企业函数、5 手册概念、2 布尔字面量、1 MERGE 存储引擎、2 元数据、1 客户端命令）。
- 名称/别名路由：W00 2,652 条 + 新增 17 个别名 = **2,669** 条逐项验证；新增别名后 `COUNT DISTINCT`、`COUNT(DISTINCT)`、`BLOB DATA TYPE`、`XA`（6 条语句）、运算符别名均命中。
- 章节：402 节点中 64 个无直接条目链接（含 12 个 R6 父子上下文、25 个章/类目索引、5 个抽象空间类、9 个全文、4 个空间分析、其余手册小节）；直接引用 R6 候选中 0 个在 W00 漏挂。
- 版本排除：保留 EXCEPT/INTERSECT/CHANGE REPLICATION SOURCE TO/INVISIBLE COLUMNS/GIPK 5 项；未发现额外晚于 8.0.22 的名称混入公开 386/37/221 列表。
