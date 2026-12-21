# MySQL 8.0.22 · 广度优先

2026-12-17 用户明确先完成广度，后处理深度。R6 保持原样。第二阶段 A 13 卡、B 41 卡已通过，第 19 轮 B03R1 保留待验，未通过 G2，不继续 C。当前入口为 [W00 本地查询库](../../breadth-8022/README.md)，[实测检索检查](w00-verify.json)与[渲染检查](w00-ui.log)。本目录只由审查方写，DeepSeek 仅写 breadth-work/ 下各轮新增版本。禁止把本地官方原件、生成的原文副本、包含原文的查询结果或外部凭据打入发布包，参考来源及定位可以记录。无须安装服务、操作数据库或并发执行 SQL。

## 先后顺序

**最新安排以[文档优先工作顺序](docs-first.md)为准。** 以下保留基础范围和后续完整验收目标。先读 [SQL 主题初稿](../../docs/sql-8022/README.md)，再补缺。

1. W01 先做完整目录对账，所有类别可直接定位条款。见 [W01 任务](W01.md)。本次直接从 W00 开始，无须等待深度 G2。
2. W02 按 [工作清单](tasks.jsonl) 逐个补语句语法树的子用法、选项、依赖、互斥、同义名、版本差异。覆盖 221 个主题与 15 章全部下级节点。按 DDL、DML、其他语句顺序，按依赖分批。不要只换入口名称。
3. W03 按 386 个公开函数名逐个补可查签名、参数、可省略位置、语法特例、返回值说明、限制和别名来源，另核运算符与环境依赖。对齐 14 章。保持所有预编译与行为实测分层。
4. W04 逐一核 37 个类型及别名，补取值、单位、边界、存储、默认值、NULL、转换、模式、字符集、排序规则、索引、外键、生成列及 DDL/DML 相关注意点。对齐 13 章。无资料的维度明确未确认或不适用及理由。
5. W05 全量验收和落地。复跑 W00 原检索、逐名逐别名、按小节查询及全文，核手册差异表、实测引用、未知、冲突和版本排除。例题以外至少各查 5 个语句、类型、函数，必须能经 CLI 及简易界面找到具体写法、条件、来源、版本和缺口。发布本地离线可用版本、模型说明和可还原清单。原件仅留本机。完成并复核通过后恢复深度，从 B03R1 的实际交接继续，避免重新执行无关任务。

每轮查原会话、源文件和实际日志。独立报告与派工去重记录写 reviews/breadth-8022/<轮次>/。未完成不假定通过。若 W01 还未发，原会话第 19 轮结束并空闲后，按 [首轮待发文字](W01/message.txt) 和最新交接哈希派工。若已有 prepared 先核对界面是否已发送，不能重复。

## 当前进度

2026-12-17 11:52 第 23 轮已在原会话[恢复 W01](W01/dispatch.json)。第 20、21 轮已停止，第 22 轮另行完成 GitHub 工作。请勿重发旧指令或推送新文件。下一步等待并独立审查 breadth-work/handoff/w01.md 与 breadth-work/releases/mysql-8022-wide-w01.zip。B03R1 的[交接及 ZIP 摘要](W01/previous.sha256)已核对，G2 仍待独立验收。

2026-12-17 第 23 轮 [W01 暂不通过](W01/assessment.md)，[独立复核结果](W01/independent.json)。同名错绑、6 个旧节点、版本排除页混入无关行为与校验漏检。[第 24 轮 W01R1 已派](W01R1/dispatch.json)，等待 breadth-work/handoff/w01r1.md 与 breadth-work/releases/mysql-8022-wide-w01r1.zip。禁止重派。W02 待验收通过后再启动。

2026-12-17 第 24 轮连接中断，已复核磁盘交接。[W01R1 暂不通过](W01R1/assessment.md)。同名与旧节点已修复。工作目录和包有 6 个文件不一致，发行说明定位、排除页版本来源和次级映射校验仍待修正。[第 25 轮 W01R2 已发送并执行](W01R2/dispatch.json)，等待 breadth-work/handoff/w01r2.md 及 breadth-work/releases/mysql-8022-wide-w01r2.zip。禁止重复派工，不提前开 W02。

2026-12-17 [第 25 轮 W01R2 目录验收通过](W01R2/assessment.md)。[第 26 轮 W02A 已派](W02A/dispatch.json)，只做 [47 个 DDL 主题及子用法](W02A/README.md)。等待 breadth-work/handoff/w02a.md 和 breadth-work/releases/mysql-8022-wide-w02a.zip，不重复派工。复核时重跑 W02A/check_scope.py 并与 scope.json 对照，结合实际条款与子用法检索验收。通过再推进 W02 的 DML。

2026-12-17 [第 26 轮 W02A 暂不通过](W02A/assessment.md)。47 主题、411 分支可定位，但有模板错误、语法漏项、关系缺失、过滤串入和 4 项校验漏检。[第 27 轮 W02AR1 已发送](W02AR1/dispatch.json)，等待 breadth-work/handoff/w02ar1.md 与 breadth-work/releases/mysql-8022-wide-w02ar1.zip。不要重派。对照 W02A/independent.json、check_scope.py 和本机 HELP/Info 实查后才推进 DML。

2026-12-17 [第 27 轮 W02AR1 暂不通过](W02AR1/assessment.md)。431 分支可查，但来源选择只关联 19/47 主题，递归过滤串入、模板和引擎限制错误、4 项新反例漏检。[第 28 轮 W02AR2 已发送](W02AR2/dispatch.json)，等待 breadth-work/handoff/w02ar2.md 与 breadth-work/releases/mysql-8022-wide-w02ar2.zip。不要重派。复核参照 W02A/check_scope.py、W02AR1/review27.py 和本机 HELP/Info，DDL 通过再派 DML。

2026-12-17 用户调整为文档优先。第 28 轮已派，结束后简评并推进 W02B DML，随后 W02C SELECT 与子查询、W02D 事务与锁、W02E 索引分区外键视图等专题。验证后置，不等全量验收。见 [新安排](docs-first.md)。

2026-12-17 [知识文档初稿](../../docs/sql-8022/README.md)已有 106 个主题、601 条选项、799 个旧用例入口，另按状态列出 W02AR2 工作稿 431 条写法与限制。已对照主题 ID、DDL 分支定位和本地文档链接。见 [跨语句场景](../../docs/sql-8022/scenarios.md) 与 [模型索引](../../docs/sql-8022/index.jsonl)。未重跑数据库。第 28 轮仍待正式交接，下一批按 docs-first.md 直接补 DML。

2026-12-17 [第 28 轮 W02AR2 文档简评](W02AR2/assessment.md)。DDL 47 主题 431 条写法与限制已收录，交接摘要与知识文档相符，完整验证后置。[第 29 轮 W02B DML 已发送](W02B/dispatch.json)，等待 breadth-work/handoff/w02b.md、breadth-work/w02b/README.md、主题文档和 index.jsonl，无需 ZIP。不要重派。下一轮简评后继续 W02C SELECT 与子查询。

2026-12-17 [第 29 轮 W02B 文档简评](W02B/assessment.md)。42 个 DML 主题已加入写法对照，阅读版修正多表分区、冲突更新行别名版本和同表读取等说明，原增补保留。[第 30 轮 W02C SELECT 与子查询已发送](W02C/dispatch.json)，等待 breadth-work/handoff/w02c.md、breadth-work/w02c/README.md、主题文档和 index.jsonl。不重派。下一轮简评后继续 W02D 事务与锁。

2026-12-17 [第 30 轮 W02C 文档简评](W02C/assessment.md)。25 个查询主题与 1 个交叉页已收，来源章节和部分对照需修订。[第 31 轮 W02D 事务与锁已发送](W02D/dispatch.json)，等待 breadth-work/handoff/w02d.md 和 breadth-work/w02d/ 下的主题文档与 index.jsonl。不重派。下一轮简评后继续 W02E 索引、分区、外键、视图等。

2026-12-17 阅读版已按 W02C 原 25 个主题各收录 1 组查询对照，并接入同表写入专题。见 [query_pair 与 crosscut_path](../../docs/sql-8022/index.jsonl) 和[复核记录](W02C/assessment.md)。第 31 轮 W02D 已派，仍在运行，不重发。

2026-12-17 [第 31 轮 W02D 文档简评](W02D/assessment.md)。17 个事务与锁主题和 5 个交叉页已收。[第 32 轮 W02E 已发送](W02E/dispatch.json)，等待 breadth-work/handoff/w02e.md 与 breadth-work/w02e/ 下的主题文档与 index.jsonl。不重派。下轮简评后继续 W02F 其他语句。

2026-12-17 [第 32 轮 W02E 文档简评](W02E/assessment.md)。18 个原主题和 9 个交叉专题已收。[第 33 轮 W02F 已发送](W02F/dispatch.json)，等待 breadth-work/handoff/w02f.md 和 breadth-work/w02f/。余下 115 个语句主题，不重派。下轮简评后按 docs-first.md 继续 W03 函数与别名。

2026-12-17 [DDL 专题阅读版](../../docs/sql-8022/ddl-scenarios.md)已接入 20 个语句入口，包括 18 个 W02E 对应主题及 2 个临时表相关入口，按 ddl_context 取 9 个专题。第 33 轮已派，不重复发送。

2026-12-17 18:20 [第 33 轮 W02F 磁盘简评](W02F/assessment.md)已完成。[阅读版](../../docs/sql-8022/README.md)合计 221 个计划语句主题，另有 [386 个函数名称](../../docs/sql-8022/function-names.jsonl)供速查，仅为已有 prepare_only 清单。本次无桌面操作工具，未确认原会话空闲，未派 W03。下次先检查最新 dispatch 与原会话，复核 W02F/received.sha256、source.sha256。若仍是第 33 轮已交接且空闲无草稿，按 docs-first.md 派 W03 函数与别名，不重复派 W02F。派工前记录 prepared，确认后记 sent_confirmed。

2026-12-17 20:30 用户调整优先级：先完成 DDL、DML、DQL 三大类，其他类别往后放，外键与视图包含在内，权限先不做完。见 [新工作顺序](plan-ddl-dml-dql.md) 与 [派工提示词](prompt-ddl-dml-dql.txt)。W03 函数派工已标记 deferred，不得发送（`W03/dispatch.json` 保留 prepared 并加注）。W02F 19:53–19:55 修订尚未复核，现文件与 `W02F/source.sha256`、`W02F/received.sha256` 不符，重派任何批次前须重算摘要。巡检自动化提示词已同步更新。

2026-12-17 20:40 [W02F 19:53–19:55 修订结构复核](W02F/recheck-1955.md)完成，新清单 `W02F/source-1955.sha256`（118 行）。阅读版重建 0 差异，说明 build.py 未渲染 W02F 新增的缺口、权限与风险章节，须先改 statement_notes.py。W03 仍为 deferred。按 [新工作顺序](plan-ddl-dml-dql.md)：DDL → DML → DQL → 事务与锁剩余 → 管理 → 复合语句 → 复制 → 预处理 → 工具 →（权限类最后）→ 函数 → 类型 → W05 → 深度。

2026-12-17 20:45 [D01 DDL 深挖派工](D01/dispatch.json)已 prepared（标记 SQL8022-WIDE-D01-dc28a3853b77），未发送。发送前须确认桌面原会话空闲、无草稿、无新消息，且交付摘要以 `W02F/source-1955.sha256` 为准。派工正文见 [D01/message.txt](D01/message.txt)。后续批次顺序：D01 DDL → D02 DML 写 → D03 DQL 读 → 事务与锁剩余 → 管理 → 复合语句 → 复制 → 预处理 → 工具 → 权限类最后 → 函数 → 类型 → W05 → 深度。

2026-12-21 用户批准按 [核心审查](core-20261221/README.md) 分批派工并循环验收。[当前执行计划](core-loop/PLAN.md) 优先，旧 D01 整批消息停用，W03 继续暂缓。已启动的旧巡检完成阅读版修正即可，不发送旧消息。新调度从 D01a 开始，发前须查 core-loop 下记录和原会话。

2026-12-21 11:45 [阅读版前置修订](reading-1221/README.md)和 [W02F 20:59 交接复核](W02F/recheck-2059.md)完成。89 篇已按 module 区分，9 项仅核实标注范围。桌面只读确认 [D01a](core-loop/D01a/dispatch.json) 在第 45 轮运行，未重发。下一步以 [核心调度](core-loop/STATUS.md) 为准。
