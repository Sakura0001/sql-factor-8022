# 补丁级功能差异登记 · MySQL 8.0.22

- 任务卡：B05「整理补丁级功能差异」
- 目标版本：**MySQL 8.0.22**（tag `mysql-8.0.22`，commit `ee4455a33b10f1b1886044322e4893f587b319ed`；发行说明标题 `Changes in MySQL 8.0.22 (2020-10-19, General Availability)`）
- 文档状态：**候选登记，未经规划方验收**
- **本卡不计实测**：以下全部条目来自发行说明与上游源码，**不是 8.0.22 的实测结论**。任何“8.0.22 会如何表现”的表述都必须由目标实例实测后才能升级为结论。
- 编制时间：2026-12-13（Asia/Shanghai）
- 适用读者：B04（清单排除项）、B30（覆盖台账）、各主题 D/C 卡（`S-prepare-*`、`T-charset-*`、`O-column-invisible-version`、`S-query-parentheses`、`S-union-duplicates`、`S-window-*`）、规划方复核

---

## 0. 读法与强制规则

1. 每条差异固定包含：**主题 / 版本（8.0.22 之前 · 8.0.22 · 8.0.22 之后）/ 来源 / 结论 / 建议对照 / 证据等级 / 状态**。
2. “结论”只描述**发行说明或源码如何记载**，不得写成目标版本的行为事实。
3. “建议对照”是**未执行**的对照实验设计，用于后续 D/C/E 卡；执行前不得引用为结果。
4. **8.0.23 起引入的不可见列不进入 8.0.22 正例基线**（本卡验收要求，见 §2.3 与 §4）。
5. 证据等级：`发行说明`（官方原文） / `源码`（tag + 文件 SHA256 + 行号） / `存档`（第三方保存的官方页面） / `推导`（由源码按规则计算，需实测复核） / `历史`（8.0.45 快照，仅作对照）。
6. 与手册、源码、历史记录存在差异时，**保留双方依据并标待复核**（§5），不得自行消除。

---

## 1. 来源与可取得性

### 1.1 本环境限制

`dev.mysql.com` 与 `downloads.mysql.com` 的 HTML 页面在本环境**全部返回 HTTP 403**（Akamai “Technical Difficulties”，3988 字节；已尝试 `-L`、浏览器 UA、`--compressed`）。因此发行说明改用下列两个来源，并分别标注等级。

### 1.2 发行说明来源（Oracle 官方文档镜像，一手）

`https://docs.oracle.com/cd/E17952_01/mysql-8.0-relnotes-en/news-8-0-<ver>.html`

| 版本 | HTTP | 抓取时间 (UTC) | 字节 | SHA256 |
|---|---|---|---:|---|
| 8.0.21 | 200 | 2026-12-13T11:15:44Z | 166,611 | `67f75abc3763c9fe19e708cfd7d66a26c0421f571bcdaf797a6e07f19f7caf08` |
| 8.0.22 | 200 | 2026-12-13T11:15:46Z | 132,109 | `19045f884a58232a962206a566710f26448249ed27a0af7d48292010a2591027` |
| 8.0.23 | 200 | 2026-12-13T11:15:48Z | 118,356 | `1de89e811e3799fca612e45230809aded219663bfc34c66788b437b6b2aa3176` |
| 8.0.24 | 200 | 2026-12-13T11:15:50Z | 114,913 | `e87460fd3d9bdd518591d47fefea8cc378f5dfa21da587774556aba0e6436114` |
| 8.0.31 | 200 | 2026-12-13T11:15:59Z | 96,362 | `b09a5e66f12c551e8d800f84cde93f5fad3718110f81c8fb5826b37254a01a90` |

主线程已独立重新抓取上述 5 个页面，SHA256 与上表**逐项一致**，并逐条复核了本文引用的英文原句（§8 给出复核命令）。

### 1.3 发行说明存档（Wayback，`/web/<ts>id_/`，非一手托管）

| 页面 | 快照 | SHA256 |
|---|---|---|
| 8.0.22 | `20201021222942` | `fe49de3b60ce224e7168f02843a22c282820b78a0d34309d4c0de092f517975c` |
| 8.0.22 | `20220119034429`（B01 使用） | 见 `contracts/target.md` §4 |
| 8.0.23 | `20210118124728` | `3d1a04d132bbc670393ee438ccbc9e00c7a5c1e7b6a33255816483da8d141cdf` |

### 1.4 上游源码来源

tag → commit（`git ls-remote`，2026-12-13）：

| tag | commit |
|---|---|
| `mysql-8.0.21` | `f8cdce86448a211511e8a039c62580ae16cb96f5` |
| `mysql-8.0.22` | `ee4455a33b10f1b1886044322e4893f587b319ed` |
| `mysql-8.0.23` | `7ed30a748964c009d4909cb8b4b22036ebdef239` |
| `mysql-8.0.24` | `3e90d07c3578e4da39dc1bce73559bbdf655c28c` |
| `mysql-8.0.29` | `8d8c986e5716e38cb776b627a8eee9e92241b4ce` |
| `mysql-8.0.31` | `a246bad76b9271cb4333634e954040a970222e0a` |

本文引用的关键文件 SHA256（8.0.22 / 8.0.21 / 8.0.23 / 8.0.24 / 8.0.29 / 8.0.31）：

| 文件 | tag | SHA256 |
|---|---|---|
| `sql/sql_yacc.yy` | 8.0.21 | `c24e5b3b35fbb1acfc3b2014ed09d6541316bfa78d1189939b4a446dbb559b06` |
| `sql/sql_yacc.yy` | 8.0.22 | `9ac373d454addf76050c43ffcd618bd55f3bea201dc00d4fe329098ef5cd7e45` |
| `sql/sql_yacc.yy` | 8.0.23 | `d4ef568b7ac79d34bd800ca63d561fca28d16bb78f616dd9ced15bb22feea818` |
| `sql/sql_yacc.yy` | 8.0.31 | `94c4adf5bd24efc700d932a0e9db3d0ec84e8fc6879c382702214885f3a23b90` |
| `sql/item_sum.cc` | 8.0.21 | `e79b9651a3a53fc0091159c1562f95013b33e8a09953f47cc54b2927fe645ea7` |
| `sql/item_sum.cc` | 8.0.22 | `c86f866aeba17506d6fdb98f32f334484fca8323169c97e7ee5c77387d5ceacc` |
| `mysys/charset.cc` | 8.0.22 | `119c2c60d518536dddf12540fa1e2c053ff1e8988077c188b476931550f36bd0` |
| `sql/window.cc` | 8.0.22 | `0460e9b0e4065e6603dc1f1963b3504c4a8950396071291db39a03f70edf0838` |
| `share/messages_to_clients.txt` | 8.0.22 | `612b0a074a3d64085af1ff63e5352ccf5f34371494e7eb1d431d57de0ccb9fe4` |
| `share/messages_to_clients.txt` | 8.0.45（仅用于方法验证） | `ead6a3ca10a8b08710f434d8eb634100722b3dffe43a122492055acd9d1401ba` |

### 1.5 错误号推导方法（`推导`，已用实测锚点验证）

`mysqld_error.h` 为构建期生成、不在源码仓库中，因此错误号必须由 `share/messages_to_clients.txt` 复刻 `comp_err` 的顺序编号规则得到：

1. 遇到 `start-error-number N` 开始编号；遇到 `end-error-number` / `start-warning-number` / `reserved-error-section` 结束当前段。
2. 段内**每个顶层符号行**（`ER_*`、`OBSOLETE_ER_*`、**`WARN_*`、`OBSOLETE_WARN_*`**）各占一个号。
3. 早期只匹配 `ER_`/`OBSOLETE_ER_` 的做法会漏掉 `WARN_*`（例如 `WARN_DATA_TRUNCATED`），导致 12xx 之后整体偏移 1。

**方法验证**（用 8.0.45 源码推导，与 `evidence/mysql-8.0.45/cases.jsonl` 中真实观测到的错误/警告号逐项比对）：

| 观测号（8.0.45 实测） | 观测消息 | 推导符号 | 推导号 | 一致 |
|---|---|---|---|---|
| 1074 | Column length too big … | `ER_TOO_BIG_FIELDLENGTH` | 1074 | ✅ |
| 1118 | Row size too large … | `ER_TOO_BIG_ROWSIZE` | 1118 | ✅ |
| 1265 | Data truncated for column … | `WARN_DATA_TRUNCATED` | 1265 | ✅ |
| 1287 | 'dec8' is deprecated … | `ER_WARN_DEPRECATED_SYNTAX` | 1287 | ✅ |
| 1406 | Data too long for column … | `ER_DATA_TOO_LONG` | 1406 | ✅ |
| 3105 | 生成列显式赋值被拒 | `ER_NON_DEFAULT_VALUE_FOR_GENERATED_COLUMN` | 3105 | ✅ |
| 3763 | 生成列表达式含不允许函数 | `ER_GENERATED_COLUMN_NAMED_FUNCTION_IS_NOT_ALLOWED` | 3763 | ✅ |
| 3778 | 'utf8mb3_general_ci' is a collation of the deprecated character set UTF8MB3 … | `ER_WARN_DEPRECATED_UTF8MB3_COLLATION` | 3778 | ✅ |
| 4079 | 'dec8_swedish_ci' is a collation of the deprecated character set dec8 … | `ER_WARN_DEPRECATED_COLLATION` | 4079 | ✅ |

9 个锚点全部一致，方法可用。**按同一方法推导的 8.0.22 编号**（仍标 `推导`，必须在真实 8.0.22 实例上复核）：

| 符号 | 8.0.22 推导号 | 8.0.45 推导号 |
|---|---:|---:|
| `ER_DEPRECATED_UTF8_ALIAS` | **3719** | 3719 |
| `ER_DEPRECATED_NATIONAL` | **3720** | 3720 |
| `ER_INVALID_DEFAULT_UTF8MB4_COLLATION` | **3721** | 3721 |
| `ER_WARN_DEPRECATED_UTF8MB3_COLLATION` | **3778** | 3778 |
| `ER_WARN_DEPRECATED_SYNTAX` | 1287 | 1287 |
| `ER_NOT_SUPPORTED_YET` | 1235 | 1235 |
| `ER_WRONG_ARGUMENTS` | 1210 | 1210 |
| `ER_PARSE_ERROR` | 1064 | 1064 |
| `WARN_DATA_TRUNCATED` | 1265 | 1265 |
| `ER_WARN_DEPRECATED_COLLATION` | **不存在** | 4079 |

> 修正记录：调研初稿曾按“只计 `ER_*`”的规则得出 `ER_DEPRECATED_UTF8_ALIAS=3718`、`ER_DEPRECATED_NATIONAL=3719`、`ER_WARN_DEPRECATED_UTF8MB3_COLLATION=3777`。主线程用 8.0.45 实测锚点复核后确认该规则漏计 `WARN_*`，正确值见上表（**差异已保留并修正**，见 §5.4）。

---

## 2. 五类差异

### 2.1 预处理参数（prepared statement 参数 / 占位符）

| ID | 版本 | 来源 | 记载内容 | 建议对照（未执行） | 证据等级 | 状态 |
|---|---|---|---|---|---|---|
| A1 | **8.0.22 引入**（8.0.21 无） | 8.0.22 发行说明 *Optimizer Notes → Important Change*（Bug #48612 … WL #9384）；源码 `sql/item.h`/`sql/item.cc`（`propagate_type` 8.0.21=0 处，8.0.22=5/1 处）、`sql/sql_resolver.cc:837` `SELECT_LEX::resolve_limits()`（8.0.21 无） | 语句只在 `PREPARE` 时准备一次（存储过程内语句只在首次执行时准备一次）；参数与被读取的用户变量类型在**准备时确定并跨执行保持**（除非 reprepare）；`ORDER BY ?` 传整数 N **不再**按第 N 个 select 项排序；`LIMIT`/`OFFSET` 通过参数或用户变量传**浮点数被明确禁止**；无上下文信息的参数按**默认字符集的字符串**（非二进制串）处理 | 8.0.22 与 8.0.21 各执行：`PREPARE s FROM 'SELECT 1,2 ORDER BY ?'; SET @a=2; EXECUTE s USING @a;`（8.0.22 预期不排序）；`PREPARE s FROM 'SELECT * FROM t LIMIT ?'; SET @a=1.5; EXECUTE s USING @a;`（8.0.22 预期报错）；`PREPARE s FROM 'SELECT ?';` 绑定整数/文本/NULL 比较字段类型 | 发行说明 + 源码 | candidate |
| A2 | 8.0.22 之前 | 8.0.21 发行说明（`grep -ci prepared` = 0）；8.0.21 源码无 `propagate_type` / `resolve_limits`，但已有 `?` 出现在 `LIMIT` 与窗口帧边界 | 8.0.21 不具备 A1 的类型传播与限制 | 同 A1，作为对照侧 | 发行说明（负向）+ 源码 | candidate |
| A3 | 8.0.22 存在回归，**8.0.23 修复** | 8.0.23 发行说明 *Bugs Fixed → JSON*（Bug #101284, Bug #32063203） | 8.0.22 的“只准备一次”改动使 JSON 函数的动态参数被全部当作 `MYSQL_TYPE_JSON`；8.0.23 恢复 `MEMBER OF()` 首参与 `JSON_INSERT/REPLACE/SET/ARRAY_APPEND/ARRAY_INSERT` 的第 3、5、7… 个奇数位参数按 JSON 值处理 | 8.0.22 与 8.0.23 各执行 `PREPARE s FROM 'SELECT JSON_SET(?, ?, ?)';` 并分别绑定 JSON 值与 JSON 文档，比较结果与诊断 | 发行说明 | candidate |
| A4 | 8.0.22 存在缺陷，**8.0.24 修复** | 8.0.24 发行说明 *Bugs Fixed*（Bug #32002844） | `CAST(? AS YEAR)` 的类型传播未执行，导致执行失败 | 8.0.22 执行 `PREPARE s FROM 'SELECT CAST(? AS YEAR)'; SET @a=2020; EXECUTE s USING @a;`（8.0.22 预期失败；8.0.24 预期成功） | 发行说明 | candidate |
| A5 | **8.0.31 修复** | 8.0.31 发行说明 *Bugs Fixed*（Bug #33521861） | 带参数的预处理语句可能更新失败，而同样语句直接执行可更新；修复方式为参数赋予默认类型（无上下文时隐式给字符串类型），建议用 `CAST` 包裹 | 8.0.22/8.0.31 各执行同一条带参数的 `UPDATE` 并比较受影响行数与诊断 | 发行说明 | candidate |
| A6 | 8.0.23 / 8.0.24 相邻修复（背景） | 8.0.23（Bug #32131022 等；Bug #32077842 等）、8.0.24（Bug #32122078, Bug #32393265） | 存储程序相关预处理内存问题、合法排序规则混用报错、可加载函数参数中的窗口函数求值时机 | 记录为背景，不作为 8.0.22 基线 | 发行说明 | candidate |

相关主题包：`S-prepare-arity`、`S-prepare-context`、`S-prepare-variable`、`S-prepare-ddl`、`S-prepare-lifecycle`、`S-fn-bind`。

### 2.2 字符集别名（utf8 / utf8mb3 / utf8mb4_0900_*）

| ID | 版本 | 来源 | 记载内容 | 建议对照（未执行） | 证据等级 | 状态 |
|---|---|---|---|---|---|---|
| B1 | 8.0.21 与 8.0.22 **相同**（非 8.0.22 差异） | 8.0.22 `share/messages_to_clients.txt`（`ER_DEPRECATED_UTF8_ALIAS`、`ER_DEPRECATED_NATIONAL`、`ER_INVALID_DEFAULT_UTF8MB4_COLLATION`、`ER_WARN_DEPRECATED_UTF8MB3_COLLATION` 四个符号在 8.0.21 与 8.0.22 均存在，文件行位置相同）；编号见 §1.5 | 8.0.22 已具备 utf8 别名弃用警告（推导号 **3719**）、`NATIONAL/NCHAR/NVARCHAR` 弃用警告（**3720**）、非法 utf8mb4 默认排序规则错误（**3721**）、utf8mb3 排序规则弃用警告（**3778**） | 8.0.22 上 `CREATE TABLE t(a CHAR(1)) CHARACTER SET utf8;` 观察是否出现 3719；`CREATE TABLE t(a CHAR(1)) COLLATE utf8mb3_general_ci;` 观察是否出现 3778；**必须实测编号** | 源码 + 推导 | candidate |
| B2 | 8.0.22 现状 | 8.0.22 `mysys/charset.cc:515–518`（`get_charset_name_alias`：`utf8mb3` → `"utf8"`）；`include/m_ctype.h:427` `#define MY_UTF8MB3 "utf8"`；`strings/ctype-utf8.cc` 中字符集名为 `utf8` | **8.0.22 中 `utf8` 是规范名、`utf8mb3` 是输入别名**；服务器对外报告 `utf8` | 8.0.22 上查询 `information_schema.CHARACTER_SETS` 是否只见 `utf8`；`CREATE TABLE … CHARACTER SET utf8mb3` 是否成功并给出何种弃用警告 | 源码 | candidate |
| B3 | **8.0.24 变更** | 8.0.24 发行说明（Bug #32164079, Bug #32164125；Bug #27225287, Bug #32085357, Bug #32122844）；8.0.24 `include/m_string.h:258` `replace_utf8_utf8mb3()`；`sql/sql_show.cc:2305`；8.0.22 中该函数**不存在**（`grep -c` = 0），8.0.22 `sql/sql_show.cc:2270` 直接输出 `csname` | 客户端与测试套件开始报告 `utf8mb3`；`SHOW CREATE TABLE`、`DEFAULT CHARSET`、含字符集名的系统变量、binlog 由显示 `utf8` 改为显示 `utf8mb3`，并在 `CREATE TABLE` 时给出 utf8mb3 排序规则弃用警告 | 8.0.22 `CREATE TABLE t(a CHAR(1)) COLLATE utf8_general_ci; SHOW CREATE TABLE t;` 预期显示 `DEFAULT CHARSET=utf8`（8.0.24 预期 `utf8mb3`） | 发行说明 + 源码 | candidate |
| B4 | **8.0.29 变更（方向翻转）** | 8.0.29 发行说明 *Character Set Support*（Bug #33385252, Bug #33395007, Bug #30624990）；8.0.29 `mysys/charset.cc:518–520`（`utf8` → `"utf8mb3"`） | 服务器在 `SHOW CREATE TABLE/VIEW/DATABASE`、报告非法字符串、以及填充数据字典与 `information_schema`（`CHARACTER_SETS`、`COLLATIONS`、`COLUMNS` 等）时改用 `utf8mb3`；别名方向由“utf8mb3→utf8”翻转为“utf8→utf8mb3” | 8.0.22 与 8.0.29 各执行 `SHOW CREATE TABLE`、`SHOW CHARACTER SET`、`SELECT * FROM information_schema.CHARACTER_SETS`，比较输出的字符集名 | 发行说明 + 源码 | candidate |
| B5 | 8.0.22 无变更 | 8.0.21/8.0.22/8.0.24/8.0.31 发行说明中无 `utf8mb4_0900_*` 补丁级条目（`grep -c '0900'`：8.0.22 = 0）；8.0.22 源码中 `utf8mb4_0900_ai_ci` 已是 utf8mb4 默认排序规则 | `utf8mb4_0900_*` 排序规则族早于 8.0.22 存在，**不是** 8.0.22 的补丁级差异 | 无需版本对照；按 `T-charset-pairs` 的实例清单逐对验证 | 发行说明（负向）+ 源码 | candidate |
| B6 | 8.0.45 历史对照（**不得迁移**） | `evidence/mysql-8.0.45/cases.jsonl`（charset 族记录 1287 × 63、4079 × 35、3778 × 28）；8.0.22 与 8.0.45 源码推导对比 | 历史快照中的 **4079** 对应符号 `ER_WARN_DEPRECATED_COLLATION`，该符号在 **8.0.22 的 `messages_to_clients.txt` 中不存在**（8.0.22 只有 `ER_WARN_DEPRECATED_UTF8MB3_COLLATION`）；1287（`ER_WARN_DEPRECATED_SYNTAX`）与 3778 在两个版本均存在 | 8.0.22 上对 `dec8_swedish_ci` 等非 utf8mb3 弃用排序规则建列，观察**是否产生警告、产生哪个符号的警告**（这是历史结论不可迁移的直接证据） | 历史 + 源码 + 推导 | candidate |

相关主题包：`T-charset-alias`、`T-charset-pairs`、`T-charset-mismatch`。

### 2.3 不可见列与不可见索引

| ID | 版本 | 来源 | 记载内容 | 建议对照（未执行） | 证据等级 | 状态 |
|---|---|---|---|---|---|---|
| C1 | **8.0.23 引入；8.0.22 不存在** | 8.0.23 发行说明 *SQL Syntax Notes*：“MySQL now supports invisible columns, which normally are hidden to queries, but can be accessed if explicitly referenced.”；8.0.22 发行说明无该条目；源码：8.0.22 `sql/sql_yacc.yy` 与 `sql/parse_tree_nodes.h` 中 `PT_column_visibility_attr` / `PT_alter_table_column_visibility` **0 命中**，8.0.23 `sql/sql_yacc.yy:7465`、`:8930`、`sql/parse_tree_nodes.h:4011`、`sql/parse_tree_column_attrs.h:511` 命中；8.0.23 起新增 `mysql-test/t/invisible_columns.test` 等测试文件 | **8.0.22 不支持不可见列**；`INVISIBLE` 关键字在 8.0.22 已存在但**只用于索引**（`sql/sql_yacc.yy:1215 / 7505 / 14708`、`sql/parse_tree_nodes.h:2200` `PT_index_visibility`、`sql/key_spec.h:77`、`sql/sys_vars.cc:3222` `use_invisible_indexes`；8.0.21 `sql/sys_vars.cc:3119` 已有该变量） | 8.0.22 执行 `CREATE TABLE t (a INT, b INT INVISIBLE);`（**预期负例**：记录错误阶段与错误号）；8.0.23 同语句作为正例对照。**判定必须用语义符号，不能用关键字是否出现** | 发行说明 + 源码（强） | candidate |
| C2 | 8.0.22 之前已存在（非 8.0.22 差异） | 8.0.22 发行说明 *Bugs Fixed*（不可见索引相关 Bug #100024, Bug #31550839）；8.0.21/8.0.22 均存在 `mysql-test/t/invisible_indexes.test`；手册存档 `invisible-indexes.html`（快照 `20201113095243`）无条件陈述支持 | 不可见索引在 8.0.22 可用，属既有功能；**必须与不可见列分列** | 按 `O-index-invisible` 单独设计（可见性、约束效力、是否被优化器选用） | 发行说明 + 源码 + 存档 | candidate |
| C3 | 8.0.24 放宽限制 | 8.0.24 发行说明（Bug #32586231：`my_row_id` 不再被禁止用于不可见列） | 8.0.22 无不可见列相关行为 | 无（8.0.22 无此功能） | 发行说明 | candidate |

相关主题包：`O-column-invisible-version`（不可见列版本边界，计划已按**负例**设计）、`O-index-invisible`。

### 2.4 集合语法（括号化查询表达式 / INTERSECT / EXCEPT）

| ID | 版本 | 来源 | 记载内容 | 建议对照（未执行） | 证据等级 | 状态 |
|---|---|---|---|---|---|---|
| D1 | 发行说明称 **8.0.22 引入**；源码显示 8.0.21 已有产生式（**差异见 §5.1**） | 8.0.22 发行说明 *SQL Syntax Notes*（Bug #30592703）：“The parser now supports parenthesized query expressions using this syntax: `( query_expression ) [order_by_clause] [limit_clause] [into_clause]`”；源码：8.0.21 与 8.0.22 的 `query_expression`、`query_expression_body`、`query_expression_parens`、`select_stmt` 产生式**逐字节相同**，21→22 的 yacc diff 中与本主题唯一相关的新增是 `select_stmt_with_into` 里的 `\| query_expression_parens into_clause` | 8.0.22 **具备**括号化查询表达式语法；“8.0.21 完全不支持”的说法**不能仅凭语法文件判定** | 8.0.21 与 8.0.22 各执行：`(SELECT 1) ORDER BY 1 LIMIT 1;`、`(SELECT 1) INTO @x;`、`((SELECT 1) UNION (SELECT 2)) ORDER BY 1;`，记录错误阶段与错误号 | 发行说明 + 源码（**部分不支持“全新语法”说法**） | candidate / 待复核 |
| D2 | **8.0.31 放宽** | 8.0.31 发行说明 *Optimizer Notes → Important Change*（Bug #103954, WL #11350） | 括号体可与 `UNION` 任意嵌套（最大嵌套 63 层）；折叠括号体时遵循 SQL 标准语义，外层更大的 `LIMIT` 不能覆盖内层更小的 `LIMIT`；`UNION DISTINCT`/`UNION ALL` 可任意组合嵌套 | 8.0.22 执行 `( (SELECT a,b,c FROM t ORDER BY a LIMIT 3) ORDER BY b LIMIT 2 ) ORDER BY c LIMIT 1;`（**预期负例**：发行说明称此前被 `ER_NOT_SUPPORTED_YET` 拒绝）；`(SELECT … LIMIT 3) LIMIT 5` 在 8.0.22 的行数上界需实测 | 发行说明 | candidate |
| D3 | **8.0.31 引入；8.0.22 不存在** | 8.0.31 发行说明 *SQL Syntax Notes*（WL #349 等）：`INTERSECT` / `EXCEPT` 表运算符，支持 `DISTINCT`/`ALL`（默认 `DISTINCT`），`INTERSECT` 优先于 `EXCEPT`/`UNION`；源码：8.0.22 `sql/sql_yacc.yy` 中 `grep -c INTERSECT` = **0**，`EXCEPT_SYM` 仅用于角色授权（`:15114`）；8.0.31 `sql/sql_yacc.yy:1382`（`%token INTERSECT_SYM 1200`）、`:1412`（`%left INTERSECT_SYM`）、`:9924–9931`（`PT_except` / `PT_intersect`）；`mysql-test/t/query_expression.test` 仅 8.0.31 存在 | **8.0.22 不支持 `INTERSECT` / `EXCEPT` 集合运算符** | 8.0.22 执行 `SELECT 1 INTERSECT SELECT 1;`、`TABLE t1 EXCEPT TABLE t2;`（**预期负例**：语法错误）；8.0.31 作正例对照 | 发行说明 + 源码（强） | candidate |

相关主题包：`S-query-parentheses`（8.0.22 带括号的查询表达式）、`S-union-duplicates`（其排除边界已注明“不含 8.0.31 才引入的 INTERSECT、EXCEPT”）。

### 2.5 窗口参数（窗口函数参数与窗口帧）

| ID | 版本 | 来源 | 记载内容 | 建议对照（未执行） | 证据等级 | 状态 |
|---|---|---|---|---|---|---|
| E1 | **8.0.22 引入**（8.0.21 无） | 8.0.22 发行说明 *Optimizer Notes*（同 A1 的 Bug/WL 列表）；源码：8.0.22 `sql/sql_yacc.yy:10746` `opt_lead_lag_info` 改为 `',' stable_integer opt_ll_default`，新增 `stable_integer:`（`:10763`）与 `param_or_var:`（`:10768`，含 `param_marker`、存储例程局部变量、用户变量）、`int64_literal:`（`:14099`）；8.0.21 `opt_lead_lag_info:`（`:10600`）只有 `NUM_literal` 与 `param_marker`；`sql/item_sum.cc` 21→22 diff 显示校验从 `fix_fields()` 迁到 `check_wf_semantics2()`，`Item_lead_lag` 新增负值检查并 `propagate_type(MYSQL_TYPE_LONGLONG)` | `NTILE(NULL)`、`NTH_VALUE(expr, NULL)`、`LEAD(expr, nn)`/`LAG(expr, nn)`（nn 为负）被禁止；`LAG()/LEAD()/NTILE()` 的 `rows(N)` 参数必须是 0 到 2^63 的整数，且只能是无符号整数字面量、位置参数标记 `?`、用户变量、存储例程局部变量四种形式，且**不再允许 NULL** | 8.0.22 与 8.0.21 各执行：`SELECT NTILE(NULL) OVER ();`、`SELECT NTH_VALUE(a, NULL) OVER () FROM t;`、`SELECT LEAD(a, -1) OVER () FROM t;`、`PREPARE s FROM 'SELECT LEAD(a, ?) OVER () FROM t'; SET @n=-1; EXECUTE s USING @n;`；另测 `LEAD(a, @v)` / `LEAD(a, ?)`（8.0.22 预期可解析，8.0.21 预期语法错误） | 发行说明 + 源码 | candidate |
| E2 | 8.0.22 与 8.0.21 语法相同 | 8.0.21 / 8.0.22 `sql/sql_yacc.yy` 的 18 条 `window*` 产生式逐条比对**完全相同**；`?` 可用于 `PRECEDING`/`FOLLOWING` 边界（8.0.21/22/23/31 均存在） | 窗口帧语法本身不是 8.0.22 的差异 | 按 `S-window-frames` 设计与版本无关的基线 | 源码 | candidate |
| E3 | 8.0.22 稳定负例 | 8.0.22 `sql/window.cc:1254–1262`：`/* For now, we do not support EXCLUDE */` → `ER_NOT_SUPPORTED_YET "EXCLUDE"`；`/* For now, we do not support GROUPS */` → `ER_NOT_SUPPORTED_YET "GROUPS"`；8.0.23 同源相同 | 8.0.22 中 `EXCLUDE …` 与 `GROUPS` **可解析但运行期被拒绝** | 8.0.22 执行 `SELECT SUM(a) OVER (ORDER BY b ROWS BETWEEN 1 PRECEDING AND CURRENT ROW EXCLUDE CURRENT ROW) FROM t;` 与 `… GROUPS BETWEEN …`，记录错误阶段（准备期 vs 执行期）与错误号 | 源码 | candidate |
| E4 | 8.0.22 缺陷修复 / 8.0.23–8.0.24 后续修复 | 8.0.22 发行说明（Bug #31389573, Bug #31437834；Bug #31073133）；8.0.23（Bug #31882291）；8.0.24（Bug #32122078, Bug #32393265） | 8.0.22 修复了窗口函数初始化导致的服务退出、`ROLLUP` + 窗口函数排序问题；8.0.23/8.0.24 另有修复 | 记录为背景；稳定性相关场景需在目标实例单独验证 | 发行说明 | candidate |

相关主题包：`S-window-partition`、`S-window-frames`、`S-window-named`、`F-win-rank`、`F-win-distribution`、`F-agg-count`。

---

## 3. 汇总表

| ID | 主题 | 8.0.22 之前 | 8.0.22 | 8.0.22 之后 | 主要来源 | 证据等级 | 状态 |
|---|---|---|---|---|---|---|---|
| A1 | 预处理参数：只准备一次 + 动态参数类型 | 无 | **引入** | 8.0.23 修 JSON 回归；8.0.24 修 CAST YEAR；8.0.31 修更新失败 | 8.0.22/23/24/31 发行说明 + 源码 | 发行说明 + 源码 | candidate |
| A2 | 预处理参数（8.0.21 基线） | 已有 `?` 于 LIMIT/窗口帧 | — | — | 8.0.21 源码 + 发行说明（负向） | 发行说明 + 源码 | candidate |
| B1 | utf8/utf8mb3 弃用警告符号 | 已存在 | **不变** | 8.0.24 触发时机扩展 | `messages_to_clients.txt`（8.0.21/22） | 源码 + 推导 | candidate |
| B2 | 别名方向 | utf8mb3→utf8 | **utf8mb3→utf8（规范名 utf8）** | 8.0.29 翻转为 utf8→utf8mb3 | 8.0.22/8.0.29 `mysys/charset.cc` | 源码 | candidate |
| B3 | 输出中的字符集名 | utf8 | **utf8** | 8.0.24 起 utf8mb3 | 8.0.24 发行说明 + `sql/sql_show.cc` | 发行说明 + 源码 | candidate |
| B5 | utf8mb4_0900_* | 已存在 | **无变更** | — | 发行说明（负向）+ 源码 | 发行说明 + 源码 | candidate |
| B6 | 历史 4079 警告 | — | **符号不存在** | 8.0.45 存在（4079） | 8.0.22/8.0.45 `messages_to_clients.txt` + 历史快照 | 历史 + 源码 + 推导 | candidate |
| C1 | 不可见列 | 无 | **无（不得进入正例基线）** | **8.0.23 引入** | 8.0.23 发行说明 + 8.0.22/23 源码 | 发行说明 + 源码 | candidate |
| C2 | 不可见索引 | 已存在 | **可用（既有功能）** | — | 8.0.22 发行说明 + 源码 + 手册存档 | 发行说明 + 源码 + 存档 | candidate |
| D1 | 括号化查询表达式 | 源码已有产生式（发行说明称 8.0.22 引入） | **具备** | 8.0.31 放宽嵌套 | 8.0.22/8.0.31 发行说明 + 8.0.21/22 源码 | 发行说明 + 源码（**有出入**） | 待复核 |
| D3 | INTERSECT / EXCEPT | 无 | **无** | **8.0.31 引入** | 8.0.31 发行说明 + 8.0.22/31 源码 | 发行说明 + 源码 | candidate |
| E1 | 窗口 rows(N)/offset 参数 | 无限制 | **引入限制** | — | 8.0.22 发行说明 + 8.0.21/22 源码 | 发行说明 + 源码 | candidate |
| E2 | 窗口帧语法 | 相同 | **相同** | — | 8.0.21/22 `sql/sql_yacc.yy` | 源码 | candidate |
| E3 | EXCLUDE / GROUPS | 解析后拒绝 | **解析后拒绝（稳定负例）** | 8.0.23 相同 | 8.0.22 `sql/window.cc:1254–1262` | 源码 | candidate |

---

## 4. 8.0.22 正例基线与负例边界

**不得进入 8.0.22 正例基线（必须作为负例或排除项）**：

1. **不可见列**（C1）：8.0.23 起引入，8.0.22 语法中不存在 `PT_column_visibility_attr` / `PT_alter_table_column_visibility`。计划包 `O-column-invisible-version` 已按“8.0.22 负例 + 后续版本对照”设计；本卡确认该边界成立。
2. **INTERSECT / EXCEPT 集合运算符**（D3）：8.0.31 起引入，8.0.22 语法中无 `INTERSECT_SYM`。
3. **多层括号体与 UNION 任意嵌套**（D2）：8.0.31 起放宽，8.0.22 预期被 `ER_NOT_SUPPORTED_YET` 拒绝。
4. **窗口帧 `EXCLUDE` / `GROUPS`**（E3）：8.0.22 解析成功但运行期拒绝，可作为稳定负例。
5. **历史 8.0.45 的诊断**（B6）：例如 4079 对应符号在 8.0.22 不存在；历史 `match` 状态与错误号不得迁移为 8.0.22 预期。

**可作为 8.0.22 正例基线候选（仍需实测）**：A1 的“只准备一次”行为与参数类型传播、B2 的 `utf8` 规范名与 `utf8mb3` 输入别名、C2 的不可见索引、D1 的括号化查询表达式（受 §5.1 限制）、E1 的窗口参数限制（作为限制性正例/负例边界）。

---

## 5. 发行说明、源码与历史记录之间的差异（保留双方依据，标记待复核）

| 编号 | 差异 | 甲方依据 | 乙方依据 | 处理 |
|---|---|---|---|---|
| 5.1 | 括号化查询表达式是否“8.0.22 全新引入” | 8.0.22 发行说明：“The parser now supports parenthesized query expressions …”（Bug #30592703） | 8.0.21 与 8.0.22 的 `query_expression` / `query_expression_body` / `query_expression_parens` / `select_stmt` 产生式逐字节相同；21→22 唯一相关新增为 `query_expression_parens into_clause` | **保留差异**；8.0.21 与 8.0.22 的实际接受/拒绝差异必须实测，不得据发行说明断言 8.0.21 不支持 |
| 5.2 | `NTILE` 的 N 下限 | 8.0.22 发行说明：N 为 “0 到 2^63” | 8.0.22 源码 `Item_ntile::check_wf_semantics2`：`arg->val_int() <= 0 \|\| arg->is_null()` → 拒绝 0 | **保留差异**；`NTILE(0)` 在 8.0.22 的实际结果待实测 |
| 5.3 | `NTH_VALUE(expr, NULL)` 是否被完全禁止 | 8.0.22 发行说明：`NTH_VALUE(expr, NULL)` 被禁止 | 8.0.22 源码注释 “NULL literal is not allowed. Dynamic parameter is allowed and may be NULL.”；判定条件对 `result_type() != INT_RESULT` 的 NULL 字面量拒绝，但值为 NULL 的动态参数可能通过 | **保留差异**；分别实测 NULL 字面量与 NULL 参数 |
| 5.4 | 错误号推导值 | 调研初稿（只计 `ER_*`/`OBSOLETE_ER_*`）：`ER_DEPRECATED_UTF8_ALIAS=3718`、`ER_DEPRECATED_NATIONAL=3719`、`ER_WARN_DEPRECATED_UTF8MB3_COLLATION=3777` | 主线程复核（计入 `WARN_*`，并用 8.0.45 的 9 个实测锚点验证）：**3719 / 3720 / 3778** | 以复核值为准并保留修正记录；**仍为推导值**，8.0.22 上必须实测 |
| 5.5 | 历史 8.0.45 的 4079 警告能否迁移 | 历史快照记录 `dec8_swedish_ci` 建列产生 4079（`ER_WARN_DEPRECATED_COLLATION`） | 8.0.22 `messages_to_clients.txt` 中**不存在** `ER_WARN_DEPRECATED_COLLATION` | **不得迁移**；8.0.22 上该场景是否产生警告必须重新实测 |
| 5.6 | 8.0.22 GA 日期 | 任务卡未写日期；部分二手资料写 2020-10-20 | 官方页面（Oracle 镜像、Wayback 快照）标题均为 `2020-10-19` | 以官方页面为准；`contracts/target.md` 已采用 2020-10-19 |
| 5.7 | 8.0.25 发行说明正文异常短 | Oracle 镜像与两个 Wayback 快照均只含 `Packaging Notes` + 3 条 `Bugs Fixed` | 无法排除该文档集为删节版 | **未对 8.0.25 与本五类主题的关系下结论**；列入未覆盖清单 |

---

## 6. 未验证与未覆盖清单

| 编号 | 事项 | 说明 |
|---|---|---|
| N1 | **未做任何数据库实测** | 全部“建议对照”均未执行；错误号、警告号、接受/拒绝行为、结果集均未验证 |
| N2 | 错误号为推导值 | 方法已用 8.0.45 的 9 个实测锚点验证，但 8.0.22 上的实际编号仍需 `SHOW WARNINGS` / 错误码复核 |
| N3 | dev.mysql.com 一手页面不可直连 | 使用 Oracle 官方文档镜像（一手）与 Wayback（存档）；两者未做逐字节全文比对 |
| N4 | 8.0.25 未下结论 | 正文异常短，见 §5.7 |
| N5 | 未系统检索 8.0.26/27/28/30/32+ | 仅在必要时抽查（8.0.28/8.0.29 用于字符集方向翻转）；8.0.32+ 的后续变更未纳入 |
| N6 | 8.0.22 中 3778 在各上下文是否触发未实测 | 源码显示解析期 `collation_name` 规则、系统变量、启动选项会调用 `warn_on_deprecated_collation()`；8.0.24 发行说明称 `CREATE TABLE` 会触发该警告，两者关系需实测 |
| N7 | `EXCLUDE`/`GROUPS` 的报错时机未实测 | 准备期还是执行期、错误号是否为 1235（推导值）均待验证 |
| N8 | 预处理参数类型传播的细节未实测 | 字段类型、元数据、reprepare 计数均未验证 |
| N9 | 计划包未覆盖的相邻差异 | 本卡只覆盖任务卡指定的五类；其他补丁级差异（如 `CAST` 新类型、InnoDB、JSON、权限）未纳入 |

---

## 7. 与其他任务卡的接口

| 卡片 | 本卡提供 | 本卡需要 |
|---|---|---|
| B04 函数清单 | 不可见列作为“待排除项”的版本依据（§2.3）；`INTERSECT`/`EXCEPT` 补充对照 | B04 的排除项条目引用本卡来源 |
| B30 覆盖台账 | 每条差异的版本、来源、状态（可登记为“版本不明/待实测”） | 台账需把“候选差异”与“已验证结论”分开统计 |
| `O-column-invisible-version` | 8.0.22 无不可见列的源码与发行说明依据（负例边界） | 该包 D/C 卡按负例设计并在目标实例实测错误阶段 |
| `S-prepare-*`、`S-fn-bind` | A1–A6 的行为记载与对照建议 | 实测后回填结论与错误号 |
| `T-charset-alias`、`T-charset-pairs`、`T-charset-mismatch` | B1–B6 的别名方向、输出名、警告符号与推导编号 | 8.0.22 上实测 3719/3720/3778 是否出现 |
| `S-query-parentheses`、`S-union-duplicates` | D1–D3 的版本边界与 §5.1 的差异 | 实测 8.0.21/8.0.22 接受性差异（若需 8.0.21 对照实例） |
| `S-window-*`、`F-win-*`、`F-agg-count` | E1–E4 的参数限制与稳定负例 | 实测 `NTILE(0)`、NULL 字面量 vs NULL 参数、`EXCLUDE`/`GROUPS` |

---

## 8. 复核命令与预期结果

```sh
# 1) 发行说明（Oracle 镜像，一手）关键句
for v in 21 22 23 24 31; do
  curl -sSL "https://docs.oracle.com/cd/E17952_01/mysql-8.0-relnotes-en/news-8-0-$v.html" -o "ora_$v.html"
done
python3 - <<'PY'
import re,html
def text(f):
    t=open(f,encoding='utf-8',errors='replace').read()
    t=re.sub(r'(?is)<(script|style).*?</\1>',' ',t)
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'(?s)<[^>]+>',' ',t)))
checks={
 'ora_22.html':['Changes in MySQL 8.0.22 (2020-10-19)','prepared only once','parenthesized query expressions',
                'NTILE(NULL)','passing an integer value N for the parameter no longer causes ordering',
                'floating point value into a LIMIT or OFFSET clause','assumes the parameter is a character string'],
 'ora_23.html':['MySQL now supports invisible columns','regression in the handling of dynamic parameters to JSON functions'],
 'ora_24.html':['report utf8mb3 rather than utf8','casting a dynamic parameter to YEAR'],
 'ora_31.html':['INTERSECT and EXCEPT table operators','Bodies of parenthesized query expressions can now be nested',
                'assign a default data type to the parameters'],
 'ora_21.html':['Changes in MySQL 8.0.21 (2020-07-13)'],
}
for f,pats in checks.items():
    t=text(f)
    for p in pats:
        print(('HIT ' if re.search(re.escape(p),t) else 'MISS'), f, p)
PY
# 预期：ora_22/23/24/31 的全部关键句 HIT；ora_21 仅标题 HIT（无 prepared / invisible columns 条目）

# 2) 源码：不可见列 8.0.22 无 / 8.0.23 有
B=https://raw.githubusercontent.com/mysql/mysql-server
curl -sS $B/mysql-8.0.22/sql/sql_yacc.yy | grep -n 'PT_column_visibility_attr\|PT_alter_table_column_visibility'   # 预期无输出
curl -sS $B/mysql-8.0.23/sql/sql_yacc.yy | grep -n 'PT_column_visibility_attr\|PT_alter_table_column_visibility'   # 预期 7465 / 8930

# 3) 源码：关键字 INVISIBLE 在 8.0.22 已存在（只用于索引）
curl -sS $B/mysql-8.0.22/sql/sql_yacc.yy | grep -n INVISIBLE        # 预期 1215 / 7505 / 14708
curl -sS $B/mysql-8.0.22/sql/sys_vars.cc | grep -n use_invisible_indexes   # 预期 3222
curl -sS $B/mysql-8.0.21/sql/sys_vars.cc | grep -n use_invisible_indexes   # 预期 3119

# 4) 源码：INTERSECT 在 8.0.22 不存在
curl -sS $B/mysql-8.0.22/sql/sql_yacc.yy | grep -c INTERSECT         # 预期 0
curl -sS $B/mysql-8.0.31/sql/sql_yacc.yy | grep -n 'INTERSECT_SYM\|PT_intersect\|PT_except'   # 预期 1382 / 1412 / 9924-9931

# 5) 源码：窗口 offset 产生式 8.0.21 vs 8.0.22
curl -sS $B/mysql-8.0.21/sql/sql_yacc.yy | grep -n 'opt_lead_lag_info:\|stable_integer:\|param_or_var:'   # 预期仅 10600
curl -sS $B/mysql-8.0.22/sql/sql_yacc.yy | grep -n 'opt_lead_lag_info:\|stable_integer:\|param_or_var:'   # 预期 10746 / 10763 / 10768

# 6) 源码：EXCLUDE / GROUPS 运行期拒绝
curl -sS $B/mysql-8.0.22/sql/window.cc | grep -n 'we do not support EXCLUDE\|we do not support GROUPS'   # 预期 1254 / 1260

# 7) 源码：预处理参数类型传播
for v in 21 22; do
  printf "8.0.%s item.h=%s item.cc=%s resolver=%s\n" $v \
    "$(curl -sS $B/mysql-8.0.$v/sql/item.h | grep -c propagate_type)" \
    "$(curl -sS $B/mysql-8.0.$v/sql/item.cc | grep -c propagate_type)" \
    "$(curl -sS $B/mysql-8.0.$v/sql/sql_resolver.cc | grep -c resolve_limits)"
done
# 预期：8.0.21 → 0 0 0；8.0.22 → 5 1 2

# 8) 源码：字符集别名方向与输出名
curl -sS $B/mysql-8.0.22/mysys/charset.cc | sed -n '515,518p'   # 预期 utf8mb3 -> "utf8"
curl -sS $B/mysql-8.0.29/mysys/charset.cc | sed -n '518,521p'   # 预期 utf8 -> "utf8mb3"
curl -sS $B/mysql-8.0.22/sql/sql_show.cc | grep -n 'table_charset->csname'          # 预期 2270（直接输出）
curl -sS $B/mysql-8.0.24/sql/sql_show.cc | grep -n 'replace_utf8_utf8mb3(share->table_charset->csname)'  # 预期 2305
curl -sS $B/mysql-8.0.22/include/m_string.h | grep -c replace_utf8_utf8mb3           # 预期 0

# 9) 错误号推导（需先下载 messages_to_clients.txt）
python3 - <<'PY'
import re,urllib.request
def numbers(tag):
    url=f'https://raw.githubusercontent.com/mysql/mysql-server/{tag}/share/messages_to_clients.txt'
    n=None; out={}
    for line in urllib.request.urlopen(url).read().decode('utf-8','replace').splitlines():
        m=re.match(r'^start-error-number\s+(\d+)', line)
        if m: n=int(m.group(1)); continue
        if re.match(r'^(end-error-number|start-warning-number|reserved-error-section)\b', line): n=None; continue
        if n is None: continue
        m=re.match(r'^((?:OBSOLETE_)?(?:ER|WARN)_[A-Z0-9_]+)\b', line)
        if m: out.setdefault(m.group(1), n); n+=1
    return out
d22=numbers('mysql-8.0.22'); d45=numbers('mysql-8.0.45')
for k in ['ER_DUP_ENTRY','ER_PARSE_ERROR','ER_NO_SUCH_TABLE','ER_TOO_BIG_FIELDLENGTH','ER_TOO_BIG_ROWSIZE',
          'WARN_DATA_TRUNCATED','ER_WARN_DEPRECATED_SYNTAX','ER_DATA_TOO_LONG',
          'ER_DEPRECATED_UTF8_ALIAS','ER_DEPRECATED_NATIONAL','ER_INVALID_DEFAULT_UTF8MB4_COLLATION',
          'ER_WARN_DEPRECATED_UTF8MB3_COLLATION','ER_WARN_DEPRECATED_COLLATION']:
    print(f'{k}: 8.0.22={d22.get(k)} 8.0.45={d45.get(k)}')
PY
# 预期：ER_DUP_ENTRY=1062、ER_PARSE_ERROR=1064、ER_NO_SUCH_TABLE=1146（方法锚点）；
#       8.0.22：ER_DEPRECATED_UTF8_ALIAS=3719、ER_DEPRECATED_NATIONAL=3720、ER_INVALID_DEFAULT_UTF8MB4_COLLATION=3721、
#              ER_WARN_DEPRECATED_UTF8MB3_COLLATION=3778、ER_WARN_DEPRECATED_COLLATION 不存在；
#       8.0.45：ER_WARN_DEPRECATED_COLLATION=4079（与历史快照实测一致）

# 10) 历史快照中实际观测到的诊断（只读）
python3 - <<'PY'
import json,collections
cnt=collections.Counter(); ex={}
for line in open('evidence/mysql-8.0.45/cases.jsonl'):
    r=json.loads(line)
    for s in r['steps']:
        for d in (s.get('diagnostics') or []):
            cnt[(d[0],d[1])]+=1; ex.setdefault((d[0],d[1]),(r['id'],d[2][:80]))
print(cnt.most_common())
print(ex.get(('Warning',3778)))
print(ex.get(('Warning',4079)))
PY
```

---

## 9. 回退方式

- 本卡在项目内只新增 `inventory/version-notes.md`（及交接文件 `handoff/B05.json`）。回退＝删除这两个文件。
- 未修改 `plan/`、`contracts/`、`catalog/`、`evidence/`、`lab/`、`docs/`、`lookup.py` 及任何既有文件；未执行任何数据库操作。
- 调研与复核期间下载的文件位于项目目录之外（`/tmp/b05_verify/`、`/tmp/b05/`、`/tmp/b04_verify/` 等），可随时删除；删除后 §8 的命令可重建全部来源。
