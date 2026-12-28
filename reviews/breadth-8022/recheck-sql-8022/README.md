# MySQL 8.0.22 因子库复核

本地 main 工作区，基点 `48f7760`。沿用清单拆分，排除用户与授权、连接方式。本次只读取历史证据、核对代码和重跑离线检查。未启动数据库，未改变原始材料或证据等级。

## 清单的 135 项分别有什么依据

[逐项回查表](trace.tsv)保留入口、步骤号、SQL、预期检查、同主题绑定和局限。回查时从仓库根打开文件，按 JSON 的 seq 取步骤。以[原始清单](../checklist-8022-20261228/checklist.tsv)为起点，[上次生成器](../../../breadth-8022/tools/test_simple_cases.py#L107)直接沿用 121 个已有标签，没有在新版清单中保留旧表的补充证据列。此次独立补查。

| 定位依据 | 清单项 | 读法 |
|---|---:|---|
| R6 原定位 | 53 | 逐条读取原表所引步骤，检查 SQL、errno 和已有预期 |
| R6 补定位 | 43 | 原来无具体步骤号，本次另选对应操作并回查 |
| 深度专题 | 25 | 22 个类型、虚拟列查询及索引、SUBSTR，合计 24 个不同专题。表中为专题整体终态 |
| 新增文档候选 | 14 | 110 步中 55 步有行预期，43 步只要求成功，7 步预期报错，5 步观察计划。尚无新增实测 |

96 个 R6 定位项按这次选取的步骤分类，25 项至少有一处行预期，21 项只设返回码预期，50 项未设这两类预期。38 项至少有一步与同入口 behavior 分支的判据重合。绑定按入口 ID、运行文件和步骤号匹配，其他主题借用、后续回读和其他运行不自动计入。一个步骤可能支持多个检查点。**这组数只评价所选引用，不能用作全库通过率。**

## 容易漏掉的细节

1. **检查点 17、81、91**。扫描 R6 的 27,426 个非空 SQL 步骤，合并空白、忽略大小写。[加列 #53](../../../sprint8022/work/evidence/C/alter-table-columns.json)为 INT NOT NULL，未检出 ADD COLUMN … VARCHAR(20) NOT NULL。[SOME #23](../../../sprint8022/work/evidence/D/quantified-subquery.json)为大于比较，未检出单列 <> SOME。带 LIMIT 的直接子查询检到 ANY、ALL 和 [IN #34](../../../sprint8022/work/evidence/D/in-subquery.json)，未检到 NOT IN。这是写法检索，不能据此判断引擎支持性。七种比较符与 ANY、SOME 的交叉组合只见 8/14 种，此扩展统计不改变原清单分母。
2. **已有记录也可能漏判**。[同列第二个索引 #8](../../../sprint8022/work/evidence/R1/E-ddl/create-index-new.json)成功并返回警告 1831，判据只查成功。[通过视图删除 #36](../../../sprint8022/work/evidence/B/create-view.json)后紧接创建另一个视图，所引步骤没有核基表删除后的行。
3. **新增设计仍有盲点**。[复合分区](../../../breadth-8022/tools/simple_cases.py#L25)的两个 KEY 用例合并同一父分区内的子分区，缺少对同键行落桶一致性的检查。[相关分组](../../../docs/sql-8022/simple-cases/group-correlated.md)直接查询只对比组大小，无法识别大小相同但成员错分的情况。建议加各组主键集合。[Hash Join](../../../docs/sql-8022/simple-cases/hash-join.md)需要计划命中对照，结果一致不证明走了目标算法。
4. **文档预期**。[UPDATE 摘要](../../../docs/sql-8022/core/d02br1/topics/15.2-UPDATE.md#L18)和 [DELETE 摘要](../../../docs/sql-8022/core/d02br1/topics/15.2-DELETE.md#L17)仍写 MAXVALUE，[实际建表 #8](../../../sprint8022/work/evidence/R2/dml/r2-update-extras.json)与 [#64](../../../sprint8022/work/evidence/R2/dml/r2-delete-extras.json)上界均为 6。不可见索引、INSERT SELECT 源行锁、递归 CTE 终止条件仍需按环境细分，见[原审查的四组预期](../ddl-dml-dql-20261228/README.md)。
5. **检索**。[检索词只挂首入口](../../../breadth-8022/tools/reading.py)。实查 Hash Join、NOT LIKE 全局各命中 1 项，加 --module DQL 后均为 0。JOIN、WHERE 页面已经关联用例。建议补按模块查附属入口的回归。

## 仓库各层进度

| 口径 | 本次核对 |
|---|---|
| [广度库](../../../breadth-8022/README.md) | 1,043 条目录项，包括 386 个 prepare_only 函数名、221 个语句主题、37 个类型、47 个算子等 |
| [阅读版](../../../docs/sql-8022/README.md) | 138/221 个语句主题完成核心文档复核，970/1,381 个原分支。剩余 83 个主题含管理 50、复合语句 20、复制 10、工具 3。这是全库数，未据此追加账号或连接任务 |
| [DDL、DML、DQL](../ddl-dml-dql-20261228/topics.tsv) | 89/89 个主题已复核。709 分支中 464 个有行为判据，其中 212 个有行预期、142 个仅成功码、110 个有错误码但无行预期。其余 208 个观察、34 个候选、3 个受限 |
| [R6 语句和类型](../../../sprint8022/output/delivery-r6.md) | 636 次运行，27,443 步。1,646 分支中 669 个有行为判据，777 个观察、69 个待定、119 个候选、12 个受限 |
| [深度库](../../../knowledge/8022/INDEX.md) | 51 专题 2,219 例中 2,005 符合预期、210 观察、4 不匹配，涉及预处理 2、字符集 1、BIT 1。1,145 条结论中 28 条有分歧，BINARY 和 VARBINARY 各 10。核对 627 份运行清单下 2,508 个文件的大小与 SHA-256，以及各专题最近两份汇总的终态计数，均一致 |
| [第二阶段](../../phase2-8022/README.md) | 主线独立验收 54/102。[B03R1](../../../phase2-work/handoff/p2-b03r1.md)已交接，尚未见独立验收通过记录。广度文档线已到 E25R2，[E26](../core-loop/STATUS.md)仍在预检，尚未接入 |

优先改正前述预期和三项具体写法。再审 [111 个可复用的相邻回读分支](../ddl-dml-dql-20261228/review.tsv)，先核对象与前后状态，再决定能否绑定。查询优先补 GROUP BY 的 7 支和窗口的 8 支，两者当前都没有绑定行预期。新增 14 组另行在隔离环境验证。

## 交付与复查

审查前有 151 个已跟踪文件修改、23,338 个未跟踪文件，无暂存。当前 HEAD 的阅读索引没有 core_review 记录。R6 的 636 份运行文件已跟踪，深度库 8.0.22 的 3,135 份运行材料、补充用例、检索依赖 reading.py、simple_cases.py 和 q01.json 未跟踪。仅提交已有文件的改动会漏掉依赖。建议分别核对源文件、文档和证据归档，避免把所有候选包混入正式交付。

从仓库根重跑以下离线检查，预期均通过。它们检查结构、历史引用、显示一致性和冻结基线，不执行新增 SQL。

```sh
python3 -B breadth-8022/verify.py
python3 -B breadth-8022/tools/test_simple_cases.py
node breadth-8022/tools/test-ui.js
python3 -B reviews/breadth-8022/ddl-dml-dql-20261228/audit.py
python3 -B reviews/breadth-8022/core-loop/Q01/check_reading.py
python3 -B reviews/breadth-8022/core-loop/Q01/rebuild_check.py
python3 -B reviews/phase2-8022/check_frozen.py
```

本轮只新增本目录的 README.md 和 trace.tsv。回退时移出这两个文件即可。
