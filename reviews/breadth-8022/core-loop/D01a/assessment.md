# D01a 首轮独立验收 · 需返修

2026-12-21 16:24。第 45 轮交接与标记相符。原件按[清单](delivery.sha256)保留，当前不合入阅读版。验收范围是文档、独立预期和历史判据，不运行 SQL。

**结构通过。** 12 个文件、7 个主题、86 个分支、89 个本地链接。69 个 behavior 中 27 个绑定预期行、28 个只绑定成功码、14 个含错误码且无预期行。另有 15 个 observed 和 2 个 candidate。分支引用及绑定步骤与 W00 一致。冻结基线 1394/1394。8192 分区和 1017 列边界、建索引成功与重名负例分开呈现的方向正确。各主题历史证据对照见[预审](precheck.md)。

## D01aR1 必修项

1. [ALTER A1/A2](../../../../breadth-work/d01a/topics/15.1-ALTER-TABLE.md)、[CREATE INDEX I1](../../../../breadth-work/d01a/topics/15.1-CREATE-INDEX.md)、[索引 X1](../../../../breadth-work/d01a/indexes.md) 都把 'x'、'y' 插到 v INT。改用字符列或匹配整型输入与期望，核查全文。X1 初态还给三个库都建了 t，A 路径再次建同名表。三组从空库开始，分别建表一次再插入同样的数据。
2. CREATE INDEX I2 引用了 I1 的 d01a_idx1，观察和清理却写死 d01a_idx2。独立给出 d01a_idx2 的准备、第一条建索引、再次重名、回读和清理。B1 第 83 步只断言 1061，删除“只证明 1061 与重名残留”中的过度结论，残留须单独核。B3 的 next_check 要先定义表达式用到的列 a。
3. [CHECK K2](../../../../breadth-work/d01a/topics/15.1-CHECK.md) 的 CHECK_CONSTRAINTS 没有 TABLE_NAME 列。按库和约束名关联 TABLE_CONSTRAINTS 再限定表，或按本例约束名集合过滤。按集合核验，不把某次 SHOW CREATE 的输出顺序当通用保证。见[官方字段表](https://dev.mysql.com/doc/refman/8.0/en/information-schema-check-constraints-table.html)。
4. [AUTO_INCREMENT N4/N5](../../../../breadth-work/d01a/topics/15.1-AUTO-INCREMENT.md) 需分别固定初始行、步长、偏移与恢复。N4 的历史绑定是 [R2 第 3–20 步](../../../../sprint8022/work/evidence/R2/ddl/auto-increment.json) 先建 t1 并插 (1,1)，再在步长 2 偏移 1 下写 v=2，读得 (3,2)，关闭后计数 0。现例不同，不得套用 (3,3)。N5 仅有 PRIMARY KEY(a,b) 且 b 自增，不能直接作为 InnoDB 成功用例。[历史 MyISAM 第 64–66 步](../../../../sprint8022/work/evidence/B/auto-increment.json)和 [InnoDB 第 115–117 步](../../../../sprint8022/work/evidence/B2/core-ddl.json)都带 KEY(b)，第三行都为 (2,3)，不能据此推出分组编号。将有无 KEY(b) 分开，修正 B6 的 scope、gap、next_check 和文档，保留 observed。见 [InnoDB 自增索引要求](https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increment-handling.html)。
5. [生成列 G4](../../../../breadth-work/d01a/topics/15.1-GENERATED-COLUMN.md) 不要在初态先建预期失败的 g_c2，父表与 tg 明确种子值。失败后先核对再 DROP。[CREATE TABLE C4](../../../../breadth-work/d01a/topics/15.1-CREATE-TABLE.md) 的 FULLTEXT 类型负例去掉无关 INT 前缀键，单独验证单一因素。ALTER A5 恢复 sql_require_primary_key，所有会话参数注明保存和恢复或独立断开。核查其余用例的初态、库名、数据类型、元数据字段和判据一致性。

## 复验

在新目录 breadth-work/d01ar1 交付完整替代件和 handoff/d01ar1.md。给出每项修正对应的案例、影响文件和复查结果。禁止更改原件与原判据。按 PLAN.md 用 check.py D01aR1 核对，再逐项复查上述用例。未通过前不计入 79 个已验主题。

已把已知问题中可静态识别的 13 个位置记录为[定向回归检查](regression.py)。原稿运行会报告 13 个复核点并以 1 退出。返修交接后执行 `python3 -B reviews/breadth-8022/core-loop/D01a/regression.py D01aR1`。无命中也须人工核对原始 SQL、初态、原始步骤与每项预期。若案例重排或改名，按内容追踪。
