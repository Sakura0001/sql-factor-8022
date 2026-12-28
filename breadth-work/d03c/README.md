# MySQL 8.0.22 核心因子 D03c：DUAL、括号查询表达式、SELECT INTO、集合运算、TABLE、VALUES

**任务标记**　`SQL8022-CORE-D03c-3a39aa5aac4f`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D03c 验收准备](../../reviews/breadth-8022/core-loop/D03c/precheck.md) · [本批交接](../handoff/d03c.md)

本批按 PLAN 执行 **D03c 六项**：`DUAL`、`PARENTHESIZED QUERY EXPRESSIONS`、`SELECT INTO`、`SET OPERATIONS`、`TABLE`、`VALUES`。**只做静态审查和文档，未运行 SQL/数据库、未执行页内示例、未做文件导出或锁测试、未改旧稿/证据/审查/调度、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/d03c/`）

- `README.md`
- 6 主题：`topics/15.2-DUAL.md`、`PARENTHESIZED-QUERY-EXPRESSIONS`、`SELECT-INTO`、`SET-OPERATIONS`、`TABLE`、`VALUES`
- `index.jsonl`（6 行）、`branches.jsonl`（41 行）
- 交接：`breadth-work/handoff/d03c.md`

## 计数与证据分类

- 41 原分支：15 behavior（11 行集、4 错误无行集）、**26 observed**；无仅成功码/candidate/restricted；citation/criteria_steps 照录 W00，无增删；`D03c/step-map.jsonl` 41 行/408 步关联/78 项绑定逐分支对照；仅 `bound=true` 标绑定，非 bound 仅观察；26 observed 逐条具体独立预期。
- 风险：SELECT INTO 中（OUTFILE/DUMPFILE/变量作用域）、TABLE 中（锁/双连接）、SET OPERATIONS 中、VALUES 中、括号查询中、DUAL 低；全部 `document_checked`（静态，非行为验收）。

## 六主题核对（对应 precheck）

1. **DUAL**：B6/B7 绑定常量/NULL/函数/WHERE/别名；无 FROM 与 FROM DUAL 结果同；`WHERE 1=0`/NULL 空集；`*` 1096、`SELECT DUAL` 1064、`d.DUAL` 1146、`FROM DUAL,t`/JOIN 组合 1064、别名 1064/1054；`CREATE TABLE dual` 1064；逐句限原句。B1–B5 observed。
2. **PARENTHESIZED-QUERY-EXPRESSIONS**：单块 `(SELECT 1)` 与整个 `(SELECT 1 UNION SELECT 2)` 分开；整体/分支 LIMIT/OFFSET/ORDER/INTO 分层；`B4` 双重 LIMIT/ORDER 1235（`pqe-basics#20` 绑定）；B5 重复 INTO 3953 与 INTERSECT/EXCEPT 1064 分开；无最终 ORDER BY 不固定；8.0.31 后续能力不前移。B2/B3/B6 observed。
3. **SELECT-INTO**：会话/局部/OUT 作用域；先 `SET @n=-99` 哨兵，零行后回读 -99、警告与绑定范围分列；多行 1172、列数 1222、子查询 INTO 3954 各单列；**B3 #7 实为子查询 INTO 3954，不是 TABLE**；`INTO @x` 10、`INTO @y` 20；OUTFILE/DUMPFILE 只列语法/权限/路径/行数/格式/历史错误边界，不提供实际文件操作或路径。B1/B4/B5/B6 observed。
4. **SET-OPERATIONS**：UNION 混用方向（先 ALL 后 DISTINCT 整体去重；先 DISTINCT 后 ALL 保留重复）、重复 NULL、空集、列名取首块/类型综合各块、排序作用域/分页；列数 1222、整体 ORDER BY 首块名/序号、`ORDER BY MAX(x)` 3028；`INTO` 1172/3954 与修饰符/锁不混写；B5 #29 标量子查询 1242 与 `TABLE ... INTERSECT/EXCEPT/MINUS` 三句 1064 无关；B7/B8 按句绑定；B1–B6 observed。
5. **TABLE**：全列/重复行/ORDER BY/LIMIT；`IN (TABLE t2)`、标量 TABLE 1241、`TABLE t1 GROUP BY x` 1064（同层非法）与作派生表允许分开；B4 #12 仅绑行集；B5 原 `TABLE d6.lk FOR UPDATE` 后竞争方 `SELECT ... FOR UPDATE NOWAIT` 得 3572（原 #58），查持锁方；另写有界双连接文档（固定 InnoDB 主键、事务、命中/未命中、竞争、超时、ROLLBACK 释放、复读），**不实际执行**。B4/B5/B6 observed。
6. **VALUES**：ROW/空行/宽度/DEFAULT/列名/序号；`3942` 空行、`1136` 宽度不同、`3943` DEFAULT、`1064` 字符串/负 LIMIT、未命名列 1054 按原句；**B8 #3–5 独立 VALUES 排序为原始行序（历史 2,1,3），#6–8 外层 SELECT 明确排序得 1,2,3/3,7 等**；语义预期、原始行序与判据是否比较顺序分开；与 IN-SUBQUERY B4 异常仅引用，不作通则/复现；写入例有显式事务、每写立即 SHOW WARNINGS、目标/未命中、ROLLBACK 后核。B1–B5 observed。

## 诊断/清理/一致性

- 诊断紧接目标语句；先读响应/行/错误再读表/变量；错误无结果集不写“成功空集”；写入独立初态/显式事务/未命中/回滚；OUTFILE/DUMPFILE/锁测试仅文档/前提；行集按多重集、无最终 ORDER BY 不固定；会话变量/锁/隔离/超时保存恢复；清理 `DROP DATABASE`。
- 6 主题、README、index.gaps、branches scope/gap/next_check 同步；41 分支/11 行集/4 错误无行集/26 observed 与 queue/precheck 一致；仅 bound 标绑定，非 bound 不升级；不复制手册。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py D03c
```

```json
{"batch": "D03c", "topics": 6, "branches": 41, "links": 52, "status": "structure_only", "files": 10, "evidence": {"observed": 26, "behavior": 15, "with_rows": 11, "error_no_rows": 4}}
```

`check.py` exit **0**；6 ID、41 分支、citation/criteria、nodes/sections、52 本地链接全部通过；证据分类与 queue/precheck 一致（15 behavior / 11 with_rows / 4 error_no_rows / 26 observed）。

## 遗留

- 本批未运行数据库/未做文件导出/未做锁测试；新设计与独立预期需后续隔离验证；26 observed 保留。
- OUTFILE/DUMPFILE 路径/权限/secure_file_priv、TABLE 锁双连接、括号/集合 8.0.31 后续能力、VALUES 独立排序异常等只按原句/观察/前提，不硬判、不复制手册。
- 未提交推送；只新增 `breadth-work/d03c/` 与 `handoff/d03c.md`。
