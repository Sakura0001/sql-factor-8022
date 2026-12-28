# 复合语句、管理、复制与工具

本批逐支核对历史步骤、原始等级和组合判据。A/B 实测只覆盖所链接用例的具体条件。没有运行复制、插件变更或实例管理动作。用户及权限管理不在本轮范围。

[语句总表](../../README.md) · [分支索引](branches.jsonl) · [审查方法](assessment.md)

| 主题 | 原分支 | 关联实测组 |
|---|---:|---:|
| [BEGIN END](topics/15.6-BEGIN-END.md) | 6 | 3 |
| [LABELS](topics/15.6-LABELS.md) | 5 | 1 |
| [DECLARE VARIABLE](topics/15.6-DECLARE-VARIABLE.md) | 5 | 1 |
| [CASE](topics/15.6-CASE.md) | 4 | 2 |
| [IF](topics/15.6-IF.md) | 4 | 2 |
| [ITERATE](topics/15.6-ITERATE.md) | 3 | 1 |
| [LEAVE](topics/15.6-LEAVE.md) | 4 | 2 |
| [LOOP](topics/15.6-LOOP.md) | 4 | 1 |
| [REPEAT](topics/15.6-REPEAT.md) | 3 | 1 |
| [RETURN](topics/15.6-RETURN.md) | 3 | 1 |
| [WHILE](topics/15.6-WHILE.md) | 3 | 2 |
| [CLOSE](topics/15.6-CLOSE.md) | 3 | 1 |
| [DECLARE CURSOR](topics/15.6-DECLARE-CURSOR.md) | 3 | 1 |
| [FETCH](topics/15.6-FETCH.md) | 3 | 1 |
| [OPEN](topics/15.6-OPEN.md) | 3 | 1 |
| [DECLARE CONDITION](topics/15.6-DECLARE-CONDITION.md) | 6 | 2 |
| [DECLARE HANDLER](topics/15.6-DECLARE-HANDLER.md) | 7 | 4 |
| [GET DIAGNOSTICS](topics/15.6-GET-DIAGNOSTICS.md) | 7 | 2 |
| [RESIGNAL](topics/15.6-RESIGNAL.md) | 6 | 2 |
| [SIGNAL](topics/15.6-SIGNAL.md) | 5 | 4 |
| [ANALYZE TABLE](topics/15.7-ANALYZE-TABLE.md) | 9 | 1 |
| [CHECK TABLE](topics/15.7-CHECK-TABLE.md) | 9 | 3 |
| [CHECKSUM TABLE](topics/15.7-CHECKSUM-TABLE.md) | 6 | 1 |
| [OPTIMIZE TABLE](topics/15.7-OPTIMIZE-TABLE.md) | 6 | 1 |
| [REPAIR TABLE](topics/15.7-REPAIR-TABLE.md) | 5 | 2 |
| [CACHE INDEX](topics/15.7-CACHE-INDEX.md) | 8 | 1 |
| [LOAD INDEX INTO CACHE](topics/15.7-LOAD-INDEX-INTO-CACHE.md) | 6 | 1 |
| [SHOW](topics/15.7-SHOW.md) | 7 | 1 |
| [SHOW FUNCTION CODE](topics/15.7-SHOW-FUNCTION-CODE.md) | 4 | 1 |
| [SHOW PROCEDURE CODE](topics/15.7-SHOW-PROCEDURE-CODE.md) | 4 | 1 |
| [SHOW PROFILE](topics/15.7-SHOW-PROFILE.md) | 4 | 1 |
| [SHOW PROFILES](topics/15.7-SHOW-PROFILES.md) | 3 | 1 |
| [SHOW PLUGINS](topics/15.7-SHOW-PLUGINS.md) | 5 | 0 |
| [SHOW PROCESSLIST](topics/15.7-SHOW-PROCESSLIST.md) | 5 | 0 |
| [DESCRIBE](topics/15.8-DESCRIBE.md) | 5 | 1 |
| [HELP](topics/15.8-HELP.md) | 5 | 1 |
| [USE](topics/15.8-USE.md) | 5 | 2 |
| [PURGE BINARY LOGS](topics/15.4-PURGE-BINARY-LOGS.md) | 4 | 0 |
| [RESET MASTER](topics/15.4-RESET-MASTER.md) | 5 | 0 |
| [SET SQL_LOG_BIN](topics/15.4-SET-SQL-LOG-BIN.md) | 6 | 0 |
| [CHANGE MASTER TO](topics/15.4-CHANGE-MASTER-TO.md) | 9 | 0 |
| [CHANGE REPLICATION FILTER](topics/15.4-CHANGE-REPLICATION-FILTER.md) | 6 | 0 |
| [RESET REPLICA](topics/15.4-RESET-REPLICA.md) | 5 | 0 |
| [START REPLICA](topics/15.4-START-REPLICA.md) | 7 | 0 |
| [STOP REPLICA](topics/15.4-STOP-REPLICA.md) | 4 | 0 |
| [START GROUP_REPLICATION](topics/15.4-START-GROUP-REPLICATION.md) | 4 | 0 |
| [STOP GROUP_REPLICATION](topics/15.4-STOP-GROUP-REPLICATION.md) | 3 | 0 |
| [ALTER RESOURCE GROUP](topics/15.7-ALTER-RESOURCE-GROUP.md) | 4 | 0 |
| [CREATE RESOURCE GROUP](topics/15.7-CREATE-RESOURCE-GROUP.md) | 5 | 0 |
| [DROP RESOURCE GROUP](topics/15.7-DROP-RESOURCE-GROUP.md) | 3 | 0 |
| [SET RESOURCE GROUP](topics/15.7-SET-RESOURCE-GROUP.md) | 4 | 0 |
| [INSTALL COMPONENT](topics/15.7-INSTALL-COMPONENT.md) | 4 | 0 |
| [INSTALL PLUGIN](topics/15.7-INSTALL-PLUGIN.md) | 4 | 0 |
| [UNINSTALL COMPONENT](topics/15.7-UNINSTALL-COMPONENT.md) | 3 | 0 |
| [UNINSTALL PLUGIN](topics/15.7-UNINSTALL-PLUGIN.md) | 3 | 0 |
| [CLONE](topics/15.7-CLONE.md) | 4 | 0 |
| [SHOW BINARY LOGS](topics/15.7-SHOW-BINARY-LOGS.md) | 3 | 0 |
| [SHOW BINLOG EVENTS](topics/15.7-SHOW-BINLOG-EVENTS.md) | 3 | 0 |
| [SHOW MASTER STATUS](topics/15.7-SHOW-MASTER-STATUS.md) | 4 | 0 |
| [SHOW RELAYLOG EVENTS](topics/15.7-SHOW-RELAYLOG-EVENTS.md) | 4 | 0 |
| [SHOW REPLICAS](topics/15.7-SHOW-REPLICAS.md) | 3 | 0 |
| [SHOW REPLICA STATUS](topics/15.7-SHOW-REPLICA-STATUS.md) | 3 | 0 |
| [BINLOG](topics/15.7-BINLOG.md) | 5 | 0 |
| [FLUSH](topics/15.7-FLUSH.md) | 7 | 1 |
| [KILL](topics/15.7-KILL.md) | 6 | 0 |
| [RESET](topics/15.7-RESET.md) | 4 | 0 |
| [RESET PERSIST](topics/15.7-RESET-PERSIST.md) | 5 | 0 |
| [RESTART](topics/15.7-RESTART.md) | 4 | 0 |
| [SHUTDOWN](topics/15.7-SHUTDOWN.md) | 4 | 0 |
