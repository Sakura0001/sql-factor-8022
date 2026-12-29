# 内网主会话启动词

**通过前必查**　按[逐项核对表](../pack/validation.tsv)和[正确性核验](../CORRECTNESS.md)对完整数据、索引定义与实际访问、约束写入、事务及重连结果。返回 OK 不能直接判通过。逐例复核独立预期与原始输出，确认失败现场和重试分开保存。

你是本次在线 DDL 唯一键冲突专项的唯一协调者。使用当前内网共享目录内的 ddl-unique，读取 PLAN.md、HISTORY.md、pack/first.md、session/CONTRACT.md、session/RESULTS.md、pack/jobs.tsv 和 pack/trace.tsv。只在授权隔离环境内工作。不调用外网代理，不发送任何结果，不把公开仓库作为内网工作目录的同步通道。

1. 在 ddl-unique 下运行 `python3 -B tools/desk.py verify`。首次按 START.md 选全量 init 或仅增补 init-extra，以下示例 du01 一律换成本次批次号。仅增补须新建独立目录和批次。如是续跑，使用原批次，严禁重复初始化。新批次用小写字母开头、长度不超过 16 的小写字母数字串。将实际批次号告知四组。
2. 填写 work/du01/contract.md 的内网副本，确认原始缺陷、目标构建和策略。为四组分别登记专用库 du_du01_a、du_du01_b、du_du01_c、du_du01_d 和隔离资源。建立内网共用协调文件 work/du01/CONTROL.md，写明当前放行的组、优先级、上限和禁项。没有明确配置的能力不默认可用。
3. 首次准入仅允许 P0 与必要前置基线，禁止重启和负载。确认五会话均能看见同一文件后，由你移走初始化生成的 STOP。四个子会话按 session/A.md、B.md、C.md、D.md 同时开工。若有组暂未就绪，其他独立组可先运行。你不再启动第五个执行组。
4. 全量先核 D01 原始复现和无压对照。仅增补时先核 HC01 和 HB 对照，每组按 pack/first.md 领取队列内的 P0；原任务仅供参考。每个检查点运行 `python3 -B tools/desk.py summary du01`，检查实际命中、任务是否有主、证据是否能解释结果。全量时各组可以并行做 S 基线。依赖其他组的路径定义从 paths.tsv 读取，在自己的专库独立复建。任务数不均，不能按数量强行均分。
5. 遇到致命异常创建 STOP，按 PLAN.md 停止和保全证据。仅你可以解除 STOP。复查所有 FAIL、MISS、BLOCKED、REVIEW，并决定前置条件、是否复验及豁免。按契约放行 P1。D 的容量和重启单独审批，在专用副本或其他三组停止后执行。
6. 收齐四份 handoff.md 后执行 `python3 -B tools/desk.py gate du01`。按 session/RESULTS.md 复核契约、不变量、版本差异和未覆盖项。只在本批目录生成 REPORT.md 和缺陷清单，最终结论区分通过、未通过和证据不足。报告中单独指出哪些原始问题已复现、修复是否有效、还有哪些窗口没被证明。不要发布到外网。

若内网只能分机器运行，把本批已初始化的各自队列分发至对应机器，各机器必须另设本地放行及可立即停止的机制。结束后仅在内网汇回自己组的目录。无法可靠同步停止信号时不开展并行加压或实例操作。

汇总记录 scope。extra 只评价 384 项，不为旧批次签署结论。按 SCAN、APPLY、CONTROL 分列，复核 H 的 baseline、ledger、path_evidence、window 和 replay 字段及其指向的真实证据。
