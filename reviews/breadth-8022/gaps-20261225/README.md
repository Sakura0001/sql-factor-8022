# MySQL 8.0.22 因子库缺口盘点

2026-12-25，按本机文件与实际命令行查询核对。仅做静态盘点，无数据库操作，未改变原资料、验收状态或调度。下列数字衡量不同对象，不能相加或折算为产品完成率。

**可用入口**　模型查语句优先取[阅读索引](../../../docs/sql-8022/index.jsonl)的 module、path、checked_scope、gaps，再读 path 指向的文档。类型、函数、字符集和手册入口见[速查库](../../../breadth-8022/README.md)。用例引用按 branch_id 回查条件和判据。

**逐项清单**　[inventory.jsonl](inventory.jsonl) 含 1,043 条目录记录，每个 ID 一行。catalog_gaps 保留来源原话，可能包含已部分解决、重复事项和需复核的历史判断。空数组仅表示该来源未列缺口。review_hint 是本次建议。core_batch 只表示计划归属。另见 [20 个查询对照](queries.jsonl) 和[可重复执行的快照脚本](snapshot.py)。

## 一、最影响模型使用的缺口

1. **默认查询和阅读页有分歧。** 在本机直接执行 breadth-8022/lookup.py，以下五项仍能取到旧文案。网页也引用 local/catalog.js。先让查询和页面共用经审查的修正层，保留原始证据和版本出处。以 queries.jsonl 为回归样本，不能只检查是否命中。

| 主题 | 速查结果的问题 | 阅读版已有修正 |
|---|---|---|
| [CREATE TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) | 分区上限仍写 1024 | 非 NDB 单表含子分区 8192。另分服务器与引擎列数限制 |
| [UPDATE](../../../docs/sql-8022/dml/15.2-UPDATE.md) 和[多表 UPDATE](../../../docs/sql-8022/dml/15.2-UPDATE-MULTI-TABLE.md) | 语法骨架把别名放到 PARTITION 前 | 两种入口均按 PARTITION 在前，别名在后 |
| [窗口](../../../docs/sql-8022/dml/15.2-SELECT-WINDOW.md) | 默认帧只列一种情况 | 依窗口内是否排序区分默认帧 |
| [IN 子查询](../../../docs/sql-8022/dml/15.2-IN-SUBQUERY.md) | 笼统写成 NOT IN 恒为空集 | 分开标量投影、过滤、空集和行构造 |

2. **分类和别名未统一。** W00 按 category 查 DML 得 42、DQL 得 0。阅读版 module 分为写 17、读 25。建议保留旧查询兼容性并增加 module 筛选。对照 [W01R2 补充映射](../../../breadth-work/w01r2/data/corrections.jsonl)，12 个不同检索词对应的 17 条映射在默认精确查询均未命中，包括 COUNT DISTINCT、NOT BETWEEN 和 XA。XA 应关联 6 个条目。另有 TRUE、FALSE 缺独立词条，详见 [W01R2 分类清单](../../../breadth-work/w01r2/data/gaps.jsonl)。手册章节、内部函数和企业组件不能直接按遗漏计数。
3. **版本与证据。** 本地手册覆盖到 8.0.46，HELP 取自 8.0.22。保留了 5 个显式排除项，不能推断全书其余选项都适用。建议逐项区分目标版可用、后续版本、环境依赖、未知。已通过检索和渲染检查只说明能读。手册原件仅留本地。

## 二、广度和组合场景

221 个语句及用法主题均有页面，212 个为初稿，9 个仅抽查指定范围。阅读索引有 881 条缺口记录，其中 DDL、DML、DQL 共 346 条。它们包括待核对、待写例和待测事项，不能按 881 个缺失功能理解。

| 范围 | 现有 | 下一步补什么 |
|---|---|---|
| DDL | 47 篇，200 条缺口记录 | 分区交换与重组前后行集，外键动作与回滚，视图逐层检查、可更新边界，触发器副作用，生成列与索引组合，失败后的元数据 |
| DML 写 | 17 篇，55 条 | 冲突写入、IGNORE、REPLACE 对行值、影响行数和警告的差异，多表修改、导入路径与失败残留 |
| DQL 读 | 25 篇，91 条 | JOIN 与 JSON_TABLE、分组与窗口、确定性分页、子查询三值逻辑、递归终止、锁定读的双会话观察 |
| 事务与辅助语句 | 132 篇，含事务与锁 17、管理 78、复合 20、复制 10、预处理 3、工具 4 | 先补保存点、隐式提交、隔离与锁释放，接着是诊断、执行计划、参数和重准备。权限只列前提。W02F 自报 100 个环境阻塞，分布于 59 篇，未独立复测 |
| 函数 | 386 个内置名称含别名，W00 证据为 prepare_only | 补逐签名的语法、参数类型与数量、返回值、NULL、字符集、SQL 模式、版本和负例。另有 [41 条复核队列](../W02F/function-review-queue.jsonl)。9 个词法写法、5 个可加载函数、20 个本机构建未识别名称均分开，不能直接加到 386 上 |
| 类型 | 37 个类型主题、202 个选项、265 个分支 | 逐类型对照声明边界、合法与非法输入、存储与读回、比较、转换、索引、生成列和约束。原 omissions 中 24 个主题提到分区、13 个提到 LOAD DATA、12 个提到索引，存在重叠 |
| 运算符及字符语义 | 47 个运算符为手册级，41 个字符集、272 个排序规则为本机构建库存 | 运算符优先级与隐式转换。字符集的输入与转码，排序规则的大小写、重音、尾空格、排序、唯一键和跨列比较 |

## 三、交接与证据复核

- [核心计划](../core-loop/PLAN.md)有 10 批、79 主题、645 分支。[台账](../core-loop/STATUS.md)尚无整批验收通过记录。首批 7 主题的 [D01aR1](../../../breadth-work/handoff/d01ar1.md) 已于 12 月 21 日交接，本次检查 12 文件、86 分支、91 链接，结构通过，13 个已知问题位置扫描零命中。仍需语义验收。另 72 个主题尚无对应核心批交接，已有初稿仍可查。
- 例见 [CREATE INDEX I3](../../../breadth-work/d01ar1/topics/15.1-CREATE-INDEX.md)，对照表 t2 未显式指定引擎和行格式。[历史步骤](../../../sprint8022/work/evidence/R1/E-ddl/repl-core-ddl.json) 18 指定 InnoDB 和 DYNAMIC。应补齐前提，写明 768/769 的判定环境。第 23 步成功码单独不足以证明前缀长度或负例失败后无残留。
- [核心队列](../core-loop/queue.jsonl)中 399 个 behavior 分支含 176 个有预期行、130 个仅成功码、93 个含错误码且无预期行。其余 186 个 observed、41 个 pending、12 个 candidate、7 个 restricted。先补独立预期和回读方式，再进入后续实测。
- 79 主题只含 24 个 DDL、11 个 DML 写、25 个 DQL、9 个事务和 10 个辅助主题。余下 23 个 DDL 含例程、事件、表空间等，6 个 DML 为 CALL、DO、HANDLER、IMPORT TABLE、INSERT DELAYED、LOAD XML。其余类别后续分批。
- [原深度计划](../../phase2-8022/README.md) 单独计 54/102 张主线卡已通过。[B03R1](../../../phase2-work/handoff/p2-b03r1.md) 已交接，G2 未见通过记录，C 未开始。本次冻结检查 1394/1394 未变。
- 当前自动巡检显示暂停。本次没有派工。建议优先统一检索、复核首批、补完三大类文档，再按计划补函数、类型与字符语义。当前不需要靠增加数据库运行次数来解决文档入口冲突。

## 复查

在项目根执行。最后一条命令只重写本目录两份 JSONL 快照，正文为 12 月 25 日的人工盘点。

```sh
python3 -B breadth-8022/verify.py
node breadth-8022/tools/test-ui.js
python3 -B reviews/breadth-8022/reading-1221/check.py
python3 -B reviews/breadth-8022/core-loop/check.py D01aR1
python3 -B reviews/breadth-8022/core-loop/D01a/regression.py D01aR1
python3 -B reviews/phase2-8022/check_frozen.py
python3 -B reviews/breadth-8022/gaps-20261225/snapshot.py
```
