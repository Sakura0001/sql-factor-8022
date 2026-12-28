# MySQL 8.0.22 核心因子 D03bR1：子查询、派生表、LATERAL、UNION、WITH、WITH RECURSIVE（完整返修）

**任务标记**　`SQL8022-CORE-D03bR1-819a0cb1f4ae`（D03b 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [D03b 验收准备](../../reviews/breadth-8022/core-loop/D03b/precheck.md) · [D03b 首轮复核/九组返修](../../reviews/breadth-8022/core-loop/D03b/assessment.md) · [本批交接](../handoff/d03br1.md)

本目录是 **D03b 完整返修（D03bR1）**：12 主题、79 原分支；按 `D03b/step-map.jsonl` 的真实 SQL/run/seq/初态/判据重写；**只有 bound=true 的 criterion 可标绑定**（observed 关联步骤另标、不证明改写）；35 observed 逐条给具体独立预期。**仅静态审查和文档；未运行 SQL/数据库、未执行页内示例、未改原件/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/d03b/` 未改（`delivery.sha256` 16/16 OK）。

## 交付（仅 `breadth-work/d03br1/`）

- `README.md`
- 12 主题：`topics/` 下 `15.2-SUBQUERIES`、`SCALAR-SUBQUERY`、`ROW-SUBQUERY`、`IN-SUBQUERY`、`EXISTS-SUBQUERY`、`QUANTIFIED-SUBQUERY`、`CORRELATED-SUBQUERY`、`DERIVED-TABLE`、`LATERAL-DERIVED-TABLE`、`UNION`、`WITH`、`WITH-RECURSIVE`
- `index.jsonl`（12 行）、`branches.jsonl`（79 行）
- 交接：`breadth-work/handoff/d03br1.md`

## 计数（与 D03b 一致）

79 分支：44 behavior（34 行集、9 错误无行集、1 仅成功）、**35 observed**；无 candidate/restricted；citation 与 168 criteria_steps 引用保持；748 关联保留；observed 保留等级。风险：WITH RECURSIVE 高。

## 九组返修逐项结果

1. **IN-SUBQUERY**：独立设计外层 `x=10,20,NULL,40`、内层 `u(v)=10,NULL,30`：IN 投影 T,U,U,U；NOT IN F,U,U,U；WHERE IN 仅 1、NOT IN 无行；匹配兼 NULL 的 NOT IN 为 FALSE（10 不保留）；内层过滤 NULL 后 IN 1,2、NOT IN 2,4；仅 NULL 的 IN/NOT IN 均空；空集 IN 空、NOT IN 保留 1,2,3,4；NOT EXISTS 等值保留 2,3,4；投影与 WHERE 双重判据。对照 in-subquery #26–30；`in#24` 列数 1241、`#25` IN 子查询 LIMIT 1235、`#26` 行构造成功、`#29` ANY 常量列表 1064 逐句分开，**不把行构造写 1235**。
2. **QUANTIFIED-SUBQUERY**：单列 `u(v)` 必须 `VALUES (10),(NULL)`；`10=ANY` 真、`10=ALL` 未知、`10<>ALL`/`10 NOT IN` 假；`10,20,NULL > ALL` 依次 F,U,U；补 SOME（=ANY）、全 NULL（ANY/ALL 均 NULL）、空集（ANY 假/ALL 真/NOT IN 真）与否定位置；仅 `=ANY` 对应 IN、`<>ALL` 对应 NOT IN；列数 1241、LIMIT 1235、语法 1064、行构造 =ANY 成功/ >ALL 1241 分别；删除“11?”。
3. **ROW-SUBQUERY**：按 `(a,b)>(1,5)` 对 id=1..4 为 F,T,T,U；id=3 `(2,NULL)` 首列 2>1 已真→返回 2、3；另 `(1,NULL)` 第二列才决定为 UNKNOWN；区分 `=`、`<=>`、字典序；`row#14/15/18/19/22` 与 `row-subquery#41/42/44` 单列；=ANY 成功不外推 >ALL（1241）。
4. **EXISTS / CORRELATED**：EXISTS 设计 `u(id PK,k)` 改 `(1,1),(3,1),(2,2)`（主键不重复、k 重复）；EXISTS 对外层 1、2 各一次，反连接 3；空表、无 GROUP BY COUNT 一行→真、HAVING COUNT>0 假、LIMIT 0 假/LIMIT 1 真分列。CORRELATED `v`/`w` 改 VARCHAR；别名遮蔽与显式改名两条可区分完 SQL（内层 m 两行=2 vs 相关 1/2）；双层 EXISTS/HAVING 计数；保存/恢复真实 `optimizer_switch`（B4 关联 4 开关检查仍 observed，不证明改写）。
5. **UNION**：B4 仅 `r1-union#26` `SELECT 1 UNION SELECT 2 INTO @u` 1172；另列单行 INTO 成功与列数 1222；首块列名、各块类型综合、数值/字符串合并、重复次数、ALL/DISTINCT 混用范围（先 ALL 后 DISTINCT 整体去重；先 DISTINCT 后 ALL 保留重复）、分支/全局排序分页；无全局 ORDER BY 不固定顺序。
6. **WITH-RECURSIVE**：新示例与 B5/B7 next_check 去掉无终止递归；历史 `r1-with-recursive#26` 3636 仅静态引用、禁执行；以独立计数列终止，字符串截断不得阻止终止；低深度+超时双限、恢复保存值（不固定 1000）；深度 10/n<100/外层无序 LIMIT 3 不承诺 1,2,3→改 n<5、外层 `ORDER BY n LIMIT 3`；区分递归内部 `LIMIT 2`（#8）；B3 #15 严格 1406 与 CAST 正例、B4 #17 聚合 3575、B10 #38 列数 1222 分开；B7 #32–34 LEFT JOIN 右侧 3636 仅观察。
7. **SUBQUERIES / WITH / CORRELATED 写入与 SCALAR**：写入补完整初态、显式事务、每写响应后立即 `SHOW WARNINGS`、目标与未命中行、ROLLBACK 后再核；去掉 PostgreSQL 草稿注释。WITH B5 `r1-with#28` 仅成功、#29/missing-four#81 读回仅观察；先后引用 CTE 正反例，未知列 y 不是前向引用。SCALAR 零行/NULL/1242/1241 对照；B3 长度/类型/可空性、空表 vs 无分组聚合区分。
8. **DERIVED / LATERAL**：普通聚合 JOIN 无外层引用；另给同层前表引用 1109、外层查询块相关、合法 LATERAL 对照；B1 1248/1353（两例）、B3/B4 两条 1109 按实句；LATERAL 缺别名用 `lateral-derived#17` 原句、去掉不存在的 d.w；#13/#14 两个方向 1054 单列；LEFT JOIN LATERAL 保留第三行 NULL；EXPLAIN 不证明性能/结果。
9. **35 observed 与证据范围**：35 条逐条给具体结果/错误/可判断不变量（非“逐项给出/按实际”）；保留 748 关联、168 criteria_steps 引用与原 citation；CORRELATED B4 虽 observed 仍关联 #15–18 四开关检查（不称无关联、不证明改写）；67 条同时含 `expect_rows`/`expect_errno` 的绑定在同一记录完整显示；历史只作证据，多 run 初态分列不拼执行顺序；主题/README/索引/分支/交接同步。

## 诊断/清理/一致性

- 诊断紧接目标语句；先读响应/行/错误再读表；错误无结果集不写“成功空集”；写入独立初态/显式事务/未命中/回滚；递归终止/低深度/时间上限/恢复保存值，不复跑历史无界；EXPLAIN/优化器/性能不硬判；行集按多重集、无 ORDER BY 不固定顺序。
- 12 主题、README、index.gaps、branches scope/gap/next_check 同步；79 分支/34 行集/9 错误无行集/1 仅成功/35 observed 与 queue/precheck 一致；citation/criteria_steps 未改；仅 bound 标绑定、非 bound 不升级；不复制手册。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/D03b/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py D03bR1
python3 -B reviews/phase2-8022/check_frozen.py
```

- `shasum`：D03b 原件 **16/16 OK**，exit 0。
- `check.py D03bR1`：**exit 0**，实际输出：
  ```json
  {"batch": "D03bR1", "topics": 12, "branches": 79, "links": 100, "status": "structure_only", "files": 16, "evidence": {"behavior": 44, "with_rows": 34, "observed": 35, "error_no_rows": 9, "success_only": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 本批未运行数据库；新设计/独立预期需后续隔离验证；35 observed 保留；递归仅低深度静态设计，历史无终止只引用。
- 手册与 8.0.22 差异（ROW 与 ALL/ANY、IN (VALUES) 异常、LATERAL 聚合限制、递归 LEFT JOIN、`WITH ... INSERT`、INTO 多行等）按原句/观察；优化器/EXPLAIN/性能不硬判；不复制手册。
- 未提交推送；只新增 `breadth-work/d03br1/` 与 `handoff/d03br1.md`。
