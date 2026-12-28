# E25R2 · MySQL 8.0.22 引擎查询独立修正

本批由 Codex 在单独目录完成，基于第 114 轮 E25。因桌面多次阻塞，原 E25R1 消息未发出，不计作 DeepSeek 轮次。旧稿与冻结证据未改。以下验收仅覆盖文档与既有记录。

## 五项复核

1. [系统表字段](https://dev.mysql.com/doc/refman/8.0/en/information-schema-engines-table.html)含 COMMENT。G1 #15 和 #16 各有 9 行、六列。先查重，按 ENGINE 比较完整元组且忽略行序。#20 明确只投影五列。省略 Comment 后，双向键差为空，剩余四字段逐键一致，FEDERATED 的三项能力均为 SQL NULL。没有前后两次历史投影，不能推断期间稳定。
2. [清单语义](https://dev.mysql.com/doc/refman/8.0/en/show-engines.html)与样本分开。B3 仍为零引用候选。新设计以当前清单生成各状态键集和数量，分别检查空集和单行计数零。[合成输入检查](../E25R1/inventory_checks.log)覆盖数量增减、DISABLED、重复键、NULL 和等长不同注释等条件，仅说明比较逻辑。
3. [单引擎语句](https://dev.mysql.com/doc/refman/8.0/en/show-engine.html)要求已有 PROCESS。R4 #9/#13 的空字符串、#14 及五次 MUTEX 成功零行、#12 的 243 行各自限定于样本。非空 MUTEX 也按三列检查。NDB 可用或状态未明确时不使用未知引擎负例。调用历史的 1227 与直接语句前提分开。
4. 统一 STORAGE 写法。普通形式 #17–19 的 1064 不覆盖 STORAGE 过滤候选。R4 的四个 1064、两个运行各一条 1286 和三个调用 1227 分别核对。未引用状态正文、身份或配置值。
5. 七分支的缺口独立列示。六组只读设计共 61 对待测语句与即时诊断，含条件跳过项，逐组核版本、正对照和清单前后差异。ENGINE B4 无新操作。新增设计未执行。

[结构与冻结](check.log)通过，2 主题、7 分支、6 文件、8 链接，1394 项原始冻结未变。[历史](audit.log)逐步核 35 个引用，6 observed、1 candidate，无绑定。[静态设计](design.log)通过。仍缺 DISABLED、非空 MUTEX、可用 NDB 和 STORAGE 过滤的新实测。通过文档内容检查，阅读版接入另验。

## 阅读版验收通过

[离线回归](verification.log)通过。两主题七分支已接入，420 条本批关联链接、全局 443 个 core 本地链接、旧 79 主题与 645 分支、20 个 CLI 及 20 个网页对照、1043 个网页条目、1394 个冻结项通过。两次构建清单一致，原 136 个已审主题保留。[覆盖快照](coverage-after.json)共 138/221 主题、970/1381 分支，待复核 83 主题、411 分支。统计口径为 core_review 及逐分支等级和判据对账。顶层 status 仍为历史概览分级。

重验可运行本目录 regression.py、E25R1/overview_guard.py --strict、E25R1/reconcile.py 和 E25R1/inventory_checks.py。若后续无其他变更，先核 installed.sha256 再用 before 目录中的 build.py 与 extension_review.py 恢复旧生成器，将新增 engine_cases.py 与 core/e25r2 移至独立备份，重建后核 before.sha256。若已有后续批次则只撤销本批注册和新增文件，保留后来变更。
