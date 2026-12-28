# MySQL 8.0.22 SHOW TABLES、SHOW COLUMNS（E16R1 完整返修）

**任务标记**　`SQL8022-CORE-E16R1-8fcd58305a9b`（E16 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E16 预检](../../reviews/breadth-8022/core-loop/E16/precheck.md) · [E16 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E16/assessment.md) · [本批交接](../handoff/e16r1.md)

本目录是 **E16 完整返修（E16R1）**：2 主题、12 原分支；历史逐条保留并仅作历史；11 个普通分支正文与 `next_check` 同步给独立未执行 SQL（COLUMNS B5 除外）；保留 **8 observed/2 pending/2 behavior**、**仅两处错误码绑定**；敏感背景仅脱敏历史。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作。** 原件 `breadth-work/e16/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e16r1/`）

- `README.md`
- 2 主题：`topics/15.7-SHOW-TABLES.md`、`topics/15.7-SHOW-COLUMNS.md`
- `index.jsonl`（2 行）、`branches.jsonl`（12 行）
- 交接：`breadth-work/handoff/e16r1.md`

## 计数、绑定与保留

- 12 分支：8 observed、2 pending（TABLES B3/B4）、2 behavior（TABLES B6/B7）；**仅两处错误码绑定**：TABLES B6 `R6/show-tables #41` c2 → errno=1046；TABLES B7 `R6/show-tables #38` c1 → errno=1064；两者只核错误码；#42/#39 与正常行集均不写成绑定；`criteria_steps` 原样保留；其余全观察/待验。
- 9 run/176 关联/174 去重步；15 条空集引用；历史 14 条带运行层错误码预期仅原运行记录，不变成分支绑定；历史逐条保留 run/conn/seq/errno/关键列与行/诊断；敏感背景仅脱敏历史；原级/citation 保留。

## 常用写法与分支速查

| 写法 | 主题/分支 | 要点 |
|---|---|---|
| `SHOW TABLES` / `SHOW FULL TABLES` | TABLES B1（observed） | 显式 `USE e16db` + `SELECT DATABASE()`；非 FULL 仅表名（动态列头 `Tables_in_e16db`）；FULL 加 `Table_type`；临时表不显示；FROM/IN `e16db`；空库 e16db2 0 行 |
| `SHOW TABLES LIKE '…'` | TABLES B2（observed） | 大小写命中数受 lower_case_table_names/SQL 模式前提（历史 lower_case_table_names=2：t%/T% 5、t_ 3、t_1 2、t\_1 1、zz% 0、% 6、'' 0、NULL 1064）；配置不同则重算或标不适用 |
| `SHOW TABLES WHERE …` | TABLES B3（pending） | t1+v1 两对象时 `WHERE 1=1` 得 **2 行**（t1,v1）；返回名称与 FULL 类型；COLLATE 用明确字符集引入符 `_utf8mb4` 并记录；FULL `Table_type`；非 FULL `Table_type` 1054；未知列 1054、未知函数 1305；LIMIT 属 B7 |
| `SHOW [FULL] TABLES FROM/IN db` | TABLES B4（pending） | FROM/IN、`e16db`/反引号/大小写；系统视图 `SYSTEM VIEW`；缺库 1049；`FROM e16db.t1` 1064；连字符库 `e16db-2` 为预置条件，未预置不适用、不新建 |
| `SHOW EXTENDED [FULL] TABLES` | TABLES B5（observed） | 仅验普通 `#` 命名表（`#e16_1`）在 SHOW/EXTENDED/WHERE 可见；不证明真实内部对象 |
| 无默认库 / 显式 FROM | TABLES B6（behavior） | c0 建表/清理；c1 无默认库、前后 `DATABASE()` 为 SQL NULL、不 USE；`SHOW TABLES`/FULL 1046（#41 仅绑定错误码）；显式 FROM e16db 正常；缺库 1049；权限背景仅脱敏 |
| 不支持子句 | TABLES B7（behavior） | 显式 USE；`LIKE…WHERE` 1064、`ORDER BY` 1064（#38 仅绑定错误码）、`LIMIT` 1064、`SHOW TABLE` 1064；LIMIT 与 WHERE 分开；WHERE 可用见 B3 |
| `SHOW COLUMNS/FIELDS FROM t` | COLUMNS B1（observed） | 显式 USE + `SELECT DATABASE()`；6 列；FROM/IN/限定名、同名异库、大小写、缺表 1146/缺库 1049 |
| `SHOW [EXTENDED] [FULL] COLUMNS` | COLUMNS B2（observed） | FULL 9 列顺序 **Field,Type,Collation,Null,Key,Default,Extra,Privileges,Comment**；EXTENDED 加内部列；FULL EXTENDED 1064；PK 2/无 PK 3 内部列；MyISAM 无；ENGINE 实查；FULL 过滤按本组表逐列命中；Privileges 仅列名/权限前提 |
| `SHOW COLUMNS … LIKE/WHERE` | COLUMNS B3（observed） | 4 列 t(id,a,b,c) 各谓词命中列见下；`Key`/`Default`/`Null` 反引号；LIKE+WHERE/ORDER/LIMIT 1064；未知列 1054 |
| 视图/临时表/系统表 | COLUMNS B4（observed） | 视图按实际列；临时表创建连接另证存在、清理后独立检查 1146、不入 I_S；缺表 1146 与缺库 1049 分开；MyISAM 显式 ENGINE；历史 #40 字段为 q/int/Null=YES/Key=''/Default=SQL NULL/Extra 文本 NULL，新表不套用 |
| 过程内 SHOW / 身份背景 | COLUMNS B5（observed，仅脱敏历史/缺口） | 不展示账号/授权/定义者/过程体/会话；不写操作；不推权限结论；无 SQL 设计 |

## SHOW ↔ INFORMATION_SCHEMA 按键对账（不笼统判等）

### SHOW TABLES ↔ I_S.TABLES

- 可对账：动态列头 `Tables_in_<实际库名>` ↔ `TABLE_NAME`；FULL 的 `Table_type` ↔ `TABLE_TYPE`；`FROM/IN db` ↔ `TABLE_SCHEMA`；键=(TABLE_SCHEMA,TABLE_NAME)。
- 方法：按 (库,表) 建左右集合，输出左差集、右差集与同键 `TABLE_TYPE` 属性差；名称/键重复另记；不能只比行数；`FROM D` 列头用实际库名（`Tables_in_e16db` 等），不是语句里的 `D`。
- 边界：临时表不入 I_S、也不总显示；`#` 普通命名表不等于内部对象；FULL 下 `INFORMATION_SCHEMA` 为 `SYSTEM VIEW`；权限会过滤可见行（B6 权限背景仅脱敏）；顺序/统计值不在对账内；lower_case_table_names/SQL 模式为前提。

### SHOW COLUMNS ↔ I_S.COLUMNS

- 6 列：`Field`↔`COLUMN_NAME`，`Type`↔`COLUMN_TYPE`，`Null`↔`IS_NULLABLE`，`Key`↔`COLUMN_KEY`，`Default`↔`COLUMN_DEFAULT`，`Extra`↔`EXTRA`；FULL 3 列：`Collation`↔`COLLATION_NAME`，`Privileges`↔`PRIVILEGES`，`Comment`↔`COLUMN_COMMENT`；FULL 顺序为 **Field,Type,Collation,Null,Key,Default,Extra,Privileges,Comment**（不是把 Collation 排最后）。
- 键=(TABLE_SCHEMA,TABLE_NAME,COLUMN_NAME)；分别做**无序按键比对**与**列顺序比对**（ORDINAL_POSITION）；列左右差集 + 同键属性差；不能只比行数，也不能名称/顺序对调后集合各自相同即判等。
- 边界：EXTENDED 是引擎内部列（InnoDB PK 2 个 / 无 PK 3 个 `DB_ROW_ID`/`DB_TRX_ID`/`DB_ROLL_PTR`；MyISAM 无），不入 I_S，不等同用户不可见列；临时表不入 I_S；视图默认/Extra 与基表不同；系统表列按对象类型；权限/列级可见性影响行（B5 仅脱敏）；FULL EXTENDED 1064；8.0.22 后 `INVISIBLE` 不纳入。
- 对账查询模板（按本组表）：`SELECT COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE,COLUMN_KEY,COLUMN_DEFAULT,EXTRA,COLLATION_NAME,PRIVILEGES,COLUMN_COMMENT FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='e16db' AND TABLE_NAME='…' ORDER BY ORDINAL_POSITION;`（与 `SHOW FULL COLUMNS` 按名/顺序比对；不跨 run 混用同名表：R4/show-columns 的 t 为 8 列，R4/show-columns-supp 的 t 为 3 列）。

### COLUMNS B3 四列设计各谓词命中列（t(id,a,b,c)）

| 谓词 | 命中列/行数 |
|---|---|
| LIKE 'a%' / 'A%' | a（1；大小写前提） |
| LIKE '_' | a,b,c（3；单字符通配） |
| Field='a' | a（1） |
| `Key`='PRI' | id（1） |
| Type LIKE '%int%' | id,a,c（3） |
| Extra='auto_increment' | id（1） |
| `Default` IS NULL | id,c（2） |
| `Null`='YES' | b（1） |
| `Key`='' | a,c（2） |
| Field='a' OR Field='b' | a,b（2） |
| Extra='' | a,b,c（3） |
| WHERE 1=0 | 0 行 |

## 关联阅读与版本

- 已核阅读版：[E15R1 字符集/两个 SHOW](../../docs/sql-8022/core/e15r1/README.md)、[E01R1 例程/视图 DDL](../../docs/sql-8022/core/e01r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；lower_case_table_names=2（R4/show-columns-supp #34）与 SQL 模式为历史前提；设计先查并记录；`INVISIBLE`/后续显示不纳入。
- 敏感：G2/g2-batch7、show-columns-priv、show-columns-supp #28–33、G2/g2-batch2 #29–38 仅脱敏历史与缺口；不写账号/授权/定义者/操作；不把调用行数推为权限结论。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E16/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E16/audit_refs.py e16r1
python3 -B reviews/breadth-8022/core-loop/E16/design_review.py e16r1
python3 -B reviews/breadth-8022/core-loop/check.py E16R1
```

- `shasum`：E16 原件 **6/6 OK**，exit 0。
- `audit_refs.py e16r1`：**exit 0，无 inspect 项**；`PASS E16 12 branches, 9 runs, 174 steps, 176 refs, 15 empty refs. Raw errno expectations 14 refs; branch bindings only TABLES B6 #41 c2 1046 与 B7 #38 c1 1064`；`Screening only, review SQL and metadata independently 0 flags`。
- `design_review.py e16r1`：**exit 0**；`R4/show-columns #40: Null=YES, Default=SQL NULL, Extra=text NULL.`；`11 designs, 0 screening flags; no automatic semantic acceptance.`
- `check.py E16R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E16R1", "topics": 2, "branches": 12, "links": 32, "status": "structure_only", "files": 6, "evidence": {"observed": 8, "pending": 2, "behavior": 2, "error_no_rows": 2}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；8 observed/2 pending/2 behavior 原级；仅两处错误码绑定；无正常行集绑定；新增对照未执行；敏感背景仅脱敏历史；COLUMNS B5 无 SQL 设计。
- 不把 #42/#39 或正常行集写成绑定；不把 LIMIT 3 历史当否定 WHERE；不把 `#` 命名表当内部对象；不把引擎内部列当用户不可见列；不把临时表入 I_S；不跨 run 混用同名表；不写账号/授权；不复制手册；未提交推送；只新增 `breadth-work/e16r1/` 与 `handoff/e16r1.md`。
