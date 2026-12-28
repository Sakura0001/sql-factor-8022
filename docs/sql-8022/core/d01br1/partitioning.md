# 分区专题：ALTER TABLE PARTITION 的裁剪、交换与维护

> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。

[本批 README](README.md) · [索引](index.jsonl) · [ALTER TABLE PARTITION](topics/15.1-ALTER-TABLE-PARTITION.md) · [FOREIGN KEY](topics/15.1-FOREIGN-KEY.md) · [CREATE TABLE 阅读版](../../ddl/15.1-CREATE-TABLE.md) · [DDL 场景](../../ddl-scenarios.md)

**专题 ID**　`D01b-PARTITIONING`（交叉专题，不计入 7 个 statement ID / 不新增 index 行）　**版本**　8.0.22　**风险**　高　**证据等级**　文档核对 + 历史绑定/观察；未运行 SQL

> 本专题把分区维护动作（ADD/DROP/TRUNCATE/REORGANIZE/EXCHANGE/REMOVE/COALESCE/维护）与裁剪、行归属、交换闭环串起来；未运行 SQL。`ALTER TABLE PARTITION` 的 B1–B4、B7、B9–B11 只绑定成功码，**成功不等于分区/行归属正确**；每个动作都需前后 `I_S.PARTITIONS`、每分区 id/行值集合、全表行数与失败残留。

## 1. 统一初态与可区分种子

```sql
CREATE DATABASE d01b_part;
USE d01b_part;
CREATE TABLE t(id INT, y INT) ENGINE=InnoDB
PARTITION BY RANGE (y) (
  PARTITION p0 VALUES LESS THAN (1991),
  PARTITION p1 VALUES LESS THAN (1995),
  PARTITION p2 VALUES LESS THAN (1999),
  PARTITION p3 VALUES LESS THAN (2002)
);
INSERT INTO t VALUES (1,1985),(2,1992),(3,1996),(4,1998),(5,2000),(6,2001);
-- 期望：p0=(1), p1=(2), p2=(3,1996;4,1998), p3=(5,2000;6,2001)；表无主键，以可区分 id/行值核对（不用 PK 集合）
```
**观察**：`SELECT PARTITION_NAME, PARTITION_METHOD, PARTITION_EXPRESSION, PARTITION_DESCRIPTION, TABLE_ROWS FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='d01b_part' AND TABLE_NAME='t' ORDER BY PARTITION_ORDINAL_POSITION;` 与每分区 `SELECT * FROM t PARTITION(pN)`；不要只看 `TABLE_ROWS`（统计可能滞后），以分区内实际行集为准。

## 2. 裁剪与行归属

| 动作 | 预期效果 | 必查（独立预期） | 不适用/限制 |
|---|---|---|---|
| `ALTER TABLE t ADD PARTITION (PARTITION p4 VALUES LESS THAN (2005))` | 新增 p4，旧分区/旧行保持 | 新分区 DESC、旧行集不变；插 y=2004 落入 p4；重名 1517、越序 1493、`IF NOT EXISTS` 1064 | 仅 RANGE/LIST 适用；HASH/KEY 用 `ADD PARTITION PARTITIONS n`（B10） |
| `DROP PARTITION p0` | 删除 p0 **及其行**（破坏性） | 仅 p0 行消失、其它分区/行保留；`I_S.PARTITIONS` 无 p0；不存在 1508、`IF EXISTS` 1064 | HASH/KEY 不可 `DROP PARTITION`（1512）；分区丢失是预期效果 |
| `TRUNCATE PARTITION p3` | 清空 p3 行，保留 p3 定义与其它分区 | p3 行空、p0–p2 行保留、p3 仍在；`TRUNCATE ALL` 清空全部分区；不存在 1735 | 非分区表 1505；`TRUNCATE` 不激活 DELETE 触发器（见触发器 T5） |
| `REORGANIZE PARTITION p2 INTO (...)` | 按新边界重分布 p2 行；不丢行 | 新 p2a/p2b 边界；y=1996→p2a、1998→p2b；全表行数不变；`nosuch` 1507 | 只能重组已有分区；与 ADD COLUMN 等组合受语法/算法限制 |
| `REMOVE PARTITIONING` | 去掉分区定义，保留全表行 | `SELECT COUNT(*) FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='d01b_part' AND TABLE_NAME='t' AND PARTITION_NAME IS NOT NULL` 为 0；`SHOW CREATE` 无分区；全表行集不变 | 与 ADD COLUMN 同语句顺序敏感（B9/B11）；非分区表无操作 |
| `COALESCE PARTITION n` / `ADD PARTITION PARTITIONS n` | 仅 HASH/KEY；合并/增加分区数，行保留并按新分区数重分布 | 分区计数与每分区行集；`COALESCE 10` 1508；KEY 表同样核对 | 仅 HASH/KEY；RANGE/LIST 报 1480/不支持 |

**两套观察分开**：①裁剪/计划：`EXPLAIN SELECT * FROM t WHERE y=1992` 的 `partitions` 列仅作观察，不预设优化器一定裁剪；②实际归属：`SELECT * FROM t PARTITION (p0/p1/p2/p3)` 逐分区读实际行集，不把计划列当归属证明。`ALTER TABLE t ADD COLUMN c INT PARTITION BY HASH(id) PARTITIONS 4`（B9）使旧 RANGE 定义整体替换为 HASH；`ADD COLUMN zz, PARTITION BY...` 历史 1064，且同形在 combos/combos2 曾出现 1064 vs 成功——必须独立复验顺序/版本敏感。

## 3. 交换（EXCHANGE PARTITION）两侧种子与闭环

```sql
CREATE DATABASE d01b_ex;
USE d01b_ex;
CREATE TABLE t1(id INT, y INT) ENGINE=InnoDB
PARTITION BY RANGE(y) (PARTITION p0 VALUES LESS THAN (1991), PARTITION p1 VALUES LESS THAN MAXVALUE);
INSERT INTO t1 VALUES (1,1985),(2,1992);   -- p0={1}, p1={2}
CREATE TABLE nt(id INT, y INT) ENGINE=InnoDB;
INSERT INTO nt VALUES (9,1980);            -- nt={9}（可区分！）
ALTER TABLE t1 EXCHANGE PARTITION p0 WITH TABLE nt;
-- 期望：t1 全表 (2,1992),(9,1980)；p0 仅 (9,1980)；nt 仅 (1,1985)；总行数 3 不变
```
**失败/边界**：
- `nt` 加入越界 `(7,1995)` 后再交换 p0 → 1737；两侧行不变。`WITHOUT VALIDATION` 历史允许越界行进入 p0（单独观察，不作默认路径）。
- `nt` 多一列 `extra` → 1736；不存在的分区 → 1735；不存在的表 → 1146；**B5 绑定第 23 步 1736**：`t1 ADD COLUMN c INT, ALGORITHM=INSTANT` 后与仅有 (id,y) 的 `nt` 交换 → 1736（结构不匹配；R1 交换 run #22–23）。**1731 是另一个初态**：`repl-alter-table-partition-combos` 第 22–27 步中分区表 `pe(id)` 先 `ADD COLUMN c INT, ALGORITHM=INSTANT`，再建匹配的 `ex(id,c)`，`EXCHANGE p0 WITH ex` 与 `WITHOUT VALIDATION` 均报 1731；它不在 B5 的 13 个绑定步骤内，只能另列，不能把 1731 与 1736 混用。失败后查两侧行/列/分区不变。
- 交换前提：`nt` 必须是非分区表、结构一致、无外键/触发器（按手册/独立前提核查）、`nt` 行必须落在目标分区范围；历史未覆盖完整传输表空间闭环。
- **B8 DISCARD/IMPORT PARTITION TABLESPACE**：只保留 observed 引用范围（`DISCARD` 后目标分区不可读 1814；`IMPORT` 未导出 1812；完整 `FLUSH TABLES FOR EXPORT`+文件复制闭环 probe 不提供）；不构造闭环、不把 DISCARD 成功当数据可恢复。

## 4. 维护与失败残留

- `ANALYZE/CHECK/REPAIR/OPTIMIZE/REBUILD PARTITION`：结果行按独立预期；维护不改变行/分区定义；`ANALYZE p3,p3` 结果 `Error/Operation failed`（不抛错）；`ANALYZE p3, CHECK p3`、`ANALYZE p3, ADD COLUMN c` 1064；子分区 `REBUILD p0sp0` 1507；无分区表 `ANALYZE` 返回 Error、`TRUNCATE` 1505。
- 失败后统一查：`I_S.PARTITIONS`（名称/边界/ORDINAL/引擎）、每分区实际行集、全表行数与 id/行值集合、`SHOW CREATE TABLE` 分区子句；确认无半成品/无丢失/无错误重分布后再 `DROP DATABASE`。
- 并发/锁/元数据锁/物理文件清理未测；`ROW_COUNT`/`TABLE_ROWS` 不能替代实际行集。

## 5. 缺口

- 8 个仅成功码分支（B1–B4、B7、B9–B11）均需独立核对前后分区/行；B5 完整传输表空间闭环、第 23 步 1736 的 INSTANT 结构路径与交换并发未测；1731 仅属 combos 的独立初态，不能记入 B5；B6 重复键/子分区/维护组合未穷尽；B8 只保留 observed 引用。
- 分区键完整规则（唯一键/主键必须含分区键、表达式、列类型、外键/全文/临时表限制）未穷尽；NDB/非 InnoDB 分区未测；不复制手册正文。
