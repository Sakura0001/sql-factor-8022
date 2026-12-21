# 表空间专题：通用/undo/NDB、文件、加密、AUTOEXTEND 与删除限制

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-TABLESPACES `

**稳定 ID**　`W02E-TABLESPACES`　**别名/检索词**　表空间、TABLESPACE、通用表空间、undo 表空间、NDB 表空间、AUTOEXTEND_SIZE、FILE_BLOCK_SIZE　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
表空间入口：CREATE [UNDO] TABLESPACE ts [ADD DATAFILE 'file'] [FILE_BLOCK_SIZE] [ENCRYPTION] [USE LOGFILE GROUP lg] [EXTENT_SIZE/INITIAL_SIZE/MAX_SIZE/NODEGROUP/WAIT/COMMENT] ENGINE=... [ENGINE_ATTRIBUTE]；ALTER TABLESPACE ts ADD/DROP DATAFILE / RENAME TO / AUTOEXTEND_SIZE / SET ACTIVE|INACTIVE / ENCRYPTION / ENGINE / ENGINE_ATTRIBUTE；DROP [UNDO] TABLESPACE ts [ENGINE=...]；表选项 TABLESPACE ts [STORAGE DISK|MEMORY]。
```

## 规则与限制

- 类型/引擎：InnoDB 通用表空间（ADD DATAFILE/`ENGINE=InnoDB`）、undo 表空间（CREATE UNDO TABLESPACE、SET ACTIVE/INACTIVE、DROP UNDO）；NDB 表空间（必须 USE LOGFILE GROUP、EXTENT/INITIAL/MAX/NODEGROUP/WAIT/COMMENT、ADD/DROP DATAFILE、ENGINE=NDB）；引擎/选项限制按 15.1.21/15.1.10/15.1.33/25.6。
- AUTOEXTEND_SIZE：CREATE TABLE / ALTER TABLESPACE 的 InnoDB 效果 8.0.23+ 排除；CREATE TABLESPACE 中 NDB 子句在 8.0.22 可解析（parsed_ignored；InnoDB 效果 8.0.23+）；不要一刀切；大小须 4MB 倍数（按文档）。
- 文件/安全：数据文件路径/权限、FILE_BLOCK_SIZE、ENCRYPTION（密钥环）、TABLESPACE ... STORAGE DISK|MEMORY（NDB）；文件创建/重命名/删除受备份锁影响；表空间非空/被表使用限制；undo 需先停用/清空。
- DDL/锁：表空间 DDL 与其他 DDL 的元数据锁/备份锁/隐式提交/原子性；TABLESPACE 表选项与表创建/移入限制；NDB 数据文件依赖日志文件组；DROP TABLESPACE 前需删表/移除数据文件；信息模式/文件表可查。

- 表空间文件路径/权限/加密/密钥环、FILE_BLOCK_SIZE/页大小/压缩、NDB 数据文件/日志组/节点组、undo 表空间生命周期/清空/截断、TABLESPACE 表选项/移表/分区、备份锁/元数据锁/DDL 原子性、DROP 限制/错误码、版本差异未穷举；按 15.1.21/15.1.10/15.1.33/15.1.20/25.6/17.6.3.4 回查。
- AUTOEXTEND_SIZE 的 8.0.23+ InnoDB 效果与 8.0.22 NDB 解析行为区分；不预填效果/错误；8.0.28 备份锁不套用。

## 独立初态对照 SQL

### 对照 1：InnoDB 通用表空间 vs NDB 表空间

**独立初态**：独立初态：InnoDB/NDB 可用；日志文件组 lg 存在；每写法独立创建表空间。

```sql
-- 写法 A
CREATE TABLESPACE ts_i ADD DATAFILE 'ts_i.ibd' FILE_BLOCK_SIZE=8192 ENCRYPTION='N' ENGINE=InnoDB;

-- 写法 B
CREATE TABLESPACE ts_n USE LOGFILE GROUP lg EXTENT_SIZE=4M INITIAL_SIZE=32M MAX_SIZE=128M NODEGROUP=0 ENGINE=NDB;
```

**观察点（待验证；不预填结果）**：InnoDB 用 FILE_BLOCK_SIZE/ENCRYPTION 等；NDB 必须 USE LOGFILE GROUP + NDB 尺寸/节点组选项；两者引擎/文件/选项限制不同；观察创建/文件/元数据；不预设成功。

### 对照 2：AUTOEXTEND_SIZE：CREATE TABLE / ALTER TABLESPACE / CREATE TABLESPACE

**独立初态**：独立初态：表 t 与 InnoDB 表空间 ts 已存在；各写法独立。

```sql
-- 写法 A
CREATE TABLE t (id INT) AUTOEXTEND_SIZE=8M;

-- 写法 B
ALTER TABLESPACE ts AUTOEXTEND_SIZE=8M; -- 与 CREATE TABLESPACE ts_n ... AUTOEXTEND_SIZE=8M ENGINE=NDB 分语境
```

**观察点（待验证；不预填结果）**：CREATE TABLE 与 ALTER TABLESPACE 的 AUTOEXTEND_SIZE 实际效果 8.0.23+（8.0.22 排除）；CREATE TABLESPACE 的 NDB 子句 8.0.22 可解析（parsed_ignored），InnoDB 效果 8.0.23+；不要将三者一刀切；观察 8.0.22 接受/忽略/错误；不预设。

### 对照 3：DROP 通用表空间 vs 非空/被引用

**独立初态**：独立初态：表空间 ts 含表 t1；另建空表空间 ts_empty；两副本分别 DROP。

```sql
-- 写法 A
DROP TABLESPACE ts;

-- 写法 B
DROP TABLESPACE ts_empty;
```

**观察点（待验证；不预填结果）**：InnoDB 通用表空间非空不可删（先删其中表/移出）；空表空间可删；DROP UNDO 需已清空/停用（按文档）；NDB 需先移除数据文件；观察错误/表空间是否存在；不预设错误码。

### 对照 4：通用表空间 vs undo 表空间

**独立初态**：独立初态：InnoDB 可用；两副本分别创建。

```sql
-- 写法 A
CREATE TABLESPACE ts_u ADD DATAFILE 'ts_u.ibd' ENGINE=InnoDB;

-- 写法 B
CREATE UNDO TABLESPACE ts_undo ADD DATAFILE 'ts_undo.ibd' ENGINE=InnoDB; ALTER UNDO TABLESPACE ts_undo SET INACTIVE;
```

**观察点（待验证；不预填结果）**：undo 表空间需 UNDO 关键字、SET ACTIVE/INACTIVE、DROP UNDO；通用表空间适用普通表；观察创建/状态/删除限制；不预设。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；通用/undo/NDB 表空间 8.0；AUTOEXTEND_SIZE InnoDB 效果 8.0.23+ 排除、NDB 子句 8.0.22 parsed_ignored；不可见列/GIPK 后版本排除；8.0.28 备份锁行为变化不套用。

**未确认/待核实**：
- 文件系统/权限/加密/密钥环、NDB 数据文件/日志组、undo 生命周期、表空间与表/分区/移表、备份锁/元数据锁/错误码、AUTOEXTEND 8.0.22 NDB 实际效果、版本差异留实测/后续；不预填。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.21（create-tablespace）；15.1.10（alter-tablespace）；15.1.33（drop-tablespace）；15.1.20（create-table）；17.6.3.4（innodb-undo-tablespaces）；25.6.11（mysql-cluster-disk-data）；nodes create-tablespace,alter-tablespace,drop-tablespace,create-table,innodb-undo-tablespaces,mysql-cluster-disk-data
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-tablespace, alter-tablespace, drop-tablespace, create-table, innodb-undo-tablespaces, mysql-cluster-disk-data。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
