# MySQL 8.0.22 实测结果与复跑

[135 项逐条定位](../../../docs/sql-8022/simple-cases/checklist.tsv) · [68 组步骤和预期](../../../docs/sql-8022/simple-cases/README.md) · [运行 A](../../../breadth-8022/tools/fixtures/simple-a.json) · [运行 B](../../../breadth-8022/tools/fixtures/simple-b.json)

2026-12-28，按用户给出的简单覆盖清单排除用户管理和连接方式。沿用此前的 135 项拆分，38 组用例直接对应这 135 项，另有 30 组专项回归。每个检查点都指到含结果行判据的步骤区间，多个检查点可共用一组初态或投影。两轮使用不同服务器 UUID，每组使用空测试库和新连接。只证明这个构建和列出的数据、会话设置及预期。未穷举语法和组合，也不改变 R6 的分支分级。

| 每轮检查 | 数量 |
|---|---:|
| 用例通过 | 68/68 |
| SQL 步骤 | 747 |
| 有结果行判据 | 349 |
| 预期错误 | 59 |
| EXPLAIN | 6 |
| 其他成功步骤 | 333 |
| 另列的清理语句 | 87 |

每步检查返回码。另有 59 步核影响行数、62 步核警告码，和上表存在重叠。计划中两步核连接节点，四步记录分区裁剪所见。两轮返回码、非计划结果行、影响行数及警告码一致。两轮均完成清理，运行器核实临时实例退出及目录移除。

## 复验发现

- [删除默认值](../../../docs/sql-8022/simple-cases/reg-check-table.md)第 8–13 步。初稿误以为可空列省略时自动填 NULL。独立复查 SHOW CREATE 后确认本构建在指定严格模式下省略 a 报 1364，原行不变，显式 NULL 可写入。此处记录回归基线，未裁定为产品缺陷。
- [在线 DDL](../../../docs/sql-8022/simple-cases/reg-alter.md)第 8 步。初稿写 1846，实际为 1845，与 R6 的 repl-alter-table-algorithm-lock.json 第 21 步一致。另核不支持的 INSTANT 加索引无残留。
- [重复索引及视图](../../../docs/sql-8022/simple-cases/reg-idx-view.md)核警告 1831 和删除后的两侧行集。另核 GROUP_CONCAT 截断 1260、创建全文索引 124、临时表回滚 1751、重复键忽略 1062。SQL_MODE 设置产生的 3135 保留诊断，两轮对比，不作为所有环境的固定预期。
- [Hash Join](../../../docs/sql-8022/simple-cases/hash-join.md)两轮均命中 Inner hash join 与 Nested loop inner join，输出相同的四对匹配。[锁定读](../../../docs/sql-8022/simple-cases/reg-locking.md)核持锁、3572、跳锁、1205 和释放后重试。[INSERT SELECT](../../../docs/sql-8022/simple-cases/reg-source-lock.md)核不同隔离级别的源行更新。等待设置为 2 秒，耗时另记，不断言精确时长。
- 其余包括四种复合分区、ANY 和 SOME 七符号、直接 LIMIT 四种负例、存储例程、22 种类型及 18 项函数。限定 DQL 已可查 Hash Join、NOT LIKE 和创建多表视图。

## 旧材料与当前范围

[历史回读审查](../readback-review/README.md)按 111 个分支去重，84 个可在指定范围复用、25 个证据有限、2 个无法判别。后两处由独立的[引擎和换名对照](../../../docs/sql-8022/simple-cases/reg-identity.md)增加区分能力。7 个分组、8 个窗口分支均有独立实测对照，保留原始 709 分支及其分级。历史快照中的“未实测”描述的是当时的进度。[此前的检索词统计](terms-before.tsv)保留供对比，按新阅读正文更新了原统计表的正文命中数。

本轮修订了不可见索引、INSERT SELECT 加锁、递归 CTE、分区边界四组预期，并保留原记录。深度库的 4 个历史不匹配、28 条分歧和全库剩余 83 个语句主题的独立文档复核不在这批验收范围。

## 复查与回退

从仓库根执行。第一条只检查已有记录，预期 135 项、68 组、两轮通过。完整版再核对阅读版、CLI 和网页。

```sh
python3 -B breadth-8022/tools/verify_runs.py
python3 -B breadth-8022/tools/test_simple_cases.py
python3 -B breadth-8022/tools/test_expectations.py --installed
python3 -B reviews/breadth-8022/readback-review/check.py
node breadth-8022/tools/test-ui.js
python3 -B reviews/phase2-8022/check_frozen.py
```

复跑使用项目 requirements.txt 内的 PyMySQL 1.1.2，需本机同构建 MySQL 8.0.22 macOS x86_64 发行目录，路径可用 MYSQL8022_BASEDIR 指定。运行器只接受固定二进制指纹，不复用现有库、数据目录或套接字。仅在临时实例中建删测试对象和测试库。默认每轮启动后限时 180 秒，最多 100 组、1,000 步，两轮串行，Ctrl+C 触发清理。输出到新的目录。

```sh
out="$(mktemp -d)/runs"
python3 -B breadth-8022/tools/run_simple.py --out "$out"
python3 -B breadth-8022/tools/verify_runs.py --dir "$out"
```

复跑不覆盖内置证据，回退只需移出该次输出目录。若要撤下实测标记，先归档 tools/fixtures 下的 simple-a.json 和 simple-b.json，再在完整仓库执行下列重建。保留设计并回到待验证状态。恢复两份文件并重建即可重新核验。避免用整库重置覆盖原有工作。

```sh
python3 -B docs/sql-8022/build.py
python3 -B reviews/breadth-8022/core-loop/Q01/rebuild_check.py --install
```
