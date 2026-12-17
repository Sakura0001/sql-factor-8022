# MySQL 8.0.22 · 多模型实施和验收总纲

**当前唯一目标为 MySQL 8.0.22。当前交付的是分工计划。目标版本的已核实行为数为 0。** 仓库原有的 417 例来自 8.0.45，供迁移和检索回归。不得复用原有的版本结论、预期错误、字符集数量或测试通过率。

[第一批任务和派工提示词](start.md) · [任务索引](index.tsv) · [完整 JSONL](tasks.jsonl) · [交付与审核规范](review.md) · [进度台账](progress.json)

## 如何派给另一个模型

给它项目文件和一个任务 ID 即可。工作目录为项目根。先运行以下命令，Python 3.9+ 标准库即可，无须 MySQL、网络或额外依赖。

```sh
python3 plan/dispatch.py check
python3 plan/dispatch.py status
python3 plan/dispatch.py ready --owner 实施 --limit 5
python3 plan/dispatch.py show B01
```

`show` 只取一张完整卡，包含前置任务、输入路径、范围、动作、判据、产物、交接位置和是否可派。顺序由 depends_on 决定，文件行号和批次字母只用于导航。实施者读取被分配的卡及相关依赖，避免把整个 JSONL 塞进上下文。不能运行脚本时，从 JSONL 按 id 精确匹配并随卡附上这份说明和依赖产物。

## 任务数量与分工

| 分组 | 问题数 | 卡数 | 执行与验收内容 |
|---|---:|---:|---|
| [环境 E](source/environment.tsv) | 14 | 56 | 配置、模式、连接、引擎、依赖能力 |
| [类型与编码 T](source/types.tsv) | 79 | 316 | 数据值、声明与存取、转换、字符集和排序规则 |
| [对象 O](source/objects.tsv) | 91 | 364 | 表、列、生成列、索引、约束、分区、触发器、视图、例程、事件 |
| [函数 F](source/functions.tsv) | 102 | 408 | 函数族、运算符、参数签名、单位、变体与判定 |
| [语句 S](source/statements.tsv) | 94 | 376 | 查询、DDL、DML、表函数、预处理、并发状态、计划和表达式位置 |
| [平台和清单 B/I](source/core.psv) | — | 46 | 版本、契约、执行器、索引、模型查询、Datasette、补卡 |
| 白盒映射 W | — | 6 | 构建来源、函数位置、条件及可获得的覆盖证据 |
| 试点关卡 G | — | 3 | 最小闭环、查询界面、版本问题 |
| 分域复核 A / 发布 P / 最终复核 FINAL | — | 11 | 五份分域检查、五份发布集合和最终审计 |
| **总计** | **380** | **1,586** | **1,197 张实施卡，389 张规划方复核卡** |

每一行 TSV 是一个具体问题，依次为 slug、标题、固定条件与变量、候选对照、观察和判据、排除边界。一个问题可能对应多条 SQL、多组具体用例。380 是本版的问题数，不能解释为 380 个函数或全部 MySQL 行为。I01–I10 从源码和手册清点未映射的签名与特性，B30 做双向对账，明确剩余边界。

**四个独立交付阶段**。以 `O-gen-index-pilot` 为例，可直接执行 `python3 plan/dispatch.py show O-gen-index-pilot-C` 预览。

| 后缀 | 谁做 | 本例怎么做 | 写入范围 |
|---|---|---|---|
| -D | 实施模型 | 定义基列 b、生成列 g、索引目标、存储方式与定义路径，区分来源和假设 | catalog/8022/ 下该包的 JSON |
| -C | 实施模型 | 在空表固定 VARBINARY(4) → BINARY(4)，VIRTUAL / STORED 各走建表内定义与 ALTER 添加索引，共四格 | 该包的场景插件及计划 |
| -E | 实施模型 | 在已验收的 8.0.22 实例逐格执行。能建则写 A、改 B、查元数据及新旧键匹配；拒绝则检查阶段及残留 | 该包独立的 run_id 目录 |
| -R | 规划方 | 复核四格、独立复跑、核对实际结果和结论范围；区分“定义成功”和“优化器选用” | 复核意见和可引用的结论草稿 |

D、C、E 提交后由规划方逐卡核验交付资格。R 专门做跨阶段事实审查。G、A、FINAL 也只由规划方处理。P 只能发布获得批准的结论。任务通过、SQL 被接受、事实可发布是三个独立维度。

## 执行顺序

1. **A 批 46 张**。先开 B01～B05。B01→B06/B07→B08 负责目标实例身份；B03→B09～B11→B12/B14 负责数据与插件边界；B04→I01～I08→I09 负责函数清单。各线按依赖推进。B18 验收执行器，B21～B29 提供查询和界面。B 前缀是基础任务编号，与批次名分开。
2. **B 批 51 张**。12 个试点问题的 48 张卡和 3 个复核关卡。能做的设计和静态工作可以提前做。优先完成下表中 G01 所需问题，目标实例未就绪不得改用其他版本。
3. **C 批 1,472 张**。剩余 368 个问题。设计及用例可提前并行。目标库批量实测须先通过 G01。多会话、绑定协议等另有执行依赖。先按实际需求挑选，禁止为了凑数量自动全跑。
4. **D 批 17 张**。6 张源码关联和覆盖核对、5 张分域复核、5 张批准结论发布、1 张总验收。未取得匹配覆盖报告时保留未知，不声称分支命中。

| 试点方向 | 包 ID | 优先核对 |
|---|---|---|
| 二进制写入 | T-value-empty、T-binary-padding | G01，SQL NULL、空串、零字节以及定长补齐 |
| 函数 | F-str-substring | G01，输入单位、起点、主测与辅助角色 |
| 生成列与索引 | O-gen-target、O-gen-index-pilot | 先做无索引基线，再验 G01 四格 |
| 声明边界 | T-binary-width、T-binary-varwidth | 比较可空性、实际列声明及写满回读 |
| 字符集 | T-charset-inventory、T-charset-alias、T-charset-pairs | 先取清单，再按实际别名逐对验证 |
| 版本疑问 | O-trigger-read-new-gen、S-prepare-context | 以 8.0.22 独立验证，不以旧样本定结论 |

## 交接边界

- 规划方负责派单、审查、退回、验收和台账。实施模型只写卡片 outputs 和 handoff。目录以斜线结束，目录内部按该包组织。公共约定变化需提出补卡，不能并行改同一文件。
- 仅规划方维护 [progress.json](progress.json)。开始为空。运行 ready 不会抢占任务。派单前由唯一调度者记录分配，多个模型不可同时领同一卡。独立工作区通过任务 ID、提交摘要和所依赖的产物修订交接。
- 规划方在 `assigned`、`submitted`、`blocked`、`rework`、`accepted` 中登记状态，ref 指向分配说明、提交或判定。accepted 必须有 reviewer，并经实际检查。脚本只计算依赖，不替人核实引用和签名。未登记且前置都接受的卡为 ready。
- 依赖失效时，下游 accepted 在查询中成为 suspended。返工前将内容受到影响的下游显式转为 rework，防止上游重获批准后旧结果被误用。已分配或已提交的卡也必须检查 unmet。提交与批准时核对依赖产物摘要。各状态样例见 [审核说明](review.md)。
- 每个包按 32 例以内分片，采用一次性实例、合成数据与有界执行。初始单工作包串行实测，事务对照最多两连接；优先采用卡内更短时限。长清单提供带确定性编号的子批次清单。跨环境、版本、构建和模式分别记账。无法按卡完成时交代缺口，不得以未运行代替否定结果。

## 版本依据与计划维护

优先核对 [上游版本文件](https://github.com/mysql/mysql-server/blob/mysql-8.0.22/MYSQL_VERSION)、[8.0.22 发行说明](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html)、[函数登记](https://github.com/mysql/mysql-server/blob/mysql-8.0.22/sql/item_create.cc)与[语法文件](https://github.com/mysql/mysql-server/blob/mysql-8.0.22/sql/sql_yacc.yy)。[8.0 函数手册](https://dev.mysql.com/doc/refman/8.0/en/built-in-function-reference.html)跨补丁更新，不能单独证明目标行为。尤其核对[不可见列](https://dev.mysql.com/doc/refman/8.0/en/invisible-columns.html)、[括号查询](https://dev.mysql.com/doc/refman/8.0/en/parenthesized-query-expressions.html)和[字符集别名](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-utf8mb3.html)。这些都是候选及版本筛选依据，最终以目标实例证据判定。

优先级为用户指定范围、当前总纲与任务卡、早期设计稿、旧样本。冲突时报告给规划方。工具仅管理本计划，未实现业务执行器或数据库版本拦截。原 lookup.py 和 lab/run.py 不具备目标验收资格。

仅规划方新增任务时维护 source/ 和 dispatch.py，再执行 `python3 plan/dispatch.py build` 重新生成 index.tsv、tasks.jsonl。不得复用旧 ID 表示其他问题。调整范围后重新确认受影响的审核结果、计划分母和本文数字。所有时间预估在 G01 测量各阶段耗时和返工率后更新。
