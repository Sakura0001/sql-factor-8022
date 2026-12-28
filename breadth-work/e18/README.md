# MySQL 8.0.22 SHOW CREATE DATABASE、SHOW CREATE VIEW（E18）

**任务标记**　`SQL8022-CORE-E18-1ddc32458ce2`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E18 预检](../../reviews/breadth-8022/core-loop/E18/precheck.md) · [本批交接](../handoff/e18.md)

本批按 dispatch 只做 **2 主题 8 分支**：`SHOW CREATE DATABASE`（4）、`SHOW CREATE VIEW`（4）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作；定义文本仅摘要不回放，身份/定义者/账户/授权/例程体/路径/系统对象/全库名单脱敏。**

## 交付（仅 `breadth-work/e18/`）

- `README.md`（分支速查、定义/错误/警告、I_S 投影、脱敏与边界）
- 2 主题：`topics/15.7-SHOW-CREATE-DATABASE.md`、`topics/15.7-SHOW-CREATE-VIEW.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**8 行**）
- 交接：`breadth-work/handoff/e18.md`

## 计数与来源

- 2 主题、8 分支**全 observed、无绑定、`criteria_steps=[]`**；5 run/89 关联/88 去重步（R4/show-create-trigger-view #53 属 VIEW B1 与 B4，保留两处）；历史逐条保留 run/conn/seq/errno/关键返回与形状/诊断；空集按 `rows=[]`；原级/citation 保留。
- **VIEW B3 仅脱敏历史与缺口**（无 SQL 设计）；系统对象（R4 #37/#38）、全库名单（R4 #39）仅脱敏形状；其它记录仅引用/连接/errno/形状，不展示身份/定义者/授权/例程体/路径。

## 分支速查

| 分支 | 内容 | 要点 |
|---|---|---|
| DATABASE B1 | DATABASE/SCHEMA、IF NOT EXISTS、反引号连字符、大小写、缺库、语法边界 | 2 列（Database,Create Database）；#8 默认定义；#9 SCHEMA 同；#10/#11 IF NOT EXISTS 出现在定义中；#12/#13 缺库/IF NOT EXISTS 缺库 1049；#14 `my-db` 反引号；#26 D 返回 D（lower_case_table_names=2）；#27–31 语法 1064；#37/#38 系统对象、#39 名单仅脱敏形状 |
| DATABASE B2 | 字符集/排序规则/加密定义、省略项、SCHEMATA/SCHEMATA_EXTENSIONS | d2 仅显示 latin1（省略 COLLATE）；d3 默认 utf8mb4/utf8mb4_0900_ai_ci + ENCRYPTION=Y；ALTER 后 d 的 COLLATE/CHARACTER SET/ENCRYPTION 影响定义；SCHEMATA 6 列（CATALOG_NAME,SCHEMA_NAME,DEFAULT_CHARACTER_SET_NAME,DEFAULT_COLLATION_NAME,SQL_PATH,DEFAULT_ENCRYPTION）与 SCHEMATA_EXTENSIONS 3 列（CATALOG_NAME,SCHEMA_NAME,OPTIONS）；G2 只读 READ ONLY=1 注释/复位与 R4 非同一状态；加密/只读变更仅历史与前提 |
| DATABASE B3 | sql_quote_show_create 开关 | #23 SET 0→#24 普通名 d 无引号；#100 SET 0→#101 带连字符 `my-db` 仍反引号（必须引用）；#25/#102 恢复 1；#103 同 |
| DATABASE B4 | 已删除名 vs 全库名单 | #35 DROP d4→#36 SHOW d4 1049；#39 SHOW DATABASES 8 行仅脱敏形状；新设计只查确认缺失名、不删库 |
| VIEW B1 | 4 列、默认/显式库、大小写、基表/缺视图/缺库、语法、SHOW CREATE TABLE、sql_quote、依赖失效 | 4 列（View,Create View,character_set_client,collation_connection）；v、v2 CASCADED、v3 TEMPTABLE/INVOKER；SHOW CREATE TABLE v 查视图；#54 缺视图 1146、#55 缺库 1049、#56 基表 1347、#57 V 大小写、#58–62 语法 1064；#63 是 SHOW CREATE TABLE（区别于 show-create-table #63 的 1054）；#64–66 quote 开关；G2 #13–18 latin1 创建上下文；#25 DROP tv→#26 SHOW vv 成功带 Warning 1356、#27 SELECT Error 1356 |
| VIEW B2 | ANSI 模式与查看/恢复、前导注释 | #69 ANSI；#70 `SELECT 'a' \|\| 'b'`；#71 ANSI 下输出 `CREATE VIEW "v_ansi" AS select concat('a','b') AS "col1"`（无 ALGORITHM/DEFINER、双引号、规范化）；#72 恢复；#73 完整定义（反引号）；#74 带前导注释 #75 输出不含前导注释；定义不回放 |
| VIEW B3 | 过程/权限背景（仅脱敏） | R4 #67/#68 CALL 1142、#77/#78 授权背景；G2 #19–24 账号/授权/定义者/过程/CALL；仅脱敏历史与缺口，不推权限结论，无 SQL 设计 |
| VIEW B4 | SHOW vs I_S.VIEWS | #53 v3 TEMPTABLE/INVOKER；#76 I_S.VIEWS 5 行（v,v2,v3,v_ansi,v_c；SECURITY_TYPE=DEFINER/DEFINER/INVOKER/DEFINER/DEFINER；CHECK_OPTION=NONE/CASCADED/NONE/NONE/NONE；IS_UPDATABLE=YES/YES/NO/NO/YES；utf8mb4/utf8mb4_0900_ai_ci）；DEFINER 不选/不展示；show-create-table #63 错列 SQL_SECURITY 1054（正确 SECURITY_TYPE） |

## 定义输出 / 模式引用 / 元数据投影 / 警告与错误

- **DATABASE**：`SHOW CREATE DATABASE` / `SHOW CREATE SCHEMA` 2 列；定义含 `DEFAULT CHARACTER SET`、`COLLATE`（若与默认不同则显示）、`DEFAULT ENCRYPTION`、`IF NOT EXISTS` 注释、只读库 `/* READ ONLY = 1 */`；库名用反引号；`sql_quote_show_create=0` 时普通名可无引号，但带连字符名仍必须反引号；大小写返回名随实际/配置（lower_case_table_names=2 历史前提）。
- **VIEW**：`SHOW CREATE VIEW` 4 列；`Create View` 是规范化后的定义（ALGORITHM/DEFINER/SQL SECURITY/主体），**不回放**；`SHOW CREATE TABLE` 查视图同形；定义者/身份不展示；ANSI 模式创建后输出可为 `CREATE VIEW "name" AS <select 主体>`（`||` 规范化为 concat；不保证与原输入逐字相同）；前导注释不保留在 SHOW 输出；恢复模式后显示完整 ALGORITHM/DEFINER 形式。
- **错误/警告**：DATABASE 缺库 1049；VIEW 缺视图 1146、缺库 1049、基表 1347、语法 1064；依赖表被删除后 `SHOW CREATE VIEW` 仍返回行但带 **Warning 1356**，而 `SELECT` 为 **Error 1356**（SHOW 成功不等于可查询）；`show-create-table #63` 的 `SQL_SECURITY` 错列 1054（I_S.VIEWS 正确列 `SECURITY_TYPE`，定义者列 `DEFINER` 不展示）。
- **I_S 投影**：`I_S.SCHEMATA`：CATALOG_NAME, SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME, SQL_PATH, DEFAULT_ENCRYPTION；`SCHEMATA_EXTENSIONS`：CATALOG_NAME, SCHEMA_NAME, OPTIONS；`I_S.VIEWS` 对照字段（不选 DEFINER）：TABLE_NAME, SECURITY_TYPE, CHECK_OPTION, IS_UPDATABLE, CHARACTER_SET_CLIENT, COLLATION_CONNECTION；按键 (schema, name) 对照 SHOW 与 I_S，左右差集与同键属性差，定义者与定义文本不展示。
- **上下文/状态**：R4 与 G2 的 `d` 不视为同一状态（G2 只读 READ ONLY=1 与复位；R4 为常规 d）；#53 同时属 VIEW B1/B4；#63 两个运行含义不同；VIEW B3 脱敏；系统对象/全库名单脱敏。

## 独立设计（7 组；B3 除外）

- 库级只读：预置 e18db/e18db2、`e18db-2`、e18db_latin1，缺库 e18_nosuch 确认不存在；不新建/不删除/不改库；不输出系统对象明细/全库名单。
- 视图组：新建最小自有基表/视图；预检名 0；默认库 USE+DATABASE()；缺视图 1146、缺库 1049、基表 1347、语法 1064；依赖表删除后 1356 警告/错误；清理先视图后表、按实际状态跳过；会话变量（sql_quote_show_create、sql_mode）保存/读回/恢复/断开；定义不回放、定义者不展示；异常停组；每条非诊断语句独占一行，先保存原返回再同连接紧接一次 SHOW WARNINGS，再独立读回；不写全局、不写账号/授权。

## 关联阅读与版本

- 已核阅读版：[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[E15R1 字符集/两个 SHOW](../../docs/sql-8022/core/e15r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；`IF NOT EXISTS` 注释、只读注释（8.0.22 只读库）、ANSI 规范化、依赖 1356、I_S 列；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E18
```

```json
{"batch": "E18", "topics": 2, "branches": 8, "links": 32, "status": "structure_only", "files": 6, "evidence": {"observed": 8}}
```

`check.py` exit **0**；2 ID、8 分支、criteria（全空）、nodes/sections、32 本地链接全部通过；证据分类与预检一致（8 observed；无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；8 observed 原级；全无绑定；7 组新增独立未执行文本；VIEW B3 仅脱敏历史/缺口。
- 不把定义全文回放；不展示定义者/身份/账户/授权/例程体/路径/系统对象明细/全库名单；不把 SHOW 成功（带 1356 警告）当 SELECT 可查；不把 ANSI 输出当原输入逐字相同；不把 R4/G2 的 d 当同一状态；不复写含身份定义；不写账号/授权；不复制手册；未提交推送；只新增 `breadth-work/e18/` 与 `handoff/e18.md`。
