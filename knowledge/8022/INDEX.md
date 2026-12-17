# MySQL 8.0.22 测试因子知识库 · 总目录

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 全部结论均来自目标实例实测；历史 8.0.45 快照不作为结论来源。

## 覆盖概览

- 主题 51 个，用例 2219 个，终态 {"as_expected": 2005, "mismatch": 4, "observed": 210}
- 结论 1145 条：{"verified": 1032, "conflict": 28, "observed": 85}
- 复跑核对：51 个主题中 51 个最近两次封存运行逐例一致

## 主题

| 主题 | 问题 | 因子 | 等级 | 用例 | as_expected | 其他终态 | 结论 |
|---|---|---|---|---|---|---|---|
| [F-str-substring](F-str-substring.md) | SUBSTRING/SUBSTR/MID 的起点和长度 | 13 | 60 | 291 | 291 | 0 | verified 11 |
| [O-gen-index-pilot](O-gen-index-pilot.md) | 二进制生成列普通二级索引四格试点 | 2 | 4 | 4 | 4 | 0 | verified 1 |
| [O-gen-target](O-gen-target.md) | 生成列结果类型和存储方式 | 2 | 5 | 18 | 18 | 0 | verified 2 |
| [O-trigger-read-new-gen](O-trigger-read-new-gen.md) | 插入前读取 NEW.g 的版本复核 | 3 | 6 | 8 | 8 | 0 | conflict 1、verified 1 |
| [S-prepare-context](S-prepare-context.md) | 8.0.22 预处理参数类型推导 | 3 | 8 | 18 | 15 | 3 | conflict 1、observed 1、verified 8 |
| [T-binary-padding](T-binary-padding.md) | 定长与变长的短值保存 | 1 | 9 | 18 | 18 | 0 | verified 3 |
| [T-binary-varwidth](T-binary-varwidth.md) | VARBINARY 行宽上界与可空性 | 2 | 16 | 26 | 12 | 14 | observed 3、verified 1 |
| [T-binary-width](T-binary-width.md) | BINARY 声明宽度与写满 | 1 | 8 | 8 | 7 | 1 | observed 1、verified 2 |
| [T-charset-alias](T-charset-alias.md) | utf8、utf8mb3 和 utf8mb4 原名映射 | 2 | 9 | 9 | 9 | 0 | observed 2、verified 5 |
| [T-charset-inventory](T-charset-inventory.md) | 目标实例字符集与排序规则全量清单 | 2 | 7 | 5 | 4 | 1 | observed 2、verified 1 |
| [T-charset-pairs](T-charset-pairs.md) | 所有有效字符集与排序规则配对的建列往返 | 2 | 273 | 280 | 279 | 1 | conflict 1、observed 1、verified 1 |
| [T-type-bigint](T-type-bigint.md) |  | 5 | 43 | 43 | 36 | 7 | observed 1、verified 26 |
| [T-type-binary](T-type-binary.md) |  | 22 | 256 | 161 | 153 | 8 | conflict 9、observed 7、verified 133 |
| [T-type-bit](T-type-bit.md) |  | 5 | 32 | 39 | 35 | 4 | conflict 1、observed 2、verified 24 |
| [T-type-blob](T-type-blob.md) |  | 4 | 27 | 27 | 24 | 3 | observed 1、verified 17 |
| [T-type-blob-m-mapping](T-type-blob-m-mapping.md) |  | 1 | 13 | 13 | 13 | 0 | verified 2 |
| [T-type-char](T-type-char.md) |  | 5 | 36 | 36 | 34 | 2 | observed 1、verified 20 |
| [T-type-date](T-type-date.md) |  | 4 | 34 | 34 | 27 | 7 | conflict 1、observed 2、verified 19 |
| [T-type-datetime](T-type-datetime.md) |  | 4 | 33 | 33 | 29 | 4 | conflict 1、observed 1、verified 22 |
| [T-type-decimal](T-type-decimal.md) |  | 5 | 42 | 42 | 37 | 5 | observed 2、verified 20 |
| [T-type-double](T-type-double.md) |  | 4 | 31 | 31 | 26 | 5 | observed 3、verified 19 |
| [T-type-enum](T-type-enum.md) |  | 5 | 34 | 34 | 31 | 3 | observed 1、verified 19 |
| [T-type-float](T-type-float.md) |  | 4 | 31 | 31 | 26 | 5 | observed 3、verified 19 |
| [T-type-geometry](T-type-geometry.md) |  | 4 | 25 | 25 | 20 | 5 | observed 1、verified 16 |
| [T-type-geometrycollection](T-type-geometrycollection.md) |  | 4 | 26 | 26 | 19 | 7 | observed 2、verified 15 |
| [T-type-int](T-type-int.md) |  | 5 | 43 | 43 | 36 | 7 | observed 1、verified 26 |
| [T-type-json](T-type-json.md) |  | 4 | 32 | 32 | 26 | 6 | observed 3、verified 16 |
| [T-type-linestring](T-type-linestring.md) |  | 4 | 26 | 26 | 20 | 6 | observed 1、verified 16 |
| [T-type-longblob](T-type-longblob.md) |  | 4 | 24 | 24 | 21 | 3 | observed 2、verified 16 |
| [T-type-longtext](T-type-longtext.md) |  | 4 | 26 | 26 | 23 | 3 | observed 2、verified 17 |
| [T-type-mediumblob](T-type-mediumblob.md) |  | 4 | 27 | 27 | 24 | 3 | observed 1、verified 17 |
| [T-type-mediumint](T-type-mediumint.md) |  | 5 | 43 | 43 | 36 | 7 | observed 1、verified 26 |
| [T-type-mediumtext](T-type-mediumtext.md) |  | 4 | 29 | 29 | 26 | 3 | observed 1、verified 18 |
| [T-type-multilinestring](T-type-multilinestring.md) |  | 4 | 26 | 26 | 19 | 7 | observed 2、verified 15 |
| [T-type-multipoint](T-type-multipoint.md) |  | 4 | 26 | 26 | 19 | 7 | observed 2、verified 15 |
| [T-type-multipolygon](T-type-multipolygon.md) |  | 4 | 26 | 26 | 19 | 7 | observed 2、verified 15 |
| [T-type-point](T-type-point.md) |  | 4 | 26 | 26 | 20 | 6 | observed 1、verified 16 |
| [T-type-polygon](T-type-polygon.md) |  | 4 | 26 | 26 | 20 | 6 | observed 1、verified 16 |
| [T-type-set](T-type-set.md) |  | 5 | 33 | 33 | 29 | 4 | observed 1、verified 22 |
| [T-type-smallint](T-type-smallint.md) |  | 5 | 43 | 43 | 36 | 7 | observed 1、verified 26 |
| [T-type-synonyms](T-type-synonyms.md) |  | 2 | 18 | 18 | 18 | 0 | verified 3 |
| [T-type-text](T-type-text.md) |  | 4 | 29 | 29 | 26 | 3 | observed 1、verified 18 |
| [T-type-time](T-type-time.md) |  | 4 | 33 | 33 | 29 | 4 | observed 1、verified 21 |
| [T-type-timestamp](T-type-timestamp.md) |  | 5 | 33 | 33 | 30 | 3 | observed 1、verified 25 |
| [T-type-tinyblob](T-type-tinyblob.md) |  | 4 | 27 | 27 | 24 | 3 | observed 1、verified 17 |
| [T-type-tinyint](T-type-tinyint.md) |  | 11 | 92 | 92 | 82 | 10 | conflict 2、observed 4、verified 70 |
| [T-type-tinytext](T-type-tinytext.md) |  | 4 | 29 | 29 | 26 | 3 | observed 1、verified 18 |
| [T-type-varbinary](T-type-varbinary.md) |  | 22 | 265 | 169 | 155 | 14 | conflict 9、observed 14、verified 134 |
| [T-type-varchar](T-type-varchar.md) |  | 5 | 35 | 35 | 33 | 2 | observed 1、verified 20 |
| [T-type-year](T-type-year.md) |  | 4 | 31 | 31 | 26 | 5 | observed 2、verified 19 |
| [T-value-empty](T-value-empty.md) | NULL、空串和零字节的身份 | 1 | 6 | 7 | 7 | 0 | verified 3 |

## 文档

- [因子总表](factors.md) · [结论总表](claims.md) · [缺口清单](gaps.md) · [证据索引](evidence.md)
- 机器可读汇总：[knowledge.json](knowledge.json)

## 怎么读

1. 先看主题文档第 1 节（问题与范围）与第 3 节（已验证结论）；
2. 结论必须连同条件、`run_id` 与用例引用一起引用；
3. `observed` 只能作为观察，`conflict` 必须人工复核，两者都不能当作事实；
4. 证据按用途分开：支持 / 观察 / 反证 / 准备 / 跳过 / 回查；
标注“跳过（未执行）”的步骤没有执行结果，不得当作执行成功；
5. 未覆盖范围以主题文档第 1 节“排除”与第 6 节为准。

## 分区

- **知识区**（本目录 `knowledge/`、`catalog/`、`plans/`、`evidence/`、`claims/`、`reviews/`）：知识本身
- **工具区**（`lab/`、`tools/`、`build/`）：用于生成、验证与检索知识的程序，可重建，不承载知识
