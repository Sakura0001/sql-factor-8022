# MySQL 8.0.22 会话、诊断、预处理与计划 M2：PREPARE、EXECUTE、DEALLOCATE PREPARE、SET、SET NAMES、SHOW WARNINGS、SHOW ERRORS、SHOW CREATE TABLE、SHOW INDEX、EXPLAIN

**任务标记**　`SQL8022-CORE-M2-c3c796b82782`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [M2 预检](../../reviews/breadth-8022/core-loop/M2/precheck.md) · [本批交接](../handoff/m2.md)

本批按 PLAN 执行 **M2 十项**。**只做静态审查和文档，未运行 SQL/数据库、未改全局设置/持久化、未做跨用户/协议/受限操作、未改旧稿/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/m2/`）

- `README.md`
- 10 主题：`topics/15.5-PREPARE.md`、`EXECUTE`、`DEALLOCATE-PREPARE`、`15.7-SET`、`SET-NAMES`、`SHOW-WARNINGS`、`SHOW-ERRORS`、`SHOW-CREATE-TABLE`、`SHOW-INDEX`、`15.8-EXPLAIN`
- `index.jsonl`（10 行）、`branches.jsonl`（**65 行**）
- 交接：`breadth-work/handoff/m2.md`

## 计数与等级（按预检保留）

- 65 分支：**2 behavior**（EXECUTE B1/B6，均只绑行集）、**49 observed**、8 pending、4 candidate、2 restricted；citation/criteria_steps 照录 W00；`M2/step-map.jsonl` 65 行/625 关联；仅 `bound=true` 标绑定。
- pending：PREPARE B1/B2/B4/B7、EXECUTE B7、DEALLOCATE B5、SHOW WARNINGS B2/B3（原级保留，gap 写明缺哪项独立证据）；candidate：SET B6/B7、SET NAMES B5、SHOW ERRORS B5（仅候选范围、不设计复现/不升级）；restricted：PREPARE B6（作用域与存储程序）、DEALLOCATE B3（会话终止自动释放）仅保留引用/限制，不摘抄操作、不列新设计；不抄旧批次。
- 风险：PREPARE/EXECUTE/SET/SHOW WARNINGS 高；DEALLOCATE/SET NAMES/SHOW ERRORS/SHOW CREATE/SHOW INDEX/EXPLAIN 中。全部 `document_checked`（静态，非行为验收）。

## 十主题要点

1. **PREPARE**：同一连接时间线 `PREPARE s1`→`SET @v=2`→`EXECUTE`→`DEALLOCATE`→执行 1243；名称会话作用域（B 另一连接 1243）、同名覆盖、失败覆盖；占位符位置（SELECT/WHERE/LIMIT 成功；ORDER BY/FROM/IN 按 8.0.22 实际）、引号内问号、参数个数；来源限制；`max_prepared_stmt_count` 上限前提；失败后旧语句状态；B8 参数推导 `SELECT ? + 1`=3；B6 restricted 仅限制。
2. **EXECUTE**：种子 `t(a INT,b VARCHAR(20))` 三行 `(1,'x'),(2,'y'),(3,'z')`；#7 `@v=2` 得 [[2]]、#9 `@v=3` 得 [[3]]；#57 `ORDER BY a LIMIT ?` 且 `@n=2` 得 [[1],[2]]（不证 CALL）；参数个数 1210、类型/INTO/未准备或已释放 1243、非用户变量错误、元数据变更（ALTER 后执行）分列；B7 pending。
3. **DEALLOCATE PREPARE**：释放后执行/再释放 1243；不存在/已释放 1243；B4 上限前提/计数；B5 存储过程内 PREPARE/DEALLOCATE 不泄漏到调用者（EXECUTE 1243）；B3 会话终止仅受限引用。
4. **SET**：用户变量 `@v=1→2→'a'`、B 读 NULL；SESSION/LOCAL/@@ 作用域与 B 新连接默认；GLOBAL/PERSIST 仅隔离前提/记录/恢复，不全局/不持久化；多变量错误后残留按实际；candidate B6/B7 仅范围。
5. **SET NAMES**：固定四项 `character_set_client/connection/results`、`collation_connection`；同字节 `é` 给 HEX/长度/排序/读回；`SET NAMES` vs `SET CHARACTER SET` 四项差异；错误（1115/1273）前后四项值复原；B5 仅候选。
6. **SHOW WARNINGS**：每个诊断动作**独立重置触发**→立即 `SHOW WARNINGS`；成功/警告/错误对照；`LIMIT`/总数/`SHOW COUNT`；是否清空诊断区/普通查询干扰/另一会话/`max_error_count`/`sql_notes`/CALL 分列；历史工具附加动作区分原记录与独立时序；B2/B3 pending。
7. **SHOW ERRORS**：错误后/仅警告后/成功独立重置；LIMIT/不支持子句；`@@error_count/@@warning_count` 与 SHOW COUNT 对照；B5 仅候选（存储程序/预处理/客户端）。
8. **SHOW CREATE TABLE**：实列/默认/复合索引列序/前缀/表达式/唯一/可见性；表/视图/自增初态独立；`ai` 的 AUTO_INCREMENT 在 TRUNCATE/INSERT 后变化；DEFINER 过程仅前提；`sql_mode=''` 下 ROW_FORMAT 对照；估计/格式不固定；全部 observed。
9. **SHOW INDEX**：稳定字段（Key_name/Seq/Column/Non_unique/Sub_part/Visible/Expression/Collation）逐项；WHERE 过滤；不存在表/库/视图/临时表/I_S；ANALYZE/INVISIBLE/DISABLE/DROP/外键自动索引前后；`Cardinality` 不固定；权限仅最小前提、不跨用户。
10. **EXPLAIN**：`EXPLAIN tbl` 表结构 vs `EXPLAIN SELECT` 普通计划 vs `EXPLAIN ANALYZE` 执行属性；TRADITIONAL/JSON/TREE；DELETE/UPDATE/INSERT/REPLACE（不实际写）/TABLE；`SHOW WARNINGS` 重写 Note；`FOR CONNECTION` 仅前提、不查询真实其他会话；估计/actual 不固定；计划不证明结果；全部 observed。

## 诊断/清理/一致性

- 每例独立种子/A/B 会话/连接/具体 SQL/单一变量/结果列或错误/诊断时点/清理；先读响应同连接紧接 `SHOW WARNINGS`/诊断动作，再查表/变量；每个诊断动作独立重置；错误无结果集；字符集/HEX/长度/排序四项；`max_error_count`/`sql_notes`/`max_prepared_stmt_count` 原值记录恢复；不全局/不持久化/不跨用户/不协议/不做受限操作。
- 10 主题、README、index.gaps、branches scope/gap/next_check 同步；2 behavior/49 observed/8 pending/4 candidate/2 restricted 原级；citation/criteria_steps 未改；仅 bound 标绑定；历史参考仅 run#seq/conn、不作 next_check；不复制手册。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py M2
```

```json
{"batch": "M2", "topics": 10, "branches": 65, "links": 83, "status": "structure_only", "files": 14, "evidence": {"observed": 49, "candidate": 4, "behavior": 2, "with_rows": 2, "pending": 8, "restricted": 2}}
```

`check.py` exit **0**；10 ID、65 分支、citation/criteria、nodes/sections、83 本地链接全部通过；证据分类与 queue/precheck 一致（2 behavior / 2 with_rows / 49 observed / 8 pending / 4 candidate / 2 restricted）。

## 遗留

- 本批未运行数据库/未改全局/未持久化/未跨用户/未协议/未受限操作；新对照为未验设计；8 pending、49 observed、4 candidate、2 restricted 原级。
- 字符集/客户端编码、诊断区清空/上限/CALL、元数据重准备、DEFINER/权限、EXPLAIN FORMAT/ANALYZE/FOR CONNECTION、版本边界等按原句/前提；估计/基数/耗时/格式不固定；不复制手册；未提交推送；只新增 `breadth-work/m2/` 与 `handoff/m2.md`。
