# MySQL 8.0.22 核心因子 D03cR1：DUAL、括号查询表达式、SELECT INTO、集合运算、TABLE、VALUES（完整返修）

**任务标记**　`SQL8022-CORE-D03cR1-cd9bde3832d5`（D03c 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [D03c 验收准备](../../reviews/breadth-8022/core-loop/D03c/precheck.md) · [D03c 首轮复核/七组返修](../../reviews/breadth-8022/core-loop/D03c/assessment.md) · [本批交接](../handoff/d03cr1.md)

本目录是 **D03c 完整返修（D03cR1）**：6 主题、41 原分支；按 `D03c/step-map.jsonl` 真实 SQL/run/seq/初态/判据重写；仅 `bound=true` 标绑定，非 bound 仅观察；26 observed 逐条给独立结果/可判定不变量。**仅静态审查和文档；未运行 SQL/数据库、未执行文件导出或锁测试、未改原件/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/d03c/` 未改（`delivery.sha256` 10/10 OK）。

## 交付（仅 `breadth-work/d03cr1/`）

- `README.md`
- 6 主题：`topics/15.2-DUAL.md`、`PARENTHESIZED-QUERY-EXPRESSIONS`、`SELECT-INTO`、`SET-OPERATIONS`、`TABLE`、`VALUES`
- `index.jsonl`（6 行）、`branches.jsonl`（41 行）
- 交接：`breadth-work/handoff/d03cr1.md`

## 计数（与 D03c 一致）

41 分支：15 behavior（11 行集、4 错误无行集）、**26 observed**；无仅成功码/candidate/restricted；citation/criteria_steps 照录 W00（408 关联/78 绑定）；TABLE B4 为有绑定步骤的 observed。

## 七组修正逐项结果

1. **SELECT-INTO**
   - 初态保留原三行并补 `(4,10)` 使 `COUNT(*)=4`（历史 r2-select-into 初态另列，第三行 v=10）。#6 只绑成功（warnings 1329 仅观察）、#7 绑 `@n=-99`、#8 只绑 1172（**不断言错误后 @m 未变**）、#9 绑 1222；每次响应后先 SHOW WARNINGS 再读变量。
   - B3 `select-into-nested#7` 实为 `SELECT (SELECT v INTO @q FROM t WHERE id=1) FROM t LIMIT 1` 的 **3954**，与 TABLE 无关；独立给 `TABLE t ORDER BY id LIMIT 1 INTO @a,@b,@c` 三列三变量唯一排序成功读回 1,10,a（按实际表列）。
   - B5 文件边界只列 FILE、`secure_file_priv`、已存在文件、格式/行数限制、历史 run/seq 与 errno；**删除正文/表/JSON 中绝对路径与实际导出操作**（`INTO OUTFILE`/`LOAD_FILE` 等不再作为动作或路径），历史导出仅步骤号/errno。

2. **PARENTHESIZED-QUERY-EXPRESSIONS**
   - 种子 `t1=1,2,3`、`t2=2,4`：局部前 2 行/前 1 行做 UNION 仅 **1,2**；UNION ALL 得 **1,2,2**；不截断 UNION 得 **1,2,3,4**、ALL 得 **1,2,2,3,4**（两个 2）；历史 `pqe-basics#17` 的另一初态（1,2,4）不平移。
   - 无最终排序的 LIMIT/OFFSET 不固定，补唯一排序/固定预期；B4 #20 的 1235 为绑定、#21 的 1235 仅观察；B5 重复 INTO 3953 与 INTERSECT/EXCEPT 1064 分开；B6 补完整外层 SELECT。

3. **TABLE**
   - 删除“IN (TABLE ...) 与标量 TABLE 非法”通用模板；独立单列单行 `tone` 得 42（`table-union#41`）、单列多行、双列三组：标量单行得值、多行 1242、列数不符 1241、合法单列 IN 保留行。
   - 定义 `tone`/`tmulti`/`tpair`（及原 `t1row`/`t3` 按原句）；B3 当前种子给四个不同二元组；B4 保留 observed，但 `table-statement#12` 同绑 `expect_errno=0` 及三行含重复 `expect_rows`，删除“无 bound”，只证行集/成功、不证明锁效果。

4. **TABLE B5**
   - 历史 `pqe-explain-routine-locking#56/#57` 为 **c2 开事务并持锁**、`#58` 是 **c1** `SELECT * FROM d6.lk WHERE id=1 FOR UPDATE NOWAIT` 的 **3572**、`#59` 为 **c2 回滚**；全为观察；不再写“同事务”。
   - 另写明确双连接文字设计（不执行）：各 `START TRANSACTION`；先无竞争基线；c2 `TABLE lk FOR UPDATE` 全表持锁后 c1 命中主键 NOWAIT 失败；另组普通等待限时；回滚竞争端再释放持锁端；新事务复读；未命中对照用独立表/新场景（不称全表已锁的另一行为未锁）；固定隔离/超时并恢复。

5. **SET-OPERATIONS**
   - 统一完整种子/分组重置：`t1(x)=1,1,2`、`t2(a)=1,3`；不再投影不存在的 y/b；完整 SQL 给去重/ALL/混合方向/重复 NULL/空集/首块列名/类型综合/全局别名/序号/限定列 1250/MAX 3028/分页 1222。
   - 混合类型三不同值/五行 ALL 按列宽与内容核；`#47` 多行 INTO 后的 `#48` 仅观察；B5 `#29` 标量子查询 1242 **不归集合运算符**，与 INTERSECT/EXCEPT/MINUS 三句 1064 分开。

6. **VALUES**
   - 删除问号占位；`values-order#3/#4` 均绑定历史 **2,1,3**、`#5` 绑定单行 **2**；`#6/#8` 为 **1,2,3**、`#7` 为 **(3,7),(2,8),(1,9)**；probe 按列表直接相等（含顺序），语义升降序预期（1,2,3/3,2,1）、历史结果、是否绑定分开，不从历史推普遍排序保证。
   - 普通 `LIMIT 2` 为独立新例（非 B8 #3–5）；写入补未命中行（`UPDATE ... WHERE id=999` 0 行）、显式事务、每写紧接 SHOW WARNINGS、回滚后保留/恢复核对；直接多行 VALUES 与 IN 差异只引用。

7. **DUAL 与全批一致性**
   - DUAL：WHERE 别名 `WHERE a=1` 1054、`*` 1096、`DUAL` 1064、组合 `FROM DUAL,t`/JOIN 1064 按原句；`d.DUAL` 1146 说明**已存在库 d 且无实体 DUAL 表**；补 `COUNT(*) FROM DUAL`=1/空输入=0、`HAVING COUNT(*)`、UNION、`INSERT INTO t SELECT 1 FROM DUAL` 完整种子/读回/ROLLBACK。
   - 六主题正文/索引/branches/next_check 同步；26 observed 逐条给独立结果/错误/不变量（含负例条件），不把原 SQL 列表包成“独立环境逐项执行”；保留原 citation/criteria_steps；仅 bound 标绑定；不复制手册。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/D03c/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py D03cR1
python3 -B reviews/phase2-8022/check_frozen.py
```

- `shasum`：D03c 原件 **10/10 OK**，exit 0。
- `check.py D03cR1`：**exit 0**，实际输出：
  ```json
  {"batch": "D03cR1", "topics": 6, "branches": 41, "links": 52, "status": "structure_only", "files": 10, "evidence": {"observed": 26, "behavior": 15, "with_rows": 11, "error_no_rows": 4}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 本批未运行数据库/未做文件导出/未做锁测试；新设计与独立预期需后续隔离验证；26 observed 保留；OUTFILE/DUMPFILE 只列限制/步骤号/errno；TABLE 双连接仅文字；8.0.31 后续能力不前移；VALUES 独立排序异常仅引用；不复制手册。
- 未提交推送；只新增 `breadth-work/d03cr1/` 与 `handoff/d03cr1.md`。
