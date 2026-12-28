# MySQL 8.0.22 会话、诊断、预处理与计划 M2R1：PREPARE、EXECUTE、DEALLOCATE PREPARE、SET、SET NAMES、SHOW WARNINGS、SHOW ERRORS、SHOW CREATE TABLE、SHOW INDEX、EXPLAIN（完整返修）

**任务标记**　`SQL8022-CORE-M2R1-588a75e8c71e`（M2 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [M2 预检](../../reviews/breadth-8022/core-loop/M2/precheck.md) · [M2 首轮复核/十主题返修](../../reviews/breadth-8022/core-loop/M2/assessment.md) · [本批交接](../handoff/m2r1.md)

本目录是 **M2 完整返修（M2R1）**：10 主题、65 原分支；按 `M2/step-map.jsonl` 真实 run/seq/conn 与绑定判据重写；仅 `bound=true` 标绑定；每条普通 `next_check` 与正文同步给独立初态、具体 SQL/行/错误/诊断时序/清理。**仅静态审查和文档；未运行 SQL/数据库、未改全局设置/持久化、未跨用户/未协议/未受限操作、未改原件/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/m2/` 未改（`delivery.sha256` 14/14 OK）。

## 交付（仅 `breadth-work/m2r1/`）

- `README.md`
- 10 主题：`topics/15.5-PREPARE.md`、`EXECUTE`、`DEALLOCATE-PREPARE`、`15.7-SET`、`SET-NAMES`、`SHOW-WARNINGS`、`SHOW-ERRORS`、`SHOW-CREATE-TABLE`、`SHOW-INDEX`、`15.8-EXPLAIN`
- `index.jsonl`（10 行）、`branches.jsonl`（65 行）
- 交接：`breadth-work/handoff/m2r1.md`

## 计数与等级（与 M2 一致）

2 behavior（EXECUTE B1/B6，仅绑行集）、49 observed、8 pending、4 candidate、2 restricted；citation/criteria_steps 照录 W00；`step-map` 65 行/625 关联；仅 `bound=true` 标绑定；pending 原级保留；candidate 仅范围；restricted `PREPARE B6`（作用域与存储程序）/`DEALLOCATE B3`（会话终止自动释放）只引用/限制，不摘抄操作、不列新设计。每篇删除相同模板，给本主题参数/前提/版本/清理。

## 十主题修正逐项结果

1. **PREPARE**：B2 名称大小写/同名改 `SELECT 99`/失败 `SELECT FROM` 1064/旧名 1243 分开；B 另一连接同名独立成功。B3 表名/运算符占位 1064、引号内 `?` 返回字面 `'?'`；B4 `ORDER BY ?` 可准备但非动态列名/不保证稳定序、LIMIT ? 可执行；B5 删除“DDL 不可准备”笼统断言，触发器 1295、SHOW WARNINGS 1295、COMMIT 可准备、普通建表待核对照分列；B7 上限≠当前数量、不实际用尽；B8 数值上下文 `'5'`→6、`'abc'`→1+1292、字符串 5→`'5x'`、NULL 独立、SQL 与二进制协议分开。
2. **EXECUTE**：绑定 #57 名称为 **s17**（不改名 slim）；CALL `21→OUT 42` 仅观察；B4 三行 `a=?` 最多一行、`@out=-99`、`@v=3/99`、`a<=?` 且 2 触发多行 1172 且不假定变量值；B7 ps-scope #36–39 投影 a 未变 vs prepared-supp #106–111 星号 `(2,20)→(2,20,7)`、DROP 后 1146；新组同会话 `Com_stmt_reprepare` 前后差+无 DDL 对照；B8 prepared-supp #8–11 字面量/问号非 USING 用户变量 1064 与过程未建 1305 分开。
3. **DEALLOCATE**：ps-basic #34–39 两种拼法、释放后使用/重复释放各 1243；上限与当前数量分开（上限不能判定释放）；过程**显式释放**才出现调用后 1243，不归因离开过程；B3 restricted 仅限制。
4. **SET**：B2 LOCAL/SESSION 初值、A 实际读回、B 不变；B5 用不同哨兵（如先 `@a=9,@b=9`）与成功对照检测残留，set_show #73–74 的 1229 后 `@atomic` 为 NULL 只限原组；B6 给局部变量与同名用户变量未验值例（candidate）；B3/B4 只前提/记录限制，不实际改全局/不持久化/不用新连接观察全局/不恢复全局；B7 仅候选。
5. **SET NAMES**：固定库默认 latin1 与会话四元组；按 set_show #7–14/#20–27，#23 为 utf8mb4、latin1、utf8mb4、latin1_swedish_ci；错误 1253/1115/1273 前后四项值；`é` 客户端实际字节 C3A9、HEX C3A9、字节 2、字符 1；列排序 vs 会话排序分开；恢复四项或关闭专用连接；B5 仅候选。
6. **SHOW WARNINGS**：撤销“统一前插 SHOW WARNINGS”；每组重触发，仅连续诊断串联；非严格 `wt(a TINYINT NOT NULL,b CHAR(2))` 两行四警告 1264/1265 各两条；上限 1 列表 1/总数 4、上限 0 仍计 1；CALL 后四条；sql_notes 看 Note 对照；show-warnings #6 工具附加 vs #7 空集，普通查询/读表干扰/跨连接分开；B2/B3 pending。
7. **SHOW ERRORS**：已存在表 1050 一项错误对照 LIMIT 1 与 LIMIT 1,1；仅警告 1365 时错误 0/警告 1（固定 sql_mode）；负 LIMIT/WHERE/LIKE/单数均 1064；#26 最后一项错误后 (1,1)；不假定多行插入产生多项错误；B5 历史 1295 作准备失败参照、维持候选。
8. **SHOW CREATE TABLE**：完整建表/视图定义（无 PK 简写）；自增步长/偏移 1，插两行下一值 3、清空重插一行下一值 2，与 show-create-table #31 历史 4 分开；DEFINER 过程仅隔离权限前提/不跨用户；建表前固定 sql_mode，定义 COMPRESSED 与状态 Fixed 分列，不以读定义时改模式替代。
9. **SHOW INDEX**：`ALTER TABLE d.t ALTER INDEX k1 INVISIBLE`/VISIBLE；普通主键+k1(a,b)+uk(b(4))+函数索引，普通 SHOW INDEX 五行、k1 两行 Seq 1/2、唯一过滤两行、uk 前缀 4、表达式 Column_name NULL、切换后两行 Visible 变化；show-index #27–30 1064/1146/1049、#39 视图空、#41 临时表两行、#42 系统表示例空；基数不固定；权限仅前提。
10. **EXPLAIN**：完整主键/查询；首组 a=10 实查 (1,10)，结构 `EXPLAIN t`/普通计划/实查分列；传统列/JSON query_block/TREE/非法 FORMAT 1791；ANALYZE TREE 成功、ANALYZE FORMAT=JSON 1235、EXPLAIN TABLE 与 EXPLAIN t 分开；#58–61 四条可读完整计划；`@@explain_format` 1193/SHOW 空；无效连接 1094 仅边界，删同会话硬性条件/新连接查询动作；估计/actual 不固定。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/M2/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py M2R1
python3 -B reviews/phase2-8022/check_frozen.py
```

- `shasum`：M2 原件 **14/14 OK**，exit 0。
- `check.py M2R1`：**exit 0**，实际输出：
  ```json
  {"batch": "M2R1", "topics": 10, "branches": 65, "links": 104, "status": "structure_only", "files": 14, "evidence": {"observed": 49, "pending": 8, "restricted": 2, "candidate": 4, "behavior": 2, "with_rows": 2}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 本批未运行数据库/未改全局/未持久化/未跨用户/未协议/未受限操作；新对照为未验设计；8 pending/49 observed/4 candidate/2 restricted 原级。
- 字符集/客户端编码、诊断清空/上限/CALL、元数据重准备、DEFINER/权限、EXPLAIN FORMAT/ANALYZE/FOR CONNECTION、版本边界等按原句/前提；估计/基数/耗时/格式不固定；不复制手册；未提交推送；只新增 `breadth-work/m2r1/` 与 `handoff/m2r1.md`。
