# MySQL 8.0.22 XA PREPARE、XA RECOVER（E13R1 完整返修）

**任务标记**　`SQL8022-CORE-E13R1-0746e715c409`（E13 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E13 预检](../../reviews/breadth-8022/core-loop/E13/precheck.md) · [E13 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E13/assessment.md) · [本批交接](../handoff/e13r1.md)

本目录是 **E13 完整返修（E13R1）**：2 主题、11 原分支；历史逐条保留并仅作历史；9 个普通分支正文与 `next_check` 同步给独立未执行 SQL 文本；保留 **7 observed/1 pending/1 restricted/1 behavior/1 candidate** 与 **PREPARE B6 的 7 项唯一绑定**；敏感背景仅脱敏。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不扩写会话终止、跨连接决议或批量处置。** 原件 `breadth-work/e13/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e13r1/`）

- `README.md`
- 2 主题：`topics/15.3-XA-PREPARE.md`、`topics/15.3-XA-RECOVER.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**11 行**）
- 交接：`breadth-work/handoff/e13r1.md`

## 计数、空集口径与唯一判据

- 11 分支：7 observed（PREPARE B2/B4/B5；RECOVER B1–B4）、1 pending（PREPARE B1）、1 restricted（PREPARE B3）、1 behavior（PREPARE B6）、1 candidate（RECOVER B5）；11 run/175 关联/135 去重步；历史逐条保留 run/conn/seq/errno/行值/诊断。
- **空集口径**：原始 `rows=[]` 共 **7 个不同步骤、9 条分支关联**（不是 4 条）；按 `rows=[]` 确认，不含 errno=-1 的客户端解码失败（无可用行，不是 []）。
- **PREPARE B6 的 7 项唯一绑定**（`R2/readback/xa.json`）：
  - #6、#8、#11、#13：**仅绑定 errno=0**；
  - #9、#17、#18：**仅绑定行集 [[1]]**（#9 = MEMORY 表 m 全表计数；#17 = t 的 `a IN (5,6)` 计数；#18 = t 全表计数）；
  - #17/#18 不能证明留下哪个值；新设计按值读回只剩 5 仅为新设计，不升级历史判据；F1 #72–75 无读回、#83 仅观察；两段 ROLLBACK/ONE PHASE **无 XA PREPARE**，不作两阶段准备判据；#8 的 1196 仅历史诊断。
- 机器 scope 对 B6 不再写“无 claim_review”；逐条写“仅绑定 errno=0/仅绑定行集 [[1]]”，实际返回码/实际行与绑定项分列；原 `criteria_steps` 与分级保留。

## 五项修正结果

1. **判据标签**：修复 PREPARE 页 B6 的判据标签误标与 scope 误写判据来源；4 条 errno-only、3 条 row-only 逐条按 `criterion.expect_errno/expect_rows` 标注；实际行/返回码/绑定项分列；空集口径 7 步骤/9 关联；敏感背景仅脱敏范围。
2. **PREPARE B4 与状态**：B4 改为两组彼此独立的单行对照（X'0078FF'、X'00'），不做双分支；两行仅历史 #15 范围，普通双分支见 RECOVER B1；使用保留原字节客户端为前提、先看 CONVERT XID，不预设所有客户端均失败；客户端异常/连接变化即停，不把同标签当原连接。PREPARE B4 与 RECOVER B2 的 hex-xid #8/#14/#17 在页/scope 紧邻引用处写“客户端解码失败，记录显示重连”，保留 -1、无可用行，区别于 `[]`。PREPARE B5 删除问号猜测：#12 准备 X'00'、#13 尝试回滚不同 XID X'0078FF' 返回 1399，不作同分支回滚失败结论。
3. **状态、四列与来源**：语法明确 PREPARE 必填 xid、RECOVER 不带 xid、CONVERT XID 为可选子句；RECOVER B1 补 ACTIVE 与 IDLE 两处观察（历史空集只在 END 后/ONE PHASE 后，不证明 ACTIVE 不显示）；两行无序集合具体预期：e13_r1 为 6 字节 `[0,6,0,'e13_r1']`，e13_gx、e13_bx 各 6 字节 `[7,6,6,'e13_gxe13_bx']`；B2 的 g1b1 CONVERT 明确 **0x67316231**（无省略）；B3 明确 64 为 bqual 长度、data 共 66 字节；B2/B3 引用的 formatid/xid-forms 仅本分支内的 #6–9/#17/#18/#22/#23，不引分支外步骤；B4 历史仅 xa-states #20–24，#25–26 属 B1，不写成 B4 已有回滚后空集。
4. **按实际对象与连接判读**：9 个普通分支正文与 next 同步；逐组写清执行者/读回者；PREPARE B1 用新 c2 做提交/回滚后按键观察；B2 补 a=1、a=2 两个结果键；B5 用新 c2 验证确切行（SELECT a 只含 1，不只总数）；RECOVER B1 用新 c3 观察者（B1 的 c2 持有已准备分支，不作观察者），写入在决议后按键读回；RECOVER B2–B4 用新 c2（无 XA/无已准备分支、autocommit=1、READ COMMITTED、无旧快照）；B6 按值读回仅新设计。保留先记实际返回/完整行→同连接立即 SHOW WARNINGS→独立读回；历史无诊断不补造。
5. **独立收尾与边界**：确认归属/实际状态再收尾：ACTIVE 先 END，IDLE/PREPARED 由原连接按设计处理，已决不重复决议，状态未知停止记录；B2 的 e13_none 与 B5 已提交后再次回滚单列为仅针对本组独占保留值的负例，不是正常清理；无关分支/无法确认归属的 XID 不操作；PREPARE B3 仅脱敏历史与缺口，其他分支敏感背景同处理；RECOVER B5 仅列 XA_RECOVER_ADMIN 前提与未验证缺口，CONVERT XID 不是替代权限的方法；保持 8.0.22 边界，不套 8.0.29。

## 跨主题对照

| 对照点 | E13R1 PREPARE/RECOVER | 已核边界（链接） | 观测项/缺口 |
|---|---|---|---|
| PREPARE 状态 | ACTIVE/PREPARED 时 PREPARE 1399；无活动 END/PREPARE 与 COMMIT/ROLLBACK 1399/1397 分开；不泛化未知 XID | [E12R1 XA START/END](../../docs/sql-8022/core/e12r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md) | 不把已准备背景 1399 当 XID 无效；不混用状态；不套 8.0.29 |
| RECOVER 输出 | 空集 vs 无可用行；单行/多行无序；CONVERT 与原始分开；四列顺序；解码失败 -1 | [E12R1](../../docs/sql-8022/core/e12r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)、[E11R1](../../docs/sql-8022/core/e11r1/README.md) | 不把 -1 当空集/服务端错误/分支消失；不把同一 c1 标签当物理连接延续；不批量 RECOVER |
| B6 与边界 | 7 项绑定（4 errno-only、3 row-only）；#17/#18 不证明值；按值读回仅新设计；两段无 PREPARE | [M1R1](../../docs/sql-8022/core/m1r1/README.md)、[E12R1](../../docs/sql-8022/core/e12r1/README.md)、[E10 ALTER INSTANCE](../../docs/sql-8022/core/e10/README.md) | 不升级 #72–75/#83；不把无 PREPARE 两段当两阶段准备；不操作不明 XID |

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E13/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E13/audit_refs.py e13r1
python3 -B reviews/breadth-8022/core-loop/E13/check_labels.py e13r1
python3 -B reviews/breadth-8022/core-loop/check.py E13R1
```

- `shasum`：E13 原件 **6/6 OK**，exit 0。
- `audit_refs.py e13r1`：**exit 0，无 inspect 项**；`PASS E13 mapping: 11 branches, 175 refs, 135 steps, 11 runs, 4 errno-only, 3 row-only, 6 decoder failure refs; empty and diagnostic refs 9 20`；`Screening only, manually verify every flag and design {}`。
- `check_labels.py e13r1`：**exit 0**；`Bound {'errno=0': 4, '[[1]]': 3} empty rows: 7 steps, 9 references. Flags {}`。
- `check.py E13R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E13R1", "topics": 2, "branches": 11, "links": 37, "status": "structure_only", "files": 6, "evidence": {"pending": 1, "observed": 7, "restricted": 1, "behavior": 1, "with_rows": 1, "candidate": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；7 observed/1 pending/1 restricted/1 behavior/1 candidate 原级；仅 B6 7 项绑定；历史空集 7 步骤/9 关联；新增对照为未执行文本。
- 不把 -1 当服务端错误/空集/分支消失；不把同一 c1 标签当物理连接延续；不把已准备背景 1399 当 XID 无效；不混用 ACTIVE/PREPARED/无活动；不泛化 1397；不把 #17/#18 当值证明；不把无 PREPARE 两段当两阶段准备；B3 不写复现/操作方案；不批量 RECOVER；不涉及断连/进程/实例级；不复制敏感输出；不复制手册；未提交推送；只新增 `breadth-work/e13r1/` 与 `handoff/e13r1.md`。
