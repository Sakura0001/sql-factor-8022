# 证据索引（8.0.22）

## 最新运行

| run_id | 主题 | 开始 | 用例数 | 终态 |
|---|---|---|---|---|
| run.F-str-substring.20261215T025543Z.45c8 | F-str-substring | 2026-12-15T02:55:45Z | 291 | as_expected=291 |
| run.O-gen-index-pilot.20261215T024016Z.81e5 | O-gen-index-pilot | 2026-12-15T02:40:17Z | 4 | as_expected=4 |
| run.O-gen-target.20261215T024026Z.259f | O-gen-target | 2026-12-15T02:40:28Z | 18 | as_expected=18 |
| run.O-trigger-read-new-gen.20261215T050755Z.5fc0 | O-trigger-read-new-gen | 2026-12-15T05:07:57Z | 8 | as_expected=8 |
| run.S-prepare-context.20261215T024046Z.49bc | S-prepare-context | 2026-12-15T02:40:48Z | 18 | as_expected=15、mismatch=2、observed=1 |
| run.T-binary-padding.20261215T024056Z.1fdc | T-binary-padding | 2026-12-15T02:40:58Z | 18 | as_expected=18 |
| run.T-binary-varwidth.20261215T050841Z.501b | T-binary-varwidth | 2026-12-15T05:08:43Z | 26 | as_expected=12、observed=14 |
| run.T-binary-width.20261215T024116Z.3105 | T-binary-width | 2026-12-15T02:41:18Z | 8 | as_expected=7、observed=1 |
| run.T-charset-alias.20261215T024126Z.680e | T-charset-alias | 2026-12-15T02:41:28Z | 9 | as_expected=9 |
| run.T-charset-inventory.20261215T024136Z.c8bb | T-charset-inventory | 2026-12-15T02:41:38Z | 5 | as_expected=4、observed=1 |
| run.T-charset-pairs.20261215T024147Z.91e0 | T-charset-pairs | 2026-12-15T02:41:49Z | 280 | as_expected=279、mismatch=1 |
| run.T-type-bigint.20261215T024159Z.c96f | T-type-bigint | 2026-12-15T02:42:00Z | 43 | as_expected=36、observed=7 |
| run.T-type-binary.20261215T051112Z.faa2 | T-type-binary | 2026-12-15T05:11:14Z | 161 | as_expected=153、observed=8 |
| run.T-type-bit.20261215T024221Z.f763 | T-type-bit | 2026-12-15T02:42:23Z | 39 | as_expected=35、mismatch=1、observed=3 |
| run.T-type-blob.20261215T024242Z.e6af | T-type-blob | 2026-12-15T02:42:43Z | 27 | as_expected=24、observed=3 |
| run.T-type-blob-m-mapping.20261215T024231Z.f449 | T-type-blob-m-mapping | 2026-12-15T02:42:33Z | 13 | as_expected=13 |
| run.T-type-char.20261215T024252Z.27ad | T-type-char | 2026-12-15T02:42:53Z | 36 | as_expected=34、observed=2 |
| run.T-type-date.20261215T024302Z.3739 | T-type-date | 2026-12-15T02:43:04Z | 34 | as_expected=27、observed=7 |
| run.T-type-datetime.20261215T024312Z.3600 | T-type-datetime | 2026-12-15T02:43:14Z | 33 | as_expected=29、observed=4 |
| run.T-type-decimal.20261215T024323Z.1662 | T-type-decimal | 2026-12-15T02:43:24Z | 42 | as_expected=37、observed=5 |
| run.T-type-double.20261215T024333Z.9022 | T-type-double | 2026-12-15T02:43:34Z | 31 | as_expected=26、observed=5 |
| run.T-type-enum.20261215T024343Z.5642 | T-type-enum | 2026-12-15T02:43:45Z | 34 | as_expected=31、observed=3 |
| run.T-type-float.20261215T024353Z.6748 | T-type-float | 2026-12-15T02:43:55Z | 31 | as_expected=26、observed=5 |
| run.T-type-geometry.20261215T024404Z.74b4 | T-type-geometry | 2026-12-15T02:44:05Z | 25 | as_expected=20、observed=5 |
| run.T-type-geometrycollection.20261215T024414Z.0d1c | T-type-geometrycollection | 2026-12-15T02:44:15Z | 26 | as_expected=19、observed=7 |
| run.T-type-int.20261215T024424Z.d30f | T-type-int | 2026-12-15T02:44:26Z | 43 | as_expected=36、observed=7 |
| run.T-type-json.20261215T024434Z.1ead | T-type-json | 2026-12-15T02:44:36Z | 32 | as_expected=26、observed=6 |
| run.T-type-linestring.20261215T024445Z.52eb | T-type-linestring | 2026-12-15T02:44:46Z | 26 | as_expected=20、observed=6 |
| run.T-type-longblob.20261215T024455Z.e5b9 | T-type-longblob | 2026-12-15T02:44:56Z | 24 | as_expected=21、observed=3 |
| run.T-type-longtext.20261215T024505Z.763c | T-type-longtext | 2026-12-15T02:45:06Z | 26 | as_expected=23、observed=3 |
| run.T-type-mediumblob.20261215T024515Z.1b6e | T-type-mediumblob | 2026-12-15T02:45:17Z | 27 | as_expected=24、observed=3 |
| run.T-type-mediumint.20261215T024526Z.424a | T-type-mediumint | 2026-12-15T02:45:27Z | 43 | as_expected=36、observed=7 |
| run.T-type-mediumtext.20261215T024536Z.6497 | T-type-mediumtext | 2026-12-15T02:45:38Z | 29 | as_expected=26、observed=3 |
| run.T-type-multilinestring.20261215T024547Z.b017 | T-type-multilinestring | 2026-12-15T02:45:48Z | 26 | as_expected=19、observed=7 |
| run.T-type-multipoint.20261215T024557Z.c701 | T-type-multipoint | 2026-12-15T02:45:58Z | 26 | as_expected=19、observed=7 |
| run.T-type-multipolygon.20261215T024607Z.f7fc | T-type-multipolygon | 2026-12-15T02:46:09Z | 26 | as_expected=19、observed=7 |
| run.T-type-point.20261215T024617Z.cde2 | T-type-point | 2026-12-15T02:46:19Z | 26 | as_expected=20、observed=6 |
| run.T-type-polygon.20261215T024627Z.66e9 | T-type-polygon | 2026-12-15T02:46:29Z | 26 | as_expected=20、observed=6 |
| run.T-type-set.20261215T024638Z.5e55 | T-type-set | 2026-12-15T02:46:39Z | 33 | as_expected=29、observed=4 |
| run.T-type-smallint.20261215T024648Z.114b | T-type-smallint | 2026-12-15T02:46:50Z | 43 | as_expected=36、observed=7 |
| run.T-type-synonyms.20261215T024658Z.f15b | T-type-synonyms | 2026-12-15T02:47:00Z | 18 | as_expected=18 |
| run.T-type-text.20261215T024708Z.40c3 | T-type-text | 2026-12-15T02:47:10Z | 29 | as_expected=26、observed=3 |
| run.T-type-time.20261215T024719Z.b891 | T-type-time | 2026-12-15T02:47:20Z | 33 | as_expected=29、observed=4 |
| run.T-type-timestamp.20261215T024729Z.27a6 | T-type-timestamp | 2026-12-15T02:47:30Z | 33 | as_expected=30、observed=3 |
| run.T-type-tinyblob.20261215T024739Z.4dd3 | T-type-tinyblob | 2026-12-15T02:47:41Z | 27 | as_expected=24、observed=3 |
| run.T-type-tinyint.20261215T051100Z.5f02 | T-type-tinyint | 2026-12-15T05:11:02Z | 92 | as_expected=82、observed=10 |
| run.T-type-tinytext.20261215T024800Z.6054 | T-type-tinytext | 2026-12-15T02:48:02Z | 29 | as_expected=26、observed=3 |
| run.T-type-varbinary.20261215T051125Z.7ae4 | T-type-varbinary | 2026-12-15T05:11:26Z | 169 | as_expected=155、observed=14 |
| run.T-type-varchar.20261215T024823Z.d3e1 | T-type-varchar | 2026-12-15T02:48:24Z | 35 | as_expected=33、observed=2 |
| run.T-type-year.20261215T024833Z.fa2c | T-type-year | 2026-12-15T02:48:35Z | 31 | as_expected=26、observed=5 |
| run.T-value-empty.20261215T024843Z.0551 | T-value-empty | 2026-12-15T02:48:45Z | 7 | as_expected=7 |

## 诊断码统计（最新运行）

| 错误/警告号 | 出现次数 |
|---|---|
| 1051 | 6802 |
| 1305 | 2540 |
| 1360 | 1258 |
| 1265 | 49 |
| 1406 | 39 |
| 1170 | 32 |
| 1264 | 31 |
| 1063 | 30 |
| 3719 | 30 |
| 3778 | 30 |
| 1681 | 25 |
| 3674 | 24 |
| 1089 | 22 |
| 1064 | 21 |
| 1292 | 19 |
| 1062 | 18 |
| 1252 | 16 |
| 3728 | 16 |
| 1452 | 13 |
| 1118 | 11 |
| 1366 | 11 |
| 1074 | 9 |
| 1101 | 9 |
| 1502 | 9 |
| 1178 | 8 |
| 3037 | 8 |
| 1048 | 7 |
| 1416 | 7 |
| 1362 | 6 |
| 1363 | 6 |
| 1439 | 6 |
| 1451 | 6 |
| 3105 | 6 |
| 3720 | 6 |
| 3152 | 5 |
| 1287 | 4 |
| 1426 | 4 |
| 1003 | 2 |
| 1221 | 2 |
| 1367 | 2 |
| 3104 | 2 |
| 3106 | 2 |
| 3140 | 2 |
| 3733 | 2 |
| 3856 | 2 |
| 1075 | 1 |
| 1146 | 1 |
| 1425 | 1 |
| 1427 | 1 |
| 1441 | 1 |
| 1818 | 1 |
| 3013 | 1 |
| 3090 | 1 |
| 3819 | 1 |
