# MySQL 8.0.22 核心因子 D02b：UPDATE、UPDATE MULTI TABLE、DELETE、DELETE MULTI TABLE、LOAD DATA

**任务标记**　`SQL8022-CORE-D02b-ab0781fa6015`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D02b 验收准备](../../reviews/breadth-8022/core-loop/D02b/precheck.md) · [本批交接](../handoff/d02b.md)

本批按 `reviews/breadth-8022/core-loop/PLAN.md` 的“DeepSeek 每批交付约定”执行 **D02b 五项**：`UPDATE`、`UPDATE MULTI TABLE`、`DELETE`、`DELETE MULTI TABLE`、`LOAD DATA`。**只做静态审查和文档，未运行 SQL/数据库、未执行页内示例、未创建/读取/写入导入文件、未改旧稿/证据/审查/调度、未复制手册正文、未提交推送。**

## 交付文件（仅 `breadth-work/d02b/`）

- `README.md`
- 5 主题：`topics/15.2-UPDATE.md`、`15.2-UPDATE-MULTI-TABLE.md`、`15.2-DELETE.md`、`15.2-DELETE-MULTI-TABLE.md`、`15.2-LOAD-DATA.md`
- `index.jsonl`（5 行）、`branches.jsonl`（**63 行**）
- 交接：`breadth-work/handoff/d02b.md`

## 计数与证据分类

| 主题 | 稳定 ID | 原分支 | 仅成功码 |
|---|---|---:|---:|
| [UPDATE](topics/15.2-UPDATE.md) | `15.2-UPDATE` | 14 | 8 |
| [UPDATE MULTI TABLE](topics/15.2-UPDATE-MULTI-TABLE.md) | `15.2-UPDATE-MULTI-TABLE` | 9 | 5 |
| [DELETE](topics/15.2-DELETE.md) | `15.2-DELETE` | 15 | 5 |
| [DELETE MULTI TABLE](topics/15.2-DELETE-MULTI-TABLE.md) | `15.2-DELETE-MULTI-TABLE` | 10 | 5 |
| [LOAD DATA](topics/15.2-LOAD-DATA.md) | `15.2-LOAD-DATA` | 15 | 0 |
| **合计** |  | **63** | **23** |

- 60 behavior：30 含预期行、**23 仅成功码**、7 含错误码无行集；**3 observed**（UPDATE B11、DELETE B9、DELETE B13）；无 candidate/restricted。
- 23 仅成功码：UPDATE B1/B2/B8/B9/B10/B12/B13/B14；UPDATE-MULTI B1/B5/B7/B8/B9；DELETE B5/B11/B12/B14/B15；DELETE-MULTI B3/B5/B7/B8/B9。全部 `scope` 标“仅绑定成功码”，`gap` 说明不外推，`next_check` 给行/影响行数/警告/日志/自增补证。
- 风险：LOAD DATA 高（文件环境/字符集/重复键/严格模式）；UPDATE、UPDATE-MULTI、DELETE、DELETE-MULTI 中。全部 `document_checked`（静态核对，非行为验收）。3 个 observed 保留等级，主题页给独立可判定双会话时间线对照，不升级。

## 针对 D02b precheck 的五组核对

1. **UPDATE**：B1 匹配/修改/无变化；B2 赋值次序（`a=a+1,b=a`→(12,12)；独立初态 `b=a,a=a+1`→(21,20)）；B3 唯一排序键 `ORDER BY id` 控 LIMIT（`lm` (1,99),(2,99),(3,1)→全 99）、`dk` 无排序 1062 vs `ORDER BY id DESC` 成功 (2),(3)；B5 生成列 DEFAULT/3105；B6 分区 `PARTITION(p0)` 仅改 p0 两行、`p1` 0 匹配行不变、`p9` 1735（**不推到合法空分区**）；B8 触发器日志 BU/AU OLD/NEW；B9 虚拟列/索引；B10 派生表多表；B12 别名；B13 无匹配；B14 DEFAULT；B4 1048、B7 1093；**B11 observed** 双会话时间线（c2 未提交 UPDATE→c3 READ COMMITTED 仍读旧值；data_locks TABLE IX+RECORD X,REC_NOT_GAP；c3 改 id=2 不阻塞；COMMIT 后读 (1,11),(2,0)；限 `innodb_lock_wait_timeout` 做同键等待/超时/释放；等值点查不推到范围/表锁）。
2. **UPDATE MULTI TABLE**：B8 正例 `UPDATE upt PARTITION(p0) AS a JOIN upt PARTITION(p1) AS b ...`（#45）；单表 `PARTITION(p0) AS a` 成功（#43–44）；**颠倒顺序独立负例**（`AS a PARTITION(p0) JOIN ...`，未绑定不写死错误；历史 #47 单表 1064 仅参考）；B2 重复匹配一次更新（om1=(1,100),(2,20)），来源值设不同并用确定性聚合单行对照；B3 1221 与 DELETE-MULTI 1064 分开；B4 1451/1452 两表不变；B6 IGNORE 重复键行不变 vs 无 IGNORE 1062；B7 ON UPDATE CASCADE 父 (3)/子 pid=3；B9 双目标同时改；B5 分区来源；B1 逗号连接。仅成功码 B1/B5/B7/B8/B9 不外推行/级联。
3. **DELETE**：B4 唯一排序键 `id` + LIMIT 逐次删最大 id（(1,10)..(5,50)→…按 #36–41 实际核）；B7 合法分区 p0/p1 行、未知 p9 1735、无分区表 1747 分开；B11 省略 AS 仅成功；**B9/B13 与 UPDATE B11** 逐条双会话时间线：独立初态/引擎/索引/隔离级别/读类型/快照建立时间、c1 事务内删除/c2 快照可见性、ROLLBACK/COMMIT、无索引删除致 c2 INSERT 1205（限定超时）/普通 SELECT 仍 5/ROLLBACK 后插入成功并回滚、删空/重复删 affected=0/插 1 行回滚恢复；等值点查 RECORD X,REC_NOT_GAP 与范围/表锁分开；超时两端清理/恢复变量；observed 不升级。B1/B2/B3/B6/B8/B10 行/别名/子查询/无 WHERE 自增/外键 CASCADE/RESTRICT/1644；B5/B12/B14/B15 仅成功码专项。
4. **DELETE MULTI TABLE**：B1 目标列表 `DELETE t1,t2 FROM ...`（只删目标，t3 保留）；B2 别名目标 `DELETE a1 FROM t1 AS a1 ...`；B3 LEFT JOIN 仅删未匹配；B4 仅 ORDER BY 1064；B5 分区来源；B6 1451 **只按历史前提核、不假定优化器执行顺序**，再 `DELETE chi FROM ...` 成功；B7 一对多只删 m1、m2 保留；B8 CASCADE 父删子级联 vs `DELETE cp,cc` 双目标；B9 `DELETE FROM u1 USING ...`；B10 ORDER BY+LIMIT 1064 与 B4 独立初态；逐表读回/影响行数/警告。
5. **LOAD DATA**：全部 15 分支均有行/错误/成功绑定；**只用虚构内联样本描述内容**（不创建/读取/写入真实文件、不改 `local_infile`/`secure_file_priv`/目录权限）。B1/B9/B14/B15 基础 CSV/列映射/`IGNORE 1 LINES`/CRLF；B2 引号内逗号与 `""` 转义；B13 `LINES TERMINATED BY '%%'`；B3/B12 `(id,@v) SET` 与子查询 1054；B4 严格 1366/0 行 vs 非严格 0/警告、1263/1261；B10 binary/utf8mb4 十六进制对照；B11 空分隔/定长 1409；B5 REPLACE/IGNORE/无策略 1062 分列；B6 LOCAL 前提（local_infile=ON+客户端 --local-infile）与服务端路径分开；B7 utf8mb4 多字节；B8 文件不存在 13/LOCAL 1290/权限 1290/成功按前提与历史；**只按原 run 返回判定，计数不等同内容**。

## 证据与判据规则

- `branch_id`、`citation`、`criteria_steps` 逐行照录 W00；63 行无增删/重复；`scope` 区分行集/错误/仅成功码/observed；`gap` 记 unknown 与限制；`next_check` 可独立判定（对象/初态/动作/行/影响行数/警告/日志/自增/清理）。
- 每例：先读目标响应（影响行数），紧接 `SHOW WARNINGS`，再查表；需 `ROW_COUNT()`/额外读取另开等价初态；`CLIENT_FOUND_ROWS` 仅按连接握手/驱动配置记录开/关/未知，不是 `@@` 系统变量；不把成功/计数当具体行/无锁。
- 本批未运行数据库；历史证据不是新实测；页内 SQL 是待验证设计；补充用例标独立预期/未验，不升级证据；不复制手册正文。
- 版本 8.0.22；多表 UPDATE 的 1221 与多表 DELETE 的 1064 分开；LOAD DATA 的 LOCAL/服务端、字符集、行终止、SQL 模式按 8.0.22；8.0.46 手册含后续内容不直接采用。