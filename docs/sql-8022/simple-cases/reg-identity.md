# 表引擎转换与换名后的身份验证

[补充用例](README.md) · MySQL 8.0.22 · `reg-identity` · 两轮实测通过

用 ENGINE 核实引擎转换。用不同标记行区分同结构表交换，另查中间名称无残留。对应历史回读第 5、47 对。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。sc_a 初始显式指定 MyISAM。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_a(id INT PRIMARY KEY) ENGINE=MyISAM;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_b(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_a VALUES (11);
```

## 4 · 预期成功

```sql
INSERT INTO sc_b VALUES (22);
```

## 5 · 预期行

```sql
SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_a','sc_b','sc_mid') ORDER BY TABLE_NAME;
```

```json
[["sc_a", "MyISAM"], ["sc_b", "InnoDB"]]
```

## 6 · 预期成功

```sql
ALTER TABLE sc_a ENGINE=InnoDB;
```

## 7 · 预期行

```sql
SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_a','sc_b','sc_mid') ORDER BY TABLE_NAME;
```

```json
[["sc_a", "InnoDB"], ["sc_b", "InnoDB"]]
```

## 8 · 预期行

```sql
SELECT id FROM sc_a;
```

```json
[[11]]
```

## 9 · 预期行

```sql
SELECT id FROM sc_b;
```

```json
[[22]]
```

## 10 · 预期成功

```sql
RENAME TABLE sc_a TO sc_mid,sc_b TO sc_a,sc_mid TO sc_b;
```

## 11 · 预期行

```sql
SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_a','sc_b','sc_mid') ORDER BY TABLE_NAME;
```

```json
[["sc_a", "InnoDB"], ["sc_b", "InnoDB"]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_a;
```

```json
[[22]]
```

## 13 · 预期行

```sql
SELECT id FROM sc_b;
```

```json
[[11]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_b;
DROP TABLE sc_a;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)
- [15.1.36 rename-table](https://dev.mysql.com/doc/refman/8.0/en/rename-table.html)

关联目录项　`15.1-ALTER-TABLE` · `15.1-RENAME-TABLE`
