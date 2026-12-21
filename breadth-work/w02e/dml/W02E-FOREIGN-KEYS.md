# 外键专题：父子列/索引、动作、检查开关、增删与引擎差异

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-FOREIGN-KEYS `

**稳定 ID**　`W02E-FOREIGN-KEYS`　**别名/检索词**　外键、FOREIGN KEY、CASCADE、SET NULL、RESTRICT、NO ACTION、SET DEFAULT、MATCH、foreign_key_checks　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
外键入口：CREATE TABLE/ALTER TABLE 中 [CONSTRAINT [symbol]] FOREIGN KEY [index_name] (col,...) REFERENCES parent (col,...) [MATCH FULL|PARTIAL|SIMPLE] [ON DELETE action] [ON UPDATE action]；action=RESTRICT|CASCADE|SET NULL|NO ACTION|SET DEFAULT；ALTER TABLE ADD/DROP FOREIGN KEY；DROP TABLE/TRUNCATE TABLE 受引用限制；foreign_key_checks 开关。
```

## 规则与限制

- 父子列：列类型/字符集/排序规则需兼容；父表被引用列需索引（主键/唯一/普通索引）；子表外键列自动/手动需索引；引用列数一致；自引用允许但注意动作/限制。
- 动作：RESTRICT/NO ACTION（InnoDB NO ACTION 立即=RESTRICT；NDB 检查时机手册有 deferred/RESTRICT 两种表述，8.0.22 目标补丁待核实）；CASCADE/SET NULL（子列可空）；SET DEFAULT 解析器识别但 InnoDB/NDB 拒绝；MATCH 被允许但会使同语句 ON DELETE/UPDATE 被忽略。
- 检查开关：foreign_key_checks=0 可绕过运行时外键检查/允许删父表/导入顺序，但不改变元数据/后续重新启用后不一致数据风险；DDL 与外键检查在 8.0 的行为/原子 DDL 需核对；不把关闭开关当推荐。
- 增删：ALTER TABLE ADD CONSTRAINT FOREIGN KEY / DROP FOREIGN KEY；删外键需约束名（自动名 tbl_ibfk_N）；父表 DROP/TRUNCATE 受引用限制，可先删子表/外键或同一 DROP 列表；外键动作/触发器/级联顺序按文档。
- 引擎：InnoDB 支持；NDB 支持但限制/检查时机不同；MyISAM/MEMORY 等忽略外键定义（解析但不强制）；分区表/临时表/生成列/全文/空间等限制按 26.6/15.1.20.5。
- 版本/错误：8.0.22 目标；8.0.23+ 不可见列/GIPK 排除；SET DEFAULT 引擎拒绝、MATCH 忽略为文档规则；不预填错误码/级联行数。

- 外键与触发器/级联顺序、ON UPDATE 动作细节、自引用、复合外键、外键与分区/临时表/生成列/全文/空间限制、元数据锁/DDL 锁、foreign_key_checks 的版本/复制/原子 DDL 交互、NDB 检查时机与明确错误码未穷举；按 15.1.20.5/1.6.3.2/26.6 回查。
- 不把外键定义在非 InnoDB 引擎上的解析/忽略行为当强制；不预填修复/级联结果。

## 独立初态对照 SQL

### 对照 1：NO ACTION vs RESTRICT（InnoDB 示例）

**独立初态**：独立初态：parent(id PK)、child(id PK,pid, FOREIGN KEY(pid) REFERENCES parent(id))；两副本各初始化；删除父行前子行存在。

```sql
-- 写法 A
DELETE FROM parent WHERE id=1; -- 默认/NO ACTION

-- 写法 B
ALTER TABLE child DROP FOREIGN KEY child_ibfk_1; ALTER TABLE child ADD CONSTRAINT fk_p FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE RESTRICT; DELETE FROM parent WHERE id=1;
```

**观察点（待验证；不预填结果）**：InnoDB 下 NO ACTION（默认）与 RESTRICT 都立即拒绝删除被引用父行；NDB 的 NO ACTION 检查时机手册表述不一致（deferred vs treated as RESTRICT），8.0.22 目标补丁待核实；观察错误/子行是否保留；不预设错误码/NDB 结果。

### 对照 2：CASCADE vs SET NULL

**独立初态**：独立初态：parent(id PK)、child(id PK, pid INT NULL, FK ON DELETE CASCADE/SET NULL)；两副本独立、子列可空。

```sql
-- 写法 A
CREATE TABLE child (id INT PRIMARY KEY, pid INT NULL, CONSTRAINT fk_p FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE CASCADE); DELETE FROM parent WHERE id=1;

-- 写法 B
CREATE TABLE child (id INT PRIMARY KEY, pid INT NULL, CONSTRAINT fk_p FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE SET NULL); DELETE FROM parent WHERE id=1;
```

**观察点（待验证；不预填结果）**：CASCADE 删除子行；SET NULL 将子 pid 置 NULL（子列可空）；动作仅 ON DELETE/ON UPDATE 指定方向；观察子行/外键约束/触发器影响；不预设级联/触发器顺序。

### 对照 3：SET DEFAULT / MATCH 的行为

**独立初态**：独立初态：parent(id PK)、child(pid INT)；两副本分别尝试 SET DEFAULT 与 MATCH。

```sql
-- 写法 A
CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE SET DEFAULT);

-- 写法 B
CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) MATCH FULL ON DELETE CASCADE ON UPDATE CASCADE);
```

**观察点（待验证；不预填结果）**：SET DEFAULT 被解析但 InnoDB/NDB 拒绝（标 engine_rejected）；MATCH 被允许但会忽略同语句 ON DELETE/UPDATE，实际始终 MATCH SIMPLE；观察建表/后续动作是否生效；不预设。

### 对照 4：外键检查开关 vs 正常检查

**独立初态**：独立初态：parent/child 数据违反外键（child.pid 指向不存在 parent）；两副本分别以 foreign_key_checks 默认/关闭插入。

```sql
-- 写法 A
SET SESSION foreign_key_checks=1; INSERT INTO child VALUES (1,999);

-- 写法 B
SET SESSION foreign_key_checks=0; INSERT INTO child VALUES (1,999); SET SESSION foreign_key_checks=1;
```

**观察点（待验证；不预填结果）**：默认检查拒绝孤儿行；关闭时可能允许写入，但数据不一致；重新启用不自动修补；关闭开关影响 DDL/删除顺序，需清理/重建；观察错误/数据一致性；不把关闭当推荐。

### 对照 5：外键索引与父表删除

**独立初态**：独立初态：parent(id PK)、child(pid 索引由 FK 自动/手动)；parent 有子行；两副本分别直接 DROP parent 或同句 DROP child,parent。

```sql
-- 写法 A
DROP TABLE parent;

-- 写法 B
DROP TABLE child, parent;
```

**观察点（待验证；不预填结果）**：被引用父表直接删除受外键限制；同句删除父子表可整体完成（按文档/原子 DDL）；子表外键列需索引（自动创建/已有）；观察错误/表是否存在；不预设错误码/原子性细节。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；InnoDB/NDB 外键 8.0；SET DEFAULT 引擎拒绝；MATCH 忽略动作；NO ACTION/NDB 时机待核实；不可见列 8.0.23+、GIPK 8.0.30+ 排除；AUTOEXTEND 8.0.23+ 与 FK 无关。

**未确认/待核实**：
- NDB NO ACTION 的 deferred/RESTRICT 矛盾、目标 8.0.22 补丁行为、foreign_key_checks 与原子 DDL/复制、外键级联顺序/触发器、锁/死锁、错误码与 affected 行数留实测/后续。
- 本页只文档规则与对照，不声明某引擎下结果。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.20.5（create-table-foreign-keys）；15.1.9（alter-table）；15.1.20（create-table）；15.1.32（drop-table）；15.1.37（truncate-table）；1.6.3.2（constraint-foreign-key）；26.6（partitioning-limitations）；7.1.8（server-system-variables）；nodes create-table-foreign-keys,create-table,alter-table,drop-table,truncate-table,server-system-variables,partitioning-limitations
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-table-foreign-keys, create-table, alter-table, drop-table, truncate-table, server-system-variables, partitioning-limitations, constraint-foreign-key。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
