# 触发器专题：时机/事件、顺序、OLD/NEW、体、删除与限制

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-TRIGGERS `

**稳定 ID**　`W02E-TRIGGERS`　**别名/检索词**　触发器、TRIGGER、BEFORE、AFTER、FOLLOWS、PRECEDES、OLD、NEW　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
触发器入口：CREATE [DEFINER = user] TRIGGER trg {BEFORE|AFTER} {INSERT|UPDATE|DELETE} ON tbl FOR EACH ROW [FOLLOWS|PRECEDES other_trg] trigger_body；DROP TRIGGER [IF EXISTS] [schema.]trg；SHOW TRIGGERS/SHOW CREATE TRIGGER。
```

## 规则与限制

- 时机/事件：BEFORE/AFTER × INSERT/UPDATE/DELETE 六组合；FOR EACH ROW 必需；OLD/NEW 可用性按事件（INSERT 无 OLD、DELETE 无 NEW、UPDATE 二者）；不能返回结果集。
- 顺序：同表同事件同时间点触发器可按 FOLLOWS/PRECEDES 相对其他触发器排序；不能跨表/事件/时间点；同名同表同事件唯一；触发器名库内唯一/大小写规则。
- 权限/定义：TRIGGER 权限；DEFINER 默认 CURRENT_USER；触发器不能建在 TEMPORARY 表或视图上；不能使用动态 SQL/返回结果集；存储函数/触发器限制按 27.3/27.9；触发器不能引用生成列 NEW/OLD（按生成列限制）。
- 体：单语句或 BEGIN...END 复合语句（15.6）；可用 SET/IF/循环/游标/处理器；隐式提交/DDL/事务控制禁用；触发器内不能修改被触发同一表（按限制）。
- 版本：CREATE TRIGGER IF NOT EXISTS 8.0.29+ 排除；8.0.22 目标；8.0.23+ 不可见列/GIPK 不影响触发器基本语法；触发器与复制/外键/CHECK/生成列/DDL 交互待核实。

- 触发器内可执行语句/禁止语句、同一表修改限制、触发器与存储函数/复制/外键级联/CHECK/生成列/临时表/DDL/隐式提交交互、DEFINER/权限、触发器顺序与错误/回滚、SHOW 输出、版本差异（8.0.29 IF NOT EXISTS 排除）未穷举；按 15.1.22/27.3/27.9/15.1.20.8 回查。
- 不预填触发器执行次数/顺序/结果/错误码；不把触发器当应用逻辑实测。

## 独立初态对照 SQL

### 对照 1：BEFORE vs AFTER（同事件）

**独立初态**：独立初态：表 t(id INT PRIMARY KEY, v INT) 初值 (1,10)；两副本分别建 BEFORE/AFTER INSERT 触发器并插入 (2,20)。

```sql
-- 写法 A
CREATE TRIGGER trg_bi BEFORE INSERT ON t FOR EACH ROW SET NEW.v = NEW.v + 1; INSERT INTO t VALUES (2,20);

-- 写法 B
CREATE TRIGGER trg_ai AFTER INSERT ON t FOR EACH ROW SET @seen = NEW.v; INSERT INTO t VALUES (2,20);
```

**观察点（待验证；不预填结果）**：BEFORE 可在写入前改 NEW 值；AFTER 在写入后执行（不能改已写入行，但可读 NEW/写其他表/变量）；观察最终 v 与 @seen；不预设结果/触发器内限制。

### 对照 2：FOLLOWS vs PRECEDES（同表同事件）

**独立初态**：独立初态：t(id INT PRIMARY KEY, v INT) 初值 (1,10)；已有触发器 trg1/trg2 分别按独立副本创建；测试顺序。

```sql
-- 写法 A
CREATE TRIGGER trg1 BEFORE UPDATE ON t FOR EACH ROW SET NEW.v = NEW.v + 1; CREATE TRIGGER trg2 BEFORE UPDATE ON t FOR EACH ROW PRECEDES trg1 SET NEW.v = NEW.v * 2; UPDATE t SET v=10 WHERE id=1;

-- 写法 B
CREATE TRIGGER trg1 BEFORE UPDATE ON t FOR EACH ROW SET NEW.v = NEW.v + 1; CREATE TRIGGER trg2 BEFORE UPDATE ON t FOR EACH ROW FOLLOWS trg1 SET NEW.v = NEW.v * 2; UPDATE t SET v=10 WHERE id=1;
```

**观察点（待验证；不预填结果）**：FOLLOWS/PRECEDES 仅在同表/同事件/同时间点触发器间调整顺序；PRECEDES 先执行 trg2 后 trg1，FOLLOWS 先 trg1 后 trg2；顺序影响 NEW 变换结果；观察最终 v；不预设。

### 对照 3：BEFORE INSERT 改 NEW vs 生成列/CHECK

**独立初态**：独立初态：t(a INT, b INT AS (a+1) VIRTUAL, CONSTRAINT chk CHECK (a>0))；两副本分别触发/插入。

```sql
-- 写法 A
CREATE TRIGGER trg_bi BEFORE INSERT ON t FOR EACH ROW SET NEW.a = 1; INSERT INTO t (a) VALUES (0);

-- 写法 B
CREATE TRIGGER trg_bi BEFORE INSERT ON t FOR EACH ROW SET NEW.b = 5; INSERT INTO t (a) VALUES (1);
```

**观察点（待验证；不预填结果）**：BEFORE 可改基列 NEW.a，影响生成列/CHECK 检查；生成列不能被 NEW/OLD 直接赋值/引用（按生成列限制）；观察错误/行/约束；不预设。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；CREATE TRIGGER 8.0；FOLLOWS/PRECEDES 8.0；IF NOT EXISTS 8.0.29+ 排除；不可见列/GIPK 后版本排除；无 8.0.23+ 专属触发器语法。

**未确认/待核实**：
- 触发器执行顺序/同一表限制/错误回滚/复制/外键/CHECK/生成列/临时表/DDL/隐式提交、DEFINER/权限、SHOW 输出、错误码留实测/后续；不预填。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.22（create-trigger）；15.1.34（drop-trigger）；27.3.1（trigger-syntax）；27.9（view-restrictions，相关限制）；15.1.20.8（generated columns）；nodes create-trigger,drop-trigger,trigger-syntax,create-table-generated-columns
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-trigger, drop-trigger, trigger-syntax, create-table-generated-columns。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
