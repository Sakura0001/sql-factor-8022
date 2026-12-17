# 从一个函数反查因子

> **唯一验收目标为 MySQL 8.0.22。** 本页全部示例和查询结果仅属历史对照，不能作为目标版本验证结果。见[任务总纲](../plan/README.md)。

以下观察来自 [MySQL 8.0.45 快照](../evidence/mysql-8.0.45/environment.json)。每一节的检索命令都可从项目根目录执行。SQL 及每步预期保存在 [逐例记录](../evidence/mysql-8.0.45/cases.jsonl)。所有十六进制结果均由数据库 HEX() 返回。

## 同一个“最后一位”究竟是什么

`python3 lookup.py function=SUBSTRING position=-1`

输入都是 `_utf8mb4'A中'`。把列值交给 `SUBSTRING(b,-1,1)` 和 `SUBSTRING(b FROM -1 FOR 1)`，两种语法在以下三例得到相同结果。

| 列定义 | 结果 HEX | 这条用例能区分什么 |
|---|---|---|
| BINARY(5) | 00 | 定长补齐后的末字节 |
| VARBINARY(5) | AD | “中”在 UTF-8 中的末字节 |
| VARCHAR(5) CHARACTER SET utf8mb4 | E4B8AD | 完整的末字符“中” |

再把位置换成 2，三者分别得到 E4、E4、E4B8AD。前一个对照区分了补齐行为，后一个对照区分了长度单位。只用英文、只测位置 1 很容易漏掉这两个区别。参见 [MySQL 字符串函数](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html) 和 [二进制字符串类型](https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html)。

**可复用的因子**包括输入来自列还是常量、定长还是变长、字节还是字符、实际长度和声明长度的关系、位置正负及语法形态。这里仅验证了列输入和长度参数为 1 的两种语法。常量、参数绑定、长度省略、表达式索引仍待验证。

## 宽度的边界依赖表结构

`python3 lookup.py family=width`

均为单列、无显式主键、InnoDB DYNAMIC、严格配置。成功项还写入了同宽的 A 并核对字节长度及等值比较。

| 类型 | 可空 | 本次成功宽度 | 本次被拒宽度 / 错误码 |
|---|---|---|---|
| BINARY | 是 | 0、1、127、254、255 | 256 / 1074 |
| VARBINARY | 是 | 0、1、255、256、32766、65531、65532 | 65533 / 1118 |
| VARBINARY | 否 | 65532、65533 | 65534 / 1118 |

对照 `python3 lookup.py family=width width=65533`。同样的声明长度，只改变 NULL 属性，结果就不同。新增列、索引、其他行格式应建立新的边界记录。宽度 0 只验证了零字节写入。参见 [MySQL 表列数与行大小限制](https://dev.mysql.com/doc/refman/8.0/en/column-count-limit.html)。

## 写入值的形态和结果

`python3 lookup.py family=value mode=strict sample=letter`

写入 'A' 后，BINARY(4) 的 HEX、字节数、末字节分别为 41000000、4、00，VARBINARY(4) 为 41、1、41。[16 个样本](../catalog/binary.json) 同时记录了 SQL 字面量和预期输入字节，null 表示 SQL NULL，空字符串表示零字节。数字 7 与文本 '7' 分开记录，便于检查隐式转换。

`python3 lookup.py family=value sample=split_utf8`

输入 `_utf8mb4'AB中'` 共 5 字节。两个 4 字节列在 strict 配置下均报 1406，随后 COUNT(*) 为 0。在 loose 配置下均有警告 1265，存储为 4142E4B8。两套模式的完整差异见环境文件。此对照能说明两套配置的结果，不能隔离其中每一个开关的作用。

## “能用生成列”要拆成多个问题

| 问题 | 本轮结果 | 查询条件 |
|---|---|---|
| 二进制列能作为表达式来源吗 | b 为两种二进制类型时，g VARCHAR(8) AS (HEX(b)) 在 VIRTUAL、STORED 两种形态下均可回读 | family=generated_source |
| 二进制类型能作为结果列吗 | b 为 VARBINARY(4)，g 为 BINARY(4) 或 VARBINARY(4)，表达式为 (b)，CREATE 与 ALTER 均成功 | family=generated_target |
| 能怎样写入 | 显式 DEFAULT 成功，更新 b 为 NULL 后 g 为 NULL，显式给 g 写 'X' 报 3105，原有行数仍为 1 | family=generated_target |
| 表达式有什么限制 | 这四组以 RAND() 为表达式的建表均报 3763 | family=generated_reject |

例如 `python3 lookup.py family=generated_target type=BINARY storage=VIRTUAL path=alter` 可读完整步骤。此处 ALTER 在空表上执行。已有数据再 ALTER、依赖链、生成列索引和外键均未验证。参考 [生成列手册](https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html)。

## 保留分歧的例子

`python3 lookup.py family=trigger ref=g`

[MySQL 8.0 CREATE TRIGGER 手册](https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html) 限制通过 NEW 或 OLD 引用生成列。本次构建在 BEFORE INSERT 中执行 `SET @seen=NEW.g`，建触发器和插入均成功。输入 X'41'，两个 BINARY(4) 生成列样例读到 41000000，两个 VARBINARY(4) 样例读到 41。四条记录均标为 review，检索时单列。对照组 `ref=b` 读取普通列。

复核时保留完全相同的建表和插入语句，换目标构建再跑。单独验证 UPDATE、OLD、对 NEW 赋值等情形。当前结果不应用作跨版本支持承诺。

## 字符集的覆盖分母

从 [CHARACTER_SETS](https://dev.mysql.com/doc/refman/8.0/en/information-schema-character-sets-table.html) 和 [COLLATIONS](https://dev.mysql.com/doc/refman/8.0/en/information-schema-collations-table.html) 取本实例对应关系。对每一对建 VARCHAR(4) 列，写入 _utf8mb4'A'，检查 CHARSET、COLLATION 和转回 utf8mb4 的 HEX 为 41，另保留原始 HEX。286 对均完成。63 例建表含弃用警告，按本专题允许的 1287、3778、4079 保留，未逐个断言弃用警告必须出现。

这个分母只描述列定义及 A 的往返。没有验证每个字符的可表示性、连接字符集、排序等价类、大小写、重音、尾空格、唯一键冲突。后续应为每种行为分别统计。列类型为 BINARY 的测试另列，不能把文本排序规则清单机械地乘到所有二进制列上。
