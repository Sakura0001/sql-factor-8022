# MySQL 8.0.22 表空间 DDL：CREATE、ALTER、DROP TABLESPACE（E06R1 完整返修）

**任务标记**　`SQL8022-CORE-E06R1-2ee370fb45ab`（E06 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E06 预检](../../reviews/breadth-8022/core-loop/E06/precheck.md) · [E06 首轮复核/六组返修](../../reviews/breadth-8022/core-loop/E06/assessment.md) · [本批交接](../handoff/e06r1.md)

本目录是 **E06 完整返修（E06R1）**：3 主题、16 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq 与实际结果）；`next_check` 只写独立设计；无绑定（`criteria_steps=[]`）；保留 13 observed/3 candidate 原级；定义者/路径脱敏。**仅静态文档；未运行 SQL/数据库、未执行数据文件/受限操作、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e06/` 未改（`delivery.sha256` 7/7 OK）。

## 交付（仅 `breadth-work/e06r1/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-TABLESPACE.md`、`topics/15.1-ALTER-TABLESPACE.md`、`topics/15.1-DROP-TABLESPACE.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**16 行**）
- 交接：`breadth-work/handoff/e06r1.md`

## 计数与校验边界

16 分支：13 observed、3 candidate（ALTER B2/B4/B5）；无绑定；`step-map` 4 run/90 关联（84 个不同步骤）；scope 按 `run#seq(conn) errno=…; rows=…` 给出实际值；`audit_refs.py` 复核 **exit 0、无 inspect 项**。

## 六组修正逐项结果

1. **ALTER B3 加密错引**：只保留历史 **N**（空空间改名后 ALTER 得 3185）；Y 仅目录分支形式、无实测、不得推定；CREATE 的 N 成功/Y 3185 与 ALTER 的 N 3185 分属不同语句；本批不设计加密/密钥新操作；B2/B4/B5 仍为无步骤候选，仅前提/缺口/版本。
2. **CREATE B1/B2 与 ALTER B6**：先写默认引擎/页大小假设；B1 `FILE_BLOCK_SIZE=8192` 对象成功，`PAGE_SIZE` 等为实例观察（8192 是输入 FILE_BLOCK_SIZE，不是返回页大小），先读已有列/对象再读 `FILE_BLOCK_SIZE` 得 1054（读不存在列，不是前句 CREATE 失败）；B2 JSON 正反组明确含 `e06_ts_ea`/`e06_ts_ea2`（合法成功/`not json` 3980），AUTOEXTEND 建成/对象可查/`SELECT AUTOEXTEND_SIZE` 1054 不证明实际增长；B6 3185 限当时环境，不承诺文件大小恒定；8.0.22 观察与 8.0.23 生效说明分开，不笼统称语法不支持。
3. **CREATE B5 普通表分支**：补普通表生命周期组：建 e06_ts_life + `e06db.e06_tlife` + 行 (1)，JOIN 归属；DROP 3120 后空间/归属/原行均在；只删表，再核空间仍在后 DROP 成功、计数 0、重复删除 3510；NDB 选项仅历史/缺口；`#35` 仅 SPACE_TYPE 不证明确切 SPACE。B4 先核实际 64/65 字面量、`e06_ts_dup` 与两文件名、`e06_long.ibd`/`e06_long2.ibd` 等；B6 精确读回、反引号标识符不写反斜杠。
4. **ALTER B1 有表改名**：独立组先建 e06_ts3 与 `e06db.e06_t3` + 行；变更前后用 `INNODB_TABLES AS t JOIN INNODB_TABLESPACES AS s ON s.SPACE=t.SPACE WHERE t.NAME='e06db/e06_t3'` 核归属；记录 SPACE；成功则归属仍 e06db/e06_t3（新空间名）、旧名 0/新名 1、行 (1)；失败则原 e06_ts3/表/行保持；成功/失败分别判定，按归属清理本组对象。
5. **DROP B1/B2/B4**：B1 含**有行**与**空表**两组：3120 后空间/归属/行（2 行或 COUNT 0）均在；删表后先核空间仍在再 DROP、计数 0、重复 3510；去除无 FROM 的 COUNT，给完整读回。B2 跨库组只移除本组表（e06db2 空测试库已存在，不删库），先建空间/表/行，失败后查跨库归属和有序行，删表后先查空间仍在再删空间。B4 精确预检 e06_missing、E06_TS4/e06_ts4、e06_ts5/e06_ts6 与文件，冲突即停组；缺失/大小写 3510（原对象仍在）/多名称 1064；**引擎不匹配的 3642 不在本批证据，仅历史**，不给普通空空间确定错误码；系统/UNDO 仅历史。
6. **历史与新例分离**：`next_check` 无历史 SQL/步骤号；B3 UNDO/系统仅前提/缺口；`#28`（ts1 已不存在）、`#33`（普通 DROP 对 UNDO）、`#34/#35`（主错误 1529 与附加 3120）仅历史；所有普通独立组目标后先诊断，再读元数据/行；依赖异常停组；README/主题/index/branches/交接一致。

## 旧阅读页矛盾记录（不改阅读版，供审查方修订）

- **CREATE 旧页** `docs/sql-8022/ddl/15.1-CREATE-TABLESPACE.md`：一处称 8.0.22 `AUTOEXTEND_SIZE` “被忽略”，另一处/表格称 8.0.23 起生效、8.0.22 语法可接受但无元数据列；本批按 8.0.22 观察（可接受、对象可查、`SELECT AUTOEXTEND_SIZE` 1054）表述，记录矛盾。
- **ALTER 旧页** `docs/sql-8022/ddl/15.1-ALTER-TABLESPACE.md`：称 `AUTOEXTEND_SIZE` “8.0.23 引入，8.0.22 不支持/排除”，与 CREATE 旧页“8.0.22 可接受但被忽略”不一致；且 B3 形式写 `ENCRYPTION='Y'`，但历史仅 `ENCRYPTION='N'` 得 3185。本批将 Y 仅作目录形式、不推定，记录矛盾供审查方修订，不修改阅读版。

## 跨主题对照（生命周期、引擎与版本、错误后状态）

| 对照点 | E06R1 表空间 DDL | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 生命周期 | CREATE B1 文件/块大小/引擎；B2 AUTOEXTEND/JSON；B4 重名/前缀/64-65 名称；B5 普通表生命周期（空间/表/行/3120/删表/删空间/重复 3510）；B6 反引号精确；ALTER B1 空空间/有表改名 JOIN 归属；DROP B1 有行与空表两组 3120→删表→成功→重复 3510；B2 跨库只删本组表；B4 缺失/大小写/多名称 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：对象创建/ALTER/DROP、缺失/IF EXISTS、依赖；[E05R1 SRS DDL](../../docs/sql-8022/core/e05r1/README.md)：实例级对象生命周期/引用阻止删除；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务 | 隔离实例、默认库 e06db；先核对象/文件/限定表未占用（异常停组）；每组新建/读回/只清本组对象；不删系统/UNDO/共享/已有；不写删库新例；不写机器路径/文件操作 |
| 引擎与版本 | CREATE B1 InnoDB 成功；读已有列/对象后读不存在列 1054；B2 AUTOEXTEND 建成/对象可查/同名列 1054（不证增长）、JSON 合法/3980；B5 NDB 仅历史；ALTER B6 3185 限当时环境、不判断生效/不支持；8.0.22 与 8.0.23 说明分开；旧阅读页矛盾另记 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断、版本边界；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：创建/调用阶段分开；[E05R1](../../docs/sql-8022/core/e05r1/README.md)：SQL 形式/对象/元数据分开 | 一次只改一因素；对象与元数据列分开；1054/3121/3980/3185/1286 各归因；加密/密钥/UNDO/NDB/特殊引擎仅历史/前提；不写路径/文件操作；清理本组对象 |
| 错误后状态 | DROP B1 3120 后空间/归属/`COUNT(*)` 2 或 0/有序行均在；删表后先核空间仍在再删；B2 跨库 3120 后空间/归属/行 (3) 在，只删表后空间仍 1 行；B4 大小写 3510 后原对象仍在/重复 3510/多名称 1064；ALTER B1 有表成功/失败分别判定；B6 3185 后对象/已存在列观察记录但不承诺文件大小恒定；B3 仅历史 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：失败/回滚后状态与行；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时点/错误后读回；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码与读值分开 | 目标后先取诊断，再读对象/表/行/精确 I_S 名称/COUNT；不据错误码推断对象消失；不删系统/UNDO；只清本组；不写真实路径/账号 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E06/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E06/audit_refs.py breadth-work/e06r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/check.py E06R1
```

- `shasum`：E06 原件 **7/7 OK**，exit 0。
- `audit_refs.py`：**exit 0，无 inspect 项**；16 branches、90 references、84 distinct steps、4 runs、0 bindings。
- `check.py E06R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E06R1", "topics": 3, "branches": 16, "links": 49, "status": "structure_only", "files": 7, "evidence": {"observed": 13, "candidate": 3}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未执行数据文件/受限操作；新例为未验设计；13 observed/3 candidate 原级保留；无绑定。
- 不删除/覆盖已有/系统/UNDO/共享对象；不写删库新例；不写机器路径/文件操作；加密/密钥/UNDO/NDB/特殊引擎仅历史/前提/缺口；不证明实际生效/扩展步长/NDB 语义；B1 有表改名成功/失败分别判定；不复制手册；未提交推送；只新增 `breadth-work/e06r1/` 与 `handoff/e06r1.md`。
