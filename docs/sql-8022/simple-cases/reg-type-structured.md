# 枚举、集合与 JSON 构造

[补充用例](README.md) · MySQL 8.0.22 · `reg-type-structured` · 两轮实测通过

比较 ENUM 序号、SET 声明顺序及位掩码。按路径核构造的对象和数组，区分 JSON null、缺失路径和 SQL NULL。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_struct(id INT PRIMARY KEY,e ENUM('a','b'),flags SET('x','y','z'),doc JSON) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_struct VALUES (1,'b','z,x',JSON_OBJECT('v',JSON_ARRAY(7,NULL,'甲'))),(2,'a','',JSON_OBJECT('v',JSON_ARRAY())),(3,NULL,NULL,NULL);
```

## 3 · 预期行

```sql
SELECT id,e,e+0,flags,flags+0 FROM sc_struct ORDER BY id;
```

```json
[[1, "b", 2, "x,z", 5], [2, "a", 1, "", 0], [3, null, null, null, null]]
```

## 4 · 预期行

```sql
SELECT id,JSON_TYPE(doc),JSON_TYPE(doc->'$.v'),JSON_LENGTH(doc,'$.v'),doc->>'$.v[0]',JSON_TYPE(doc->'$.v[1]'),doc->>'$.v[2]' FROM sc_struct ORDER BY id;
```

```json
[[1, "OBJECT", "ARRAY", 3, "7", "NULL", "甲"], [2, "OBJECT", "ARRAY", 0, null, null, null], [3, null, null, null, null, null, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_struct;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.3.5 enum](https://dev.mysql.com/doc/refman/8.0/en/enum.html)
- [13.3.6 set](https://dev.mysql.com/doc/refman/8.0/en/set.html)
- [13.5 json](https://dev.mysql.com/doc/refman/8.0/en/json.html)
- [14.17.2 json-creation-functions](https://dev.mysql.com/doc/refman/8.0/en/json-creation-functions.html)

关联目录项　`13-ENUM` · `13-SET` · `13-JSON` · `fn.JSON_ARRAY` · `fn.JSON_OBJECT`
