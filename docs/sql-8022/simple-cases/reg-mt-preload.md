# 索引预载、失效键名与自增零值

[补充用例](README.md) · MySQL 8.0.22 · `reg-mt-preload` · 两轮实测通过

MyISAM 保留显式零值，检查警告后改键复查。元数据与强制索引访问区分旧键、新键和从未存在的键。在原名恰为唯一前缀、多键共用前缀、精确名三种状态下比较预载和强制索引访问。成功消息不能证明缓存驻留。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。本例专用空库固定为 sc_mt_home。表按 DDL 显式选用引擎。使用目标构建的英文诊断。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION sql_mode=CONCAT_WS(',',@@sql_mode,'NO_AUTO_VALUE_ON_ZERO');
```

## 2 · 预期成功

```sql
CREATE TABLE sc_k(id INT AUTO_INCREMENT PRIMARY KEY,v INT,INDEX ix(v)) ENGINE=MyISAM;
```

## 3 · 预期成功

```sql
INSERT INTO sc_k VALUES (0,7),(1,7),(2,8);
```

## 4 · 预期行

```sql
CHECK TABLE sc_k;
```

```json
[["sc_mt_home.sc_k", "check", "warning", "Found row where the auto_increment column has the value 0"], ["sc_mt_home.sc_k", "check", "status", "OK"]]
```

## 5 · 预期成功

```sql
UPDATE sc_k SET id=3 WHERE id=0;
```

## 6 · 预期行

```sql
CHECK TABLE sc_k;
```

```json
[["sc_mt_home.sc_k", "check", "status", "OK"]]
```

## 7 · 预期行

```sql
CACHE INDEX sc_k INDEX(ix) IN default;
```

```json
[["sc_mt_home.sc_k", "assign_to_keycache", "status", "OK"]]
```

## 8 · 预期行

```sql
LOAD INDEX INTO CACHE sc_k KEY(ix) IGNORE LEAVES;
```

```json
[["sc_mt_home.sc_k", "preload_keys", "status", "OK"]]
```

## 9 · 预期成功

```sql
ALTER TABLE sc_k RENAME INDEX ix TO ix_new;
```

## 10 · 预期行

```sql
LOAD INDEX INTO CACHE sc_k KEY(ix);
```

```json
[["sc_mt_home.sc_k", "preload_keys", "status", "OK"]]
```

## 11 · 预期行

```sql
SELECT INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_k' AND INDEX_NAME<>'PRIMARY';
```

```json
[["ix_new", "v"]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_k FORCE INDEX(ix) WHERE v=7 ORDER BY id;
```

```json
[[1], [3]]
```

## 13 · 预期行

```sql
SELECT id FROM sc_k FORCE INDEX(ix_new) WHERE v=7 ORDER BY id;
```

```json
[[1], [3]]
```

## 14 · 预期错误 1176

```sql
SELECT id FROM sc_k FORCE INDEX(never_key) WHERE v=7 ORDER BY id;
```

## 15 · 预期行

```sql
LOAD INDEX INTO CACHE sc_k KEY(never_key);
```

```json
[["sc_mt_home.sc_k", "preload_keys", "Error", "Key 'never_key' doesn't exist in table 'sc_k'"], ["sc_mt_home.sc_k", "preload_keys", "status", "Operation failed"]]
```

## 16 · 预期行

```sql
LOAD INDEX INTO CACHE sc_k INDEX(ix_new);
```

```json
[["sc_mt_home.sc_k", "preload_keys", "status", "OK"]]
```

## 17 · 预期行

```sql
LOAD INDEX INTO CACHE sc_k KEY(ix_ne);
```

```json
[["sc_mt_home.sc_k", "preload_keys", "status", "OK"]]
```

## 18 · 预期行

```sql
SELECT id FROM sc_k FORCE INDEX(ix_ne) WHERE v=7 ORDER BY id;
```

```json
[[1], [3]]
```

## 19 · 预期成功

```sql
ALTER TABLE sc_k ADD INDEX ix_next(v,id);
```

## 20 · 预期行

```sql
SELECT DISTINCT INDEX_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_k' AND INDEX_NAME<>'PRIMARY' ORDER BY INDEX_NAME;
```

```json
[["ix_new"], ["ix_next"]]
```

## 21 · 预期行

```sql
LOAD INDEX INTO CACHE sc_k KEY(ix);
```

```json
[["sc_mt_home.sc_k", "preload_keys", "Error", "Key 'ix' doesn't exist in table 'sc_k'"], ["sc_mt_home.sc_k", "preload_keys", "status", "Operation failed"]]
```

## 22 · 预期错误 1176

```sql
SELECT id FROM sc_k FORCE INDEX(ix) WHERE v=7 ORDER BY id;
```

## 23 · 预期行

```sql
LOAD INDEX INTO CACHE sc_k INDEX(ix_new);
```

```json
[["sc_mt_home.sc_k", "preload_keys", "status", "OK"]]
```

## 24 · 预期成功

```sql
ALTER TABLE sc_k DROP INDEX ix_next;
```

## 25 · 预期行

```sql
SELECT id FROM sc_k FORCE INDEX(ix) WHERE v=7 ORDER BY id;
```

```json
[[1], [3]]
```

## 26 · 预期行

```sql
REPAIR LOCAL TABLE sc_k QUICK;
```

```json
[["sc_mt_home.sc_k", "repair", "status", "OK"]]
```

## 27 · 预期行

```sql
SELECT id FROM sc_k FORCE INDEX(ix_new) WHERE v=7 ORDER BY id;
```

```json
[[1], [3]]
```

## 28 · 预期行

```sql
SELECT id,v FROM sc_k ORDER BY id;
```

```json
[[1, 7], [2, 8], [3, 7]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_k;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.7.8.2 cache-index](https://dev.mysql.com/doc/refman/8.0/en/cache-index.html)
- [15.7.8.5 load-index](https://dev.mysql.com/doc/refman/8.0/en/load-index.html)
- [15.7.3.2 check-table](https://dev.mysql.com/doc/refman/8.0/en/check-table.html)
- [15.7.3.5 repair-table](https://dev.mysql.com/doc/refman/8.0/en/repair-table.html)

关联目录项　`15.7-CACHE-INDEX` · `15.7-LOAD-INDEX-INTO-CACHE` · `15.7-CHECK-TABLE` · `15.7-REPAIR-TABLE` · `15.1-AUTO-INCREMENT`
