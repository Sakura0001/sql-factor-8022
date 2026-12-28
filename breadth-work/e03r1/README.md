# MySQL 8.0.22 导入两主题：IMPORT TABLE、LOAD XML（E03R1 完整返修）

**任务标记**　`SQL8022-CORE-E03R1-65bf4df7c012`（E03 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E03 预检](../../reviews/breadth-8022/core-loop/E03/precheck.md) · [E03 首轮复核/七组返修](../../reviews/breadth-8022/core-loop/E03/assessment.md) · [本批交接](../handoff/e03r1.md)

本目录是 **E03 完整返修（E03R1）**：2 主题、15 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq、绑定类型与值）；`next_check` 为独立新设计或条件边界；公共输入 P1–P11 为完整内联示例（不写真实文件）；仅 criteria 标绑定；保留 10 behavior/4 observed/1 candidate 原级。**仅静态文档；未运行 SQL/数据库、未执行导入、未读写真实导入文件、未改权限/全局/配置、未改旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e03/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e03r1/`）

- `README.md`
- 2 主题：`topics/15.2-IMPORT-TABLE.md`、`topics/15.2-LOAD-XML.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**15 行**）
- 交接：`breadth-work/handoff/e03r1.md`

## 计数与校验边界

15 分支：10 behavior、4 observed、1 candidate（IMPORT B4）；`criteria_steps` 照录 W00；`step-map` 6 run/115 关联：64 观察、51 绑定（18 行集、9 纯错误、24 仅成功）；`audit_refs.py` 复核 **exit 0，无 inspect 项**（无 history_in_next、missing_full_scope_path、engine_boundary、placeholder_sql、setting_reference、xml_fragment、fixture_count）。

## 七组修正逐项结果

1. **IMPORT TABLE B1–B6 引擎/权限/条件**：明确目标为**非临时 MyISAM 表**（不再写 InnoDB 表空间前提）；需已有 FILE 与 CREATE 权限、目标库存在、同名对象状态明确、数据字典与 SDI 版本条件；`IMPORT TABLE` 与 `ALTER TABLE IMPORT TABLESPACE` 分开；B4 无原运行，只写待核结构/索引/行值、权限/引擎/数据字典/SDI 版本缺口，不设计文件操作；B2 仅 E/import-table #11 缺 FROM 绑定 1064，#12 缺参数为观察；B6 E2 extra #84–86 缺参数/缺逗号/CONCAT 表达式均观察 1064（不写 1064/3608 二选一），数字字面量仅新候选；#81–82 的 3608、#83 的 1290、E/import-table #7–10/#13 的限制全部分开。
2. **LOAD XML 公共输入与 B1/B8/B9**：为每个文件别名给一份短小、完整、唯一的内联示例（P1–P11，普通样本单根、P8 故意不完整、P11 非 XML）；默认行标签 `row`，`<person>` 为显式行标签；B1 为**六组**（默认/dump、显式 person、列映射、变量 SET、IGNORE 1 ROWS、无尖括号），机器表/正文/README/交接一致写六组；`@pid` 统一为 `@person_id`（#28/#64），读回 10、20；列映射后 lname IS NULL 为 1；#31 是一行 person_id=2；#33 COUNT(*)=0；B8 目标列 id 与 B1 的 person_id 区分；B9 在同一 P1 上只改变行标签尖括号。
3. **B2/B3**：P4 的 `é` 固定 UTF-8 字节 C3A9；p_utf8 与 p_latin1 字符列均 `CHARACTER SET utf8mb4`；同一份单行 P4 分别以 utf8mb4、latin1 解释，HEX 为 C3A9、C383C2A9；CDATA 与普通实体逐行写预期（P3：`Ka<pek`、`Sajon & Co`）；P5 第一行有 lname、第二行缺失，#40 第三列 IS NULL 为 0、1；P6 非空列错误 1263（B3 与 B6 复用同一步，不扩大适用范围）。
4. **B4/B5**：#15 预置 INSERT 为**绑定成功码**（不是仅观察）；#42–45 依次 1062、成功、成功、COUNT 2；新例普通/REPLACE/IGNORE 三组各自重置预置两行，排序读回三列并给具体预期（普通错误后原 `(1,K,S),(2,S,R)`；REPLACE 后 `(1,Kapek,Sainnouine),(2,Sajon,Rondela)`；IGNORE 后原两行/COUNT 2），不只核计数；B5 区分服务器端 #46 的 13、LOCAL #49 的 1017、#63 的 3948（仅原条件）；P11 非 XML 后 #48 已有表 COUNT 2 且另核预置两行不变；需要警告的组目标后紧接 SHOW WARNINGS 再读回，不写“每步 SHOW WARNINGS”。
5. **B6**：#51 查询 `id,s,HEX(s),v`，第四列 5 是字段 v、不是 LENGTH；原行四列 `(1,'<x>&y','3C783E2679',5)`；新增长度另列五列读回 `(1,'<x>&y','3C783E2679',5,7)`（v=7 消除巧合）；#52–53 在已有一行后执行，COUNT 1 不证明字段保持；新例全字段读回仍 `(1,'<x>&y',7)`，明确 P8 截断点在 `</s>` 后、缺 v、未新增/覆盖；只用普通字符实体。
6. **B7**：#19 xl 预置 `(1,a,1)`；#54 单行 P9 与 #56 两行 P10 **都带 `IGNORE 1 LINES`**；读回分别仍 `(1,a,1)` 与 `(1,a,1),(2,b,2)`（不是把 x 当目标）；#58–59 LOW_PRIORITY/CONCURRENT 各自重置后均 1062，不外推调度；#60–61 空表 xl2 的 LOCAL 读回 `(1,a,1)`；#21/#62 既有配置变更仅历史引用、不操作；#63 3948 仅原环境 3948；不写配置操作。
7. **整批一致性**：完整 run/conn/seq/citation/criteria_steps 保留；公共输入 P1–P11 与初态编号明确；完整 SQL、诊断时点、独立读回、预期、清理；README/主题/branches/交接一致；文件/权限/配置只作既有前提，不生成夹具/不操作数据库或真实路径；不扩展受限内容；交接最后写。

## 跨主题对照（链接已核阅读版）

| 对照点 | E03R1 | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| 文件前提（LOAD DATA/导入） | IMPORT TABLE 目标非临时 MyISAM、FILE/CREATE 权限、目标库/同名对象、数据字典/SDI 版本条件；LOAD XML 服务器端 INFILE 与 LOCAL 分开、`@FILEDIR@` 占位，不创建/读写真实导入文件、不改配置 | [D02bR1 LOAD DATA](../../docs/sql-8022/core/d02br1/topics/15.2-LOAD-DATA.md)、[E02R1](../../docs/sql-8022/core/e02r1/README.md) | 以 P1–P11 文本示例与占位符；13 vs 1017、文件/格式/已有行分开；不写路径、不读真实文件；清理自建表 |
| INSERT/REPLACE 冲突后行值 | B4 普通 1062 原两行不变、REPLACE 后 `(1,Kapek,Sainnouine),(2,Sajon,Rondela)`、IGNORE 后原两行/COUNT 2；B6 不完整输入后全字段仍 `(1,<x>&y,7)`；B7 LOW_PRIORITY/CONCURRENT 1062 不外推调度 | [E01R1 CALL B5](../../docs/sql-8022/core/e01r1/README.md)、[M1R1](../../docs/sql-8022/core/m1r1/README.md)、[E02R1](../../docs/sql-8022/core/e02r1/README.md) | 每组重置预置两行；读回三列/四列/五列与 COUNT；不把已有表计数当新增；不把非事务表当可回滚；清理/重置 |
| 诊断时点 | 需要警告的组在目标后紧接 SHOW WARNINGS 再读回；13/1017/1062/1263 与警告/观察分开；不写“每步 SHOW WARNINGS” | [M2R1 SHOW WARNINGS](../../docs/sql-8022/core/m2r1/README.md)、[E01R1 CALL](../../docs/sql-8022/core/e01r1/README.md) | 每组独立触发/读响应→SHOW WARNINGS→读全字段/COUNT；错误无结果集；不把警告当最终成功/失败；清理表 |

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E03/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E03/audit_refs.py breadth-work/e03r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/check.py E03R1
```

- `shasum`：E03 原件 **6/6 OK**，exit 0。
- `audit_refs.py`：**exit 0**，无 `inspect` 项；references 64 / rows 18 / error 9 / success 24（无 history_in_next、missing_full_scope_path、engine_boundary、placeholder_sql、setting_reference、xml_fragment、fixture_count）。
- `check.py E03R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E03R1", "topics": 2, "branches": 15, "links": 41, "status": "structure_only", "files": 6, "evidence": {"behavior": 10, "with_rows": 9, "observed": 4, "error_no_rows": 1, "candidate": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未执行导入/未读写真实导入文件/未改权限/全局/配置；新设计为未验对照；observed/candidate 原级保留。
- IMPORT TABLE 文件/权限/目录/通配符仅既有前提，1290/3608 来源分开；LOAD XML 文件/客户端/配置仅既有条件，不设计外部实体/配置变更；不清真实文件；不复制手册；未提交推送；只新增 `breadth-work/e03r1/` 与 `handoff/e03r1.md`。
