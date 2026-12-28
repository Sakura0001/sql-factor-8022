# MySQL 8.0.22 导入两主题：IMPORT TABLE、LOAD XML（E03）

**任务标记**　`SQL8022-CORE-E03-cd7ef420aa4e`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E03 预检](../../reviews/breadth-8022/core-loop/E03/precheck.md) · [本批交接](../handoff/e03.md)

本批按 dispatch 只做 **2 主题 15 分支**：`IMPORT TABLE`（6）、`LOAD XML`（9）。**仅静态文档；未运行 SQL/数据库、未执行导入、未读写真实导入文件、未改权限/全局/配置、未改旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e03/`）

- `README.md`
- 2 主题：`topics/15.2-IMPORT-TABLE.md`、`topics/15.2-LOAD-XML.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**15 行**）
- 交接：`breadth-work/handoff/e03.md`

## 计数与等级

15 分支：**10 behavior、4 observed、1 candidate**（IMPORT TABLE B4）；`criteria_steps` 照录 W00；`step-map` 6 run/115 关联：64 观察、51 绑定（18 行集、9 纯错误、24 仅成功）；`criterion.expect_errno/expect_rows` 各自判读，字段缺失不补默认；部分判据跨分支重复不视为独立运行；仅 criteria 标绑定；`@FILEDIR@` 为占位符，真实目录/账号/日志不写入。

## 跨主题对照（链接已核阅读版）

| 对照点 | E03（本批） | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 文件前提（LOAD DATA / 导入） | IMPORT TABLE 的 FILE 权限、`secure_file_priv`、服务器目录/通配符、.sdi 与表空间条件只列既有前提；LOAD XML 服务器端 `INFILE`（文件/权限/目录）与 `LOCAL`（客户端/`local_infile`）分开；不创建/读写真实导入文件、不改 `SET GLOBAL local_infile` | [D02bR1 LOAD DATA](../../docs/sql-8022/core/d02br1/topics/15.2-LOAD-DATA.md)：INFILE/LOCAL/文件/权限/客户端/服务器前提；[E02R1](../../docs/sql-8022/core/e02r1/README.md)：不执行配置/受限操作 | 以占位符 `@FILEDIR@` 与小 XML 文字示例；服务器端 13 vs LOCAL 1017；文件缺失/格式错误/已有行计数分列；不写路径、不读真实文件；清理自建表 |
| 与 INSERT/REPLACE 的冲突后行值 | LOAD XML B4：预置两行 `(1,K,S),(2,S,R)`；普通 LOAD 1062；REPLACE 后读回 `(1,Kapek),(2,Sajon)`；IGNORE 后保留原两行/COUNT 2；B6 不完整输入后计数 1（不称新增）；B7 `LOW_PRIORITY`/`CONCURRENT` 1062 不外推调度 | [E01R1 CALL B5](../../docs/sql-8022/core/e01r1/README.md)：过程内 INSERT 后行值与成功码分开；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：写入/回滚/隐式提交 | 每次重置预置同键不同值；读回具体 `(id,fname,lname)` 与 COUNT；不把已有表计数当 CSV/XML 新增；不把 MyISAM/非事务当可回滚；清理/重置 |
| 诊断时点 | LOAD XML/IMPORT TABLE 的每条目标后 SHOW WARNINGS 紧跟；缺表/文件/重复键最终错误与警告/观察分列；`LOW_PRIORITY`/`CONCURRENT`/`LOCAL` 各自观察 | [M2R1 SHOW WARNINGS](../../docs/sql-8022/core/m2r1/README.md)：每组重触发、上限/总数/CALL 四条、工具附加区分；[E01R1 CALL](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值/行/诊断分开 | 每条导入/错误独立组；先读响应紧接 SHOW WARNINGS 再读表/COUNT/HEX；错误无结果集；不把 3005/警告当最终成功/失败；清理表 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 两主题核对要点

1. **IMPORT TABLE（6 分支）**：B2 仅 #11 缺 FROM 绑定 **1064**（#12 缺参数另列/观察）；B1/B3/B5/B6 observed：E/import-table #7–10/#13 的 **1290** 与 E2 extra #81–82 的 **3608** 分开（目录/通配符条件，不推定固定报错）；#83 空字符串、#84 缺参数、#85 缺逗号、#86 表达式按原 run（1290/1064）逐句；不证明文件缺失或完整导入；区分 `IMPORT TABLE` 与 `ALTER TABLE IMPORT TABLESPACE（表空间导入）`；B4 candidate 只列可用引擎/先决条件/结构/索引/行值读回缺口，不构造文件/恢复步骤；未跑库、不改权限/配置。
2. **LOAD XML（9 分支）**：B1 六组独立写入/读回（无 `ROWS IDENTIFIED` 默认/dump 两行；`ROWS IDENTIFIED BY '<person>'` 两行；列映射 `(person_id,fname)` 后 lname 为空；用户变量 `(@pid,fname,lname) SET person_id=@pid*10` 得 10/20；`IGNORE 1 ROWS` 仅 person_id=2；`ROWS IDENTIFIED BY 'person'` 无尖括号 0 行）；B2 CDATA `Ka<pek`/`Sajon & Co`，`utf8mb4` HEX **C3A9**、`latin1` HEX **C383C2A9**；B3 缺列 lname 为 NULL 标记 0/1，非空缺值 **1263**（#41 复用不套全部输入）；B4 预置两行/普通 **1062**/REPLACE 后 `(1,Kapek),(2,Sajon)`/IGNORE 后计数 2；B5 服务器端 **13** vs LOCAL **1017**，#47 notxml 后 #48 计数 2 是已有表行、不称 CSV 新增两行；B6 实体 `s='<x>&y'`、HEX `3C783E2679`、长度 5，不完整输入后计数 1；B7 xl 预置 (1,a,1)、one/two 读回、`LOW_PRIORITY`/`CONCURRENT` 1062、LOCAL 正常读回、`SET GLOBAL local_infile` 历史成功仅引用、3948 仅原环境边界，不设计配置变更；B8 person9 变量 id=10/20 两行；B9 无尖括号 0 行；不设计外部实体。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E03
```

```json
{"batch": "E03", "topics": 2, "branches": 15, "links": 35, "status": "structure_only", "files": 6, "evidence": {"behavior": 10, "with_rows": 9, "observed": 4, "error_no_rows": 1, "candidate": 1}}
```

`check.py` exit **0**；2 ID、15 分支、citation/criteria、nodes/sections、35 本地链接全部通过；证据分类与预检一致（10 behavior / 4 observed / 1 candidate；9 行集、1 错误无行集）。

## 遗留

- 未运行数据库/未执行导入/未读写真实导入文件/未改权限/全局/配置；新设计为未验对照；observed/candidate 原级保留。
- IMPORT TABLE 文件/权限/目录/通配符条件仅既有前提，1290/3608 不统一；LOAD XML 文件/客户端/配置仅既有条件，不设计外部实体/配置变更；不清真实文件；不复制手册；未提交推送；只新增 `breadth-work/e03/` 与 `handoff/e03.md`。
