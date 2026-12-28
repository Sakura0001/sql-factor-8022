# D01c 第 51 轮独立复核 · MySQL 8.0.22

**内容需返修，未合入**。[交接](../../../../breadth-work/handoff/d01c.md)和[14 份摘要](delivery.sha256)对应。[结构检查](check.log)通过 10 主题、78 分支和 107 个本地链接，冻结 1394/1394。56 个 behavior 含 14 个行集、21 个仅成功码、21 个含错误码无行集。16 个 observed、4 个 candidate、2 个 restricted 保留等级。未执行 SQL。以下行号相对 [D01c](../../../../breadth-work/d01c/README.md) 下的原始各主题页。原始证据路径以 sprint8022/work/evidence 为根。

## D01cR1 六组必修

1. **ALTER / CREATE DATABASE**。ALTER A1 第 61–76 行和 README 第 41 行把新列 c2 直接算作继承修改后的库默认值。按本地手册 charset-column、charset-table，已建表 t 仍有 latin1 表默认，未显式指定的 c2 应随表为 latin1。新建表 t_new 才从库继承 utf8mb4。再给显式 utf8mb4 的列作对照，分别读 SCHEMATA、TABLES.TABLE_COLLATION、COLUMNS 及原行。B5 只绑定 R1/B-admin/alter-database-br5 第 3 步 3503，修正标题。A1 清理实际创建的库，A2 先创建 d1.t1 再开启只读，A3 的 1046 须另用未选库连接。CREATE C1 的 d2/d3/d3b 未指定加密，按环境默认判读。C2 的 3185 限无 keyring 且满足建库前提，核对 R2/readback/database 第 10、11、13 步。锁表对照使用独立测试表，勿将系统库锁定写成普通路径。解锁后再清理。
2. **临时表与原子 DDL**。M1 第 84 行“历史未用第二连接”错误。B/create-temporary-table 第 13–16 步 c2 查 tt 得 1146 后自建两列 tt 并读 (10,20)，第 17 步 c1 仍读 2 行。B2 绑定第 20 步是 c2 查普通 base 得 3，第 23 步是 c1 DROP 遮蔽表后读 3，区分 c1 第 19 步的空行集。给两会话明确 USE 与时序，另列断连未验。M2 第 41–46 步未向 tt_tx 插行，历史 3/0 不能证明临时行回滚。保留新增写 7 的独立对照，指定 InnoDB，回滚前后都查。M3 显式固定并恢复 innodb_strict_mode，同会话直接检查目标临时表，不用 SHOW TABLES 或 I_S.TABLES 判断是否残留。ATOMIC T4 按 implicit-commit 区分 DROP TEMPORARY TABLE 不隐式提交和对象不可回滚，用普通 InnoDB 哨兵行作对照。T2 的 C/atomic-ddl-multi-object 第 9 步只删 m1,m3，加入 t1 另列。T3 现有账户分支只留前提和历史 1396，勿提供创建通配主机账户及读取系统账户表的常规步骤。
3. **LIKE 与 CTAS**。L1 第 64 行没有生成列索引且 CHECK 未命名，第 75 行却要求生成列索引复制，L2 复用后断言 chk_c。分别给合法建表及明确命名、索引和生成表达式，L2 同时读源表与副本。R1/E-ddl/repl-create-table-like 第 6 步 gv 取自 b IS NOT NULL，新设计用 c+1 要分列。CTAS S1 第 65 行补 CREATE TABLE。B/create-table-select 第 10 步绑定的后两列为 1 和 a，不能当作新示例的 6/10、8/14。B2 仅证 1364，补一条无歧义的成功覆盖对照。S2 第 80–90 行源 SELECT 无序却写死保留 a 或 b。引入唯一顺序列并对源 SELECT 排序，在独立初态反转输入顺序，核对 IGNORE 与 REPLACE 的胜出行，目标 SELECT 排序无法控制输入。警告在目标操作后立即读。第 28 步仅绑定 1062。B6 受限范围保持。
4. **DROP DATABASE / TABLE**。DROP DATABASE D1 的 R4/ddl/drop-database 第 2–12 步只覆盖有表库和空库。保留扩展对象单列，事件用禁用状态，补 D3 第 108 行缺列定义的 CREATE TABLE d6.t6，写清初态与清理。DROP TABLE D1 的 repl-drop-table-lifecycle 第 82 步只断言 1051，第 83 步仅观察 m1，逐对象先判存在再读行。D2 第 92 行单条 DROP TABLE c,p 与第 95 行先删 c 再删 p 是不同操作，各用独立初态。D4 第 107 行混淆错误和 Note。R1/E-ddl/drop-table-new 第 12–17 步，普通 DROP TABLE v 和 nodb.t 均错误 1051，带 IF EXISTS 是成功且 Note 1051，v 仍在。分清 errno、警告、对象状态，B9 只绑定第 7 步成功码。
5. **RENAME / TRUNCATE**。RENAME R1 给 p1、p2 确切列定义，限定两库并检查索引、自增和中间名。R2 第 87、92 行统一 99，B4 是 repl-rename-table 第 48 步和 repl-rename-supp 第 9 步两个成功码。显式命名 ck_chk_1 与真正省略名的 CHECK 分开，父键加一条已被引用的种子并保留 NULL 对照。TRUNCATE Q3 第 96–98 行明确 repl-truncate-table 第 32、35 步均报 1701。清空子表仍保留约束，若写可成功路径，必须在独立初态先移除该外键再截断父表。自引用第 38 步独立观察。Q1 自增不能从缓存的表统计推断，记录自增步长、偏移、缓存配置和实际下一行。B5 受限范围保持。
6. **16 个 observed 分支全部重写 next_check**。原 branches.jsonl 中 16 条均为“重放判据 无，断言其显式预期”一类模板，主题页也有。逐条写清真实对象、会话、初态、单因素操作、检查字段与可判定预期或未决时如何区分结果、清理。无适用环境的只给前提与可审阅证据范围。不得编造硬判据。同步 README、主题摘要和用例、index.gaps、branches 的 scope/gap/next_check。保留原 ID、citation、criteria_steps 与所有原件。

## 复查

完整替代件写 breadth-work/d01cr1/，最后写 breadth-work/handoff/d01cr1.md。检查以下项目后还需逐项读内容和原证据，勿仅按关键字判通过。

```sh
r=reviews/breadth-8022/core-loop
shasum -a 256 -c "$r/D01c/delivery.sha256"
python3 -B "$r/check.py" D01cR1
python3 -B reviews/phase2-8022/check_frozen.py
```
