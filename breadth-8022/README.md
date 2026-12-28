# MySQL 8.0.22 速查库 · 广度版 W00

从仓库直接打开 [离线查询页](index.html)，也可用 Python 3.9+ 查询，无需联网、安装服务或连接数据库。R6、深度库、手册和预编译清单保持独立。2026-12-17 建立。

## 给模型的入口

[247 组独立实测用例](../docs/sql-8022/simple-cases/README.md)按原主题或用例名检索。例如 `python3 -B breadth-8022/lookup.py 'LIST + KEY'`、`python3 -B breadth-8022/lookup.py 'Hash Join'`、`python3 -B breadth-8022/lookup.py --kind function REPLACE`。返回的 `simple_cases` 含独立初态、逐步预期和清理。按 `case_id` 去重。`verified_on_build` 只对两轮独立实测通过的用例生效，原始分支及函数预编译等级保持不变。[135 项对应步骤](../docs/sql-8022/simple-cases/checklist.tsv) · [140 组矩阵](../docs/sql-8022/simple-cases/matrix.tsv) · [组合复跑与查询差异](../reviews/breadth-8022/combination-8022/README.md)。

指定模块时也匹配补充用例的关联主题。例如 `python3 -B breadth-8022/lookup.py --module DQL "Hash Join"` 可定位 JOIN。返回的 `readback_review` 中 A 可复用，L 有限，X 无法判别。

按阅读版模块取全集可用 `python3 -B breadth-8022/lookup.py --list --module DQL`。DDL、DML 写、DQL 读分别有 47、17、25 项。旧参数 `--category DML` 仍合并读写共 42 项。离线页与命令行共用 [Q01 修正表](data/q01.json)，原始分支与证据保留原文。查看核心用例时，按 ID 读取[语句索引](../docs/sql-8022/index.jsonl)的 `core_review`。

从项目根执行。结果为 UTF-8 JSON，不设默认分页。建议先查名称，按需再调取单个原文章节。需要全部关联内容时加 `--full`，输出可能很长。

```sh
python3 -B breadth-8022/lookup.py --list --kind function
python3 -B breadth-8022/lookup.py --list --kind statement --category DDL
python3 -B breadth-8022/lookup.py --kind statement 'CREATE TABLE'
python3 -B breadth-8022/lookup.py --kind statement 'ALTER TABLE' --full
python3 -B breadth-8022/lookup.py --kind type VARBINARY --full
python3 -B breadth-8022/lookup.py --kind function SUBSTRING
python3 -B breadth-8022/lookup.py SET
python3 -B breadth-8022/lookup.py --search 生成列
python3 -B breadth-8022/lookup.py --section 15.1.20.8
python3 -B breadth-8022/lookup.py --find 'ON DUPLICATE KEY UPDATE'
python3 -B breadth-8022/lookup.py --help-topic 'INSERT FUNCTION'
```

可以把下面一段交给其他模型。

> 使用项目中的 breadth-8022/lookup.py 检索目标 MySQL 8.0.22。先列目标类别全集并保留别名，再按名称或 ID 取语法、限制和关联项。用 --section 或 --full 查原文，全文关键词可用 --find。区分同名类型、语句、函数。只在 R6 分支 citation=behavior 且条件完全吻合时引用 proof_scope，并回查 proof_refs。8.0 系列手册中后续版本条款要单列，HELP 不算实测，prepare_only 不代表已执行，未知保留待验。展示出处及未覆盖范围。

- [目录](data/catalog.jsonl)中 386 个公开内置名称含官方别名，独立列 9 个额外词法拼写、5 个本机可加载函数、20 个当前环境未识别的手册名称及 47 个运算符条目。函数预编译证据见 [两次运行](../exports/mysql-8.0.22-functions/evidence/)。不含业务库自定义函数。无结果不等于不支持。
- 37 个类型和 221 个语句及用法主题沿用 [R6](../sprint8022/output/delivery-r6.md)。部分为子句、对象或概念。分支引用级别保留，证据相对路径以 sprint8022/ 为根。详细步骤用 `python3 -B sprint8022/lookup.py --branch '13-VARBINARY#B4' --proof`。41 个字符集和 272 个排序规则是该构建的库存。
- [本地目录索引](data/sections.jsonl)包含 2,426 个 Info 节点。第 13、14、15 章分别有 55、93、251 个下级节点。按编号查原文时包含整个节点，子节点编号可继续查。已关联的章节和枚举出的变化不代表穷尽所有参数组合。版本排除 5 项沿用 R6，未对全书所有小版本差异逐项裁定。
- 使用范围见[官方声明](https://dev.mysql.com/doc/refman/8.0/en/preface.html)。本地保留完整原件，不对外发布。原件和用于浏览的本地数据放在 Git 忽略的 official/、local/ 下，Git 克隆不附带这些文件，迁移时需按许可重新取得。目录索引和工具可在仓库跟踪。当前没有推送到外部。

## 文件与复核

[来源及 SHA-256](sources.json) · [官方 PDF](official/refman-8.0-en.pdf) · [官方 Info 原件](official/mysql-8.0.info.gz) · [8.0.22 发行说明](official/news-8-0-22.html) · [隔离实例 HELP 的 688 个主题](official/help-8.0.22.json) · [统计](data/summary.json)

Info 的前言标明覆盖至 8.0.46。HELP 数据取自本地已核准 8.0.22 的 mysql.help_topic 和 mysql.help_category，使用时间以 HELP_VERSION 为准。两种资料独立，不把较新词法、参数或限制直接当作 8.0.22 结论。查询页通过本地脚本读取，不上传检索内容。发行说明原 HTML 的链接和样式可能需要联网。

```sh
python3 -B breadth-8022/verify.py
node breadth-8022/tools/test-ui.js
python3 -B reviews/phase2-8022/check_frozen.py
```

预期为两项 PASS 与 1394/1394 未变。界面检查使用 DOM 测试替身。原件齐全时可用 `python3 -B breadth-8022/tools/build.py` 重建本目录 data/ 与 local/。要再次采集 HELP，运行 `python3 -B breadth-8022/tools/extract.py /tmp/mysql8022-help-check.json`，只启动私有临时实例并在退出后清理。重采或下载不同摘要的材料应先比较版本、独立归档。回退直接使用 R6，无需还原数据或停止服务。
