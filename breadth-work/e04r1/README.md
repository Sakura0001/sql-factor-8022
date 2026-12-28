# MySQL 8.0.22 事件 DDL：CREATE、ALTER、DROP EVENT（E04R1 完整返修）

**任务标记**　`SQL8022-CORE-E04R1-2a0831d6cd9d`（E04 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E04 预检](../../reviews/breadth-8022/core-loop/E04/precheck.md) · [E04 首轮复核/七组返修](../../reviews/breadth-8022/core-loop/E04/assessment.md) · [本批交接](../handoff/e04r1.md)

本目录是 **E04 完整返修（E04R1）**：3 主题、21 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq、绑定/观察与实际值）；`next_check` 只写独立设计；仅 criteria 标绑定；保留 5 behavior/15 observed/1 candidate 原级；定义者字段脱敏。**仅静态文档；未运行 SQL/数据库、未启用/未修改调度器、未改权限/全局/系统时间、未改旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e04/` 未改（`delivery.sha256` 7/7 OK）。

## 交付（仅 `breadth-work/e04r1/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-EVENT.md`、`topics/15.1-ALTER-EVENT.md`、`topics/15.1-DROP-EVENT.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**21 行**）
- 交接：`breadth-work/handoff/e04r1.md`

## 计数与校验边界

21 分支：5 behavior、15 observed、1 candidate（DROP B3）；`criteria_steps` 照录 W00；`step-map` 9 run/165 关联：126 观察、39 绑定（12 行集、13 纯错误、14 仅成功）；同时含 errno/rows 的绑定两者保留；定义者脱敏；`audit_refs.py` 复核 **exit 0、无 inspect 项**（无 history_in_next、missing_full_scope_path、administrative_action、short_sql、local_identity、unknown_expectation）。

## 七组修正逐项结果

1. **CREATE B4 过去/重名**：过去默认组 `e_past` 观察 1588、绑定计数 0；PRESERVE 组 `e_past2` 观察 1544、I_S 得 PRESERVE/DISABLED；重名组先建未来 e_min 并查 1 行，再做同名/大小写变体各 1537；IF NOT EXISTS 成功、诊断与旧定义保持另组；每组重置，不再“先计数 0 又首次 1537”。
2. **CREATE B4 调度表达式**：保留原依赖——先 `CREATE FUNCTION f_now() ... RETURN NOW();`，`AT f_now()` 预期 1235；`AT (SELECT NOW() FROM log_t)` 预期 1235；MICROSECOND 1235；缺 SCHEDULE/DO 1064；`AT (SELECT NOW())` 无 CREATE 直接证据仅新候选待核（不套 ALTER 成功经验）；64 字符名称成功、65 字符名称 1059；与注释边界分开。
3. **CREATE B5–B8**：仅既有 OFF；e_def/e_badtbl 均 ENABLED，I_S 两条元数据、log_t 0、事件数 2，不证明实际触发；B6 两会话 `+08:00`/`+00:00` 以共同未来基准 2028-06-01 12:00:00 UTC 建不同名 e_tz8/e_tz0，读 EXECUTE_AT/TIME_ZONE 分别为 20:00:00/+08:00、12:00:00/+00:00，恢复会话；B7 注释字面量确为 64、65 字符，两条均成功，CHAR_LENGTH(EVENT_COMMENT) 为 64、65；B8 1543 仅 CREATE 显式 STARTS/ENDS 条件，对照成功。
4. **ALTER B1–B6**：每组给独立建表+CREATE EVENT 或公共初态；B2 独立建 ENABLED e1（不沿用 B1 已禁用对象），改一次未来后仍 ENABLED；B3 名称冲突（预期 1537，不套 1551）、同名 1551、跨库改名三组分列并复查旧名/定义/状态，限定 e04db/d2；B4 1539 仅缺对象，缺子句 1064 另建 d2.e2；B5/B6 明确原定义、变更后定义/状态，嵌套文本仅保存不执行；引用 log_t 组先建表记初态。
5. **ALTER B7**：历史 C2 #29 为 ON 仅历史解释（#30 建 EVERY 1 DAY、#31 改 EVERY 2 HOUR STARTS+1 HOUR ENDS+1 DAY DISABLE 成功；#32–37 保留/状态/注释/改名/主体；#38 缺对象 1539）。新例预设 OFF，分组：改周期/START/ENDS/DISABLE 成功读回；ON COMPLETION PRESERVE/ENABLE/COMMENT/DO 成功；RENAME 旧无新在；缺对象 1539；逆序时间仅新候选待核，不把 CREATE 1543 称 ALTER 观察。
6. **DROP**：B1/B5 区分事件状态与全局 OFF，R4 #2/#7/#9/#11/#12/#21/#24/#25 双判据保持；B2 普通缺失 1539 与 IF EXISTS 成功+Note 1305 分开（Note 仅 C 观察组）；B6 #20 实际为 `DROP EVENT IF EXISTS q`，普通 `DROP EVENT q` 另立新变体；预置同名表 t 一行，`DROP EVENT t` 失败后 `SELECT a FROM t` 读回 7；限定名/同名表命名空间核验；B3 仅候选不开关调度器。
7. **整批一致性**：README/3 主题/branches/index/交接同步；历史完整 run/conn/seq 在 scope/历史表；next_check 无步骤号/占位值/“按实际”/真实账号；每组初态/单因素/诊断时点/具体读回/仅本组清理；仅假设调度器 OFF，不启用/不改全局/权限/系统时间；定义者脱敏。

## 跨主题对照（创建、改名、删除独立状态）

| 对照点 | E04R1 事件 DDL | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 创建 | CREATE B1–B3 元数据；B4 过去默认 1588/计数 0、PRESERVE 1544/DISABLED、重名 1537、缺子句 1064、f_now/带表子查询/MICROSECOND 1235、`(SELECT NOW())` 仅候选、名称 1059；B5 缺表定义成功但 log 0/事件 2；B6 同一 UTC 两时区；B7 注释 64/65 均成功；B8 1543 仅 CREATE | [E01R1 创建例程](../../docs/sql-8022/core/e01r1/README.md)：创建/调用/读值分开、缺表创建成功→调用 1146；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断 | 独立库 e04db、调度器 OFF、每组新建并记录初值；读 I_S.EVENTS/SHOW CREATE/log；不据元数据称执行；清理事件/函数/表/库对象 |
| 改名/改状态 | ALTER B1 DISABLE；B2 独立 ENABLED 对象改 ONE TIME；B3 冲突/同名 1551/跨库；B4 缺对象 1539、缺子句 1064；B5 周期/DISABLE/COMMENT/DO；B6 嵌套 DDL 仅定义；B7 历史 ON 仅解释、新例 OFF 下成功路径/变化/缺失/逆序候选 | [E01R1 ALTER 例程](../../docs/sql-8022/core/e01r1/README.md)：仅改特征/改体负例/缺失、失败后旧定义；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：事务状态/隐式提交；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时序 | 独立库 e04db/d2、调度器 OFF；每组先建对象并记录前后 I_S；失败后复查旧名/定义/状态；历史 ON 与新例 OFF 分开；不启用调度器；清理 |
| 删除 | DROP B1/B5 两状态与 OFF；B2 普通缺失 1539 与 IF EXISTS+Note 1305 分开；B4 限定名；B6 缺失/IF EXISTS/限定名/同名表 t 读回 7/普通 q 与 IF EXISTS q 分开/qe 计数 0；B3 仅候选 | [E01R1 DROP 例程](../../docs/sql-8022/core/e01r1/README.md)：存在/缺失/IF EXISTS/同名类别/视图依赖；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：事务/DDL 隐式提交；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断/警告 | 独立库 e04db/d2、调度器 OFF；建 e1/e2/同名表 t；读 I_S.EVENTS/COUNT/调度器/表行；IF EXISTS 成功不声称 Note（仅 B2 独立组）；同名表不被删；清理 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E04/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E04/audit_refs.py breadth-work/e04r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/check.py E04R1
```

- `shasum`：E04 原件 **7/7 OK**，exit 0。
- `audit_refs.py`：**exit 0**，无 `inspect` 项；references 126 / rows 12 / error 13 / success 14（无 history_in_next、missing_full_scope_path、administrative_action、short_sql、local_identity、unknown_expectation）。
- `check.py E04R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E04R1", "topics": 3, "branches": 21, "links": 51, "status": "structure_only", "files": 7, "evidence": {"observed": 15, "behavior": 5, "with_rows": 4, "error_no_rows": 1, "candidate": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未启用调度器/未改权限/全局/系统时间；新例为未验设计；observed/candidate 原级保留。
- 名称冲突错误/`(SELECT NOW())` CREATE/ALTER 逆序时间仅新候选待核；B3 调度器开启仅候选；实际触发/并发/权限/跨库仅既有前提与边界；不据元数据声称执行；定义者脱敏；不复制手册；未提交推送；只新增 `breadth-work/e04r1/` 与 `handoff/e04r1.md`。
