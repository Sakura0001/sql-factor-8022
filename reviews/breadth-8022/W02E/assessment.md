# 第 32 轮 W02E 文档审阅

2026-12-17 17:35 已在原会话交接。按文档阶段接收，继续 W02F。未执行 SQL。[交接](../../../breadth-work/handoff/w02e.md)与 29 份文件摘要见 received.sha256、source.sha256。

核对 27 个唯一 ID、18 个既有主题路径、9 个交叉专题、118 个相对链接，均可读。nodes 已统一为数组，节点可在本机 sections.jsonl 定位。专题原文在 dml 子目录，分类应读 DDL 专题。交叉页不增加语句总数。

## 阅读版须纠正的具体问题

- W02E-INDEXES 对照 1 和 W02E-PARTITIONING 对照 1 声明表已存在后又 CREATE 同名表。每种创建方式改用独立空库。索引对照 2 将 TEXT 列 v 直接用于普通复合索引，改为 v(16)，原写法仅作负例。[索引前缀](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)按字符串类型区分字符数与字节数。按 [17.12.1](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html)，普通 InnoDB 二级索引增加或删除不能把 INSTANT 当支持项。
- RANGE 的 MAXVALUE 可选，未覆盖值需单测。W02E-FOREIGN-KEYS 对照 2 已声明 child 存在又建表，未插入关联行就删除父行，无法区分 CASCADE 和 SET NULL。应显式建父子表、插入匹配键、命名约束，分别观察子行。
- W02E-VIEWS 对照 2 适合保留。原文对 LOCAL 的概括漏了底层视图自己带检查选项的情况。补 [27.5.3 可更新性](https://dev.mysql.com/doc/refman/8.0/en/view-updatability.html) 与 [27.5.4 逐层检查](https://dev.mysql.com/doc/refman/8.0/en/view-check-option.html)，另测底层具备检查选项的路径。
- NDB 检查时机、分区交换全套前提、引擎与页大小限制、视图实际执行计划、锁及错误码仍待查。原稿保留，优先取阅读版。后续对照应避免预建待创建对象，确保对照数据实际命中条件，显式标明负例。

## 已接入阅读版

阅读版采用[九组重写的专题对照](../../../docs/sql-8022/ddl-scenarios.md)，保留原件。已在 CREATE VIEW 和 ALTER VIEW 阅读页修订 LOCAL 的检查范围。[模型索引](../../../docs/sql-8022/index.jsonl)通过 ddl_context 数组关联 20 个入口，共 28 条关联。18 个原主题外，临时表还关联 CREATE TABLE LIKE 和 CREATE TABLE SELECT。专题按 ID 去重，仍为 106 个原主题。

检查通过。416 个相对链接及场景锚点可读。保留 431 条 DDL 增补、42 个 DML 例子入口、25 组查询对照及 17 个事务入口。重新执行 `python3 -B docs/sql-8022/build.py` 后 reading.sha256 一致，原件摘要未变，冻结基线 1394/1394 未变。回退可去除 build.py 中 ddl_topics 导入与 ddl_context 收集、渲染和索引项后重建，保留原件及视图语义修正。

第 33 轮 W02F 在 17:52 已确认发出。交接时检查本轮要求的 115 个 ID 与现有 106 个 ID 的并集、重复与缺口。仍按文档阶段简评后推进 W03。
