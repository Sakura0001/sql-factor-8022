# E22 第 108 轮 · 例程状态需返修

[交接](../../../../breadth-work/handoff/e22.md) · [结构和冻结](check.log) · [历史核对](audit.log) · [设计筛查](design.log) · [预检](precheck.md)

MySQL 8.0.22。结构通过，语义退回，暂不并入阅读版。2 主题、9 分支、34 链接、6 文件及冻结 1394 项通过。原始 4 运行、141 引用、129 不同步骤与分支逐项一致。按引用 132 成功、7 次 1064、2 次 1054。全 observed，无绑定。六组只读文本均有逐句诊断，三个受限分支无新操作。各步诊断和受限形状核对通过，概述仍有矛盾。筛查 13 处提示含重复项。只做静态审查，未执行 SQL 或交付脚本。

## E22R1 五项返修

1. **历史形状与过滤归属。** 过程 B3 的 scope 和 next_check 都把 extra #34 写成“6 列投影”，逐步记录却正确。统一为 6 行×11 列，#24 是 5 行×11 列，别漏记。保留 #14 Note 1449、#15/#32 Warning 4005。过程 B1 声称 IN 历史 1064，实际 R5 #44 只有 FROM，#37 IN 是函数侧。过程 IN、LIMIT、Routine_type 与未知列均只作未验候选。extra #38 是函数 LIMIT，原分支保持，不能转移绑定。保留 #43 过程筛 FUNCTION 为成功零行。函数 B1 补 SHOW FUNCTION STATUS ORDER BY Name; 和 SHOW FUNCTION STATUS LIMIT 1; 一项新候选、一项历史旁证，均未执行。每句诊断，负例后有正例。
2. **匹配集合与范围。** 每个无 Db 约束的 Name、LIKE、Security_type 等都先在客户端按 Db 分桶，写出两个预置库的命中键与计数，其他行只另计总数。Name 为 f1 或 p1 的两行和 nomatch% 的零行只适用于测试子集。LIKE 的 f_del、p_del 中下划线是通配符，另用 WHERE Db='e22db' AND Name='f_del' 或 p_del 作精确缺失检查。未预置不证明删除成功，缺库同理。历史删除只用 R5 #51–52、extra #29–31。保留 f_x 和 fAx 的一行与两行对照，说明反斜线实传文本、模式和大小写条件，不能由库排序规则推断。
3. **双向对照可落地。** 函数 B4 两库 7 键、过程 B2 两库 3 键全部按 Db/Name/Type 与 ROUTINE_SCHEMA/ROUTINE_NAME/ROUTINE_TYPE 对齐，不只比较 f1。写明重复键、双向差集与各键属性比对。两侧列映射含安全类型、客户端字符集、两项排序规则和时间。当前投影不能检验注释有无。公共有序清单前后可增加 CASE WHEN ROUTINE_COMMENT IS NULL THEN NULL ELSE CHAR_LENGTH(ROUTINE_COMMENT)>0 END AS has_comment，SHOW 侧本地同样区分 NULL、空串、非空，禁止保留身份和注释原值。历史 R5 #47 为 8 行×9 列，不含时间，与 #24、#40 及用 #46 更新的 f1 比较，共 8 个测试键的可比字段一致。
4. **时间与对照。** 明列同运行 R5 #31 与 #45–46 的 f1 注释空转非空，两个时间字段前后都是 01:02:06。extra #7、#11、#13 与 G2 #80 则跨秒，列出类型和时间并区分属性变化。相等无法判定没有变化。六组首个被测 SHOW 前读 @@session.time_zone，历史未知不换算，新设计同一会话比较。预置状态只检验当前值，不证明曾修改。
5. **预置条件与同步。** 明列十个预置键的安全类型、注释状态、时间关系、字符集与排序规则前提，确保只有 f2 为 INVOKER，函数 e22db 内一条跨秒五条相等，过程一条跨秒一条相等，f_lat 为 latin1。过程 B1 写“实际”却固定 utf8mb4_0900_ai_ci，明确预检对象的 DATABASE_COLLATION 与该值相同，不符停组。六组继续保持独立只读、专用会话、前后同清单、诊断与异常收尾。函数 B5、过程 B3/B4 保持受限。README、索引、分支、主题和交接同步，141 引用与 9 observed 空判据不变。

返修后重跑 check.py E22R1、冻结检查、E22/audit_refs.py e22r1 和 E22/design_review.py e22r1，再独立复核。筛查只给提示。
