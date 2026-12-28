# 外键专题：写入命中、动作矩阵、回滚与受限边界

> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。

[本批 README](README.md) · [索引](index.jsonl) · [FOREIGN KEY](topics/15.1-FOREIGN-KEY.md) · [CREATE TABLE 阅读版](../../ddl/15.1-CREATE-TABLE.md) · [分区专题](partitioning.md)

**专题 ID**　`D01b-FOREIGN-KEYS`（交叉专题，不计入 7 个 statement ID / 不新增 index 行）　**版本**　8.0.22　**风险**　高　**证据等级**　文档核对 + 历史绑定/观察/受限；未运行 SQL

> 本专题聚焦“父键被实际引用、未引用行不受影响、四类动作命中与回滚、级联与触发器、生成列/命名限制、restricted 边界”；未运行 SQL。**B12 只绑定建表成功**，不能推出动作矩阵；**B9 为 restricted，仅保留引用范围，不提供复现方案**。

## 1. 最小可核对初态（父键真的被引用 + 未引用行）

```sql
CREATE DATABASE d01b_fk;
USE d01b_fk;
CREATE TABLE parent(id INT NOT NULL PRIMARY KEY, name VARCHAR(20)) ENGINE=InnoDB;
INSERT INTO parent VALUES (1,'a'),(2,'b'),(3,'c');
CREATE TABLE child(id INT, pid INT, INDEX par_ind(pid),
  CONSTRAINT fk_child FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE CASCADE ON UPDATE CASCADE) ENGINE=InnoDB;
INSERT INTO child VALUES (1,1),(2,2),(3,NULL);  -- 1 被引用、2 被引用、NULL 允许
```
**必查**：`SHOW CREATE TABLE` 自动索引/约束；`KEY_COLUMN_USAGE`（pid→parent.id）、`REFERENTIAL_CONSTRAINTS`（UPDATE_RULE/DELETE_RULE）、`INNODB_FOREIGN`/`INNODB_FOREIGN_COLS`（有权限时）；写入 `child(4,99)` 1452、`UPDATE child SET pid=99` 1452；删父 1 后仅 child(1,1) 级联删、child(2,2)/child(3,NULL) 保留；**未被引用的父行/子行必须另设并核对保留**。

## 2. 动作矩阵（B12 独立种子）与回滚

| 动作 | CASCADE | SET NULL | RESTRICT | NO ACTION |
|---|---|---|---|---|
| 更新父键 1→10 | 子 pid→10 | 子 pid→NULL | 1451，父子不变 | 1451，父子不变 |
| 删除父键 | 子行删除 | 子 pid→NULL（若可空；NOT NULL 建表 1830） | 1451，父子不变 | 1451，父子不变 |
| 未引用父键 id=3 | 允许 | 允许 | 允许 | 允许 |

**独立初态（F2 共享）**：p1–p4 各 `(1),(2),(3)`；c1–c4 各 `(1)`（引用父 1）与 `(2)`（引用父 2，作受保护对照）；c2 pid 可空（SET NULL 仅 c2）；**父 3 未被引用**；约束明确 c1 ON UPDATE CASCADE ON DELETE CASCADE、c2 ON UPDATE SET NULL ON DELETE SET NULL、c3 ON UPDATE RESTRICT ON DELETE RESTRICT、c4 ON UPDATE NO ACTION ON DELETE NO ACTION。**每个更新/删除/回滚子项都从相同空库初态重建**（不连续叠加），WHERE 明确 `id=1`：更新命中 1 只改对应子行 c1 的 1→10 / c2 的 1→NULL，保护 pid=2；删除父 1 只删 c1 的 1 / 置空 c2 的 1，保护 pid=2；删父 3 允许且 c1 的 pid=2 保留；**回滚**：`START TRANSACTION; UPDATE p1 SET id=10 WHERE id=1; UPDATE p2 SET id=10 WHERE id=1; ROLLBACK;` 前后都查父/子，**尤其 c2 的 1 从 NULL 恢复为 1**；失败 1451 后也查父/子未变。

## 3. 依赖负例与版本分歧（B3）

| 条件 | 预期 | 独立核对 |
|---|---|---|
| 类型 INT vs BIGINT | 3780 | 失败后无表/约束 |
| 字符集 latin1 vs utf8mb4 | 3780 | 同上 |
| 父列无索引 | 1822 | 同上 |
| 子/父列数不匹配 | 1239 | 同上 |
| TEXT/BLOB 作 FK | 1170 | 同上 |
| 虚拟生成列引用 | 3733 | 同上 |
| 临时表子表 | 1215 | 同上 |
| 分区子表 | 1506 | 同上 |
| 子表 MyISAM | 接受但不登记/不强制 | `m_child(pid INT)` 单列；`SHOW CREATE`/`TABLES.ENGINE` 确认 MyISAM；`KEY_COLUMN_USAGE` 无 FK；插入单值 99 并读回 99（父表无 99） |
| `ON DELETE SET DEFAULT` | 三分记录：①手册限制（InnoDB/NDB 应拒绝）；②8.0.22 InnoDB 历史建表成功；③R2/readback/foreign-key.json 第 23–24 步删除父键 30 报 1451、子键仍为 30 | 不升级 B9；建表成功不等于动作成功；保留手册差异差异 |

## 4. 级联/触发器、自引用、命名与生成列

- **B7（级联不激活子表触发器）**：parent/child 级联删除子行时，子表 `BEFORE DELETE` 触发器**不**执行（log_t 0）；直接 DELETE 子表行 log_t +1；目标行与日志行独立核对。多级级联、触发器内再写/自引用未测。
- **B8 自引用**：`selfref(1,NULL),(2,1)` 合法；`(3,99)` 1452；CASCADE/循环引用未测，不预设。
- **B10 命名**：64 字符 FK 名成功；同 schema 同 64 字符名 1826；65 字符 1059；CHECK 64 字符成功、同名 3822、65 字符 1059；**FK 与 CHECK 同名可共存**（命名空间分开，`dual_sym` 历史成功）；大小写/重音/NDB 未测。
- **B11 生成列**：FK 引用存储/虚拟生成列及基列：虚拟生成列引用 3733；基列（存储生成列的基列）带 ON UPDATE CASCADE 1215；存储生成列被引用在历史中可建（需独立核）；运行级联顺序/NDB 未测。
- **B6 开关/删除**：初态显式 `child(..., INDEX par_ind(pid), CONSTRAINT fk_child FOREIGN KEY...)` 与 `child3(..., CONSTRAINT fk_sym FOREIGN KEY...)`；`foreign_key_checks=0` 可写孤儿行；恢复后保留；删被引用父表 3730；`ALTER TABLE child DROP INDEX par_ind` 1553；`ALTER TABLE child3 DROP FOREIGN KEY fk_sym` 清约束；child 切 MyISAM 3776；关闭检查后删父表/重建校验未测；会话变量保存/恢复。

## 5. restricted：B9 仅引用范围

`M/ctas-fk-crash-min.json#8` 与 `M/ctas-fk-crash-variant.json#5` 记录 `CREATE TABLE ... FOREIGN KEY ... SELECT` 返回 2013 并伴随服务端崩溃（日志 `mysqld got signal 11`；记录条件 log_bin=0、InnoDB、无外键前置表）。**本批仅标注引用范围与安全边界：不写复现步骤、不运行、不扩写闭环、不作常规候选**；log_bin=1 行复制、其他版本、完整条件未确认；如需处理另立安全评审/隔离计划。

## 6. 失败残留与缺口

- 每个负例/1451/1452 后查：`TABLES`、`KEY_COLUMN_USAGE`、`REFERENTIAL_CONSTRAINTS`、`STATISTICS`、父子行、约束自动索引；确认无半成品/无部分级联/无丢失；恢复 `foreign_key_checks` 后清理库。
- 缺口：并发/多级级联/自引用 CASCADE/触发器交互、NDB、关闭检查后删父表/重建、SET DEFAULT/MATCH 标准差异、B9 restricted 未复核；B12 四类动作与回滚均需独立执行，不能由建表成功推断。
