# W01R2 · 全量名称与手册入口对账（第二次返修）

W01R2 只修 W01R1 复核的四项：包/源一致、复制 WL 定位、排除页 version/source、HELP 次级反向错绑漏检。以最新 W01R1 源目录为只读起点；不改 W00/W01/W01R1/R6/旧证据，不跑数据库，不提交/推送，不做 W02/G2/C/后备。

## 目录

- `data/help-map.jsonl` — 688 HELP；`primary_links`（主关联）、`secondary_links`（64 个无主关联的语义次级）、`same_name_candidates`（同名候选，不进入 entries）、`w00_exact`/`w00_exact_or_alias`（仅 W00 数据实算）、`w01_added_alias_hits`、`manual_node`/`manual_section`、`node_resolution`、`evidence_level`、`version_basis`。
- `data/sections.jsonl` — 402 节点；直接/相关/排除 ID 分开；`legacy_help_ids` 反向。
- `data/corrections.jsonl` — 85 条：16 别名增补（17 别名）、64 条 HELP 次级映射、5 条 8.0.22 复制新别名；`corr.help.417` 等次级关联逐项与来源一致。
- `data/gaps.jsonl` — 117 条；`data/release-diff.jsonl` — 3 条（复制五对 WL #14171、HELP 日期差、CHANGE MASTER TO/8.0.23 排除）。
- `tools/` — `semantics.py`（共享可信语义/期望版本来源）、`build_w01.py`、`lookup_w01.py`、`verify_w01.py`、`negative_w01.py`、`run_checks.py`。
- `logs/` — build/verify/negative/commands、W00 verify/UI、冻结、census、clean-verify、`file-sha256.txt`。

## W01R2 关键修正

1. **包/源一致**：所有文件固化后打包；仅在临时副本复建复验；`logs/file-sha256.txt` 逐文件摘要；ZIP 与源目录文件集/字节一致。
2. **复制 WL 定位**：五对旧 SLAVE→新 REPLICA 对应 `news.html` 第 568–624 行的 **WL #14171**（Deprecation and Removal Notes）；`WL #14175` 是前一项 `group_replication_ip_allowlist`，不再误归复制。`release-diff.jsonl`、`corrections`、`gaps`、脚本与交接统一；校验器按同一条发行说明（从 “From MySQL 8.0.22, the statements START SLAVE” 到 `(WL #14171)`）逐句核验，并确认段内无 WL #14175/group_replication。570–572、665–666 的旧 URL、旧/新本地章节与 W00 新条目仍可回查。
3. **五个排除页 version/source**：`lookup_w01.summarize` 输出 `introduced`/`source`/`section`；`--section` 按章节号、节点、条目名、条目 ID 均解析；简版与 `--full` 均含 `excluded_entries` 的 `introduced`/`source`、`version_evidence`、实际 `version_basis`：
   - 15.1.20.10 INVISIBLE COLUMNS → 8.0.23 / invisible-columns.html；
   - 15.1.20.11 GENERATED INVISIBLE PRIMARY KEYS → 8.0.30 / create-table-gipks.html；
   - 15.4.2.3 CHANGE REPLICATION SOURCE TO → 8.0.23 / change-replication-source-to.html；
   - 15.2.4 EXCEPT → 8.0.31 / except.html；
   - 15.2.8 INTERSECT → 8.0.31 / intersect.html。
   排除页仍 `entries=[]`、`related_ids` 仅 ID、无 branches/行为；`--id/名称` 查询也显示 introduced/source。
4. **次级反向错绑**：`lookup` 的 `help_secondary` 反向集合改为由可信 `semantics.resolve_help` 计算，不再信任可篡改的 corrections；`help_hits` 也取可信语义。`verify` 逐项核对 64 条 `help_secondary` 的 `add.links`、alias_add、release_alias 与反向集合。仅把 `corr.help.417.add.links` 改成 `["fn.SUM"]` 时，verify exit1 并报 `correction corr.help.417 links`；`fn.SUM` 的 `w01.help_secondary=[]`，`help 417` 仍只含 `fn.COUNT`，ABS 正常。
5. **保留原 9 例并新增**：漏别名、错绑别名、函数文档误升行为、HELP 417 链接、HELP 81 links/node/evidence、同名误绑 120、排除页混入行为，加 `secondary`、`excluded_version`、`excluded_source`；共 **12/12** 拒绝，ABS 对照正常。

## 用法

```sh
python3 -B breadth-work/w01r2/tools/lookup_w01.py --help-topic 81
python3 -B breadth-work/w01r2/tools/lookup_w01.py --section 15.1.20.10 --full
python3 -B breadth-work/w01r2/tools/lookup_w01.py --section 'INVISIBLE COLUMNS' --full
python3 -B breadth-work/w01r2/tools/lookup_w01.py --id excluded.15.1.20.10
python3 -B breadth-work/w01r2/tools/lookup_w01.py --id fn.SUM
python3 -B breadth-work/w01r2/tools/lookup_w01.py 'COUNT DISTINCT'
python3 -B breadth-work/w01r2/tools/verify_w01.py
python3 -B breadth-work/w01r2/tools/negative_w01.py
```

分层不变：8.0 系列手册（8.0.46）；8.0.22 HELP（2020-09-04，早于 GA）；386 函数 `prepare_only`；R6 行为仅保留原 `behavior`+`proof_scope`，W01R2 不升格。
