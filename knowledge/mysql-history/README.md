# MySQL 8.0.22 至 8.0.41 历史问题与因子缺口

[打开离线检索](index.html) · [按版本清点](versions.tsv) · [逐单对照](issues.tsv) · [因子卡](cards.md) · [旧库命中](audit.tsv) · [差异 SQL](differences.md) · [手工计划](manual.md)

**结论**　原库能检出普通多值唯一键，仍漏掉了多种组合。特别值得回归的是只用复合键的前导列、数组为空时的查询、降序主键的索引合并、改表后的函数重准备，以及预编译聚合从有结果变回空集。本层不会改写原库封存状态。

[开源问题触发场景简表](bug-scenarios.tsv) 共 1,937 行。1,922 条发行说明按条目保留，23 份公开报告中有 8 份按编号合并到对应条目，其余 15 份单列。筛选条目 ID 以 `8.0.` 开头的行可限定到这 20 个版本的发行说明。以 `BUG-` 开头的行列出报告版本，部分超出此区间。

“MySQL 开源问题”表示来源为 MySQL 官方公开资料。请按“记录性质”区分修复、其他变更和公开报告的官方判定。场景用 `×` 连接相关条件，信息有限时只保留已知线索。测试设计时用条目 ID 回查逐单对照表中的检查点和因子覆盖情况。

## 范围与编号

使用 [MySQL 8.0 官方发行说明](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/) 的 20 个版本页，含 [8.0.22](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html) 和 [8.0.41](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html)。[来源定位表](sources.tsv) 逐条存放版本、官网链接和编号。[原始提炼](notes/) 对应每条的类别、触发因素与独立检查点。用版本页中列出的编号搜索原文，未编号条目按栏内顺序定位。

|范围|记录数|如何计数|
|---|---:|---|
|F 修复说明|1,605|Bugs Fixed 每个顶层条目一行，保留 8.0.30-F026 和 8.0.41-F028 两条未编号说明|
|E 同页其他章节|317|仅纳入括号内标有 Bug 编号的变更，单独从 001 编号|
|合计|1,922|关联 2,627 个去重编号。排除正文顺带提到的旧编号及 References，一条说明可以关联多个编号|
|独立核查的公开报告|23|[报告快照](reports.tsv) 保留状态和报告版本，与发行说明有重叠，不能直接相加|

本次完成了所列栏目逐条整理。范围不含 [MySQL Bugs](https://bugs.mysql.com/) 全站所有未关闭、未发布或非公开工单。发行说明的数字包含内部编号，不能全当公开工单访问。报告状态以查阅时为准。比如 [#109544](https://bugs.mysql.com/bug.php?id=109544) 标为 Not a Bug，仍值得验证 REPLACE 元素顺序和失败原子性。发布修复的版本不能推导出所有受影响版本。

[扩展检索队列](queue.tsv) 是 8.0.11 至 8.0.46 及 8.4.0 至 8.4.9 共 46 页中按主题筛出的线索，有重叠和漏检。它只用于发现邻近线索，未进入以上分母。完整的 20 版逐单表使用独立提取流程，不受关键词筛选限制。

## 原库有多少证据

[逐单对照](issues.tsv) 里每条都有 trigger、oracle、分类、比库状态和下一步。原库 SQL 搜索和文档检索彼此独立。下表是按原库比对结果分派的工作，尚未扣除新增用例。

|范围|补组合证据|复核语义与判据|补触发条件|合计|
|---|---:|---:|---:|---:|
|SQL|421|183|56|660|
|事务|45|6|21|72|
|存储|181|27|102|310|
|小计|647|216|179|1,042|

另有 880 条涉及复制、运维、构建、安全、接口等，保留原始范围与核验建议，按专项环境核对。未新增账号管理或连接方式用例。全部 1,922 条中有 508 条在三类检索中均未定位到候选，SQL 类占 30 条。此数字受术语和样本限制，不能当作精确的漏测数量。

- **catalog** 给出最多三个相关目录 ID。**doc_term / doc** 从 221 个语句主题、56 个原知识库 Markdown 文件和 709 条分支计划所在文件中检索低频同词或连续四个汉字，列出一处定位。文档也可能只写了缺口。
- **terms** 是从触发描述提取的特征。**anchor / steps** 定位旧库的一处优先候选与各词首次出现的语句序号，按有效非空 SQL 从 1 编号。**missing_in_anchor** 只描述这个样本缺少的特征。一个词的首次出现和同语句命中的位置可能不同。
- **同语句候选** 142 条，**同组候选** 97 条。语法命中不能证明数据分布、时序、会话、构建、访问路径或断言与历史问题一致。**探针文件共现** 153 条，文件内可能混有多个独立实验。
- **单项命中** 426 条，**部分特征** 167 条，**仅目录相关** 23 条，**样本未检出** 257 条，**无可比 SQL 标签** 657 条。内部实现、构建和配置问题经常不含 SQL 入口，查看 trigger 和 oracle 核定条件。缺少精确语句的记录不会凭空补造官方复现。
- **cards** 是同一来源启发的深入设计，目前关联区间内 56 条说明。原文明确提到多值索引的 16 条均已关联。更多卡片来自区间外和独立公开报告。**action** 基于类别、是否具备可比特征和命中级别进行初筛。

## 样本与新增组合

比较基线为主仓库 `2b2dfb9` 加本地历史证据，另列传输包 `fb3ae4d`。按[样本统计](scope.json)核对 1,043 个目录项及 3,362 组旧库 SQL。simple 指 247 个独立回归，values 指 9 个观察，screen 指 89 组 DDL 路径，deep 指 627 份运行中按用例 ID 和 SQL 序列去重的 2,381 组记录，probe 指 636 个历史探针文件。打包版不含这些旧库原始文件。

[组合规则](factors.tsv)中每条签名由正则组成，双分号表示同一组内全部子条件都要出现，允许来自不同语句。独立比较 700 项 DDL 传输任务，14 项容量计划只计初态与 DDL。所有匹配均为文本线索，可能包含预期失败或未执行的 SQL。

- 76 张组合卡中，61 张在旧库没有命中所定义的 SQL 组合，15 张有候选。61 张缺口中 49 张有本次关联实测，12 张留在手工计划。卡片清单是重点抽查，不能外推为全库缺失比例。
- 61 张卡关联本地用例，另外 15 张是精确并发阶段、跨版本及环境观察计划。卡片与用例是多对多关系，不能按行合计。同一组的正向、反向和去条件对照都列入关联。`signature_hits` 单独列出真正匹配签名的设计数。
- [用例定义](cases.jsonl)共 799 例，其中 532 例与多值索引有关。`write` 的 216 例为 3 种键序 × 3 种 DDL 前置 × 8 种写入 × 3 种事务结局。`build` 的 108 例为 3 种键序 × 2 种建键入口 × 3 种算法路径 × 6 种存量数据。`page` 的 72 例为 2 种键序 × 2 种唯一性 × 3 种谓词 × 2 种排序 × 3 个 LIMIT。其他用例按定义逐个列出。
- [新建多值索引](https://dev.mysql.com/doc/refman/8.0/en/create-index.html) 与已有多值唯一键上再执行其他 DDL 分开验证。前者的在线拒绝不能证明并发回放。上游[在线 DDL 限制](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-limitations.html)涉及日志中的瞬时重复，目标产品修复的验收口径另核。C01 至 C06 必须有阶段证据。

## 两轮基线差异

[逐例结论](results.tsv)中，两台新建的本机隔离实例均为同一固定 MySQL 8.0.22 构建。每轮实际执行 7,610 个用例步骤，750 例符合预期，49 例在两轮的同一步出现相同偏差。清理和辅助查询独立统计。保留[第一轮](proof/a.json.gz)及[第二轮](proof/b.json.gz)原始记录。符合预期包括应当报错的负例。差异数量按用例计，不能视为独立缺陷数，更不能视为历史工单的完整复现率。

|重点用例|对照|两轮观察|
|---|---|---|
|`natural-first-1-auto-rows`|复合多值唯一键，按租户查，忽略索引得 1、2、3|默认选 um 得 1、1、2、2。空数组行丢失，其他行重复|
|`page-solo-0-member-DESC-4`|MEMBER OF 倒序应得 5、3、1|指定索引只返回 5|
|`merge-DESC-AND-0`|禁用合并得 7、28、77|计划确认为 index_merge，交集返回空。另有并集重复行|
|`function-JOIN`|改表后直接连接计数为 1|重新调用函数得 6|
|`emptyps-SUM`|无命中、有命中、无命中，最后直接查询为 NULL|第三次 EXECUTE 仍得 1|

另见 [49 条逐步差异](differences.md)。小数与字符串的 DELETE 对照保留事务内、回滚后两次结果，需单看 DELETE 的实际计划，不能据 SELECT 计划断言写操作用相同索引。REPLACE 返回 1032 时原始运行停在调用步骤，后续归属并未执行，不能据此证明原子性。调试、复制、升级、长稳和修复目标环境未做实测。

## 查询与复核

在仓库根目录执行。命令行使用 Python 3.9 或更新版本。检索和离线校验无需连接数据库。

```sh
python3 -B lookup.py history --kind issue --version 8.0.41 --limit 0
python3 -B lookup.py history --kind issue --category SQL 部分特征
python3 -B lookup.py history 106207
python3 -B lookup.py history --diff M05
python3 -B lookup.py history --case merge-DESC-AND-0
python3 -B knowledge/mysql-history/publish.py --check knowledge/mysql-history/proof
```

离线包内用 `python3 -B knowledge/mysql-history/history.py` 代替 `python3 -B lookup.py history`。检索可加 `--json`。离线校验预期显示双轮符合 750、双轮差异 49，并检查独立实例、构建、设计摘要、实际步骤、首个差异和清理。

本地复跑沿用仓库的 PyMySQL 与固定发行版，设置 `MYSQL8022_BASEDIR` 指向相同构建。脚本只启动临时目录下的私有 socket 实例，每例创建并清理测试库，禁用网络。单轮超时默认 300 秒，可按 Ctrl+C 中止。内置回放在发现差异时仍完成两轮并返回 1，先检查输出是否齐全，执行环境或校验错误也会非零退出。

```sh
python3 -B knowledge/mysql-history/replay.py --out runs/history-new
python3 -B knowledge/mysql-history/publish.py --check runs/history-new
```

重建资料需要完整原仓库、本地历史运行目录与源页 HTML。先用 `releases.py --urls` 查看版本页及预期文件名，在临时工作副本内执行下列命令。页面结构或数量改变时，先核查来源和逐条笔记对应关系。无传输包时可省略 `--pack`，输出会标明未查。

```sh
python3 -B knowledge/mysql-history/releases.py /path/to/official-html
python3 -B knowledge/mysql-history/compare.py --pack ../db-test-transfer/ddl-unique/pack
python3 -B knowledge/mysql-history/publish.py
```

回退时移除本次新增的 `knowledge/mysql-history/` 副本及本次生成的独立包，撤回 README、需求设计提示词及 lookup.py 的历史检索入口即可。原 SQLite、封存证据和既有传输包均未修改。
