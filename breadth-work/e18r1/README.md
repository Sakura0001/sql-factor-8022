# MySQL 8.0.22 SHOW CREATE DATABASE、SHOW CREATE VIEW（E18R1 完整返修）

**任务标记**　`SQL8022-CORE-E18R1-637c35c70c89`（E18 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E18 预检](../../reviews/breadth-8022/core-loop/E18/precheck.md) · [E18 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E18/assessment.md) · [本批交接](../handoff/e18r1.md)

本目录是 **E18 完整返修（E18R1）**：2 主题、8 原分支；历史逐条保留并仅作历史；7 组正文与 `next_check` 同步给独立未执行 SQL（VIEW B3 无 SQL）；保留 **8 observed、无绑定**；定义文本仅摘要不回放，身份/定义者/账户/授权/例程体/路径/系统对象/全库名单脱敏；VIEW B3 仅脱敏历史与缺口。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作。** 原件 `breadth-work/e18/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e18r1/`）

- `README.md`（分支速查、可比范围、错误/警告、脱敏边界）
- 2 主题：`topics/15.7-SHOW-CREATE-DATABASE.md`、`topics/15.7-SHOW-CREATE-VIEW.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**8 行**）
- 交接：`breadth-work/handoff/e18r1.md`

## 计数与来源

- 2 主题、8 分支**全 observed、无绑定、`criteria_steps=[]`**；5 run/89 关联/88 去重步（R4/show-create-trigger-view #53 属 VIEW B1 与 B4，保留两处）；按引用 69 次成功、10 次 1064、4 次 1049、2 次 1142、1146/1347/1356/1054 各一次；历史逐条保留 run/conn/seq/errno/关键返回与形状/诊断级别与代码；空集按 `rows=[]`；空诊断统一“无诊断”；原级/citation 保留。
- **VIEW B3 仅脱敏历史与缺口**（无 SQL 设计）；#67 两条 Error:1142、#68 一条 Error:1142；系统对象（R4 #37/#38）、全库名单（R4 #39）仅脱敏形状；身份/定义者/账户/授权/例程体/路径不展示。
- 库 DDL 阅读入口：[CREATE DATABASE](../../docs/sql-8022/ddl/15.1-CREATE-DATABASE.md)；视图 DDL 阅读入口：[CREATE VIEW](../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md)；已审 DDL 核心：[D01bR1](../../docs/sql-8022/core/d01br1/README.md)。

## 分支速查

| 分支 | 内容 | 要点 |
|---|---|---|
| DATABASE B1 | DATABASE/SCHEMA、IF NOT EXISTS、反引号/大小写、缺库与负例后读回、语法边界 | 2 列（Database,Create Database）；COLLATE 只在非默认时显示（省略按默认规则，**不无条件要求 COLLATE 文本**）；#10/#11 IF NOT EXISTS 写入定义；#12/#13 缺库 1049；#14 `my-db` 反引号；#26 D 返回 D（lower_case_table_names=2）；#27–31 语法 1064；负例后重查 SCHEMATA 目标 0、已知库正例；#37/#38/#39 脱敏形状 |
| DATABASE B2 | 字符集/排序规则/加密定义、SCHEMATA/SCHEMATA_EXTENSIONS 可比范围 | 按库名键：Database↔SCHEMA_NAME；定义字符集↔DEFAULT_CHARACTER_SET_NAME；定义 COLLATE（可能省略，省略按默认解析）↔DEFAULT_COLLATION_NAME；ENCRYPTION Y/N↔DEFAULT_ENCRYPTION YES/NO；**CATALOG_NAME、SQL_PATH 无 SHOW 对应，不逐列判等**；#32 SQL_PATH 为 SQL NULL，与 #33 OPTIONS 空串不同；G2 READ ONLY=1 普通注释与 OPTIONS=READ ONLY=1 另比，仅实际只读预置库满足时核；R4 与 G2 的 d 非同一状态；加密/只读变更仅历史与前提 |
| DATABASE B3 | sql_quote_show_create 0/1、带连字符引用、非 ANSI_QUOTES 前提 | 先读 `@@sql_mode`/ANSI_QUOTES/`@@sql_quote_show_create`，预置名可见性 2 行；**不假定原值必为 1**，保存 @saved_quote 并按保存值恢复；SET 0 读回、普通名无引号、`my-db` 仍反引号；SET 1 读回；恢复后读回；ANSI_QUOTES 存在则反引号对照标不适用 |
| DATABASE B4 | 已删除名 vs 全库名单、负例后读回 | #35 DROP d4→#36 1049；#39 8 行名单脱敏形状；新设计只查确认缺失名；负例后 SCHEMATA 目标计数 0、已知库计数 1、SHOW e18db 成功；不删库 |
| VIEW B1 | 4 列、默认/显式/大小写、基表 1347/缺视图 1146/缺库 1049/语法 1064、SHOW CREATE TABLE 查视图、sql_quote、依赖失效前后 | 新建 t/t2 存已知非空行；v/v2/v3 实际查询；删 t2 前先 SHOW v_dep 成功且无 1356、SELECT 返回确切键；只删 t2 后 SHOW v_dep 仍返回行（errno=0、**Warning:1356**），SELECT 为 **Error:1356**；SHOW 成功不等于可查询；#63 SHOW CREATE TABLE 与另一运行错列 1054 单列；负例后查对象状态；清理跳过已删 t2；定义摘要/定义者脱敏 |
| VIEW B2 | ANSI 创建/查看/恢复、前导注释、结果与规范化分别判定 | 预检原模式、ANSI_QUOTES、引用开关；原模式含 ANSI_QUOTES 时非 ANSI 基线标不适用；SET ANSI 后创建 v_ansi，SELECT col1='ab'，SHOW 为双引号/concat、无 ALGORITHM/DEFINER；恢复 @saved_sql_mode 读回（不保证切回非 ANSI），SHOW 为完整定义、SELECT 仍 'ab'；v_c 用已知行实测、仅该前导注释输入讨论不保留（不推广）；定义不回放 |
| VIEW B3 | 过程/权限背景（仅脱敏） | R4 #67 两条 1142、#68 一条 1142；#77/#78 授权；G2 #19–24 账号/授权/定义者/过程；仅引用、诊断级别与代码、脱敏形状、缺口；不列过程名/调用文本/身份/定义者/账户/授权/例程体/操作/复现，不推权限结论，无 SQL |
| VIEW B4 | SHOW vs I_S.VIEWS 六列对照 | 新设计只选 TABLE_NAME,SECURITY_TYPE,CHECK_OPTION,IS_UPDATABLE,CHARACTER_SET_CLIENT,COLLATION_CONNECTION（不选 DEFINER；历史 #76 七列含身份字段仅脱敏）；按真实创建时 character_set_client/collation_connection 比较（不固定 utf8mb4）；v/v2/v3 非空投影；按 TABLE_NAME 键比 SECURITY_TYPE/CHECK_OPTION/IS_UPDATABLE；SHOW 可直接比定义摘要属性、IS_UPDATABLE 为 I_S 独有；未选 VIEW_DEFINITION 只比实际属性、不声称全文比对；错列 SQL_SECURITY 1054 后再正例（正确 SECURITY_TYPE） |

## 定义输出 / 模式与引用 / 警告与错误

- **DATABASE**：2 列；`SHOW CREATE DATABASE` 与 `SHOW CREATE SCHEMA` 同；`IF NOT EXISTS` 写入返回定义；缺库 1049；COLLATE 可省略（按字符集默认）；库名反引号；`sql_quote_show_create=0` 且非 ANSI_QUOTES 时普通名可无引号，带连字符名仍必须反引号；大小写返回名随实际/配置；不把 R4 与 G2 的 d 当同一状态。
- **VIEW**：4 列；`Create View` 是规范化后的定义（ALGORITHM/DEFINER/SQL SECURITY/主体）；`SHOW CREATE TABLE` 查视图同形；依赖表删除后 **SHOW 成功（errno=0）但带 Warning 1356**，**SELECT 为 Error 1356**；缺视图 1146、缺库 1049、基表 1347、语法 1064；`SQL_SECURITY` 错列 1054（I_S.VIEWS 正确列 `SECURITY_TYPE`；`DEFINER` 不展示）；定义不回放。
- **ANSI/前导注释**：ANSI 下 `SELECT 'a' || 'b'` 的视图输出为 `CREATE VIEW "name" AS select concat('a','b') AS "col1"`（双引号、规范化、无 ALGORITHM/DEFINER），恢复原模式后为完整定义；不能把规范化输出与原输入逐字等同；仅带前导注释的输入讨论保留（该输入 SHOW 输出不含注释），不推广到所有定义。
- **I_S 对照**：SCHEMATA 六列/CATALOG/SQL_PATH 等仅 I_S 列不与 SHOW 逐列判等；SCHEMATA_EXTENSIONS OPTIONS 空串 ≠ SQL NULL；I_S.VIEWS 六列中 SECURITY_TYPE/CHECK_OPTION 可与 SHOW 定义摘要属性对照，`IS_UPDATABLE` 为 I_S 独有，`CHARACTER_SET_CLIENT`/`COLLATION_CONNECTION` 按创建时实际值比较；`VIEW_DEFINITION` 未选，不声称全文比对。

## 独立设计（7 组；B3 除外）

- 库级只读：仅预置 e18db/e18db2/`e18db-2`/e18db_latin1，e18_nosuch 确认不存在；不新建/不删除/不改库；负例后重查 SCHEMATA 目标计数与已知库正例；不输出系统对象明细/全库名单；会话变量按保存值恢复并断开。
- 视图组：先核两库存在/可见、全库 `I_S.TABLES` 计数 0、缺库不存在、目标名 0；t/t2 存已知非空行；v/v2/v3/v_dep 实际查询；负例后查对象状态；依赖删除前后同两句对照；清理先视图后表、跳过已删对象、核两库空；保存/读回/恢复 sql_quote 与 sql_mode；异常停组。
- 每条非诊断语句独占一行，先保存原返回，再同连接紧接一次 `SHOW WARNINGS`，再独立读回；诊断级别与代码在历史/正文标注；不写全局、不写账号/授权；定义不回放、定义者不展示。

## 关联阅读与版本

- [D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[CREATE DATABASE 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-DATABASE.md)、[CREATE VIEW 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[E15R1 字符集/两个 SHOW](../../docs/sql-8022/core/e15r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；IF NOT EXISTS 注释、只读库注释（8.0.22）、ANSI 规范化、依赖 Warning/Error 1356、I_S 列；后续版本不纳入。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E18/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E18/audit_refs.py e18r1
python3 -B reviews/breadth-8022/core-loop/E18/design_review.py e18r1
python3 -B reviews/breadth-8022/core-loop/check.py E18R1
```

- `shasum`：E18 原件 **6/6 OK**，exit 0。
- `audit_refs.py e18r1`：**exit 0，无 inspect 项**；`PASS E18 8 observed, 5 runs, 89 refs, 88 unique steps, no criteria. Projections, overlap, case, options, quote, 1356 diagnostics checked.`；`Screening only, review SQL and metadata independently 0 flags`。
- `design_review.py e18r1`：**exit 0**；`Non-diagnostic lines 167 screening flags 0 manual review required`。
- `check.py E18R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E18R1", "topics": 2, "branches": 8, "links": 38, "status": "structure_only", "files": 6, "evidence": {"observed": 8}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；8 observed 原级；全无绑定；7 组新增独立未执行文本；VIEW B3 仅脱敏历史/缺口。
- 不回放定义全文；不展示定义者/身份/账户/授权/例程体/路径/系统对象明细/全库名单；不把 SHOW 成功（带 1356 警告）当 SELECT 可查；不把 ANSI 输出当原输入逐字相同；不把 R4/G2 的 d 当同一状态；不把 I_S 独有列与 SHOW 逐列判等；不把 SQL NULL 当空串；不无条件要求 COLLATE 文本；不假定 sql_quote 原值为 1；不写账号/授权；不复制手册；未提交推送；只新增 `breadth-work/e18r1/` 与 `handoff/e18r1.md`。
