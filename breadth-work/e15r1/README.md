# MySQL 8.0.22 字符集设置与两个 SHOW：SET CHARACTER SET、SHOW CHARACTER SET、SHOW COLLATION（E15R1 完整返修）

**任务标记**　`SQL8022-CORE-E15R1-a3018d446c5c`（E15 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E15 预检](../../reviews/breadth-8022/core-loop/E15/precheck.md) · [E15 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E15/assessment.md) · [本批交接](../handoff/e15r1.md)

本目录是 **E15 完整返修（E15R1）**：3 主题、15 原分支；历史逐条保留并仅作历史；12 个普通分支正文与 `next_check` 同步给独立未执行 SQL；保留 **14 observed/1 candidate**、全部无绑定；敏感背景仅脱敏历史。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账户授权操作。** 原件 `breadth-work/e15/` 未改（`delivery.sha256` 7/7 OK）。

## 交付（仅 `breadth-work/e15r1/`）

- `README.md`
- 3 主题：`topics/15.7-SET-CHARACTER-SET.md`、`topics/15.7-SHOW-CHARACTER-SET.md`、`topics/15.7-SHOW-COLLATION.md`
- `index.jsonl`（3 行）、`branches.jsonl`（15 行）
- 交接：`breadth-work/handoff/e15r1.md`

## 计数与来源

- 15 分支：14 observed、1 candidate（SET B5）；全部无绑定、`criteria_steps=[]`；6 run/105 关联/95 去重步；历史逐条保留 run/conn/seq/errno/关键行或行数/诊断；按引用计 89 次 0（含 11 次空集）、11 次 1064、4 次 1054、1 次 1115；大结果不粘贴全表；B5 与 R4/binlog-priv 仅脱敏历史；原级/citation 保留。

## 全量入口（41 字符集 / 272 排序规则）

**入口**：[R4/charset-collation.json](../../sprint8022/work/evidence/R4/charset-collation.json) 的 `steps`；按 **`seq=4`（SHOW CHARACTER SET）与 `seq=20`（SHOW COLLATION）** 取 `columns`/`rows` 全量；`seq` 是字段值，**不是数组下标**。快照 41 字符集/272 排序规则，非所有实例固定判据。

### 列映射（SHOW ↔ INFORMATION_SCHEMA）

| SHOW CHARACTER SET（4 列） | I_S.CHARACTER_SETS | SHOW COLLATION（7 列） | I_S.COLLATIONS |
|---|---|---|---|
| `Charset` | `CHARACTER_SET_NAME` | `Collation` | `COLLATION_NAME` |
| `Description` | `DESCRIPTION` | `Charset` | `CHARACTER_SET_NAME` |
| `Default collation`（WHERE 需反引号） | `DEFAULT_COLLATE_NAME` | `Id` | `ID` |
| `Maxlen` | `MAXLEN` | `Default`（WHERE 需反引号） | `IS_DEFAULT` |
| — | — | `Compiled` | `IS_COMPILED` |
| — | — | `Sortlen` | `SORTLEN` |
| — | — | `Pad_attribute` | `PAD_ATTRIBUTE` |

### 引用与对账（每条短序号带运行名/精确位置）

- **字符集（R4/charset-collation.json seq=4，41 行）**：41 个 `Charset` 名称唯一；总数由 **R4/charset-collation #16=41** 与 **G2/g2-batch2 #50=41** 两个总数读回支持；**supp #29 仅按 `CHARACTER_SET_NAME='utf8mb3'` 统计，返回 [[0]] 一行计数 0**，不是总数 41，也不等于零行；`utf8mb3` 过滤为 0 行。
- **排序规则（R4/charset-collation.json seq=20，272 行）**：272 个 `Collation` 名称唯一、272 个 `Id` 唯一；总数 **R4/charset-collation #28=272**；`utf8mb4` 前缀：**R4/charset-collation #21=75 行**、**R4/charset-collation-is #9=75 行**、**R4/charset-collation-is #8 计数 75**；`utf8`：**R4/charset-collation-is #10=28**、#11=28 行；**R4/charset-collation #33 是转义下划线后缀 `_bin` 的 41 行**（不是 utf8mb4 前缀）。
- **默认项双向对账**：`Charset` 表每行 `Default collation`（41 个）与排序规则表 `Default='Yes'` 的 41 行按 `(字符集名, 默认排序规则名)` 无序双向比对；`Default=''` 231 行（41+231=272）；**R4/charset-collation #23=41 行**、**R4/charset-collation-is #13=41 行**、**#12=41 计数**、**supp #20=231 行**。
- **PAD/子集**：`PAD SPACE` 222、`NO PAD` 50（R4 #20 快照；R4 #30=50；supp #26 两行 222/50）；`utf8mb4` 75 中 NO PAD 49（**is #6=49 计数**、**is #7=49 行**）、PAD SPACE 26；`binary` 默认 `binary` 排序规则（Id 63，NO PAD，**supp #23=1 行**）；`utf8mb4_0900_ai_ci` Id=255、Default='Yes'、Compiled='Yes'、Sortlen=0、NO PAD（R4 #25 一行）。
- **差集/比对**：按字符集名、排序规则名、ID 无序建集合；名称/ID 唯一性违反、默认项不双向、归属字符集缺失、PAD 计数不符记差集；快照 #4/#20 内部已核（名称/ID 唯一、默认映射 41、PAD 222/50），**I_S 全字段逐行比对待验**；计数（#16/#28–30/#50）不证明逐行等价；`#4` 快照内部已核 ≠ I_S 全字段等价。
- **版本/转义/尾空格**：`utf8mb3` 为后续版本显示/名称差异（8.0.22 快照显示 `utf8`，utf8mb3 过滤 0 行）；B1 记录 `@@sql_mode` 与 `NO_BACKSLASH_ESCAPES` 是否存在，区分 `'%\\_bin'` 转义字面下划线与 `'%_bin'` 通配符（不同模式结果不同，不统一断言）；元数据列尾空格/大小写比较属元数据自身比较，**不能用目标排序规则的 PAD 解释**；is #14 是 `WHERE Collation LIKE 'utf8mb4_0900_ai_ci '`（0 行），与 #15 等号（1 行）、#16 大写等号（1 行）分开；顶层 `LIKE 'utf8mb4_0900_ai_ci '` 另列未验，不作 #14 证据。

## 主题与五项修正

- 主题页：[SET CHARACTER SET](topics/15.7-SET-CHARACTER-SET.md)、[SHOW CHARACTER SET](topics/15.7-SHOW-CHARACTER-SET.md)、[SHOW COLLATION](topics/15.7-SHOW-COLLATION.md)；两 SHOW 页互链并回本表。
- **B4 完整投影与诊断**：两 SHOW B4 均补无筛选 `SHOW` 与 I_S 无筛选完整投影（4/7 列按 SHOW 列顺序显式列出）；比较前核列名映射、缺失、重复、空值/空串/默认空串；按字符集名、排序规则名与 ID 双键匹配（防名称/ID 对调而集合各自相同）；列左右差集与同键属性差；`CHARSET_NAME` 只作标注清楚的 1054 负例且后接同连接立即 `SHOW WARNINGS`；utf8mb3 的 `COUNT [[0]]` 是一行计数 0，不是零行。
- **SET 会话**：B1/B4 明确并实查 `latin1`/`latin1_swedish_ci` 库默认；B4 的 c2 `SET NAMES utf8mb4` 步骤与读回均写出，`collation_connection` 按当前配置（8.0.22 默认 utf8mb4_0900_ai_ci）记录、不硬断言；B2 用基准连接 c0 记录 `SET CHARACTER SET DEFAULT` 元组，试验连接 c1 先设受支持且与基准不同的值（`latin1`）并读回断言差异，再 DEFAULT 回查；不满足差异标不适用、不判通过；B3 先录初态，错误与变量残留分开判；统一用**专用、无事务、不复用**会话（c0/c1/c2），完成读回后释放，**不宣称恢复任意初态**；不写固定 latin1 恢复；驱动/服务端字符集不同步时仅限 ASCII 文本、不得复用。
- **B5/敏感**：SET B5 按原卡列候选例子（ucs2/utf16/utf32 不能作为客户端字符集；会话级通常无需特殊权限），保持未验、不推错误码/权限；两 SHOW B5 的 G2 #22–28 与 R4/binlog-priv 仅脱敏历史，只记调用结果行数（41/272）与边界，不写操作、不推权限结论；不展示账号/主机/定义者/授权/实例信息。
- **新增对照**：SET B1–B4、两 SHOW B1–B4 正文与 next 同步给未执行 SQL；只读 SHOW 无对象清理（说明理由）；每目标先记返回/完整行→同连接立即 `SHOW WARNINGS`→独立读回；异常停组；权限仅前提。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E15/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E15/inventory_check.py
python3 -B reviews/breadth-8022/core-loop/E15/audit_refs.py e15r1
python3 -B reviews/breadth-8022/core-loop/E15/design_review.py e15r1
python3 -B reviews/breadth-8022/core-loop/check.py E15R1
```

- `shasum`：E15 原件 **7/7 OK**，exit 0。
- `inventory_check.py`：**exit 0**；`PASS R4 charset-collation #4/#20: 41 charsets, 272 unique names/IDs, 41 matching defaults, 222 PAD SPACE and 50 NO PAD. Snapshot only.`
- `audit_refs.py e15r1`：**exit 0，无 inspect 项**；`PASS E15 15 branches, 6 runs, 95 steps, 105 refs, 0 criteria. By reference: {0: 89, 1115: 1, 1054: 4, 1064: 11} empty sets 11`；`Screening only, review SQL and metadata independently 0 flags`。
- `design_review.py e15r1`：**exit 0**；`Confirmed historical differences: supp #29=0, base #16=41, #33=41, #21=75, is #6=49, supp #27/28=1054, G1 #27=#29.`；`0 flags, manual review required`。
- `check.py E15R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E15R1", "topics": 3, "branches": 15, "links": 44, "status": "structure_only", "files": 7, "evidence": {"observed": 14, "candidate": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；14 observed/1 candidate 原级；全无绑定；新增对照未执行；敏感背景仅脱敏历史；B5 不写操作/不推权限结论。
- 不拿计数当逐行等价；不把快照当所有实例固定判据；不把元数据比较归因目标排序规则 PAD；不把 1115 当无副作用；不把 #27/#29 相同当变化；不硬断言 SET NAMES 排序规则；不宣称恢复任意初态/不复用会话；不写全局/权限/账号；不复制账号/主机/定义者/授权/实例信息；不复制手册；未提交推送；只新增 `breadth-work/e15r1/` 与 `handoff/e15r1.md`。
