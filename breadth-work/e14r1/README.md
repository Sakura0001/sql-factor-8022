# MySQL 8.0.22 XA COMMIT、XA ROLLBACK（E14R1 完整返修）

**任务标记**　`SQL8022-CORE-E14R1-29b66ee8e0c4`（E14 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E14 预检](../../reviews/breadth-8022/core-loop/E14/precheck.md) · [E14 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E14/assessment.md) · [本批交接](../handoff/e14r1.md)

本目录是 **E14 完整返修（E14R1）**：2 主题、10 原分支；历史逐条保留并仅作历史；7 个普通分支正文与 `next_check` 同步给独立未执行 SQL；保留 **4 pending/4 observed/1 restricted/1 candidate**、全部无绑定；敏感/受限背景仅脱敏历史与缺口。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不扩写会话终止、跨连接决议或批量处置。** 原件 `breadth-work/e14/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e14r1/`）

- `README.md`
- 2 主题：`topics/15.3-XA-COMMIT.md`、`topics/15.3-XA-ROLLBACK.md`
- `index.jsonl`（2 行）、`branches.jsonl`（10 行）
- 交接：`breadth-work/handoff/e14r1.md`

## 计数与保留

- 10 分支：4 pending（COMMIT B1/B2；ROLLBACK B1/B3）、4 observed（COMMIT B3；ROLLBACK B2/B4/B5）、1 restricted（COMMIT B4）、1 candidate（COMMIT B5）；全无绑定、`criteria_steps=[]`；9 run/174 关联/123 去重步；历史逐条保留 run/conn/seq/errno/行值/诊断；原级/citation 保留。
- 历史原始 `rows=[]` 为 6 个不同步骤、10 条分支关联；历史 9 步 11 次 `expect_rows` 仅原运行记录，不变成分支绑定；分支均无绑定。
- COMMIT B4、COMMIT B5、ROLLBACK B5 仅脱敏历史与缺口（不设计新操作）；其他分支引用的跨连接/会话变化/敏感背景仅脱敏历史。

## 五项修正结果

1. **COMMIT B3 成功路径与状态**：无活动对齐 xa-basic #44/46/47：END 1399、COMMIT 1397、ROLLBACK 1397；ACTIVE 直接 COMMIT 1399；成功路径改为确认仍 ACTIVE 后 **END→PREPARE→COMMIT**，再由 c2 核键 1（或 END 后 ONE PHASE）；已决重复 ROLLBACK 负例单列、预期 1397 且 c2 仍读到键 1，与正常清理分开；删除“END 后普通 COMMIT 成功”的错误预期；删除无 SQL 的 PREPARE 1399 声称（#45 仅上下文）；不泛化 1397/1399。
2. **COMMIT B1/B2 读回与空集**：B1 保存点后按 `WHERE a IN (5,6) ORDER BY a` 读回，排除已有 1、2；c2 按 a=1、2、5、6 分别读回；#83 仅计数不证明保留值；B2 第三组补回滚前 RECOVER 有行与**同组回滚后 RECOVER 空集**及即时诊断；#26 历史仍归 ROLLBACK B1；区分 xa-basic #25（x2 ONE PHASE 后空集）与 xa-states #25（z4 回滚）；保存点见 COMMIT B1、非事务表见 ROLLBACK B3。
3. **ROLLBACK B4 顺序与预期**：单行二进制组改为**先 CONVERT XID 记录四列**，仅在客户端可无损保存原始字节时再读普通 RECOVER；异常/连接变化即停；五组预期写齐：默认 e14_g,e14_b 为 `[1,5,5,'e14_ge14_b']`；X'0078FF' CONVERT 为 `[1,3,0,'0x0078FF']`（原始 3 字节）；g4+64 字节 bqual 为 `[1,2,64,'g4'+64 字节]`（data 66）；format 最大 `[4294967295,2,1,'f1b']`；X'7831' `[1,2,0,'x1']`/0x7831；c2 覆盖键 1–5；#17 的 -1 在摘要、历史逐条和 scope 对应项注明“客户端解码失败、记录显示重连、无结果”，区别于 `[]`；重连只作历史，不写成复现步骤。
4. **ROLLBACK B2 现场与 B1/B3**：B2 明确 xa-hex-xid #12/#13/#16 的背景：同文件 #7/#9/#15 显示另一 XID 先前已准备、#15 有两行，仅作上下文，不加绑定或新引用；新设计只保留本组一个已准备分支，不沿用 #13 当该现场已证错误码；未验对照（单连接、独占、另一个值确定未使用）明确预测待验、差异、停组规则；用唯一键写入，CONVERT 检查拒绝前后本组分支未变，回滚后不存在并由 c2 独立读回。B1 将回滚后空集移到 PREPARED 组当场对照，IDLE/ACTIVE 分述；B3 1196 仅诊断，保留按值读回并先核实际引擎（MEMORY/InnoDB）以排除替换。
5. **七例预检与连接角色**：COMMIT B1/B2/B3、ROLLBACK B1/B2/B3/B4 均在 CREATE 前给具体 `information_schema.TABLES` 查表预期（0）与已有对象即停；c2 独立确认 autocommit=1、READ COMMITTED、无 XA/无已准备分支/无旧快照；c1/c2 逐次注释标记，c1 执行 XA 与清理、c2 只读；读回/清理写明确预期；负例单列；按状态停止与收尾；权限仅前提；8.0.29 排除；正文与 next_check 同步。

## 跨主题对照

| 对照点 | E14R1 COMMIT/ROLLBACK | 已核边界（链接） | 观测项/缺口 |
|---|---|---|---|
| COMMIT/ROLLBACK 状态 | 无活动、ACTIVE、IDLE、PREPARED、已决；ONE PHASE 位置；PREPARE 成功路径 | [E13R1 XA PREPARE/RECOVER](../../docs/sql-8022/core/e13r1/README.md)、[E12R1 XA START/END](../../docs/sql-8022/core/e12r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md) | 不泛化 1397/1399；不把 #86–88 ROLLBACK 当 COMMIT；不把 #26 归 B2；不把已决重复当正常清理 |
| XID/字节/读回 | X'7831'/0x7831、X'0078FF'/0x0078FF、64 字节 bqual（data 66）、format 最大、省略 formatID=1；-1 客户端解码失败 | E13R1、E12R1、M2R1、[E10](../../docs/sql-8022/core/e10/README.md) | 不把 -1 当服务端错误/空集；不写重连复现；不跨连接；不批量 RECOVER |
| 非事务表/保存点 | MEMORY 回滚行仍在（1196 仅诊断）；InnoDB 保存点/ONE PHASE；#83 仅计数 | E13R1、M1R1、M2R1 | 按值读回；核实际引擎；不迁移 R2 绑定；不把 1196 当最终结果 |

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E14/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E14/audit_refs.py e14r1
python3 -B reviews/breadth-8022/core-loop/E14/design_review.py e14r1
python3 -B reviews/breadth-8022/core-loop/check.py E14R1
```

- `shasum`：E14 原件 **6/6 OK**，exit 0。
- `audit_refs.py e14r1`：**exit 0，无 inspect 项**；`PASS E14: 10 branches, 174 refs, 123 steps, 9 runs. No bound criteria. Historical expect_rows present in 9 steps/11 refs. Empty sets 6 steps/10 refs.`；`Screening only, manually verify every flag and design {}`。
- `design_review.py e14r1`：**exit 0**；`0 manual checks; no automatic semantic acceptance`。
- `check.py E14R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E14R1", "topics": 2, "branches": 10, "links": 33, "status": "structure_only", "files": 6, "evidence": {"pending": 4, "observed": 4, "restricted": 1, "candidate": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；4 pending/4 observed/1 restricted/1 candidate 原级；全部无绑定；新增对照未执行；受限/候选/ROLLBACK B5 仅脱敏历史与缺口。
- 不把跨连接/同标签当一般规则；不泛化 1397/1399；不把 -1 当服务端错误/空集；不把 #83 计数 1 当具体值；不把 #86–88 ROLLBACK 当 COMMIT；不把 #26 归 B2；不迁移 R2 绑定；COMMIT B4/ROLLBACK B5 仅脱敏历史与缺口；不写复现/跨连接决议/批量处置；不涉及断连/进程/实例级；不复制敏感输出；不复制手册；未提交推送；只新增 `breadth-work/e14r1/` 与 `handoff/e14r1.md`。
