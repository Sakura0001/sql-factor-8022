# MySQL 8.0.22 · DDL、DML、DQL 因子缺口复核

2026-12-28 工作区快照，含尚未提交的阅读版。只读检查历史记录，未运行数据库、重建原库或调整任何分支的证据等级。

**建议先补查询结果断言和写入后的状态检查。** 现有语句目录没有明显整章遗漏。最可能让回归漏报的是分组、窗口、DDL 后的结构和冲突写入后的行值。最容易造成误报的是把某一初态下的锁、优化器行为或分区边界写成通用规则。

[89 主题逐项统计](topics.tsv) · [709 分支的缺口、判据和后续检查](branches.jsonl) · [111 分支的相邻回读清单](review.tsv) · [26 组写法检索](terms.tsv) · [静态复查脚本](audit.py)

## 一、覆盖到哪一层

以[阅读索引](../../../docs/sql-8022/index.jsonl)的 `module` 分类，核对[广度目录](../../../breadth-8022/data/catalog.jsonl)、`core_review` 指向的文件、分支 ID、证据等级、绑定步骤和 R6 原始结果。写路径沿用库内的 17 项，含 CALL、DO、HANDLER。章节、主题、分支、SQL 步骤各有自己的分母。

| 模块 | 主题 | 原分支 | 有行预期 | 仅成功码 | 含错误码、无行预期 | 仅观察 | 候选 | 受限 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DDL | 47 | 346 | 73 | 74 | 53 | 112 | 31 | 3 |
| DML 写 | 17 | 188 | 75 | 67 | 35 | 8 | 3 | 0 |
| DQL 读 | 25 | 175 | 64 | 1 | 22 | 88 | 0 | 0 |
| 合计 | 89 | 709 | 212 | 142 | 110 | 208 | 34 | 3 |

- 89 个核心主题均为 `core_review.status=document_checked`。概览的独立 `status` 只有 9 项抽查通过，80 项仍标初稿。两层需分开读取。第一个 DDL 批的 7 个核心页在 `breadth-work/d01ar1`，不能只扫 `docs/sql-8022/core`。
- 前三列判据互斥，共 464 个 `behavior` 分支。先看有无 `expect_rows`，再看是否全部为成功码。错误码能证明相应负例。预期行也可能只是一行计数、元数据或管理结果。例如分区 B6 绑定的是 ANALYZE 返回，不能据此推断分区内的数据。212/709 不能解释为功能覆盖率。
- 709 个分支共引用 8,278 个独立步骤，`behavior` 绑定其中 1,376 个，显式 `expect_*` 字段只有 `expect_errno` 和 `expect_rows`。原响应可有 affected、warnings、columns 等字段，尚缺这些字段的统一直接断言。另有 9 个 observed 保留已作废的判据引用，不能用 `criteria_steps` 非空替代等级判断。
- 32 个分支没有历史步骤引用，DDL 30 个，DML 2 个。35 个 `next_check` 为空，涉及实例管理、表空间、可加载函数、IMPORT 等。两组有重叠，部分是有意隔离的环境条件。保留 CTAS B6、外键 B9、TRUNCATE B5 的受限标记。
- [本地手册目录](../../../breadth-8022/data/sections.jsonl)中 15.1、15.2 下共 89 个子节点，按[版本排除表](../../../sprint8022/output/excluded.jsonl)去掉 4 项，余下 85 个节点均至少有一个 `manual_nodes` 链接。这里只核章节映射，未穷举语法产生式。不可见列、自动生成的不可见主键和 [INTERSECT、EXCEPT](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) 不列为 8.0.22 正例缺口。手册的函数、优化器、分区和 InnoDB 章节另计。

## 二、优先修正的四组预期

| 位置 | 当前问题与依据 | 建议验收 |
|---|---|---|
| [CREATE INDEX，44、99 行](../../../docs/sql-8022/ddl/15.1-CREATE-INDEX.md#L44) | “不可见索引不被优化器使用”漏了 `use_invisible_indexes`。默认关闭，开启后可纳入候选，见[官方说明](https://dev.mysql.com/doc/refman/8.0/en/invisible-indexes.html)。 | 同一唯一索引可见与不可见、开关关与开，分别核 IS_VISIBLE、重复键拒绝、按主键排序的行集、候选索引。不要断言一定走该索引。 |
| [INSERT SELECT，27、71、90 行](../../../docs/sql-8022/dml/15.2-INSERT-SELECT.md#L71) | 把源行共享锁写成必然。[历史 #36–40](../../../sprint8022/work/evidence/E2/version-misc-extra.json) 是同表读写，竞争更新先超时再成功。[InnoDB 锁规则](https://dev.mysql.com/doc/refman/8.0/en/innodb-locks-set.html)明确 READ COMMITTED 下普通源表检索为一致性读。 | 先拆成独立源表和目标表，无触发器、外键或额外锁定子句。分别在 RC、RR 下由另一连接改命中源行和无关行，核等待、释放、重试、目标行。最后另测同表形态。 |
| [WITH RECURSIVE，64、125 行](../../../docs/sql-8022/dml/15.2-WITH-RECURSIVE.md#L125) | 将深度上限写死为 1000，且 B2 说 LIMIT 不能替代 WHERE。[同一分支的原步骤 #8](../../../sprint8022/work/evidence/R1/E-dml/r1-with-recursive.json) 无 WHERE，内部 LIMIT 2 已绑定 1、2 两行。[官方说明](https://dev.mysql.com/doc/refman/8.0/en/with.html)区分递归成员限制和外层取行。 | 分别列生成行数、最终输出行数、会话深度、超时。用有界计数做对照，保留运行保护。超深按当前设置判，不能把默认值当固定终止点。 |
| [UPDATE B6 摘要](../../../docs/sql-8022/core/d02br1/topics/15.2-UPDATE.md#L18) 和 [DELETE B7 摘要](../../../docs/sql-8022/core/d02br1/topics/15.2-DELETE.md#L17) | 两处摘要写 p1 上限 MAXVALUE，正文与 [UPDATE #8](../../../sprint8022/work/evidence/R2/dml/r2-update-extras.json)、[DELETE #64](../../../sprint8022/work/evidence/R2/dml/r2-delete-extras.json) 都是 LESS THAN (6)。原种子 1–4 掩盖了差异。 | 按历史初态校正摘要。另建 MAXVALUE 对照，加入 5、6。按 [RANGE 规则](https://dev.mysql.com/doc/refman/8.0/en/partitioning-range.html)区分 6 无承接分区与落入 p1，核失败残留。 |

前三组在 `breadth-8022/lookup.py --kind statement` 也能检出。后续修正要同时检查生成源、阅读页和速查输出，保留原始运行。第四组在核心对照页，属于不同入口。

## 三、哪些可以先复用

142 个仅成功码分支中，138 个引用范围内另有通过的预期行，111 个进一步满足“同一运行、同一连接、成功后紧接 SELECT 或 SHOW、在该分支引用范围内、行预期通过且未绑定到本分支”。其中 DDL 53、DML 57、DQL 1。[清单](review.tsv)共 115 对步骤，按分支去重为 111。**这是一份人工复核队列**。逐条核目标对象、初态、事务和所读字段，不能按相邻关系自动升级。

| 分支 | 可以复核的事实 | 不能从这一步推导的事实 |
|---|---|---|
| [ALTER TABLE B2](../../../sprint8022/work/evidence/R1/E-ddl/repl-alter-table-instant-scope.json) | #5、#6、#7 分别为 INSTANT_COLS=0、加列成功、INSTANT_COLS=3 | 列默认值、旧行读回、并发 DML 是否受阻 |
| [冲突更新 B1](../../../sprint8022/work/evidence/R1/E-dml/r1-insert-odku.json) | #18 成功，#19 已有 (1,11) 的独立预期。#20、#22 是新动作 | 不能把 #21、#23 的行归到 #18，也不能由最终值反推影响行数 |
| [UPDATE B2](../../../sprint8022/work/evidence/R1/E-dml/r1-update.json) | #26 已是 a=11，#27 执行，#28 预期 (1,12,12) | #29 改的是另一行。验证赋值顺序应以相同种子分别重置 |

对另外 110 个含错误且无行预期的分支，也有 47 个引用过其他通过的行预期。需另审是否覆盖“失败后结构和数据不变”。无行预期的负例无需一律补行。

## 四、建议补的因子组合

下表按重复使用价值排序。“补断言”表示已有设计或观察，“补组合”表示当前语句分支不足以判定整个过程。组合都是后续测试设计，未计作新实测。

| 优先级 | 因子与已有入口 | 最小对照和判定目标 |
|---|---|---|
| P0 · DQL | [分组](../../../docs/sql-8022/core/d03ar1/topics/15.2-SELECT-GROUP-BY.md) 7 分支和[窗口](../../../docs/sql-8022/core/d03ar1/topics/15.2-SELECT-WINDOW.md) 8 分支均无绑定结果行 | 复用现有种子。分组对照真实 NULL 与 ROLLUP NULL、GROUPING 位、HAVING、空输入、函数依赖与 ONLY_FULL_GROUP_BY。窗口按 id 核分区累计 10/30/5、不分区 10/30/35、同值默认帧 30/30/35。 |
| P0 · DQL | [IN B4](../../../docs/sql-8022/core/d03br1/topics/15.2-IN-SUBQUERY.md#L71) 存在未裁定的结果差异 | [历史 #7 与 #10](../../../sprint8022/work/evidence/D/in-values-source.json) 直接多行 VALUES 返回 1–4，包派生表返回 1、2。对照常量列表、派生表、直接形式，先固定非空整数，再单独引入 NULL、重复、空输入。区分投影真值与过滤行。保留观察等级，先复验再归因。 |
| P0 · DDL | ALTER TABLE 24 分支中 16 个仅成功码，分区变更 11 个中 8 个仅成功码 | INSTANT、INPLACE、COPY 分别与支持的 LOCK 选项及不兼容负例配对。核列顺序、默认值、索引列序、旧行、新写入、失败后的定义。分区交换、重组、截断前后逐分区核主键多重集和全表守恒或预期差分。 |
| P0 · DML | 冲突更新 8/14、REPLACE 7/13、INSERT IGNORE 6/9、UPDATE 8/14 仅成功码 | 相同种子分开测新增、改值、同值、两唯一键命中不同旧行、批次中途失败。取响应、紧接诊断、再读终态与触发器顺序。按 [CLIENT_FOUND_ROWS](https://dev.mysql.com/doc/refman/8.0/en/insert-on-duplicate.html) 拆开同值更新的 0 与 1，另查自增、回滚、其他连接所见。 |
| P0 · 跨模块 | [锁定读 B7–B9](../../../docs/sql-8022/core/d03ar1/topics/15.2-SELECT-LOCKING-READ.md) 和 UPDATE、DELETE 并发 | B8/B9 无竞争，不能证明跳锁。一个连接持有指定行，另一连接分别验证 NOWAIT、SKIP LOCKED、正常等待。锁定单行和范围分开。释放后重试，核漏行与恢复。限制锁等待及客户端时间，失败回滚并清理。 |
| P1 · DDL | 外键、CHECK、生成列、触发器、视图 | 外键 RESTRICT/CASCADE/SET NULL 分别命中真实父子行，核子表和日志。CHECK 的 TRUE/FALSE/UNKNOWN × ENFORCED 切换与存量违规行。生成列改基列后核表达式索引。双层视图 LOCAL/CASCADED 分别经 INSERT 和 UPDATE 核基表残留。 |
| P1 · DDL | LIKE、CTAS、临时表、重命名、删除、原子 DDL | 对比复制后的类型、NULL 属性、默认值、索引、约束与数据。两连接同名临时表与普通表切换。多对象失败按对象逐个核名称、依赖、行与事务标记，区分语句原子性和隐式提交。 |
| P1 · DML | [UPDATE B6](../../../docs/sql-8022/core/d02br1/topics/15.2-UPDATE.md#L130) 只改普通列。多表更新、删除各有 5 个仅成功码 | 改分区键跨界、目标无分区、目标唯一键冲突分开核旧区、新区与回滚。一对多匹配用更新计次、来源取不同值。无确定来源时不写死某个值。多表删除同时对比目标和只读表。 |
| P1 · DML | LOAD DATA 15/15、LOAD XML 9/9 已有行预期 | 先核输入字节能否复原，再对照 LOCAL/服务端、字符集、空字段与 NULL、缺列、重复键、坏行在首中尾。逐项查响应、诊断和部分写入。优先补文件样本及校验值。 |
| P1 · DQL | WHERE、JOIN、子查询、集合、分页 | 加 LIKE ESCAPE、NOT BETWEEN、IS UNKNOWN、IS NOT TRUE/FALSE，分别核三值投影与保留行。外连接比较 ON 与 WHERE、重复匹配及 NULL 补行。集合核类型、排序规则、重复次数。分页固定快照与唯一尾键，对照 OFFSET 和按键续查。 |
| P1 · DQL | 聚合与窗口函数的语句级因子 | GROUP_CONCAT 的 DISTINCT、排序、截断与警告。多列 COUNT(DISTINCT) 加 NULL。补 [LAST_VALUE、CUME_DIST、PERCENT_RANK](https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html) 的同值组、单行分区、默认帧与整分区对照，浮点比较给容差。 |
| P1 · 跨模块 | 多值索引、JSON 更新与表函数 | 按下节链接复核类型库。建索引前后、修改数组后和回滚后分别核三种谓词的主键集。JSON_TABLE 加嵌套数组、空数组、缺路径、JSON null、类型不匹配、序号及 LEFT JOIN 补行。 |
| P1 · 跨模块 | 优化器开关、索引访问、预处理 | [8.0.22 派生条件下推](https://dev.mysql.com/doc/refman/8.0/en/derived-condition-pushdown-optimization.html) 开关对照，选不可合并的聚合派生表，分别放分组键和聚合列条件。另测排序索引偏好、半连接、物化与 DDL 后重准备。结果多重集为主，计划和重准备计数另记。 |
| P2 · 专项 | FULLTEXT、空间索引、复杂分区 | [全文查询](https://dev.mysql.com/doc/refman/8.0/en/fulltext-search.html) 补自然语言、布尔模式和查询扩展，固定停用词及分词配置。空间补包围盒命中但精确关系不同、边界点、SRID。分区补多列 RANGE/LIST、KEY、子分区的路由与裁剪。 |
| P2 · 环境 | 事件、例程、HANDLER、IMPORT、表空间、SERVER、日志文件组、可加载函数 | 区分定义保存与实际调用、返回集与副作用、句柄与对象生命周期。引擎、组件和文件条件独立登记，环境不具备时保留候选，避免将环境错误解释为语法结论。 |

## 五、散落的证据与未命中的写法

[写法检索表](terms.tsv)逐层比较主题正文、原分支主动作、后续设计、引用的 SQL、已绑定的 SQL 和整个 R6 历史。匹配忽略大小写并允许词间空白，仅看字面。命中可能只是计划、辅助查询或错误示例，未命中不排除同义表达、参数或其他独立库。函数名称清单和预编译记录另计。

- `JSON_SET` 命中 R6 的 20 个 SQL 步骤，三类语句引用中为 0。[类型记录 #74–77](../../../sprint8022/work/evidence/R1/E-types/json.json) 已有更新后 JSON 内容和存储指标预期。可先补 UPDATE 到该证据的关联，再验证索引维护和回滚。
- `MEMBER OF` 在 R6 命中 33 步，三类语句只引用 1 步，绑定命中 0。[历史 #26–34](../../../sprint8022/work/evidence/R1/json-b.json) 含建索引前后计划和不同谓词输出。按[多值索引说明](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)分别设计成员、包含、重叠语义，不能假定这三种结果相同。
- `JSON_TABLE` 在 R6 命中 28 步，三类引用 6 步，绑定命中 0。[历史 #26、28、31](../../../sprint8022/work/evidence/R1/json-c.json) 已有序号、嵌套路径和异常列候选。按 [JSON 表函数版本规则](https://dev.mysql.com/doc/refman/8.0/en/json-table-functions.html)区分 JSON null 和路径缺失。
- `use_invisible_indexes`、`derived_condition_pushdown`、`prefer_ordering_index` 在[历史 #23](../../../sprint8022/work/evidence/S3/select-derived-lateral.json) 的开关返回值可见，检索的 R6 SQL 文本中均无显式开关名。上述三种窗口函数、全文布尔模式及查询扩展在 R6 SQL 也未命中，适合新增独立对照。
- 旧[手册增补未拆项](../../../breadth-work/w02ar2/data/uncovered.jsonl)还列了标识符长度与转义、完整分区定义、列类型及程序体等。建议先核各自专题，再决定是否新增分支，避免重复建设。原深度库和[第二阶段候选](../../phase2-8022/README.md)没有混入本次分母。

## 复查与回退

在项目根执行，默认只读取现有文件，不依赖数据库。预期本次快照 PASS、速查校验 PASS、冻结清单 1394/1394 不变。

```sh
python3 -B reviews/breadth-8022/ddl-dml-dql-20261228/audit.py
python3 -B breadth-8022/verify.py
python3 -B reviews/phase2-8022/check_frozen.py
```

脚本的 `--write` 仅刷新本目录四份数据文件。`branches.jsonl` 按分支保留原 gap 和 next_check，引用按文件和步骤去重，保留 invalidated 标志。报告为人工复核快照，不会随脚本自动更新。回退时移走本次独立审查目录即可。
