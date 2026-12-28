# 生成列触发器 · update · BINARY(4) · VIRTUAL

[补充用例](README.md) · MySQL 8.0.22 · `reg-mx-trigger-0-0-2` · 两轮实测通过

同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。这是固定构建的历史分歧对照，不外推到其他版本。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_g(id INT PRIMARY KEY,b BINARY(4),g BINARY(4) AS (b) VIRTUAL) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
SET @x=NULL,@y=NULL;
```

## 3 · 预期成功

```sql
INSERT INTO sc_g(id,b) VALUES(1,X'41');
```

## 4 · 预期行

```sql
SELECT HEX(b),HEX(g) FROM sc_g;
```

```json
[["41000000", "41000000"]]
```

## 5 · 预期成功

```sql
CREATE TRIGGER sc_u BEFORE UPDATE ON sc_g FOR EACH ROW BEGIN SET @x=HEX(OLD.g); SET @y=HEX(NEW.g); END;
```

## 6 · 预期成功

```sql
UPDATE sc_g SET b=X'4344' WHERE id=1;
```

## 7 · 预期行

```sql
SELECT @x,@y;
```

```json
[["41000000", "43440000"]]
```

## 8 · 预期行

```sql
SELECT HEX(b),HEX(g) FROM sc_g;
```

```json
[["43440000", "43440000"]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_g;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.22 create-trigger](https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html)
- [15.1.20.8 create-table-generated-columns](https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html)

关联目录项　`15.1-CREATE-TRIGGER` · `15.1-GENERATED-COLUMN` · `13-BINARY`
