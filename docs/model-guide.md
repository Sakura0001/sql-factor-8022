# 模型入口说明与回退（B36）

本库的唯一验收目标是 **MySQL 8.0.22**。所有结论都绑定构建、运行与用例；没有实测证据时必须回答“未知”，不得用 8.0.45 历史快照或手册文字代替。

## 1. 一分钟上手

```sh
python3 -m tools.factor_index.build        # 由文件重建只读索引 build/kb-8022.sqlite
python3 lookup.py summary                  # 主题、用例终态与结论分布
python3 lookup.py resolve SUBSTRING        # 这个名字指什么
python3 lookup.py factors --package F-str-substring --role subject
python3 lookup.py claims --status verified --limit 5
python3 lookup.py gaps --package T-charset-pairs
python3 lookup.py evidence --case-id cas.T-value-empty.single-value.0001
python3 lookup.py case cas.T-value-empty.single-value.0001
```

每个响应都回显目标版本、版本注释、`mysqld` SHA256、宿主平台与本次涉及的 `run_id`，并给出 `truncated` 与 `next_offset`（默认每页 10 条，上限 200）。加 `--json` 得到完整 JSON。

## 2. 五类问题对应哪条命令

| 模型要回答 | 命令 | 返回 |
|---|---|---|
| 这个名字指什么 | `resolve` | 因子 / 等级 / 结论 / 实体候选及所属主题 |
| 该测什么 | `factors` | 因子、单位、适用前提、等级数、用例数、已验证用例数、涉及角色 |
| 在这个环境下已知什么 | `claims` | 带条件的结论、判据、证据用例数与相反证据数 |
| 哪些仍缺证据 | `gaps` | 非 as_expected 用例、非 verified 结论、没有已验证用例的因子 |
| 结论怎么来的 | `evidence` / `case` | 逐步 SQL、预期、实测、诊断、错误号、判定与依据 |

## 3. 结论状态怎么读

| 状态 | 含义 | 能否当作事实引用 |
|---|---|---|
| `verified` | 有独立判据 + 8.0.22 实测证据 + 条件 | 可以，必须连同条件与 `run_id` |
| `observed` | 有实测证据但没有独立判据 | 只能作为观察，不得当作结论 |
| `conflict` | 手册 / 发行说明 / 源码与实测不一致 | 不可引用为结论，必须人工复核 |
| `candidate` | 只有资料来源，没有实测 | 不可引用 |

用例终态：`as_expected` / `mismatch` / `observed` / `conflict` / `blocked` / `not_run` / `error`。

## 4. 四条短示例

1. **查一个函数**：先 `resolve SUBSTRING` 得到因子 `fac.F-str-substring.start-position`，再 `factors --factor-id …` 看单位与等级，最后 `claims --package F-str-substring` 读结论与条件。
2. **查一个约束**：`resolve VARBINARY` → `factors --package T-binary-varwidth` → `claims --package T-binary-varwidth`；边界结论是 `observed`，必须说明“边界点无独立判据”。
3. **查缺口**：`gaps --package T-charset-pairs` 会列出 binary 配对的 conflict 与 1 条非 verified 结论。
4. **取证**：`evidence --case-id …` 给出每步 SQL、预期、实测、警告与错误号；`case` 额外给出角色绑定与因子取值。

## 5. 历史快照（8.0.45）

历史快照只读、只在显式选择时可见，且**不能**作为 8.0.22 结论：

```sh
python3 lookup.py --dir evidence/mysql-8.0.45 function=SUBSTRING position=-1
python3 lookup.py --dir evidence/mysql-8.0.45 --jsonl family=charset charset=utf8mb3
python3 lookup.py --compare runs/<旧运行目录>
```

历史角色的映射见 `migration/roles.jsonl`，迁移对账见 `migration/port-matrix.tsv`。

## 6. 重建与回退

```sh
python3 -m tools.factor_validate.validate        # 校验 catalog / plans / evidence / claims
python3 -m checks.run_questions                  # 验收题集
python3 -m tools.claim_publish.publish           # 由定义与证据重新生成 claims/8022
python3 -m tools.factor_index.build               # 重建索引
```

- 索引与结论都可以由文件重建；`build/` 可随时删除。
- 撤回一次运行：删除 `evidence/mysql-8.0.22/<包>/<run_id>/`，然后重跑 `run.py`（目录拒绝覆盖，必须先删）。
- 撤回一条结论：修改 `claims/definitions/<包>.json` 后重新 `publish`；未通过规则的结论会自动降级，不会进入 verified。
- 实例数据目录、socket 与日志都在临时目录，正常退出与中断都会清理；本机 8.0.45 实例从不被触碰。

## 7. 已知边界

- 覆盖范围是 12 个试点主题（619 个用例、37 条结论），不是 MySQL 全部行为；`inventory/scope.tsv` 给出计划包与实现状态的对账。
- SQLSTATE 不可得：PyMySQL 1.1.x 不暴露，证据中记为 `null` 并标注 `sqlstate_available=false`。
- 二进制为 macOS 10.15 x86_64，在 arm64 宿主上经 Rosetta 执行；结论的适用范围必须连同平台一起引用。
