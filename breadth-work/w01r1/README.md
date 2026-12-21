# W01R1 · 全量名称与手册入口对账（返修）

W01R1 只修 W01 的 HELP 主题语义、6 个旧 HELP 节点、发行说明/复制别名差异、排除页隔离与校验器反例；不改 W00/W01/R6/旧证据，不跑数据库，不提交/推送 Git，不做 W02/G2/C/后备。

## 目录

- `data/sections.jsonl` — 13/14/15 章 402 节点；`direct_entry_ids`、`related_entry_ids`、`excluded_entry_ids`、`related_excluded_ids`、`legacy_help_ids` 分开。
- `data/help-map.jsonl` — 688 HELP 主题；字段 `w00_primary`、`w00_exact`/`w00_exact_or_alias`（仅 W00 数据）、`w01_added_alias_hits`、`primary_links`（主关联）、`secondary_links`（无主关联时的语义次级映射）、`same_name_candidates`（同名候选，不进入 entries）、`manual_node`/`manual_section`、`url_node`/`node_resolution`、`evidence_level`、`version_basis`。
- `data/corrections.jsonl` — 85 条：16 条别名增补（17 个别名）、64 条 HELP 次级映射、5 条 8.0.22 复制新别名差异。
- `data/gaps.jsonl` — 117 条：64 章节未直接映射、49 HELP 未解决、2 证据层、1 HELP 日期/版本、1 版本排除核对。
- `data/release-diff.jsonl` — 3 条：8.0.22 复制新旧拼写（570–572、665–666）、HELP 日期差、CHANGE MASTER TO / 8.0.23 排除项。
- `tools/` — `semantics.py`（共享规则）、`build_w01.py`、`lookup_w01.py`、`verify_w01.py`、`negative_w01.py`、`run_checks.py`。
- `logs/` — build/verify/negative/commands、W00 verify/UI、冻结、census、clean-verify。

## 关键修正

- 25 个有 W00 主关联但存在同名候选的 HELP 主题：`primary_links` 仅 W00 主关联，`same_name_candidates` 单列；不再合并进 entries。例：28 DATE→13-DATE，候选 fn.DATE；120 TRUNCATE→fn.TRUNCATE，候选 15.1-TRUNCATE-TABLE；181 ASCII→fn.ASCII，候选 charset.ascii；539 INSERT→15.2-INSERT，候选 fn.INSERT；512 CREATE FUNCTION→stored，候选 loadable；494 VALUES→fn.VALUES，候选 15.2-VALUES；624 SET→15.7-SET，候选 13-SET。
- 54 `=`：`op.operator_equal.=` 为语义主关联，`op.operator_assign-equal.=` 为候选（不再与 79 赋值混同）；65/66 IN/NOT IN 以运算符为主，子查询语句作候选。
- 113 个无主关联主题：53 个在 W00 有同名/别名命中，11 个仅由新增别名覆盖，49 个保持缺口；64 条次级映射不是“原本都有名称命中”。
- 6 个旧 HELP 节点：80–83 `control-flow-functions`→本地 `flow-control-functions` 14.5；617 `create-function-udf`→`create-function` 15.1.14；618 `drop-function-udf`→`drop-function` 15.1.26；保留旧 URL，正反向 `legacy_help_ids`/`help_topic_ids` 一致。
- 8.0.22 发行说明：HELP 2020-09-04 仅旧 SLAVE 主题 570–572、665–666；发行说明 2020-10-19 将旧名弃用并给 REPLICA 新名（RESET/START/STOP、SHOW REPLICAS、SHOW REPLICA STATUS）；W00 用新名并以旧 help_id/旧别名映射。新名在 HELP 中无主题；CHANGE MASTER TO 仍为 8.0.22，CHANGE REPLICATION SOURCE TO 为 8.0.23 排除。
- 排除页：`--section 15.1.20.10/11/15.4.2.3/15.2.4/15.2.8 --full` 只输出排除结论、版本依据和被排除条目；正常条目仅在 `related_ids`（如 15.4-CHANGE-MASTER-TO），无 entries/related_entries/行为 proof。普通章节 `entries` 仅直接条目，`related_entries` 单列。
- 校验器独立重算全部 688 个 HELP 字段；HELP 81 的 links/node/evidence 三次篡改及同名误绑、排除页混入行为均在副本上被拒；查询 `--help-topic 81` 对篡改返回 error/exit2，不显示伪造条目；ABS 对照正常。

## 用法

```sh
python3 -B breadth-work/w01r1/tools/lookup_w01.py --help-topic 28
python3 -B breadth-work/w01r1/tools/lookup_w01.py --help-topic 81
python3 -B breadth-work/w01r1/tools/lookup_w01.py --help-topic 120
python3 -B breadth-work/w01r1/tools/lookup_w01.py --section 15.1.20.10 --full
python3 -B breadth-work/w01r1/tools/lookup_w01.py --section 15.1.20.8 --full
python3 -B breadth-work/w01r1/tools/lookup_w01.py 'COUNT DISTINCT'
python3 -B breadth-work/w01r1/tools/verify_w01.py
python3 -B breadth-work/w01r1/tools/negative_w01.py
```

分层：8.0 系列手册（8.0.46）；8.0.22 HELP（2020-09-04，早于 GA）；386 函数 `prepare_only`；R6 行为仅保留原 `behavior`+`proof_scope`，W01R1 不升格。
