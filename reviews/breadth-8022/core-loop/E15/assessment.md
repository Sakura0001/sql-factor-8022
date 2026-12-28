# E15 第 94 轮 · 需返修

[原交接](../../../../breadth-work/handoff/e15.md) · [结构与冻结](check.log) · [原始引用](audit.log) · [清单核对](recheck.log) · [设计复查](design.log)

MySQL 8.0.22。3 主题 15 分支、43 链接、7 文件，冻结 1394 项通过。6 运行 105 次引用、95 个步骤，14 observed、1 candidate，全部无绑定。按引用计，89 次返回 0，其中 11 次为空集，另有 1064 共 11 次，1054 共 4 次，1115 共 1 次。已独立核对 R4/charset-collation.json #4 和 #20，41、272 与 41 个默认映射一致。候选存在错误判定，不接入阅读版。未执行 SQL、数据库或交付脚本。

## E15R1 五项，保留原批和原等级

1. 修正 README 的历史引用和列名。R4/charset-collation #16 与 G2 #50 总数为 41。supp #29 仅统计名为 utf8mb3 的项，返回一行计数 0。R4 #21 和 is #9 的 utf8mb4 前缀各为 75 行，is #8 计数 75，R4 #33 则是转义下划线后缀 _bin 的 41 行。Charser 改 Charset。所有短序号带清楚的运行名。保留按 seq 取原始全量的入口和两表默认项核对结果。
2. SHOW COLLATION B2 原页 121、317 行把 CHARSET_NAME 当作返回 49 的合法列。按 is #6 改 CHARACTER_SET_NAME，与 is #7 的 49 行比对，使用同一筛选。is #14 是 WHERE Collation LIKE，不能写成顶层 LIKE 的证据。按 #14–16 把同字段尾空格 LIKE、等号、大写三例原形分开，顶层 LIKE 另列未验或去掉。B1 记录 sql_mode 与 NO_BACKSLASH_ESCAPES 是否存在，区分转义文字下划线与通配符，不能统一断言不同模式结果。
3. 两个 SHOW B4 补齐无筛选的 SHOW 与 I_S 完整投影 SQL，按 SHOW 列顺序显式列出 4 或 7 个字段。比较前检查列名映射、缺失、重复、空值与空串，按键比对属性，防止名称与 ID 对调而集合各自相同。列出左右差集与同键差异。分清 #4/#20 快照内部已核和 I_S 全字段比对待验。CHARSET_NAME 仅留作标注清楚的 1054 负例。两个 B4 错列后都要立刻同连接 SHOW WARNINGS，再做其他语句。SHOW CHARACTER SET B4 的独立预期与实际 WHERE IN、utf8mb3 计数等逐条对应，不能把一行 [[0]] 当成零行。
4. SET B2 不能将 utf8mb4 直接称作非默认前值。G1/set_show #27 与 #29 四变量相同。另设专用基准连接先在同一库记录 DEFAULT 返回元组，并按配置说明各字段预期。试验连接先设与基准不同的受支持值，通过读回断言实际差异，再执行 DEFAULT 回查各列和库默认。不满足差异条件标不适用，不能判通过。B1/B4 指定 latin1_swedish_ci 库默认前提并实查，SET NAMES 的排序规则应说明配置前提。B3 预先记录初态，错误和变量残留分开判。B5 按原卡列出候选例子，保持未验，不推错误码和权限。
5. SET B1–4 的固定 latin1 收尾无法还原任意初始元组。B4 注释提及两连接却缺 c2 对应步骤。统一用专用、无事务、不复用的会话，明确每个连接完成读回后释放，不宣称恢复任意原值。说明驱动与服务端字符集不同步时仅限 ASCII 文本、不得复用。保留 B5 与敏感背景脱敏边界。正文、分支、索引、README、交接各处同步，不重复保留旧 SQL。

只交新目录的完整替代件。复审重跑 check.py E15R1、冻结、E15/inventory_check.py、E15/audit_refs.py e15r1 与 E15/design_review.py e15r1，逐项确认。旧阅读版未变，无需回退。
