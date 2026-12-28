# MySQL 8.0.22 字符集设置与两个 SHOW：SET CHARACTER SET、SHOW CHARACTER SET、SHOW COLLATION（E15）

**任务标记**　`SQL8022-CORE-E15-cc18442e351a`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E15 预检](../../reviews/breadth-8022/core-loop/E15/precheck.md) · [本批交接](../handoff/e15.md)

本批按 dispatch 只做 **3 主题 15 分支**：`SET CHARACTER SET`（5）、`SHOW CHARACTER SET`（5）、`SHOW COLLATION`（5）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账户授权操作；敏感背景仅脱敏历史。**

## 交付（仅 `breadth-work/e15/`）

- `README.md`（含 41 字符集/272 排序规则全量入口、列映射与对账）
- 3 主题：`topics/15.7-SET-CHARACTER-SET.md`、`topics/15.7-SHOW-CHARACTER-SET.md`、`topics/15.7-SHOW-COLLATION.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**15 行**）
- 交接：`breadth-work/handoff/e15.md`

## 计数与来源

- 15 分支：**14 observed、1 candidate**（SET B5）；**全部无绑定**，`criteria_steps=[]`；6 run/105 关联/95 去重步；历史逐条保留 run/conn/seq/errno/关键行或行数/诊断；大结果不粘贴全表；B5 与 R4/binlog-priv 敏感背景仅脱敏历史；原级/citation 保留。
- 运行：G1/set_show、G2/g2-batch2、R4/charset-collation、R4/charset-collation-supp、R4/charset-collation-is、R4/binlog-priv。

## 全量入口（41 字符集 / 272 排序规则）

**入口**：[R4/charset-collation.json](../../sprint8022/work/evidence/R4/charset-collation.json) 的 `steps` 数组；**按 `seq=4`（`SHOW CHARACTER SET`）与 `seq=20`（`SHOW COLLATION`）取 `columns` 与 `rows` 全量**——`seq` 是字段值，**不是数组下标**（不能 `steps[4]`/`steps[20]` 直取）。快照 `sql` 分别是 `SHOW CHARACTER SET` 与 `SHOW COLLATION`，`errno=0`；本实例 8.0.22 快照为 **41 字符集 / 272 排序规则**，不是所有实例固定判据。

### 列映射（SHOW ↔ INFORMATION_SCHEMA）

| SHOW CHARACTER SET（4 列） | I_S.CHARACTER_SETS | SHOW COLLATION（7 列） | I_S.COLLATIONS |
|---|---|---|---|
| `Charset` | `CHARACTER_SET_NAME` | `Collation` | `COLLATION_NAME` |
| `Description` | `DESCRIPTION` | `Charset` | `CHARACTER_SET_NAME` |
| `Default collation`（含空格，WHERE 需反引号） | `DEFAULT_COLLATE_NAME` | `Id` | `ID` |
| `Maxlen` | `MAXLEN` | `Default`（保留字，WHERE 需反引号） | `IS_DEFAULT` |
| — | — | `Compiled` | `IS_COMPILED` |
| — | — | `Sortlen` | `SORTLEN` |
| — | — | `Pad_attribute` | `PAD_ATTRIBUTE` |

### 对账规则与结果（按字符集名、排序规则名、ID 无序比对）

- **字符集（seq=4，41 行）**：按首列 `Charset` 建集合（41 个名称，唯一）；与 I_S.CHARACTER_SETS（计数 41，R4 #16、supp #29、G2 #50）比对时按 `CHARACTER_SET_NAME` 无序匹配，不以行序或计数代替逐行。
- **排序规则（seq=20，272 行）**：按 `Collation` 列建集合（272 个名称，唯一）与 `Id` 列建集合（272 个 ID，唯一）；`Charser` 列给出归属字符集；与 I_S.COLLATIONS（计数 272，R4 #28；G2 #50 为字符集表 41）按 `COLLATION_NAME`/`ID` 无序匹配。
- **默认项双向对账**：`Charset` 表每行 `Default collation`（41 个默认值）与排序规则表中每个字符集 `Default='Yes'` 的行（41 行）双向对应：41 字符集默认值 ↔ 41 个 `Default='Yes'` 排序规则，按 `(字符集名, 默认排序规则名)` 无序比对；`Default=''` 的 231 行为非默认（41+231=272）。
- **PAD 与子集**：`Pad_attribute` 计数 `PAD SPACE`=222、`NO PAD`=50（I_S 同：R4 #30、supp #26；快照 R4 #20）；`utf8mb4` 子集 75 条（SHOW #21/#33 与 I_S #8 均 75），其中 `NO PAD` 49（is #6/#7）、`PAD SPACE` 26；`utf8` 28 条（is #10/#11）；`binary` 字符集默认 `binary` 排序规则（Id 63，NO PAD，CHARSET='binary'）；`utf8mb4_0900_ai_ci` Id=255、Default='Yes'、Compiled='Yes'、Sortlen=0、NO PAD。
- **差集判定**：按名称/ID 集合做对称差；名称或 ID 唯一性违反、默认项不双向、归属字符集缺失、PAD 计数不符即记为差集/缺口；本次快照无差集；I_S 与 SHOW 的计数读回（#16/#28–30、#50）**不证明逐行等价**，逐行等价需按全量集合比对。
- **限制与版本**：`utf8mb3` 为后续版本显示/名称差异（本 8.0.22 快照 `utf8` 显示为 `utf8`；`utf8mb3` LIKE/WHERE 0 行）；不把特定快照当所有实例固定判据；不把后续版本行为倒灌。

## 主题间互链与关键核对

- 主题页：[SET CHARACTER SET](topics/15.7-SET-CHARACTER-SET.md)、[SHOW CHARACTER SET](topics/15.7-SHOW-CHARACTER-SET.md)、[SHOW COLLATION](topics/15.7-SHOW-COLLATION.md)；两 SHOW 页互链并回本表；`SET CHARACTER SET` 与 `SET NAMES` 联查 M2R1（见主题页）。
- **SET**：当前库 latin1 下 `SET CHARACTER SET utf8mb4` 得 client/results=utf8mb4、connection=latin1、collation_connection=latin1_swedish_ci；带引号 `'latin1'` 四变量均 latin1；`SET CHARSET` 别名同形；#28–29 前后相同不证明变化；#30 1115 不证明无副作用；#32 无后继绑定；与 SET NAMES 差异（同 run #7–14 仅上下文）；仅会话级、不改全局；B5 候选仅前提/缺口。
- **SHOW CHARACTER SET**：41 行 4 列；别名/大小写/尾空格/空集/计数；WHERE 反引号 `Default collation`、未知列 1054、未加反引号 1064、LIKE 123 1064；ORDER BY/LIMIT/FROM/LIKE+WHERE 1064；I_S 对照（错列 `CHARSET_NAME` 1054，应 `CHARACTER_SET_NAME`）；B5 调用结果 41 行仅脱敏边界、不推权限结论。
- **SHOW COLLATION**：272 行 7 列；LIKE 转义/大小写/尾空格；Default 空串 231、Compiled No 0、Sortlen 0 47、binary 1、PAD 222/50；WHERE 反引号 Default、未加反引号 1064、未知列 1054、尾空格 WHERE 1 vs LIKE 0（元数据比较不用目标排序规则 PAD 解释）；ORDER BY/LIMIT/SHOW FULL 1064；I_S 对照与错列 `CHARSET_NAME` 1054；B5 调用结果 272 行仅脱敏边界。
- **新增对照**：SET B1–B4 与两 SHOW B1–B4 正文和 next 同步给独立未执行 SQL；SET 仅独占无事务新会话、记录初态四变量/库默认、分组、错误后读残留、不改全局；SHOW 只读、无对象清理（说明理由）；大结果给列/行数/样例/定位；每目标先记返回/行→同连接 `SHOW WARNINGS`→独立读回；异常停组；权限仅前提。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/E15/inventory_check.py
python3 -B reviews/breadth-8022/core-loop/check.py E15
```

- `inventory_check.py`：**exit 0**；`PASS R4 charset-collation #4/#20: 41 charsets, 272 unique names/IDs, 41 matching defaults, 222 PAD SPACE and 50 NO PAD. Snapshot only.`
- `check.py E15`：**exit 0**，实际输出：
  ```json
  {"batch": "E15", "topics": 3, "branches": 15, "links": 43, "status": "structure_only", "files": 7, "evidence": {"observed": 14, "candidate": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；14 observed/1 candidate 原级；全无绑定；新增对照未执行；敏感背景仅脱敏历史；B5 不写操作、不推权限结论。
- 不拿计数当逐行等价；不把特定快照当所有实例固定判据；不把元数据比较归因目标排序规则 PAD；不把 1115 当无副作用；不把 #28–29 前后相同当变化；不写全局/权限/账号；不复制账号/主机/定义者/授权/实例信息；不复制手册；未提交推送；只新增 `breadth-work/e15/` 与 `handoff/e15.md`。
