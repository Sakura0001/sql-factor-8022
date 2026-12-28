# MySQL 8.0.22 SHOW TABLE STATUS（E17R1 完整返修）

**任务标记**　`SQL8022-CORE-E17R1-2718cae57a44`（E17 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E17 预检](../../reviews/breadth-8022/core-loop/E17/precheck.md) · [E17 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E17/assessment.md) · [本批交接](../handoff/e17r1.md)

本目录是 **E17 完整返修（E17R1）**：1 主题、5 原分支；历史逐条保留并仅作历史；B1–B4 正文与 `next_check` 同步给独立未执行 SQL（B5 无 SQL）；保留 **5 observed、无绑定**；B5 与系统元数据仅脱敏历史/形状。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作。** 原件 `breadth-work/e17/` 未改（`delivery.sha256` 5/5 OK）。

## 交付（仅 `breadth-work/e17r1/`）

- `README.md`（18 列、映射/对账、速查、统计/缓存/引擎边界）
- 主题：`topics/15.7-SHOW-TABLE-STATUS.md`
- `index.jsonl`（1 行）、`branches.jsonl`（5 行）
- 交接：`breadth-work/handoff/e17r1.md`

## 计数与来源

- 5 分支全 observed、无绑定、`criteria_steps=[]`；4 run/101 关联/101 步；93 次 errno=0（含 7 次空行集）、6 次 1064、各 1 次 1049/1054；历史逐条保留 run/conn/seq/errno/关键行或行数/诊断；空集按 `rows=[]`；原级/citation 保留。
- **B5 仅脱敏历史与缺口**：G2/g2-batch6 #13–21 只保留结果形状（#17 调用结果 1 行；#21 空集；不推权限原因）与缺口，不列身份/账户/授权/定义者/例程体/操作/复现。
- **系统元数据脱敏**：R5/show-table-status #50/#51 与 R5/env-baseline #21 仅保留引用、连接、errno 与结果形状（1 行），不展示原查询、统计、时间或完整行。

## SHOW TABLE STATUS 18 列（固定顺序）

| # | 列 | 含义/可比范围 |
|---|---|---|
| 1 | `Name` | 表/视图名；本结果集键（按库限定） |
| 2 | `Engine` | 存储引擎；视图为 NULL；系统对象可空；临时表不显示 |
| 3 | `Version` | 版本/格式版本（历史 10）；↔`I_S.TABLES.VERSION`（#55 的 21 列中有 VERSION；#49 的 13 列投影未选，不能把未选出当不存在） |
| 4 | `Row_format` | Dynamic/Compressed/Fixed 等；压缩需实际 ROW_FORMAT 核验 |
| 5 | `Rows` | 行数估算；InnoDB 为估算/缓存，MyISAM 受统计影响；**不是精确 COUNT** |
| 6 | `Avg_row_length` | 平均行长估算 |
| 7 | `Data_length` | 数据长度估算（MyISAM/InnoDB 含义不同） |
| 8 | `Max_data_length` | 最大数据长度（MyISAM 历史值；InnoDB 0） |
| 9 | `Index_length` | 索引长度估算 |
| 10 | `Data_free` | 空闲空间；InnoDB 历史为 0，但**不恒为 0**，须按实际记录 |
| 11 | `Auto_increment` | 下一个自增值；可 NULL；与缓存/统计并非固定独立（可滞后），须按实际记录 |
| 12 | `Create_time` | 创建时间 |
| 13 | `Update_time` | 更新时间；InnoDB 可能 NULL/非实时 |
| 14 | `Check_time` | 检查时间；常 NULL |
| 15 | `Collation` | 表默认排序规则；视图/非字符对象可 NULL；比较前记录初态 |
| 16 | `Checksum` | 校验和；`CHECKSUM=1`/CHECKSUM TABLE 相关；常 NULL |
| 17 | `Create_options` | 建表选项（压缩等） |
| 18 | `Comment` | 表注释；视图为 VIEW（#49 中 v1 的 TABLE_COMMENT=VIEW） |

## SHOW ↔ I_S.TABLES / PARTITIONS 对账（按原始行修正）

- **#48 与 #49 均 9 行、键相同、均含 v1**：#49 的 v1 行 `ENGINE` 为 SQL NULL、`TABLE_COMMENT` 为 VIEW；**视图在 I_S.TABLES 中**（按原始行）。#49 只投影了 13 列；`VERSION` 出现在 #55 的 I_S.TABLES 21 列中（#55 仅补充上下文，不追加为绑定或新映射）；未选出的列不代表 I_S 没有该列。
- **18 列 ↔ I_S.TABLES**：`Name`↔`TABLE_NAME`，`Engine`↔`ENGINE`，`Version`↔`VERSION`（#55 上下文；#49 未选），`Row_format`↔`ROW_FORMAT`，`Rows`↔`TABLE_ROWS`，`Avg_row_length`↔`AVG_ROW_LENGTH`，`Data_length`↔`DATA_LENGTH`，`Max_data_length`↔`MAX_DATA_LENGTH`，`Index_length`↔`INDEX_LENGTH`，`Data_free`↔`DATA_FREE`，`Auto_increment`↔`AUTO_INCREMENT`，`Create_time`↔`CREATE_TIME`，`Update_time`↔`UPDATE_TIME`，`Check_time`↔`CHECK_TIME`，`Collation`↔`TABLE_COLLATION`，`Checksum`↔`CHECKSUM`，`Create_options`↔`CREATE_OPTIONS`，`Comment`↔`TABLE_COMMENT`。
- **新设计对账查询**：B1 给 I_S.TABLES 18 列显式投影（含 VERSION）与 SHOW 按 `Name` 键比较；左右差集（含 v1/临时表/系统对象边界）+ 同键属性差（视图 ENGINE NULL/TABLE_COMMENT VIEW）；`Rows`/`Data_length` 等动态列在同一会话/缓存条件下另比，不做稳定属性判等；临时表不入 I_S、不显示，清理后需同连接直接读回（I_S 缺行不能证明清理）。
- **PARTITIONS 分区级**：`I_S.PARTITIONS` 的 `PARTITION_NAME` 与每分区 `TABLE_ROWS`/`DATA_LENGTH` 是分区级，**不能与 SHOW 表级行/长度混加**；表级估算与分区估算可不同（历史 t_part 表级 Rows=3、p0/p1/p2 各 1）；按 (schema,table,partition) 独立对账，再与表级比较并注明层级。
- **统计/缓存**：`information_schema_stats_expiry` 为会话级（历史初始 86400，设为 0 后刷新）；InnoDB `stats_persistent`/`auto_recalc` 影响采样；`ANALYZE TABLE` 返回 status OK 并触发统计更新；`Rows`/`Avg_row_length`/`Data_length` 是估算；`Auto_increment` 可受缓存/统计影响，不宣称与缓存独立；`DELETE`/`TRUNCATE`/自增/缓存/ANALYZE 后 SHOW 可能不变，**不能倒推实际数据不变**；真值用独立 `COUNT(*)`/`MAX()`（空表 MAX 为 SQL NULL）与实际 `ENGINE` 核验。
- **引擎与 CHECKSUM**：InnoDB 与 MyISAM 的 Rows/Data_length/Max_data_length/Data_free/CHECKSUM 不同；建表后立即按名查 `I_S.TABLES.ENGINE`，不符停组；`CHECKSUM TABLE` 返回值与 `SHOW` 的 `Checksum` 列分开（历史 CHECKSUM=0、SHOW Checksum SQL NULL）。
- **证据**：R5/show-table-status #17–21 基线、#47–54 临时表/视图/分区/删视图、#49 I_S 13 列、#52 PARTITIONS、#55 I_S.TABLES 21 列；extra #5–14 缓存 3/4→3/4→1/2（历史）；G2 #59–69 DELETE/ANALYZE、#70–78 t_cache；主运行 #38/40/42/44/46 五次 3/4；G2 #66/67/69 均为一行结果中 Rows=0（**不是返回零行**）。

## 分支速查

| 分支 | 内容 | 要点 |
|---|---|---|
| B1 | 基线/FROM/IN/空库/缺库/非法限定/临时表/视图/分区/系统/删视图/I_S 对照 | 新设计 3 基表（t_innodb,t_myisam,t_part）+1 视图 v1+另 1 临时表 tt；预检两库存在/空、负例库不存在、3 基表+1 视图名=0；临时表同连接 COUNT、清理后独立读回（1146）；I_S 18 列投影与 SHOW 按 Name 对比、PARTITIONS 3 行；删视图后 3 行；最终两库空；#48/#49 各 9 行含 v1；系统元数据脱敏 |
| B2 | LIKE/WHERE、五表逐谓词重算、`Rows` 引用、空集、未知列、互斥/LIMIT/ORDER | 5 表 t_innodb,t_myisam,t_1,tx1,t_comp；LIKE t_1 命中 t_1,tx1（2）、t\_1 仅 t_1（1）、t_% 4、t_innodb 1、T_INNODB 1（大小写前提）；`Rows`>0 正例与 Rows>0 1064 分开；Data_free/Checksum/Check_time/Version/Auto_increment 动态不预设；压缩仅实际 ROW_FORMAT=Compressed 时适用；Collation 按初态重算；1=0 0 行、未知列 1054、LIKE+WHERE/LIMIT/ORDER 1064 |
| B3 | 缓存/会话 | 建表后立即核 ENGINE；统一 @saved_expiry；读回 86400、0、恢复值；设置后紧跟诊断再读变量；原值保存且设置成功才恢复；异常也清理并关闭会话；COUNT/MAX 实际读回；不要求固定 16384/估算/缓存命中/序列值；记录自增起点/步长/偏移前提 |
| B4 | 行数/统计/DDL/DML | 两表各自建好后立即核 ENGINE；各阶段 COUNT/MAX（空表 MAX=SQL NULL）；ANALYZE 状态与之后再 SHOW；DELETE/TRUNCATE/自增后 SHOW 与真值分开；CHECKSUM TABLE 返回值与 SHOW Checksum 列分开；不改会话变量（仅前提，不声称恢复）；历史五次 3/4 与 G2 一行 Rows=0 分开 |
| B5 | 权限分支 | 仅脱敏历史与缺口（#17 1 行、#21 空集；不推权限原因）；不写操作、无 SQL 设计 |

## 关联阅读与版本

- 已核阅读版：[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)（DDL 与视图；E01R1 为例程，不用于视图 DDL）、[E16R1 SHOW TABLES/COLUMNS](../../docs/sql-8022/core/e16r1/README.md)、[E15R1 字符集/两个 SHOW](../../docs/sql-8022/core/e15r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；Rows 为估算/缓存、分区级与表级分开、临时表不显示、视图在 I_S.TABLES 中（ENGINE NULL/TABLE_COMMENT VIEW）、`Rows` 列名需反引号；后续版本行为不纳入。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E17/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E17/audit_refs.py e17r1
python3 -B reviews/breadth-8022/core-loop/E17/design_review.py e17r1
python3 -B reviews/breadth-8022/core-loop/E17/compare_designs.py e17r1
python3 -B reviews/breadth-8022/core-loop/check.py E17R1
```

- `shasum`：E17 原件 **5/5 OK**，exit 0。
- `audit_refs.py e17r1`：**exit 0，无 inspect 项**；`PASS E17 5 observed, 4 runs, 101 refs and unique steps, 7 empty sets, no criteria.`；`Screening only, review SQL and metadata independently 0 flags`。
- `design_review.py e17r1`：**exit 0**；`Screening only, manual review required 0 flags`。
- `compare_designs.py e17r1`：**exit 0**；`PASS R5 #48 and #49 both include v1; #55 includes VERSION, absent in #49 projection; #55 context only.`；B1–B4 non-diagnostic lines 33/41/30/33，adjacent duplicates 0，missing immediate diagnostics 0；`Manual review required 0 flags`。
- `check.py E17R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E17R1", "topics": 1, "branches": 5, "links": 21, "status": "structure_only", "files": 5, "evidence": {"observed": 5}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；5 observed 原级；全无绑定；B1–B4 新增独立未执行文本；B5 仅脱敏历史与缺口；系统元数据仅脱敏形状。
- 不把 Rows 当精确计数；不把 SHOW 不变倒推数据不变；不把缓存/自增当固定；不把分区级与表级混加；不把临时表入 SHOW/I_S；不把未选出的 VERSION 当不存在；不把视图排除出 I_S.TABLES；不把系统元数据明细复写；不拿调用行数/可见行推权限结论；不写账号/授权；不复制手册；未提交推送；只新增 `breadth-work/e17r1/` 与 `handoff/e17r1.md`。
