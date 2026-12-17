# T-type-varchar · VARCHAR（string-variable）

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

### 类型概览

- **类型名**：VARCHAR
- **别名/同义词**：VARCHAR、CHARACTER VARYING、NVARCHAR、NATIONAL VARCHAR
- **存储**：{"value": "实际长度 + 长度前缀", "source": "manual"}
- **取值范围**：{"rule": "最多 M 个字符；M 上限 65535 且受行大小限制", "source": "manual"}
- **参数**：[{"name": "M", "meaning": "字符数", "valid": [0, 65535], "default": null}]
- **修饰符**：CHARACTER SET、COLLATE、BINARY、NOT NULL、DEFAULT
- **字符集适用**：True
- **回读表达式**：`b`
- **备注**：保留尾随空格
- **备注**：必须带长度
- **来源**：https://dev.mysql.com/doc/refman/8.0/en/varbinary.html（VARCHAR(M) 保留尾随空格；VARBINARY(M) 不补齐）

### 声明形式（计划中的声明与预期）

| 声明 | 预期 | 归一化/元数据 | 依据 |
|---|---|---|---|
| VARCHAR | reject | — | VARCHAR 必须带长度 |
| VARCHAR(0) | accept | {"data_type": "varchar", "column_type": "varchar(0)", "char_max": 0} |  |
| VARCHAR(255) | accept | {"data_type": "varchar", "column_type": "varchar(255)", "char_max": 255} |  |
| VARCHAR(10) CHARACTER SET latin1 | accept | {"data_type": "varchar", "charset": "latin1"} |  |
| CHARACTER VARYING(10) | accept | {"data_type": "varchar", "column_type": "varchar(10)"} | CHARACTER VARYING 是 VARCHAR 的同义词 |
| NVARCHAR(10) | accept | {"data_type": "varchar", "column_type": "varchar(10)"} | NVARCHAR 是 VARCHAR 的同义词并隐含 utf8mb3 |
| VARCHAR(65535) | reject | — | utf8mb4 下最大字符数为 65535/4=16383，超出报 1074 |
| VARCHAR(65536) | reject | — | M 上限 65535 |

### 对象上下文适用性（计划中的上下文与实测终态）

| 上下文 | 说明 | 预期 | 实测终态 | 实测结果 | 依据 |
|---|---|---|---|---|---|
| generated-virtual-target | 作为 VIRTUAL 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-stored-target | 作为 STORED 生成列的结果类型 | accept | as_expected | success | 手册：生成列的结果类型可以是任意数据类型 |
| generated-source | 作为生成列表达式的来源列 | accept | as_expected | success | 手册：生成列表达式可引用同表的其他列 |
| index-plain | 普通二级索引 | accept | as_expected | success | 手册：该类型可直接作为索引列 |
| index-prefix | 带前缀长度 2 的索引 | accept | as_expected | success | 手册：字符串与 BLOB/TEXT 可使用前缀索引；前缀短于列长时 STATISTICS.SUB_PART 记录该长度 |
| index-unique | 唯一索引 | accept | as_expected | success | 手册：唯一索引同样受前缀长度与类型限制；空间索引不能是唯一索引 |
| default-literal | DEFAULT 字面量 | accept | as_expected | success | 手册：BLOB、TEXT、GEOMETRY、JSON 列不能有字面量默认值；空间类型没有合法字面量 |
| default-expression | DEFAULT (表达式) | either | observed | success | 8.0.13 起支持表达式默认值；本类型是否接受按观察记录 |
| primary-key | 作为主键 | accept | as_expected | success | 手册：主键需要 NOT NULL 且可完整索引；BLOB/TEXT/JSON/空间类型不能作为主键 |
| auto-increment | AUTO_INCREMENT | reject | as_expected | rejected | MySQL 8.0 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，且自增列必须定义为键；浮点自 8.0.17 起弃用（浮点见另一分支） |
| foreign-key | 作为外键列 | accept | as_expected | success | 外键要求两端类型一致且父表有索引。 |
| partition-key | 作为分区键 | accept | as_expected | success | 手册：BLOB/TEXT/JSON/空间类型不能作为分区键；其余类型按观察记录 |
| trigger-new-old | 触发器中读取 NEW.b | accept | as_expected | success | 手册：触发器可通过 NEW/OLD 引用普通列 |
| view-column | 作为视图列 | accept | as_expected | success | 手册：视图列沿用基表列类型 |
| temporary-table | 作为临时表列 | accept | as_expected | success | 手册：临时表支持与普通表相同的列类型 |
| routine-parameter | 作为存储过程参数 | accept | as_expected | success | 手册：存储过程参数可使用任意数据类型 |
| prepare-binding | SQL 级 PREPARE/EXECUTE 绑定 | accept | as_expected | success | 手册：SQL 级预处理可用 USING 绑定用户变量 |

### 取值样本（计划中的输入与预期）

| 样本 | 字面量 | 模式 | 预期结果 | 预期回读 | 依据 |
|---|---|---|---|---|---|
| letter | 'A' | strict | accept | "A" |  |
| empty | '' | strict | accept | "" |  |
| trailing-spaces | 'A   ' | strict | accept | "A   " | 手册：VARCHAR 保留尾随空格 |
| exact | 'ABCD' | strict | accept | "ABCD" |  |
| over-strict | 'ABCDE' | strict | reject（errno 1406） | — |  |
| over-loose | 'ABCDE' | loose | accept | "ABCD" |  |
| multibyte | '中' | strict | accept | "中" |  |
| null | NULL | strict | accept | — |  |

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.T-type-varchar.compare | VARCHAR 比较与排序 | none | 1 | `no-pad-equality` | VARCHAR 的比较与排序 |
| fac.T-type-varchar.context | VARCHAR 对象上下文 | none | 17 | `auto-increment`, `default-expression`, `default-literal`, `foreign-key`, `generated-source`, `generated-stored-target`, `generated-virtual-target`, `index-plain`, `index-prefix`, `index-unique`, `partition-key`, `prepare-binding` … 共 17 个 | VARCHAR 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-varchar.declaration | VARCHAR 声明形式 | none | 8 | `bare`, `char-varying`, `charset-latin1`, `m0`, `m255`, `m65535`, `m65536`, `nvarchar` | VARCHAR 列的声明写法 |
| fac.T-type-varchar.special | VARCHAR 特有行为 | none | 1 | `length-functions` | VARCHAR 的类型特有行为 |
| fac.T-type-varchar.value | VARCHAR 写入值 | char | 8 | `empty`*, `exact`*, `letter`, `multibyte`, `null`*, `over-loose`*, `over-strict`*, `trailing-spaces`* | 写入 VARCHAR 列的单个值 |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-nullability | 列可空性 | none | 2 | `nullable` | 列声明是否带 NOT NULL |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default`, `loose`, `strict` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-varchar.context-auto-increment | 声明 b VARCHAR(4) NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，错误号 1063（Incorrect column specifier for column 'b'）。本结论只覆盖这一条带 PRIMARY KEY 的声明；自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。 | type=VARCHAR；context=AUTO_INCREMENT；declaration=VARCHAR(4) NOT NULL AUTO_INCREMENT PRIMARY KEY；engine=InnoDB ROW_FORMAT=DYNAMIC；errno=1063 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 1 | 支持 1 | `cas.T-type-varchar.context-auto-increment.0028.s01` |
| clm.T-type-varchar.context-default-and-key | VARCHAR 列可使用 DEFAULT 字面量：CREATE TABLE t (b VARCHAR(4) DEFAULT …) 声明被接受。主键、唯一索引、外键与分区键的适用性见各自的独立结论。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=DEFAULT 字面量 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 1 | 支持 1 | `cas.T-type-varchar.context-default-literal.0025.s01` |
| clm.T-type-varchar.context-foreign-key | VARCHAR 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=外键 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 2 | 支持 2 | `cas.T-type-varchar.context-foreign-key.0029.s01`, `cas.T-type-varchar.context-foreign-key.0029.s02` |
| clm.T-type-varchar.context-generated-columns | VARCHAR 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列：这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；contexts=生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列 | `run.T-type-varchar.20261215T024823Z.d3e1` | 3 | 9 | 支持 9 | `cas.T-type-varchar.context-generated-source.0021.s01`, `cas.T-type-varchar.context-generated-source.0021.s02`, `cas.T-type-varchar.context-generated-source.0021.s03` |
| clm.T-type-varchar.context-index-plain | VARCHAR 列可直接作为普通二级索引列：声明被接受、写入成功，且 information_schema.STATISTICS 中存在该索引。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=普通索引 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 3 | 支持 3 | `cas.T-type-varchar.context-index-plain.0022.s01`, `cas.T-type-varchar.context-index-plain.0022.s02`, `cas.T-type-varchar.context-index-plain.0022.s03` |
| clm.T-type-varchar.context-index-prefix | VARCHAR 列可使用前缀长度 2 的索引：声明被接受，information_schema.STATISTICS.SUB_PART 记录为 2。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=前缀索引；prefix=2 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 2 | 支持 2 | `cas.T-type-varchar.context-index-prefix.0023.s01`, `cas.T-type-varchar.context-index-prefix.0023.s02` |
| clm.T-type-varchar.context-index-unique | VARCHAR 列可作为唯一索引列：CREATE TABLE t (b VARCHAR(4), UNIQUE KEY u(b)) 声明被接受。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=唯一索引 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 1 | 支持 1 | `cas.T-type-varchar.context-index-unique.0024.s01` |
| clm.T-type-varchar.context-partition-key | VARCHAR 列可作为 KEY 分区键：CREATE TABLE t (b VARCHAR(4)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 声明被接受。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=KEY 分区键 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 1 | 支持 1 | `cas.T-type-varchar.context-partition-key.0030.s01` |
| clm.T-type-varchar.context-prepare-binding | VARCHAR 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=SQL 级 PREPARE/EXECUTE | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 3 | 支持 3 | `cas.T-type-varchar.context-prepare-binding.0035.s02`, `cas.T-type-varchar.context-prepare-binding.0035.s04`, `cas.T-type-varchar.context-prepare-binding.0035.s05` |
| clm.T-type-varchar.context-primary-key | VARCHAR 列可作为主键：CREATE TABLE t (b VARCHAR(4) NOT NULL PRIMARY KEY) 声明被接受。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=主键 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 1 | 支持 1 | `cas.T-type-varchar.context-primary-key.0027.s01` |
| clm.T-type-varchar.context-routine-parameter | VARCHAR 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=存储过程参数 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 1 | 支持 1 | `cas.T-type-varchar.context-routine-parameter.0034.s01` |
| clm.T-type-varchar.context-temporary-table | VARCHAR 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=临时表 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 3 | 支持 3 | `cas.T-type-varchar.context-temporary-table.0033.s01`, `cas.T-type-varchar.context-temporary-table.0033.s02`, `cas.T-type-varchar.context-temporary-table.0033.s03` |
| clm.T-type-varchar.context-trigger-new | VARCHAR 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=BEFORE INSERT 触发器读取 NEW.b | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 3 | 支持 3 | `cas.T-type-varchar.context-trigger-new-old.0031.s02`, `cas.T-type-varchar.context-trigger-new-old.0031.s03`, `cas.T-type-varchar.context-trigger-new-old.0031.s04` |
| clm.T-type-varchar.context-view-column | VARCHAR 列可作为视图列：基表与视图声明均被接受。视图列的类型元数据本轮没有独立判据，不在本结论范围内。 | type=VARCHAR；engine=InnoDB ROW_FORMAT=DYNAMIC；context=视图列 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 2 | 支持 2 | `cas.T-type-varchar.context-view-column.0032.s01`, `cas.T-type-varchar.context-view-column.0032.s02` |
| clm.T-type-varchar.declaration-forms | VARCHAR 在 8.0.22 上必须带长度：省略长度的 VARCHAR 建表被拒绝并报 1064（syntax）；VARCHAR(0) 与 VARCHAR(255) 被接受，COLUMN_TYPE 分别为 varchar(0) 与 varchar(255)；CHARACTER VARYING(10) 与 NVARCHAR(10) 被接受并归一化为 varchar(10)；VARCHAR(10) CHARACTER SET latin1 被接受且 CHARACTER_SET_NAME 为 latin1；VARCHAR(65536) 被拒绝并报 1074（column_length）。 | type=VARCHAR | `run.T-type-varchar.20261215T024823Z.d3e1` | 7 | 12 | 支持 12 | `cas.T-type-varchar.declaration.0001.s01`, `cas.T-type-varchar.declaration.0002.s01`, `cas.T-type-varchar.declaration.0002.s02` |
| clm.T-type-varchar.length-functions | utf8mb4 的 VARCHAR(4) 列写入 '中' 后，OCTET_LENGTH 为 3、CHAR_LENGTH 为 1、HEX 为 E4B8AD。 | type=VARCHAR(4)；charset=utf8mb4 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 2 | 支持 2 | `cas.T-type-varchar.special-length-functions.0018.s02`, `cas.T-type-varchar.special-length-functions.0018.s03` |
| clm.T-type-varchar.max-length | VARCHAR(65535) 在 utf8mb4 默认字符集下建表被拒绝，报 1074（column_length）。 | type=VARCHAR(65535)；charset=utf8mb4 | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 1 | 支持 1 | `cas.T-type-varchar.declaration.0007.s01` |
| clm.T-type-varchar.no-pad-comparison | VARCHAR(4) 在默认排序规则 utf8mb4_0900_ai_ci 下：写入 'A'、'A   '、'a' 三行后，SELECT id FROM t WHERE b = 'A' ORDER BY id 只返回 id 1 与 3（尾随空格参与比较，大小写不敏感）。 | type=VARCHAR(4)；collation=utf8mb4_0900_ai_ci | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 2 | 支持 2 | `cas.T-type-varchar.compare.0017.s02`, `cas.T-type-varchar.compare.0017.s03` |
| clm.T-type-varchar.short-values-roundtrip | VARCHAR(4) 列在严格模式下写入 'A'、''、'ABCD' 与 '中' 均成功（语句未报错），回读分别为 'A'、''、'ABCD' 与 '中'。 | type=VARCHAR(4)；declaration=VARCHAR(4)（可空）；sql_mode=STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION；inputs='A' / '' / 'ABCD' / '中'；charset=utf8mb4；collation=utf8mb4_0900_ai_ci；connection_charset=utf8mb4（@@character_set_client / @@character_set_connection） | `run.T-type-varchar.20261215T024823Z.d3e1` | 4 | 8 | 支持 8 | `cas.T-type-varchar.value-boundary.0009.s02`, `cas.T-type-varchar.value-boundary.0009.s03`, `cas.T-type-varchar.value-boundary.0010.s02` |
| clm.T-type-varchar.trailing-space-and-overflow | VARCHAR(4) 在 8.0.22 上：写入 'A   ' 后回读为 'A   '（保留尾随空格）；严格模式下写入 'ABCDE' 被拒绝并报 1406（data_too_long），表保持为空；非严格模式下写入 'ABCDE' 成功并产生告警 1265，回读为 'ABCD'。 | type=VARCHAR(4) | `run.T-type-varchar.20261215T024823Z.d3e1` | 3 | 6 | 支持 6 | `cas.T-type-varchar.value-boundary.0011.s02`, `cas.T-type-varchar.value-boundary.0011.s03`, `cas.T-type-varchar.value-boundary.0013.s02` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.T-type-varchar.context-auto-increment`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-auto-increment.0028` | `cas.T-type-varchar.context-auto-increment.0028.s01` | define | CREATE TABLE t (b VARCHAR(4) NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_specifier"} | {"errno": 1063, "message": "Incorrect column specifier for column 'b'", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1063, "Incorrect column specifier for column  | match | 支持 |

#### `clm.T-type-varchar.context-default-and-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-default-literal.0025` | `cas.T-type-varchar.context-default-literal.0025.s01` | define | CREATE TABLE t (b VARCHAR(4) DEFAULT 'A') ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-foreign-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-foreign-key.0029` | `cas.T-type-varchar.context-foreign-key.0029.s01` | define | CREATE TABLE p (b VARCHAR(4) NOT NULL, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-foreign-key.0029` | `cas.T-type-varchar.context-foreign-key.0029.s02` | define | CREATE TABLE t (b VARCHAR(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-generated-columns`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-generated-source.0021` | `cas.T-type-varchar.context-generated-source.0021.s01` | define | CREATE TABLE t (b VARCHAR(4), g BLOB GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-source.0021` | `cas.T-type-varchar.context-generated-source.0021.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-source.0021` | `cas.T-type-varchar.context-generated-source.0021.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-stored-target.0020` | `cas.T-type-varchar.context-generated-stored-target.0020.s01` | define | CREATE TABLE t (b VARCHAR(4), g VARCHAR(4) GENERATED ALWAYS AS (b) STORED) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-stored-target.0020` | `cas.T-type-varchar.context-generated-stored-target.0020.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-stored-target.0020` | `cas.T-type-varchar.context-generated-stored-target.0020.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-virtual-target.0019` | `cas.T-type-varchar.context-generated-virtual-target.0019.s01` | define | CREATE TABLE t (b VARCHAR(4), g VARCHAR(4) GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-virtual-target.0019` | `cas.T-type-varchar.context-generated-virtual-target.0019.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-generated-virtual-target.0019` | `cas.T-type-varchar.context-generated-virtual-target.0019.s03` | observe | SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = ' | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-index-plain`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-index-plain.0022` | `cas.T-type-varchar.context-index-plain.0022.s01` | define | CREATE TABLE t (b VARCHAR(4), KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-index-plain.0022` | `cas.T-type-varchar.context-index-plain.0022.s02` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-index-plain.0022` | `cas.T-type-varchar.context-index-plain.0022.s03` | observe | SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-index-prefix`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-index-prefix.0023` | `cas.T-type-varchar.context-index-prefix.0023.s01` | define | CREATE TABLE t (b VARCHAR(4), KEY i(b(2))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-index-prefix.0023` | `cas.T-type-varchar.context-index-prefix.0023.s02` | observe | SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = | {"rows": [[{"t": "int", "v": 2}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 2}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-index-unique`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-index-unique.0024` | `cas.T-type-varchar.context-index-unique.0024.s01` | define | CREATE TABLE t (b VARCHAR(4), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-partition-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-partition-key.0030` | `cas.T-type-varchar.context-partition-key.0030.s01` | define | CREATE TABLE t (b VARCHAR(4)) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-prepare-binding`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-prepare-binding.0035` | `cas.T-type-varchar.context-prepare-binding.0035.s02` | define | PREPARE s FROM 'INSERT INTO t VALUES (?)' | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-prepare-binding.0035` | `cas.T-type-varchar.context-prepare-binding.0035.s04` | write | EXECUTE s USING @v | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-prepare-binding.0035` | `cas.T-type-varchar.context-prepare-binding.0035.s05` | read | SELECT COUNT(*) FROM t | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-primary-key`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-primary-key.0027` | `cas.T-type-varchar.context-primary-key.0027.s01` | define | CREATE TABLE t (b VARCHAR(4) NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-routine-parameter`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-routine-parameter.0034` | `cas.T-type-varchar.context-routine-parameter.0034.s01` | define | CREATE PROCEDURE p(IN x VARCHAR(4)) BEGIN END | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-temporary-table`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-temporary-table.0033` | `cas.T-type-varchar.context-temporary-table.0033.s01` | define | CREATE TEMPORARY TABLE tt (b VARCHAR(4)) | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-temporary-table.0033` | `cas.T-type-varchar.context-temporary-table.0033.s02` | write | INSERT INTO tt VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-temporary-table.0033` | `cas.T-type-varchar.context-temporary-table.0033.s03` | read | SELECT COUNT(*) FROM tt | {"rows": [[{"t": "int", "v": 1}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-trigger-new`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-trigger-new-old.0031` | `cas.T-type-varchar.context-trigger-new-old.0031.s02` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-trigger-new-old.0031` | `cas.T-type-varchar.context-trigger-new-old.0031.s03` | write | INSERT INTO t(b) VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-trigger-new-old.0031` | `cas.T-type-varchar.context-trigger-new-old.0031.s04` | read | SELECT @seen IS NULL | {"rows": [[{"t": "int", "v": 0}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 0}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.context-view-column`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.context-view-column.0032` | `cas.T-type-varchar.context-view-column.0032.s01` | define | CREATE TABLE t (b VARCHAR(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.context-view-column.0032` | `cas.T-type-varchar.context-view-column.0032.s02` | define | CREATE VIEW v AS SELECT b FROM t | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.declaration-forms`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.declaration.0001` | `cas.T-type-varchar.declaration.0001.s01` | define | CREATE TABLE t (b VARCHAR) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "syntax"} | {"errno": 1064, "message": "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near ') ENGINE=InnoDB ROW_FORMAT=DYNAMIC' a | match | 支持 |
| `cas.T-type-varchar.declaration.0002` | `cas.T-type-varchar.declaration.0002.s01` | define | CREATE TABLE t (b VARCHAR(0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.declaration.0002` | `cas.T-type-varchar.declaration.0002.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(0)"}, {"t": "any"}, {"t": "int", "v": 0}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "a | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(0)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 0}, {"t": "int", "v": 0}, {"t": "nu | match | 支持 |
| `cas.T-type-varchar.declaration.0003` | `cas.T-type-varchar.declaration.0003.s01` | define | CREATE TABLE t (b VARCHAR(255)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.declaration.0003` | `cas.T-type-varchar.declaration.0003.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(255)"}, {"t": "any"}, {"t": "int", "v": 255}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t" | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(255)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 255}, {"t": "int", "v": 1020}, {" | match | 支持 |
| `cas.T-type-varchar.declaration.0004` | `cas.T-type-varchar.declaration.0004.s01` | define | CREATE TABLE t (b VARCHAR(10) CHARACTER SET latin1) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.declaration.0004` | `cas.T-type-varchar.declaration.0004.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "str", "v": "la | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 10}, {"t":  | match | 支持 |
| `cas.T-type-varchar.declaration.0005` | `cas.T-type-varchar.declaration.0005.s01` | define | CREATE TABLE t (b CHARACTER VARYING(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.declaration.0005` | `cas.T-type-varchar.declaration.0005.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 40}, {"t":  | match | 支持 |
| `cas.T-type-varchar.declaration.0006` | `cas.T-type-varchar.declaration.0006.s01` | define | CREATE TABLE t (b NVARCHAR(10)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 3720, "NATIONAL/NCHAR/NVARCHAR implies the character set UTF8MB3, which will be replaced | match | 支持 |
| `cas.T-type-varchar.declaration.0006` | `cas.T-type-varchar.declaration.0006.s02` | observe | SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC | {"rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, {"t": "any"}, { | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "varchar"}, {"t": "str", "v": "varchar(10)"}, {"t": "str", "v": "YES"}, {"t": "int", "v": 10}, {"t": "int", "v": 30}, {"t":  | match | 支持 |
| `cas.T-type-varchar.declaration.0008` | `cas.T-type-varchar.declaration.0008.s01` | define | CREATE TABLE t (b VARCHAR(65536)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_length"} | {"errno": 1074, "message": "Column length too big for column 'b' (max = 16383); use BLOB or TEXT instead", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1074, "Col | match | 支持 |

#### `clm.T-type-varchar.length-functions`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.special-length-functions.0018` | `cas.T-type-varchar.special-length-functions.0018.s02` | write | INSERT INTO t VALUES ('中') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.special-length-functions.0018` | `cas.T-type-varchar.special-length-functions.0018.s03` | read | SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t | {"rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 3}, {"t": "int", "v": 1}, {"t": "str", "v": "E4B8AD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.max-length`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.declaration.0007` | `cas.T-type-varchar.declaration.0007.s01` | define | CREATE TABLE t (b VARCHAR(65535)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC | {"error_class": "column_length"} | {"errno": 1074, "message": "Column length too big for column 'b' (max = 16383); use BLOB or TEXT instead", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1074, "Col | match | 支持 |

#### `clm.T-type-varchar.no-pad-comparison`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.compare.0017` | `cas.T-type-varchar.compare.0017.s02` | write | INSERT INTO t VALUES (1, 'A'), (2, 'A   '), (3, 'a') | {} | {"errno": 0, "message": null, "affected": 3, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.compare.0017` | `cas.T-type-varchar.compare.0017.s03` | read | SELECT id FROM t WHERE b = 'A' ORDER BY id | {"rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "int", "v": 1}], [{"t": "int", "v": 3}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.short-values-roundtrip`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.value-boundary.0009` | `cas.T-type-varchar.value-boundary.0009.s02` | write | INSERT INTO t VALUES ('A') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0009` | `cas.T-type-varchar.value-boundary.0009.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "A"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "A"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0010` | `cas.T-type-varchar.value-boundary.0010.s02` | write | INSERT INTO t VALUES ('') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0010` | `cas.T-type-varchar.value-boundary.0010.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": ""}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": ""}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0012` | `cas.T-type-varchar.value-boundary.0012.s02` | write | INSERT INTO t VALUES ('ABCD') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0012` | `cas.T-type-varchar.value-boundary.0012.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "ABCD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "ABCD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0015` | `cas.T-type-varchar.value-boundary.0015.s02` | write | INSERT INTO t VALUES ('中') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0015` | `cas.T-type-varchar.value-boundary.0015.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "中"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "中"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

#### `clm.T-type-varchar.trailing-space-and-overflow`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.T-type-varchar.value-boundary.0011` | `cas.T-type-varchar.value-boundary.0011.s02` | write | INSERT INTO t VALUES ('A   ') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0011` | `cas.T-type-varchar.value-boundary.0011.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "A   "}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "A   "}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0013` | `cas.T-type-varchar.value-boundary.0013.s02` | write | INSERT INTO t VALUES ('ABCDE') | {"error_class": "data_too_long"} | {"errno": 1406, "message": "Data too long for column 'b' at row 1", "affected": null, "rows": null, "rows_truncated": false, "diagnostics": [["Error", 1406, "Data too long for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0013` | `cas.T-type-varchar.value-boundary.0013.s03` | read | SELECT b FROM t | {"rows_count": 0} | {"errno": 0, "message": null, "affected": null, "rows": [], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0014` | `cas.T-type-varchar.value-boundary.0014.s02` | write | INSERT INTO t VALUES ('ABCDE') | {"warning_subset": [1265]} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": [["Warning", 1265, "Data truncated for column 'b' at row 1"]]} | match | 支持 |
| `cas.T-type-varchar.value-boundary.0014` | `cas.T-type-varchar.value-boundary.0014.s03` | read | SELECT b FROM t | {"rows": [[{"t": "str", "v": "ABCD"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "ABCD"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.T-type-varchar.context-observed | VARCHAR 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据：表达式默认值。 | type=VARCHAR；contexts=default-expression | `run.T-type-varchar.20261215T024823Z.d3e1` | 1 | 0 | 整例（未迁移） 1、反证 1 | — |

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

- `clm.T-type-varchar.context-observed` 仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据

## 5. 分歧（conflict，需人工复核）

- 无

## 6. 缺口与未覆盖

| 用例 | 终态 | 结果 | 原因 |
|---|---|---|---|
| cas.T-type-varchar.context-default-expression.0026 | observed | success | 该上下文的行为没有独立判据，按观察记录 |
| cas.T-type-varchar.value-boundary.0016 | observed | success | 被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录 |

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package T-type-varchar
python3 -m lab.mysql8022.run --package T-type-varchar
python3 -m tools.compare_runs --package T-type-varchar
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.T-type-varchar.20261213T142845Z.7806 | 2026-12-13T14:28:46Z | 2026-12-13T14:28:47Z | 35 |
| run.T-type-varchar.20261213T143106Z.8099 | 2026-12-13T14:31:07Z | 2026-12-13T14:31:08Z | 35 |
| run.T-type-varchar.20261213T151137Z.5976 | 2026-12-13T15:11:39Z | 2026-12-13T15:11:39Z | 35 |
| run.T-type-varchar.20261213T154533Z.da4d | 2026-12-13T15:45:35Z | 2026-12-13T15:45:35Z | 35 |
| run.T-type-varchar.20261213T154537Z.d480 | 2026-12-13T15:45:38Z | 2026-12-13T15:45:39Z | 35 |
| run.T-type-varchar.20261214T055322Z.80c2 | 2026-12-14T05:53:24Z | 2026-12-14T05:53:25Z | 35 |
| run.T-type-varchar.20261214T055326Z.d21c | 2026-12-14T05:53:27Z | 2026-12-14T05:53:28Z | 35 |
| run.T-type-varchar.20261214T153354Z.538d | 2026-12-14T15:33:56Z | 2026-12-14T15:33:57Z | 35 |
| run.T-type-varchar.20261214T153358Z.2d1f | 2026-12-14T15:33:59Z | 2026-12-14T15:34:00Z | 35 |
| run.T-type-varchar.20261215T024819Z.9215 | 2026-12-15T02:48:21Z | 2026-12-15T02:48:22Z | 35 |
| run.T-type-varchar.20261215T024823Z.d3e1 | 2026-12-15T02:48:24Z | 2026-12-15T02:48:25Z | 35 |
