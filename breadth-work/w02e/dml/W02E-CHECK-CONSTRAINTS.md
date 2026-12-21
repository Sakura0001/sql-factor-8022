# CHECK 专题：表级/列级、ENFORCED/NOT ENFORCED、ALTER 与限制

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-CHECK-CONSTRAINTS `

**稳定 ID**　`W02E-CHECK-CONSTRAINTS`　**别名/检索词**　CHECK、CHECK CONSTRAINT、ENFORCED、NOT ENFORCED、检查约束　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
CHECK 入口：CREATE TABLE / ALTER TABLE 中 [CONSTRAINT [symbol]] CHECK (expr) [[NOT] ENFORCED]；可表级或列级；ALTER TABLE ADD/DROP/ALTER CHECK；CHECK 默认 ENFORCED；8.0.16 起强制执行。
```

## 规则与限制

- CHECK 表达式为布尔：TRUE/UNKNOWN 通过，FALSE 违反；含 NULL 的三值逻辑；表达式必须确定性/不以生成列? 按 15.1.20.6 限制。
- ENFORCED（默认）在 INSERT/UPDATE 时检查；NOT ENFORCED 仅保留元数据不阻止写入；ALTER CHECK/ALTER CONSTRAINT 切换；ADD/DROP CHECK 需约束名/符号。
- 命名/自动名：CONSTRAINT symbol 可显式命名；省略自动生成 `<tbl>_chk_<n>`；符号最长 64；DROP CHECK symbol vs DROP CONSTRAINT symbol。
- 与 INSERT IGNORE/ODKU/UPDATE IGNORE/REPLACE 等写入语句的错误降级关系不简单等同（按文档/待核实）；CHECK 与生成列/分区/外键/触发器独立；CHECK 约束不用于外键引用。
- 版本：8.0.16 起强制执行；8.0.22 目标支持；不可见列/GIPK 等后版本项不影响 CHECK；非 ENFORCED 约束元数据保留。

- CHECK 表达式/函数/确定性/子查询/变量/生成列引用限制、NULL/UNKNOWN、IGNORE/ODKU/REPLACE 下错误是否降级、ALTER 校验/拷贝、约束名/元数据/分区/复制/触发器交互未穷举；按 15.1.20.6/15.1.9 回查。
- 不预填错误码/检查结果；初稿已有候选按原证据分层。

## 独立初态对照 SQL

### 对照 1：ENFORCED vs NOT ENFORCED

**独立初态**：独立初态：表 t(id INT) 含一行 id=1；两副本分别建 CHECK 并插入 id=0。

```sql
-- 写法 A
CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0)); INSERT INTO t VALUES (0);

-- 写法 B
CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0) NOT ENFORCED); INSERT INTO t VALUES (0);
```

**观察点（待验证；不预填结果）**：ENFORCED（默认）应拒绝违反 CHECK 的行；NOT ENFORCED 保留约束但允许写入；观察错误/行是否存在；不预设错误码。

### 对照 2：表级 vs 列级 CHECK

**独立初态**：独立初态：t(id INT, v INT)；两副本分别建约束。

```sql
-- 写法 A
CREATE TABLE t (id INT, v INT, CONSTRAINT chk_v CHECK (v >= 0));

-- 写法 B
CREATE TABLE t (id INT, v INT CHECK (v >= 100));
```

**观察点（待验证；不预填结果）**：表级可引用多列；列级通常单列（按语法）；命名/自动命名/删除方式相同；观察 SHOW CREATE TABLE/约束名/违反行为；不预设错误码。

### 对照 3：ALTER TABLE ADD CHECK vs DROP CHECK

**独立初态**：独立初态：t(id INT) 有数据 id=1,2；两副本分别添加约束后测试/删除约束。

```sql
-- 写法 A
ALTER TABLE t ADD CONSTRAINT chk_id CHECK (id > 0); ALTER TABLE t DROP CHECK chk_id;

-- 写法 B
ALTER TABLE t ADD CONSTRAINT chk_id CHECK (id > 0) NOT ENFORCED; ALTER TABLE t DROP CONSTRAINT chk_id;
```

**观察点（待验证；不预填结果）**：ADD 默认 ENFORCED 检查既有数据/后续写入；DROP CHECK/DROP CONSTRAINT 删除（需符号）；NOT ENFORCED 仅元数据；观察约束是否存在/写入结果；不预设。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；CHECK 强制执行自 8.0.16；NOT ENFORCED 8.0.16+；不可见列/GIPK 等后版本项排除；无 8.0.23+ 专属 CHECK 语法。

**未确认/待核实**：
- 表达式限制/错误降级/IGNORE 行为/ALTER 校验/复制/触发器/约束名/元数据留实测/后续；不预填结果。
- 本页只文档规则与对照。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.20.6（create-table-check-constraints）；15.1.9（alter-table）；15.1.20（create-table）；15.1-CHECK；nodes create-table-check-constraints,create-table,alter-table
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-table-check-constraints, create-table, alter-table。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
