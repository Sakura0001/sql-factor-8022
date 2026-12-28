# MySQL 8.0.22 事件 DDL：CREATE、ALTER、DROP EVENT（E04）

**任务标记**　`SQL8022-CORE-E04-c1fc17cc878c`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E04 预检](../../reviews/breadth-8022/core-loop/E04/precheck.md) · [本批交接](../handoff/e04.md)

本批按 dispatch 只做 **3 主题 21 分支**：`CREATE EVENT`（8）、`ALTER EVENT`（7）、`DROP EVENT`（6）。**仅静态文档；未运行 SQL/数据库、未启用/未修改调度器、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e04/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-EVENT.md`、`topics/15.1-ALTER-EVENT.md`、`topics/15.1-DROP-EVENT.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**21 行**）
- 交接：`breadth-work/handoff/e04.md`

## 计数与证据

21 分支：**5 behavior、15 observed、1 candidate**（DROP EVENT B3 调度器开启时删除仅候选）；`criteria_steps` 照录 W00；`step-map` 9 run/165 关联：126 观察、39 绑定（12 行集、13 纯错误、14 仅成功）；`criterion.expect_errno` 与 `criterion.expect_rows` 同时存在时两者保留；仅 criteria 标绑定；历史只在 scope/历史表；定义者字段脱敏（原账号不抄）。

## 新例边界（全批）

- **仅假设既有 `event_scheduler=OFF`**（只读假设；不启用、不修改全局/权限/系统时间；不做 SLEEP 等触发）。区分 `SHOW CREATE EVENT`、`information_schema.EVENTS` 的 STATUS、全局调度器状态、实际运行与日志副作用；**禁止据元数据声称已执行**。
- 固定未来时点/会话时区/时间基准；独立空测试库 e04db 中新对象；定义者只 `CURRENT_USER`/脱敏；只清理本轮自建事件/表/库对象；不写真实账号/路径/凭据；受限项只留边界。

## 跨主题对照（创建、改名、删除的独立状态）

以已核阅读版为边界；各对照均**独立初态/新对象名**，不共享状态或值：

| 对照点 | E04 事件 DDL | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 创建（CREATE） | CREATE B1–B3 元数据（ONE TIME/RECURRING/STARTS/ENDS/ON COMPLETION/ENABLE/DISABLE/COMMENT）；B4 过去一次计数 0、重名/大小写 1537、缺子句 1064、非法间隔/表达式 1235、名称 1059；B5 缺表定义创建成功但 log_t=0/事件数 2；B8 ENDS 早于 STARTS 按原观察 1543 | [E01R1 CREATE PROCEDURE/FUNCTION](../../docs/sql-8022/core/e01r1/README.md)：创建/调用/读值分开、缺表创建成功→调用 1146；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：CREATE/SHOW 元数据 | 独立库 e04db、调度器 OFF；每次新建事件/表；读 I_S.EVENTS/SHOW CREATE/日志；不据元数据称执行；清理事件/表/库对象 |
| 改名/改状态（ALTER） | ALTER B1 DISABLE 后 STATUS 变、其他属性保持；B2 重排 ONE TIME/EXECUTE_AT；B3 RENAME 旧名消失/新名在/同名 1551/跨库；B4 缺对象 1539、缺子句 1064（不推导复合间隔）；B5 周期/DISABLE/COMMENT/DO 同时改后元数据；B6 嵌套 DDL 仅存定义不执行 | [E01R1 ALTER PROCEDURE/FUNCTION](../../docs/sql-8022/core/e01r1/README.md)：仅改特征/改体负例/缺失、失败后旧定义；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：事务状态与隐式提交；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时序 | 独立库 e04db/d2、调度器 OFF；先建对象再改；前后 I_S.EVENTS 对照；缺对象 1539 不推出有效对象行为；不启用调度器；清理 |
| 删除（DROP） | DROP B1 ENABLED/DISABLED 与 OFF；B2 IF EXISTS 成功+Note；B4 限定名缺失 1539/有对象成功；B5 两状态行值/删除后剩余/COUNT 0/调度器仍 OFF；B6 缺失/IF EXISTS/限定名/同名表（表不被删）/q/qe 计数 0；B3 调度器开启仅候选 | [E01R1 DROP PROCEDURE/FUNCTION](../../docs/sql-8022/core/e01r1/README.md)：存在/缺失/IF EXISTS/同名类别/视图依赖；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：事务与 DDL 隐式提交；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断/警告 | 独立库 e04db/d2、调度器 OFF；建 e1/e2/同名表 t；读 I_S.EVENTS/COUNT/调度器；IF EXISTS 成功不声称 Note（仅已观察组）；同名表不被删；清理 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 三主题核对要点

1. **CREATE EVENT（8 分支）**：B4/B5 behavior（criteria 绑定），B1–B3/B6–B8 observed。B4 #29 仅绑计数 0（过去一次事件不保留）；#25/#42 重名/大小写 1537；#32–33 缺 SCHEDULE/DO 1064；#34/#38/#39 非法间隔/函数/子查询 1235；#41 名称过长 1059（不套 COMMENT）。B5 定义者脱敏、缺表定义创建成功、I_S 两行 ENABLED、log_t=0、事件数 2；不启用调度器、不据元数据称执行。B6 会话时区固定事件 TIME_ZONE、同一 UTC 时刻比较；B7 COMMENT 64 成功/65 独立记录（不套 1059）；B8 ENDS 早于 STARTS 按原观察 1543。
2. **ALTER EVENT（7 分支）**：B4 仅缺对象 #6–7 绑定 1539（#8 缺子句 1064 观察），不推导有效对象上复合间隔；B1 DISABLE 保持其他条件；B2 重排 ONE TIME；B3 RENAME 同名 1551/跨库；B5 周期/DISABLE/COMMENT/DO 同时改；B6 嵌套 DDL 仅存定义不执行；B7 ENDS 早于 STARTS 按原观察，对照成功；前后 I_S.EVENTS 与旧对象状态逐项。
3. **DROP EVENT（6 分支）**：B5/B6 behavior（criteria 绑定；B5 10 项/B6 13 项）；B1/B2/B4 observed；B3 candidate。B5 保留 #2/#7/#9/#11/#12 成功码与行值（e1 ENABLED/e2 DISABLED、删 e1 剩 e2、删 e2 COUNT 0、调度器仍 OFF）；B6 保留 #21/#24/#25 成功与行值，缺失/限定缺失 1539、同名表 t 不被删、q/qe 删除计数 0；B2 IF EXISTS 成功+Note（独立组）；B3 仅候选、不设计开关。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E04
```

```json
{"batch": "E04", "topics": 3, "branches": 21, "links": 44, "status": "structure_only", "files": 7, "evidence": {"observed": 15, "candidate": 1, "behavior": 5, "with_rows": 4, "error_no_rows": 1}}
```

`check.py` exit **0**；3 ID、21 分支、citation/criteria、nodes/sections、44 本地链接全部通过；证据分类与预检一致（5 behavior / 15 observed / 1 candidate；4 行集、1 错误无行集）。

## 遗留

- 未运行数据库/未启用调度器/未改权限/全局/系统时间；新例为未验设计；observed/candidate 原级保留。
- 实际触发/调度器开启/并发/权限/跨库仅既有前提与边界；B3 仅候选；不据元数据声称执行；定义者脱敏；不复制手册；未提交推送；只新增 `breadth-work/e04/` 与 `handoff/e04.md`。
