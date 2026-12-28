# RAND

[补充用例](README.md) · MySQL 8.0.22 · `rand` · 两轮实测通过

一次生成后保存样本，再判断同种子同位置复现和半开区间。只比较同一版本内的结果，不要求不同种子必然互异，也不据此推断均匀性。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET @sc_a=RAND(17),@sc_b=RAND(17),@sc_c=RAND(23),@sc_d=RAND();
```

## 2 · 预期行

```sql
SELECT @sc_a=@sc_b, @sc_a>=0 AND @sc_a<1, @sc_b>=0 AND @sc_b<1, @sc_c>=0 AND @sc_c<1, @sc_d>=0 AND @sc_d<1;
```

```json
[[1, 1, 1, 1, 1]]
```

## 3 · 预期行

```sql
SELECT RAND(17)=@sc_a;
```

```json
[[1]]
```

## 清理

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [14.6.2 mathematical-functions](https://dev.mysql.com/doc/refman/8.0/en/mathematical-functions.html)

关联目录项　`fn.RAND`
