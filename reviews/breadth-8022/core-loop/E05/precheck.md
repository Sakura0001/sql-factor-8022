# E05 · MySQL 8.0.22 空间参考系 DDL 文档预检

仅准备，派工以 dispatch.json 为准。两个 W00 主题 CREATE SPATIAL REFERENCE SYSTEM 7 分支、DROP SPATIAL REFERENCE SYSTEM 4 分支。按[计划](../PLAN.md)和[步骤表](step-map.jsonl)保留 3 behavior、8 observed。6 个运行 111 条关联，101 条未绑定，5 项含行集、3 项纯错误、2 项仅成功。criterion.expect_errno 和 criterion.expect_rows 可能同时存在，不能省略任一项。scope 写原运行完整相对路径、连接和步骤，next_check 只列独立文档设计，不粘历史列表。B 与 R2/ddl 下有同名文件，严禁按文件名或序号混用。

本轮不运行 SQL、数据库、文件或受限操作。SRS 对象属于实例，本轮只讨论独立一次性空环境下的文档设计。既有 SRID、内置定义、保留区间及历史中的 4120、4326 等操作只保留历史范围，不能给删除或覆盖现存对象的新操作。任何新设计只针对假设已核实空闲且非保留的自建 SRID，若已占用就停组。权限仅列前提，不改权限或全局设置。不要把清理测试库视为已清理 SRS。

1. CREATE B1/B2。给完整自编示例 WKT 和可核元数据，区分 SQL 形式、对象名称、WKT 内部名称及定义规范化。B/create-spatial-reference-system #9、11 分别只绑 test srs 100000 和 replaced srs。重名 3712 与 IF NOT EXISTS 的警告单列，核原定义不变。每组显式初态，只有操作本组已建对象时才可写替换对照。
2. CREATE B3。核 R2/ddl/create-spatial-reference-system #6–12 的具体 WKT、几何列引用及变化。#6 成功，#7 不同定义 3716，#8、9 同时绑成功码和 SRS 名称、列引用。#10 另一个 ID 100004，#11 核名称，#12 对 100001 的删除 3716。不能将已引用列的名称变更与定义变更混为一谈。独立设计只改变一个属性，明确失败后定义、列和既有行值。
3. CREATE B4–B7。区分 SRID 数值、语法、保留区间和已占用状态。B #18 只绑缺 NAME 的 3708，不能套给其它属性。按实际输入区分长度单位、非法定义、重复和缺失。补几何列读写、匹配与不匹配 SRID 的独立读回。边界长字符串可用严格可复核的生成规则描述，勿把伪 SQL 写为有效语句。
4. DROP 四分支均为观察。C/drop-srs-custom #7–12 已有引用时普通与 IF EXISTS 均观察 3716，解除依赖后删除和专属 ID 计数另列。C/drop-srs-column-dependency #3–9 的 4120 与自建组分开。C/drop-spatial-reference-system 的 0、保留 ID、越界、缺失、字符串、IF EXISTS 和警告只按历史记录。区分 ST_SPATIAL_REFERENCE_SYSTEMS 与 ST_GEOMETRY_COLUMNS 的真实列名。README 给跨主题生命周期、列引用与几何类型、诊断时点三组联查。每组只清理假设新建的依赖表与对象，禁止新设计删除历史或既有 SRID。最后写交接。
