# 隔离用例插件协议（B14）

插件位置：`scenarios/8022/<包>/plugin.py`。插件由路径发现，**没有共享注册表**；新增包不需要修改任何公共文件。

## 插件必须提供

```python
PACKAGE = "F-str-substring"          # 与目录名一致

def build(conn, kit):
    """返回用例列表，或 {"cases": [...], "inventory": {...}, "generated_levels": {...}}。

    conn: 指向目标 8.0.22 实例的 PyMySQL 连接（只用于规划期读取元数据）
    kit : lab.mysql8022.casekit（step / case / binding / *cell 构造器）
    """
```

## 用例结构

由 `kit.case(...)` 生成，字段见 `contracts/case.schema.json`：

- `case_id` / `scenario_id`：遵循 `contracts/terms.md` 的 ID 规则
- `expect`：`success` / `reject` / `either` / `no_criterion` / `conflict`
- `factors`：`factor_id → level_id`，必须能在 `catalog/8022/*.json` 中找到
- `resolved`：把等级解析成实际值（例如起点数值、生成列声明），便于复核
- `bindings`：角色绑定（subject / input / context / observer），每个 (实体, 角色) 一条
- `steps`：`kit.step(sql, expected, phase, basis)`
- `series`：同族用例的序号与参数，用于派生检查（如边界单调性）
- `conflict_expect` / `conflict_basis`：与手册或源码存在分歧时的判定依据

## 步骤预期

| `expected` | 含义 |
|---|---|
| `{}` | 语句应成功；警告只记录不断言 |
| `{"errno": N}` | 应以错误号 N 失败 |
| `{"rows": [...]}` | 结果集应与给定单元格序列完全一致（按列位置） |
| `{"rows_count": N}` / `{"fields": [...]}` / `{"field_type_codes": [...]}` / `{"affected": N}` | 附加断言 |
| `{"warnings": [...]}` | 警告号集合应完全一致 |
| `{"warning_subset": [...]}` | 警告号集合应包含给定子集 |
| `null` | 无独立判据，只记录观察 |

单元格记法：`nullcell()`、`hexcell("4100")`、`strcell("A")`、`intcell(1)`、`deccell("1.50")`。
NULL、空串、零字节分别记为 `{"t":"null"}`、`{"t":"str","v":""}`、`{"t":"bytes","hex":"00","len":1}`。

## 规划与执行

```sh
python3 -m tools.plan_expand.expand --package <包>   # 生成 plans/8022/<包>.json（分片 ≤32 例）
python3 -m lab.mysql8022.run --package <包>          # 在新实例上执行并封存 evidence/mysql-8.0.22/<包>/<run_id>/
```

规划期与执行期分离：执行器只读冻结的计划，不再调用插件。

## 失败短路与清理

- 每个用例使用独立连接；执行器在用例前后注入 `DROP TABLE IF EXISTS t`（可用 `reset_sql` / `cleanup_sql` 覆盖）
- 步骤失败不会中断用例；用例级异常记为 `error`
- Ctrl+C 或超时：写入 `INCOMPLETE.json`，不生成 `summary.json`，目录不得当作完整快照
- 运行目录拒绝覆盖；`--resume <目录>` 只补跑未记录的用例

## 最小可执行夹具

`scenarios/8022/T-value-empty/plugin.py` 是最小完整示例：7 个用例、每例 3 步、含角色绑定与单元格预期。
