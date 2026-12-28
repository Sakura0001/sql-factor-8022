# MySQL 8.0.22 XA COMMIT、XA ROLLBACK（E14）

**任务标记**　`SQL8022-CORE-E14-698cffc3b18b`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E14 预检](../../reviews/breadth-8022/core-loop/E14/precheck.md) · [本批交接](../handoff/e14.md)

本批按 dispatch 只做 **2 主题 10 分支**：`XA COMMIT`（5）、`XA ROLLBACK`（5）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不扩写会话终止、跨连接决议或批量处置。**

## 交付（仅 `breadth-work/e14/`）

- `README.md`
- 2 主题：`topics/15.3-XA-COMMIT.md`、`topics/15.3-XA-ROLLBACK.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**10 行**）
- 交接：`breadth-work/handoff/e14.md`

## 计数、等级与脱敏

- 10 分支：**4 pending**（COMMIT B1/B2；ROLLBACK B1/B3）、**4 observed**（COMMIT B3；ROLLBACK B2/B4/B5）、**1 restricted**（COMMIT B4）、**1 candidate**（COMMIT B5）；**全部无绑定**、`criteria_steps=[]`；9 run/174 关联/123 去重步；历史逐条保留 run/conn/seq/errno/行值/诊断；原级/citation 保留。
- **仅脱敏历史与缺口**：COMMIT B4（restricted）、ROLLBACK B5（observed 但只留脱敏历史/缺口）、COMMIT B5（candidate，12 条原引用仅背景/缺口，R2 不迁移绑定）；这些分支不设计新操作、不写复现/跨连接决议/批量处置，不展示会话控制命令/会话标识值/账号/路径/敏感输出。
- 其他分支引用的跨连接/会话变化/敏感背景（xa-kill、xa-supp、xa-supp3 等）仅脱敏历史，不写成新设计；xa-recover2 #28 c2/29 c1 仅历史，不写成跨连接可提交。

## 关键核对

- **COMMIT B1**：x1 PREPARE→COMMIT 后 a=1 计数 1；三段 g1,b1,7 COMMIT 后 a=2 计数 1；hex #86–88 实际是 **ROLLBACK**（x9），不是 COMMIT；#76–83 保存点+ONE PHASE，#83 IN(5,6)=1 不证明具体保留值（新设计按值读回只剩 5）。
- **COMMIT B2**：ONE PHASE 在 ACTIVE 时 1399、END 后 IDLE 0、PREPARED 后 1399；#24 仍有 z4、#25 回滚；**#26 空集属 ROLLBACK B1**，不写成 B2；#53 IDLE 直接 COMMIT 无 ONE PHASE 1399；#25 是 x2 ONE PHASE 后空集。
- **COMMIT B3**：无活动 #44/#46/#47 的 1399/1397 按语句与现场区分；#48/#50 ACTIVE 时 COMMIT 1399；recover2 #28 c2/29 c1 仅历史；xa-kill #17/#20/#21 仅脱敏背景；不泛化 1397/1399。
- **ROLLBACK B1**：PREPARED 回滚（a=1=0）、IDLE 回滚（a=2=0）、ACTIVE 时 1399 后 END/回滚 0（a=5=0）分开；回滚后空集（#25–26 单列）。
- **ROLLBACK B2**：ACTIVE 1399、正常 0、重复 1397 分开；hex #12 准备 X'00'、#13 回滚不同 XID X'0078FF' 1399、#16 只回滚 X'00' 0（不作同分支回滚失败结论）；xa-kill 仅脱敏背景。
- **ROLLBACK B3**：xa-basic #72–75 为 MEMORY 表写入后回滚，无最终行读回、1196 仅诊断；recover2 #9–12 的 0 只证明其表与指定键；R2/readback 只属 E13 PREPARE B6 旁证、不迁移绑定；新设计独立按值读回。
- **ROLLBACK B4**：XID 形式/字节：formatID 最大 4294967295、64 字节 gtrid、64 字节 bqual（data 共 66 字节）、省略 formatID=1、X'7831'、位字面量、X'00'、单行二进制 X'0078FF'；#17 的 -1 为**客户端解码失败伴重连**，不当服务端错误/空集；单行二进制新设计先 CONVERT XID、确认客户端保留原始字节、异常即停。
- **7 个普通分支**（COMMIT B1/B2/B3；ROLLBACK B1/B2/B3/B4）正文与 next 同步给独立未执行 SQL：独占实例/空库 e14db、原连接 c1、新观察者 c2（autocommit=1、READ COMMITTED、无 XA/无已准备分支/无旧快照）、本组独占 XID、表预检、建表在事务外、按状态逐步预期、先记返回/行→同连接立即 `SHOW WARNINGS`→独立按键读回、意外即停、ACTIVE 先 END/IDLE/PREPARED 按计划/已决不重复决议/未知仅记录、已决重复等负例与正常清理分开、清理仅本组成功创建且确认归属对象并核残留。
- **版本**：8.0.22；不代入 8.0.29 分离行为。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E14
```

```json
{"batch": "E14", "topics": 2, "branches": 10, "links": 27, "status": "structure_only", "files": 6, "evidence": {"pending": 4, "observed": 4, "restricted": 1, "candidate": 1}}
```

`check.py` exit **0**；2 ID、10 分支、criteria（全空）、nodes/sections、27 本地链接全部通过；证据分类与预检一致（4 pending / 4 observed / 1 restricted / 1 candidate；全部无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；4 pending/4 observed/1 restricted/1 candidate 原级；全部无绑定。
- 不把跨连接/同标签当一般规则；不泛化 1397/1399；不把 -1 当服务端错误/空集；不把 #83 计数 1 当具体值；不把 #86–88 ROLLBACK 当 COMMIT；不把 #26 归 B2；不迁移 R2 绑定；COMMIT B4/ROLLBACK B5 仅脱敏历史与缺口；不写复现/跨连接决议/批量处置；不涉及断连/进程/实例级；不复制敏感输出；不复制手册；未提交推送；只新增 `breadth-work/e14/` 与 `handoff/e14.md`。
