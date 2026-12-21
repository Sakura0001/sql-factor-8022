# 生成列专题：VIRTUAL/STORED、索引、限制与 ALTER VALIDATION

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-GENERATED-COLUMNS `

**稳定 ID**　`W02E-GENERATED-COLUMNS`　**别名/检索词**　生成列、GENERATED COLUMN、VIRTUAL、STORED、WITH VALIDATION、WITHOUT VALIDATION　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
生成列入口：CREATE TABLE / ALTER TABLE 中 col data_type [GENERATED ALWAYS] AS (expr) [VIRTUAL|STORED] [NOT NULL|NULL] [UNIQUE [KEY]] [[PRIMARY] KEY] [COMMENT]; ALTER TABLE ADD/CHANGE/MODIFY COLUMN；虚拟生成列可建二级索引；表达式确定性/函数限制。
```

## 规则与限制

- VIRTUAL（默认，不存储、读时计算）vs STORED（写入/更新时计算并存储）；可混用；可引用任意基列（基列定义顺序不限），引用其他生成列须先定义。
- 限制：生成列不能 AUTO_INCREMENT、不能以 AUTO_INCREMENT 列为基列；禁用非确定性函数/变量/子查询/存储函数/可加载函数；外键不能引用虚拟生成列；触发器不能用 NEW/OLD 引用生成列；INSERT/UPDATE 显式写生成列只允许 DEFAULT。
- 索引：InnoDB 支持虚拟生成列二级索引，可与普通/存储生成列组合、可 UNIQUE；索引记录物化生成列值；键长/行格式限制；表达式索引与生成列索引不同。
- ALTER：ADD/CHANGE/MODIFY 生成列；15.1.9.2 的 WITH/WITHOUT VALIDATION 仅用于 ADD/CHANGE/MODIFY 虚拟生成列（默认 WITHOUT），与 alter_option 逗号分隔；存储生成列改表达式/类型可能拷贝/限制。
- 复制/DDL：CREATE TABLE LIKE 保留生成列信息，CREATE TABLE SELECT 不保留；生成列在 ALTER/ADD/DROP 的依赖；分区表中生成列限制；8.0.22 与 8.0.23+ 不可见列/GIPK 无关。

- 生成列表达式允许函数清单/确定性/类型转换/截断错误、虚拟索引物化/键长/行格式、ALTER 算法/拷贝/依赖、外键/触发器/分区/复制/视图限制、生成列与 CHECK/UNIQUE 交互未穷举；按 15.1.20.8/15.1.20.9/15.1.9.2 回查。
- 不把 VIRTUAL/STORED 当实测；8.0.23+ 不可见列/GIPK 不混入。

## 独立初态对照 SQL

### 对照 1：VIRTUAL vs STORED

**独立初态**：独立初态：表 t(a INT, b INT)；两副本分别建生成列并写入 a。

```sql
-- 写法 A
CREATE TABLE t (a INT, b INT GENERATED ALWAYS AS (a + 1) VIRTUAL); INSERT INTO t (a) VALUES (1); SELECT a,b FROM t;

-- 写法 B
CREATE TABLE t (a INT, b INT GENERATED ALWAYS AS (a + 1) STORED); INSERT INTO t (a) VALUES (1); SELECT a,b FROM t;
```

**观察点（待验证；不预填结果）**：VIRTUAL 读取时计算、不存储；STORED 写入时计算并存储；两者约束/索引/ALTER 行为不同；观察列元数据/写入 DEFAULT/更新 a 后 b 变化；不预设存储/执行计划。

### 对照 2：生成列索引 vs 普通列索引

**独立初态**：独立初态：t(a INT, b INT GENERATED ALWAYS AS (a+1) VIRTUAL)；两副本分别建索引。

```sql
-- 写法 A
CREATE TABLE t (a INT, b INT AS (a+1) VIRTUAL, KEY idx_b (b));

-- 写法 B
CREATE TABLE t (a INT, b INT AS (a+1) VIRTUAL, c INT, KEY idx_bc (b,c));
```

**观察点（待验证；不预填结果）**：InnoDB 虚拟生成列可建二级索引；与普通/存储列组合；键长/行格式限制；观察 SHOW INDEX/执行计划/索引值物化；不预设可用性/性能。

### 对照 3：显式写生成列 DEFAULT vs 写值

**独立初态**：独立初态：t(a INT, b INT AS (a+1) VIRTUAL)；各副本插入一行。

```sql
-- 写法 A
INSERT INTO t (a, b) VALUES (1, DEFAULT);

-- 写法 B
INSERT INTO t (a, b) VALUES (1, 99);
```

**观察点（待验证；不预填结果）**：生成列显式写入只允许 DEFAULT；显式非 DEFAULT 应报错（3105 类候选，未实测）；观察错误/行是否写入；不预设错误码。

### 对照 4：ALTER ADD 虚拟生成列：WITH VALIDATION vs WITHOUT

**独立初态**：独立初态：表 t(a INT, b INT) 含既有数据；两副本分别执行 ALTER。

```sql
-- 写法 A
ALTER TABLE t ADD COLUMN g INT AS (a + 1) VIRTUAL, WITH VALIDATION;

-- 写法 B
ALTER TABLE t ADD COLUMN g INT AS (a + 1) VIRTUAL, WITHOUT VALIDATION;
```

**观察点（待验证；不预填结果）**：WITH/WITHOUT VALIDATION 仅用于 ADD/CHANGE/MODIFY 虚拟生成列，默认 WITHOUT；WITH 拷贝/校验、WITHOUT 可能原地不校验；两 alter_option 用逗号；观察错误/是否拷贝/后续读；不预设。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；生成列 8.0；WITH/WITHOUT VALIDATION 8.0.22 可用（默认 WITHOUT）；不可见列 8.0.23+ 排除、GIPK 8.0.30+ 排除；无 8.0.23+ 专属生成列语法。

**未确认/待核实**：
- 表达式/类型/截断/索引/ALTER 算法/外键/触发器/复制/分区/视图边界与错误码留实测/后续；不预填。
- 本页只文档规则与对照；不把 8.0.46 手册全部行为套到 8.0.22。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.20.8（create-table-generated-columns）；15.1.20.9（create-table-secondary-indexes）；15.1.9.2（alter-table-generated-columns）；15.1-GENERATED-COLUMN；nodes create-table-generated-columns,create-table-secondary-indexes,alter-table-generated-columns,create-table,alter-table
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-table-generated-columns, create-table-secondary-indexes, alter-table-generated-columns, create-table, alter-table。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
