# MySQL 8.0.22 与 8.0.45 测试因子

**8.0.22 已有 244 个深度因子，尚未穷尽 SQL 行为。** 2,150 个取值里，原计划直接绑定了 2,146 个，本次为剩下 4 个各补一组独立检查。语句和类型的 1,646 个原分支中，669 个有行为级证据。检索时要同时看分支、具体输入和证据等级。

[按因子看新增与变化](changes.md) · [8.0.22 目录](8.0.22.jsonl) · [8.0.45 目录](8.0.45.jsonl) · [新增与变化的因子及取值](factors.jsonl) · [逐步 SQL 和两端判据](cases.jsonl) · [覆盖统计](summary.json)

## 如何选择版本

只维护 **8.0.22** 和 **8.0.45**。标记 **8.0.45 新增** 表示相对 8.0.22 增加的测试能力或条件，包含既有语句新增的选项和执行路径，不表示首次发布于该补丁。**8.0.45 变化** 标记已有用法的结果、限制或诊断变化。没有把两个端点之间的版本逐个建库，也没有假定旧行为在新端全部保持。

| 目录类别 | 8.0.22 | 8.0.45 | 读法 |
|---|---:|---:|---|
| 测试因子 | 244 | 284 | 保留基线计划，另加 30 个新增因子和 10 个变化因子 |
| 语句及用法主题 | 221 | 226 | 补入不可见列、自动生成的不可见主键、INTERSECT、EXCEPT、CHANGE REPLICATION SOURCE TO |
| 类型 | 37 | 37 | 原类型分支沿用为设计输入，按用例核新端表现 |
| 公开内置函数名 | 386 | 393 | 各有一个预编译通过的写法。新增 6 个空间函数和 SOURCE_POS_WAIT 另有执行检查 |
| 可加载函数名 | 12 | 23 | 默认实例 5 → 13，另加载组复制插件后增加 7 → 10 |
| 额外词法拼写 | 9 | 9 | 单列，不重复计入内置函数 |
| 运算符条目 | 47 | 47 | 每项补测一个代表输入，包括一元与二元减号和两种等号 |
| 字符集 | 41 | 41 | 同一三字节字符集的规范名由 utf8 变为 utf8mb3 |
| 排序规则 | 272 | 286 | 按编号对齐 28 个改名项。新增 14 项均核对大小写和尾空格 |

同一用例可关联多个主题，以上各类不能相加计算测试用例数。基线 244 个因子按原 ID 检索，取值和断言保留旧版含义。新增的 40 个因子共 101 个取值，其中 87 个关联执行用例，11 个只检查可加载函数注册和预编译，3 个 NDB 取值只有文档依据。

### 8.0.45 新增

- **27 个可执行因子，73 组用例。** 包括任意位置 INSTANT 加列、删列与行版本上限，不可见列与唯一键，GIPK 开关，集合运算的 NULL 和重复计数，派生表条件下推，XA 准备后跨会话提交或回滚。部分检查专门验证拒绝路径。
- **2 个可加载函数因子，11 个名称。** [函数清单](functions.tsv) 区分默认注册与组复制插件注册。原先 20 个未识别名称中，7 个在旧端加载插件后已存在，7 个是新增内置名，6 个是新增可加载名。另外从目标端的注册表补出 5 个 InnoDB 函数。
- **1 个 NDB 因子，3 个取值。** 两个构建均无 NDB，保留 COPY 并发写检查和建表、修改列的 BLOB 内联设置，未执行。原有 14 个版本排除 DDL 选项已逐一对账，其他 11 项有补测入口。见[选项映射](options.tsv)。

### 8.0.45 变化

10 个因子、14 组检查。包括 INTERSECT 作裸标识符、JSON_TABLE 列名大小写、DATE_ADD 的协议类型、STR_TO_DATE 非法月日、BINARY 诊断、字符集名称等。初探时 8.0.22 的临时连接中断，未定位具体触发语句。最终检查中 MATCH 与 ROLLUP 组合、127 和 128 个窗口的边界仅核验 8.0.45，旧端对应步骤标为未执行。单端结果不能用来推断旧端行为。

## 8.0.22 查漏

| 核对范围 | 已核对内容 | 缺口与限制 |
|---|---|---|
| [深度取值](levels.tsv) | 2,150 项含 272 个动态生成的字符集与排序规则配对。按用例及实体绑定去重 | 4 项未直接绑定，已补 CHAR_LENGTH、IS NULL、Warning 1048、Error 1146 的独立检查。原有观察语句可能已使用它们 |
| [语句复核](../../docs/sql-8022/README.md) | 文档复核 207/221 个主题、1,295/1,381 个语句分支 | 沿用仓库范围，14 个用户、角色与权限主题只保留目录，连接方式不单独扩展 |
| [原分支](gaps.tsv) | 语句和类型共 1,646 个分支，669 个具备 behavior 引用 | 其余 977 个中有 777 个观察、119 个候选、69 个待验、12 个受限。独立补测不改变原分支等级 |
| [组合设计](../../reviews/breadth-8022/combination-8022/branch-plans.jsonl) | DDL、DML、DQL 共 89 个主题均关联实测用例，709 个原分支均有检查设计 | 一条用例关联某个主题，不能证明该主题下每个选项与组合均已执行 |

## 两轮复跑

[构建及证据摘要](builds.json) · [逐例判定](deep.tsv) · [VALUES 对照](values.tsv) · [压缩原始记录](evidence/)

| 套件 | 8.0.22 | 8.0.45 |
|---|---|---|
| 深度计划 2,219 例，沿用旧端判据 | 2,005 符合、210 观察、4 不匹配 | 1,968 符合、210 观察、41 不匹配 |
| 组合回归 247 组，沿用旧端判据 | 247 组通过 | 246 组通过，1 组旧判据不适用 |
| VALUES 直接形式和派生表 | 40 对中 28 对结果不同 | 同样 28 对结果不同 |
| 本次补测 139 组 | 137 组有执行步骤，共 261 步，跳过不适用或未测步骤 | 73 组新增、14 组变化、52 组共有，共 388 步，两轮通过 |

- 旧端 4 项不匹配涉及预处理语句的两个参数场景、binary 配对元数据和 BIT 读回。两版均保留。新端多出的 37 项来自 5 个字符集别名用例、28 个排序规则配对、4 个类型同义词用例。校验程序逐格核对旧端实际行与新端规范名和库存数，保留原判定。不能把这些差异直接算成产品缺陷。
- `reg-rare-engine` 在旧端预期 `ALTER INSTANCE RELOAD KEYRING` 返回 1064。目标端返回 4035，原回归停在这一条。补测 `pair.keyring` 用相同 SQL 和分版本判据跑到末步，验证了无已配置组件时的错误和实例版本。未验证组件重载成功。
- 8.0.22 为 Community x86_64，8.0.45 为 Homebrew arm64。结论限定这两套构建与记录的配置。只在临时目录、私有 socket、禁用网络和 binlog 的实例执行。没有启动复制组或连接真实来源。7 个组复制函数在新端已注册，但离线插件状态下 PREPARE 返回 1123。保留该结果，不推断函数可执行。
- [库存差异](inventory.tsv) 比较系统变量、状态量、关键字、元数据表和 HELP 名称。HELP 增加或变量改名只表示清单变化。没有据此提升 SQL 支持等级。库内历史问题和旧的 8.0.45 样本不参与复跑统计。

## 离线使用

在仓库根目录运行。新命令默认查 8.0.45，原 `lookup.py factors`、`claims`、`coverage` 和 `breadth-8022/lookup.py` 保持 8.0.22 口径。

```sh
python3 -B lookup.py versions --summary
python3 -B lookup.py versions --version 8.0.22 --kind statement --module DDL
python3 -B lookup.py versions --version 8.0.45 --kind factor --new
python3 -B lookup.py versions --kind factor --changed
python3 -B lookup.py versions --kind factor fac.8045.gipk --full
python3 -B lookup.py versions --kind case --new --module DQL
python3 -B lookup.py versions --kind case pair.instant-drop --full
python3 -B lookup.py versions --kind function --new
python3 -B lookup.py versions --kind option --search AUTOEXTEND_SIZE
python3 -B lookup.py versions --kind inventory --module variables --new
```

- 两个版本目录用 `id` 区分重名类别，`source_id` 指向[原目录](../../breadth-8022/data/catalog.jsonl)。按 `probes` 查独立补测，按 `simple_cases` 查[组合回归](../../docs/sql-8022/simple-cases/index.jsonl)。`--kind option` 只列从 1,288 个原选项中筛出的 26 个显式涉及后续版本的选项及 14 个 DDL 排除项，两组可能重叠。`#O` 后为原选项的 1 起始序号。
- `cases.jsonl` 每组使用新库和新会话，A、B 为不同连接。逐步取 `expect` 中对应版本的值。整数为期望错误码，0 为成功，数组为按顺序逐行核对的结果，对象指定诊断、类型码、行集或执行计划片段。顶层 null 为未执行，行内 null 为 SQL NULL。组末关闭会话并删除测试库，实例级对象随临时目录清理。
- `evidence/base-<版本>-<轮次>.json.gz` 中 `deep` 和 `simple` 按用例 ID 检索。`functions` 保留原预编译模板的结果，`typed` 与 `plugin` 使用带类型的调用参数。可加载函数以对应注册环境和指定写法为准。`delta` 文件按 `probes` 下的 ID 和步骤序号回查。

## 复核与复现

```sh
python3 -B -m tools.sql_versions.build
python3 -B -m checks.sql_versions
```

上述校验只读随库文件，核对八个实例的版本、二进制摘要、实例 UUID 和清理状态，逐一检查补测判据并重算目录与缺口。重建派生表用 `python3 -B -m tools.sql_versions.build --write`，不改动原证据。

实机复跑需要 PyMySQL 和 [builds.json](builds.json) 中锁定的两个二进制。可通过 `MYSQL8022_BASEDIR` 和 `MYSQL8045_BASEDIR` 指定对应发行目录。使用独立的新输出目录，禁止回退到系统服务。

```sh
d=$(mktemp -d)
python3 -B -m tools.sql_versions.collect base "$d/base"
python3 -B -m tools.sql_versions.collect delta "$d/delta"
mkdir "$d/evidence"
cp "$d/base/"*.gz "$d/delta/"*.gz "$d/evidence/"
python3 -B -m tools.sql_versions.build --evidence "$d/evidence"
```

资料按 [MySQL 8.0 手册](https://dev.mysql.com/doc/refman/8.0/en/)、[内置函数与运算符表](https://dev.mysql.com/doc/refman/8.0/en/built-in-function-reference.html)、[8.0.22 发行说明](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html)、[8.0.45 发行说明](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-45.html)及两端源码标签核对。每个补测条目带相关手册链接。系列手册只用于确定候选项，版本判断以标注的实测范围为准。
