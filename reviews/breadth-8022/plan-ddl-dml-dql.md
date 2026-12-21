# 调整后的工作顺序：DDL → DML → DQL 优先

2026-12-17 用户指令：优先完成 DDL、DML、DQL 三大类模块，其他类别往后放；外键、视图这类包含在内；权限这类先不用做完。本文优先于 [docs-first.md](docs-first.md) 的批次顺序，其余约束（只读原件、禁止提交推送、广度阶段不跑数据库、派工去重、深度阶段后置）不变。

## 范围划分（按 docs/sql-8022 现有稳定 ID）

| 模块 | 主题数 | 范围 |
|---|---:|---|
| DDL | 47 | CREATE/ALTER/DROP 的 TABLE、DATABASE、TABLESPACE、INDEX、VIEW、TRIGGER、EVENT、PROCEDURE、FUNCTION、SERVER、SPATIAL REFERENCE SYSTEM、LOGFILE GROUP；RENAME/TRUNCATE；CREATE TABLE LIKE / SELECT；临时表；外键、CHECK、生成列、AUTO_INCREMENT、ALTER TABLE PARTITION、ATOMIC DDL |
| DML（写） | 17 | INSERT、INSERT IGNORE、INSERT SET、INSERT SELECT、INSERT ON DUPLICATE KEY UPDATE、INSERT DELAYED、REPLACE、UPDATE、UPDATE MULTI TABLE、DELETE、DELETE MULTI TABLE、LOAD DATA、LOAD XML、IMPORT TABLE、CALL、DO、HANDLER |
| DQL（读） | 25 | SELECT、SELECT INTO、SELECT WHERE、SELECT GROUP BY、SELECT WINDOW、SELECT ORDER BY LIMIT、SELECT LOCKING READ、DUAL、JOIN、PARENTHESIZED QUERY EXPRESSIONS、SET OPERATIONS、UNION、TABLE、VALUES、WITH、WITH RECURSIVE、SUBQUERIES 及标量/行/IN/量化/EXISTS/相关/派生表/LATERAL 子查询 |
| 事务与锁（依附最小集） | 7 | START TRANSACTION、COMMIT、ROLLBACK、SAVEPOINT、LOCK TABLES、SELECT LOCKING READ（已在 DQL）、隐式提交与隔离级别前提。XA、LOCK INSTANCE FOR BACKUP 后置 |

外键、视图、索引、分区在 DDL 批内必须各出专题对照页（沿用 [ddl-scenarios.md](../../docs/sql-8022/ddl-scenarios.md) 的独立空库、前缀长度、父子行实际命中等既有修正）。

## 暂缓但必须陆续补齐（当前只读，不扩写、不返修）

排在 DDL/DML/DQL 之后按序推进：事务与锁剩余（XA、LOCK INSTANCE FOR BACKUP）→ 管理语句 78（SHOW、SET、FLUSH、KILL、RESET、CLONE、RESTART、SHUTDOWN、表维护、安装卸载等）→ 复合语句 20 → 复制 10 → 预处理 3 → 工具 4。每批完成后回写阅读版并重建索引；语句类全部完成后才进入函数与类型。

权限、账户、角色、资源组主题（GRANT、REVOKE、CREATE/ALTER/DROP USER、CREATE/DROP ROLE、SET ROLE、SET DEFAULT ROLE、SET PASSWORD、RENAME USER、RESOURCE GROUP 等）排在最后，只做前提条件与最小可查条目，不展开权限矩阵，不做完整权限因子。

语句全部完成后依次：W03 函数与别名 386 → W04 类型 37 → 运算符 47、字符集 41、排序规则 272 → W05 整合与验证 → 恢复深度（第 19 轮 B03R1 起，禁止重复派工）。

## 前置修复（审查方本地执行，不派 DeepSeek）

1. 复核 W02F 19:53–19:55 修订，补记新摘要清单（原 `source.sha256`/`received.sha256` 已与现文件不符）。
2. W03 派工暂缓，不得发送；`W03/dispatch.json` 保留 prepared 并加注 deferred。
3. 修 `docs/sql-8022/build.py` 与 `statement_notes.py`：先让 DDL/DML/DQL 阅读页渲染缺口清单、风险与权限前提；索引补 `risk`，`status` 拆分为 `document_draft` / `document_checked`。
4. 选项级「8.0.22 实测」共 209 条，其中 76 个主题无 `citation=behavior` 分支支撑，降级为「W00 记录（未重跑）」或补 `branch_id` 指针。

## 每批交付（文档级）

`breadth-work/<小写批号>/README.md`、分主题 Markdown、`index.jsonl` 与 `breadth-work/handoff/<批号>.md`；只新增该目录。每篇含稳定 ID、语法骨架、选项与条件（互斥/作用域/引擎依赖）、成对可对照的写法变换（含负例）、带前提的自写示例、测试因子表（常规/边界/异常）、观察点、版本排除、来源（节点→章节反查）、核实状态、缺口清单。索引含稳定 ID、名称、别名、类别、路径、节点到章节映射、risk、status、gaps、版本。

## 派工提示词（可直接粘贴）

见同目录 [prompt-ddl-dml-dql.txt](prompt-ddl-dml-dql.txt)。
