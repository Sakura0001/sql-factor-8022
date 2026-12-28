# 定长、变长、二进制和多字节字符串

[补充用例](README.md) · MySQL 8.0.22 · `reg-type-strings` · 两轮实测通过

用十六进制区分定长补零、BLOB 内部零字节和文本尾空格。验证多字节截取、大小写、空串和 NULL 传播。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION sql_mode='STRICT_ALL_TABLES';
```

## 2 · 预期成功

```sql
CREATE TABLE sc_str(id INT PRIMARY KEY,b BINARY(4),c CHAR(4),v VARCHAR(4),raw_b BLOB,body TEXT) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 3 · 预期成功

```sql
INSERT INTO sc_str VALUES (1,X'41','A ','A ',X'410042','甲b乙'),(2,X'','','',X'',''),(3,NULL,NULL,NULL,NULL,NULL);
```

## 4 · 预期行

```sql
SELECT id,HEX(b),HEX(c),HEX(v),HEX(raw_b),CHAR_LENGTH(body),OCTET_LENGTH(body) FROM sc_str ORDER BY id;
```

```json
[[1, "41000000", "41", "4120", "410042", 3, 7], [2, "00000000", "", "", "", 0, 0], [3, null, null, null, null, null, null]]
```

## 5 · 预期行

```sql
SELECT id,CONCAT(c,'/',v),UPPER(body),SUBSTR(body,2,2),SUBSTR(body,-1) FROM sc_str ORDER BY id;
```

```json
[[1, "A/A ", "甲B乙", "b乙", "乙"], [2, "/", "", "", ""], [3, null, null, null, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_str;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.3.3 binary-varbinary](https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html)
- [13.3.2 char](https://dev.mysql.com/doc/refman/8.0/en/char.html)
- [13.3.4 blob](https://dev.mysql.com/doc/refman/8.0/en/blob.html)
- [14.8 string-functions](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html)

关联目录项　`13-BINARY` · `13-CHAR` · `13-VARCHAR` · `13-BLOB` · `13-TEXT` · `fn.CONCAT` · `fn.UPPER` · `fn.SUBSTR`
