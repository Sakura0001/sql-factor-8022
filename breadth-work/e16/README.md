# MySQL 8.0.22 SHOW TABLES、SHOW COLUMNS（E16）

**任务标记**　`SQL8022-CORE-E16-6bfa7e030625`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E16 预检](../../reviews/breadth-8022/core-loop/E16/precheck.md) · [本批交接](../handoff/e16.md)

本批按 dispatch 只做 **2 主题 12 分支**：`SHOW TABLES`（7）、`SHOW COLUMNS`（5）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作；敏感背景仅脱敏历史。**

## 交付（仅 `breadth-work/e16/`）

- `README.md`（常用写法、分支速查、SHOW ↔ I_S 按键对账、差集/属性差与边界）
- 2 主题：`topics/15.7-SHOW-TABLES.md`、`topics/15.7-SHOW-COLUMNS.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**12 行**）
- 交接：`breadth-work/handoff/e16.md`

## 计数、绑定与脱敏

- 12 分支：**8 observed、2 pending（TABLES B3/B4）、2 behavior（TABLES B6/B7）**；**仅两处错误码绑定**：TABLES B6 `R6/show-tables #41` c2 → **errno=1046**；TABLES B7 `R6/show-tables #38` c1 → **errno=1064**；两者只核错误码；#42/#39 与正常行集均不写成绑定；`criteria_steps` 原样保留；其余全观察/待验。
- 9 run/176 关联/174 去重步；历史逐条保留 run/conn/seq/errno/关键列与行/诊断；大结果给 columns/行数/样例/定位；敏感背景（G2/g2-batch7、show-columns-priv、show-columns-supp #28–33、G2/g2-batch2 #29–38）仅脱敏历史；**COLUMNS B5 仅历史与缺口，无 SQL 设计**；原级/citation 保留。

## 常用写法与分支速查

| 写法 | 主题/分支 | 要点 |
|---|---|---|
| `SHOW TABLES` / `SHOW FULL TABLES` | TABLES B1（observed） | 非 FULL 仅表名（动态列头 `Tables_in_<实际库名>`）；FULL 加 `Table_type`（BASE TABLE/VIEW）；临时表不显示 |
| `SHOW TABLES LIKE '…'` | TABLES B2（observed） | 百分号/下划线/转义、大小写、空串/NULL；t%/T% 均 5、t_ 3、t_1 2、t\_1 1、zz% 0、% 6、'' 0、NULL 1064 |
| `SHOW TABLES WHERE …` | TABLES B3（pending） | 动态列头 `Tables_in_<库>`；FULL 时 `Table_type`；名称/类型/表达式/COLLATE；未知列 1054、未知函数 1305；LIMIT 不在 B3 |
| `SHOW [FULL] TABLES FROM/IN db` | TABLES B4（pending） | 库名引用/反引号/大小写、系统视图 `SYSTEM VIEW`、缺库 1049、`FROM d.t1` 1064 |
| `SHOW EXTENDED [FULL] TABLES` | TABLES B5（observed） | 普通 `#` 命名表可见；不证明真实内部对象可见；EXTENDED 与普通行集相同 |
| 无默认库 / 显式 FROM | TABLES B6（behavior） | 无默认库 `SHOW TABLES`/FULL → 1046（#41 仅绑定错误码）；`FROM d` 正常；缺库 1049；权限背景仅脱敏 |
| 不支持子句 | TABLES B7（behavior） | `LIKE…WHERE`、`ORDER BY`（#38 仅绑定 1064）、`LIMIT`、`SHOW TABLE` 1064；LIMIT 3 历史不能否定 WHERE |
| `SHOW COLUMNS/FIELDS FROM t` | COLUMNS B1（observed） | 6 列（Field,Type,Null,Key,Default,Extra）；FROM/IN/限定名、同名异库、大小写、缺表 1146/缺库 1049 |
| `SHOW [EXTENDED] [FULL] COLUMNS` | COLUMNS B2（observed） | FULL 9 列（+Collation,Privileges,Comment）；EXTENDED 加内部列；FULL EXTENDED 1064；有主键 2/无主键 3 内部列；MyISAM 无 |
| `SHOW COLUMNS … LIKE/WHERE` | COLUMNS B3（observed） | `Key`/`Default`/`Null` 需反引号；LIKE 大小写/通配；LIKE+WHERE/ORDER/LIMIT 1064；未知列 1054 |
| 视图/临时表/系统表 | COLUMNS B4（observed） | 视图 Extras/默认不同；临时表不入 I_S；系统表 21 行；缺表 1146/缺库 1049；MyISAM 扩展列 |
| 过程内 SHOW / 身份背景 | COLUMNS B5（observed，仅脱敏历史/缺口） | 不展示账号/授权/定义者/过程体/会话；不写操作；不推权限结论 |

## SHOW ↔ INFORMATION_SCHEMA 按键对账（不笼统判等）

### SHOW TABLES ↔ I_S.TABLES

- **可对账列**：非 FULL 的动态列头 `Tables_in_<实际库名>` ↔ `I_S.TABLES.TABLE_NAME`；FULL 第二列 `Table_type` ↔ `TABLE_TYPE`；库限定 `FROM/IN db` ↔ `TABLE_SCHEMA`。**键 = (TABLE_SCHEMA, TABLE_NAME)**；`SHOW TABLES FROM D` 的列头是 `Tables_in_d`（实际库名），不是语句里的 `D`；`SHOW FULL TABLES` 才有类型列。
- **对账方法**：按 (库, 表名) 建左右集合；输出左差集、右差集与同键 `TABLE_TYPE` 属性差；名称/键重复另记；不能只比行数。`#` 普通命名表是数据字典普通表，不等同内部对象；`INFORMATION_SCHEMA` 的 `TABLES` 在 FULL 下为 `SYSTEM VIEW`。
- **边界**：**临时表不进入 I_S.TABLES、也不总在 SHOW TABLES 显示**；历史 #34/#35 的 `tmp%` 0 行只说明未显示，临时表存在需另核（如 SHOW CREATE TABLE）；权限会过滤可见行（B6 权限背景仅脱敏，不据此判等）；行顺序/统计（TABLE_ROWS 等）不在本对账范围；`SHOW EXTENDED TABLES` 不证明内部对象；lower_case_table_names/SQL 模式为前提。

### SHOW COLUMNS ↔ I_S.COLUMNS

- **可对账列**（6 列）：`Field`↔`COLUMN_NAME`，`Type`↔`COLUMN_TYPE`，`Null`↔`IS_NULLABLE`，`Key`↔`COLUMN_KEY`，`Default`↔`COLUMN_DEFAULT`，`Extra`↔`EXTRA`；FULL 追加 3 列：`Collation`↔`COLLATION_NAME`，`Privileges`↔`PRIVILEGES`，`Comment`↔`COLUMN_COMMENT`。
- **键**：按 (TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME) 匹配，并按 ORDINAL_POSITION/显示顺序核对；同时核对列头名称/数量（6 vs 9）与顺序；输出左右差集与同键属性差（Type/Null/Key/Default/Extra/Collation/Privileges/Comment），不能只比行数。**不能把名称与 ID/顺序对调后集合各自相同当等价**（COLUMNS 以名为主键；TABLES 以 schema+表名为主键）。
- **边界**：`EXTENDED` 追加的是引擎内部列（InnoDB 有主键 2 个、无主键 3 个：`DB_ROW_ID`/`DB_TRX_ID`/`DB_ROLL_PTR`；MyISAM 无），**不等同用户不可见列**，也不进入 I_S.COLUMNS；**临时表不入 I_S.COLUMNS**；视图的 Default/Extra 与基表不同；系统表列结构与对象类型相关；权限/可见列与列级过滤（B5 仅脱敏历史）影响可见行，不能据此判等；`FULL EXTENDED` 顺序为语法错误 1064；8.0.22 后 `INVISIBLE` 不纳入。
- **快照与计数**：历史 `I_S` 计数/行集（如 nopk 2 行 vs EXTENDED 5 行、MyISAM EXTENDED 2 行）只作观察；对账须按上述键取全量左右投影；不跨 run 混用同名表（R4/show-columns 的 t 为 8 列，R4/show-columns-supp 的 t 为 3 列）。

## 关联阅读与版本

- 已核阅读版：[E15R1 字符集/两个 SHOW](../../docs/sql-8022/core/e15r1/README.md)（同族 SHOW 与元数据映射）、[E01R1 例程/视图 DDL](../../docs/sql-8022/core/e01r1/README.md)（对象/视图）、[M1R1](../../docs/sql-8022/core/m1r1/README.md)（事务/DDL 边界）、[M2R1](../../docs/sql-8022/core/m2r1/README.md)（元数据/诊断）。
- 版本：8.0.22；`INVISIBLE`、后续版本显示/行为不纳入；lower_case_table_names=2（R4/show-columns-supp #34）与 SQL 模式为历史前提，设计先查并记录。
- 敏感/权限：G2/g2-batch7、show-columns-priv、show-columns-supp #28–33、G2/g2-batch2 #29–38 仅脱敏历史与缺口；不写账号/授权/定义者/操作；不把过程内调用行数推为权限结论。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E16
```

```json
{"batch": "E16", "topics": 2, "branches": 12, "links": 31, "status": "structure_only", "files": 6, "evidence": {"observed": 8, "pending": 2, "behavior": 2, "error_no_rows": 2}}
```

`check.py` exit **0**；2 ID、12 分支、citation/criteria（仅 TABLES B6 #41、B7 #38）、nodes/sections、31 本地链接全部通过；证据分类与预检一致（8 observed / 2 pending / 2 behavior；error_no_rows 2）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；8 observed/2 pending/2 behavior 原级；仅两处错误码绑定；无正常行集绑定；新增对照未执行；敏感背景仅脱敏历史；COLUMNS B5 无设计。
- 不把 #42/#39 或正常行集写成绑定；不把 LIMIT 3 历史当否定 WHERE；不把 `#` 命名表当内部对象；不把引擎内部列当用户不可见列；不把临时表入 I_S；不跨 run 混用同名表；不写账号/授权；不复制手册；未提交推送；只新增 `breadth-work/e16/` 与 `handoff/e16.md`。
