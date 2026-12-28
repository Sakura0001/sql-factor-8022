# MySQL 8.0.22 · 补充测试用例

[语句目录](../README.md) · [机器可读的全部步骤](index.jsonl) · [135 项 SQL 清单](checklist.tsv)

247 组独立 SQL 设计，247 组在目标构建两轮实测通过。按 `simple_cases` 关联[完整索引](index.jsonl)。原始分支和函数预编译状态保持不变。

[组合参数表](matrix.tsv)覆盖写入冲突 72 组、NULL 与优化器 32 组、触发器 24 组、事务快照 12 组。

共 3183 步，清理另列。覆盖原清单中的 14 个补充点、精确写法和额外回归场景。每例按设计与两份记录逐步比较。未核实的项目保留候选状态。清单列出每个检查点的步骤范围，需从该用例第一步开始执行。

各例隔离。双会话用例按步骤标记切换连接。预期错误需分步处理，不能把整页作为遇错即停的脚本。表与视图只在空测试库中创建，DDL 不依赖事务回滚清理。

| 用例 | 步骤 | 核对重点 |
|---|---:|---|
| [RANGE + KEY](part-rk.md) | 16 | 按 k 定父分区，按 b 定子分区。四个子分区用 UNION ALL 保留重数，核每个 id 恰好出现一次。对比 9 与 10、未覆盖的 20、跨区更新与删除。同一父分区中给相同 b 插入不同 k 的配对行。按父分区与 b 核主键集合和命中的子分区数，包括跨区更新的 id=2。KEY 桶号不写死。 |
| [LIST + HASH](part-lh.md) | 14 | 按 k 定父分区，按 b 定子分区。四个子分区用 UNION ALL 保留重数，核每个 id 恰好出现一次。对比 9 与 10、未覆盖的 20、跨区更新与删除。两个 HASH 子分区以非负整数的奇偶分桶。 |
| [LIST + KEY](part-lk.md) | 16 | 按 k 定父分区，按 b 定子分区。四个子分区用 UNION ALL 保留重数，核每个 id 恰好出现一次。对比 9 与 10、未覆盖的 20、跨区更新与删除。同一父分区中给相同 b 插入不同 k 的配对行。按父分区与 b 核主键集合和命中的子分区数，包括跨区更新的 id=2。KEY 桶号不写死。 |
| [创建多表视图](view-join.md) | 10 | 两张不同的基表，一对多内连接。未匹配的两侧行均不展示。只更新明细一侧，分别核两表和视图。 |
| [删除全文索引](drop-fulltext.md) | 15 | 分别走 DROP INDEX 与 ALTER TABLE。每次从索引存在开始，核元数据、全文匹配和原始行。删除后无其他全文索引，再删除与再搜索分别判错。 |
| [默认值大小边界](default-width.md) | 10 | VARCHAR(3) 的默认值依次取 2、3、4 个字符。用中文区分字符数与字节数。超限后重新读元数据、写入并核旧行。 |
| [Hash Join](hash-join.md) | 10 | 连接键无索引。开关两侧都应保留 2×2 次匹配，NULL 不等值连接。计划和行集分开判。仅 on 侧出现哈希连接且 off 侧未出现时，才算计划对照命中。否则记录计划差异或未命中，不能只凭开关宣称覆盖。 |
| [GROUP BY 相关子查询](group-correlated.md) | 10 | 相关子查询把不同的 k 映到同一个最大值，缺失键映到 NULL。先核映射，再按组大小与组内主键集合对照预聚合左连接。负例投影未分组且不由组键决定的 id。 |
| [NOT LIKE](not-like.md) | 5 | 显式转义下划线，百分号仍是通配符。比较投影三值和 WHERE 的保留行，再与不转义的写法对照。 |
| [WEEK](week.md) | 2 | 显式指定周模式，避免依赖 default_week_format。跨年周对照允许第 0 周的模式 1 与 ISO 模式 3。 |
| [DAYOFYEAR](dayofyear.md) | 1 | 比较平年与闰年的三月一日，并核闰日、年首、年末和 NULL。 |
| [REPLACE 字符串函数](replace-str.md) | 2 | 区分大小写，替换所有不重叠的匹配，含多字节、删除与 NULL。与写表语句 REPLACE 分开。 |
| [FLOOR](floor.md) | 1 | 负小数向负无穷取整。用精确十进制比较向下取整和向零截断。 |
| [RAND](rand.md) | 3 | 一次生成后保存样本，再判断同种子同位置复现和半开区间。只比较同一版本内的结果，不要求不同种子必然互异，也不据此推断均匀性。 |
| [增加 VARCHAR(20) NOT NULL 列](add-varchar-not-null.md) | 11 | 向非空表追加无显式默认值的非空列。核对已有两行、列定义、20 个汉字的写入与字节数。严格模式下分别省略该列、写入 NULL 或超长字符串，失败后核对行集。 |
| [ANY 与 SOME 七种比较](quantified-comparisons.md) | 14 | 首列为左值，随后依次为 =、>、<、>=、<=、<>、!=。对照重复值、不同值、含 NULL 和空集，同时核三值投影与 <> ANY、<> SOME 的过滤结果。右侧含 2 和 4 时，左值 2 仍满足至少一次不等。 |
| [子查询内 LIMIT 对照](limit-subquery.md) | 16 | 分别对 IN、NOT IN、ANY、ALL 比较完整右集、直接 LIMIT 负例和派生表内排序取首行。完整右集是 2 和 4，派生表只返回 2。检查空结果和失败后的下一条查询。 |
| [分组与空值](reg-rb-group-1.md) | 5 | 真实 NULL 构成一组。用 COUNT(v) 和 COUNT(*) 区分空值与行数。 |
| [ROLLUP 与真实 NULL](reg-rb-group-2.md) | 4 | 增加 GROUPING 位，显式区分真实空键和汇总空键。 |
| [ROLLUP 过滤和去重](reg-rb-group-3.md) | 5 | 仅真实 NULL 行参与分组，保留两条可区分的汇总与明细，投影去重后仅一条。 |
| [GROUP BY 排序语法](reg-rb-group-4.md) | 6 | 组内排序后缀分别验证错误码。用独立 ORDER BY 验证正例。 |
| [HAVING 与聚合别名](reg-rb-group-5.md) | 6 | 验证聚合别名、空结果、未投影字段解析。 |
| [分组模式与函数依赖](reg-rb-group-6.md) | 7 | 先验证拒绝非分组列，再按主键分组。关闭严格分组后仅检查所选 id 属于对应组。 |
| [按列位置及别名分组](reg-rb-group-7.md) | 7 | 比较相同输入下的位置引用和别名引用，另查 GROUPING SETS 与 CUBE 的语法拒绝。 |
| [窗口总和与同值排名](reg-rb-window-1.md) | 5 | 按组求和。行号用主键解开平局，RANK 与 DENSE_RANK 保留同值组。 |
| [命名窗口及继承](reg-rb-window-2.md) | 6 | 分组累加忽略 NULL，另查重复指定分区与循环引用。 |
| [ROWS、RANGE 与默认帧](reg-rb-window-3.md) | 7 | 按主键滑动与按值滑动对照。同值 10 在默认帧内共享累计和 32，空值帧返回 NULL。 |
| [不支持的帧和嵌套窗口](reg-rb-window-4.md) | 7 | 先验第二个值的正例，区分参数位置合法但未支持的语法与嵌套窗口错误。 |
| [窗口函数位置](reg-rb-window-5.md) | 8 | 分组聚合后计算总行数，按窗口行号确定顺序。WHERE、GROUP BY 和 HAVING 各自验证。 |
| [相邻行与分桶](reg-rb-window-6.md) | 4 | 首尾用 -1 标记越界，保留真实 NULL，按唯一主键分为两桶。 |
| [窗口名称与边界错误](reg-rb-window-7.md) | 8 | 分别测试未定义名称、重复定义、反向帧和零分桶。之后验证有效窗口。 |
| [DISTINCT 和窗口求值顺序](reg-rb-window-8.md) | 5 | 分别在窗口前后去重，比较重复值 10 对总和 42 和 52 的影响。 |
| [重复键冲突与事务回读](reg-conflicts.md) | 15 | 区分改值、同值与忽略。两唯一键分别命中不同旧行时检查失败原子性，REPLACE 核两删一插，回滚后核原表。 |
| [一对多匹配的更新与删除](reg-multi.md) | 19 | 同一左行匹配两条右行，左侧只递增一次。逐表验证双目标更新、单目标删除、双目标删除和回滚。 |
| [重复索引警告和视图删除回读](reg-idx-view.md) | 9 | 同一列添加两个不同名普通索引，显式核警告码和两条元数据。通过视图删除后检查基表与过滤视图。 |
| [在线加列、建索引和复制重建](reg-alter.md) | 20 | 分别核 INSTANT、INPLACE、COPY 成功路径。拒绝不兼容的 LOCK 或算法后核列、索引和旧行。不可见唯一索引仍拒绝重复值。 |
| [分区边界、重组与交换](reg-partition.md) | 21 | 先用上界 6 拒绝越界值，随后加入 MAXVALUE，再对照跨区更新、分区重组、验证交换及截断前后的主键集合。 |
| [表引擎转换与换名后的身份验证](reg-identity.md) | 13 | 用 ENGINE 核实引擎转换。用不同标记行区分同结构表交换，另查中间名称无残留。对应历史回读第 5、47 对。 |
| [递归内部行数与会话深度](reg-recursion.md) | 4 | 固定会话深度为 5，用内层 LIMIT 控制生成。另测带显式上界的超深递归与外层取行。 |
| [JSON_TABLE 层级、空值与外连接](reg-json-table.md) | 4 | 展开数组并核父子序号。区分路径不存在、JSON null、对象无法写入整数列、空子数组和空父数组。外连接保留未展开的基表行，对照内连接的实际行数。 |
| [多值索引的数组更新与回滚](reg-json-mvi.md) | 22 | 比较建索引前后、事务内修改数组后和回滚后的三组谓词。核重复元素、空数组转非空及旧元素消失。索引存在性和结果集分开检查，未限定优化器的访问路径。 |
| [GROUP_CONCAT 排序、去重与截断](reg-concat-limit.md) | 10 | 固定 ASCII 输入、排序与分隔符。逐步比较等长、截断和恢复后的字符串与警告码，并验证空输入。 |
| [同值组、累计分布与窗口末值](reg-window-peers.md) | 3 | 按分区比较同值行、非同值行与单行分区。核默认帧和全分区帧的末值。分布和百分比排名乘一万并四舍五入至整数。 |
| [NOT BETWEEN 与三值逻辑](reg-three-valued.md) | 7 | 区间两端、区间外和 NULL 分别核投影真值，再检查四种 WHERE 过滤后的主键。 |
| [外键级联、子表触发器与回滚](reg-cascade-trigger.md) | 28 | 改父键时检查两个子行。级联删除后子表日志应为空，直接删除相同子行则写入两条日志。两次回滚分别核父表、子表和日志。 |
| [CHECK 三值与存量违规行](reg-check-toggle.md) | 15 | 关闭约束后写入正数、NULL 和负数。启用失败时核对数据与约束状态，修复后再启用。批量写入中途失败须保留原行，NULL 对应 UNKNOWN 仍可通过。 |
| [虚拟列和函数索引的更新与回滚](reg-expression-index.md) | 19 | 分别核生成列名和函数键表达式。基列改值后检查旧键消失、新键命中，再回滚并核对原行与重复匹配。 |
| [同名临时表的会话隔离与 DDL 隐式提交](reg-temporary-scope.md) | 20 | A 建同名临时表遮蔽普通表。B 只看到已提交的普通行。回滚撤销两表的数据变更，临时表仍存在。删除临时表后普通表重新可见。另以普通 ALTER TABLE 核对前序写入隐式提交。 |
| [建库、切换、条件创建与条件删除](reg-database.md) | 18 | 用两个独立库确认 USE 生效。核对重建警告、删除后库名消失以及缺失对象的条件删除。 |
| [存储过程特征修改与函数调用](reg-routines.md) | 15 | 存储过程只改注释，前后用不同输入核 OUT 参数。函数核负数与 NULL。删除后分别核调用错误和元数据。 |
| [三类触发器与自增列回读](reg-triggers.md) | 20 | 用自增键关联触发器日志。先查 NEW、OLD 与事件顺序，删触发器后再写入，核日志不再变化。 |
| [普通表改名、删除列与条件写入](reg-check-table.md) | 25 | 改名后核对新旧表名和原行。严格模式下移除默认值，对照省略列与显式 NULL，核失败残留和新旧行，删除列后核列序。用不同赋值顺序更新两行，条件删除只移除命中行。删表后核目录与旧名称。 |
| [四种单层分区的行归属](reg-check-partitions.md) | 28 | 同一组输入分别核分区名称、方法、全表和分区内主键。KEY 核同键同桶，RANGE 和 LIST 核越界失败后原表。 |
| [RANGE + HASH](reg-check-range-hash.md) | 14 | 按 k 定父分区，按 b 定子分区。四个子分区用 UNION ALL 保留重数，核每个 id 恰好出现一次。对比 9 与 10、未覆盖的 20、跨区更新与删除。两个 HASH 子分区以非负整数的奇偶分桶。 |
| [单表视图增改查与删除](reg-check-view.md) | 13 | 先查单表视图，再经视图插入并读基表。收紧条件后核可见行，删除视图后基表及全部行仍在。 |
| [主键、唯一、普通和组合索引的增删](reg-check-keys.md) | 28 | 每次添加后核索引列顺序和唯一性。主键和唯一索引验证冲突拒绝。分别使用 DROP INDEX 与 ALTER TABLE 删除，核元数据消失、原行保留和约束解除。 |
| [已有数据上添加全文索引](reg-check-ft-add.md) | 6 | 向已有两行的表添加全文索引，核索引类型、列名、布尔检索的命中行和原始文本。 |
| [筛选、双键排序与偏移分页](reg-checklist-selection.md) | 12 | 用主键打破同分并列，比较完整顺序、跨同值组的一页和越界空页。核对大小写、闰日闭区间、常量列表以及 NULL 对否定谓词的影响。 |
| [左右外连接、内连接与并集重数](reg-checklist-joins.md) | 9 | 重复键产生四对匹配。左右各有一行未匹配和一个 NULL 键。核对两侧补行、内连接以及并集去重和重数。 |
| [相关存在性与 ALL 过滤](reg-checklist-subqueries.md) | 12 | 比较标量嵌套、只返回 NULL 的非空结果、按外行匹配和反匹配。核对 ALL 在右侧含重复值、NULL 和空集时的保留行。 |
| [派生表、CTE 与相关 HAVING](reg-checklist-grouping.md) | 10 | 多列分组的四个小计分别用直接查询、派生表和 CTE 验证。标量常量子查询形成一组。对照聚合阈值与相关子查询阈值，相关计数含相等及零匹配。 |
| [五种有符号整数的边界与 BIT 回读](reg-type-integers.md) | 6 | 逐列写入有符号整数的两个端点，BIT(8) 分别写入全零和全一。严格模式下单独越过 TINYINT 上界，核整行未写入。 |
| [定长、变长、二进制和多字节字符串](reg-type-strings.md) | 5 | 用十六进制区分定长补零、BLOB 内部零字节和文本尾空格。验证多字节截取、大小写、空串和 NULL 传播。 |
| [日期时间的跨年与会话时区](reg-type-temporal.md) | 7 | 核闰日、超过一天的负时间和 YEAR。UTC 跨年时刻切换至东八区后，分别核 DATETIME 和 TIMESTAMP 的日期、星期及年份。 |
| [浮点数、定点数与空集聚合](reg-type-numeric.md) | 7 | 用能精确表达的二进制分数比较浮点运算。分别核定点数、NULL、空输入下的计数、均值及极值。 |
| [枚举、集合与 JSON 构造](reg-type-structured.md) | 4 | 比较 ENUM 序号、SET 声明顺序及位掩码。按路径核构造的对象和数组，区分 JSON null、缺失路径和 SQL NULL。 |
| [持锁行、跳锁与释放后重试](reg-locking.md) | 12 | A 持有主键 2 的行锁。B 依次检查立即失败、跳过、普通等待超时。释放后必须读回全表。 |
| [插入查询的源行锁对照](reg-source-lock.md) | 21 | 固定独立源表、目标表与主键等值访问。对比 RC 和 RR 下命中行与无关行的更新、超时、提交后重试和复制值。 |
| [无类型参数 · 复用句柄](reg-edge-bind-reuse.md) | 8 | 以 1、文本 a、NULL 顺序绑定。核前两次返回的字段类型码、值及转换警告。历史不匹配另行保留。 |
| [无类型参数 · 逐值重新预编译](reg-edge-bind-fresh.md) | 12 | 以 1、文本 a、NULL 顺序绑定。核前两次返回的字段类型码、值及转换警告。历史不匹配另行保留。 |
| [二进制元数据、位宽与日期下界](reg-edge-binary.md) | 6 | 核显式 binary 字符集列的实际列类型、元数据与表达式字符集。对比位值和字节的十六进制表示，核 0999 与 1000 年边界。 |
| [跨会话 DDL、预处理结果形状与对象重建](reg-edge-reprepare.md) | 13 | A 只准备一次。B 加生成列、删除和重建同名表。核列形状变化、缺表错误和新对象的值。 |
| [横向派生表、每组首行与窗口等价性](reg-edge-lateral.md) | 6 | 每组按分数倒序、主键升序取首行。用窗口和相关横向派生表交叉验证同分、全空和无匹配的父键。 |
| [两层视图 LOCAL 与 CASCADED 写入路径](reg-edge-view.md) | 15 | 内层筛正值但不设置检查选项。外层 LOCAL 可写入内层不可见行，CASCADED 拒绝。更新和回滚后核基表。 |
| [派生条件下推与聚合空组](reg-edge-pushdown.md) | 8 | 不可合并派生表同时过滤分组键和聚合值。开关两侧核行集，另记过滤节点。 |
| [句柄位置、刷新读锁与解锁后继续读取](reg-edge-handler.md) | 15 | 比较正常推进、普通刷新和持锁期间报错。解锁后用同一句柄连续读两次，再核关闭状态。 |
| [多对象改名失败、原子删除与隐式提交](reg-edge-atomic.md) | 14 | 先制造改名目的表冲突。随后在事务中更新一行，再发含缺失表的 DROP。检查表名、索引和两个表的数据，区分语句原子性与先前事务的提交。 |
| [分区内冲突更新、跨区迁移与保存点](reg-edge-move.md) | 14 | 冲突更新试图迁移到已有主键，随后成功跨区。替换写再回滚，逐分区核主键、生成列和索引查找。 |
| [三角形的包围盒、斜边与精确关系](reg-sp-triangle.md) | 16 | 四个点分别位于三角形内、包围盒内但图形外、斜边上和包围盒外。斜边点相交但不在内部。对照建索引前后、显式忽略索引、移动点后及回滚后结果，不限定优化器实际访问路径。 |
| [空间索引列的坐标系冲突与失败残留](reg-sp-srid.md) | 10 | 分别检查写入列时的 SRID 约束和二元关系计算时的 SRID 一致性。混合批次的首行合法、第二行冲突，读取原行并确保合法前缀未残留。 |
| [全文布尔短语、前缀和复合列限制](reg-sp-phrase.md) | 14 | 相邻词、间隔词与逆序词分开。对照必含词、排除词、前缀和纯否定式。只剩复合全文索引时检查单列检索拒绝，单列索引加入和移除后再核同一查询。 |
| [全文检索与普通谓词的事务可见性](reg-sp-visible.md) | 25 | A 写入后能由普通谓词读到本事务新行，全文检索在提交前不命中。B 对照未提交、回滚与提交后结果。两轮复用同一主键，先回滚再提交，检查无残留和最终索引可见性。 |
| [双游标先后耗尽与处理器内重开](reg-cp-dual-cursor.md) | 11 | 两游标分别由局部 NOT FOUND 标记控制。先发 02000，再交错提取，短侧以短横线填充。显式异常处理器关闭并重开首游标，斜线后核首值。每次最多五轮。表清空后再调用。 |
| [嵌套同名变量与三种循环的边界](reg-cp-flow.md) | 3 | 函数内循环跳过第二轮，第三轮只退出内块。内变量 9 遮蔽外变量后应恢复。REPEAT 首轮 ITERATE 跳过 UNTIL，故 n 为零仍执行两轮。LOOP 最多五轮，WHILE 与 REPEAT 最多四轮。 |
| [CASE 与 IF 抛错、嵌套诊断和保存点回滚](reg-cp-stacked.md) | 17 | 在事务中嵌套捕获两个不同错误。内层先写表再取 STACKED，改写消息后外层核原编号、状态及新消息。局部回滚保留调用前的写入，正常路径继续，最后全事务回滚。 |
| [触发器改写异常与多行写入回滚](reg-cp-trigger.md) | 11 | 触发器先改第一行，再拒绝第二行。核外层错误号、原始原因、多行语句整体撤销和事务内既有行。重试后 COMMIT，核被改写的列值。 |
| [异常就近匹配、同层优先级与多条件处理器](reg-cp-priority.md) | 6 | 同一重复键在内层由宽泛 EXIT 捕获，退出后同层错误号处理器优先于 SQLSTATE。随后由一个 CONTINUE 处理器分别处理警告与未找到。 |
| [直方图桶数、重复值与空值比例](reg-mt-hist.md) | 14 | 八行含两个 NULL、三个不同非空值。逐次比较三桶、越界与一桶，错误后核原统计，删除后区分结果行错误和语句错误。 |
| [索引预载、失效键名与自增零值](reg-mt-preload.md) | 28 | MyISAM 保留显式零值，检查警告后改键复查。元数据与强制索引访问区分旧键、新键和从未存在的键。在原名恰为唯一前缀、多键共用前缀、精确名三种状态下比较预载和强制索引访问。成功消息不能证明缓存驻留。 |
| [重建后生成列索引和自增水位](reg-mt-rebuild.md) | 13 | 删除最大自增行后对照重建前后数据、生成列索引和下一次分配。单独确认 InnoDB 的 QUICK 校验值和 REPAIR 提示。 |
| [USE 失败、通配列过滤与元数据一致性](reg-mt-metadata.md) | 14 | 切换不存在的库后检查当前库与原表解析。比较列名通配、WHERE 和精确名，改名后检查旧列空集与不存在表错误。HELP 只核无匹配和缺参。 |
| [例程代码入口与实际调用分离](reg-mt-code.md) | 15 | 非调试构建中对照存在、缺失与不合法代码请求。用 OUT 变量核真实调用。剖析保持关闭，仅核空历史与未知编号。 |
| [非空通用表空间改名、索引回读和移出](reg-rare-storage.md) | 15 | 跟踪原空间编号和表归属。改名后拒绝删除非空空间，将表移出再删除，核生成列和索引仍可读。 |
| [坐标系多表依赖、拷贝结构与条件删除](reg-rare-srs.md) | 13 | 用 LIKE 复制受限几何列。移除原表后仍有副本引用，删除必须被拒。核副本坐标系和依赖解除后的目录状态。 |
| [导入限制、重复键策略与失败残留](reg-rare-files.md) | 10 | 固定禁止服务端文件访问。对比 REPLACE、IGNORE 和通配符导入入口，逐次检查原行和目录。只核拒绝路径。 |
| [外部服务器定义的重名、变更及删除](reg-rare-definition.md) | 9 | 只核本地数据字典。重名失败后核原定义，修改库名后核端口保持，删除后再修改。没有远端连接或账号操作。 |
| [日志文件组引擎前提与实例语法边界](reg-rare-engine.md) | 9 | 对照省略引擎与显式缺失引擎。仅检查拒绝路径和无文件组记录，另核目标版本无法解析的实例选项。 |
| [可加载函数声明拒绝与存储函数名称复用](reg-rare-loadable.md) | 11 | 使用缺少必要子句的声明和不存在的名称，核注册表未变。再创建同名存储函数并验证其独立生命周期。无共享库加载。 |
| [DO 表达式与 DUAL 会话读回](reg-rare-q-do.md) | 8 | 检查 DO 不返回行集但保留会话副作用。用带 DUAL 和省略 FROM 的投影互证，再检查空表达式列表被拒绝后的会话值。 |
| [SET 列间赋值与 DELAYED 写入诊断](reg-rare-q-set.md) | 13 | 检查前列参与计算、默认值、DELAYED 兼容告警与事务可见性。严格模式缺列和重复键各自失败后核全表，最后回滚事务内的写入。 |
| [SELECT INTO 行数边界与变量恢复](reg-rare-q-into.md) | 13 | 检查零行警告与变量保留、单行写入、列数不符和多行报错。多行错误后先核源表，再用 TABLE 的确定性首行覆盖会话变量。 |
| [行子查询的空行、空值与多行错误](reg-rare-q-row.md) | 15 | 核字典序和普通等值、NULL 安全等值及空右集。用行子查询驱动更新，列数错误和多行错误分别检查无残留，再核正常更新与回滚。 |
| [括号分支、TABLE 和 VALUES 的集合分页](reg-rare-q-setops.md) | 13 | 在表分支倒序取两行，再与行构造器做并集。核重复次数、全局分页和零行边界。区分构造器列宽错误和并集两侧列宽错误，最后复查源表。 |
| [库默认排序规则切换与新旧表比较](reg-rare-o-database.md) | 13 | 在专用库内交替设置不区分大小写与二进制排序规则。错误的字符集组合须保留原默认值。恢复默认值后分别验证列元数据和等值匹配。 |
| [禁用事件的重名冲突、调度类型转换及删除](reg-rare-o-events.md) | 16 | 所有事件从创建到删除均禁用，开始时间在未来。对比重复创建和改为另一已占用名称的 1537 与原地同名的 1551，释放目标名后改名并改周期，再核重复删除。只核目录。 |
| [修改函数特征、拒绝替换函数体与事务边界](reg-rare-o-routine.md) | 13 | 先写事务标记再修改函数注释和数据访问特征。回滚后检查标记与计算结果，再单独拒绝修改函数体，确认定义与调用保持一致。 |
| [LIKE、查询建表与截断的约束和行值差异](reg-rare-o-copy.md) | 23 | 同源两种复制方式分别核主键、自增、检查约束及存储生成列。查询建表中途唯一冲突不留目标表。截断后回滚，核另一表的提交标记与生成列再次计算。 |

## 组合矩阵 · trigger

| 用例 | 步骤 | 核对重点 |
|---|---:|---|
| [生成列触发器 · read · BINARY(4) · VIRTUAL](reg-mx-trigger-0-0-0.md) | 7 | 对照 BEFORE 与 AFTER INSERT 读取的 NEW.g 和最终列值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · assign · BINARY(4) · VIRTUAL](reg-mx-trigger-0-0-1.md) | 7 | 先核 AFTER 写 NEW.b 被拒，再区分 BEFORE 内临时赋值与生成列最终计算值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · update · BINARY(4) · VIRTUAL](reg-mx-trigger-0-0-2.md) | 8 | 同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · delete · BINARY(4) · VIRTUAL](reg-mx-trigger-0-0-3.md) | 11 | 删除时记录 OLD.g，核空表和回滚恢复。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · read · BINARY(4) · STORED](reg-mx-trigger-0-1-0.md) | 7 | 对照 BEFORE 与 AFTER INSERT 读取的 NEW.g 和最终列值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · assign · BINARY(4) · STORED](reg-mx-trigger-0-1-1.md) | 7 | 先核 AFTER 写 NEW.b 被拒，再区分 BEFORE 内临时赋值与生成列最终计算值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · update · BINARY(4) · STORED](reg-mx-trigger-0-1-2.md) | 8 | 同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · delete · BINARY(4) · STORED](reg-mx-trigger-0-1-3.md) | 11 | 删除时记录 OLD.g，核空表和回滚恢复。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · read · VARBINARY(4) · VIRTUAL](reg-mx-trigger-1-0-0.md) | 7 | 对照 BEFORE 与 AFTER INSERT 读取的 NEW.g 和最终列值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · assign · VARBINARY(4) · VIRTUAL](reg-mx-trigger-1-0-1.md) | 7 | 先核 AFTER 写 NEW.b 被拒，再区分 BEFORE 内临时赋值与生成列最终计算值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · update · VARBINARY(4) · VIRTUAL](reg-mx-trigger-1-0-2.md) | 8 | 同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · delete · VARBINARY(4) · VIRTUAL](reg-mx-trigger-1-0-3.md) | 11 | 删除时记录 OLD.g，核空表和回滚恢复。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · read · VARBINARY(4) · STORED](reg-mx-trigger-1-1-0.md) | 7 | 对照 BEFORE 与 AFTER INSERT 读取的 NEW.g 和最终列值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · assign · VARBINARY(4) · STORED](reg-mx-trigger-1-1-1.md) | 7 | 先核 AFTER 写 NEW.b 被拒，再区分 BEFORE 内临时赋值与生成列最终计算值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · update · VARBINARY(4) · STORED](reg-mx-trigger-1-1-2.md) | 8 | 同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · delete · VARBINARY(4) · STORED](reg-mx-trigger-1-1-3.md) | 11 | 删除时记录 OLD.g，核空表和回滚恢复。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · read · TINYINT · VIRTUAL](reg-mx-trigger-2-0-0.md) | 7 | 对照 BEFORE 与 AFTER INSERT 读取的 NEW.g 和最终列值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · assign · TINYINT · VIRTUAL](reg-mx-trigger-2-0-1.md) | 7 | 先核 AFTER 写 NEW.b 被拒，再区分 BEFORE 内临时赋值与生成列最终计算值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · update · TINYINT · VIRTUAL](reg-mx-trigger-2-0-2.md) | 8 | 同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · delete · TINYINT · VIRTUAL](reg-mx-trigger-2-0-3.md) | 11 | 删除时记录 OLD.g，核空表和回滚恢复。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · read · TINYINT · STORED](reg-mx-trigger-2-1-0.md) | 7 | 对照 BEFORE 与 AFTER INSERT 读取的 NEW.g 和最终列值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · assign · TINYINT · STORED](reg-mx-trigger-2-1-1.md) | 7 | 先核 AFTER 写 NEW.b 被拒，再区分 BEFORE 内临时赋值与生成列最终计算值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · update · TINYINT · STORED](reg-mx-trigger-2-1-2.md) | 8 | 同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。这是固定构建的历史分歧对照，不外推到其他版本。 |
| [生成列触发器 · delete · TINYINT · STORED](reg-mx-trigger-2-1-3.md) | 11 | 删除时记录 OLD.g，核空表和回滚恢复。这是固定构建的历史分歧对照，不外推到其他版本。 |

## 组合矩阵 · snapshot

| 用例 | 步骤 | 核对重点 |
|---|---:|---|
| [快照及当前读 · READ COMMITTED · insert · commit](reg-mx-snapshot-0-0-0.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · READ COMMITTED · insert · rollback](reg-mx-snapshot-0-0-1.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · READ COMMITTED · update · commit](reg-mx-snapshot-0-1-0.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · READ COMMITTED · update · rollback](reg-mx-snapshot-0-1-1.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · READ COMMITTED · delete · commit](reg-mx-snapshot-0-2-0.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · READ COMMITTED · delete · rollback](reg-mx-snapshot-0-2-1.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · REPEATABLE READ · insert · commit](reg-mx-snapshot-1-0-0.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · REPEATABLE READ · insert · rollback](reg-mx-snapshot-1-0-1.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · REPEATABLE READ · update · commit](reg-mx-snapshot-1-1-0.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · REPEATABLE READ · update · rollback](reg-mx-snapshot-1-1-1.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · REPEATABLE READ · delete · commit](reg-mx-snapshot-1-2-0.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |
| [快照及当前读 · REPEATABLE READ · delete · rollback](reg-mx-snapshot-1-2-1.md) | 14 | A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。 |

## 组合矩阵 · write

| 用例 | 步骤 | 核对重点 |
|---|---:|---|
| [唯一键 IGNORE · utf8mb4_bin · VIRTUAL · 小写](reg-mx-write-0-0-0-0.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_bin · VIRTUAL · 尾空格](reg-mx-write-0-0-0-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_bin · VIRTUAL · NULL](reg-mx-write-0-0-0-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_bin · VIRTUAL · 原值](reg-mx-write-0-0-0-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · VIRTUAL · 小写](reg-mx-write-0-0-1-0.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · VIRTUAL · 尾空格](reg-mx-write-0-0-1-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · VIRTUAL · NULL](reg-mx-write-0-0-1-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · VIRTUAL · 原值](reg-mx-write-0-0-1-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · VIRTUAL · 小写](reg-mx-write-0-0-2-0.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · VIRTUAL · 尾空格](reg-mx-write-0-0-2-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · VIRTUAL · NULL](reg-mx-write-0-0-2-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · VIRTUAL · 原值](reg-mx-write-0-0-2-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · VIRTUAL · 小写](reg-mx-write-0-1-0-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · VIRTUAL · 尾空格](reg-mx-write-0-1-0-1.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · VIRTUAL · NULL](reg-mx-write-0-1-0-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · VIRTUAL · 原值](reg-mx-write-0-1-0-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · VIRTUAL · 小写](reg-mx-write-0-1-1-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · VIRTUAL · 尾空格](reg-mx-write-0-1-1-1.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · VIRTUAL · NULL](reg-mx-write-0-1-1-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · VIRTUAL · 原值](reg-mx-write-0-1-1-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · VIRTUAL · 小写](reg-mx-write-0-1-2-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · VIRTUAL · 尾空格](reg-mx-write-0-1-2-1.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · VIRTUAL · NULL](reg-mx-write-0-1-2-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · VIRTUAL · 原值](reg-mx-write-0-1-2-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · VIRTUAL · 小写](reg-mx-write-0-2-0-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · VIRTUAL · 尾空格](reg-mx-write-0-2-0-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · VIRTUAL · NULL](reg-mx-write-0-2-0-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · VIRTUAL · 原值](reg-mx-write-0-2-0-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · VIRTUAL · 小写](reg-mx-write-0-2-1-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · VIRTUAL · 尾空格](reg-mx-write-0-2-1-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · VIRTUAL · NULL](reg-mx-write-0-2-1-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · VIRTUAL · 原值](reg-mx-write-0-2-1-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · VIRTUAL · 小写](reg-mx-write-0-2-2-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · VIRTUAL · 尾空格](reg-mx-write-0-2-2-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · VIRTUAL · NULL](reg-mx-write-0-2-2-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · VIRTUAL · 原值](reg-mx-write-0-2-2-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_bin · STORED · 小写](reg-mx-write-1-0-0-0.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_bin · STORED · 尾空格](reg-mx-write-1-0-0-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_bin · STORED · NULL](reg-mx-write-1-0-0-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_bin · STORED · 原值](reg-mx-write-1-0-0-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · STORED · 小写](reg-mx-write-1-0-1-0.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · STORED · 尾空格](reg-mx-write-1-0-1-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · STORED · NULL](reg-mx-write-1-0-1-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_bin · STORED · 原值](reg-mx-write-1-0-1-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · STORED · 小写](reg-mx-write-1-0-2-0.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · STORED · 尾空格](reg-mx-write-1-0-2-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · STORED · NULL](reg-mx-write-1-0-2-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_bin · STORED · 原值](reg-mx-write-1-0-2-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · STORED · 小写](reg-mx-write-1-1-0-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · STORED · 尾空格](reg-mx-write-1-1-0-1.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · STORED · NULL](reg-mx-write-1-1-0-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_0900_ai_ci · STORED · 原值](reg-mx-write-1-1-0-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · STORED · 小写](reg-mx-write-1-1-1-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · STORED · 尾空格](reg-mx-write-1-1-1-1.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · STORED · NULL](reg-mx-write-1-1-1-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_0900_ai_ci · STORED · 原值](reg-mx-write-1-1-1-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · STORED · 小写](reg-mx-write-1-1-2-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · STORED · 尾空格](reg-mx-write-1-1-2-1.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · STORED · NULL](reg-mx-write-1-1-2-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_0900_ai_ci · STORED · 原值](reg-mx-write-1-1-2-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · STORED · 小写](reg-mx-write-1-2-0-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · STORED · 尾空格](reg-mx-write-1-2-0-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · STORED · NULL](reg-mx-write-1-2-0-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 IGNORE · utf8mb4_general_ci · STORED · 原值](reg-mx-write-1-2-0-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · STORED · 小写](reg-mx-write-1-2-1-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · STORED · 尾空格](reg-mx-write-1-2-1-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · STORED · NULL](reg-mx-write-1-2-1-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 ODKU · utf8mb4_general_ci · STORED · 原值](reg-mx-write-1-2-1-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · STORED · 小写](reg-mx-write-1-2-2-0.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · STORED · 尾空格](reg-mx-write-1-2-2-1.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · STORED · NULL](reg-mx-write-1-2-2-2.md) | 17 | 唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |
| [唯一键 REPLACE · utf8mb4_general_ci · STORED · 原值](reg-mx-write-1-2-2-3.md) | 17 | 唯一键种子为大写 A。本格预期冲突。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。 |

## 组合矩阵 · null

| 用例 | 步骤 | 核对重点 |
|---|---:|---|
| [空值与反连接 · empty · 半连接 on · 物化 on · visible](reg-mx-null-0-0-0-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 on · 物化 on · visible](reg-mx-null-0-0-0-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 on · 物化 on · visible](reg-mx-null-0-0-0-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 on · 物化 on · visible](reg-mx-null-0-0-0-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · empty · 半连接 on · 物化 on · invisible](reg-mx-null-0-0-1-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 on · 物化 on · invisible](reg-mx-null-0-0-1-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 on · 物化 on · invisible](reg-mx-null-0-0-1-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 on · 物化 on · invisible](reg-mx-null-0-0-1-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · empty · 半连接 on · 物化 off · visible](reg-mx-null-0-1-0-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 on · 物化 off · visible](reg-mx-null-0-1-0-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 on · 物化 off · visible](reg-mx-null-0-1-0-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 on · 物化 off · visible](reg-mx-null-0-1-0-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · empty · 半连接 on · 物化 off · invisible](reg-mx-null-0-1-1-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 on · 物化 off · invisible](reg-mx-null-0-1-1-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 on · 物化 off · invisible](reg-mx-null-0-1-1-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 on · 物化 off · invisible](reg-mx-null-0-1-1-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · empty · 半连接 off · 物化 on · visible](reg-mx-null-1-0-0-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 off · 物化 on · visible](reg-mx-null-1-0-0-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 off · 物化 on · visible](reg-mx-null-1-0-0-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 off · 物化 on · visible](reg-mx-null-1-0-0-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · empty · 半连接 off · 物化 on · invisible](reg-mx-null-1-0-1-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 off · 物化 on · invisible](reg-mx-null-1-0-1-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 off · 物化 on · invisible](reg-mx-null-1-0-1-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 off · 物化 on · invisible](reg-mx-null-1-0-1-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · empty · 半连接 off · 物化 off · visible](reg-mx-null-1-1-0-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 off · 物化 off · visible](reg-mx-null-1-1-0-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 off · 物化 off · visible](reg-mx-null-1-1-0-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 off · 物化 off · visible](reg-mx-null-1-1-0-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · empty · 半连接 off · 物化 off · invisible](reg-mx-null-1-1-1-0.md) | 10 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · null · 半连接 off · 物化 off · invisible](reg-mx-null-1-1-1-1.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · values · 半连接 off · 物化 off · invisible](reg-mx-null-1-1-1-2.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |
| [空值与反连接 · mixed · 半连接 off · 物化 off · invisible](reg-mx-null-1-1-1-3.md) | 11 | 外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。 |

## 检索与复查

按 case_id 去重。函数名与写表语句同名时指定 kind。操作符 NOT LIKE 也可从 SELECT WHERE 查到。

```sh
python3 -B breadth-8022/lookup.py 'RANGE + KEY'
python3 -B breadth-8022/lookup.py --kind function REPLACE
python3 -B breadth-8022/tools/test_simple_cases.py
```
