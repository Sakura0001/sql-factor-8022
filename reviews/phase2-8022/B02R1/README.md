# B02R1 独立复核 · 实测保留，返修离线检索

2026-12-17 上海时间。第 16 轮 [交接](../../../phase2-work/handoff/p2-b02r1.md) · [预览包](../../../phase2-work/releases/mysql-8022-p2-b02r1.zip) · [两份 SHA-256](digests.txt) · [上轮问题](../B02/README.md) · [下一轮独立验收脚本](check_routes.py)

**原四类漏检已修复。暂不放行的首要原因是新加的 6 个事实 ID 全部无法精确反查。** 模型从结果卡复制 ID 可能把未命中误判为没有实测。14 张卡均有双跑依据，不需重跑数据库。只做 B02R2 离线修正。主线暂计 40/102，B01 已通过 27/55，B03 仍待派。R6 保持原位。

## 可复现问题及通过标准

在新解出的 sprint8022 中执行以下命令。

```sh
python3 -B lookup.py --phase2 P2-F-HEX.internal-zero --proof
python3 -B lookup.py --phase2 P2-F-HEX.internal-zero --citation behavior --proof
python3 -B lookup.py --phase2 F-HEX --proof
python3 -B "/Users/yuyu/Documents/ChatGPT/sql因子/reviews/phase2-8022/B02R1/check_routes.py"
```

前两条的 count 均为 0，第三条能在父记录下看到该事实和两次实测。第四条枚举记录和绑定逐 ID 做普通查询与行为过滤。详见 [全量查询和失败清单](roundtrip.json) 及 [临时修复试验](trial.json)。

| 未命中的精确 ID | 原始增量步骤 |
|---|---|
| P2-F-HEX.internal-zero | #5 |
| P2-F-CONCAT.plain-text-probe | #6 |
| P2-F-COALESCE.raw-values | #7 |
| P2-F-IFNULL.direct | #8–10 |
| P2-F-ROUND.raw-values | #16 |
| P2-F-DATE_ADD.materialized-types | #11–15 |

**根因与小改法。** build_b02r1_data.py 第 198 行替换 facts 后沿用了旧 aliases。phase2.py 的 phase2_items 在第 1077 行按名称和别名精确匹配。建议构建时从最终 facts 派生 ID，保留已有别名并按顺序去重。[试验脚本](alias_trial.py) 只在一次性副本加入缺失的 6 个别名，174 个 ID、348 次查询全部符合预期。未改提交物。不要靠模糊搜索、父卡回退或硬编码 6 个特例通过验收。新版用 check_routes.py 直接验证，正常包应退出 0 且 errors 为空，模拟丢失映射应报对应 ID。保留观察和冲突的引用限制。

## 证据和旧问题复验

- [档案核查](independent.json) 将 199 例、87 个 claim 的 460 步对回原件，无差异。全部 16 次运行 586 步核对了版本、构建、SQL、错误码、结果、两侧警告及步骤标签。87 个 claim 中 78 条可引用，6 条仅供定位来源、2 条冲突、1 条观察。174 条事实中包内声明 154 条可引用，20 条受限。旧 168 个 ID 能直达，新 6 个仅通过父卡查验。
- [新旧判据](criteria.json) 逐条核了 53 项、6 次运行。B02 的函数 76 步和 C00 的 97 步两组原件完整复用。新增 16 步分别由 probe-20261216T194516Z-a4723f 和 probe-20261216T194522Z-7a90a4 执行。增量规格带预期，原件修改时间为 03:45:15，早于两次运行标记。后续按规格提取逐事实判据，检查了实际引用和已有告警。时间戳仅作为先后顺序的辅助信息。本轮未另起数据库。
- [四类独立破坏测试](mutations.json) 改 #70、删 #23 诊断、改 #4、同改规格与双跑 #59 的期望和结果，目标事实均降级，behavior 不返回，反查、审计、新专项均退出 1，P2-C00.binary 保持有效。核查了提交的 11 项新反例记录。其 expected 注入未同步写运行内 expect_rows，本次复核特意一并改动，仍命中独立判据。
- [同卡过滤边界](mutations.json) 中 expected 破坏 COUNT.total 后，COUNT.group 普通查询的事实仍为真，但 behavior 按整卡过滤也返回空。保留这一保守边界并在指南说明。后续如实现按事实粒度过滤，必须排除同卡失效事实。
- [老反例复验](legacy.json) 缺 run-b、错误版本、错排序规则均拦截。B02 原负例脚本第 33 行把第一个步骤改为 1，新增共享前置后原本就是 1，故外层退出 1，实为未注入。临时将专项指向新版、错误绑定从末位 #5 改 #6 后，[真实错绑](binding.json) 已被三项校验拦截。新版修正该测试，注入前后先断言不同，防止旧脚本误导。
- [逐卡复核](cards.json) 14 项按卡号和名称可查。[旧证据复验](evidence.json) 与 B02 完全一致，Q01–10 保留。Q13–15、Q19 只核本批主题记录，按题号直接检索为空，组合和 G2 仍待 B03，未计通过。

## 逐卡处理

| 卡 | 证据复核和需改的表述 |
|---|---|
| HEX | 新 #5 足以证明 410042 中间的 00。旧 binary-edge #5–6 只含末尾或独立的 00，改为尾零、尾空格、空串及 NULL，内部零仅由 internal-zero 承担。 |
| CONCAT | 两端读数吻合。plain-text-probe 只引纯文本 #6，二进制端明确指向 binary-type 的 #12。 |
| TRIM | #20 已还原 CONCAT 包装，默认签名与列关联已修正。 |
| CAST | #23 诊断 1292 在普通检索与验证中都受判据约束。 |
| COALESCE | 旧 #28、增量 #7 已分清外层转换与原值，保留未测元数据边界。 |
| IFNULL | 两表同结构、同种子及同 fallback，直接查询使用 b02e.t_ifnull_direct，物化输入为 b02f.t_ifnull。改掉“同一源表”。持久化读回 #37 是 CONCAT 包装，方括号不属于列存值。 |
| ROUND | #39 和增量 #16 能区分外层转换与直接查询，保留本构建和客户端表示限定。 |
| DATE_ADD | 字符串、真实列和增量 #11–15 物化 DATA_TYPE 证据已分开。 |
| JSON_EXTRACT | 无关 VARCHAR 关联已移除，空值判别和多路径边界保留。 |
| COUNT | #57–58 已为读回共享。总数 5/3/2 能识别规格与两次结果同时改错。 |
| SUM | #68 仍写“SUM 与 COUNT 忽略 NULL”。明确 COUNT(*) 计全部行，COUNT(n) 计 n 非空行，各 SUM 仅针对所测表达式。A 组 3 与 2 即为区别。 |
| ROW_NUMBER | #69–70 已绑定，#73 外层完整排序键与不变量符合原 SQL。 |
| RANK | #69–70 已绑定，两窗口键及全局对照分开，手册定位已修。 |
| C00 | 8/272 规则，逐一比对 R4 #20、清单 ID、PAD、sortlen、比较、分组、排序。三种 1366 与成功输入、binary 原始字节分列。 |

## B02R2 交付

只写 phase2-work 新版目录。同步修正事实、绑定、结果和受影响的说明。允许复用未变卡、数据库证据和无关旧测试，列路径、摘要与未复跑项。新版应在项目外干净解压复核 ID 路由、14 卡、引用过滤、反查、审计、专项及相关新旧负例。交接提供新旧差异、真实退出码、SHA-256 与回退路径。不要启动 B03、G2、C 或后备。

## 复核产物

[原包 ID 验收](routes.json) 退出 1，348 次查询中 12 次失败，均为上表 6 个 ID 的两个查询模式。临时修复副本退出 0。ZIP 1,347 个文件全部与候选逐字节一致，相比 B02 新增 10、变动 13、移除旧专项输出 2。核对保留清单 588 项，动态进度页以 [本轮快照](progress-before.md) 比对。[本批文件清单](b02r1-pinned.txt) 固定 46 个文件。按提交的 104 条命令日志在临时目录[重建结果卡](card-rebuild.log)，14 张逐份相同。

在项目根执行 `python3 -B reviews/phase2-8022/B02R1/verify_review.py` 可只读核对摘要、原件和复核结果。验收脚本 check_routes.py 独立可运行，仅向标准输出写入结果。其他复核脚本将产物写入脚本所在目录，勿从下轮写回本轮目录。

独立解压 [32 次回归调用](offline.json) 均退出 0，包括 [R6 七个示例](r6-examples.json)、原 23 项和第二阶段 8 项。另行执行的 ID 精确反查和旧错绑测试结果如上。R6 冻结清单 1,394/1,394 不变。
