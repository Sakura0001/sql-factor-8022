# E（INSERT/UPDATE/DELETE/REPLACE 及其他 DML）进度笔记

批次1 | 15.2-CALL, 15.2-DELETE, 15.2-DELETE-MULTI-TABLE, 15.2-DO, 15.2-HANDLER, 15.2-IMPORT-TABLE | 已实测：CALL(call-basic, call-errors, rowcount-artifact)、DELETE(delete-single, delete-tx, delete-extra)、DELETE MULTI TABLE(delete-multi)、DO(do-basic)、HANDLER(handler-basic) | 未实测：IMPORT TABLE 完整导入（实例 secure-file-priv=NULL 且无法把 .MYD/.MYI 放进 schema 目录，只测到 1064 语法负例与 1290 前置拒绝）；HANDLER 的 MyISAM/TEMPORARY/FLUSH TABLES 分支；DELETE 的 MyISAM QUICK/LOW_PRIORITY 分支；CALL 侧 ROW_COUNT()（probe 每步后 SHOW WARNINGS 会覆盖） | 下一批：INSERT 家族 6 条
批次2 | 15.2-INSERT, 15.2-INSERT-SET, 15.2-INSERT-IGNORE, 15.2-INSERT-SELECT, 15.2-INSERT-ON-DUPLICATE-KEY-UPDATE, 15.2-INSERT-DELAYED | 已实测：INSERT(insert-basic, insert-value-ref, insert-modes)、INSERT SET(insert-set)、INSERT IGNORE(insert-ignore)、INSERT SELECT(insert-select)、INSERT ODKU(insert-odku)、INSERT DELAYED(insert-delayed) | 未实测：批量插入行大小与 max_allowed_packet（未执行，仅文档整理）；MyISAM 上 LOW_PRIORITY/HIGH_PRIORITY 的实际行为；CLIENT_FOUND_ROWS；GROUP BY/DISTINCT 在 ODKU 中的列引用；INSERT ... SELECT 的 WITH 前缀 | 下一批：LOAD DATA, LOAD XML, REPLACE, UPDATE, UPDATE MULTI TABLE（LOAD DATA/LOAD XML 用 probe 的 secure_file_priv=filedir 做真实执行）

## 待主模型复核的手册与实测分歧（累计）
- 值列表引用未赋值列：手册称不合法，8.0.22 实测被接受并写入 NULL/隐式默认值（insert-value-ref.json seq 6-11；insert-set.json seq 15-17）。
- '1999.0e-2' 类型转换：手册示例 INT/YEAR=1999、FLOAT=19.9921、DECIMAL=19.992100，8.0.22 实测 20/2020/19.99/19.990000（insert-modes.json seq 15,29,30）。
- 多行 INSERT / INSERT ... SELECT 的 NULL 入 NOT NULL：手册描述为写隐式默认值并给警告，实测仅非严格模式成立，严格模式整句 1048（insert-modes.json seq 8-9,19-20；insert-select.json seq 54-57）。
- HANDLER 脏读：手册称允许脏读，实测 InnoDB 下未读到另一连接未提交行（handler-basic.json seq 34-38）。
- INSERT ... SELECT 同表子查询：手册称不能在子查询里选目标表，实测只有 VALUES 列表里的子查询报 1093（insert-select.json seq 30-39）。
- INSERT DELAYED 与 SELECT/TABLE：手册语法骨架未列 DELAYED，实测被接受（insert-delayed.json seq 25-26）。
- 派工说明称 IMPORT TABLE 依赖 NDB，手册 15.2.6 明确只适用于非 TEMPORARY MyISAM 表。
- probe 工具副作用：每步后自动 SHOW WARNINGS，使下一步的 ROW_COUNT() 读成 -1（rowcount-artifact.json）。
批次3 | 15.2-LOAD-DATA, 15.2-LOAD-XML, 15.2-REPLACE, 15.2-UPDATE, 15.2-UPDATE-MULTI-TABLE | 已实测：LOAD DATA(load-data-basic, load-data-modes)、LOAD XML(load-xml, replace-counts)、REPLACE(replace-basic, replace-counts)、UPDATE(update-basic)、UPDATE MULTI TABLE(update-multi) | 未实测：FILE 权限不足；MyISAM 上 CONCURRENT/LOW_PRIORITY；CHARACTER SET binary 与不支持字符集；定长格式与 BLOB/TEXT；CASCADE/SET NULL 下的 REPLACE 与多表 UPDATE；CLIENT_FOUND_ROWS；多表 UPDATE 的锁范围 | 全部 17 条已建完，下一步做深度补充

## 批次3 新增的待复核分歧
- LOAD DATA 缺失字段：手册称取列默认值，实测取隐式默认值（0/空串），见 load-data-basic.json seq 39-42。
- REPLACE 新旧值完全相同时 affected=1（手册按“大于 1 即删过行”判读会误判），见 replace-basic.json seq 27、replace-counts.json seq 22。
- UPDATE 值未变时 affected=0，但 BEFORE/AFTER UPDATE 触发器仍触发（手册称“不更新该行”），见 update-basic.json seq 78-79。
- 多表 UPDATE 的 ORDER BY/LIMIT 禁用报 1221，多表 DELETE 报 1064（错误码不同，卡片勿混用）。
- LOAD XML：ROWS IDENTIFIED BY 不带尖括号不报错但 affected=0（手册要求带尖括号）；非 XML 文件被接受且 affected=0，见 load-xml.json seq 36、38。
- 派工说明称 IMPORT TABLE 依赖 NDB，手册 15.2.6 明确只适用于非 TEMPORARY MyISAM 表（已在批次1 记录）。
