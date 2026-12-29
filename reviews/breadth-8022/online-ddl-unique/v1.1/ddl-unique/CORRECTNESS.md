# 清理前必做的正确性核验

**看到 OK，先保留现场。** 同一份数据按独立预期、基表、默认查询、指定索引、换连接复查五份结果核对。客户探测语句、DDL 任务与事务提交分别记录。目标是能回答每一行应该在哪里、通过哪把键应该查到几次、失败后有没有留下变更。

[主计划](PLAN.md) · [逐任务核对表](pack/validation.tsv) · [证据字段](session/RESULTS.md) · [A02 合成数据示例](session/example/A02.json)

## 一轮怎么做

1. **运行前先算预期。** 用 `python3 -B tools/desk.py show 任务ID` 查本例。保存初态全列、键定义、关联表、填充数据。按原 SQL、业务语义和无 DDL 对照列出预期变化。别用待测库终态或两个同源查询互相证明正确。
2. **为每笔写记账。** 每行记连接、事务号、语句序号、前值、应有后值、实际返回码、SQLSTATE、警告、影响行、提交次序及阶段。ROLLBACK TO 只撤销保存点以后的操作。整笔回滚剔除整笔，语句级拒绝要查同事务前面合法写是否仍在。IGNORE、REPLACE、冲突转更新按各自语义记录所有受影响主键。断连后提交未知，按唯一标记查证再决定是否重试。
3. **等到可以比对。** 等所有写连接明确提交或撤销，确认异步任务已到终态、屏障已释放，暂停新增业务写。新建只读观测连接，记录库名、实例、连接号及时间，避免沿用旧快照。原任务要求在事务内或旧快照中观察的步骤仍按时执行，单独留证。
4. **按实际分支查。** 变更成功用 published，拒绝、取消或失败并保留原定义用 retained。把账本中存活的行按相应结构投影。新键失败不能吞掉已提交业务行，原键必须仍可用。先保存首次失败结果，才允许按调度修正、重试。结构半生效或契约要求发布而实际未发布，不能靠换分支判通过。
5. **先查后写再回滚。** 先完成下面的只读核验。无异常才在隔离测试主库用新事务试写，每步立即记录诊断和行值。试写结束 ROLLBACK，确认事务已结束。关闭当前连接，再用独立连接重跑整行、默认路径、所有适用索引和关联对象。若步骤会隐式提交或副作用不可撤销，使用同初态、同路径的一次性隔离副本，注明限制。副本核对只读。
6. **最后清理。** 查本任务状态、活动事务、等待与持有锁、临时表、影子索引及重试残留，保留前后清单。发现已确认的错值、错行、错键或原子性破坏，立即按主计划停批。保留日志、首个差异和最小查询，不继续试写、清重、重建或删表掩盖现场。

## 怎么比才算一致

| 问题 | 具体操作 | 判错依据 |
|---|---|---|
| 总数对，内容是否对 | 按完整主键稳定排序，列顺序按该分支定义。对每个主键逐列比较，含未参与 DDL 的列、未命中行和标记行。把预期缺失、实际多出、同键不同值分列 | 少一行又多一行，主键相同但载荷被覆盖，NULL 变 0 或空串 |
| 数据表示是否正确 | SQL NULL 用 JSON null，文本保留原值，必要时核 HEX、字节数与字符数。高精度数用固定精度字符串，时间固定时区和小数位。JSON 保留类型与数组顺序，区分 SQL NULL、JSON null、路径缺失和空数组 | 显示相同但字节被截断，精度变化，生成列与基列重算不同 |
| 定义是否完整 | 按表名查新旧对象，核列类型、默认值、可空性、生成式、约束、分区、索引名及列序、升降序、前缀、唯一性、可见性与类型。由初态和目标 DDL 独立推导定义 | 名字相同、键列或 UNIQUE 属性已错。改名、删除或新增只做了一部分 |
| 有没有漏键或多键 | 从账本逐行算出键和主键，按同一条件查默认、主键或独立全扫、每把二级索引。比较完整的有序键与主键对及重复次数。再按命中主键反查整行，比较通过索引回表的所有列 | 基表有而索引无，删除后旧索引仍能查到，索引返回了其他主键或重复主键 |
| 约束是否真的执行 | 对每个可隔离的唯一键构造其余键均不同的冲突，核准确错误码及冲突键。再试合法写、改成已占值、释放后复用。每步读回前后主键与键值 | 只撞到了其他键，插入成功但读不到，失败改键后原值丢失，旧值无法复用 |
| 回滚与恢复是否可靠 | 失败语句后、事务结束后、探针撤销并重连后分别查。重启或副本场景按已批准流程到达同一提交位点再查 | 脏数据只在重连后出现，关联表多记一次，重放遗漏或重复 |

表很大时按稳定全键划互斥区间，保存每段边界、完整有序结果及差异，校验分段无缝且未重叠。行数、哈希、`CHECK TABLE` 和随机抽样只能辅助定位。不要通过 DISTINCT、UNION 去重或只比较集合来丢掉重数。无显式主键时用稳定业务键和全列排序，保留相同行出现次数。

## A02 实例 · 事务内插入再删除，DDL 返回成功

适用条件见 [A02 脚本](pack/A.md)。未填充，B 的插入和删除各影响一行且同事务提交，A 已完成建键。下列 SQL 只在本例专库执行。未命中并发窗口即使读回正确也不计命中。

### 1. 结构与基表

```sql
SELECT DATABASE(), CONNECTION_ID();
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,EXPRESSION,
       SUB_PART,COLLATION,IS_VISIBLE,INDEX_TYPE
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t'
ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT id,HEX(s),LENGTH(s),CHAR_LENGTH(s) FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE id=3;
```

| id | a | b | v | s | HEX(s) |
|---:|---:|---:|---:|---|---|
| 1 | 10 | 100 | 11 | alpha | 616C706861 |
| 2 | 20 | 200 | 22 | bravo | 627261766F |

只有以上两行，id=3 无结果。列顺序为 id、a、b、v、s。PRIMARY(id)、ua(a)、ub(b) 的 NON_UNIQUE 均为 0，ib(b) 为 1。四把键均可见、升序、无前缀、无表达式。另查列的字符集和排序规则。STATISTICS.COLLATION 表示索引方向。

### 2. 同一条件从不同路径查

给下列每条 SELECT 先单独加 EXPLAIN 执行一次并保存计划，再执行原查询。记录实际 key、访问类型、分区、回表或覆盖情况。`possible_keys`、SQL 中的 FORCE 提示都不能证明实际选键。基表允许确认不经待测索引的全扫。优化器未选指定键且无同等证据时记 MISS，保留原查询和追加的可选键查询。

```sql
SELECT a,id FROM t WHERE a IN (10,20,30) ORDER BY a,id;
SELECT a,id FROM t FORCE INDEX(PRIMARY) WHERE a IN (10,20,30) ORDER BY a,id;
SELECT a,id FROM t FORCE INDEX(ua) WHERE a IN (10,20,30) ORDER BY a,id;

SELECT b,id FROM t WHERE b BETWEEN 100 AND 300 ORDER BY b,id;
SELECT b,id FROM t FORCE INDEX(PRIMARY) WHERE b BETWEEN 100 AND 300 ORDER BY b,id;
SELECT b,id FROM t FORCE INDEX(ib) WHERE b BETWEEN 100 AND 300 ORDER BY b,id;
SELECT b,id FROM t FORCE INDEX(ub) WHERE b BETWEEN 100 AND 300 ORDER BY b,id;

SELECT id,a,b,v,s FROM t WHERE b=100 ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ib) WHERE b=100 ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;

SELECT b,id FROM t WHERE b=300 ORDER BY b,id;
SELECT b,id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY b,id;
SELECT b,id FROM t FORCE INDEX(ib) WHERE b=300 ORDER BY b,id;
SELECT b,id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY b,id;
```

- a 路径只返回 `(10,1),(20,2)`。b 范围只返回 `(100,1),(200,2)`。每个键值与主键对出现一次。
- 通过 ib、ub 查 b=100 的完整行必须都是 `(1,10,100,11,'alpha')`，b=300 各路都为空。再按完整键域扫普通索引，防止范围外有多余项。可把前两组的 WHERE 去掉，保持排序并重新确认选键。
- 若 ub 未发布，确认索引清单仍为 PRIMARY、ua、ib。去掉所有使用 ub 的语句。重新按实际提交账本计算行。若是持续冲突场景且两行都已提交，ib 必须能查到两行。若只是 DDL 失败，不得擅自删除任何一行。

### 3. 专门验证写入和回滚

以下是已发布分支，先确认 8、9、80、90、800、900 均空闲。**逐条执行**，每条立即留返回码、警告和影响行数，预期错误后检查事务仍然有效再继续。意外成功、状态异常或误拒时停止并记录。只回滚自己未提交的试写。

```sql
START TRANSACTION;
INSERT INTO t VALUES(8,80,100,88,'dup');
-- 预期 1062，冲突键 ub
INSERT INTO t VALUES(8,10,800,88,'dup');
-- 预期 1062，冲突键 ua
SELECT id,a,b,v,s FROM t FORCE INDEX(PRIMARY) WHERE id IN (1,8) ORDER BY id;
-- 只有原始 1，8 未写入
INSERT INTO t VALUES(9,90,900,99,'marker');
-- 成功 1 行
SELECT id,a,b,v,s FROM t FORCE INDEX(ub) WHERE b=900;
UPDATE t SET b=100 WHERE id=9;
-- 预期 1062，冲突键 ub。9 的 b 仍是 900
SELECT id,a,b,v,s FROM t FORCE INDEX(PRIMARY) WHERE id IN (1,9) ORDER BY id;
SELECT b,id FROM t FORCE INDEX(ub) WHERE b IN (100,900) ORDER BY b,id;
DELETE FROM t WHERE id=9;
SELECT id FROM t FORCE INDEX(ib) WHERE b=900;
-- 空。释放的 900 应能由另一主键复用
INSERT INTO t VALUES(8,80,900,88,'reuse');
SELECT b,id FROM t FORCE INDEX(ib) WHERE b=900;
SELECT b,id FROM t FORCE INDEX(ub) WHERE b=900;
-- 都只返回 (900,8)
ROLLBACK;
```

断开试写连接，换新连接重跑第 1、2 步。再查 id IN (3,8,9)、a IN (30,80,90)、b IN (800,900)，对应基表与各适用索引都应为空。旧的两行和四把键不能变化。若 ub 从未发布，本例按旧定义验证 ua 拒绝及不同主键、不同 a 复用 b 的合法性，随后回滚复查。

## 其他场景如何改

| 场景 | 必须多做的核验 |
|---|---|
| K03、K04、HC04、P14 | 按完整元组和真实列序查。例如 `a <=> 10 AND b <=> NULL`，主键 1、3 应各一次。另用非空元组验证拒绝。仅相同前导列或不同分区列不能混为完整重复 |
| K06、K08、K22、A19、HC05 | 按前缀、目标排序权重、ABS 或 JSON 提取表达式从基列独立计算。分别查转换前后值、NULL 及冲突值，前缀相同但后缀不同也核完整原文 |
| K07、M02、M04、K13、D15 | 不可见键仍需判重，在独立会话按产品能力启用不可见索引并复原。删键确认原限制已解除。K13 旧 ib 改为唯一。D15 同名拒绝后 ub 仍是 v 上普通索引 |
| K17、R22、M13、M14 | 无 PRIMARY 时禁止 FORCE PRIMARY，排除二级索引再核全扫计划。改表名同时查新旧名、约束及数据，失败回原名 |
| HW、HQ、HN、HV | 主键全读原 JSON，按元素展开并带租户计算所有权。区分成员匹配和整行返回。HQ 仅过滤 tenant=7 时主键应为 1、2、3 各一次，空数组所在行不能消失。默认路径和指定路径分开保存 |
| B09、HF、P12、P13、C05/C06 路径 | 对触发器事件逐行核操作、主键和次数。核父子表、外键和级联。交换前后分别对账两表、各分区及合并结果。建表查询查源表与 dst，失败时查对象确实不存在。关联对象的索引和约束同样要查 |
| R24、R25、R26、R27、HG、HS | 另验 CHECK 合法与非法边界、全文命中词与未命中词、空间范围与 SRID。索引合并对照禁合并及主键结果。旧预编译句柄、直发和新连接分别查，空聚合应恢复 NULL |
| HP、D 组及容量轮 | 首次失败、清重后成功、同名拒绝和新增 ix 分开留存。重试核每个提交标记恰好一次。恢复或追平后重查全行和索引。容量按真实提交清单全量对账，不用吞吐或成功率代替 |

例如 HW-first-force-move-commit，按原文档独立计算后再运行下列查询。tenant=7 的 2 应只归主键 2，4 已无主。撤至保存点的对照中 2 只归 1，4 只归 2。数组顺序和租户也要核对。

```sql
SELECT id,tenant,j FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT id FROM t WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
```

将 2 换成 4、5 及一个未占用成员分别再查。只按租户查时，若优化器无法通过 um 访问，原租户查询留证并标出覆盖缺口，不能用成员谓词命中来冒充租户查询命中。

## 遇到差异如何写结论

记录任务、轮次、分支、事务、首个错误 SQL、完整键、预期、基表、默认、强制索引、实际选键、重连结果、证据位置和状态。举例，B 已删除 3 并提交，基表为 `[(100,1)]`，ib 却为 `[(100,1),(100,3)]`。记录 **FAIL，ib 多出 (100,3)**，不要仅写“数据异常”。即使无 DDL 对照也能复现，仍保留差异并单列可能的既有问题。

已确认的不变量被破坏优先判 FAIL。无法证明实际路径记 MISS，缺少环境或权限记 BLOCKED，契约未定记 REVIEW。缺少任一必需结果都不能写 PASS。具体材料按[记录规范](session/RESULTS.md)填报，离线检查只比较提供的数据。
