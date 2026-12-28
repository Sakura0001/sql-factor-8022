# MySQL 8.0.22 核心因子 D03b：子查询、派生表、LATERAL、UNION、WITH、WITH RECURSIVE

**任务标记**　`SQL8022-CORE-D03b-c11e5fd2e027`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D03b 验收准备](../../reviews/breadth-8022/core-loop/D03b/precheck.md) · [本批交接](../handoff/d03b.md)

本批按 PLAN 执行 **D03b 十二项**：`SUBQUERIES`、`SCALAR SUBQUERY`、`ROW SUBQUERY`、`IN SUBQUERY`、`EXISTS SUBQUERY`、`QUANTIFIED SUBQUERY`、`CORRELATED SUBQUERY`、`DERIVED TABLE`、`LATERAL DERIVED TABLE`、`UNION`、`WITH`、`WITH RECURSIVE`。**只做静态审查和文档，未运行 SQL/数据库、未执行页内示例、未改旧稿/证据/审查/调度、未复制手册正文、未提交推送。**

## 交付文件（仅 `breadth-work/d03b/`）

- `README.md`
- 12 主题（`topics/` 下上述稳定 ID）
- `index.jsonl`（12 行）、`branches.jsonl`（**79 行**）
- 交接：`breadth-work/handoff/d03b.md`

## 计数与证据分类

- 79 原分支：34 行集、9 错误无行集、1 仅成功、**35 observed**；无 candidate/restricted；observed 保留等级。
- observed 35：SUBQUERIES B1–B5；SCALAR B1–B5；ROW B1–B5；IN B1–B5；EXISTS B1–B5；QUANTIFIED B1–B4；CORRELATED B4–B5；DERIVED B5；LATERAL B4–B5；WITH-RECURSIVE B7。
- 每主题页含：定位/摘要、语法/默认值、互斥/前提、版本排除、来源、**独立设计对照（新 SQL/逐行预期）**、原 run 初态、每分支步骤表（仅 `bound=true` 标绑定；非 bound 历史观察）、缺口。`step-map` 79 行、748 关联、168 bound 全量核对；`next_check` 逐条给真实 SQL/run/seq，35 observed 逐条给独立预期，不只摘录历史/不复制模板。
- 风险：WITH RECURSIVE 高（无界递归/深度）；其余中。全部 `document_checked`（静态，非行为验收）。

## 十二主题核对（对应 precheck）

1. **SUBQUERIES**：列清输出形状（标量 1×1/行 1×N/表 M×N/EXISTS 真假）、允许位置与对应分支；DML 写入前后行/回退；CHECK/生成列/DEFAULT/LIMIT 禁用按原句；一错误不外推。
2. **SCALAR**：零行 NULL、一行 NULL、一行非 NULL、多行 1242、多列 1241；空结果 vs 一行 NULL 聚合（`MAX` NULL/`COUNT` 0）；`LIMIT 1` 压单行；长度/类型/可空性观察，字符集/排序继承缺口。
3. **ROW**：等长/列数错、字典序、含 NULL 先决列；单行比较、行 IN、`=ANY`/`>ALL` 按 8.0.22 实际（=ANY 可用、>ALL 1241 等；不引用手册“不支持”当定论）；B7 错误逐句。
4. **IN**：空集/仅 NULL/匹配兼 NULL/不匹配兼 NULL，投影 TRUE/FALSE/UNKNOWN 与 WHERE 保留 id；`NOT IN` 与 `NOT EXISTS` 仅条件成立时等价；B7 1241/1235/1064 分开；VALUES 直接 IN 异常观察不作正确断言。
5. **EXISTS**：`SELECT NULL`、空表、无 GROUP BY `COUNT`（产一行→真）、`LIMIT 0`、相关重复匹配；反连接/外层 NULL 键对照；B7 1064 仅原写法；双层 NOT EXISTS 反向数据缺口。
6. **QUANTIFIED**：ANY/SOME/ALL 与 NOT IN；空集（ANY 假/ALL 真）、NULL/混合逐项真值，否定位置分开；B6 列数 1241、LIMIT 位置/语法错分开。
7. **CORRELATED**：同别名遮蔽与显式改名、双层/HAVING/写入；B4 只观察 `optimizer_switch` 开关/设置，不证明改写；保存/恢复开关；B3 需可区分数据。
8. **DERIVED**：缺别名 1248、列别名数不匹配 1353 两例、正例；B3/B4 两个 1109 不混；外层/同层前表引用；合并/物化不凭行相同；B5 EXPLAIN 仅观察。
9. **LATERAL**：左右依赖、合法 JOIN 方向、无匹配保留、外层聚合/限制；B2 两个 1054、B3 1248 按原句；普通派生对照；B4 聚合限制未复现按 8.0.22 实际，B5 EXPLAIN 观察。
10. **UNION**：ALL/DISTINCT/混用去重范围、类型转换、首块列名、分支/全局排序分页；B4 两行 INTO 变量 1172 单列；B6 列数 1222；排除 8.0.22 不适用后续语法。
11. **WITH**：同名对象/作用域/前后引用/DML 位置；B5 r1-with #28 UPDATE 仅成功，不能当行集判据，读回另列；写入目标/未命中/失败残留。
12. **WITH RECURSIVE**：锚点类型、字符串宽度 1406、递归成员限制 3575、列数 1222、深度 3636；B7 右侧 LEFT JOIN 观察 3636/手册差异保留，不推定普遍支持；新样例均终止/低深度/时间上限/恢复；**不复跑历史无界语句**。

## 诊断/清理/一致性

- 诊断紧接目标语句；先读响应/行/错误再读表；错误无结果集，不写“成功空集”；写入核目标/未命中/回退；递归/超时/失败后恢复 `optimizer_switch`/`cte_max_recursion_depth`/sql_mode 并清理；无权限/后续版本特性只给前提与可审阅范围；行集按多重集、无 ORDER BY 不保证顺序。
- 12 主题、README、index.gaps、branches scope/gap/next_check 同步；79 分支/34 行集/9 错误无行集/1 仅成功/35 observed 与 queue/precheck 一致；citation/criteria_steps 照录 W00；仅 `bound=true` 标绑定，非 bound 不升级；不复制手册。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py D03b
```

```json
{"batch": "D03b", "topics": 12, "branches": 79, "links": 100, "status": "structure_only", "files": 16, "evidence": {"observed": 35, "behavior": 44, "with_rows": 34, "success_only": 1, "error_no_rows": 9}}
```

`check.py` exit **0**；12 ID、79 分支、citation/criteria、nodes/sections、100 本地链接全部通过；证据分类与 queue/precheck 一致（44 behavior / 34 with_rows / 1 success_only / 9 error_no_rows / 35 observed）。

## 遗留

- 本批未运行数据库；新设计/独立预期需后续隔离验证；35 observed 保留；递归样例仅低深度静态设计，禁止复跑历史无界语句。
- 手册与 8.0.22 差异（ROW 与 ALL/ANY、IN (VALUES)、LATERAL 聚合限制、递归 LEFT JOIN、`WITH ... INSERT` 等）按原句/观察记录，不引用手册当已测；优化器/EXPLAIN/性能不硬判；不复制手册。
- 未提交推送；只新增 `breadth-work/d03b/` 与 `handoff/d03b.md`。
