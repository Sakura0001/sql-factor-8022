# 索引专题：建表内联、CREATE/DROP、ALTER 串联

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-INDEXES `

**稳定 ID**　`W02E-INDEXES`　**别名/检索词**　索引、INDEX、PRIMARY KEY、UNIQUE、FULLTEXT、SPATIAL、表达式索引、不可见索引　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
索引入口：CREATE TABLE 内联 INDEX/KEY/UNIQUE/PRIMARY/FULLTEXT/SPATIAL；CREATE INDEX [UNIQUE|FULLTEXT|SPATIAL] ... ON t (key_part...) [index_option]；DROP INDEX ... ON t；ALTER TABLE ADD/DROP/RENAME INDEX、ALTER INDEX VISIBLE|INVISIBLE；key_part: col[(len)] | (expr) [ASC|DESC]。
```

## 规则与限制

- 入口串联：内联建表适合随表定义；CREATE INDEX/DROP INDEX 是独立语句（映射 ALTER TABLE）；ALTER TABLE 可改索引、可见性、名称/算法/锁。
- 类型：PRIMARY KEY（每表一个、非空唯一）、UNIQUE（多 NULL 按引擎/唯一语义）、普通 INDEX/KEY、FULLTEXT、SPATIAL（列 NOT NULL、InnoDB/MyISAM）。
- 键部分：复合多列顺序影响最左前缀；前缀长度用于字符串/二进制；表达式键部分需括号且遵循函数/确定性规则；ASC/DESC 影响排序存储（8.0 降序索引）。
- 可见性：CREATE INDEX ... INVISIBLE / ALTER INDEX ... VISIBLE|INVISIBLE 在 8.0.22 可用（不可见索引）；不可见列 8.0.23+ 排除；二者不是同一概念。
- 索引选项：KEY_BLOCK_SIZE、COMMENT、WITH PARSER（FULLTEXT）、ENGINE_ATTRIBUTE/SECONDARY_ENGINE_ATTRIBUTE、ALGORITHM/LOCK（在线 DDL）；引擎/键长/行格式限制、主键/唯一/外键索引要求按引擎。
- 生成列：虚拟/存储生成列可建二级索引；虚拟索引值物化/键长/行格式限制；表达式索引与生成列索引是不同写法。
- 修改代价/限制：索引增删可能 COPY/INPLACE/INSTANT（取决于引擎/操作）；`ALGORITHM=INSTANT` 仅默认锁；主键/唯一/外键列索引不可随意删；索引名在表内唯一（大小写/长度规则）。

- 索引键长/行格式/引擎限制（如 InnoDB 3072/767 字节、前缀长度单位）未逐项展开；全文解析器/停用词/ngram、空间索引/坐标系/几何类型限制留后续。
- 表达式索引/函数键/降序索引的可用性/优化器使用/EXPLAIN 不属本页实测。
- 8.0.23+ 不可见列、GIPK、8.0.31+ 集合运算等排除；不可见索引 8.0.22 可用。
- 外键自动索引/约束索引删除限制、FULLTEXT/SPATIAL 对 NULL/引擎/分区的限制未穷举。

## 独立初态对照 SQL

### 对照 1：内联索引 vs 独立 CREATE INDEX

**独立初态**：独立初态：表 t(id INT PRIMARY KEY, c1 VARCHAR(20), v INT) 已存在，先 CREATE TABLE 不含 c1 索引；两写法各自独立建表/初始化。

```sql
-- 写法 A
CREATE TABLE t (id INT PRIMARY KEY, c1 VARCHAR(20), v INT, KEY idx_c1 (c1));

-- 写法 B
CREATE TABLE t (id INT PRIMARY KEY, c1 VARCHAR(20), v INT); CREATE INDEX idx_c1 ON t (c1);
```

**观察点（待验证；不预填结果）**：两者目标索引结构相同；内联仅建表时可用；独立 CREATE INDEX 可在已有表/build 后加；观察 SHOW INDEX/SHOW CREATE TABLE 索引顺序/名称；不预设执行计划。

### 对照 2：普通/唯一/主键/全文/空间

**独立初态**：独立初态：t(id INT PRIMARY KEY, c1 VARCHAR(64), g GEOMETRY NOT NULL, v TEXT)；每种索引在独立副本上建。

```sql
-- 写法 A
CREATE UNIQUE INDEX uq_c1 ON t (c1); CREATE FULLTEXT INDEX ft_v ON t (v);

-- 写法 B
CREATE SPATIAL INDEX sp_g ON t (g); CREATE INDEX idx_cols ON t (c1(10), v);
```

**观察点（待验证；不预填结果）**：唯一索引约束唯一性；FULLTEXT/SPATIAL 有引擎与列条件（SPATIAL 需 NOT NULL/InnoDB 或 MyISAM）；复合/前缀键部分列顺序/长度影响键；不预设可选性/性能。

### 对照 3：前缀 vs 表达式 vs 降序

**独立初态**：独立初态：t(id INT PRIMARY KEY, c1 VARCHAR(64), v INT)；分别建索引。

```sql
-- 写法 A
CREATE INDEX idx_prefix ON t (c1(10));

-- 写法 B
CREATE INDEX idx_desc ON t (v DESC); -- 或 CREATE INDEX idx_expr ON t ((v+1));
```

**观察点（待验证；不预填结果）**：前缀索引只索引前 len；降序索引声明 DESC；表达式键部分需额外括号、受函数/类型/确定性规则；比较 SHOW INDEX/键长度/可用查询；不预设优化器是否使用。

### 对照 4：可见性：不可见索引 vs 不可见列

**独立初态**：独立初态：t(id INT PRIMARY KEY, c1 INT)；A 用索引可见性，B 试列可见性。

```sql
-- 写法 A
CREATE INDEX idx_c1 ON t (c1) INVISIBLE; ALTER TABLE t ALTER INDEX idx_c1 VISIBLE;

-- 写法 B
CREATE TABLE t2 (id INT, c1 INT INVISIBLE);
```

**观察点（待验证；不预填结果）**：8.0.22 支持索引 INVISIBLE/VISIBLE；列 VISIBLE/INVISIBLE 属 8.0.23+，在 8.0.22 应作为语法排除/负例；观察 SHOW INDEX Visible 与错误。

### 对照 5：DROP INDEX vs ALTER TABLE DROP INDEX

**独立初态**：独立初态：表 t 有 idx_c1；两副本各自初始化。

```sql
-- 写法 A
DROP INDEX idx_c1 ON t;

-- 写法 B
ALTER TABLE t DROP INDEX idx_c1;
```

**观察点（待验证；不预填结果）**：两者等价（DROP INDEX 映射 ALTER TABLE）；主键需用 DROP PRIMARY KEY 或 DROP INDEX `PRIMARY` 处理；观察 SHOW INDEX/约束保留；不预设锁/算法。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；降序索引/表达式键/不可见索引 8.0 可用；不可见列 8.0.23+ 排除；GIPK 8.0.30+ 排除；8.0.29+ IF NOT EXISTS 不用于索引语法（按具体语句核对）。

**未确认/待核实**：
- 索引条件下推/覆盖/最左前缀/表达式索引使用/索引合并/优化器提示效果、键长边界、FULLTEXT/SPATIAL 行为、在线 DDL 算法/锁、并发 DDL 限制留后续实测；不预填。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.15（create-index）；15.1.27（drop-index）；15.1.9（alter-table）；15.1.20（create-table）；15.1.20.9（create-table-secondary-indexes）；10.3.12（invisible-indexes）；17.12.1（innodb-online-ddl-operations）；nodes create-table,create-index,drop-index,alter-table,create-table-secondary-indexes,invisible-indexes,innodb-online-ddl-operations
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-table, create-index, drop-index, alter-table, create-table-secondary-indexes, invisible-indexes, innodb-online-ddl-operations。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
