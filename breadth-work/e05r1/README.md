# MySQL 8.0.22 空间参考系 DDL：CREATE、DROP SPATIAL REFERENCE SYSTEM（E05R1 完整返修）

**任务标记**　`SQL8022-CORE-E05R1-4975cd62c4e1`（E05 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E05 预检](../../reviews/breadth-8022/core-loop/E05/precheck.md) · [E05 首轮复核/六组返修](../../reviews/breadth-8022/core-loop/E05/assessment.md) · [本批交接](../handoff/e05r1.md)

本目录是 **E05 完整返修（E05R1）**：2 主题、11 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq、绑定/观察与实际值）；`next_check` 只写独立设计；仅 criteria 标绑定；保留 3 behavior/8 observed 原级；定义者脱敏。**仅静态文档；未运行 SQL/数据库、未执行空间/受限操作、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e05/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e05r1/`）

- `README.md`
- 2 主题：`topics/15.1-CREATE-SPATIAL-REFERENCE-SYSTEM.md`、`topics/15.1-DROP-SPATIAL-REFERENCE-SYSTEM.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**11 行**）
- 交接：`breadth-work/handoff/e05r1.md`

## 计数与校验边界

11 分支：3 behavior、8 observed；`criteria_steps` 照录 W00；`step-map` 6 run/111 关联：101 观察、10 绑定（5 行集、3 纯错误、2 仅成功）；`errno`/`rows` 同时存在时两者保留；仅 criteria 标绑定；历史只在 scope/历史表；`B` 与 `R2/ddl` 同名文件按完整 run 路径区分。

- `audit_refs.py`：**exit 0，无 inspect 项**（无 history_in_next、missing_full_scope_path、administrative_action、short_sql、local_identity、unknown_expectation；无对 0/4120/4326/越界对象的 next 操作）。
- `inspect_examples.py`：**exit 0**——11 分支 next_check 中所有 WKT 均 ≥2 轴（`review <2 axes 0`）；next 中 CREATE/DROP/OR REPLACE 目标全在 200001–200099；B3 含 `INSERT INTO` 且含交换轴序（EAST 在 NORTH 前）；B5 的 LF 不在 NAME 内。

## 共同前提（影响两主题）

- 仅独立一次性空实例；默认测试库 d；本组使用的 SRID（200001–200033/200099）假设已核实**空闲且非保留**；先核 SRID、SRS_NAME 及使用的组织标识组合未占用；**任一异常即停组**；先普通建成并读回成功才进入下一步；每组独立重置、只清理本组已建对象。
- **所有正例/非 WKT 负例使用完整双轴 WKT**：`GEOGCS["E05 SRS One",DATUM["WGS 1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.017453292519943278],AXIS["Lat",NORTH],AXIS["Lon",EAST]]`（WKT2 内部名 `E05 SRS Two`；交换轴序版 `AXIS["Lon",EAST],AXIS["Lat",NORTH]`；LF 版在合法双轴定义内插入 LF）；无轴仅作 3517 负例；语法图用 `text`，与完整示例/历史摘录分开。
- 历史 0/保留区间/负数/越界/100/4120/4326/4294967295 等仅历史范围，新例不执行；不删除/覆盖既有或内置对象；不把清库当清 SRS；权限只前提；B7 长串用生成规则并核输入长度、不用规范化输出反推输入。

## 六组修正逐项结果

1. **共同前提/双轴 WKT**：全部正例与非 WKT 负例改自编完整双轴 GEOGCS；无轴另列 3517；语法图改 `text`；先核 SRID/名称/组织组合未占用并普通建成读回后再进下一步；异常停组；每组独立重置/只清本组对象。
2. **CREATE B1/B2**：同 SRID 冲突 3712 与不同 SRID 同名 1062 分列；B #7–11 仅 #9/#11 绑定名称，IF NOT EXISTS 诊断另核（不写已绑定）；原始/替换后名称与定义对照，失败及忽略后读回；`CREATE OR REPLACE ... IF NOT EXISTS` 互斥 1064 独立语法对照（历史 #44 仅观察）；规范化输出与输入长度分开，不预设逐字相同。
3. **CREATE B3**：先建 200001/200004 两对象；200001 建 `geo_e05` 引用列并插入非对称点 `POINT(1 2)`；**仅改 SQL 名**（定义/轴不变）成功，核名称/定义/列引用/行 ST_SRID/ST_AsText；**单独交换两个 AXIS**（保持其余）预期 3716（仅单因素待验 3716）；未引用 200004 先普通创建再替换；`DROP 200001` 因列引用 3716；#8/#9/#11 的行集与 errno、#10 仅成功、#12 删除失败均保留在 scope。
4. **CREATE B4/B5**：历史 0/保留值/负数/越界在 scope/历史表讲明原输入与结果；新组 B4 只用空闲非保留 200005–200007 做正常数值与非法 WKT 对照；B5 缺 NAME 3708（仅 #18 绑定）与缺 DEF 3708（观察）分列；重复名称 1062 与重复组织组合 1062 各先建占用对象并保留到第二次 CREATE 完成；80/81 名称、2048/2049 DESCRIPTION 边界；LF 改在**合法双轴 DEFINITION** 内（1525）与无 LF 对照；NAME 换行不指定同一错误。
5. **CREATE B6/B7**：先确认 200001/200002 存在；匹配/错配用同一点 `POINT(1 1)`，第二次写后按 id 读回仅有 id=1、无新增、既有行不变；B7 基串 WKT1 长 **L=173**，DEFINITION 追加 3923/3924 个 ASCII 空格得 4096/4097（4097→3718），核输入字符与字节长；ORGANIZATION 用恰好 256/257 个 `o`（同短定义、IDENTIFIED BY 1），256 成功/257→3718；不用规范化结果反推输入。
6. **DROP B1–B4**：历史 0/4326/越界/负数/保留只历史，新例目标全在 200001–200099；B3 仅对核实不存在的非保留 200099 写缺失 3548、IF EXISTS+Warning 3519、字符串 1064，并立即 SHOW WARNINGS；B1/B2/B4 核普通与 IF EXISTS 各自失败后的对象、列、存量行，删列后专属列引用计数 0、表行保留，再删本组对象计数 0；历史 C/drop-srs-custom 与 C/drop-srs-column-dependency 证据差异保留（4120 不新删）；全部 observed 不提升。

## 跨主题对照（生命周期、列引用与几何类型、诊断时点）

| 对照点 | E05R1 SRS DDL | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 生命周期（创建/替换/删除） | CREATE B1 完整双轴最小形式/对象名 vs WKT 内部名；B2 3712/1062/IF NOT EXISTS 警告/OR REPLACE/互斥 1064；B3 先建两对象、仅改名成功、单换 AXIS 3716、先建后替换、DROP 引用 3716；B4 新组只用 200005–200007（历史 0/保留/负数/越界仅历史）；DROP B1/B2 引用列 3716→删列后成功；B3 仅 200099 的 3548/3519/1064；B4 真实列名与依赖 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：创建/ALTER/DROP 对象状态、缺失/IF EXISTS、依赖（视图）；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：对象元数据/诊断 | 独立空实例、默认库 d；仅自建 200001–200033/200099；先核未占用（异常停组）；每组新建/清理本组对象；SRS 实例级、不把清库当清 SRS；不操作历史/内置/保留对象 |
| 列引用与几何类型 | CREATE B3 行 `(1,POINT(1 2),200001)`、仅改名后不变、轴序交换 3716 后不变；CREATE B6 同一点 `POINT(1 1)`：200001 成功、200002 3643、仅 id=1、无新增；DROP B1/B2/B4 普通/IF EXISTS 失败后列引用 1、存量行不变；删列后列引用 0、表行保留；B4 ST_GEOMETRY_COLUMNS 真实列 `(TABLE_SCHEMA,TABLE_NAME,COLUMN_NAME,SRS_ID)` 与 ST_SPATIAL_REFERENCE_SYSTEMS 列名 | [E01R1 CALL B5](../../docs/sql-8022/core/e01r1/README.md)：行值/成功码分开；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：写/回滚/依赖；[E02R1](../../docs/sql-8022/core/e02r1/README.md)：行读回/列值 | 独立自建 SRS+表+行；插入/读 ST_AsText/ST_SRID、I_S 列引用；列引用在→3716、删列→计数 0；不改变既有行；只清理本组表/列/SRS |
| 诊断时点 | 每个目标后紧接 SHOW WARNINGS：IF NOT EXISTS 警告+原定义保持；B3 仅改名成功/轴序 3716 单因素待验；B5 属性/重复/边界/LF 分组独立；DROP B3 普通缺失 3548、IF EXISTS Warning 3519、字符串 1064 分开；历史 0 的 3714/4326 的 3715/越界 1690 仅历史 | [M2R1 SHOW WARNINGS](../../docs/sql-8022/core/m2r1/README.md)：每组重触发、上限/总数、工具附加区分；[E01R1 CALL](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值/行/诊断分开；[E02R1](../../docs/sql-8022/core/e02r1/README.md)：错误/警告分开 | 每组独立初态/单因素；先读响应→同连接 SHOW WARNINGS→读 I_S/列/行/计数；错误无结果集；不把警告当成功；失败后确认对象/列/行不变；清理本组对象 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E05/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E05/audit_refs.py breadth-work/e05r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/E05/inspect_examples.py breadth-work/e05r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/check.py E05R1
```

- `shasum`：E05 原件 **6/6 OK**，exit 0。
- `audit_refs.py`：**exit 0**，无 `inspect` 项；references 101 / rows 5 / error 3 / success 2。
- `inspect_examples.py`：**exit 0**；所有 next 中 WKT 均 ≥2 轴、目标在 200001–200099、B3 INSERT/轴序交换为真、B5 LF 不在 NAME。
- `check.py E05R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E05R1", "topics": 2, "branches": 11, "links": 41, "status": "structure_only", "files": 6, "evidence": {"observed": 8, "behavior": 3, "with_rows": 2, "error_no_rows": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未执行空间/受限操作；新例为未验设计；observed 原级保留；历史 0/保留/负数/越界/100/4120/4326 等仅历史。
- 不删除/覆盖既有/内置/保留 SRS；不把清库当清 SRS；权限只前提；B3 轴序改变 3716 仅单因素待验；B7 长串按生成规则；不写伪 SQL/真实路径/账号；不复制手册；未提交推送；只新增 `breadth-work/e05r1/` 与 `handoff/e05r1.md`。
