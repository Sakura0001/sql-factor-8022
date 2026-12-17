# 子代理 A（所有数据类型）进度

批次1 | 13-TINYINT,13-SMALLINT,13-MEDIUMINT,13-INT,13-BIGINT | 已实测：全部 5 条（work/evidence/A/tinyint.json、smallint.json、mediumint.json、int.json、bigint.json、numeric-extra.json） | 未实测：无；遗留：LOAD DATA、多字节数字串、非严格模式 ALTER 改 UNSIGNED、自增列重复键与上界 | 下一批：13-DECIMAL,13-FLOAT,13-DOUBLE,13-BIT
批次2 | 13-DECIMAL,13-FLOAT,13-DOUBLE,13-BIT | 已实测：全部 4 条（work/evidence/A/decimal.json、float.json、double.json、bit.json） | 未实测：无；遗留：DECIMAL 字面量长度上限精确值、FLOAT/DOUBLE 的 NaN/Inf、DOUBLE 非严格裁剪、BIT 索引排序 | 下一批：13-DATE,13-DATETIME,13-TIMESTAMP,13-TIME,13-YEAR
批次3 | 13-DATE,13-DATETIME,13-TIMESTAMP,13-TIME,13-YEAR | 已实测：全部 5 条（work/evidence/A/date.json、datetime.json、datetime-extra.json、timestamp.json、time.json、year.json） | 未实测：无；遗留：explicit_defaults_for_timestamp=0、YEAR 的 MIN/MAX 两位年份、DATE(3) 非法声明、LOAD DATA | 下一批：13-CHAR,13-VARCHAR,13-BINARY,13-VARBINARY
批次4 | 13-CHAR,13-VARCHAR,13-BINARY,13-VARBINARY | 已实测：全部 4 条（work/evidence/A/char.json、varchar.json、binary.json、varbinary.json） | 未实测：无；遗留：ASCII/UNICODE 属性、CHAR(255) utf8mb4 的 InnoDB 编码、长度前缀 1/2 字节边界、LOAD DATA | 按调度调整停止，不再领取新批次

## 交接说明（给接手 A 领域剩余条目的代理）
- 已完成 18 条：13-TINYINT、13-SMALLINT、13-MEDIUMINT、13-INT、13-BIGINT、13-DECIMAL、13-FLOAT、13-DOUBLE、13-BIT、13-DATE、13-DATETIME、13-TIMESTAMP、13-TIME、13-YEAR、13-CHAR、13-VARCHAR、13-BINARY、13-VARBINARY。
- 剩余 19 条（按 A.tsv 顺序）：13-TINYBLOB、13-BLOB、13-MEDIUMBLOB、13-LONGBLOB、13-TINYTEXT、13-TEXT、13-MEDIUMTEXT、13-LONGTEXT、13-ENUM、13-SET、13-GEOMETRY、13-POINT、13-LINESTRING、13-POLYGON、13-MULTIPOINT、13-MULTILINESTRING、13-MULTIPOLYGON、13-GEOMETRYCOLLECTION、13-JSON。
- 已有实测记录可直接引用：work/evidence/A/ 下的 tinyint/smallint/mediumint/int/bigint/numeric-extra/decimal/float/double/bit/date/datetime/datetime-extra/timestamp/time/year/char/varchar/binary/varbinary.json（每条的 evidence 字段已写明 run+seq+proves）。
- 手册页面已抓取并缓存（/tmp/mysql8022-docs），batch5 需要的页面：blob.html、enum.html、set.html、spatial-type-overview.html、spatial-reference-systems.html、creating-spatial-columns.html、populating-spatial-columns.html、fetching-spatial-data.html、gis-data-formats.html、geometry-well-formedness-validity.html、creating-spatial-indexes.html、json.html、storage-requirements.html、data-type-defaults.html。
- 尚未核对的要点（留给接手者）：13.3.4 仍写“BLOB/TEXT 不能有 DEFAULT”，与 13.6（8.0.13 起可用表达式默认值）冲突，需实测并记录；ENUM/SET 的成员上限与 (M×w)<=1020；空间类型的 SRID/axis-order（8.0.14 起）；JSON 的二进制存储与 utf8mb4。
- probe.py 注意：SELECT 原始 BINARY/BIT 字节或 CAST(bit AS CHAR) 含 0xFF 时，PyMySQL 解码失败会让 probe.py 崩溃（工具侧异常，非服务端错误），读回一律用 HEX()/OCTET_LENGTH() 包装。
- probe.py 新增的 secure_file_priv 键可用于 LOAD DATA / SELECT INTO OUTFILE 补测，本轮未使用。
