# MySQL 8.0.22 空间参考系 DDL：CREATE、DROP SPATIAL REFERENCE SYSTEM（E05）

**任务标记**　`SQL8022-CORE-E05-b3398c44c9c9`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E05 预检](../../reviews/breadth-8022/core-loop/E05/precheck.md) · [本批交接](../handoff/e05.md)

本批按 dispatch 只做 **2 主题 11 分支**：`CREATE SPATIAL REFERENCE SYSTEM`（7）、`DROP SPATIAL REFERENCE SYSTEM`（4）。**仅静态文档；未运行 SQL/数据库、未执行空间/受限操作、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e05/`）

- `README.md`
- 2 主题：`topics/15.1-CREATE-SPATIAL-REFERENCE-SYSTEM.md`、`topics/15.1-DROP-SPATIAL-REFERENCE-SYSTEM.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**11 行**）
- 交接：`breadth-work/handoff/e05.md`

## 计数与证据

11 分支：**3 behavior、8 observed**（CREATE B2/B3/B5；其余 observed；无 candidate/restricted）；`criteria_steps` 照录 W00；`step-map` 6 run/111 关联：101 观察、10 绑定（5 行集、3 纯错误、2 仅成功）；`criterion.expect_errno` 与 `expect_rows` 同时存在时两者保留；仅 criteria 标绑定；历史只在 scope/历史表；`B` 与 `R2/ddl` 同名文件按完整 run 路径区分。

## 新例边界（全批）

- **仅独立一次性空实例**；新 SRID 仅用假设已核实空闲且非保留的自建值（设计用 `200001–200033`、`200099`）；**若任一已占用则停该组**；不设计删除或覆盖既有/内置/保留对象（历史 4120、4326、0、100、4294967295 等仅历史范围）。
- 权限只列前提、不改权限/全局；不把清理测试库视为已清 SRS；SRS 属实例级；每组仅清理假设新建的依赖表/列与自建 SRS（先删列/表解除依赖）；不写真实路径/账号；定义者脱敏。
- 区分 SQL 形式、对象名称、WKT 内部名称、定义规范化；B7 长字符串用严格生成规则描述，不把伪 SQL 写为有效语句。

## 跨主题对照（生命周期、列引用与几何类型、诊断时点）

| 对照点 | E05 SRS DDL | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 生命周期（创建/替换/删除） | CREATE B1 最小形式/名称与 WKT 内部名；B2 重名 3712、IF NOT EXISTS 警告+原定义保持、OR REPLACE 改名；B3 已引用列时仅改名成功、改定义 3716、未引用 ID 200004 可替换、DROP 引用列 3716；DROP B1/B2 引用列 3716→删列后成功；B3 0/越界/缺失/字符串/IF EXISTS+警告（3548/3519/3714/1690/1064，4326 3715 仅历史）；B4 真实列名与依赖 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：创建/ALTER/DROP 对象状态、缺失/IF EXISTS、依赖（视图）边界；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：对象元数据/诊断 | 独立空实例，仅自建 200001–200003/200099；先查不存在（已占用停组）；每组新建/清理本组对象；SRS 实例级、不把清库当清 SRS；不操作历史/内置/保留对象 |
| 列引用与几何类型 | CREATE B6 自定义 200001/200002 + `geo_e05`：ST_GeomFromText(...,200001) 成功、读回 (1,POINT(1 1),200001)，200002 不匹配 3643、既有行不变；B3/DROP B1/B2 列引用阻止 DROP（3716）、删列后成功；DROP B4 ST_GEOMETRY_COLUMNS 真实列 `(TABLE_SCHEMA,TABLE_NAME,COLUMN_NAME,SRS_ID)` 与 ST_SPATIAL_REFERENCE_SYSTEMS 列名 | [E01R1 CALL B5](../../docs/sql-8022/core/e01r1/README.md)：行值/成功码分开；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：写/回滚/依赖；[E02R1](../../docs/sql-8022/core/e02r1/README.md)：行读回/列值 | 独立自建 SRS+表；插入/读 ST_AsText/ST_SRID、I_S 列引用；列引用在→3716，删列→计数 0；不改变既有行；只清理本组表/列/SRS |
| 诊断时点 | 每个目标后紧接 SHOW WARNINGS：IF NOT EXISTS 200001 的警告+原定义保持；B5 各属性负例（3708/3709/3710/3718/3517/3711/1062/1525）分组独立；DROP B3 `IF EXISTS 200099` Warning 3519 与普通缺失 3548 分开；0 的 3714 与越界 1690 分开；4326 的 3715 仅历史 | [M2R1 SHOW WARNINGS](../../docs/sql-8022/core/m2r1/README.md)：每组重触发、上限/总数、工具附加区分；[E01R1 CALL](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值/行/诊断分开；[E02R1](../../docs/sql-8022/core/e02r1/README.md)：错误/警告分开 | 每组独立初态/单因素；先读响应→同连接 SHOW WARNINGS→读 I_S/行/计数；错误无结果集；不把警告当成功；失败后确认对象/行不变；清理本组对象 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 两主题核对要点

1. **CREATE SRS（7 分支）**
   - B2（criteria）：重名 3712；IF NOT EXISTS 成功、警告、原定义/名称保持；OR REPLACE 改名读回 `e05 replaced`；语义仅本组 200001。历史绑定 `test srs 100000`/`replaced srs` 保留在 scope。
   - B3（criteria 7 项）：`200001` 被 `geo_e05` 引用；仅改名称（定义同）成功、列引用仍 `(geo_e05,g,200001)`；改定义 3716、原定义/名称/列引用不变；未引用 `200004` 替换成功；`DROP 200001` 3716；区分列引用名称变更与定义变更。
   - B5（criteria #18 仅缺 NAME 3708）：新设计逐句给 3708（缺 NAME/缺 DEF）、3709（重复 NAME）、3710（空/首尾空白）、3718（81 字符名称）、3517（非法 WKT）、3711（空 ORG）、1062（重复 ORG/ID）、1525（换行），失败后确认无残留。
   - B1 最小形式/对象名与 WKT 内部名；B4 0→3714、4294967296→1690、-1→1064，不新占用保留/内置；B6 几何列匹配 200001/不匹配 200002 3643、行值读回；B7 4096/4097 与 256/257 生成规则（不写伪 SQL）。
2. **DROP SRS（4 分支，全 observed）**
   - B1 自建 200001+表列：普通/IF EXISTS 均 3716、计数 1；删列后删除成功、计数 0；历史 C 的 100000 结果保留在 scope。
   - B2 历史 4120 与自建 200002 分开（不新删 4120）；列引用 3716→删列后成功。
   - B3 只按历史：0/IF EXISTS 0 3714、4294967296 1690、负数/字符串 1064、缺失 3548、IF EXISTS 成功+Warning 3519、4326 3715 仅历史；新设计仅不存在的自由 ID 200099 与失败边界，不新删内置/保留。
   - B4 真实列名：`ST_SPATIAL_REFERENCE_SYSTEMS(SRS_ID,SRS_NAME,ORGANIZATION,ORGANIZATION_COORDSYS_ID,DEFINITION,DESCRIPTION)` 与 `ST_GEOMETRY_COLUMNS(TABLE_SCHEMA,TABLE_NAME,COLUMN_NAME,SRS_ID)`；自建 200003 表列读回/依赖。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E05
```

```json
{"batch": "E05", "topics": 2, "branches": 11, "links": 36, "status": "structure_only", "files": 6, "evidence": {"observed": 8, "behavior": 3, "with_rows": 2, "error_no_rows": 1}}
```

`check.py` exit **0**；2 ID、11 分支、citation/criteria、nodes/sections、36 本地链接全部通过；证据分类与预检一致（3 behavior / 8 observed；2 行集、1 错误无行集）。

## 遗留

- 未运行数据库/未执行空间/受限操作；新例为未验设计；observed 原级保留；历史 4120/4326/0 等仅历史。
- 不删除/覆盖既有/内置/保留 SRS；不把清库当清 SRS；权限只前提；B7 长串按生成规则；不写伪 SQL/真实路径/账号；不复制手册；未提交推送；只新增 `breadth-work/e05/` 与 `handoff/e05.md`。
