# 函数清单格式契约 · MySQL 8.0.22

- 任务卡：B04「制定函数清单格式及三条定位样例」
- 目标版本：**MySQL 8.0.22**（tag `mysql-8.0.22`，commit `ee4455a33b10f1b1886044322e4893f587b319ed`）
- 文档状态：**候选契约，未经规划方验收**
- **本卡不计实测**：本文所有条目均为 `status: candidate`、`measured.state: not_measured`。源码、手册、发行说明只能作为**候选知识来源**，不得当作 8.0.22 的行为结论。
- 编制时间：2026-12-13（Asia/Shanghai）
- 适用读者：I01–I08（函数清单清点）、B05（版本差异）、B09/B12（契约与校验）、W01/W02（源码映射）

---

## 1. 范围与用途

本契约规定“函数清单条目”的字段、取值与校验规则，并用三条定位样例演示**出处如何记录**：

| 样例 | 类别 | 演示重点 |
|---|---|---|
| 一 · `SUBSTRING` | 普通标量函数（**但走语法路径**） | 规范名 / 别名 / 签名形态 / 易混淆条目 / 与任务卡前提的差异 |
| 二 · `COUNT` | 语法特例（聚合 + 可选窗口子句） | 聚合类登记路径、窗口化条件、源码级限制、引用陷阱 |
| 三 · 不可见列 | 待排除项（8.0.23 起） | 版本排除判定、**关键字存在 ≠ 特性存在**、正反两侧证据 |

清单覆盖对象（`kind`）：SQL 函数、运算符、聚合函数、窗口函数、语法特例、以及需要登记的**特性/待排除项**。清单**不记录**行为结论；结论由 claims 层（B11/B35）承载。

---

## 2. 条目字段

### 2.1 字段定义

| 字段 | 必填 | 类型 / 取值 | 说明与校验规则 |
|---|---|---|---|
| `entry_id` | 是 | `fn.<slug>` 或 `feat.<slug>` | 清单内全局唯一；遵循 `contracts/terms.md` §2.1 通用规则（小写、`-` 连接、`.` 分层、不含版本/构建/时间）。**前缀为建议，需规划方确认后回写 terms.md §2.2 补充表** |
| `canonical_name` | 是 | 字符串（SQL 规范名，大写） | 清单内唯一；与其它条目的 `aliases[].name` 冲突时必须在双方 `confusable_entries` 互相登记 |
| `kind` | 是 | `sql_function` / `operator` / `aggregate` / `window_function` / `syntax` / `feature` | 决定后续清点范围 |
| `semantic_class` | 是 | `scalar` / `aggregate` / `aggregate_or_window` / `window_only` / `ddl_syntax` / `other` | 与 `kind` 交叉校验：`aggregate` 不得标 `scalar` |
| `registration_path` | 是 | `native_registry` / `lexer_grammar` / `aggregate_class` / `plugin` / `unknown` | 必须附判定证据（§3）；`unknown` 必须写明已查位置 |
| `aliases[]` | 否 | 数组；每项：`name`、`alias_kind`（`lexer_symbol` / `grammar_production` / `manual_synonym` / `unknown`）、`source`、`equivalence`（`unverified` / `source_supported` / `measured`）、`note` | **别名等价性默认 `unverified`**；只有实测或明确来源才能升级 |
| `signature.forms[]` | 是 | 数组；每项：`form_id`、`syntax`、`arity`、`source` | 每个形态必须有独立出处（文件 + 行号 + commit + 文件 SHA256） |
| `signature.arity_rule` | 是 | 字符串 | 说明参数个数由什么约束（原生登记定参/变参、语法产生式、聚合规则） |
| `signature.params[]` | 是 | 数组；每项：`position`、`name`、`unit`（`byte`/`char`/`row`/`none`/`unknown`）、`nullable`（`true`/`false`/`unknown`）、`note` | **单位与可空性未实测时必须写 `unknown`**，不得留空或猜测 |
| `signature.returns` | 是 | `type`、`nullable`、`note` | 同上，未实测写 `unknown` |
| `version.target` | 是 | `"8.0.22"` | 固定 |
| `version.available_in_target` | 是 | `yes` / `no` / `unknown` | 必须有来源；`unknown` 必须写明未知原因 |
| `version.first_available` | 否 | 版本号或 `unknown` | 无来源时写 `unknown` |
| `version.changed_in[]` | 否 | 数组；每项：版本、变更摘要、来源 | 供 B05 交叉引用 |
| `themes[]` | 是 | 计划 package ID 数组 | 必须是 `plan/index.tsv` 中存在的包 ID；为空必须写明原因 |
| `dependencies.lexer_symbols[]` | 否 | 数组（符号名 + 出处） | — |
| `dependencies.grammar_rules[]` | 否 | 数组（规则名 + 行号 + 出处） | — |
| `dependencies.item_classes[]` | 否 | 数组（类名 + 文件 + 行号） | — |
| `dependencies.source_files[]` | 否 | 数组（路径 + commit + SHA256） | 行号引用必须与 SHA256 绑定 |
| `dependencies.system_variables[]` | 否 | 数组 | — |
| `dependencies.confusable_entries[]` | 否 | `entry_id` 数组或 `pending:<name>` | 易混淆条目必须显式登记，禁止静默合并 |
| `dependencies.prerequisites` | 否 | 字符串 | 前置条件（如需要窗口子句、需要特定会话设置） |
| `sources[]` | 是 | 数组；每项：`type`（`upstream_source` / `manual` / `release_notes` / `other`）、`url`、`commit`、`path`、`lines`、`sha256`、`retrieved_utc`、`evidence_grade`（`source` / `manual` / `archive`）、`applicability_note` | 至少一条 `upstream_source`；手册条目必须写适用性限制 |
| `status` | 是 | `candidate` / `observed` / `verified` / `review` / `conflict` / `not_run` / `blocked` | 本卡条目一律 `candidate` |
| `measured` | 是 | `{"state": "not_measured" \| "measured", "run_id": ..., "reason": ...}` | 本卡一律 `not_measured` |
| `exclusion` | 条件必填 | `{"excluded_from_target": true/false, "introduced_in": ..., "reason": ..., "evidence": [...]}` | 待排除项必填；`available_in_target: "no"` 时必填 |
| `open_questions[]` | 否 | 字符串数组 | 必须写明“待实测/待核实” |

### 2.2 校验规则（B12 实现）

1. `entry_id` 唯一；`canonical_name` 唯一；`aliases[].name` 不得与其它条目的 `canonical_name` 相同（相同则必须在双方登记 `confusable_entries`）。
2. `signature.forms[]` 每一项必须有 `source`，且 `source.lines` 必须能在 `source.sha256` 对应的文件中复核（复核时先校验 SHA256，再看行号）。
3. `version.available_in_target` 必须有来源；`no` 必须配 `exclusion`。
4. `themes[]` 必须能在 `plan/index.tsv` 找到对应包；找不到即报错。
5. `dependencies.confusable_entries[]` 指向的 `entry_id` 必须存在，或以 `pending:` 前缀标记为待补。
6. `status` 不得为 `verified`，除非 `measured.state == "measured"` 且有 `run_id` 与复核记录。
7. 未实测的字段（单位、可空性、返回类型、别名等价性）必须显式写 `unknown` / `unverified`，**禁止留空、禁止用推测值填充**。
8. 任何“语法层拒绝”“报错码”的表述，若无实测证据，必须标注 `source_only`，并进入 `open_questions`。

### 2.3 骨架示例

```json
{
  "entry_id": "fn.example",
  "canonical_name": "EXAMPLE",
  "kind": "sql_function",
  "semantic_class": "scalar",
  "registration_path": "unknown",
  "aliases": [],
  "signature": {"forms": [], "arity_rule": "", "params": [], "returns": {"type": "unknown", "nullable": "unknown", "note": ""}},
  "version": {"target": "8.0.22", "available_in_target": "unknown", "first_available": "unknown", "changed_in": [], "source": []},
  "themes": [],
  "dependencies": {"lexer_symbols": [], "grammar_rules": [], "item_classes": [], "source_files": [], "system_variables": [], "confusable_entries": [], "prerequisites": ""},
  "sources": [],
  "status": "candidate",
  "measured": {"state": "not_measured", "reason": "B04 不计实测"},
  "open_questions": []
}
```

---

## 3. 登记路径分类与判定方法

| `registration_path` | 判定依据 | 可复现命令（8.0.22） |
|---|---|---|
| `native_registry` | `sql/item_create.cc` 的 `func_array[]` 中有条目 | `curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/item_create.cc \| grep -nE '^\s*\{"<NAME>",'` |
| `lexer_grammar` | `sql/lex.h` 有 `SYM_FN`/`SYM` 符号，且 `sql/sql_yacc.yy` 有 `%token` 与产生式 | `grep -nE 'SYM_FN\("<NAME>"' sql/lex.h`；`grep -nE '^%token +<TOKEN>' sql/sql_yacc.yy`；`grep -n "<TOKEN> '('" sql/sql_yacc.yy` |
| `aggregate_class` | `sql/sql_yacc.yy` 的 `sum_expr`/`set_function_specification` 产生式 + `sql/item_sum.h` / `sql/parse_tree_items.h` 的聚合类 | `grep -n "<NAME>_SYM '('" sql/sql_yacc.yy`；`grep -n "class Item_sum_<name>" sql/item_sum.h` |
| `plugin` | 插件注册（`sql/sql_plugin.cc` 等） | 需单独清点；本卡未覆盖 |
| `unknown` | 上述均未命中 | 必须写明已查位置与命令 |

**关键判定纪律**：
1. `func_array` 查不到 **不等于** 该名字不存在；必须继续查 `sql/lex.h`、`sql/sql_yacc.yy`、`sql/item_sum.h`、`sql/parse_tree_items.h`。
2. 关键字（token）存在 **不等于** 特性存在（见样例三）。
3. 行号与文件版本强绑定：引用行号时必须同时给出该文件的 SHA256。
4. `sql/sql_yacc.yy` 中同名 token 可能出现在**不同语句分支**（如 `COUNT(*)` 在 `SHOW` 分支），必须确认所属规则。

---

## 4. 来源与证据等级

| `evidence_grade` | 含义 | 限制 |
|---|---|---|
| `source` | 上游源码（tag/commit + 文件 SHA256 + 行号） | 可证明“代码如何写”，**不能**证明运行时行为；行为仍需实测 |
| `manual` | 官方手册页面 | 8.0 手册**跨补丁更新**，不能单独证明 8.0.22 行为 |
| `archive` | 第三方存档的官方页面副本（如 Wayback） | 必须标注快照时间；只能说明“当时文档如此” |
| （实测） | 本项目 run 证据 | 本卡无 |

本环境限制：`dev.mysql.com` 直连返回 **HTTP 403**（Oracle “Technical Difficulties” 页），因此手册与发行说明只能通过 Wayback 快照或 CDN 取得；引用时必须写明来源类型。

### 4.1 本文引用的上游文件（全部已下载并校验 SHA256）

| 文件（8.0.22，除注明外） | 字节 | SHA256 |
|---|---:|---|
| `sql/item_create.cc` | 76,888 | `47ea13511f341c940c1ef4f11e19ee55425439dc393fb0270c044de8543ad468` |
| `sql/sql_yacc.yy` | 533,945 | `9ac373d454addf76050c43ffcd618bd55f3bea201dc00d4fe329098ef5cd7e45` |
| `sql/lex.h` | 32,013 | `4f98a3344a9daebf03146576e700137b288ad1e6a1dee5f018f537b2701012f2` |
| `sql/item_strfunc.h` | 55,197 | `3297115aaacb7cba1e88558ccc036c97774e9e0a4e059bb0394909264a9c85e3` |
| `sql/item_strfunc.cc` | 173,646 | `4205b68f0a075726ca7e6d461558da890ad655931b980a8e0a756c6c9d4fabfb` |
| `sql/item_sum.h` | 97,255 | `928b36178c6e51971cad5a3ce14db856ba365e5daa0c257215e7cf7fff0eca65` |
| `sql/item_sum.cc` | 193,164 | `c86f866aeba17506d6fdb98f32f334484fca8323169c97e7ee5c77387d5ceacc` |
| `sql/parse_tree_items.h` | 16,244 | `881e5167d434b63f112e0d3d1ffbe76b91d32087d48e0f5e58d260c60c123e95` |
| `sql/parse_tree_nodes.h` | 161,143 | `e1443bd1bd8afc5dbea8f9fd4ba752aeae88efba65dfa87b2ce32763a22b92bd` |
| `sql/sql_resolver.cc` | 256,781 | `9da76777c781b96c60747fc335b9790ca15fe1f37f65cd66289a0e8e6d2caac9` |
| `sql/item.h` | 250,853 | `c6918a369835b43be2e86f07d8391f374dca6ef882f52425d57fc19c41c7996f` |
| `sql/key_spec.h` | 10,082 | `b5349cbe62d381997c4c4a03495baf934ea3acb8d0bffb4d560bb1df861f4ec3` |
| `sql/sys_vars.cc` | 291,138 | `4f9129f68a1f3eb6f2f253bbd45eadc4a221ba875c9ebd0258baf7a7f82aab8b` |
| `sql/sql_yacc.yy`（8.0.23） | 548,212 | `d4ef568b7ac79d34bd800ca63d561fca28d16bb78f616dd9ced15bb22feea818` |
| `sql/parse_tree_nodes.h`（8.0.23） | 162,621 | `d0c9088cdb53b7b91e0dce0460a0c10acf4a8b36f7d53a2dbbe6677b0e252c9e` |
| `sql/parse_tree_column_attrs.h`（8.0.23） | 29,220 | `57514946cae7de895aab248d7b7b197fcb4824602054ae6a94ec7bbdd4f03330` |
| `sql/sql_yacc.yy`（8.0.31） | 561,426 | `94c4adf5bd24efc700d932a0e9db3d0ec84e8fc6879c382702214885f3a23b90` |
| `sql/sys_vars.cc`（8.0.21） | 286,479 | `f62e496c1711bfeb95f60b264195acad05f4244abeac68c6a6cc1145d671a32c` |

相关 tag → commit：`mysql-8.0.21` = `f8cdce86448a211511e8a039c62580ae16cb96f5`；`mysql-8.0.22` = `ee4455a33b10f1b1886044322e4893f587b319ed`；`mysql-8.0.23` = `7ed30a748964c009d4909cb8b4b22036ebdef239`；`mysql-8.0.31` = `a246bad76b9271cb4333634e954040a970222e0a`（均为轻量标签，`git ls-remote` 无 `^{}` 剥离行）。

### 4.2 本文引用的手册快照（Wayback，`/web/<ts>id_/`）

| 页面 | 快照时间 | 字节 | SHA256 |
|---|---|---:|---|
| `refman/8.0/en/string-functions.html` | `20201204182756` | 163,767 | `c011761d54adf5f13a10dc12d268ba7a66671f722c3fa72e54b3685e78077ad2` |
| `refman/8.0/en/aggregate-functions.html` | `20201023094207` | 130,690 | `207291eeefc528c598ffcc4fbebbbe4861b9a7c5bf01a8eab902ceeef62b0a76` |
| `refman/8.0/en/invisible-indexes.html` | `20201113095243` | 91,305 | `b0ba887574263d5b97ade7a9c5ed6d3ad0245acbc83f9305e9b381d82a2d9de3` |

三个快照时间均落在 8.0.22（2020-10-19 GA）与 8.0.23（2021-01-18 GA）之间，**比现网 8.0 手册更接近 8.0.22，但仍不能单独证明 8.0.22 行为**。

---

## 5. 样例一 · `SUBSTRING`（普通标量函数，但走语法路径）

### 5.1 出处核对

| 判定项 | 结论 | 出处（8.0.22） |
|---|---|---|
| `func_array` 原生登记 | **无** `SUBSTRING` / `SUBSTR` / `MID` 条目 | `sql/item_create.cc:1317`（`func_array[]` 起始）；`grep -nE '^\s*\{"(SUBSTRING\|SUBSTR\|MID)",'` 无输出（exit 1） |
| 词法符号 | `MID`、`SUBSTR`、`SUBSTRING` 三个名字映射到**同一 token `SUBSTRING`** | `sql/lex.h:810` `{SYM_FN("MID", SUBSTRING)}`；`:820` `{SYM_FN("SUBSTR", SUBSTRING)}`；`:821` `{SYM_FN("SUBSTRING", SUBSTRING)}` |
| token 声明 | `%token SUBSTRING 811`（**无** `<lexer.keyword>` 标注） | `sql/sql_yacc.yy:1111` |
| 语法产生式（4 条） | 见 §5.2 | `sql/sql_yacc.yy:10300 / 10304 / 10308 / 10312`，所属规则 `function_call_nonkeyword:`（`:10248`），被 `simple_expr:`（`:9981`）引用 |
| Item 类 | `Item_func_substr : Item_str_func`；2 参与 3 参构造；`func_name()` 返回 `"substr"` | `sql/item_strfunc.h:434–450` |
| 实现入口 | `Item_func_substr::val_str`（`:1455`）、`Item_func_substr::resolve_type`（`:1498`） | `sql/item_strfunc.cc` |
| 易混淆条目 | `SUBSTRING_INDEX`（原生登记，**定参 3**）`sql/item_create.cc:1594`；`REGEXP_SUBSTR`（原生登记，**变参 2..5**）`sql/item_create.cc:1476` | 与 `SUBSTRING` **无关**，必须分列 |

### 5.2 签名形态（源码可证，行为未实测）

| `form_id` | 语法 | arity | 构造 | 行号 |
|---|---|---:|---|---|
| `comma-3` | `SUBSTRING '(' expr ',' expr ',' expr ')'` | 3 | `Item_func_substr(@$, $3,$5,$7)` | 10300 |
| `comma-2` | `SUBSTRING '(' expr ',' expr ')'` | 2 | `Item_func_substr(@$, $3,$5)` | 10304 |
| `from-for` | `SUBSTRING '(' expr FROM expr FOR_SYM expr ')'` | 3 | `Item_func_substr(@$, $3,$5,$7)` | 10308 |
| `from` | `SUBSTRING '(' expr FROM expr ')'` | 2 | `Item_func_substr(@$, $3,$5)` | 10312 |

参数个数**只由语法产生式约束**（2 或 3）。`SUBSTRING(x)` 这类 1 参调用不在语法内；由于不经原生函数路径，**预期**不会触发 `ER_WRONG_PARAMCOUNT_TO_NATIVE_FCT`（该错误在 `sql/item_create.cc:949 / 1009 / 1036` 的原生函数路径中），而是语法层拒绝——**此为源码推断，未实测**。

### 5.3 条目（节选，完整字段见 §2.3 骨架）

```json
{
  "entry_id": "fn.substring",
  "canonical_name": "SUBSTRING",
  "kind": "sql_function",
  "semantic_class": "scalar",
  "registration_path": "lexer_grammar",
  "aliases": [
    {"name": "SUBSTR", "alias_kind": "lexer_symbol", "source": "sql/lex.h:820 (8.0.22)", "equivalence": "unverified", "note": "与 SUBSTRING 共用 token；语法形态是否全部可用、行为是否完全一致未实测"},
    {"name": "MID", "alias_kind": "lexer_symbol", "source": "sql/lex.h:810 (8.0.22)", "equivalence": "unverified", "note": "手册只记录 3 参形态 MID(str,pos,len)；源码显示同 token，4 种形态是否都接受未实测"}
  ],
  "signature": {
    "forms": [
      {"form_id": "comma-3", "syntax": "SUBSTRING(expr, expr, expr)", "arity": 3, "source": "sql/sql_yacc.yy:10300"},
      {"form_id": "comma-2", "syntax": "SUBSTRING(expr, expr)", "arity": 2, "source": "sql/sql_yacc.yy:10304"},
      {"form_id": "from-for", "syntax": "SUBSTRING(expr FROM expr FOR expr)", "arity": 3, "source": "sql/sql_yacc.yy:10308"},
      {"form_id": "from", "syntax": "SUBSTRING(expr FROM expr)", "arity": 2, "source": "sql/sql_yacc.yy:10312"}
    ],
    "arity_rule": "仅 2 或 3 参，由 function_call_nonkeyword 产生式约束；1 参不在语法内（source_only，未实测）",
    "params": [
      {"position": 1, "name": "str", "unit": "unknown", "nullable": "unknown", "note": "单位（字节/字符）依输入类型与列类型而定，待实测"},
      {"position": 2, "name": "pos", "unit": "unknown", "nullable": "unknown", "note": "负值语义见手册快照；边界行为待实测"},
      {"position": 3, "name": "len", "unit": "unknown", "nullable": "unknown", "note": "省略时为 2 参形态"}
    ],
    "returns": {"type": "unknown", "nullable": "unknown", "note": "源码为 Item_str_func；实际返回类型与可空性待实测"}
  },
  "version": {"target": "8.0.22", "available_in_target": "yes", "first_available": "unknown", "changed_in": [], "source": ["sql/sql_yacc.yy:10300-10312", "sql/lex.h:810,820,821"]},
  "themes": ["F-str-substring"],
  "dependencies": {
    "lexer_symbols": ["SUBSTRING (sql/lex.h:821)", "SUBSTR (sql/lex.h:820)", "MID (sql/lex.h:810)"],
    "grammar_rules": ["function_call_nonkeyword (sql/sql_yacc.yy:10248)", "simple_expr (sql/sql_yacc.yy:9981)"],
    "item_classes": ["Item_func_substr (sql/item_strfunc.h:434-450)"],
    "source_files": ["sql/sql_yacc.yy", "sql/lex.h", "sql/item_strfunc.h", "sql/item_strfunc.cc"],
    "system_variables": [],
    "confusable_entries": ["pending:fn.substring-index", "pending:fn.regexp-substr"],
    "prerequisites": "无（语法层）"
  },
  "status": "candidate",
  "measured": {"state": "not_measured", "reason": "B04 不计实测"},
  "open_questions": [
    "1 参调用的实际错误阶段与错误码（source_only：预期为语法层拒绝）",
    "SUBSTR / MID 与 SUBSTRING 是否行为等价（含 FROM / FROM..FOR 形态）",
    "pos / len 的单位（字节 vs 字符）在 BINARY / VARBINARY / VARCHAR 下的差异",
    "负 pos、len<1、NULL 参数的实际结果与警告"
  ]
}
```

### 5.4 相关主题与计划包

`F-str-substring`（SUBSTRING/SUBSTR/MID 的起点和长度）；相关但不同条目：`F-str-split`（`SUBSTRING_INDEX`）、`F-re-substr`（`REGEXP_SUBSTR`）、`S-fn-bind`（SUBSTRING 起点参数的绑定表达）。

### 5.5 手册片段（`archive`，快照 `20201204182756`）

- `SUBSTR(str,pos), SUBSTR(str FROM pos), SUBSTR(str,pos,len), SUBSTR(str FROM pos FOR len)`；`SUBSTR() is a synonym for SUBSTRING().`
- `MID(str,pos,len)`；`MID(str,pos,len) is a synonym for SUBSTRING(str,pos,len).`
- `SUBSTRING(...)`：`The forms that use FROM are standard SQL syntax. It is also possible to use a negative value for pos.` … `This function is multibyte safe.` … `If len is less than 1, the result is the empty string.`

**差异保留（不得自行消除）**：手册只记录 `MID` 的 3 参形态，而源码把 `MID` 映射到同一 token（4 种形态）。两者不一致，**以源码为候选依据、标记待复核**，不得据此断言 `MID` 支持 `FROM` 形态。

---

## 6. 样例二 · `COUNT`（语法特例：聚合 + 可选窗口子句）

### 6.1 出处核对

| 判定项 | 结论 | 出处（8.0.22） |
|---|---|---|
| `func_array` 原生登记 | **无** `COUNT` 条目 | `grep -nE '^\s*\{"COUNT",'` 无输出；`func_array` 中仅有 `BIT_COUNT`（`sql/item_create.cc:1330`） |
| 词法符号 | `{SYM_FN("COUNT", COUNT_SYM)}` | `sql/lex.h:800` |
| token 声明 | `%token COUNT_SYM 352` | `sql/sql_yacc.yy:652` |
| 语法产生式（3 条，均带 `opt_windowing_clause`） | 见 §6.2 | `sql/sql_yacc.yy:10614 / 10618 / 10622`，所属规则 `sum_expr:`（`:10573`），经 `set_function_specification:`（`:10568`）被 `simple_expr:` 引用 |
| 辅助规则 | `in_sum_expr:`（`:11082`）、`opt_all:`（`:11822`）、`opt_windowing_clause:`（`:10816`）、`windowing_clause:`（`:10827`，`OVER_SYM window_name_or_spec`） | `sql/sql_yacc.yy` |
| 聚合类 | `Item_sum_count : Item_sum_int`（`maybe_null = false`） | `sql/item_sum.h:1066–1110` |
| `COUNT(*)` 特化类 | `PTI_count_sym : Item_sum_count` | `sql/parse_tree_items.h:410–418` |
| 窗口化判定 | `Item_sum::itemize`：`if (m_window) { … m_is_window_function = true; set_wf(); } else { mark_as_sum_func(...); }` | `sql/item_sum.cc:86–111`（`:90`、`:96`） |
| 字段 | `bool m_is_window_function;` | `sql/item.h:3230` |
| 解析器使用 | `m_is_window_function` 判定聚合 vs 窗口 | `sql/sql_resolver.cc:4477 / 4481 / 4614 / 4743 / 4854 / 5628` |
| **限制** | `Item_sum::check_wf_semantics1`：`if (with_distinct) my_error(ER_NOT_SUPPORTED_YET, MYF(0), "<window function>(DISTINCT ..)")` | `sql/item_sum.cc:382–400`（错误在 `:396`） |
| 类注释 | `Most set functions (e.g. SUM, COUNT, AVG) can also be used as window functions … - not supporting DISTINCT` | `sql/item_sum.h:381–386` |
| **干扰项（勿误引）** | `COUNT_SYM '(' '*' ')' WARNINGS` / `ERRORS` 属于 `SHOW` 分支，**不是聚合** | `sql/sql_yacc.yy:13144 / 13152` |
| 另一易混淆 token | `ROW_COUNT_SYM '(' ')'` | `sql/sql_yacc.yy:10418`（不同函数） |
| 非专用窗口函数 | `window_func_call:`（`:10680`）注释为 “Window functions which do not exist as set functions”，其中**无** `COUNT` | `sql/sql_yacc.yy:10680` |

### 6.2 签名形态（源码可证，行为未实测）

| `form_id` | 语法 | 构造 | 行号 |
|---|---|---|---|
| `star` | `COUNT_SYM '(' opt_all '*' ')' opt_windowing_clause` | `PTI_count_sym(@$, $6)` | 10614 |
| `expr` | `COUNT_SYM '(' in_sum_expr ')' opt_windowing_clause` | `Item_sum_count(@$, $3, $5)` | 10618 |
| `distinct` | `COUNT_SYM '(' DISTINCT expr_list ')' opt_windowing_clause` | `new Item_sum_count(@$, $4, $6)`（裸 `new`，非 `NEW_PTN`） | 10622 |

### 6.3 条目（节选）

```json
{
  "entry_id": "fn.count",
  "canonical_name": "COUNT",
  "kind": "aggregate",
  "semantic_class": "aggregate_or_window",
  "registration_path": "aggregate_class",
  "aliases": [],
  "signature": {
    "forms": [
      {"form_id": "star", "syntax": "COUNT([ALL] *) [OVER ...]", "arity": 0, "source": "sql/sql_yacc.yy:10614"},
      {"form_id": "expr", "syntax": "COUNT([ALL] expr) [OVER ...]", "arity": 1, "source": "sql/sql_yacc.yy:10618"},
      {"form_id": "distinct", "syntax": "COUNT(DISTINCT expr_list) [OVER ...]", "arity": "1..n", "source": "sql/sql_yacc.yy:10622"}
    ],
    "arity_rule": "由 sum_expr 产生式约束；三条产生式均带 opt_windowing_clause",
    "params": [
      {"position": 1, "name": "expr / expr_list / *", "unit": "none", "nullable": "unknown", "note": "NULL 计数语义待实测"}
    ],
    "returns": {"type": "BIGINT（手册快照）", "nullable": "false（源码 item_sum.h resolve_type 设 maybe_null=false，source_only）", "note": "实际结果类型与元数据待实测"}
  },
  "version": {"target": "8.0.22", "available_in_target": "yes", "first_available": "unknown", "changed_in": [], "source": ["sql/sql_yacc.yy:10614-10625", "sql/lex.h:800", "sql/item_sum.h:1066-1110"]},
  "themes": ["F-agg-count"],
  "dependencies": {
    "lexer_symbols": ["COUNT_SYM (sql/lex.h:800)"],
    "grammar_rules": ["sum_expr (sql/sql_yacc.yy:10573)", "set_function_specification (:10568)", "in_sum_expr (:11082)", "opt_all (:11822)", "opt_windowing_clause (:10816)", "windowing_clause (:10827)"],
    "item_classes": ["Item_sum_count (sql/item_sum.h:1066-1110)", "PTI_count_sym (sql/parse_tree_items.h:410-418)"],
    "source_files": ["sql/sql_yacc.yy", "sql/lex.h", "sql/item_sum.h", "sql/item_sum.cc", "sql/parse_tree_items.h", "sql/item.h", "sql/sql_resolver.cc"],
    "system_variables": [],
    "confusable_entries": ["pending:fn.bit-count", "pending:fn.row-count", "pending:syntax.show-count-warnings"],
    "prerequisites": "作为窗口函数使用时需要 OVER 子句；带 DISTINCT 时不能窗口化（source_only）"
  },
  "status": "candidate",
  "measured": {"state": "not_measured", "reason": "B04 不计实测"},
  "open_questions": [
    "COUNT(DISTINCT ...) OVER (...) 的实际错误码与错误阶段（source_only：ER_NOT_SUPPORTED_YET）",
    "COUNT(*) / COUNT(expr) / COUNT(DISTINCT) 的结果元数据与可空性",
    "窗口化 COUNT 在 HAVING / ORDER BY / 子查询中的位置限制（源码另有 ER_WINDOW_INVALID_WINDOW_FUNC_USE，未逐项核实）"
  ]
}
```

### 6.4 手册片段与**引用陷阱**（`archive`，快照 `20201023094207`）

`COUNT` 条目原文包含：`COUNT(expr) [over_clause]`、`Returns a count of the number of non-NULL values of expr …`、`The result is a BIGINT value.`、`If there are no matching rows, COUNT() returns 0.`、`This function executes as a window function if over_clause is present.`、`COUNT(*) is somewhat different …`、`As of MySQL 8.0.13, SELECT COUNT(*) FROM tbl_name query performance for InnoDB tables is optimized …`。

**引用陷阱（已核实）**：`COUNT` 条目**上方**紧邻的 `As of MySQL 8.0.12, this function executes as a window function if over_clause is present.` 属于**前一个聚合函数**，不得误挂到 `COUNT` 上；`COUNT(DISTINCT expr,[expr...])` 条目**没有** “executes as a window function” 一句，与源码 `item_sum.cc:396` 的限制一致。

---

## 7. 样例三 · 待排除项：不可见列（8.0.23 起）

### 7.1 判定与出处

| 判定项 | 结论 | 出处 |
|---|---|---|
| 8.0.22 是否支持**不可见列** | **否**（目标版本不可用） | 8.0.22 `sql/sql_yacc.yy` 与 `sql/parse_tree_nodes.h` 中 `grep -n 'PT_column_visibility_attr\|PT_alter_table_column_visibility'` **无输出**（exit 1） |
| 8.0.23 是否支持 | 是 | 8.0.23 `sql/sql_yacc.yy:7465`（`PT_column_visibility_attr`）、`:8930`（`PT_alter_table_column_visibility`）；`sql/parse_tree_nodes.h:4011`（类定义）；`sql/parse_tree_column_attrs.h:511–513` |
| 8.0.23 语法位置 | `column_attribute:` 新增 `\| visibility`（`:7463–7466`）；`ALTER opt_column ident SET_SYM visibility`（`:8928–8930`） | 8.0.23 `sql/sql_yacc.yy` |
| **关键字 `INVISIBLE` 在 8.0.22 已存在** | 是，且**已用于索引** | 8.0.22 `sql/sql_yacc.yy:1215`（`%token<lexer.keyword> INVISIBLE_SYM 911`）、`:7505`（`visibility: VISIBLE_SYM \| INVISIBLE_SYM`）、`:14708`（`ident_keywords_unambiguous`）；`sql/parse_tree_nodes.h:2200`（`PT_index_visibility`）；`sql/key_spec.h:77`（`bool is_visible = true;`）；`sql/sys_vars.cc:3222`（`use_invisible_indexes`） |
| 不可见索引早于 8.0.22 | 是 | 8.0.21 `sql/sys_vars.cc:3119` 已有 `use_invisible_indexes` |
| 手册佐证 | 8.0.22 时代快照已无条件陈述支持不可见索引 | `invisible-indexes.html`（快照 `20201113095243`）：`MySQL supports invisible indexes; that is, indexes that are not used by the optimizer.` |

**判定纪律（重要）**：**关键字存在 ≠ 特性存在**。排除项必须用**语义符号**（`PT_column_visibility_attr` / `PT_alter_table_column_visibility`）判定，不能用 `INVISIBLE` 关键字是否出现在语法文件中判定；否则会把 8.0.22 误判为“已支持不可见列”。

### 7.2 条目（节选）

```json
{
  "entry_id": "feat.invisible-column",
  "canonical_name": "INVISIBLE",
  "kind": "feature",
  "semantic_class": "ddl_syntax",
  "registration_path": "lexer_grammar",
  "aliases": [],
  "signature": {
    "forms": [
      {"form_id": "column-attr", "syntax": "<column definition> [VISIBLE | INVISIBLE]", "arity": 0, "source": "8.0.23 sql/sql_yacc.yy:7463-7466（8.0.22 无对应产生式）"},
      {"form_id": "alter-set", "syntax": "ALTER TABLE t ALTER [COLUMN] col SET {VISIBLE | INVISIBLE}", "arity": 0, "source": "8.0.23 sql/sql_yacc.yy:8928-8930（8.0.22 无对应产生式）"}
    ],
    "arity_rule": "列属性，非函数调用",
    "params": [],
    "returns": {"type": "none", "nullable": "none", "note": "DDL 语法"}
  },
  "version": {"target": "8.0.22", "available_in_target": "no", "first_available": "8.0.23（源码差异证据；发行说明未能在本环境直连核实）", "changed_in": [{"version": "8.0.23", "summary": "新增列可见性属性与 ALTER ... SET VISIBLE/INVISIBLE", "source": "8.0.23 sql/sql_yacc.yy:7465,8930"}], "source": ["8.0.22 vs 8.0.23 源码差异"]},
  "themes": ["O-column-invisible-version"],
  "dependencies": {
    "lexer_symbols": ["INVISIBLE_SYM（8.0.22 已存在，用于索引）"],
    "grammar_rules": ["column_attribute（8.0.23 新增 visibility 分支）"],
    "item_classes": ["PT_column_visibility_attr (8.0.23 sql/parse_tree_column_attrs.h:511)", "PT_alter_table_column_visibility (8.0.23 sql/parse_tree_nodes.h:4011)"],
    "source_files": ["sql/sql_yacc.yy", "sql/parse_tree_nodes.h", "sql/parse_tree_column_attrs.h"],
    "system_variables": ["use_invisible_indexes（8.0.22 已存在，但**只作用于索引**）"],
    "confusable_entries": ["pending:feat.invisible-index"],
    "prerequisites": "无"
  },
  "exclusion": {
    "excluded_from_target": true,
    "introduced_in": "8.0.23",
    "reason": "8.0.22 语法中不存在列可见性属性与 ALTER ... SET VISIBLE/INVISIBLE；不得进入 8.0.22 正例基线",
    "evidence": ["8.0.22 grep 无 PT_column_visibility_attr / PT_alter_table_column_visibility", "8.0.23 同名符号存在"]
  },
  "status": "candidate",
  "measured": {"state": "not_measured", "reason": "B04 不计实测"},
  "open_questions": [
    "8.0.22 上书写 INVISIBLE 列属性时的实际错误阶段与错误码（待实测；计划包 O-column-invisible-version 已按负例设计）",
    "发行说明中“8.0.23 引入不可见列”的官方原文（本环境 dev.mysql.com 403，未直接核实；B05 负责）"
  ]
}
```

### 7.3 补充对照（同类判定方法，供 I01–I08 与 B05 复用）

| 特性 | 8.0.22 侧 | 后续版本侧 | 判定要点 |
|---|---|---|---|
| `INTERSECT` / `EXCEPT` 集合运算符 | `sql/sql_yacc.yy` 中 `grep -c INTERSECT` = **0**；`EXCEPT_SYM` 仅用于角色授权（`:15114`）与异常条件（token `:1217`）；`query_expression_body:`（`:9438`）只有 `query_primary` 与 `UNION_SYM` 分支 | 8.0.31 `sql/sql_yacc.yy:1382`（`%token INTERSECT_SYM 1200`）、`:1412`（`%left INTERSECT_SYM`）、`:9924–9931`（`PT_except` / `PT_intersect`） | 8.0.22 **不支持**；计划包 `S-union-duplicates` 的排除边界已注明“不含 8.0.31 才引入的 INTERSECT、EXCEPT” |
| 带括号的查询表达式 | 8.0.22 **已存在**：`query_expression_body:`（`:9438`）含 `query_expression_parens` 分支，规则 `query_expression_parens:`（`:9462`） | — | 版本结论由 **B05** 负责；本卡只记录源码事实，不下版本结论 |
| 不可见索引 | 8.0.22 **已存在**（`PT_index_visibility`、`use_invisible_indexes`） | — | 与不可见列**必须分列**，不得合并为“不可见特性” |

---

## 8. 与任务卡前提的差异（保留双方依据，标记待复核）

任务卡 B04 的验收写法为“以 SUBSTRING、COUNT 和一个已知后续版本特性演示**普通函数、语法特例和待排除项**”，其隐含前提是 `SUBSTRING` 属于 `item_create.cc` 原生登记的普通函数。**源码核对结果与该前提不一致**：

| 项 | 任务卡隐含前提 | 8.0.22 源码事实 | 处理 |
|---|---|---|---|
| `SUBSTRING` 登记路径 | 普通函数（原生登记） | `func_array` 中**无** `SUBSTRING`/`SUBSTR`/`MID`；实际路径为 词法符号 → 语法产生式 → `Item_func_substr` | **保留差异**，不修改任务卡；在本文件 §5 与 §3 中记录判定方法与否定证据，并提请规划方确认 |
| `COUNT` 登记路径 | 语法特例 | 与卡一致（聚合类 + 可选窗口子句），且**不在** `func_array` | 无差异 |
| 待排除项 | “一个已知后续版本特性” | 选用**不可见列**（8.0.23）；同时说明 `INVISIBLE` 关键字在 8.0.22 已用于索引，故不能用关键字判定 | 记录为判定纪律 |

**本卡未修改 `plan/` 任何文件**；若规划方认为应把“普通函数”样例改为真正的原生登记函数（例如 `SUBSTRING_INDEX` 或 `REGEXP_SUBSTR`），请在验收意见中指出，本卡可按同一格式补充。

---

## 9. 未完成事项、风险与建议补充任务

| 编号 | 事项 | 影响 | 建议 |
|---|---|---|---|
| U1 | 手册直连 `dev.mysql.com` 全部 403 | 手册与发行说明只能取存档 | 引用时标注 `archive` 与快照时间；如需现网手册，需可访问 dev.mysql.com 的环境 |
| U2 | `entry_id` 前缀 `fn.` / `feat.` 未写入 `contracts/terms.md` | 清单 ID 与全局 ID 体系未统一 | **建议**：规划方确认后回写 terms.md §2.2 补充表（本卡已按同一命名规则起草） |
| U3 | 发行说明“8.0.23 引入不可见列”未从官方原文核实 | 版本结论目前只有源码差异支撑 | 由 B05 负责；若 B05 也无法直连，需在 version-notes 中标注来源限制 |
| U4 | `plugin` 登记路径未覆盖 | 插件函数可能漏清点 | **建议补充任务**：I01–I08 清点时单列插件注册路径与检索命令 |
| U5 | 未穷举窗口函数位置限制 | `COUNT` 窗口化的边界可能不全 | 由 `S-window-*` 包与 `F-agg-count` 包在设计阶段补齐 |
| R1 | 行号与文件 SHA256 强绑定 | 若改用源码压缩包或镜像，行号可能偏移 | 复核时先校验 SHA256；B12 校验器应实现该检查 |
| R2 | 语法层推断被误当结论的风险 | 例如“1 参调用是语法层拒绝”“COUNT(DISTINCT) OVER 报错” | 所有此类表述必须带 `source_only` 并进入 `open_questions`，直到实测 |

**待规划方确认**：
1. 是否接受 `fn.` / `feat.` 作为清单条目 ID 前缀（并回写 terms.md）。
2. 是否接受把 `SUBSTRING` 的“普通函数”样例改述为“普通标量函数（语法路径）”，或要求另补一个原生登记函数样例。
3. 是否要求清单条目同时登记“手册记载与源码不一致”的差异字段（本卡目前放在 `open_questions` 与 §5.5 说明中）。

---

## 10. 复核命令与预期结果

```sh
# 0) 版本身份
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/MYSQL_VERSION
# 预期：8 / 0 / 22，EXTRA 为空

# 1) SUBSTRING 不在原生登记表（预期：无输出，exit 1）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/item_create.cc \
  | grep -nE '^\s*\{"(SUBSTRING|SUBSTR|MID)",'

# 2) 易混淆条目确实在原生登记表（预期：1476 REGEXP_SUBSTR 变参 2..5；1594 SUBSTRING_INDEX 定参 3）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/item_create.cc \
  | grep -nE 'REGEXP_SUBSTR|SUBSTRING_INDEX'

# 3) 词法别名映射到同一 token（预期：810 MID / 820 SUBSTR / 821 SUBSTRING → SUBSTRING）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/lex.h \
  | grep -nE 'SYM_FN\("(MID|SUBSTR|SUBSTRING)"'

# 4) SUBSTRING 四条产生式（预期：10300 / 10304 / 10308 / 10312）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/sql_yacc.yy \
  | grep -n "SUBSTRING '('"

# 5) COUNT 三条产生式 + SHOW 干扰项（预期：10614 / 10618 / 10622；13144 / 13152 为 SHOW 分支）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/sql_yacc.yy \
  | grep -n "COUNT_SYM '('"

# 6) 窗口 DISTINCT 限制（预期：396 行 ER_NOT_SUPPORTED_YET "<window function>(DISTINCT ..)"）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/item_sum.cc \
  | grep -n 'window function>(DISTINCT'

# 7) 不可见列：8.0.22 无、8.0.23 有（预期：前者无输出 exit 1；后者 7465 / 8930 / 4011 / 511）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/sql_yacc.yy | grep -n 'PT_column_visibility_attr\|PT_alter_table_column_visibility'
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.23/sql/sql_yacc.yy | grep -n 'PT_column_visibility_attr\|PT_alter_table_column_visibility'

# 8) 关键字 INVISIBLE 在 8.0.22 已存在（预期：1215 / 7505 / 14708）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/sql_yacc.yy | grep -n INVISIBLE

# 9) INTERSECT 在 8.0.22 不存在（预期：0）
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/sql/sql_yacc.yy | grep -c INTERSECT

# 10) 计划包 ID 存在性（预期：全部存在）
python3 - <<'PY'
import json
pk={r['package'] for r in map(json.loads, open('plan/tasks.jsonl')) if r.get('package')}
for p in ['F-str-substring','F-agg-count','O-column-invisible-version','O-index-invisible','S-fn-bind','S-union-duplicates','S-query-parentheses','F-str-split','F-re-substr']:
    print(p, p in pk)
PY
```

---

## 11. 回退方式

- 本卡在项目内只新增 `inventory/function-contract.md`（及交接文件 `handoff/B04.json`）。回退＝删除这两个文件。
- 未修改 `plan/`、`contracts/`、`catalog/`、`evidence/`、`lab/`、`docs/` 及任何既有文件；未执行任何数据库操作。
- 调研期间下载的源码与手册快照位于项目目录之外（`/tmp/b04_verify/`、`/tmp/b04_manual/`），可随时删除；删除后 §10 的命令可重建全部出处。
