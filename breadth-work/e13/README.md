# MySQL 8.0.22 XA PREPARE、XA RECOVER（E13）

**任务标记**　`SQL8022-CORE-E13-01f1b830f14f`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E13 预检](../../reviews/breadth-8022/core-loop/E13/precheck.md) · [本批交接](../handoff/e13.md)

本批按 dispatch 只做 **2 主题 11 分支**：`XA PREPARE`（6）、`XA RECOVER`（5）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不扩写会话终止、跨连接决议或批量处置。**

## 交付（仅 `breadth-work/e13/`）

- `README.md`
- 2 主题：`topics/15.3-XA-PREPARE.md`、`topics/15.3-XA-RECOVER.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**11 行**）
- 交接：`breadth-work/handoff/e13.md`

## 计数、等级与判据

- 11 分支：**7 observed**（PREPARE B2/B4/B5；RECOVER B1–B4）、**1 pending**（PREPARE B1）、**1 restricted**（PREPARE B3）、**1 behavior**（PREPARE B6）、**1 candidate**（RECOVER B5）；**11 run/175 关联/135 去重步**；历史逐条保留 run/conn/seq/errno/行值/诊断，空集按 `rows=[]` 确认；敏感会话背景仅脱敏；原等级/citation 保留。
- **唯一绑定：PREPARE B6 的 7 项**（`R2/readback/xa.json`）：#6、#8、#11、#13 只绑 **errno=0**；#9、#17、#18 各绑 **[[1]]** 行集：
  - #9 = MEMORY 表 m 回滚后的全表计数 [[1]]；
  - #17 = t 的 `a IN (5,6)` 计数 [[1]]；
  - #18 = t 的全表计数 [[1]]；
  - #17/#18 **不能证明留下的是哪个值**，新设计另给按键读回（只剩 5）；
  - F1 #72–75 无读回、#83 仅观察，不升级；
  - 两段分别 ROLLBACK 与 ONE PHASE，**没有 XA PREPARE**，不作两阶段准备判据。

## 五项返回要求落实

1. **历史与 scope 逐条、脱敏**：PREPARE B1/B2/B4/B5/B6 与 RECOVER B1–B4 全部逐条列 run#seq、conn、errno、SQL/必要行值、诊断与判据/观察标签；B6 仅 7 项绑定，其余观察；空集 `rows=[]` 保留；`xa-kill`、`xa-supp2 #18`、`xa-supp3` 等敏感背景仅脱敏历史（会话标识读写/终止命令/敏感输出不展示）；B3 只列脱敏历史与缺口，不写复现/操作方案；RECOVER B5 无步骤，仅权限前提/缺口。
2. **B6 判据与两段**：见上；另给按值独立读回 `SELECT a FROM e13_t ORDER BY a`（只剩 5）；不用 #17/#18 证明留下哪个值；#8 的 1196 警告保留；不把无 PREPARE 两段当两阶段准备。
3. **PREPARE B1/B2/B5 语义**：B1 三组各自决议/按键计数（x1 COMMIT 后 a=11=1；y1 ROLLBACK 后 a=12=0；g1,b1,7 COMMIT 后 a=13=1）；B2 核 ACTIVE、PREPARED、无活动分支差别：ACTIVE/PREPARED 的 PREPARE 1399；无活动 END/PREPARE 历史 1399、COMMIT/ROLLBACK 历史 1397，**不混用、不泛化未知 XID**；B5 已准备背景下的 #35/#36 的 1399 不证明新 XID 无效；8.0.29 分离行为不代入 8.0.22；B3 区分原连接与另一连接，保留结果不外推。
4. **解码失败、空集、状态与计数边界**：PREPARE B4 与 RECOVER B2 的 `F1/xa-hex-xid #8/#14/#17` 记录 **errno=-1 客户端解码失败**（记录中有重连）；不当服务端错误/空结果/未决分支消失；不能用同一 c1 标签证明物理连接延续；#9/#15 的 CONVERT XID 原值分开（0x0078FF、0x00）。RECOVER B1–B4 区分无行数据、确实 `[]`、单行、多行、转换与不可解码；按 formatID、gtrid_length、bqual_length、data 四列和实际字节拆分；多行按无序集合；新 XID 不照抄历史长度；xa-basic #25 在 x2 ONE PHASE 之后、不是 x1 提交即时读回；xa-states #23 失败后 #24 仍有 z4；**不从空集推定无 ACTIVE/IDLE**。
5. **9 个普通分支的独立未执行 SQL**：PREPARE B1/B2/B4/B5/B6、RECOVER B1/B2/B3/B4 在正文“独立设计 SQL 文本”与各 `next_check` 同步给出；xid 必填；独占隔离实例/空库 e13db、专用 c1/c2、本组保留 XID、DDL 在 XA 外、按需建表；初态/预期状态/错误/归属/异常收尾；每目标先记返回与完整行、同连接立即 `SHOW WARNINGS`、再独立按键读回；状态检查与新观察者读数分列；只处理本组已确认归属 XID，未知停止并报告；不批量处置 RECOVER；不生成断连/进程/实例级操作；清理仅本组成功创建且确认归属对象并核残留。

## 关键边界

- **客户端解码失败 vs 服务端错误**：errno=-1（`XA RECOVER` 遇到非打印 XID）只是客户端解码失败；`XA RECOVER CONVERT XID` 仍可读回（0x0078FF/0x00）；同一 c1 标签不证明物理连接延续（历史有重连）。
- **PREPARE 状态**：只有 ACTIVE 可 PREPARE；PREPARED 再 PREPARE 1399；无活动时 END/PREPARE 与 COMMIT/ROLLBACK 的错误不同（历史 1399/1397），不混用；未知 XID 不泛化。
- **RECOVER 输出**：空集不等于无 ACTIVE/IDLE；`XA RECOVER` 仅显示 PREPARED；ONE PHASE 直接提交不产生 PREPARED 行；失败的 ONE PHASE 后行仍在；多行按无序集合；CONVERT 与原始显示分开；四列顺序固定。
- **B6 两段**：MEMORY 非事务表回滚后行仍在（计数 1）；InnoDB 保存点回滚后 IN(5,6) 与全表计数均 1，按值读回只剩 5；两段无 XA PREPARE。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E13
```

```json
{"batch": "E13", "topics": 2, "branches": 11, "links": 27, "status": "structure_only", "files": 6, "evidence": {"observed": 7, "candidate": 1, "pending": 1, "restricted": 1, "behavior": 1, "with_rows": 1}}
```

`check.py` exit **0**；2 ID、11 分支、citation/criteria（仅 PREPARE B6 7 项）、nodes/sections、27 本地链接全部通过；证据分类与预检一致（7 observed / 1 pending / 1 restricted / 1 behavior / 1 candidate；with_rows 1）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；7 observed/1 pending/1 restricted/1 behavior/1 candidate 原级；仅 B6 7 项绑定。
- 不把 -1 当服务端错误/空集/分支消失；不把同一 c1 标签当物理连接延续；不把已准备背景 1399 当 XID 无效；不把 ACTIVE/PREPARED/无活动混用；不泛化 1397；不把 #17/#18 当值证明；不把无 PREPARE 两段当两阶段准备；B3 不写复现/操作方案；不批量处置 RECOVER；不涉及断连/进程/实例级；不复制会话标识值/账号/路径/敏感输出；不复制手册；未提交推送；只新增 `breadth-work/e13/` 与 `handoff/e13.md`。
