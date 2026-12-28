# MySQL 8.0.22 组合因子与差异复测

本轮在原 68 组基础上新增 179 组。两台依次启动的独立临时实例各执行 **247 组、3,183 步、384 条清理语句**。两个实例均已正常退出，临时目录已移除。另有 9 组、每轮 104 步的差异观察，单独记录。范围排除用户管理和连接方式。

[用例与逐步判据](../../../docs/sql-8022/simple-cases/README.md) · [原清单 135 项](../../../docs/sql-8022/simple-cases/checklist.tsv) · [组合参数表](../../../docs/sql-8022/simple-cases/matrix.tsv) · [实测 A](../../../breadth-8022/tools/fixtures/simple-a.json) · [实测 B](../../../breadth-8022/tools/fixtures/simple-b.json)

## 优先复查的差异

以下结果限定于锁定的 8.0.22 构建。直接形式和派生表在两轮中稳定出现相同差异。对照程序独立计算期望行，核派生表一侧，再比直接形式。差异点可能来自同一原因，不能按缺陷数统计。

| 比较项 | 检查点 | 两轮均出现差异 | 可区分的条件 |
|---|---:|---:|---|
| IN 和 NOT IN 直接使用 VALUES 与派生表 | 32 | 22 | 半连接开关、单行、两行、重复、含 NULL，分别检查过滤与三值投影 |
| VALUES 直接排序与派生表外层排序 | 8 | 6 | 两列、两个方向、是否分页。第二列降序与输入顺序相同，无法区分 |
| 合计 | 40 | 28 | 独立观察，不计入 247 组通过数 |

[逐项行集](values.tsv) · [原始响应 A](observed-a.json) · [原始响应 B](observed-b.json) · [对照程序](values_probe.py)

在独立空库中可用下面的 SQL 复现关键差异。第一对直接形式返回 1、2、3、4，派生表返回 1、2。第二对直接形式首列仍为 2、1、3，派生表首列为 1、2、3。

```sql
CREATE TABLE sc_probe(id INT PRIMARY KEY) ENGINE=InnoDB;
INSERT INTO sc_probe VALUES (1),(2),(3),(4);
SELECT id FROM sc_probe WHERE id IN (VALUES ROW(1), ROW(2)) ORDER BY id;
SELECT id FROM sc_probe WHERE id IN (SELECT * FROM (VALUES ROW(1), ROW(2)) AS d) ORDER BY id;
DROP TABLE sc_probe;

VALUES ROW(2,30), ROW(1,20), ROW(3,10) ORDER BY column_0 ASC;
SELECT * FROM (VALUES ROW(2,30), ROW(1,20), ROW(3,10)) AS v ORDER BY column_0 ASC;
```

原始记录用独立库中的普通 InnoDB 表。右侧为 2 与 NULL 时，两种 NOT IN 过滤均不保留任何行，但未命中行在投影中分别是 0 和 NULL。只核行数会漏掉这条差异。开关变化未消除本组现象，尚未定位根因。

## 组合与少见用法

| 矩阵 | 组合维度 | 已跑组合 |
|---|---|---:|
| 唯一键写入 | 虚拟或存储生成列 × 三种排序规则 × IGNORE、冲突更新、REPLACE × 小写、尾空格、NULL、原值 | 72/72 |
| 子查询 | 半连接 × 物化 × 索引可见性 × 空集、仅空值、重复值、值与 NULL 混合 | 32/32 |
| 触发器 | BINARY、VARBINARY、TINYINT × 两种生成列 × 插入读取、赋值、更新、删除 | 24/24 |
| 双会话可见性 | RC、RR × 增、改、删 × 提交、回滚 | 12/12 |

验证程序按每个维度的声明值重算笛卡尔积并检查缺项和重复项。矩阵中的 140 组属于 247 组。仅上述四个有限矩阵已遍历，未穷举矩阵之间的交叉。优化器选项表示允许的策略，具体执行计划单独观察。

- [分区写入](../../../docs/sql-8022/simple-cases/reg-edge-move.md)按分区读回主键与生成列。先制造目标主键冲突，再跨区更新与替换写，回到保存点后核二级索引。
- [多对象 DDL](../../../docs/sql-8022/simple-cases/reg-edge-atomic.md)在含缺失表的 DROP 失败后仍能读取原表及其索引，但此前对行的更新已提交，ROLLBACK 后值仍为 11。
- [句柄与刷新](../../../docs/sql-8022/simple-cases/reg-edge-handler.md)中，持读锁读下一行报 1192。解锁后原句柄先读到 1，再读到 2，关闭后报 1109。
- [二级索引名](../../../docs/sql-8022/simple-cases/reg-mt-preload.md)从唯一前缀变为歧义前缀时，FORCE INDEX 报 1176，预载则以成功返回码给出失败结果行。
- [复用预编译句柄](../../../docs/sql-8022/simple-cases/reg-edge-bind-reuse.md)先绑定 1 后绑定文本 a，第二次返回 0 和警告 1292。[逐次重新预编译](../../../docs/sql-8022/simple-cases/reg-edge-bind-fresh.md)返回文本 a。对照同时核前两步列类型码。
- [生成列赋值](../../../docs/sql-8022/simple-cases/reg-mx-trigger-0-0-1.md)把触发器内读取的临时值与写入后重算的值分开检查。[28 条历史分歧](conflicts.tsv)均关联了新对照，未变更原结论。
- [通用表空间](../../../docs/sql-8022/simple-cases/reg-rare-storage.md)按空间编号验证改名和表归属，再核非空拒删、移出和索引回读。[坐标系依赖](../../../docs/sql-8022/simple-cases/reg-rare-srs.md)核 LIKE 副本对条件删除的影响。
- [两层视图](../../../docs/sql-8022/simple-cases/reg-edge-view.md)、[双游标处理器](../../../docs/sql-8022/simple-cases/reg-cp-dual-cursor.md)、[全文可见性](../../../docs/sql-8022/simple-cases/reg-sp-visible.md)、[LIKE 和查询建表](../../../docs/sql-8022/simple-cases/reg-rare-o-copy.md)均保留操作前后的独立判据。

## 如何理解覆盖率

[89 个主题](topics.tsv)全部关联至少一组已执行用例。[709 个分支](branch-plans.jsonl)都有下一步检查设计，其中 [35 个补写项](checks.tsv)单列。记录按原分支 ID 合并，关联组数跨主题重复，按 case_id 去重。原有行为级证据如下。

| 模块 | 主题 | 有检查设计的分支 | 原 behavior 分支 |
|---|---:|---:|---:|
| DDL | 47 | 346/346 | 200/346 |
| DML | 17 | 188/188 | 177/188 |
| DQL | 25 | 175/175 | 87/175 |
| 合计 | 89 | 709/709 | 464/709，65.4% |

原 behavior 包含只绑定成功码或错误码的分支，其余为 208 个观察、34 个候选和 3 个受限分支。当前新增独立实测不自动改变历史分级。NDB、实例版本选项、可加载函数和文件导入在本套件仅测语法或拒绝条件。事件只核禁用状态，SERVER 仅测本地字典定义。未执行 NDB 正向流程、真实插件装卸、复制拓扑或调度器竞态。

## 验证与复跑

每轮逐步核 3,183 个返回码，含 127 个预期错误。另有 1,345 个结果断言（含 2 个无结果集）、148 个影响行数、142 个警告码序列、4 个列类型序列、2 个连接计划判据。不同字段可出现在同一步。另存耗时，计划成本不要求逐字一致。所有用例独立初态，按步骤处理预期错误和清理。

离线核验只需 Python 3.9 或更高版本。在仓库或解压目录运行。预期第一项报告 135 个清单点、247 组通过。第二项报告两轮一致且有 28 个差异点。

```sh
python3 -B breadth-8022/tools/verify_runs.py
python3 -B reviews/breadth-8022/combination-8022/values_probe.py
```

实机复跑需要 requirements.txt 中的 PyMySQL 1.1.2 和本地 MySQL 8.0.22 macOS x86_64 发行目录，可用 MYSQL8022_BASEDIR 指定。执行前校验固定二进制摘要。只在本地一次性实例内建删对象，禁用网络及服务端文件导入。默认每轮启动后 180 秒，最多 320 组、5,000 步，差异观察单轮 60 秒。Ctrl+C 触发清理。输出写入从未存在的新目录，回退只需弃用这次输出。

```sh
target="$(mktemp -d)"
python3 -B breadth-8022/tools/run_simple.py --out "$target/runs"
python3 -B breadth-8022/tools/verify_runs.py --dir "$target/runs"
python3 -B reviews/breadth-8022/combination-8022/values_probe.py --run "$target/probe"
diff -u reviews/breadth-8022/combination-8022/values.tsv "$target/probe/values.tsv"
```

## 完整仓库

[语句目录](../../../docs/sql-8022/README.md)按 core_review 统计，排除账号、角色及授权后为 207/207 个主题、1,295/1,295 个分支的文档复核。全目录分母下为 93.7% 和 93.8%。[新增 69 主题](../../../docs/sql-8022/core/combinations/README.md)含 325 个原分支，按历史运行与序号去重核对 2,790 步。原始概览状态与核心复核状态分别保留。

[深度库](../../../knowledge/8022/INDEX.md)原 4 个 mismatch 分布于预处理 2 个、二进制字符集 1 个、BIT 1 个。新增独立判据保留历史分歧。另见 [B03R1 修订副本和附加检查](../../phase2-8022/B03R1/README.md)，未替换封存包或调整该阶段正式进度。

```sh
python3 -B reviews/breadth-8022/combination-8022/coverage.py
python3 -B breadth-8022/tools/test_simple_cases.py
node breadth-8022/tools/test-ui.js
python3 -B reviews/phase2-8022/check_frozen.py
```

恢复上一批用例可单独使用[原 68 组归档](../verified-sql-8022/mysql-8022-sql-regression.zip)。撤下当前实测标记可先移出两份 simple-a.json 和 simple-b.json，按顺序运行 docs/sql-8022/build.py 与 reviews/breadth-8022/core-loop/Q01/rebuild_check.py --install。还原两份记录并重建即可恢复。
