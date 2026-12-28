# MySQL 8.0.22 表空间 DDL：CREATE、ALTER、DROP TABLESPACE（E06）

**任务标记**　`SQL8022-CORE-E06-20c893c5d526`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E06 预检](../../reviews/breadth-8022/core-loop/E06/precheck.md) · [本批交接](../handoff/e06.md)

本批按 dispatch 只做 **3 主题 16 分支**：`CREATE TABLESPACE`（6）、`ALTER TABLESPACE`（6）、`DROP TABLESPACE`（4）。**仅静态文档；未运行 SQL/数据库、未执行数据文件/受限操作、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e06/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-TABLESPACE.md`、`topics/15.1-ALTER-TABLESPACE.md`、`topics/15.1-DROP-TABLESPACE.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**16 行**）
- 交接：`breadth-work/handoff/e06.md`

## 计数与证据

16 分支：**13 observed、3 candidate**（ALTER B2 UNDO SET INACTIVE、B4 NDB ADD DATAFILE、B5 ENGINE_ATTRIBUTE）；**无绑定**，各分支 `criteria_steps=[]`；`step-map` 4 run/90 关联（84 个不同步骤），全部观察；scope/历史表给完整 run、conn、seq 与实际结果（errno/rows）；`B` 与 `R2/ddl` 等同名文件按完整 run 路径区分；历史语句只作数据。

## 新例边界（全批）

- 只设想**隔离一次性实例**、空闲的自建普通 InnoDB 通用表空间、空测试库 e06db（跨库组 e06db2）与测试表；先核对象名与测试文件名未占用，异常停组；只清理本组对象（先删依赖表再删本组空间）。
- 存储文件仅写 SQL 语法所需测试文件名（`e06_*.ibd`），不写机器路径、不做文件操作；**不删除已有/系统/UNDO/共享对象**；新例不写 `DROP DATABASE`（历史删库仅历史）；不改全局/权限/引擎配置。
- UNDO、系统对象、密钥、特殊引擎配置仅历史范围/前提/缺口；新例不设计受限复现；候选缺证据明写。
- 区分**语句成功、元数据列/对象、实际生效**：读不存在列 1054 不归因前句 CREATE 失败；AUTOEXTEND_SIZE 建成/可查对象不等于实际扩展步长；ENCRYPTION/ AUTOEXTEND/ENGINE_ATTRIBUTE 的 3185 不证明选项生效或语法不支持；NDB 选项被接受不证明 NDB 语义。

## 跨主题对照（生命周期、引擎与版本、错误后状态）

| 对照点 | E06 表空间 DDL | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 生命周期（创建/改名/删除） | CREATE B1 省略/显式文件/扩展名/块大小/ENGINE；B2 加密/JSON/AUTOEXTEND；B4 重名/保留前缀/64-65 名称；B6 反引号合法名+精确计数；ALTER B1 空空间改名按 SPACE/旧名 0/新名 1，有表改名仅待验；DROP B1 有表有行 3120 后表/2 行/空间仍在→删表后成功；B2 空表 3120→删表后成功、跨库只删本组表不删库；B4 缺失/大小写/多名称/引擎不匹配→成功 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：创建/ALTER/DROP 对象状态、缺失/IF EXISTS、依赖（视图）；[E05R1 SRS DDL](../../docs/sql-8022/core/e05r1/README.md)：实例级对象生命周期/引用阻止删除；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界 | 隔离实例、默认库 e06db；先核自建名/文件未占用（异常停组）；每组新建/读回/清理本组对象；不删系统/UNDO/共享/已有；不写删库新例；SRS/表空间均为实例级但生命周期规则分开 |
| 引擎与版本 | CREATE B1 FILE_BLOCK_SIZE 对象成功而 `SELECT FILE_BLOCK_SIZE` 1054；B2 ENCRYPTION N 成功/Y 3185、合法 JSON 成功/非法 JSON 3980、AUTOEXTEND_SIZE=4M 建成且同名列 1054 不证明步长；B1 ENGINE=InnoDB 成功/NDB 1286；B5 NDB 选项接受不证明语义；ALTER B3 加密 3185、B6 AUTOEXTEND 3185 不判断生效/不支持；8.0.22 观察与后续手册差异仅边界 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断、版本边界；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：创建/调用阶段分开；[E05R1](../../docs/sql-8022/core/e05r1/README.md)：SQL 形式/对象/元数据分开 | 每次只改一因素；读对象与读元数据列分开；1054/3185/3121/3980/1286 各归因；UNDO/NDB/密钥/特殊引擎只前提/缺口；不写机器路径/文件操作；清理本组对象 |
| 错误后状态 | DROP B1 3120 失败后核表 e06db.e06_t1、COUNT 2、行 (1),(2)、空间对象仍在；B2 空表失败后表/计数 0/空间在；B4 大小写 3510 后精确读回原对象仍在、重复 3510、多名称 1064、ENGINE NDB/MyISAM 3642 后对象仍在；ALTER B3/B6 3185 后对象/元数据/文件大小观察不变；B3 UNDO/系统仅历史 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：失败/回滚后的状态与行；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时点/错误后读回；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码与后续读值分开 | 失败后逐项读回对象/表/行/I_S 精确名称/COUNT；不据错误码推断对象消失；不删系统/UNDO；只清理本组对象；不写真实路径/账号 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 三主题核对要点

1. **CREATE TABLESPACE（6 分支，全 observed）**
   - B1：省略文件 `e06_ts_min` 成功；显式 `e06_ts_file` 成功；无扩展名 `e06_ts_noext_b` 3121；`FILE_BLOCK_SIZE=8192` 对象成功但 `SELECT FILE_BLOCK_SIZE` 1054（读不存在列，不是前句 CREATE 失败）；`ENGINE=InnoDB` 成功、`ENGINE=NDB` 1286；文件/页/大小仅本实例观察。
   - B2：`ENCRYPTION='N'` 成功、`'Y'` 3185；`ENGINE_ATTRIBUTE` 合法 JSON 成功、`'not json'` 3980；`AUTOEXTEND_SIZE=4M` 建成、对象可查、`SELECT AUTOEXTEND_SIZE` 1054（不能证明实际扩展步长）。
   - B3 UNDO 仅历史/前提；新例不建 UNDO。B4 重名 1813（原对象仍在）、保留前缀 `innodb_*` 3119、64 字符成功/65 字符 1059；单引号+斜杠仅历史（混合语法错误不归因斜杠）。B5 NDB 选项仅历史/缺口（接受不证明语义）。B6 反引号 `e06_quoted` 成功、精确计数 1、精确读回两对象（不用宽泛 LIKE）。
2. **ALTER TABLESPACE（6 分支；B1/B3/B6 observed，B2/B4/B5 candidate）**
   - B1 空空间 `e06_ts1`→`e06_ts2`：按 SPACE/精确名称旧名 0、新名 1、SPACE 保持；有表改名 `e06_ts3`→`e06_ts4` 仅待验（不设确定错误），成功则核限定库表 `e06db.e06_t3`、行 (1)、旧名 0/新名 1，失败则原状态保持。
   - B3 `ENCRYPTION='Y'` 与 `'N'` 均 3185（历史 #45 N 与目录 Y 均观察；不判断生效/不支持）；B6 `AUTOEXTEND_SIZE=4M` 3185；对象/元数据不变。
   - B2 UNDO SET INACTIVE、B4 NDB ADD DATAFILE、B5 ENGINE_ATTRIBUTE 仅前提/缺口/适用版本，不设计受限复现。
3. **DROP TABLESPACE（4 分支，全 observed）**
   - B1 有表有行：`DROP e06_ts1` 3120 后表 e06db.e06_t1 仍在、COUNT 2、行 (1),(2)、空间对象仍在；`DROP TABLE` 后 `DROP TABLESPACE ... ENGINE=InnoDB` 成功、对象 0。
   - B2 空表：3120 后表仍在/COUNT 0/空间仍在；删表后成功；跨库组只 `DROP TABLE e06db2.e06_t3`（不删库）后成功、对象 0、行 (3)。
   - B3 UNDO/系统 3510/3119/1529 仅历史，不设计新对象。B4 缺失 3510；大小写 `E06_TS4` 3510 且精确读回 `e06_ts4` 仍 1 行，再普通 DROP 成功、重复 3510；多名称 1064；`ENGINE=NDB`/`MyISAM` 3642 后对象仍在，改 `ENGINE=InnoDB` 成功、对象 0；系统 `innodb_system` 仅历史。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E06
```

```json
{"batch": "E06", "topics": 3, "branches": 16, "links": 48, "status": "structure_only", "files": 7, "evidence": {"observed": 13, "candidate": 3}}
```

`check.py` exit **0**；3 ID、16 分支、citation/criteria、nodes/sections、48 本地链接全部通过；证据分类与预检一致（13 observed / 3 candidate；无绑定）。

## 遗留

- 未运行数据库/未执行数据文件/受限操作；新例为未验设计；13 observed/3 candidate 原级保留；无绑定。
- 不删除/覆盖已有/系统/UNDO/共享对象；不写删库新例；不写机器路径/文件操作；UNDO/密钥/NDB/特殊引擎仅历史/前提/缺口；不证明实际生效/扩展步长/NDB 语义；不复制手册；未提交推送；只新增 `breadth-work/e06/` 与 `handoff/e06.md`。
