# 第 26 轮 W02A 独立复核

**暂不通过。下一轮只做 W02AR1，保留可用成果，先修错误和遗漏。** 尚不能把 411 条记录作为 8.0.22 DDL 全量语法。没有运行 SQL，以下语法对照来自本机官方手册与目标版 HELP。

## 已核实

- 原会话第 26 轮完成，[交接和包](received.sha256)与[源文件摘要](source.sha256)已核实。先看工具再解包到临时项目，24 个文件同源，内置 23 条校验通过，未见官方原件或 HELP 正文。清空临时副本 data 再运行 build_w02a.py，退出 0，与解包原数据 diff 0。[verify](verify.json) 与 [negative](negative.json) 均退出 0，原 5 项反例按预期拒绝。W00、旧交接与包、W01R1/R2 清单通过，R6 冻结 1,394/1,394 无变化。
- check_scope.py 与 scope.json diff 0。[独立检查](review26.py)在包副本及重建副本逐一比对，47 主题名称、ID、别名共 120 条入口均找到目标，76 节点和 411 分支 ID 均能回查。函数两义的主语法定位已区分。详见 [实际结果](independent.json)。failures 只记名称入口漏项。
- 复现需在临时根复制 breadth-8022、breadth-work/w01r2、reviews/breadth-8022/tasks.jsonl 和 W01R2/source.sha256。解包至 breadth-work/w02a 并复制为同级 package。只在前者重建，执行 python3 -B reviews/breadth-8022/W02A/review26.py <临时根>。脚本按本版路径取证，后续版本请另建自验。

## W02AR1 必修

### 1. 纠正被标为 supported 的错误

- HELP 497 的 DEFINER 在 ALTER 与 EVENT 之间。修 ALTER-EVENT#definer 的位置。HELP 498、501 的 characteristic 不含 [NOT] DETERMINISTIC，修 ALTER-FUNCTION、ALTER-PROCEDURE 的 deterministic 分支及摘要，保留 CREATE 的合法场景。HELP 508 区分创建事件权限、调度执行条件，不能笼统要求建事件必须开启调度器。
- ALTER-TABLE#validation 目前模板是单独的 ALTER TABLE t WITH VALIDATION，且解释成外键/CHECK。按 15.1.9.2 改为虚拟生成列 ADD、CHANGE、MODIFY 的上下文，另列分区交换验证，分开 CHECK 的 ENFORCED。按 15.1.9 明确 INSTANT 仅允许默认锁这一约束。核对其他组合。
- 对照 HELP 517 和 create-tablespace。CREATE-TABLESPACE#engine 用 ENGINE=NDB 缺必需的 USE LOGFILE GROUP。区分 NDB 在 8.0.22 语法中已有但被忽略的 AUTOEXTEND_SIZE 和 8.0.23 起 InnoDB 的实际效果；不要把 CREATE TABLE、CREATE TABLESPACE、ALTER TABLESPACE 全部一刀切。区分被解析但忽略、保留、引擎拒绝、后版本才有、内部专用和待核实。纠正外键 SET DEFAULT、MATCH 与动作的说明。逐项审查其他模板及前提，标明占位符和状态，勿暗示已经执行。

### 2. 从来源核覆盖，补具体语法空白

- build_w02a.py 直接遍历 branches 生成 syntax-choices，411 对 411 是自我复制，无法发现漏项。按本地 HELP 语法段及 Info 主语法、附属定义、相关说明独立枚举备选项，用节点、语法块、路径、位置或摘要标识来源，输出每个选择到具体分支、共享定义、排除、委托或有理由的缺口的映射。允许多对多。手册正文仅本地读取，勿打包。对照 W00 逐项列增量，不能只算行数。
- HELP 515 中 COLUMN_FORMAT、STORAGE、CONNECTION、PASSWORD、LINEAR、SUBPARTITION、MAXVALUE 等按选项查不到对应建表用法。补列定义、表选项、分区和子分区的语法与有效范围，区分手册的内部 START TRANSACTION。HELP 497/508 的 DISABLE ON SLAVE、HELP 503 的操作选项、外键两个动作方向及各选值也要能查到。不能把本节已有语法委托给未来章节。允许只引用底层类型详情、查询语义和引擎内部实现。对其余主题作相同来源审查。
- 本版 411 项中 conflicts 和 order 全空，default 仅 1 项有值，355 项使用泛化权限提示。按实际语法填可核实的互斥、先后、重复、默认、依赖及环境条件，缺资料明确未知，避免编造。优先 LIKE 与查询建表、IGNORE 与 REPLACE、临时表/外键、虚拟与存储列、分区、算法与锁、触发器顺序。用共享定义控制规模。
- 按语句一次展开应能取到子主题的具体写法。当前 --statement 'CREATE TABLE' 返回 52 项且 children=[]，外键动作、生成列、CHECK 等只留 ID。增加明确的递归展开入口，限定语法子关系，去重、防环、保留来源路径及排除状态；同样处理 ALTER TABLE 和分区，不把普通参考项当子语法。

### 3. 查询要精确

- 章节匹配只用相等或编号加点的后代。--section 15.1.2 实返 23 个节点，混入 15.1.20 至 15.1.29。另有 15.1.1、15.1.3 和 15.1.20.1 三处。--section 15.1.20.10 --full 和 --node invisible-columns 的嵌套结果含 85 个 supported。章节与节点仅返回命中分支，其他关系只放明确关联 ID。导航节点 create-function 不能作为可执行分支的直接来源。核 atomic-ddl、alter-table-generated-columns 的 5 条反向漏挂或明确关联角色。
- --status version_excluded 混入 136 个 supported，--environment ndb 混入 116 个非 ndb 分支，--version 8.0.29 单用退出 2。统一对实际分支取过滤交集后重算条数，简版和完整模式一致，组合参数不能被静默忽略。--name CREA 误中 16 个主题，精确模式与 --search 分离。选项查找支持值、同义写法和所属对象，不以说明文字的子串冒充语法。

### 4. 复验

- 保留 5 个负例，另独立复现 independent.json 的 negatives。仅在副本逐次改 CREATE-TABLE#as-select 的模板为 SELECT 1，互斥为不存在 ID，依赖改到真实但无关的 DROP VIEW，来源与 choice 一并改成 create-view，四次校验均错误退出 0。verify_w02a.py 的冲突检查被 if False 禁用。修正并做同数量的漏项替换，验证原始来源覆盖、正反关系及模板语义，保留无关对照。校验不依赖固定 411 或固定 14。
- 新版附实际查询断言和复建日志，按前述各点列已做和剩余缺口。只新增 breadth-work/w02ar1/、breadth-work/handoff/w02ar1.md 和 breadth-work/releases/mysql-8022-wide-w02ar1.zip。沿用 W02A/README.md 的只读边界，禁止提交推送、运行数据库、打包官方正文或启动下一批。完成或阻塞后原会话交接并停下。
