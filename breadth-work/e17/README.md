# MySQL 8.0.22 SHOW TABLE STATUS（E17）

**任务标记**　`SQL8022-CORE-E17-9a02a51e903d`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E17 预检](../../reviews/breadth-8022/core-loop/E17/precheck.md) · [本批交接](../handoff/e17.md)

本批按 dispatch 只做 **1 主题 5 分支**：`SHOW TABLE STATUS`（B1–B5）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作；B5 敏感背景仅脱敏历史。**

## 交付（仅 `breadth-work/e17/`）

- `README.md`（18 列、映射/对账、速查、缓存/统计/引擎边界）
- 主题：`topics/15.7-SHOW-TABLE-STATUS.md`
- `index.jsonl`（1 行）、`branches.jsonl`（**5 行**）
- 交接：`breadth-work/handoff/e17.md`

## 计数与来源

- 5 分支**全 observed**、无绑定、`criteria_steps=[]`；4 run/101 关联/101 步；历史逐条保留 run/conn/seq/errno/关键行或行数/诊断；大结果给 columns/行数/样例/定位；空集按 `rows=[]`；原级/citation 保留。
- 运行：R5/show-table-status、R5/show-table-status-extra、R5/env-baseline、G2/g2-batch6。
- **B5 仅脱敏历史与缺口**：G2/g2-batch6 #13–21 只保留返回摘要（过程调用 1 行 t_a；无权限调用 0 行）与缺口，不列身份/账户/授权/定义者/例程体/操作/复现，不扩大权限结论。

## SHOW TABLE STATUS 18 列（固定顺序）

| # | 列 | 含义/可比范围 |
|---|---|---|
| 1 | `Name` | 表名；本结果集键（按库限定） |
| 2 | `Engine` | 存储引擎；视图为 NULL；系统对象可空；临时表不显示 |
| 3 | `Version` | 版本/格式版本（历史 10）；I_S 无对应列 |
| 4 | `Row_format` | Dynamic/Compressed/Fixed 等；临时/视图可空 |
| 5 | `Rows` | 行数估算；InnoDB 为估算/缓存，MyISAM 受统计影响；**不是精确 COUNT** |
| 6 | `Avg_row_length` | 平均行长估算 |
| 7 | `Data_length` | 数据长度（MyISAM 分区/数据文件；InnoDB 页/表空间估算） |
| 8 | `Max_data_length` | 最大数据长度（MyISAM 历史值；InnoDB 0） |
| 9 | `Index_length` | 索引长度估算 |
| 10 | `Data_free` | 空闲空间（InnoDB 0；MyISAM 分区/碎片；DELETE 后 MyISAM 可非 0） |
| 11 | `Auto_increment` | 下一个自增值；无自增列可 NULL；与 Rows/缓存独立 |
| 12 | `Create_time` | 创建时间 |
| 13 | `Update_time` | 更新时间；InnoDB 可能 NULL/非实时 |
| 14 | `Check_time` | 检查时间；常 NULL |
| 15 | `Collation` | 表默认排序规则；视图/非字符对象可 NULL |
| 16 | `Checksum` | 校验和；`CHECKSUM=1`/CHECKSUM TABLE 相关，常 NULL |
| 17 | `Create_options` | 建表选项（如 ROW_FORMAT/COMPRESSED/partition 等） |
| 18 | `Comment` | 表注释；视图为 VIEW（I_S 中视图不出现）；系统对象按实际 |

**对账建议**：以 `Name`（库由 FROM/IN 或默认库限定）为键；`Rows`/`Avg_row_length`/`Data_length`/`Index_length`/`Data_free`/`Auto_increment`/`Update_time` 为动态/估算值，需在同一会话/同一缓存条件下比较，不能当稳定属性；`Engine`/`Row_format`/`Collation`/`Comment`/`Create_options` 等稳定属性可做同键差。

## SHOW ↔ I_S.TABLES / PARTITIONS 对账（不笼统判等）

- **SHOW TABLE STATUS ↔ I_S.TABLES**：`Name`↔`TABLE_NAME`，`Engine`↔`ENGINE`，`Row_format`↔`ROW_FORMAT`，`Rows`↔`TABLE_ROWS`，`Avg_row_length`↔`AVG_ROW_LENGTH`，`Data_length`↔`DATA_LENGTH`，`Max_data_length`↔`MAX_DATA_LENGTH`，`Index_length`↔`INDEX_LENGTH`，`Data_free`↔`DATA_FREE`，`Auto_increment`↔`AUTO_INCREMENT`，`Create_time`↔`CREATE_TIME`，`Update_time`↔`UPDATE_TIME`，`Check_time`↔`CHECK_TIME`，`Collation`↔`TABLE_COLLATION`，`Checksum`↔`CHECKSUM`，`Create_options`↔`CREATE_OPTIONS`，`Comment`↔`TABLE_COMMENT`；`Version` 无 I_S 列。
- **键与差集**：键=(TABLE_SCHEMA,TABLE_NAME)；先按名做左右差集，再做同键属性差；视图不在 I_S.TABLES 中（SHOW 含视图行且 Engine NULL/Comment VIEW）；临时表既不显示也不入 I_S；系统对象/非 InnoDB 行（如 I_S.TABLES 的 TABLES 行 Engine NULL）按实际；`Rows` 等动态列不做稳定属性判等，需同一会话/缓存条件下另核。
- **PARTITIONS 分区级**：`I_S.PARTITIONS` 的 `PARTITION_NAME` 与每分区 `TABLE_ROWS`/`DATA_LENGTH` 是分区级，**不能与 SHOW 表级行/长度混加**；表级估算与各分区估算可能不一致（历史 t_part 表级 Rows=3、分区 p0/p1/p2 各 1）；按 (schema,table,partition) 独立对账，再与表级比较并注明层级。
- **统计/缓存**：`information_schema_stats_expiry` 为会话级（历史初始 86400，设为 0 后刷新）；InnoDB `stats_persistent/auto_recalc` 影响采样；`ANALYZE TABLE` 触发统计更新；`Rows`/`Avg_row_length`/`Data_length` 是估算，`Auto_increment` 独立于行数；`DELETE`/`TRUNCATE`/自增/缓存/ANALYZE 后 SHOW 可能不变，**不能倒推实际数据不变**；真值用独立 `COUNT(*)`/`MAX()` 与实际 `ENGINE` 核验。
- **引擎**：InnoDB 与 MyISAM 的 Rows/Data_length/Max_data_length/Data_free/CHECKSUM 行为不同；执行前查 `I_S.TABLES.ENGINE`，不符停组。
- **证据对照**：R5/show-table-status #17–21 基线、#47–54 临时表/视图/分区/系统/删视图前后、#49 I_S、#52 PARTITIONS、#55 I_S.TABLES 21 列；extra #5–14 缓存 3→1/3→1 与 3/4→1/2；G2 #59–69 DELETE/ANALYZE；#70–78 t_cache；B2 #28 vs extra #20/#21 的 `Rows` 引用方式；#49 只证明 I_S.TABLES 选列，不等于 SHOW 18 列一一对应。

## 分支速查

| 分支 | 内容 | 要点 |
|---|---|---|
| B1 | 基线/FROM/IN/空库/缺库/非法限定/临时表/视图/分区/系统/删除视图/I_S 对照 | 9 行（8 表+v1）→临时表不显示→删视图 8 行；空库 0；缺库 1049；FROM db.table 1064；I_S 9 行、PARTITIONS 3 行、I_S.TABLES 21 列；18 列顺序 |
| B2 | LIKE 与 WHERE 过滤、`Rows` 引用、空集、未知列、互斥/LIMIT/ORDER | LIKE t_% 8、t\_innodb 1、T_INNODB 1（大小写前提）；`Rows>1`/`Rows>0` 未加反引号 1064；extra `Rows`>0 1 行；LIKE+WHERE/LIMIT/ORDER 1064；1=0 0 行；未知列 1054；按新对象重算命中 |
| B3 | 统计缓存：information_schema_stats_expiry 对 Rows/Avg/Auto_increment 的影响 | 初始 3 行；TRUNCATE+插 1 行后 COUNT/MAX=1,1 但 SHOW 仍缓存 3/5461/16384/4；expiry=0 后 1/16384/16384/2、I_S [1,2,16384,0]；G2 t_cache 100→200、ANALYZE 后 200/81；session 级、恢复原值并断开 |
| B4 | DDL/DML 后状态列（Rows/Data_free/Auto_increment/Create_options/Checksum） | COUNT=3 与 SHOW 3/4；ANALYZE/DELETE/TRUNCATE/INSERT 后 SHOW 仍 3/4（不倒推数据）；COUNT 真值独立；MyISAM/CHECKSUM 2 行与 SHOW；G2 t_del/m_del 5000 行 DELETE、ANALYZE 后 Data_length 180224；引擎核验 |
| B5 | 权限分支 | 仅脱敏历史与缺口（过程调用 1 行/无权限 0 行）；不写操作、不推权限结论、无 SQL 设计 |

## 关联阅读与版本

- 已核阅读版：[E16R1 SHOW TABLES/COLUMNS](../../docs/sql-8022/core/e16r1/README.md)（表/列元数据与 I_S 映射）、[E15R1 字符集/两个 SHOW](../../docs/sql-8022/core/e15r1/README.md)、[E01R1 DDL/视图](../../docs/sql-8022/core/e01r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；`Rows` 为估算/缓存、分区级与表级分开、临时表不显示、视图 Engine 空、`Rows` 列名需反引号；后续版本行为不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E17
```

```json
{"batch": "E17", "topics": 1, "branches": 5, "links": 20, "status": "structure_only", "files": 5, "evidence": {"observed": 5}}
```

`check.py` exit **0**；1 ID、5 分支、criteria（全空）、nodes/sections、20 本地链接全部通过；证据分类与预检一致（5 observed；无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；5 observed 原级；全无绑定；B1–B4 新增独立未执行文本；B5 仅脱敏历史与缺口。
- 不把 Rows 当精确计数；不把 SHOW 不变倒推数据不变；不把缓存当真实；不把分区级与表级混加；不把临时表入 SHOW/I_S；不拿调用行数/可见行推权限结论；B5 不写操作；不复制账号/授权/定义者/例程体；不写全局；不复制手册；未提交推送；只新增 `breadth-work/e17/` 与 `handoff/e17.md`。
