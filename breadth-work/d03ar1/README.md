# MySQL 8.0.22 核心因子 D03aR1：SELECT、WHERE、JOIN、GROUP BY、WINDOW、ORDER BY LIMIT、LOCKING READ（完整返修）

**任务标记**　`SQL8022-CORE-D03aR1-34fb5088fbaa`（D03a 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D03a 验收准备](../../reviews/breadth-8022/core-loop/D03a/precheck.md) · [D03a 首轮复核/七组返修](../../reviews/breadth-8022/core-loop/D03a/assessment.md) · [本批交接](../handoff/d03ar1.md)

本目录是 **D03a 完整返修（D03aR1）**：7 主题、55 原分支；按 `D03a/step-map.jsonl` 的真实 SQL/run/seq/初态/结果重写示例与 next_check；**只有 bound=true 的 criterion 可标绑定**，其余仅历史观察/独立预期。**仅静态审查和文档；未运行 SQL/数据库、未执行页内示例、未改原件/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/d03a/` 未改（`delivery.sha256` 11/11 OK）。

## 交付（仅 `breadth-work/d03ar1/`）

- `README.md`
- 7 主题：`topics/15.2-JOIN.md`、`15.2-SELECT.md`、`15.2-SELECT-GROUP-BY.md`、`15.2-SELECT-LOCKING-READ.md`、`15.2-SELECT-ORDER-BY-LIMIT.md`、`15.2-SELECT-WHERE.md`、`15.2-SELECT-WINDOW.md`
- `index.jsonl`（7 行）、`branches.jsonl`（55 行）
- 交接：`breadth-work/handoff/d03ar1.md`

## 计数与等级（与 D03a 一致）

- 55 分支：28 behavior（19 行集 + 9 错误无行集）、**27 observed**；无仅成功码/candidate/restricted；observed 全部保留等级。
- 每个主题页列 55 分支的真实步骤对照：`bound=true` 步骤按 criterion 标绑定；非 bound 步骤列历史结果且不升级；每分支含原 run 初态（建表/插入/会话设置，按 run 首步之前自动摘取）、独立检查与缺口。

## 七组返修逐项结果

1. **SELECT**
   - B1：`SELECT *`/`SELECT t.*`（#5/#6）；#7 `id+1 AS id1, CONCAT(s,'x') AS full`；#8 `SELECT 1 AS a, 2 AS a` 结果 `(1,2)`（同名 a 列，**不是 DISTINCT**）；#9 `SELECT id, * FROM t` 1064；#10 `SELECT id,t.*` 三行；#11 `SELECT v s` 别名。
   - B2 原句 `SELECT ALL DISTINCT v FROM t` 1221；B3 原句 `SELECT 1 UNION SELECT HIGH_PRIORITY 2` 1234；新对照（ALL/DISTINCT/DISTINCTROW、首分支/无 HIGH_PRIORITY）单列不绑定。
   - B4 给合法/非法子句顺序实句并区分文本顺序与逻辑求值；B5 8.0.22 含 INVISIBLE 列建表观察 1064、后续 1146 不证明隐藏列；B6 无 FROM 的列名/类型/行；B7 修饰符与 DISTINCT 改变重复数分开，不总说结果不变。

2. **WHERE**
   - 初态 `t(id,v,s)` 插 `(1,10,'a'),(2,NULL,'b'),(3,5,''),(4,20,'A'),(5,10,'b'),(6,20,'b')`；核字符集/大小写不敏感与二进制 COLLATE。
   - B1 `v=10` 得 1、5；B2 `v=NULL` 空、`<=> NULL`/`IS NULL` 命中；B3 `v=10 OR v=20 AND s='a'` 得 1、4、5；给 TRUE/FALSE/UNKNOWN 真值结果与过滤后集合。
   - B4 纠正顺序：`s=0` 六行、`s=''` 得 3、`v/0>1` 空、`s COLLATE utf8mb4_bin='a'` 得 1。
   - B7 `COUNT(*)` 对 `WHERE 1`、`0`、`'0'`、`'abc'`、`NULL`、`s AND v` 得 6、0、0、0、0、0；`v IS NOT NULL` 得 1、3、4、5、6。
   - B5 only `WHERE COUNT(*)>0` 1111；窗口/别名/未知列独立实句分别记录实际错误/行；别名须在同句 `SELECT v AS alias_v` 声明；B6 `MAX(v)` 得 4、6 与 `NOT IN` 含 NULL；B8 `LIKE 'a%'` 得 1、4。

3. **JOIN**
   - J1 用 r1-join 两行表 `t1(i1,j1)`/`t2(i2,j2)` 键 (1,2)/(1,3)，笛卡尔 4 行；#17、#20、#26 各核原投影（LEFT 未匹配补 NULL）；#20 `[1,1,1,1],[2,2,NULL,NULL]`。
   - B3 用 `n1(i,j)`/`n2(k,j)`：NATURAL/LEFT/RIGHT/USING 合并列、USING 3 列 vs ON 4 列、NATURAL+ON 1064。
   - J2 明列左右 id 对：内连接 4 对、左连接 6 对、WHERE r.w>100 仅 2 对、放 ON 后 4 对；`<=>` 对照 NULL；多重匹配计数。
   - B5 #22/#23/#26 引用范围 1054、#21/#24 重复对、#25 单行；B6 `PARTITION(p0/p1)`、`p9` 1735、#36–40 行绑定、#41 无派生表别名 1248；B7 #29 CROSS 无 ON 合法、#31 NATURAL+ON、#33 ON+USING 1064、#35 CROSS+ON 1064（#30/32/34/36 分开）；B8 1052；B9 #38 反连接空集（独立删 b 的 2 才返回 2）。

4. **GROUP BY**
   - 保留实际 NULL 与汇总 NULL 的 `GROUPING` 标志，投影中含 `COUNT(*)`；G2 成功对照不用未分组的 k，而用去 ASC 的 `GROUP BY v` + 另写 `ORDER BY v ASC`；复用 `t(id PK,v,s)`。
   - B4 `GROUP BY v ASC` 1064；B5 `GROUP BY v HAVING id>1` 1054；B6 `SELECT id,v,COUNT(*) ... GROUP BY v` 1055 分开；ONLY_FULL_GROUP_BY 两个独立会话开关并恢复，给 `MAX` 变体完整 FROM/行；B3/B7 用原观察实句与结果，不写错误码候选列表。

5. **WINDOW**
   - B2 仅 `window-unknown-name#6` 的 3579；合法命名 `WINDOW w AS (...)` 与内联等价保持同投影；按 `PARTITION BY k ORDER BY k,id ROWS` 按 id 的 s=**10,30,5**（第三行新分区从 5 起）；去 PARTITION 的 k,id 累计=10,30,35；无排序全组 35；仅 ORDER BY k 默认 RANGE=30,30,35；显式 ROWS/RANGE 同排序键/同值次序；外层 ORDER BY 不改窗口顺序；t2 全量种子/NULL/第二分区/空集。
   - B4 window-basics #20–25 依次 1235、1235、1235、1064、1235、3593；区分 batch1-supp2 #5–7 的 FROM FIRST/LAST 在 OVER 前/括号内；B5 WHERE/HAVING/GROUP BY 3593 分列；B6 具体 LAG/LEAD/NTILE 结果；B7 subquery-window-derived #26–36 区分 3579、3591、1064、3593、1235、3586、1210、3589；B8 DISTINCT 前后行数/重复值。

6. **ORDER BY LIMIT**
   - r2-order-by-limit #4 种子 v=`10,NULL,20,10,0,30`；#7 是 `v+1 AS k ORDER BY k,id`（结果不能当初态）；B1 覆盖 #5–13（`ORDER BY id`/`DESC`、`v+1 AS k`、`v,id`、`1,2`、`ABS(v-20),id`、未知列/0/2 三个 1054）；三页各两行、三页并集六行；另按 `v,id` 分页令同值跨页，说明快照条件。
   - B4 只绑 `LIMIT (SELECT 2)` 1064；core-select-join-table #49–58 裸 `LIMIT ?` 1064 仅观察；另写独立 SQL `PREPARE`/`EXECUTE USING`/`DEALLOCATE` 对照；写 `18446744073709551615` 与加一。
   - B2 多键/COLLATE；B3 三写法与边界；B5 完整 UNION/子查询/ROLLUP；B6 max_sort_length 记录原值/实际有效值/警告，不假定 4 生效；B7 上界/溢出/非法类型/OFFSET 边界。

7. **LOCKING READ**
   - B8：普通读三行、START、`i=2 FOR UPDATE` 得 `(2,20)`、`i>=2 ORDER BY i FOR UPDATE` 两行、COMMIT、复读三行（#5–10 绑定）。
   - B9：另建 i=2 的 v 为 NULL 表；`v IS NULL FOR SHARE`/`i=2 LOCK IN SHARE MODE` 得 `(2,NULL)`；空集；SKIP LOCKED 三行；`FOR SHARE SKIP LOCKED` 两行；`FOR SHARE NOWAIT` 得 `(2,NULL)`；`LOCK IN SHARE MODE SKIP LOCKED` 1064；COMMIT/复读（#5–14 绑定）。
   - B7 locking-concurrency #8–13 仅观察：锁住 1 时 `WHERE id=1 SKIP LOCKED` 仅可能空集，不能返回 2/3；另做无 WHERE 的 SKIP LOCKED 返回 2、3 与未锁点查；普通等待 1205 与 NOWAIT 3572 各独立初态；c2 锁持有者/c3 竞争者角色、限定等待、超时显式回滚、释放后新事务重试和清理；1205/3572/SKIP LOCKED 不升级；B1–B6 每项明确语句/具体观察（OF 别名、子查询内外、集合与 CTAS 分开），无权限只标锁观测前提。

## 证据与判据规则

- `branch_id`、`citation`、`criteria_steps` 照录 W00；55 行无增删；`scope`/`gap`/`next_check` 仅把 step-map `bound=true` 步骤写为绑定，非 bound 仅历史观察/独立预期；不复制整个摘录。
- 诊断紧接目标语句；先读响应/行/错误，再查表；错误无结果集，不写“成功空集”；双会话写明角色/时序/超时/回滚/释放/重试/清理；无权限只标锁观测前提；无 ORDER BY 不保证顺序、同值不保证稳定、外层排序不改窗口帧；行集按多重集/列名/列序。
- 版本 8.0.22；`GROUP BY ASC` 1064、`FULL OUTER JOIN` 1064、GROUPING SETS/CUBE、GROUPS/EXCLUDE/IGNORE NULLS/FROM LAST、LIMIT 参数/溢出、NOWAIT/SKIP LOCKED 等按 8.0.22 实际/观察。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/D03a/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py D03aR1
python3 -B reviews/phase2-8022/check_frozen.py
```

- `shasum`：D03a 原件 **11/11 OK**，exit 0。
- `check.py D03aR1`：**exit 0**，实际输出：
  ```json
  {"batch": "D03aR1", "topics": 7, "branches": 55, "links": 75, "status": "structure_only", "files": 11, "evidence": {"behavior": 28, "with_rows": 19, "error_no_rows": 9, "observed": 27}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 本批未运行数据库；所有独立预期/双会话设计需后续隔离验证；27 observed 保留；无权限/无并发/无第二会话处只给前提与可审阅范围。
- 8.0.22 与后续版本差异（GROUPING SETS/CUBE、GROUPS/EXCLUDE/IGNORE NULLS/FROM LAST、FULL OUTER JOIN、GROUP BY ASC 等）按实际/观察；并发变动分页快照、范围/表锁、索引提示/计划等保留缺口。
- 未提交推送；只新增 `breadth-work/d03ar1/` 与 `handoff/d03ar1.md`。
