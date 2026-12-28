# MySQL 8.0.22 · SQL 清单补充验收

[补充用例](../../../docs/sql-8022/simple-cases/README.md) · [135 项最新对照](checklist.tsv) · [原始盘点](../checklist-8022-20261228/README.md)

沿用原清单的简单覆盖口径，排除用户与授权 17 项和连接方式 6 项。原有样例 121 项，本次补入 14 项，包括三种复合分区、两张不同基表的视图、删除全文索引、默认值长度、Hash Join、相关子查询分组、NOT LIKE 和五个函数。所有新增记录是文档候选，尚未运行 SQL。样例齐备不代表全部参数、组合或实际行为已验证。

新增内容由 [用例定义](../../../breadth-8022/tools/simple_cases.py)维护，阅读版和速查库按 case_id 关联。新增判据和旧分支相互独立。后续实测须保留独立初态、逐步响应和清理记录。哈希连接若未命中预期计划，仅报告所见计划与行集，不能提升为已验证算法。

## 离线检查

在项目根执行。预期新增 14 项和 110 步检查通过，CLI、阅读页、网页数据一致，旧 20 组查询和 1,043 项页面渲染通过，1,394 项冻结文件未变。网页渲染用 DOM 测试替身检查。

```sh
python3 -B breadth-8022/tools/test_simple_cases.py
python3 -B reviews/breadth-8022/reading-1221/check.py
python3 -B reviews/breadth-8022/core-loop/Q01/check_reading.py
node breadth-8022/tools/test-ui.js
python3 -B reviews/phase2-8022/check_frozen.py
```

如需重建，在资料齐全的工作区执行下列命令。第一条只在临时副本重建并比较原始数据，核对后更新本地网页目录。第二条重建阅读版。最后一条更新本目录的对照表。

```sh
python3 -B reviews/breadth-8022/core-loop/Q01/rebuild_check.py --install
python3 -B docs/sql-8022/build.py
python3 -B breadth-8022/tools/test_simple_cases.py --write-report
```

## 回退

[integration.patch](integration.patch)仅包含本次对现有源文件的修改，不包含此前工作区的变更。先执行 `git apply -R --check reviews/breadth-8022/checklist-sql-8022/integration.patch`。检查通过且确需回退时再去掉 `--check` 执行。如有冲突，按差异单独撤回本次接入，不要覆盖后续修改。移出新增的 breadth-8022/tools/simple_cases.py、breadth-8022/tools/test_simple_cases.py、docs/sql-8022/simple_reading.py 和 docs/sql-8022/simple-cases/，再运行上述前两条重建命令。本目录可独立归档。
