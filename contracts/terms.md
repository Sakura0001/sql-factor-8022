# 标识、角色与术语契约 · MySQL 8.0.22 测试因子库

- 任务卡：B03「统一模型的标识、角色与术语」
- 目标版本：MySQL 8.0.22（本文只定义标识、角色与术语，**不包含任何数据库行为结论**）
- 文档状态：**候选契约，未经规划方验收**
- 编制时间：2026-12-13（Asia/Shanghai）
- 适用读者：实施模型（B09/B10/B11/B12/B13/B14/B21–B27/B32 等）与规划方复核
- 强制性：本文规则对后续记录**一律生效**；与既有文件冲突时按 §6 处理，**不得**由实施者自行改写既有文件或计划

---

## 0. 使用规则

1. **ID 只标识，不携带语义结论**。ID 中不得写入版本号、构建、平台、运行时间、预期结果、错误码或实测值。
2. **ID 一经分配不得复用、不得改写**。废弃时保留原 ID 并标注 `deprecated` 与 `superseded_by`；不得用新含义占用旧 ID。
3. **段内不得出现 `.`**；`.` 只用于分隔 ID 层级；段内单词用 `-` 连接；全部小写 ASCII（计划既有包 ID 的大写域前缀除外，见 §2.2）。
4. **命名空间不同不得合并**。同名不同命名空间的对象必须分别登记（§4），禁止静默合并、禁止互相替代。
5. **角色必须显式声明**，禁止由 SQL 文本或字段名隐式推断（§3.7）。
6. **历史隔离**：8.0.45 历史快照的 ID（形如 `width-4b8a13d647da`）保留原样，只在显式历史选择下可见；不得复用为新 ID，不得作为 8.0.22 结论。

---

## 1. 术语总表

| 术语 | 规范英文 | 定义 | 权威来源 |
|---|---|---|---|
| 域 | domain | 五大问题域：environment / types / objects / functions / statements | `plan/tasks.jsonl` 的 `domain` 字段 |
| 主题（包） | theme / package | 一个有边界的问题，对应计划中的一个 package；可含多个因子、多个场景 | `plan/index.tsv`、`plan/tasks.jsonl` 的 `package` |
| 因子 | factor | “哪件事可变化”：有稳定名称、类型、单位、适用条件 | `docs/design.md` §1 |
| 等级 | level | **一个因子下的稳定取值或取值类**（含实际值、生成规则、等价类、边界标记、来源） | 本文 §2.2；`docs/design.md` §1 |
| 约束 | constraint | 哪些取值可以同时成立；违反约束的组合作为负例保留 | `docs/design.md` §1 |
| 场景 | scenario | 对象角色、动作、前置状态、步骤模板与预期的可执行单元 | `docs/roadmap.md` §3 |
| 用例 | case | 稳定逻辑用例：场景 + 一组确定的因子取值 + 预期；**与模板修订、运行无关** | 本文 §2.2；B10 |
| 计划 | plan | 版本化的必测组合、优先级、跳过原因与覆盖分母 | `docs/roadmap.md` §3 |
| 运行 | run | 一次实际执行（唯一 `run_id`），含构建、实例、计划快照与逐步结果 | 本文 §2.2；B11 |
| 步骤 | step | 用例内按顺序执行的一条语句及其预期、诊断与实际结果 | 本文 §2.2；B11 |
| 角色 | role | 实体在某个用例/步骤中承担的作用：subject / input / context / observer | 本文 §3 |
| 绑定 | binding | “实体 × 角色 × 步骤范围”的一条显式登记记录 | 本文 §3.3 |
| 实体 | entity | 被绑定的对象：列、索引、函数调用、字面量、参数、会话设置、元数据查询等 | 本文 §3.3 |
| 对象别名 | object alias | 场景/用例内对列的短名，当前仅登记 `b`（基列）与 `g`（生成列） | 本文 §3.4 |
| 状态 | status | 记录状态：candidate / observed / verified / review / conflict / not_run / blocked（最终取值由 B11 确认） | 本文 §4 第 16 条 |
| 证据等级 | evidence_grade | 证据来源强度（手册 / 源码 / 发行说明 / 实测 / 存档），**与“等级（level）”无关** | 本文 §4 第 2 条 |

> 术语冲突时以本文为准；本文未覆盖的术语由规划方补充，不得由实施者自行定义同名不同义的新词。

---

## 2. ID 体系

### 2.1 通用规则

- 字符集：ID 段内只允许 `[a-z0-9-]`，段首必须是 `[a-z0-9]`；计划既有包 ID 的**域前缀**允许大写（`E`/`T`/`O`/`F`/`S`），其余一律小写。
- 层级分隔符：`.`；段内连接符：`-`；**禁止** `/`、`:`、空格、`` ` ``、`#`、`%`、非 ASCII 字符（ID 会出现在目录名中，必须路径安全）。
- 长度：单个 ID ≤ 120 字符；单个段 ≤ 40 字符。
- 唯一性：见 §2.2 各自的“唯一范围”。**全局唯一**的 ID 不得跨命名空间重名。
- 稳定性：ID 不随版本、构建、平台、运行、模板修订变化；需要区分这些时使用字段，而不是新 ID。
- 废弃：`deprecated: true` + `superseded_by: <id>`；旧 ID 永久保留。
- 取值不入 ID：实际值、单位、字节数、错误码一律放在字段中；ID 中只放稳定记号（slug）。
- slug 约束：除用例序号（`\d{4}`）、步骤序号（`s\d{2}`）、运行时间戳与 4 位十六进制后缀外，**所有 slug 必须以小写字母开头**（`[a-z][a-z0-9]*(-[a-z0-9]+)*`）。

### 2.2 七类 ID 的语法与唯一范围

| 类别 | 语法（正则） | 唯一范围 | 说明 |
|---|---|---|---|
| 主题 | `^(E\|T\|O\|F\|S)-[a-z0-9]+(-[a-z0-9]+)*$` | 全局（计划权威） | **沿用计划 package ID，本卡不新增、不改写**。已核对现有 380 个包 ID 全部匹配（其中域前缀后的 slug 均以字母开头） |
| 因子 | `^fac\.(shared\|<主题ID>)\.[a-z][a-z0-9]*(-[a-z0-9]+)*$` | 全局 | `shared` = 跨主题公共因子命名空间；`<主题ID>` = 该主题专属因子 |
| 等级 | `^lvl\.(shared\|<主题ID>)\.<因子slug>\.<等级slug>$`，其中两个 slug 均须 `[a-z][a-z0-9]*(-[a-z0-9]+)*` | 全局 | 等级 slug 是稳定记号，**不必与实际值同形**；实际值在 `value` 字段 |
| 场景 | `^scn\.<主题ID>\.<场景slug>$`，场景 slug 须 `[a-z][a-z0-9]*(-[a-z0-9]+)*` | 全局 | 场景是可执行插件/模板单元 |
| 用例 | `^cas\.<主题ID>\.<场景slug>\.\d{4}$`，场景 slug 同上 | 全局 | 4 位序号按确定性顺序分配，**只追加不重排**；不含版本/构建/运行/模板修订 |
| 运行 | `^run\.<主题ID>\.\d{8}T\d{6}Z\.[0-9a-f]{4}$` | 全局 | UTC 时间戳 + 4 位随机/摘要后缀；复跑必须产生**新** run_id |
| 步骤 | `^cas\.<主题ID>\.<场景slug>\.\d{4}\.s\d{2}$` | 用例内 | 2 位序号，从 `s01` 起，按执行顺序；不得跳号 |

补充（**建议**，最终由 B11 / B04 确认）：结论 `clm.`、证据 `evd.`、源码条件 `src.` 采用同样的 `<kind>.<命名空间>.<slug>` 形态；函数清单条目使用 `fn.`（函数/运算符/聚合/窗口）与 `feat.`（语法/特性/待排除项），见 `inventory/function-contract.md` §2.1。本卡不定义其字段。

**绑定 ID**（角色登记，见 §3.3）：

```
^cas\.<主题ID>\.<场景slug>\.\d{4}\.bnd\.<别名或实体slug>\.<role>$
```

### 2.3 合法与非法示例

| 示例 | 判定 | 原因 |
|---|---|---|
| `F-str-substring` | 合法（主题） | 与计划 package ID 一致 |
| `fac.shared.column-width` | 合法（因子） | 公共因子命名空间 |
| `fac.F-str-substring.start-position` | 合法（因子） | 主题专属因子 |
| `lvl.shared.column-width.n65533` | 合法（等级） | 值在字段，ID 只放记号 |
| `lvl.shared.column-width.65533` | 非法 | 等级 slug 必须以字母开头（本卡约束，避免与用例序号、步骤序号混淆） |
| `scn.O-gen-index-pilot.virtual-create-index` | 合法（场景） | — |
| `cas.O-gen-index-pilot.virtual-create-index.0001` | 合法（用例） | — |
| `cas.O-gen-index-pilot.virtual-create-index.0001.s03` | 合法（步骤） | — |
| `run.F-str-substring.20270115T093012Z.4f2a` | 合法（运行） | — |
| `cas.F-str-substring.start-neg1.8.0.22` | 非法 | 含版本号且段数不符 |
| `cas.F-str-substring.start-neg1.0001@8022` | 非法 | 含 `@` 与版本信息 |
| `substring-1a2b3c4d5e6f` | **历史 ID**（保留原样） | 8.0.45 快照 ID，不得复用为新用例 ID |
| `cas.F-str-substring.start_neg1.0001` | 非法 | 段内不得使用 `_` |

> 说明：上表“等级 slug 必须以字母开头”是本卡新增约束，用于避免等级 slug 与用例序号、步骤序号混淆；如规划方认为应允许纯数字段首，请在验收时指出并统一修改本表与 §2.2 正则。

### 2.4 与计划既有 ID 的关系

- 计划卡 ID（`B01`、`I01`、`W02`、`G01`、`A*`、`P*`、`FINAL`）与包 ID（`F-str-substring` 等）由规划方维护，**本卡不改写、不新增、不复用**。
- 阶段后缀 `-D`/`-C`/`-E`/`-R` 属于**卡 ID**，不是本卡定义的任何一类 ID；不得把阶段后缀写进因子/等级/场景/用例 ID。
- 目录约定（来自计划 outputs）：`catalog/8022/<包>.json`、`scenarios/8022/<包>/`、`plans/8022/<包>.json`、`evidence/mysql-8.0.22/<包>/<run_id>/`。ID 必须能安全出现在这些路径中。

### 2.5 历史 ID 的处理

- 历史快照 ID 形态：`^(width\|value\|substring\|trigger\|charset\|generated_target\|generated_source\|generated_reject)-[0-9a-f]{12}$`（已核对 417 条全部匹配）。
- 迁移时**保留原 ID** 于 `legacy_id` 字段，并新建 `cas.*` ID；禁止把历史 ID 直接当作新用例 ID，禁止在目标版本记录中沿用历史 ID 作为唯一标识（B13、B31 负责映射与对账）。
- 历史记录的状态（`match` / `review`）是**历史快照内部判定**，不等于目标版本的 `verified`（见 §4 第 10、16 条）。

---

## 3. 角色体系

### 3.1 四个角色

| 规范名 | 中文别名（允许） | 定义 | 禁止的用法 |
|---|---|---|---|
| `subject` | 主测对象、主测 | 本用例要回答的问题所针对的**行为主体**（函数调用、列定义、语句、对象属性） | 不得称为“目标”“SUT”“被测系统”（未登记） |
| `input` | 输入来源、输入绑定 | 进入 subject 的**值来源**（列、字面量、参数、子查询、函数结果、会话变量） | 不等于“函数参数”“输入值/样本”（§4 第 3 条） |
| `context` | 固定前提、前提 | 使本次观察可解释的**固定前提**（表结构、索引、存储方式、定义路径、会话设置、前置状态） | 不等于 run 级“环境”（构建/实例/平台） |
| `observer` | 辅助观察、辅助调用 | 只用于**观察** subject 行为、不参与被测行为的函数/语句/元数据查询 | 不等于“观察步骤”本身，不等于“观察函数”这一实体 |

### 3.2 基数

| 角色 | 用例级基数 | 步骤级基数 | 规则 |
|---|---|---|---|
| `subject` | **1..n**，且必须恰好一条标记 `primary: true` | 0..1（该步骤是否作用在 subject 上） | 多条 subject 绑定必须指向**同一规范实体**，差异仅限语法形态、参数位置或调用位置；否则必须拆成多个用例并用对照关系关联 |
| `input` | 0..n | 0..n | 每个输入绑定必须写明来源类型（column / literal / parameter / subquery / function_result / session_var） |
| `context` | **1..n** | 继承用例级（步骤可覆盖） | 至少包含一条“对象定义/前置状态”类前提；run 级环境写在 run 记录，不占 context 绑定 |
| `observer` | 0..n | 0..n | 辅助调用必须与 subject 分开登记；**observer 不得充当 subject 的证据**（W02 验收要求） |

补充规则：
- 同一实体在**同一用例**中可以承担多个角色（一例多角色），每个 (实体, 角色) 组合**单独一条绑定记录**，不得合并成一条不区分步骤范围的记录。
- 同一实体在**不同用例**中角色可以不同（§3.6 的历史示例）；角色是**用例级**属性，不是实体的全局属性。
- 缺少 subject 绑定的记录非法；缺少 context 绑定的记录非法；仅有 observer 的记录非法（那是观察脚本，不是用例）。

### 3.3 绑定记录（最小字段集）

```json
{
  "binding_id": "cas.O-gen-index-pilot.virtual-create-index.0001.bnd.g.subject",
  "case_id": "cas.O-gen-index-pilot.virtual-create-index.0001",
  "alias": "g",
  "entity_kind": "column",
  "entity_ref": "t.g",
  "decl": "BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL",
  "role": "subject",
  "primary": true,
  "steps": ["s01", "s02", "s03", "s04", "s05", "s06"],
  "note": "被测：生成列目标类型 + 存储方式 + 建索引路径"
}
```

字段约束：
- `binding_id` 语法见 §2.2；`<别名或实体slug>` 对列使用对象别名（`b`、`g`、`b1`…），对非列实体使用稳定 slug（如 `hex`、`statistics`、`sql-mode`）。
- `alias` 仅对**列**必填；非列实体 `alias: null`，用 `entity_kind` + `entity_ref` 描述。
- `steps` 必须是该用例内存在的步骤 ID 列表，或 `"all"`。
- `primary` 仅允许出现在 `role: "subject"` 的绑定上，且每个用例恰好一条为 `true`。

### 3.4 对象别名 `b` / `g`

| 别名 | 含义 | 基数（每用例） | 必须记录的声明信息 |
|---|---|---|---|
| `b` | 基列（被写入/被引用的普通列） | 0..n | 类型、宽度、可空性、字符集/排序规则、定义路径 |
| `g` | 生成列（`GENERATED ALWAYS AS`） | 0..n | 目标类型与宽度、存储方式（VIRTUAL/STORED）、表达式、定义路径（建表内 / ALTER 添加） |

规则：
1. 多个同类列时使用 `b1`、`b2`、`g1`、`g2`（从 1 起连续编号，禁止跳号）；别名在用例内唯一。
2. `b`/`g` **只能用于列**。索引、触发器、视图、参数、变量、源码符号不得使用 `b`/`g` 作为别名。
3. 同一用例中 `b` 与 `g` 的**绑定组合**必须可区分（B10 验收要求）：不同用例若 `b`/`g` 的类型、宽度、存储方式或表达式不同，必须在绑定记录的 `decl` 中写全，不得只写别名。
4. 历史快照中 `factors.ref` 的取值 `b`/`g` 与本表含义一致；B13 映射时保持不变。
5. **扩展登记**：需要新的列别名（如父表列 `p`、子表列 `c`）时，必须先在本文件登记（含义、基数、必填声明），再在场景/用例中使用；未登记的列别名不得出现。非列对象不要求别名（用 `entity_ref`）。

### 3.5 一例多角色示例 A · 生成列（示意，未执行）

> 下列 ID 与 SQL 仅用于演示**角色与绑定的记法**，对应 `O-gen-index-pilot` 的设计方向；**不代表已规划、已执行或已验证**，实际用例由该包的 C 卡生成。

用例：`cas.O-gen-index-pilot.virtual-create-index.0001`
场景：`scn.O-gen-index-pilot.virtual-create-index`（VIRTUAL + 建表时 `KEY i(g)`）
对象：`t(b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL, KEY i(g))`，空表

步骤（示意）：

| 步骤 | SQL | 作用 |
|---|---|---|
| `s01` | `CREATE TABLE t (b VARBINARY(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL, KEY i(g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC` | 定义对象 |
| `s02` | `INSERT INTO t(b) VALUES ('A')` | 写入输入 |
| `s03` | `SELECT HEX(b), HEX(g) FROM t` | 读回 |
| `s04` | `UPDATE t SET b='B'` | 改变输入 |
| `s05` | `SELECT HEX(g) FROM t WHERE g = X'42'` | 谓词匹配 |
| `s06` | 查询 `information_schema.STATISTICS` 中 `t` 的索引定义 | 元数据观察 |

绑定登记（**同一实体多角色分行**）：

| binding_id 尾段 | 实体 | 角色 | 步骤 | 说明 |
|---|---|---|---|---|
| `bnd.g.subject` | 列 `g` | subject（primary） | s01–s06 | 被测：生成列目标类型 + VIRTUAL + 建表时建索引 |
| `bnd.g.observer` | 列 `g` | observer | s03、s05、s06 | 同一列同时是**被观察对象**（HEX 值、谓词命中、索引元数据） |
| `bnd.b.input` | 列 `b` | input | s02、s04 | `g` 的表达式来源与写入入口 |
| `bnd.b.context` | 列 `b` | context | all | 表结构固定前提（类型/宽度） |
| `bnd.index-i.context` | 索引 `i`（非列，`alias: null`） | context | s01、s06 | 普通单列二级索引定义 |
| `bnd.hex.observer` | `HEX()` | observer | s03、s05 | 辅助观察函数 |
| `bnd.statistics.observer` | `information_schema.STATISTICS` 查询 | observer | s06 | 元数据观察 |
| `bnd.sql-mode.context` | 会话 `sql_mode` | context | all | 固定前提（会话级） |

要点：
- `g` 同时是 **subject** 与 **observer 目标**（一例多角色）；`b` 同时是 **input** 与 **context**。
- `HEX()` 是 observer，**不能**因为它出现在结果里就当作 subject 的证据来源说明；`g` 的行为证据来自 subject 绑定下的步骤结果。
- 若同一用例还要比较 STORED 或 ALTER 路径，必须**另建用例**（不同场景 slug），不得在同一用例内并列两个不同 `g` 声明。

### 3.6 一例多角色示例 B · SUBSTRING（示意，未执行）

用例：`cas.F-str-substring.start-neg1-binary5.0001`
场景：`scn.F-str-substring.start-neg1-binary5`（起点 −1，列 `BINARY(5)`，两种语法对照）
对象：`t(b BINARY(5))`，写入 `_utf8mb4'A中'`

| 步骤 | SQL | 作用 |
|---|---|---|
| `s01` | `CREATE TABLE t (b BINARY(5)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC` | 定义对象 |
| `s02` | `INSERT INTO t VALUES (_utf8mb4'A中')` | 写入输入 |
| `s03` | `SELECT HEX(SUBSTRING(b,-1,1)) FROM t` | 主测（逗号语法） |
| `s04` | `SELECT HEX(SUBSTRING(b FROM -1 FOR 1)) FROM t` | 主测（FROM…FOR 语法，同一实体变体） |
| `s05` | `SELECT OCTET_LENGTH(b) FROM t` | 辅助观察 |

绑定登记：

| binding_id 尾段 | 实体 | 角色 | 步骤 | 说明 |
|---|---|---|---|---|
| `bnd.substring-comma.subject` | `SUBSTRING(b,-1,1)` | subject（primary） | s03 | 主测写法 |
| `bnd.substring-from-for.subject` | `SUBSTRING(b FROM -1 FOR 1)` | subject（variant） | s04 | **同一规范实体**（函数规范名 `SUBSTRING`）的不同语法形态 |
| `bnd.b.input` | 列 `b` | input | s02–s04 | 值来源（列） |
| `bnd.b.context` | 列 `b` | context | all | 固定前提：BINARY(5)、补齐行为属于类型主题 |
| `bnd.literal-a-zhong.input` | 字面量 `_utf8mb4'A中'`（`alias: null`） | input | s02 | 输入来源类型 `literal` |
| `bnd.hex.observer` | `HEX()` | observer | s03、s04 | 辅助观察 |
| `bnd.octet-length.observer` | `OCTET_LENGTH()` | observer | s05 | 辅助观察 |
| `bnd.sql-mode.context` | 会话 `sql_mode` | context | all | 固定前提 |

**角色随用例变化（历史示例，仅说明记法，不得作为 8.0.22 事实）**：
在 8.0.45 历史快照的 `value` 族中，`SUBSTRING(b,-1)` 被用作**写入后的检查**，其角色是 `observer`（辅助调用），subject 是“写入 + 列类型”这一行为。同一函数在不同用例中角色不同，**角色必须按用例登记**，不得为函数全局固定角色。

要点：
- 两条 subject 绑定指向同一规范实体（`SUBSTRING`），差异仅在语法形态 → 允许；`primary` 恰好一条。
- 若要比较 `SUBSTR` / `MID` 别名，同样属于同一规范实体的语法形态差异；但**别名是否与规范名等价必须另有依据**（B04/B05 的来源登记），不能因为共用 token 就默认等价。
- `b` 既是 input 又是 context；字面量与列是**两个不同的 input 实体**，必须分开登记。

### 3.7 角色判定规则

1. 角色由**用例要回答的问题**决定，不由 SQL 文本决定：先写问题（“这次要区分什么行为”），再标 subject。
2. 出现在结果集中的函数不自动成为 observer；只有**不参与被测行为、仅用于读取/核对**的调用才是 observer。
3. 写入语句既可能是 `input`（提供值来源）也可能是 `context`（建立前置状态）；**两者都要登记**时必须分行，并写明步骤范围。
4. 元数据查询（`information_schema`、`SHOW`）通常是 observer；若问题本身就是“元数据如何记录”，则它可以是 subject。
5. 禁止隐式推断：任何未登记绑定的实体，其角色视为**未声明**，相关记录不得进入已验证视图。
6. 角色变更（同一实体在不同用例中角色不同）不需要新实体 ID，但必须在新用例中重新登记绑定。

---

## 4. 同名异义登记表（禁止静默合并）

| # | 词 | 命名空间 A | 命名空间 B | 处理规则 |
|---|---|---|---|---|
| 1 | `SUBSTRING` | SQL 函数规范名（函数清单条目） | 源码符号 `Item_func_substr`；语法别名 `SUBSTR` / `MID` | 函数清单用规范名 + `aliases[]`（附来源与适用版本）；源码符号单列 `source_symbol` 字段（B32）。**不得**用源码符号替代函数名，也不得默认别名等价 |
| 2 | `等级` / `level` | 因子取值等级（§1、§2.2） | 证据等级（来源强度） | 本项目“等级”**只**指 level；证据强度用 `evidence_grade`；结论状态用 `status` |
| 3 | `input` | 角色（输入来源绑定） | 函数签名参数；输入值/样本（level） | 三个命名空间：role / signature-param / level，字段名分别为 `role`、`params[]`、`value` |
| 4 | `observer` | 角色 | 观察函数（实体）；观察步骤（step） | 角色是绑定；函数是实体；步骤是执行单位。三者不得互相替代 |
| 5 | `case` | 稳定逻辑用例（`cas.*`） | 用例模板修订；run 内的用例实例 | 模板修订不得改变 `case_id`；run 内实例用 `run_id + case_id` 定位（B10/B11） |
| 6 | `run` | 一次执行（`run.*`） | 复跑（第二次执行，**新** run_id）；快照（封存目录） | 复跑不覆盖旧 run；快照目录按 `run_id` 命名（B17） |
| 7 | `b` / `g` | 列对象别名（场景/用例命名空间） | 其他语境中的同名变量、源码局部变量 | `b`/`g` 只在列别名命名空间有效；源码符号不得登记为 `b`/`g` |
| 8 | `主题` / `package` | 主题 ID（计划 package） | 域（domain，五大类） | package 是主题；domain 是分类。不得把 domain 当作主题 ID，也不得把包 ID 当作域 |
| 9 | `review` | 状态（待复核：无独立判据或存在分歧） | 复核动作 / 规划方复核卡（`-R`） | 状态字段写 `status: "review"`；复核卡用卡 ID；不得混用 |
| 10 | `match` / 一致 | 历史快照内的步骤判定 | 目标版本的 `verified` | 历史 match **不等于** verified；verified 必须有目标构建证据 + 独立判据 + 复核 |
| 11 | `context` | 角色（用例级固定前提） | 环境（run 级：构建/实例/平台）；会话设置 | 环境写 run 记录；会话设置写用例 context 绑定；不得把构建信息写进 context |
| 12 | `unit` / `width` / `length` | 单位（byte/char/row/none） | 数值（列宽、长度） | 单位是字段，不得写进 ID 或值；数值与单位必须成对出现 |
| 13 | `alias` | 名称别名（同义词，如 `SUBSTR`） | 对象别名（`b`/`g`） | 字段名分别用 `aliases[]` 与 `alias`；文档中分别称“别名”与“对象别名” |
| 14 | `factor` / `level` / `constraint` / `plan` | 四类不同记录 | — | 不得混用；约束不是因子，计划项不是用例 |
| 15 | `build` / `instance` / `binary` | 构建（发行物身份） | 实例（一次启动）；二进制（文件） | 构建身份属 run 记录；实例是运行载体；二进制是文件 |
| 16 | `verified` / `observed` / `candidate` | 三种状态 | — | 不得合并；`observed` 只有实际值、无独立判据；`candidate` 仅有资料来源 |
| 17 | `SUBSTR` / `MID` | 语法别名 | 独立函数 | 是否等价必须有来源依据（B04）；未核实前在清单中标为“待核实别名”，不得静默当作同一函数 |

**冲突处理流程**：
1. 发现同名异义 → **不得合并、不得改写既有记录**；
2. 在本表登记（命名空间、含义、建议字段名、来源）；
3. 涉及既有文件（`catalog/`、`evidence/`、`docs/`、`lab/`）或计划文件时，**提请规划方处理**，本卡不修改；
4. 未登记的同名异义，相关记录只能停留在 `candidate` / `review`，不得进入已验证视图。

---

## 5. 与下游任务的接口（本卡只给约束，字段由各卡落地）

| 下游卡 | 必须实现 |
|---|---|
| B09 因子契约 | `fac.*` / `lvl.*` ID 语法；单位字段；`value` 与 slug 分离；`shared` 命名空间；来源与状态字段；角色引用 |
| B10 用例契约 | `scn.*` / `cas.*` / 步骤 ID；绑定记录（§3.3）与 `b`/`g` 规则（§3.4）；逻辑用例与模板修订分离；subject 恰好一条 `primary` |
| B11 证据契约 | `run.*` ID；构建/来源校验字段；状态枚举与历史隔离；步骤 ID 引用；observer 不得充当 subject 证据 |
| B12 校验器 | §2.1 通用规则、§2.2 正则、§3.2 基数、§4 命名空间冲突的机器诊断（错误需带文件与记录 ID） |
| B13 历史映射 | `legacy_id` 保留；历史 `ref=b/g` 语义不变；历史状态不升级为目标版本状态 |
| B14 插件协议 | 场景必须能声明绑定；缺 subject/context 的插件非法 |
| B21–B27 查询 | 按角色检索时区分 subject 与 observer（历史 SUBSTRING 专项与辅助项分开，B23 验收要求） |
| B32 源码映射 | `source_symbol` 与函数规范名分列；不得用源码符号命名 SQL 函数 |

---

## 6. 未决事项、风险与建议补充任务

| 编号 | 事项 | 影响 | 建议 |
|---|---|---|---|
| U1 | `shared.` 公共因子命名空间尚无登记表 | 公共因子可能被重复定义或命名冲突 | **建议补充任务**：建立公共因子清单（ID、含义、单位、适用条件、引用它的主题），纳入 B09 前置或新增卡 |
| U2 | 非列对象是否需要强制别名 | 索引/触发器/视图目前只能用 `entity_ref` 文本描述，检索粒度较粗 | 建议规划方决定是否扩展对象别名登记（当前规则：不强制） |
| U3 | `clm.` / `evd.` / `src.` 前缀仅为建议 | 结论与证据 ID 形态未定 | 由 B11 确认后回写本文件 §2.2 补充表 |
| U4 | 状态枚举最终取值 | 本文给出术语区分与建议取值（candidate/observed/verified/review/conflict/not_run/blocked） | 由 B11 确认；本卡不固化字段 |
| U5 | 等级 slug 必须以字母开头 | 限制了 `lvl.*.65533` 这类写法 | 若规划方希望允许纯数字段首，需统一修改 §2.2 正则与 §2.3 示例 |
| U6 | 等级 ID 不要求可逆解析到实际值 | 需通过记录字段反查 | 由 B09 规定 `value`/`unit`/`class` 字段必须可无损还原 |
| R1 | 现有文件（`catalog/binary.json`、`lab/cases.py`、`evidence/mysql-8.0.45/`）不使用本卡 ID 体系 | 迁移期存在两套 ID | 由 B13/B31 处理映射；本卡不修改既有文件 |
| R2 | 角色基数规则若与 B10 的场景设计冲突 | 可能需要返工 | B10 实施前先核对 §3.2；冲突提请规划方 |

**待规划方确认**：
1. 是否接受 `shared.` 作为跨主题公共因子命名空间（当前为建议）。
2. 是否接受 subject 基数 1..n（同一规范实体的多写法）而非严格 1。
3. 是否接受本文的状态枚举建议值，或由 B11 另行定义。
4. 是否需要把“对象别名登记表”独立成文件（当前规则写在本文 §3.4）。

---

## 7. 复核方法（静态检查）

```sh
# 1) 计划包 ID 全部符合本卡主题正则（预期：0 个违例）
python3 - <<'PY'
import json,re
pk={r['package'] for r in map(json.loads, open('plan/tasks.jsonl')) if r.get('package')}
bad=[p for p in pk if not re.match(r'^(E|T|O|F|S)-[a-z0-9]+(-[a-z0-9]+)*$', p)]
print(len(pk), 'packages; violations:', bad)
PY

# 2) 本文件中的示例 ID 符合 §2.2 正则（预期：全部通过）
python3 - <<'PY'
import re
PK=r'(?:E|T|O|F|S)-[a-z0-9]+(?:-[a-z0-9]+)*'
NS=rf'(?:shared|{PK})'
R={
 'factor': rf'^fac\.{NS}\.[a-z][a-z0-9]*(?:-[a-z0-9]+)*$',
 'level':  rf'^lvl\.{NS}\.[a-z][a-z0-9]*(?:-[a-z0-9]+)*\.[a-z][a-z0-9]*(?:-[a-z0-9]+)*$',
 'scenario': rf'^scn\.{PK}\.[a-z][a-z0-9]*(?:-[a-z0-9]+)*$',
 'case':   rf'^cas\.{PK}\.[a-z][a-z0-9]*(?:-[a-z0-9]+)*\.\d{{4}}$',
 'step':   rf'^cas\.{PK}\.[a-z][a-z0-9]*(?:-[a-z0-9]+)*\.\d{{4}}\.s\d{{2}}$',
 'run':    rf'^run\.{PK}\.\d{{8}}T\d{{6}}Z\.[0-9a-f]{{4}}$',
}
ok={'factor':['fac.shared.column-width','fac.F-str-substring.start-position'],
    'level':['lvl.shared.column-width.n65533'],
    'scenario':['scn.O-gen-index-pilot.virtual-create-index'],
    'case':['cas.O-gen-index-pilot.virtual-create-index.0001','cas.F-str-substring.start-neg1-binary5.0001'],
    'step':['cas.O-gen-index-pilot.virtual-create-index.0001.s03'],
    'run':['run.F-str-substring.20270115T093012Z.4f2a']}
bad={'factor':['fac.F-str-substring.start_position','fac.F-str-substring.8.0.22'],
     'level':['lvl.shared.column-width.65533'],
     'case':['cas.F-str-substring.start-neg1.8.0.22','cas.F-str-substring.start_neg1.0001'],
     'step':['cas.F-str-substring.start-neg1.0001.s3'],
     'run':['run.F-str-substring.20270115T093012Z.4F2A']}
for k,v in ok.items():
    for s in v: assert re.match(R[k],s), (k,s)
for k,v in bad.items():
    for s in v: assert not re.match(R[k],s), (k,s)
print('all example IDs classified as expected')
PY

# 3) 历史 ID 形态核对（预期：417 条全部匹配历史形态，且不匹配任何新 ID 正则）
python3 - <<'PY'
import json,re
ids=[json.loads(l)['id'] for l in open('evidence/mysql-8.0.45/cases.jsonl')]
legacy=re.compile(r'^(width|value|substring|trigger|charset|generated_target|generated_source|generated_reject)-[0-9a-f]{12}$')
print(sum(1 for i in ids if legacy.match(i)), 'of', len(ids), 'match legacy pattern')
print('any legacy id starts with cas./scn./fac./lvl./run.:', any(i.startswith(('cas.','scn.','fac.','lvl.','run.')) for i in ids))
PY
```

---

## 8. 回退方式

- 本卡在项目内只新增 `contracts/terms.md`（及交接文件 `handoff/B03.json`）。回退＝删除这两个文件。
- 未修改 `plan/`、`catalog/`、`evidence/`、`lab/`、`docs/`、`lookup.py` 及任何既有文件；未执行任何数据库操作。
