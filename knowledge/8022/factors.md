# 因子总表（8.0.22）

| 因子 ID | 主题 | 名称 | 单位 | 等级数 | 用例数 | 适用条件 |
|---|---|---|---|---|---|---|
| fac.F-str-substring.alias | F-str-substring | 函数名 | none | 3 | 291 | 调用时使用的名字 |
| fac.F-str-substring.atom-arg-clause | F-str-substring | 参数在表达式中的书写位置 | none | 5 | 0 | 该参数出现在逗号参数表、FROM 之前、FROM 之后、FOR 之后，或未出现（省略） |
| fac.F-str-substring.atom-arg-slot | F-str-substring | 函数参数槽位 | none | 3 | 0 | SUBSTRING/SUBSTR/MID 一次调用中的第 1/2/3 个参数位置 |
| fac.F-str-substring.atom-arg-unit | F-str-substring | 参数计量单位 | none | 2 | 0 | 该参数按什么单位计数；由被截取列的类型决定 |
| fac.F-str-substring.atom-arg-value | F-str-substring | 参数取值类别 | none | 6 | 0 | 该参数位置上实际写出的取值类别（不含具体数值） |
| fac.F-str-substring.atom-length-boundary | F-str-substring | 长度相对剩余长度的位置 | none | 8 | 0 | 第 3 参数（长度）；剩余长度 = N − 起点下标 |
| fac.F-str-substring.atom-source-multibyte | F-str-substring | 被截取值是否含多字节字符 | none | 3 | 0 | 第 1 参数（被截取值）是否包含 utf8mb4 多字节字符 |
| fac.F-str-substring.atom-source-zero | F-str-substring | 被截取值的零字节位置 | none | 5 | 0 | 第 1 参数（被截取值）保存后的零字节分布 |
| fac.F-str-substring.atom-source-zero-origin | F-str-substring | 零字节来源 | none | 4 | 0 | 第 1 参数（被截取值）中的零字节来自输入本身还是定长补齐 |
| fac.F-str-substring.atom-start-boundary | F-str-substring | 起点相对值长 N 的位置 | none | 7 | 0 | 第 2 参数（起点）；N 为被截取值在该列单位下的长度 |
| fac.F-str-substring.length | F-str-substring | SUBSTRING 长度 | byte|char | 4 | 270 | SUBSTRING 的 len 参数 |
| fac.F-str-substring.start-position | F-str-substring | SUBSTRING 起点 | byte|char | 8 | 284 | SUBSTRING 的 pos 参数；单位依列类型（字节或字符） |
| fac.F-str-substring.syntax | F-str-substring | 语法形态 | none | 2 | 291 | 逗号形态或 FROM…FOR 形态 |
| fac.O-gen-index-pilot.index-path | O-gen-index-pilot | 建索引路径 | none | 2 | 4 | 建表时 KEY i(g) 或建表后 ALTER ADD INDEX |
| fac.O-gen-index-pilot.storage | O-gen-index-pilot | 生成列存储方式 | none | 2 | 4 | g BINARY(4) AS (b) 的存储方式 |
| fac.O-gen-target.result-type | O-gen-target | 生成列结果类型 | none | 2 | 18 | g 的声明类型，源列固定为 VARBINARY(4) |
| fac.O-gen-target.storage | O-gen-target | 存储方式 | none | 3 | 18 | 生成列的 VIRTUAL / STORED 或省略 |
| fac.O-trigger-read-new-gen.generated-type | O-trigger-read-new-gen | 生成列类型 | none | 2 | 8 | g 的声明类型 |
| fac.O-trigger-read-new-gen.new-reference | O-trigger-read-new-gen | 触发器引用 | none | 2 | 8 | BEFORE INSERT 触发器中读取的 NEW 列 |
| fac.O-trigger-read-new-gen.storage | O-trigger-read-new-gen | 生成列存储方式 | none | 2 | 8 | VIRTUAL / STORED |
| fac.S-prepare-context.binding | S-prepare-context | 绑定值 | none | 3 | 18 | EXECUTE … USING @p 的绑定值 |
| fac.S-prepare-context.context | S-prepare-context | 参数上下文 | none | 3 | 18 | 参数出现的表达式位置 |
| fac.S-prepare-context.handle-mode | S-prepare-context | 句柄模式 | none | 2 | 18 | 同一句柄多次执行或每次重新准备 |
| fac.T-binary-padding.sample | T-binary-padding | 短值样本 | byte | 9 | 18 | 写入 BINARY(4)/VARBINARY(4) 的样本 |
| fac.T-binary-varwidth.declared-width | T-binary-varwidth | VARBINARY 声明宽度 | byte | 12 | 26 | 单列 InnoDB DYNAMIC 表的 VARBINARY(M) 声明 |
| fac.T-binary-varwidth.diagnostics-capture | T-binary-varwidth | 诊断观测形态 | none | 4 | 2 | 单条非诊断语句执行后，本会话诊断区（错误/警告/提示）的形态 |
| fac.T-binary-width.declared-width | T-binary-width | BINARY 声明宽度 | byte | 8 | 8 | 单列 InnoDB DYNAMIC 表的 BINARY(M) 声明 |
| fac.T-charset-alias.charset-name | T-charset-alias | 字符集名称拼写 | none | 4 | 9 | 列声明中用户书写的字符集名 |
| fac.T-charset-alias.collation-name | T-charset-alias | 排序规则名称拼写 | none | 5 | 9 | 列声明中用户书写的排序规则名 |
| fac.T-charset-inventory.invariant | T-charset-inventory | 清单不变式 | none | 5 | 5 | 对目标实例清单成立的结构性约束 |
| fac.T-charset-inventory.metadata-source | T-charset-inventory | 元数据来源 | none | 2 | 5 | 读取字符集/排序规则清单的来源 |
| fac.T-charset-pairs.pair | T-charset-pairs | 字符集与排序规则配对 | none | 272 | 280 | 目标实例 information_schema.COLLATIONS 中的每个配对 |
| fac.T-charset-pairs.roundtrip-value | T-charset-pairs | 往返值 | byte | 1 | 272 | 写入列并转回 utf8mb4 的值 |
| fac.T-type-bigint.compare | T-type-bigint | BIGINT 比较与排序 | none | 1 | 1 | BIGINT 的比较与排序 |
| fac.T-type-bigint.context | T-type-bigint | BIGINT 对象上下文 | none | 17 | 17 | BIGINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-bigint.conversion | T-type-bigint | BIGINT 隐式转换 | none | 1 | 1 | 写入 BIGINT 时的隐式转换 |
| fac.T-type-bigint.declaration | T-type-bigint | BIGINT 声明形式 | none | 6 | 6 | BIGINT 列的声明写法 |
| fac.T-type-bigint.value | T-type-bigint | BIGINT 写入值 | none | 18 | 18 | 写入 BIGINT 列的单个值 |
| fac.T-type-binary.atom-connection-charset | T-type-binary | 连接字符集 | none | 1 | 2 | 输入值依赖连接字符集时记录（执行器固定 utf8mb4） |
| fac.T-type-binary.atom-decl-length | T-type-binary | 声明长度 M | byte | 10 | 90 | BINARY(M)/VARBINARY(M) 列的声明长度；省略长度单独成级 |
| fac.T-type-binary.atom-generated-form | T-type-binary | 生成列形态 | none | 4 | 9 | 实体作为生成列时的形态；非生成列为 none |
| fac.T-type-binary.atom-input-length | T-type-binary | 输入字节数 n | byte | 9 | 41 | 输入值的实际字节数；NULL 输入不设该因子 |
| fac.T-type-binary.atom-input-value-type | T-type-binary | 输入值类型 | none | 17 | 46 | 写入或比较时提供的输入值形态 |
| fac.T-type-binary.atom-length-relation | T-type-binary | n 相对 M 的关系 | none | 4 | 46 | 输入字节数 n 与声明长度 M 的关系；无输入或 NULL 时为 not-applicable |
| fac.T-type-binary.atom-object-role | T-type-binary | 对象角色 | none | 9 | 0 | 被测实体在用例中的角色 |
| fac.T-type-binary.atom-operation | T-type-binary | 操作类型 | none | 10 | 129 | 用例中被测的主要语句类型 |
| fac.T-type-binary.atom-row-shape | T-type-binary | 语句行形态 | row | 6 | 114 | 单行或多行语句，以及异常行在批次中的位置 |
| fac.T-type-binary.atom-table-context | T-type-binary | 表结构上下文 | none | 6 | 119 | 被测表的可空性、其它列与角色 |
| fac.T-type-binary.atom-trigger-io | T-type-binary | 触发器读写方向 | none | 7 | 15 | 触发器中对 OLD/NEW 的读取或赋值；非触发器用例为 none |
| fac.T-type-binary.atom-trigger-timing | T-type-binary | 触发器时机 | none | 6 | 25 | 触发器事件与时机；非触发器用例为 none |
| fac.T-type-binary.atom-zero-byte-position | T-type-binary | 零字节位置 | none | 6 | 46 | 输入值中 0x00 字节的位置 |
| fac.T-type-binary.compare | T-type-binary | BINARY 比较与排序 | none | 1 | 1 | BINARY 的比较与排序 |
| fac.T-type-binary.context | T-type-binary | BINARY 对象上下文 | none | 17 | 17 | BINARY 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-binary.declaration | T-type-binary | BINARY 声明形式 | none | 5 | 5 | BINARY 列的声明写法 |
| fac.T-type-binary.deep-gen | T-type-binary | BINARY/VARBINARY 生成列深度场景 | none | 17 | 17 | BINARY/VARBINARY 作为生成列的来源列或结果列（VIRTUAL/STORED、恒等与非恒等表达式、INSERT/UPDATE 重算、DEFAULT、显式写入限制、索引与拒绝后状态） |
| fac.T-type-binary.deep-index | T-type-binary | BINARY/VARBINARY 索引与约束深度场景 | none | 24 | 24 | BINARY/VARBINARY 在普通索引、唯一索引、主键、前缀索引、联合索引与外键中的声明接受与运行效果 |
| fac.T-type-binary.deep-length | T-type-binary | BINARY/VARBINARY 长度与输入深度场景 | none | 30 | 30 | BINARY(M)/VARBINARY(M) 的声明长度（含省略长度、0、1、普通长度、上界与相邻值）与写入输入（NULL、空串、空格、尾空格、零字节、嵌入零、数字与数字文本、字母、多字节字符、十六进制字面量） |
| fac.T-type-binary.deep-trigger | T-type-binary | BINARY/VARBINARY 触发器深度场景 | none | 29 | 29 | BINARY/VARBINARY 普通列或生成列在 BEFORE/AFTER INSERT/UPDATE/DELETE 触发器中的读取与赋值 |
| fac.T-type-binary.deep-write | T-type-binary | BINARY/VARBINARY 写入与比较深度场景 | none | 31 | 31 | 严格/非严格模式下短值、等长、超长的写入与回读，UPDATE/DELETE、多行写入、比较、排序、唯一键与 NULL |
| fac.T-type-binary.value | T-type-binary | BINARY 写入值 | byte | 7 | 7 | 写入 BINARY 列的单个值 |
| fac.T-type-bit.compare | T-type-bit | BIT 比较与排序 | none | 1 | 1 | BIT 的比较与排序 |
| fac.T-type-bit.context | T-type-bit | BIT 对象上下文 | none | 17 | 17 | BIT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-bit.declaration | T-type-bit | BIT 声明形式 | none | 6 | 6 | BIT 列的声明写法 |
| fac.T-type-bit.special | T-type-bit | BIT 特有行为 | none | 1 | 5 | BIT 的类型特有行为 |
| fac.T-type-bit.value | T-type-bit | BIT 写入值 | bit | 7 | 10 | 写入 BIT 列的单个值 |
| fac.T-type-blob.context | T-type-blob | BLOB 对象上下文 | none | 17 | 17 | BLOB 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-blob.declaration | T-type-blob | BLOB 声明形式 | none | 2 | 2 | BLOB 列的声明写法 |
| fac.T-type-blob.special | T-type-blob | BLOB 特有行为 | none | 1 | 1 | BLOB 的类型特有行为 |
| fac.T-type-blob.value | T-type-blob | BLOB 写入值 | byte | 7 | 7 | 写入 BLOB 列的单个值 |
| fac.T-type-blob-m-mapping.declaration | T-type-blob-m-mapping | BLOB(M)/TEXT(M) 声明形式 | none | 13 | 13 | BLOB(M)/TEXT(M) 列的声明写法 |
| fac.T-type-char.compare | T-type-char | CHAR 比较与排序 | none | 1 | 1 | CHAR 的比较与排序 |
| fac.T-type-char.context | T-type-char | CHAR 对象上下文 | none | 17 | 17 | CHAR 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-char.declaration | T-type-char | CHAR 声明形式 | none | 9 | 9 | CHAR 列的声明写法 |
| fac.T-type-char.special | T-type-char | CHAR 特有行为 | none | 1 | 1 | CHAR 的类型特有行为 |
| fac.T-type-char.value | T-type-char | CHAR 写入值 | char | 8 | 8 | 写入 CHAR 列的单个值 |
| fac.T-type-date.compare | T-type-date | DATE 比较与排序 | none | 1 | 1 | DATE 的比较与排序 |
| fac.T-type-date.context | T-type-date | DATE 对象上下文 | none | 17 | 17 | DATE 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-date.declaration | T-type-date | DATE 声明形式 | none | 4 | 4 | DATE 列的声明写法 |
| fac.T-type-date.value | T-type-date | DATE 写入值 | none | 12 | 12 | 写入 DATE 列的单个值 |
| fac.T-type-datetime.compare | T-type-datetime | DATETIME 比较与排序 | none | 1 | 1 | DATETIME 的比较与排序 |
| fac.T-type-datetime.context | T-type-datetime | DATETIME 对象上下文 | none | 17 | 17 | DATETIME 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-datetime.declaration | T-type-datetime | DATETIME 声明形式 | none | 4 | 4 | DATETIME 列的声明写法 |
| fac.T-type-datetime.value | T-type-datetime | DATETIME 写入值 | none | 11 | 11 | 写入 DATETIME 列的单个值 |
| fac.T-type-decimal.compare | T-type-decimal | DECIMAL 比较与排序 | none | 1 | 1 | DECIMAL 的比较与排序 |
| fac.T-type-decimal.context | T-type-decimal | DECIMAL 对象上下文 | none | 17 | 17 | DECIMAL 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-decimal.declaration | T-type-decimal | DECIMAL 声明形式 | none | 11 | 11 | DECIMAL 列的声明写法 |
| fac.T-type-decimal.special | T-type-decimal | DECIMAL 特有行为 | none | 1 | 1 | DECIMAL 的类型特有行为 |
| fac.T-type-decimal.value | T-type-decimal | DECIMAL 写入值 | none | 12 | 12 | 写入 DECIMAL 列的单个值 |
| fac.T-type-double.compare | T-type-double | DOUBLE 比较与排序 | none | 1 | 1 | DOUBLE 的比较与排序 |
| fac.T-type-double.context | T-type-double | DOUBLE 对象上下文 | none | 17 | 17 | DOUBLE 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-double.declaration | T-type-double | DOUBLE 声明形式 | none | 5 | 5 | DOUBLE 列的声明写法 |
| fac.T-type-double.value | T-type-double | DOUBLE 写入值 | none | 8 | 8 | 写入 DOUBLE 列的单个值 |
| fac.T-type-enum.compare | T-type-enum | ENUM 比较与排序 | none | 1 | 1 | ENUM 的比较与排序 |
| fac.T-type-enum.context | T-type-enum | ENUM 对象上下文 | none | 17 | 17 | ENUM 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-enum.declaration | T-type-enum | ENUM 声明形式 | none | 5 | 5 | ENUM 列的声明写法 |
| fac.T-type-enum.special | T-type-enum | ENUM 特有行为 | none | 1 | 1 | ENUM 的类型特有行为 |
| fac.T-type-enum.value | T-type-enum | ENUM 写入值 | none | 10 | 10 | 写入 ENUM 列的单个值 |
| fac.T-type-float.compare | T-type-float | FLOAT 比较与排序 | none | 1 | 1 | FLOAT 的比较与排序 |
| fac.T-type-float.context | T-type-float | FLOAT 对象上下文 | none | 17 | 17 | FLOAT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-float.declaration | T-type-float | FLOAT 声明形式 | none | 5 | 5 | FLOAT 列的声明写法 |
| fac.T-type-float.value | T-type-float | FLOAT 写入值 | none | 8 | 8 | 写入 FLOAT 列的单个值 |
| fac.T-type-geometry.context | T-type-geometry | GEOMETRY 对象上下文 | none | 17 | 17 | GEOMETRY 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-geometry.declaration | T-type-geometry | GEOMETRY 声明形式 | none | 3 | 3 | GEOMETRY 列的声明写法 |
| fac.T-type-geometry.special | T-type-geometry | GEOMETRY 特有行为 | none | 2 | 2 | GEOMETRY 的类型特有行为 |
| fac.T-type-geometry.value | T-type-geometry | GEOMETRY 写入值 | none | 3 | 3 | 写入 GEOMETRY 列的单个值 |
| fac.T-type-geometrycollection.context | T-type-geometrycollection | GEOMETRYCOLLECTION 对象上下文 | none | 17 | 17 | GEOMETRYCOLLECTION 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-geometrycollection.declaration | T-type-geometrycollection | GEOMETRYCOLLECTION 声明形式 | none | 3 | 3 | GEOMETRYCOLLECTION 列的声明写法 |
| fac.T-type-geometrycollection.special | T-type-geometrycollection | GEOMETRYCOLLECTION 特有行为 | none | 2 | 2 | GEOMETRYCOLLECTION 的类型特有行为 |
| fac.T-type-geometrycollection.value | T-type-geometrycollection | GEOMETRYCOLLECTION 写入值 | none | 4 | 4 | 写入 GEOMETRYCOLLECTION 列的单个值 |
| fac.T-type-int.compare | T-type-int | INT 比较与排序 | none | 1 | 1 | INT 的比较与排序 |
| fac.T-type-int.context | T-type-int | INT 对象上下文 | none | 17 | 17 | INT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-int.conversion | T-type-int | INT 隐式转换 | none | 1 | 1 | 写入 INT 时的隐式转换 |
| fac.T-type-int.declaration | T-type-int | INT 声明形式 | none | 6 | 6 | INT 列的声明写法 |
| fac.T-type-int.value | T-type-int | INT 写入值 | none | 18 | 18 | 写入 INT 列的单个值 |
| fac.T-type-json.context | T-type-json | JSON 对象上下文 | none | 17 | 17 | JSON 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-json.declaration | T-type-json | JSON 声明形式 | none | 3 | 3 | JSON 列的声明写法 |
| fac.T-type-json.special | T-type-json | JSON 特有行为 | none | 1 | 1 | JSON 的类型特有行为 |
| fac.T-type-json.value | T-type-json | JSON 写入值 | none | 11 | 11 | 写入 JSON 列的单个值 |
| fac.T-type-linestring.context | T-type-linestring | LINESTRING 对象上下文 | none | 17 | 17 | LINESTRING 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-linestring.declaration | T-type-linestring | LINESTRING 声明形式 | none | 3 | 3 | LINESTRING 列的声明写法 |
| fac.T-type-linestring.special | T-type-linestring | LINESTRING 特有行为 | none | 2 | 2 | LINESTRING 的类型特有行为 |
| fac.T-type-linestring.value | T-type-linestring | LINESTRING 写入值 | none | 4 | 4 | 写入 LINESTRING 列的单个值 |
| fac.T-type-longblob.context | T-type-longblob | LONGBLOB 对象上下文 | none | 17 | 17 | LONGBLOB 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-longblob.declaration | T-type-longblob | LONGBLOB 声明形式 | none | 2 | 2 | LONGBLOB 列的声明写法 |
| fac.T-type-longblob.special | T-type-longblob | LONGBLOB 特有行为 | none | 1 | 1 | LONGBLOB 的类型特有行为 |
| fac.T-type-longblob.value | T-type-longblob | LONGBLOB 写入值 | byte | 4 | 4 | 写入 LONGBLOB 列的单个值 |
| fac.T-type-longtext.context | T-type-longtext | LONGTEXT 对象上下文 | none | 17 | 17 | LONGTEXT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-longtext.declaration | T-type-longtext | LONGTEXT 声明形式 | none | 4 | 4 | LONGTEXT 列的声明写法 |
| fac.T-type-longtext.special | T-type-longtext | LONGTEXT 特有行为 | none | 1 | 1 | LONGTEXT 的类型特有行为 |
| fac.T-type-longtext.value | T-type-longtext | LONGTEXT 写入值 | byte | 4 | 4 | 写入 LONGTEXT 列的单个值 |
| fac.T-type-mediumblob.context | T-type-mediumblob | MEDIUMBLOB 对象上下文 | none | 17 | 17 | MEDIUMBLOB 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-mediumblob.declaration | T-type-mediumblob | MEDIUMBLOB 声明形式 | none | 2 | 2 | MEDIUMBLOB 列的声明写法 |
| fac.T-type-mediumblob.special | T-type-mediumblob | MEDIUMBLOB 特有行为 | none | 1 | 1 | MEDIUMBLOB 的类型特有行为 |
| fac.T-type-mediumblob.value | T-type-mediumblob | MEDIUMBLOB 写入值 | byte | 7 | 7 | 写入 MEDIUMBLOB 列的单个值 |
| fac.T-type-mediumint.compare | T-type-mediumint | MEDIUMINT 比较与排序 | none | 1 | 1 | MEDIUMINT 的比较与排序 |
| fac.T-type-mediumint.context | T-type-mediumint | MEDIUMINT 对象上下文 | none | 17 | 17 | MEDIUMINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-mediumint.conversion | T-type-mediumint | MEDIUMINT 隐式转换 | none | 1 | 1 | 写入 MEDIUMINT 时的隐式转换 |
| fac.T-type-mediumint.declaration | T-type-mediumint | MEDIUMINT 声明形式 | none | 6 | 6 | MEDIUMINT 列的声明写法 |
| fac.T-type-mediumint.value | T-type-mediumint | MEDIUMINT 写入值 | none | 18 | 18 | 写入 MEDIUMINT 列的单个值 |
| fac.T-type-mediumtext.context | T-type-mediumtext | MEDIUMTEXT 对象上下文 | none | 17 | 17 | MEDIUMTEXT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-mediumtext.declaration | T-type-mediumtext | MEDIUMTEXT 声明形式 | none | 4 | 4 | MEDIUMTEXT 列的声明写法 |
| fac.T-type-mediumtext.special | T-type-mediumtext | MEDIUMTEXT 特有行为 | none | 1 | 1 | MEDIUMTEXT 的类型特有行为 |
| fac.T-type-mediumtext.value | T-type-mediumtext | MEDIUMTEXT 写入值 | byte | 7 | 7 | 写入 MEDIUMTEXT 列的单个值 |
| fac.T-type-multilinestring.context | T-type-multilinestring | MULTILINESTRING 对象上下文 | none | 17 | 17 | MULTILINESTRING 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-multilinestring.declaration | T-type-multilinestring | MULTILINESTRING 声明形式 | none | 3 | 3 | MULTILINESTRING 列的声明写法 |
| fac.T-type-multilinestring.special | T-type-multilinestring | MULTILINESTRING 特有行为 | none | 2 | 2 | MULTILINESTRING 的类型特有行为 |
| fac.T-type-multilinestring.value | T-type-multilinestring | MULTILINESTRING 写入值 | none | 4 | 4 | 写入 MULTILINESTRING 列的单个值 |
| fac.T-type-multipoint.context | T-type-multipoint | MULTIPOINT 对象上下文 | none | 17 | 17 | MULTIPOINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-multipoint.declaration | T-type-multipoint | MULTIPOINT 声明形式 | none | 3 | 3 | MULTIPOINT 列的声明写法 |
| fac.T-type-multipoint.special | T-type-multipoint | MULTIPOINT 特有行为 | none | 2 | 2 | MULTIPOINT 的类型特有行为 |
| fac.T-type-multipoint.value | T-type-multipoint | MULTIPOINT 写入值 | none | 4 | 4 | 写入 MULTIPOINT 列的单个值 |
| fac.T-type-multipolygon.context | T-type-multipolygon | MULTIPOLYGON 对象上下文 | none | 17 | 17 | MULTIPOLYGON 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-multipolygon.declaration | T-type-multipolygon | MULTIPOLYGON 声明形式 | none | 3 | 3 | MULTIPOLYGON 列的声明写法 |
| fac.T-type-multipolygon.special | T-type-multipolygon | MULTIPOLYGON 特有行为 | none | 2 | 2 | MULTIPOLYGON 的类型特有行为 |
| fac.T-type-multipolygon.value | T-type-multipolygon | MULTIPOLYGON 写入值 | none | 4 | 4 | 写入 MULTIPOLYGON 列的单个值 |
| fac.T-type-point.context | T-type-point | POINT 对象上下文 | none | 17 | 17 | POINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-point.declaration | T-type-point | POINT 声明形式 | none | 3 | 3 | POINT 列的声明写法 |
| fac.T-type-point.special | T-type-point | POINT 特有行为 | none | 2 | 2 | POINT 的类型特有行为 |
| fac.T-type-point.value | T-type-point | POINT 写入值 | none | 4 | 4 | 写入 POINT 列的单个值 |
| fac.T-type-polygon.context | T-type-polygon | POLYGON 对象上下文 | none | 17 | 17 | POLYGON 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-polygon.declaration | T-type-polygon | POLYGON 声明形式 | none | 3 | 3 | POLYGON 列的声明写法 |
| fac.T-type-polygon.special | T-type-polygon | POLYGON 特有行为 | none | 2 | 2 | POLYGON 的类型特有行为 |
| fac.T-type-polygon.value | T-type-polygon | POLYGON 写入值 | none | 4 | 4 | 写入 POLYGON 列的单个值 |
| fac.T-type-set.compare | T-type-set | SET 比较与排序 | none | 1 | 1 | SET 的比较与排序 |
| fac.T-type-set.context | T-type-set | SET 对象上下文 | none | 17 | 17 | SET 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-set.declaration | T-type-set | SET 声明形式 | none | 5 | 5 | SET 列的声明写法 |
| fac.T-type-set.special | T-type-set | SET 特有行为 | none | 1 | 1 | SET 的类型特有行为 |
| fac.T-type-set.value | T-type-set | SET 写入值 | none | 9 | 9 | 写入 SET 列的单个值 |
| fac.T-type-smallint.compare | T-type-smallint | SMALLINT 比较与排序 | none | 1 | 1 | SMALLINT 的比较与排序 |
| fac.T-type-smallint.context | T-type-smallint | SMALLINT 对象上下文 | none | 17 | 17 | SMALLINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-smallint.conversion | T-type-smallint | SMALLINT 隐式转换 | none | 1 | 1 | 写入 SMALLINT 时的隐式转换 |
| fac.T-type-smallint.declaration | T-type-smallint | SMALLINT 声明形式 | none | 6 | 6 | SMALLINT 列的声明写法 |
| fac.T-type-smallint.value | T-type-smallint | SMALLINT 写入值 | none | 18 | 18 | 写入 SMALLINT 列的单个值 |
| fac.T-type-synonyms.declaration | T-type-synonyms | 类型同义词 声明形式 | none | 16 | 16 | 类型同义词 列的声明写法 |
| fac.T-type-synonyms.special | T-type-synonyms | 类型同义词 特有行为 | none | 2 | 2 | 类型同义词 的类型特有行为 |
| fac.T-type-text.context | T-type-text | TEXT 对象上下文 | none | 17 | 17 | TEXT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-text.declaration | T-type-text | TEXT 声明形式 | none | 4 | 4 | TEXT 列的声明写法 |
| fac.T-type-text.special | T-type-text | TEXT 特有行为 | none | 1 | 1 | TEXT 的类型特有行为 |
| fac.T-type-text.value | T-type-text | TEXT 写入值 | byte | 7 | 7 | 写入 TEXT 列的单个值 |
| fac.T-type-time.compare | T-type-time | TIME 比较与排序 | none | 1 | 1 | TIME 的比较与排序 |
| fac.T-type-time.context | T-type-time | TIME 对象上下文 | none | 17 | 17 | TIME 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-time.declaration | T-type-time | TIME 声明形式 | none | 5 | 5 | TIME 列的声明写法 |
| fac.T-type-time.value | T-type-time | TIME 写入值 | none | 10 | 10 | 写入 TIME 列的单个值 |
| fac.T-type-timestamp.compare | T-type-timestamp | TIMESTAMP 比较与排序 | none | 1 | 1 | TIMESTAMP 的比较与排序 |
| fac.T-type-timestamp.context | T-type-timestamp | TIMESTAMP 对象上下文 | none | 17 | 17 | TIMESTAMP 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-timestamp.declaration | T-type-timestamp | TIMESTAMP 声明形式 | none | 4 | 4 | TIMESTAMP 列的声明写法 |
| fac.T-type-timestamp.special | T-type-timestamp | TIMESTAMP 特有行为 | none | 1 | 1 | TIMESTAMP 的类型特有行为 |
| fac.T-type-timestamp.value | T-type-timestamp | TIMESTAMP 写入值 | none | 10 | 10 | 写入 TIMESTAMP 列的单个值 |
| fac.T-type-tinyblob.context | T-type-tinyblob | TINYBLOB 对象上下文 | none | 17 | 17 | TINYBLOB 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-tinyblob.declaration | T-type-tinyblob | TINYBLOB 声明形式 | none | 2 | 2 | TINYBLOB 列的声明写法 |
| fac.T-type-tinyblob.special | T-type-tinyblob | TINYBLOB 特有行为 | none | 1 | 1 | TINYBLOB 的类型特有行为 |
| fac.T-type-tinyblob.value | T-type-tinyblob | TINYBLOB 写入值 | byte | 7 | 7 | 写入 TINYBLOB 列的单个值 |
| fac.T-type-tinyint.compare | T-type-tinyint | TINYINT 比较与排序 | none | 1 | 1 | TINYINT 的比较与排序 |
| fac.T-type-tinyint.context | T-type-tinyint | TINYINT 对象上下文 | none | 17 | 17 | TINYINT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-tinyint.conversion | T-type-tinyint | TINYINT 隐式转换 | none | 1 | 1 | 写入 TINYINT 时的隐式转换 |
| fac.T-type-tinyint.declaration | T-type-tinyint | TINYINT 声明形式 | none | 6 | 6 | TINYINT 列的声明写法 |
| fac.T-type-tinyint.deep-auto-increment | T-type-tinyint | TINYINT AUTO_INCREMENT 深度场景 | none | 8 | 8 | TINYINT 自增列的声明、键要求、写入值与类型上界 |
| fac.T-type-tinyint.deep-context | T-type-tinyint | TINYINT 其他上下文深度场景 | none | 10 | 10 | TINYINT 在默认值、表达式默认值、CHECK、分区、视图、存储过程、存储函数、临时表、预处理语句中的行为 |
| fac.T-type-tinyint.deep-gen | T-type-tinyint | TINYINT 生成列深度场景 | none | 9 | 9 | TINYINT 作为 VIRTUAL/STORED 生成列的结果类型，或作为生成列表达式的来源列 |
| fac.T-type-tinyint.deep-index | T-type-tinyint | TINYINT 索引与约束深度场景 | none | 9 | 9 | TINYINT 在普通索引、主键、唯一索引、联合索引、前缀索引、外键中的行为 |
| fac.T-type-tinyint.deep-trigger | T-type-tinyint | TINYINT 触发器深度场景 | none | 10 | 10 | TINYINT 普通列或生成列在 BEFORE/AFTER INSERT/UPDATE/DELETE 触发器中的读写 |
| fac.T-type-tinyint.deep-value | T-type-tinyint | TINYINT 取值与转换深度场景 | none | 3 | 3 | 向 TINYINT 写入非法文本、小数等需要转换的值时的实际行为 |
| fac.T-type-tinyint.value | T-type-tinyint | TINYINT 写入值 | none | 18 | 18 | 写入 TINYINT 列的单个值 |
| fac.T-type-tinytext.context | T-type-tinytext | TINYTEXT 对象上下文 | none | 17 | 17 | TINYTEXT 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-tinytext.declaration | T-type-tinytext | TINYTEXT 声明形式 | none | 4 | 4 | TINYTEXT 列的声明写法 |
| fac.T-type-tinytext.special | T-type-tinytext | TINYTEXT 特有行为 | none | 1 | 1 | TINYTEXT 的类型特有行为 |
| fac.T-type-tinytext.value | T-type-tinytext | TINYTEXT 写入值 | byte | 7 | 7 | 写入 TINYTEXT 列的单个值 |
| fac.T-type-varbinary.atom-connection-charset | T-type-varbinary | 连接字符集 | none | 1 | 2 | 输入值依赖连接字符集时记录（执行器固定 utf8mb4） |
| fac.T-type-varbinary.atom-decl-length | T-type-varbinary | 声明长度 M | byte | 12 | 98 | BINARY(M)/VARBINARY(M) 列的声明长度；省略长度单独成级 |
| fac.T-type-varbinary.atom-generated-form | T-type-varbinary | 生成列形态 | none | 4 | 9 | 实体作为生成列时的形态；非生成列为 none |
| fac.T-type-varbinary.atom-input-length | T-type-varbinary | 输入字节数 n | byte | 8 | 40 | 输入值的实际字节数；NULL 输入不设该因子 |
| fac.T-type-varbinary.atom-input-value-type | T-type-varbinary | 输入值类型 | none | 17 | 45 | 写入或比较时提供的输入值形态 |
| fac.T-type-varbinary.atom-length-relation | T-type-varbinary | n 相对 M 的关系 | none | 4 | 45 | 输入字节数 n 与声明长度 M 的关系；无输入或 NULL 时为 not-applicable |
| fac.T-type-varbinary.atom-object-role | T-type-varbinary | 对象角色 | none | 9 | 0 | 被测实体在用例中的角色 |
| fac.T-type-varbinary.atom-operation | T-type-varbinary | 操作类型 | none | 10 | 134 | 用例中被测的主要语句类型 |
| fac.T-type-varbinary.atom-row-shape | T-type-varbinary | 语句行形态 | row | 6 | 113 | 单行或多行语句，以及异常行在批次中的位置 |
| fac.T-type-varbinary.atom-table-context | T-type-varbinary | 表结构上下文 | none | 6 | 127 | 被测表的可空性、其它列与角色 |
| fac.T-type-varbinary.atom-trigger-io | T-type-varbinary | 触发器读写方向 | none | 7 | 15 | 触发器中对 OLD/NEW 的读取或赋值；非触发器用例为 none |
| fac.T-type-varbinary.atom-trigger-timing | T-type-varbinary | 触发器时机 | none | 6 | 25 | 触发器事件与时机；非触发器用例为 none |
| fac.T-type-varbinary.atom-zero-byte-position | T-type-varbinary | 零字节位置 | none | 6 | 45 | 输入值中 0x00 字节的位置 |
| fac.T-type-varbinary.compare | T-type-varbinary | VARBINARY 比较与排序 | none | 1 | 1 | VARBINARY 的比较与排序 |
| fac.T-type-varbinary.context | T-type-varbinary | VARBINARY 对象上下文 | none | 17 | 17 | VARBINARY 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-varbinary.declaration | T-type-varbinary | VARBINARY 声明形式 | none | 5 | 5 | VARBINARY 列的声明写法 |
| fac.T-type-varbinary.deep-gen | T-type-varbinary | BINARY/VARBINARY 生成列深度场景 | none | 17 | 17 | BINARY/VARBINARY 作为生成列的来源列或结果列（VIRTUAL/STORED、恒等与非恒等表达式、INSERT/UPDATE 重算、DEFAULT、显式写入限制、索引与拒绝后状态） |
| fac.T-type-varbinary.deep-index | T-type-varbinary | BINARY/VARBINARY 索引与约束深度场景 | none | 24 | 24 | BINARY/VARBINARY 在普通索引、唯一索引、主键、前缀索引、联合索引与外键中的声明接受与运行效果 |
| fac.T-type-varbinary.deep-length | T-type-varbinary | BINARY/VARBINARY 长度与输入深度场景 | none | 38 | 38 | BINARY(M)/VARBINARY(M) 的声明长度（含省略长度、0、1、普通长度、上界与相邻值）与写入输入（NULL、空串、空格、尾空格、零字节、嵌入零、数字与数字文本、字母、多字节字符、十六进制字面量） |
| fac.T-type-varbinary.deep-trigger | T-type-varbinary | BINARY/VARBINARY 触发器深度场景 | none | 29 | 29 | BINARY/VARBINARY 普通列或生成列在 BEFORE/AFTER INSERT/UPDATE/DELETE 触发器中的读取与赋值 |
| fac.T-type-varbinary.deep-write | T-type-varbinary | BINARY/VARBINARY 写入与比较深度场景 | none | 31 | 31 | 严格/非严格模式下短值、等长、超长的写入与回读，UPDATE/DELETE、多行写入、比较、排序、唯一键与 NULL |
| fac.T-type-varbinary.value | T-type-varbinary | VARBINARY 写入值 | byte | 7 | 7 | 写入 VARBINARY 列的单个值 |
| fac.T-type-varchar.compare | T-type-varchar | VARCHAR 比较与排序 | none | 1 | 1 | VARCHAR 的比较与排序 |
| fac.T-type-varchar.context | T-type-varchar | VARCHAR 对象上下文 | none | 17 | 17 | VARCHAR 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-varchar.declaration | T-type-varchar | VARCHAR 声明形式 | none | 8 | 8 | VARCHAR 列的声明写法 |
| fac.T-type-varchar.special | T-type-varchar | VARCHAR 特有行为 | none | 1 | 1 | VARCHAR 的类型特有行为 |
| fac.T-type-varchar.value | T-type-varchar | VARCHAR 写入值 | char | 8 | 8 | 写入 VARCHAR 列的单个值 |
| fac.T-type-year.compare | T-type-year | YEAR 比较与排序 | none | 1 | 1 | YEAR 的比较与排序 |
| fac.T-type-year.context | T-type-year | YEAR 对象上下文 | none | 17 | 17 | YEAR 在生成列、索引、默认值、主键、外键、分区、触发器等上下文中的适用性 |
| fac.T-type-year.declaration | T-type-year | YEAR 声明形式 | none | 4 | 4 | YEAR 列的声明写法 |
| fac.T-type-year.value | T-type-year | YEAR 写入值 | none | 9 | 9 | 写入 YEAR 列的单个值 |
| fac.T-value-empty.input-syntax | T-value-empty | 写入语法 | none | 6 | 7 | VARBINARY(8) 单列写入时使用的字面量语法 |
| fac.shared.column-nullability | shared | 列可空性 | none | 2 | 377 | 列声明是否带 NOT NULL |
| fac.shared.column-type | shared | 列类型与声明 | none | 6 | 346 | 单列或生成列目标列的声明 |
| fac.shared.input-value | shared | 写入值 | byte | 12 | 346 | 写入列或表达式位置的单个值 |
| fac.shared.observer-function | shared | 观察函数 | none | 5 | 651 | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | shared | 会话 sql_mode | none | 3 | 2219 | 用例执行时的会话模式 |
