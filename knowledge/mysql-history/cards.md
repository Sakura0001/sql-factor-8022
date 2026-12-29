# 历史问题与组合因子

[离线检索](index.html) · [问题逐单表](issues.tsv) · [本地差异](differences.md) · [并发及版本计划](manual.md)

编号为设计线索。每张卡的触发条件、验证点和变体含自主推导。目标版本仍为 MySQL 8.0.22。一个用例可关联多张卡，关联数含对照组，不可相加。旧库命中仅指 SQL 特征共现。

## M01 多值唯一索引 MVI

[#31479282 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) [#109544 · Not a Bug](https://bugs.mysql.com/bug.php?id=109544) · 15.1-CREATE-INDEX

- 单键和两种复合键，跨行只有一个元素重合。
- 按租户与展开元素判重，同一行重复值不生成两行，核对冲突主键。
- 扩展覆盖同一数组倒序、跨租户、同一行重复、空集合、旧值复用。
- 原库特征命中 2 组，如 probe/R1/json-b.json。传输包命中 0。
- 本地关联 324 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case write-solo-none-collision-commit`。

## M02 既有多值唯一键再做在线 DDL

[#115511 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#115511 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) [#115511 · Closed](https://bugs.mysql.com/bug.php?id=115511) [#31479282 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.1-ALTER-TABLE

- 先建 ARRAY 唯一键，再重建或加旁路索引。
- 串行检查改表前后约束持续有效，并发窗口另见 C01。
- 扩展覆盖重建与免重建、主键改变、日志应用前后释放值。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 144 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case write-solo-force-collision-commit`。

## M03 元素迁移与事务回滚

[#31479282 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.2-UPDATE

- 数组元素移除再转给另一主键，含保存点及整笔回滚。
- 提交后新连接核对文档与成员归属，失败不得留下部分索引项。
- 扩展覆盖同语句 IGNORE 跳过一行再成功、追加冲突、DELETE 后重插。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 216 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case write-solo-none-append-commit`。

## M04 新建 MVI 的算法与失败恢复

[#106621 · 8.0.30](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-30.html) [#106621 · Closed](https://bugs.mysql.com/bug.php?id=106621) [#31479282 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.1-CREATE-INDEX

- 已有交集再建唯一 ARRAY，分别走 CREATE INDEX 和 ALTER TABLE。
- 区分前置拒绝、数据冲突与成功，查字典、清重再试、再撞旧元素。
- 扩展覆盖默认、显式 COPY、INPLACE 加 LOCK=NONE，空数组与路径缺失单列。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 108 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case build-solo-alter-copy-overlap`。

## M05 前导标量列与空数组漏行

[#113557 · Verified](https://bugs.mysql.com/bug.php?id=113557) [#118299 · Duplicate](https://bugs.mysql.com/bug.php?id=118299) · 15.2-SELECT-WHERE

- 复合多值索引只过滤前导列，不要求成员匹配。
- 默认、强制与忽略路径都应保留原行及重数，核实 EXPLAIN 选键。
- 扩展覆盖多元素、空数组、缺路径、SQL NULL，交换键序和唯一性。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 42 例，其中 14 例存在差异。查询示例为 `python3 lookup.py history --case prefix-first-1-empty`。

## M06 多值检索与反向分页

[#106621 · 8.0.30](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-30.html) [#106621 · Closed](https://bugs.mysql.com/bug.php?id=106621) [#106580 · Verified](https://bugs.mysql.com/bug.php?id=106580) [#35012146 · 8.0.34](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-34.html) [#117085 · 8.0.42](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-42.html) [#117085 · 8.4.5](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-5.html) [#117085 · Closed](https://bugs.mysql.com/bug.php?id=117085) · 15.2-SELECT-ORDER-BY-LIMIT

- 建索引前后查询成员，反向排序，LIMIT 大于命中数。
- 与排序后的主键切片逐行比较，末尾行不可丢，性能另测。
- 扩展覆盖换为正序、只取首行、相邻页、相同元素多主键。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 72 例，其中 4 例存在差异。查询示例为 `python3 lookup.py history --case page-solo-0-member-DESC-4`。

## M07 多值索引计数与分组

[#104898 · 8.0.29](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-29.html) [#104898 · Closed](https://bugs.mysql.com/bug.php?id=104898) [#31152942 · 8.0.21](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-21.html) · 15.2-SELECT-GROUP-BY

- 一行展开多键，另一行展开零键。
- COUNT 与 GROUP BY 按命中行计数，核对无索引主键袋。
- 扩展覆盖前导列聚合与成员谓词聚合分开，对比 DISTINCT。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 96 例，其中 12 例存在差异。查询示例为 `python3 lookup.py history --case page-solo-0-member-DESC-4`。

## M08 成员与交集的去重

[#30477993 · 8.0.19](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-19.html) [#106621 · 8.0.30](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-30.html) [#106621 · Closed](https://bugs.mysql.com/bug.php?id=106621) [#30838807 · 8.0.24](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-24.html) · 15.2-SELECT-WHERE

- 同一文档同时命中 JSON_OVERLAPS 多个元素。
- 每个符合条件的基表主键返回一次，比较建立索引前后。
- 扩展覆盖换 MEMBER OF、单元素 JSON_CONTAINS 与多元素交集。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 72 例，其中 4 例存在差异。查询示例为 `python3 lookup.py history --case page-solo-0-member-DESC-4`。

## M09 复合布尔条件与预编译

[#104700 · 8.0.27](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-27.html) [#104700 · Closed](https://bugs.mysql.com/bug.php?id=104700) · 15.1-CREATE-VIEW

- 多值谓词 AND 同列不同值，或 OR、视图、预编译重绑。
- 逐主键核对满足两个条件的行，执行计划未选索引单列记录。
- 扩展覆盖同一数组包含两值，三个参数依次命中不同记录和空集。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 24 例，其中 4 例存在差异。查询示例为 `python3 lookup.py history --case bool-SIGNED-contains-and`。

## M10 多值唯一索引 REPLACE 顺序

[#109544 · Not a Bug](https://bugs.mysql.com/bug.php?id=109544) · 15.2-REPLACE

- 先遇冲突与后遇冲突，跨两个旧主键，反转输入顺序。
- 保存返回码，成功检查受影响所有者，拒绝检查原子性，异常码单列。
- 扩展覆盖单冲突和双冲突、SIGNED 与 UNSIGNED，对照普通双唯一键。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 8 例，其中 2 例存在差异。查询示例为 `python3 lookup.py history --case replace-SIGNED-2-6`。

## M11 JSON 数字与字符串的选行偏移

[#108659 · Verified](https://bugs.mysql.com/bug.php?id=108659) [#121432 · Verified](https://bugs.mysql.com/bug.php?id=121432) · 15.2-DELETE

- 整数索引上放整数、数字字符串和小数，以整数查询及删除。
- 忽略索引的 JSON 精确匹配作为参照，比较受影响主键，回滚恢复。
- 扩展覆盖反向用字符串探针，改变小数舍入点，分别看读取与写入。
- 原库特征命中 2 组，如 probe/R1/json-c.json。传输包命中 0。
- 本地关联 18 例，其中 12 例存在差异。查询示例为 `python3 lookup.py history --case coerce-SIGNED-str-member`。

## M12 生成 JSON 再建多值索引

[#119742 · Open](https://bugs.mysql.com/bug.php?id=119742) [#32725063 · 8.0.30](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-30.html) · 15.1-GENERATED-COLUMN

- 基列变化引起虚拟或存储列数组变化。
- 旧路径消失且新成员命中，派生列、文档与索引回读一致。
- 扩展覆盖数组由空变非空，改生成表达式再重建。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case jsoncolumn-SIGNED-VIRTUAL`。

## M13 根路径与通配路径

[#116852 · Verified](https://bugs.mysql.com/bug.php?id=116852) · 15.1-CREATE-INDEX

- 索引表达式在根数组与元素匹配间切换。
- 空数组直接读取与路径无匹配的 NULL 分开断言。
- 扩展覆盖一元素自动包装、多元素和空数组分别验证。
- 原库特征命中 2 组，如 probe/C/alter-table-index-constraints.json。传输包命中 0。
- 本地关联 6 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case path-all-2`。

## M14 成员操作数来源

[#112346 · Verified](https://bugs.mysql.com/bug.php?id=112346) · 15.2-SUBQUERIES

- 常量、会话变量、标量子查询、外表列。
- 结果相同，记录执行计划，不能把未走索引判作错行。
- 扩展覆盖多行相关输入、绑定类型切换、低选择率。
- 原库特征命中 1 组，如 probe/R1/json-e.json。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case operand-outer`。

## M15 数组冲突引发 ODKU

[#109544 · Not a Bug](https://bugs.mysql.com/bug.php?id=109544) [#28995498 · 8.0.16](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-16.html) · 15.2-INSERT-ON-DUPLICATE-KEY-UPDATE

- CHAR 中文、SIGNED 或 UNSIGNED 数组只有第二元素重合。
- 应更新旧行，重试时验证复合键租户已迁移，单键仍冲突。
- 扩展覆盖重建前后、输入顺序、多个键各撞不同主键单列观察。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 18 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case upsert-solo-CHA-none`。

## M16 未提交的数组元素释放

[#25966845 · 8.0.16](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-16.html) [#31479282 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.2-SELECT-LOCKING-READ

- 会话 A 移掉键值未提交，会话 B 限时竞争同一键。
- 区分等待超时与重复，A 提交后可获取，回滚后重试应撞旧行。
- 扩展覆盖两种隔离级别、键序互换、持锁者反向。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 12 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case wait-solo-REA-COMMIT`。

## D01 生成列唯一键与 IGNORE

[#27968952 · 8.0.13](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-13.html) [#22990029 · 8.0.14](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-14.html) [#95881 · 8.0.18](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-18.html) · 15.1-GENERATED-COLUMN

- 表达式映射碰撞，写入后把旧基列设 NULL。
- 失败不改变原行，释放后允许另一行复用，双路径核对。
- 扩展覆盖ABS、IFNULL、整数除法与 VIRTUAL、STORED 交叉。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 36 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case gen-VIRTUAL-ABS-ignore-1`。

## D02 不可见唯一键仍约束写入

[#100024 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.1-CREATE-INDEX

- 带索引生成列设置 INVISIBLE，先写后打开可见性开关。
- 默认读路径不决定约束，打开开关后按键回读。
- 扩展覆盖不可见转可见、删除重建、强制读和禁用读。
- 原库特征命中 1 组，如 simple/reg-alter。传输包命中 0。
- 本地关联 18 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case gen-VIRTUAL-ABS-insert-1`。

## D03 生成列表达式引用 DEFAULT

[#28848265 · 8.0.14](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-14.html) · 15.1-ALTER-TABLE

- 基础列变为可空且默认值改变。
- 新旧行基列不同，依赖 DEFAULT 的生成值与其索引同步。
- 扩展覆盖去掉默认值后再加，改变隐含默认值。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case def-VIRTUAL`。

## D04 函数索引更名撞名

[#29360763 · 8.0.17](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-17.html) · 15.1-CREATE-INDEX

- 更名为已有普通索引名再改合法名字。
- 失败后原键可继续改名且仍拦截重复。
- 扩展覆盖大小写等价名、同语句多个重命名、表达式换 IFNULL。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case rename-AB`。

## D05 排序规则变化后的唯一性

[#30386119 · 8.0.20](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-20.html) [#31361838 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.1-ALTER-TABLE

- 有唯一前缀的列在二进制与不区分重音规则间转换。
- 按新排序规则立即验证大小写、重音和尾空格，重启对照另测。
- 扩展覆盖先建键后改列与先改列后建键、长度 1 与 8。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 16 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case coll-utf8mb4_bin-61-1`。

## D06 前缀长度字典

[#28499603 · 8.0.13](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-13.html) · 15.1-CREATE-INDEX

- 八字符与单字符前缀，修改列定义后查看 SUB_PART。
- 元数据长度和实际碰撞边界同时检查。
- 扩展覆盖切换多字节字符及二进制列，区分字符与字节。
- 原库特征命中 3 组，如 probe/B/create-table-columns.json。传输包命中 0。
- 本地关联 16 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case coll-utf8mb4_bin-61-8`。

## D07 JSON 函数索引排序规则

[#29723353 · 8.0.19](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-19.html) · 15.1-CREATE-INDEX

- 提取 JSON 字符串后显式转换和指定 COLLATE。
- 创建前与指定索引读主键完全相同。
- 扩展覆盖大小写、二进制、重音、路径缺失。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case jcoll-utf8mb4_bin`。

## D08 依赖索引删除与父表改名

[#28268875 · 8.0.13](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-13.html) [#27453180 · 8.0.14](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-14.html) · 15.1-FOREIGN-KEY

- 原地删外键依赖索引被拒，改父表名后再写。
- 孤儿写被拒，再验证 CASCADE、SET NULL、RESTRICT。
- 扩展覆盖提供替代键再删旧键，父子表双向更名。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 3 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case fk-CASCADE`。

## D09 分区交换与唯一索引

[#27320682 · 8.0.11](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-11.html) [#29706669 · 8.0.19](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-19.html) · 15.1-ALTER-TABLE-PARTITION

- 带复合唯一索引的 RANGE 或 LIST 与普通表交换。
- 非法边界交换两侧都不变，合法交换两侧主键互换。
- 扩展覆盖跨分区边界、行格式不一致、增加索引后再交换。
- 原库特征命中 1 组，如 screen/P12。传输包命中 6。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case exchange-RANGE-2`。

## D10 混序索引与范围截断

[#101220 · 8.0.24](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-24.html) · 15.2-SELECT-ORDER-BY-LIMIT

- 首列等值，尾列降序，四种开闭区间加 LIMIT。
- 强制与忽略索引返回同序前两行，记录 filesort 选择。
- 扩展覆盖反转次序、并列补主键、OFFSET 过界。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 8 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case sort-ASC-3e`。

## D11 跳跃扫描的范围切换

[#107460 · 8.0.34](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-34.html) [#32127290 · 8.0.24](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-24.html) · 15.2-SELECT-ORDER-BY-LIMIT

- 前导列多组，后缀条件相同，反向扫描。
- 对照开关两侧的分组边界，是否实际跳扫看计划。
- 扩展覆盖升序、闭区间、NO_SKIP_SCAN 指向单个索引。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case skip-on`。

## D12 多列全文索引与重复空值

[#109242 · 8.0.35](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-35.html) [#32685616 · 8.0.26](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-26.html) · 15.1-CREATE-INDEX

- 两行双 NULL 再建全文索引，同列两次 MATCH。
- 建索引不得把空值当唯一冲突，交换 MATCH 顺序行集相同。
- 扩展覆盖布尔 AND 与 OR，交换列序，另查排序结果。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case fts-orchard`。

## D13 可空复合唯一键静态基线

[#116502 · Verified](https://bugs.mysql.com/bug.php?id=116502) · 15.1-CREATE-INDEX

- 同前缀分别带相同非空值和 NULL，交换键序。
- 非空冲突拒绝且清重可重试，NULL 可重复，回读不漏行。
- 扩展覆盖显式 COPY 与在线对照，三会话回滚见 C04。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 16 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case nullable-1-1-1-1`。

## D14 严格模式与日期默认值

[#27252354 · 8.0.11](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-11.html) · 15.1-ALTER-TABLE

- 已有行新增日期列，零日期和合法闰日。
- 严格加 NO_ZERO_DATE 拒绝非法默认，原行仍在。
- 扩展覆盖分离 SQL 模式和默认值影响，补隐式默认与时间戳。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case date-strict-2024-02-29`。

## D15 同一列重复创建等价唯一键

[#116142 · Verified](https://bugs.mysql.com/bug.php?id=116142) · 15.1-ALTER-TABLE

- 已有唯一键，再加同列唯一键并删掉旧键。
- 两个键并存仍拦截冲突，删除一个后另一个可以回读。
- 扩展覆盖并发删除重插见 C03，比较不同前缀长度。
- 原库特征命中 4 组，如 screen/K13。传输包命中 36。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case same-INSERT-hit`。

## D16 BLOB 前缀误命中

[#27660560 · 8.0.11](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-11.html) · 15.2-SELECT-WHERE

- 两个值前八字节相同，LIKE 在第九字节分流。
- 前缀筛选后仍应核对剩余字节。
- 扩展覆盖改首字节或仅尾字节，增加 NULL 和转义符。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case blob-1`。

## Q01 量化比较与三值逻辑

[#31566339 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.2-QUANTIFIED-SUBQUERY

- ANY、SOME、ALL、NOT IN 的内层集合有无 NULL，开关 subquery_to_derived。
- 逐主键核对 TRUE 行，UNKNOWN 不进入结果。
- 扩展覆盖直接子查询、物化派生表、CTE 与有无空集。
- 原库特征命中 1 组，如 probe/S3/select-derived-lateral.json。传输包命中 0。
- 本地关联 48 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case quant-direct-1-on-3d20414e59`。

## Q02 反连接与去重

[#112362 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#112362 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) [#116334 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#116334 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) · 15.2-IN-SUBQUERY

- DISTINCT 嵌套 NOT IN，空值和 semijoin 开关。
- 分别计算 NOT IN 与 NOT EXISTS，不把两种 NULL 语义当作等价。
- 扩展覆盖去除 NULL 后再比、重复值、散列溢写另做计划验证。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case anti-on-1`。

## Q03 相关聚合与重复谓词

[#34973220 · 8.0.33](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-33.html) [#37415167 · 8.0.43](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-43.html) [#37415167 · 8.4.6](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-6.html) · 15.2-CORRELATED-SUBQUERY

- 多行聚合、无匹配行和两次相同等值条件。
- 每个外层行取对应聚合，区分空组 NULL 和零行 COUNT。
- 扩展覆盖物化开关与派生表改写，后续版本单独验证相关改写。
- 原库特征命中 4 组，如 probe/D/batch1-supp.json。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case nested-eq-on`。

## Q04 外连接嵌套半连接

[#106710 · 8.0.30](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-30.html) [#33971286 · 8.0.31](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-31.html) · 15.2-DERIVED-TABLE

- 内层 IN 子查询作为分组派生表的过滤条件。
- 外侧未匹配行应补 NULL，重复匹配按逻辑重数保留。
- 扩展覆盖物化与合并开关，等值条件置于 ON 和 WHERE 分开断言。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case nested-outer-on`。

## Q05 散列外连接的 NULL 与空值

[#109211 · 8.0.33](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-33.html) [#109211 · Closed](https://bugs.mysql.com/bug.php?id=109211) [#106272 · 8.0.29](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-29.html) [#29540230 · 8.0.17](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-17.html) · 15.2-JOIN

- 无索引连接列，NULL 对十进制零或 NO PAD 空串。
- 普通等号不能把 NULL 匹配到空值，检查左右两侧主键对。
- 扩展覆盖开关 block_nested_loop，查看 TREE，附加 IS NOT TRUE。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 1 例存在差异。查询示例为 `python3 lookup.py history --case hash-VAR-on`。

## Q06 横向派生表多次计算

[#94721 · 8.0.17](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-17.html) [#34716246 · 8.0.32](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-32.html) · 15.2-LATERAL-DERIVED-TABLE

- 两个 LATERAL 依次使用外层值与前一个聚合结果。
- 每轮重新算空集 COUNT 和后续表达式，不得沿用上一行。
- 扩展覆盖全命中、全空、只对部分外行有匹配。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 3 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case lateral-all`。

## Q07 递归 CTE 互相引用

[#29899614 · 8.0.18](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-18.html) · 15.2-WITH-RECURSIVE

- 第二个递归查询用首个 CTE 的 IN 集合终止递归。
- 检查有界序列首末和完整性。
- 扩展覆盖种子即停止、跨多轮、增加空分支。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 3 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case rec-1`。

## Q08 ROLLUP 与空值筛选

[#32049313 · 8.0.23](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-23.html) [#28836345 · 8.0.16](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-16.html) · 15.2-SELECT-GROUP-BY

- 原始 NULL 组与总计 NULL 并存，HAVING 判断聚合空值。
- 以 GROUPING 区分小计与数据 NULL，再核对 SUM。
- 扩展覆盖IS NULL 及其反面、重复分组列、追加空组。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case rollup-ISNULL`。

## Q09 日期窗口极值

[#31882291 · 8.0.23](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-23.html) · 15.2-SELECT-WINDOW

- 先 NULL，加入闰日再出现 NULL。
- 累计 MIN 和 MAX 在首次非空后不能回到 NULL。
- 扩展覆盖DATE、DATETIME、JSON 日期和显式帧。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case win-MIN-DATE`。

## Q10 存储过程重复调用窗口运算

[#110983 · 8.0.36](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-36.html) [#92503 · 8.0.16](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-16.html) [#94251 · 8.0.17](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-17.html) · 15.1-CREATE-PROCEDURE

- 命名窗口继承排序，极值参与算术与 DISTINCT。
- 第一次和再次调用结果都符合逐行累计值。
- 扩展覆盖更换帧、重复排序键和参数化边界。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case winproc-MIN`。

## Q11 联合查询条件下推

[#107787 · 8.0.32](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-32.html) [#32959186 · 8.0.26](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-26.html) · 15.2-UNION

- 中文 LIKE 过滤 UNION 派生表，结果再次用于 INSERT SELECT。
- 字符与重复次数在开关两侧不变，目标表按相同重数落地。
- 扩展覆盖UNION ALL、强制排序规则、不同版本是否真实下推要查计划。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case push-UNION-on`。

## Q12 视图 LIKE 转义丢失

[#26086751 · 8.0.24](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-24.html) · 15.1-CREATE-VIEW

- 同一转义模式直接执行与视图展开，区分下划线与通配符。
- 主键结果相同，检查 SHOW CREATE VIEW 保存的转义字符。
- 扩展覆盖两个自定义转义符，补百分号和反斜线模式。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 2 例存在差异。查询示例为 `python3 lookup.py history --case escape-21`。

## Q13 JSON_TABLE 转换与错误分支

[#30628330 · 8.0.20](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-20.html) [#31345503 · 8.0.21](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-21.html) · 15.2-INSERT-SELECT

- 严格模式下 JSON null、对象、标量向整数列投影插入。
- 区分 SQL NULL、ON ERROR 兜底和成功数值。
- 扩展覆盖路径不存在与 ON EMPTY，改为 ERROR ON ERROR。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 6 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case jt-N-6e756c6c`。

## Q14 JSON 动态参数类型

[#101284 · 8.0.23](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-23.html) · 15.2-SELECT

- 同一个文本分别作为文档和 JSON_ARRAY 的值。
- 比较 JSON_TYPE 的文档类型和字符串值类型。
- 扩展覆盖数字、数组、带引号字符串，重复执行时改绑定类型。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 3 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case jps-31`。

## W01 空源与多行 upsert

[#27460607 · 8.0.11](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-11.html) [#28995498 · 8.0.16](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-16.html) · 15.2-INSERT-ON-DUPLICATE-KEY-UPDATE

- INSERT SELECT 取零行、只冲突、冲突后新增。
- 旧行增量、新行是否出现、保存点回退后新连接回读。
- 扩展覆盖ODKU 与 IGNORE 对照，冲突出现在首尾。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 12 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case src-0-commit-upsert`。

## W02 触发器修正空值再更新

[#37337527 · 8.0.42](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-42.html) [#37337527 · 8.4.5](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-5.html) · 15.1-CREATE-TRIGGER

- BEFORE INSERT 为 NOT NULL 列改写 NULL，紧接更新。
- 按会话模式检查能否写入并修改，检查更新后实际值。
- 扩展覆盖严格和宽松、默认值、显式 NULL、批量插入。
- 原库特征命中 2 组，如 probe/B/generated-column.json。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case trigger-STRICT_TRANS_TABLES`。

## W03 表达式默认值触发 CHECK

[#29706689 · 8.0.18](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-18.html) · 15.1-CHECK

- 省略列使表达式结果违反 CHECK，修正默认后重试。
- 普通插入被拒，IGNORE 记录警告，失败行不落地。
- 扩展覆盖显式 DEFAULT、ALTER SET DEFAULT、批量混合。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case check-1`。

## W04 自增整数极值

[#87926 · 8.0.29](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-29.html) · 15.1-AUTO-INCREMENT

- 有符号与无符号 TINYINT 只余最后一格。
- 最后一个值只分配一次，越界不回绕，核对主键和错误码。
- 扩展覆盖增长步长、显式最大值、重建后再申请。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case auto-127`。

## T01 括号查询 LIMIT 与行锁

[#30521098 · 8.0.19](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-19.html) [#103159 · 8.0.26](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-26.html) · 15.2-SELECT-LOCKING-READ

- 持锁者括号内加锁，外层 LIMIT，另一会话 NOWAIT 和 SKIP LOCKED。
- NOWAIT 与跳锁读取必须反映真实锁，释放后可取得。
- 扩展覆盖共享和排他，RC 与 RR，去掉括号对照。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 8 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case lock-REA-UPDATE-1`。

## T02 一致快照与当前读

[#30950714 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) · 15.2-SELECT-LOCKING-READ

- 快照后另一个会话增删改范围内索引项。
- 重复读快照保持，当前读及提交后看到新集合，RC 另判。
- 扩展覆盖端点插入、越界更新、反向扫描与多范围重用。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 6 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case snapshot-REP-I`。

## T03 空间索引谓词锁

[#27577612 · 8.0.13](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-13.html) · 15.2-SELECT-LOCKING-READ

- SRID 0 的矩形范围被加锁，另一会话在内外各插一点。
- 区内等待，区外可提交，核对最终主键。
- 扩展覆盖边界点、不同矩形、失败后重试及释放锁。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case spatial-signed`。

## C01 无冲突并发插入报重复

[#115511 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#115511 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) [#115511 · Closed](https://bugs.mysql.com/bug.php?id=115511) · 15.1-ALTER-TABLE

- 在线重建与未占用主键的新增交叠。
- 确认新行真实提交且无冲突，若报 1062 记录阶段与错误键。
- 扩展覆盖重建有无多值唯一索引，记录各阶段是否可观测。
- 原库特征命中 3 组，如 screen/R01。传输包命中 70。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## C02 日志回放期间的瞬时冲突

[#117237 · Verified](https://bugs.mysql.com/bug.php?id=117237) [#104626 · Verified](https://bugs.mysql.com/bug.php?id=104626) [#67500 · Duplicate](https://bugs.mysql.com/bug.php?id=67500) · 15.1-ALTER-TABLE

- 加新唯一键期间产生重复，随后更新、撤销或持续保留。
- 区分产品修复策略与上游限制，持久重复不得静默发布。
- 扩展覆盖同事务消除、跨事务消除、旧键先拒绝、保存点撤回。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## C03 等价唯一键并发删除重插

[#116142 · Verified](https://bugs.mysql.com/bug.php?id=116142) · 15.1-ALTER-TABLE

- 旧键仍生效，新增同列第二把唯一键，写侧交替删除与复用。
- 新旧键均应与最终主键一致，区分相同主键与替换主键。
- 扩展覆盖提交与回滚，更新引起二级索引迁移。
- 原库特征命中 0 组。传输包命中 36。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## C04 可空复合键三会话回滚

[#116502 · Verified](https://bugs.mysql.com/bug.php?id=116502) · 15.1-ALTER-TABLE

- 删除未提交，日志应用后第三方插同前缀 NULL，删除者回滚。
- 两行都应可见，核对辅助索引、基表与提交记录。
- 扩展覆盖前导 NULL、尾列 NULL、双 NULL 和全非空对照。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## C05 生成列在线建键时迁移

[#27921932 · 8.0.13](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-13.html) [#30556595 · 8.0.26](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-26.html) · 15.1-GENERATED-COLUMN

- 建键期间改变基础值，使计算结果先变 NULL 再复用。
- 旧项释放，新项只出现一次，表达式全扫与按键结果一致。
- 扩展覆盖虚拟与存储，回滚到 NULL 前后，非单射表达式。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## C06 多值唯一键在线重建期间写入

[#31479282 · 8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) [#115511 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#115511 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) [#115511 · Closed](https://bugs.mysql.com/bug.php?id=115511) · 15.1-ALTER-TABLE

- 已有唯一数组键，在重建和新增其他索引时并发改成员。
- 原键碰撞不能使其他已提交行消失，数组展开结果与成员读一致。
- 扩展覆盖新建多值索引仅做拒绝对照，旧键释放后迁移重点执行。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V01 集合运算 CTE 被重复连接

[#36002215 · 8.4.0](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-0.html) [#34843764 · 8.0.33](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-33.html) · 15.2-SET-OPERATIONS

- INTERSECT 或 EXCEPT 被同一查询引用两次。
- 按集合与多重集分别推导连接基数，检查第二次引用。
- 扩展覆盖去重、ALL、空集，8.0.22 只登记版本门槛。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V02 旧版本瞬时加列后升级

[#34488482 · 8.0.31](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-31.html) · 15.1-ALTER-TABLE

- 含可空列和已瞬时增加列的表迁移至支持行版本的构建。
- 旧行默认值、升级后新行、再次加列和重建前后一致。
- 扩展覆盖已升级副本与目标版新建对照，保留旧行版本信息。
- 原库特征命中 18 组，如 simple/reg-alter。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V03 元数据锁与第三会话选库

[#115706 · 8.4.5](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-5.html) · 15.1-DROP-TABLE

- 开放事务阻塞 DROP TABLE，第三方 USE 独立记录耗时。
- 确认等待对象与阻塞线程，释放后检查库表状态，超时单列。
- 扩展覆盖同库与其他测试库，有无待决 DDL。
- 原库特征命中 13 组，如 probe/B/create-temporary-table.json。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V04 空字符串 UNION 元数据

[#36112585 · 8.4.0](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-0.html) · 15.2-UNION

- 两个零长度字符串 UNION，派生表落地。
- 结果值与类型分开核对，比较 CHAR 与 VARCHAR 以及长度。
- 扩展覆盖UNION ALL、显式 CAST，保存客户端类型和建表元数据。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## R01 降序主键与索引合并

[#106207 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#106207 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) [#106207 · Closed](https://bugs.mysql.com/bug.php?id=106207) · 15.2-SELECT-WHERE

- 同一份数据上两个普通二级键分别过滤，指定 INDEX_MERGE。
- 独立计算 AND 与 OR 的主键集合，与禁用合并、启用合并逐项核对。
- 扩展覆盖翻转主键方向、三个范围边界，EXPLAIN 确认实际路径。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 12 例，其中 6 例存在差异。查询示例为 `python3 lookup.py history --case merge-DESC-AND-0`。

## R02 级联删除与生成列索引

[#33691659 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#33691659 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) · 15.1-FOREIGN-KEY

- 两个父行的子记录生成相同值，删一个父行后提交或回滚。
- 级联只影响对应主键，另一连接用生成列索引检查剩余行。
- 扩展覆盖虚拟与存储、回滚后重读、不同父行相同值。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case cascade-VIRTUAL-1`。

## R03 复合外键父端末列改名

[#115457 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#115457 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) [#115457 · Closed](https://bugs.mysql.com/bug.php?id=115457) · 15.1-ALTER-TABLE

- 相同外键依赖分别改父端的首列和末列。
- 字典中引用顺序正确，允许有效插入，拒绝孤儿行。
- 扩展覆盖默认与显式 INPLACE 分开，后续版本另试显式 INSTANT。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case fkcol-a-default`。

## R04 空表与非空表的默认算法

[#113051 · 8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html) [#113051 · 8.4.4](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-4.html) · 15.1-ALTER-TABLE

- 添加带默认值列后再次删列，保留 TABLE_ID 参考。
- 检查旧行默认和删列结果，表号不变不能独证 INSTANT。
- 扩展覆盖显式 INPLACE 与 INSTANT 控制，8.0.41 新默认另做对照。
- 原库特征命中 1 组，如 probe/C/alter-table-algorithm-lock.json。传输包命中 0。
- 本地关联 6 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case emptyddl-0-default`。

## R05 函数元数据重准备丢失 ON 条件

[#114235 · 8.0.38](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-38.html) [#114235 · 8.4.1](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-1.html) [#114235 · Closed](https://bugs.mysql.com/bug.php?id=114235) · 15.1-CREATE-FUNCTION-STORED

- 确定性函数返回连接计数，改右表结构后再次调用。
- 与改表后同一 JOIN 的直接结果比较，避免把笛卡尔积当正确值。
- 扩展覆盖INNER 与 LEFT JOIN，DDL 失效与重新建函数对照。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 2 例存在差异。查询示例为 `python3 lookup.py history --case function-JOIN`。

## R06 预编译反复执行唯一键 DDL

[#35221658 · 8.0.40](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-40.html) [#35221658 · 8.4.3](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-3.html) · 15.1-ALTER-TABLE

- 建键成功后重复执行，删键并切换数据冲突再执行。
- 区分重复键名与重复数据，失败后核对两行原值。
- 扩展覆盖同一句柄、重绑后执行、数据保持唯一的正例。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 2 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case prepared-OR`。

## R07 行构造器与 IN 空值

[#108963 · 8.0.34](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-34.html) [#94857 · 8.0.37](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-37.html) · 15.2-SELECT-WHERE

- 一列列表与二列元组分别混入 NULL、交叉错位键。
- 区分 FALSE 和 UNKNOWN，禁止跨元组拼接匹配。
- 扩展覆盖投影布尔值与索引过滤各核对一次，空值在不同位置。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 4 例，其中 0 例存在差异。查询示例为 `python3 lookup.py history --case in-row-1`。

## R08 预编译聚合复用残值

[#35689804 · 8.0.35](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-35.html) [#35730982 · 8.0.35](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-35.html) · 15.2-SELECT

- 依次绑定无命中、有命中、无命中的参数，最后一次对照直接查询。
- COUNT 回到 0，SUM 与 GROUP_CONCAT 回到 NULL，不能沿用上次值。
- 扩展覆盖交换三次绑定顺序，切换有无分组与空表。
- 原库特征命中 0 组。传输包命中 0。
- 本地关联 3 例，其中 2 例存在差异。查询示例为 `python3 lookup.py history --case emptyps-SUM`。

## V05 字符数组隐藏列与表字符集

[#99403 · 8.0.23](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-23.html) [#33343948 · 8.0.28](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-28.html) · 15.1-ALTER-TABLE

- 多值索引表达式为字符数组，表级字符集发生转换。
- 元数据与表达式类型、成员匹配、排序规则和 TREE 文本分别核对。
- 扩展覆盖中文、大小写、二进制字符集与二进制排序规则的显示差异。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V06 存储函数内的多值成员查询

[#102359 · 8.0.28](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-28.html) · 15.1-CREATE-FUNCTION-STORED

- 直接查询与函数体中同一成员条件比较。
- 核对返回值与实际访问计数，外层计划无法证明函数内部选键。
- 扩展覆盖绑定参数、同一函数多次调用、命中与未命中。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V07 多值索引的范围与等值成本

[#104897 · 8.0.40](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-40.html) [#104897 · 8.4.3](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-3.html) [#36341532 · 8.0.40](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-40.html) [#36341532 · 8.4.3](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-3.html) · 15.2-SELECT-WHERE

- 复合多值索引前导标量列分别使用等值与范围，保留成员过滤。
- 先比对结果再比较实际选键和扫描量，不从耗时反推错行。
- 扩展覆盖前导列放最后、范围上界、低选择率、命中数量一致。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V08 多值列反复写入及未选键的查询

[#33766482 · 8.0.30](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-30.html) [#30838749 · 8.0.23](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-23.html) · 15.2-UPDATE

- 同分布分别保留及省略多值索引，写入后用主键查询无关列。
- 关注逐轮释放、读取代价和是否额外计算隐藏表达式。
- 扩展覆盖控制数组长度，换插入、局部更新、撤销与重连。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。

## V09 多值索引的构建类型与稳定性

[#99833 · 8.0.23](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-23.html) [#35789759 · 8.0.37](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-37.html) [#35789759 · 8.4.0](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-0.html) · 15.2-SELECT

- 公开记录只给出构建或访问范围，精确条件不足。
- 登记正常查询两种构建的诊断、返回和索引计划，不宣称复现。
- 扩展覆盖沿用已知小数据对照，需补原单或回归测试才判命中。
- 原库特征命中 0 组。传输包命中 0。
- 分阶段或跨版本，见[手工计划](manual.md)，未执行。
