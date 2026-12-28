"""Build reviewed copies without editing the deliveries."""
import json
from pathlib import Path
import os
import re

FEATURES = {
    '15.1-ALTER-TABLE-PARTITION': 'partitioning.md',
    '15.1-FOREIGN-KEY': 'foreign-keys.md',
    '15.1-CREATE-VIEW': 'views.md',
    '15.1-ALTER-VIEW': 'views.md',
    '15.1-DROP-VIEW': 'views.md',
}
NOTES = {
    '15.1-ALTER-DATABASE': 'A1 的 c2 随原表默认字符集。新表才继承修改后的库默认。B5 仅绑定 3503。',
    '15.1-CREATE-DATABASE': 'B4 的 3185 限对应环境。B8 仅观察，事务内只执行一次目标 DDL。',
    '15.1-DROP-DATABASE': 'B3 历史仅查库未恢复。把建表移到事务前，用另一库的事务行检查提交。',
    '15.1-ATOMIC-DDL': 'T4 分别核对普通表行能否回滚和临时表对象是否恢复。',
    '15.1-CREATE-TABLE-LIKE': 'L2 对比原表和副本的约束名、表达式与引用。新生成表达式单列。',
    '15.1-CREATE-TABLE-SELECT': 'S2 按输入 seq 排序并反转冲突顺序。B3 仅绑定 1062。',
    '15.1-CREATE-TEMPORARY-TABLE': 'M2 历史未插入临时行。新增写入 7 需另验。',
    '15.1-DROP-TABLE': 'D1 逐表检查残留。D4 分开记录失败和成功附带的 Note。',
    '15.1-RENAME-TABLE': 'R2 两次成功码无法证明外键和 CHECK 名称已更新。',
    '15.1-TRUNCATE-TABLE': 'Q3 清空子表仍保留外键，删除约束后另验父表截断。',
    '15.1-ALTER-TABLE-PARTITION': 'P2 按实际分区行集判断。B5 的 1736 和另一次观察的 1731 初态不同。',
    '15.1-FOREIGN-KEY': 'F2 的父键 1 是操作目标，2 是被引用的对照，3 未被引用。B12 只绑定建表成功。外键 B9 仅供定位。',
    '15.1-CREATE-VIEW': 'B3 只绑定 UPDATE 成功。B8 的 1368 对应带 GROUP BY 和检查选项的视图。',
    '15.1-ALTER-VIEW': 'A3c 的三组逐层检查是手册预期。B4 的 1368 依赖当时的 TEMPTABLE 视图。',
    '15.1-DROP-VIEW': 'B1 与 B4 共用一次有依赖的删除操作。无依赖情形另设初态。',
    '15.1-CREATE-TRIGGER': 'T5 的 UPDATE 日志含旧值与新值。按前缀计数后再核完整标签。',
    '15.1-DROP-TRIGGER': 'R2 分开检查首次回滚和删除后的回滚。R3 先确认默认库再测试无限定名删除。',
}


def lifecycle(name, text, branches):
    if name == 'README.md':
        text += '\n建库 B8、删库 B3 的独立对照均在事务内写入第二行，建表在事务前完成。历史记录和新预期分列。\n'
    for action, number, setup, ddl, state in (
        ('CREATE', '8', '确认 d_db 不存在', 'CREATE DATABASE d_db', '有 d_db'),
        ('DROP', '3', '先执行 CREATE DATABASE d6; CREATE TABLE d6.t6(a INT)', 'DROP DATABASE d6', '无 d6，TABLES 无 d6.t6'),
    ):
        sid = '15.1-' + action + '-DATABASE'
        check = (f'同一会话在独立测试环境，{setup}。在另一个空库 keep_db 建表 '
                 'CREATE TABLE keep_db.s(a INT PRIMARY KEY) ENGINE=InnoDB; INSERT INTO keep_db.s VALUES (1); COMMIT; '
                 f'START TRANSACTION; INSERT INTO keep_db.s VALUES (2); {ddl}; ROLLBACK; '
                 f'SELECT a FROM keep_db.s ORDER BY a; 预期为 1、2，另查 SCHEMATA {state}。'
                 '独立初态仅省去目标 DDL，回滚后应只有 1。核对后清理本例新建且尚存的库。仅观察，不升级。')
        if name in ('branches.jsonl', sid + '.md'):
            old = branches[sid + '#B' + number]['next_check'].rstrip('。')
            assert text.count(old) == 1, (name, sid)
            text = text.replace(old, check.rstrip('。'))
        if name == sid + '.md':
            prefix = '- **B' + number + '（observed）**：'
            text, n = re.subn('^' + re.escape(prefix) + '.*$', prefix + check, text, flags=re.M)
            assert n == 1
    text = text.replace('库不会恢复，说明 DDL 隐式提交且不可回滚', '库未恢复。第 44 步还有建表且未读事务行，不能单独证明 DROP 的提交效果')
    text = text.replace('B3 须写 CREATE TABLE d6.t6(a INT) 并发/临时表另列', 'B3 独立对照在事务前建 d6.t6，事务内只删库。并发与临时表另列')
    if name.endswith('ATOMIC-DDL.md'):
        text = text.replace('再对照 `START TRANSACTION; INSERT INTO t2 VALUES (3); TRUNCATE TABLE t2; ROLLBACK;`（普通表 TRUNCATE 隐式提交，不恢复）',
                            '另从 t2 只有 (1) 的初态预建普通 InnoDB 表 tr(x INT) 并提交一行，再对照 `START TRANSACTION; INSERT INTO t2 VALUES (3); TRUNCATE TABLE tr; ROLLBACK;`（预期 t2 有 1、3 且 tr 为空）')
    if name.endswith('CREATE-TABLE-LIKE.md'):
        text = text.replace('parent(id INT PRIMARY KEY) INSERT (1)', 'CREATE TABLE parent(id INT PRIMARY KEY) ENGINE=InnoDB; INSERT INTO parent VALUES (1);')
        text = re.sub(r'^(SELECT CONSTRAINT_NAME,CHECK_CLAUSE .*;)\n\1$', r'\1', text, flags=re.M)
        text = text.replace('且均为 `(c>0)`', '且表达式规范化后均为 `(c>0)`')
    if name.endswith('CREATE-TABLE-SELECT.md'):
        text = text.replace('dup_src(seq INT,', 'dup_src(seq INT PRIMARY KEY,')
        text = text.replace('-- 1062\nSELECT COUNT(*)', '-- 1062\nSHOW WARNINGS;\nSELECT COUNT(*)')
        text = text.replace('独立空库 `d01c_ct1`', '确认会话启用严格模式且目标引擎为 InnoDB，独立空库 `d01c_ct1`')
    if name.endswith('CREATE-TEMPORARY-TABLE.md'):
        text = text.replace('绑定 #46：期望 0（写 7 行回滚）', '新预期 0（写 7 后回滚），历史 #46 未写 7')
    return text


def render(root, folder, files):
    source = root / folder
    if source.name in ('d01cr1', 'd02br1'):
        branches = {b['branch_id']: b for b in map(json.loads, (source/'branches.jsonl').read_text().splitlines())}
    target = root / 'docs/sql-8022/core' / source.name
    for name in files:
        old = root / name
        if source not in old.parents:
            continue
        new = target / old.relative_to(source)
        text = old.read_text(encoding='utf8')
        # Keep local links within the reviewed copy and external references at their source.
        def relink(match):
            href = match.group(1)
            if href.startswith(('https:', 'http:', '#')):
                return match.group(0)
            path, sep, anchor = href.partition('#')
            dest = (old.parent / path).resolve()
            if source in dest.parents:
                return match.group(0)
            return '](' + os.path.relpath(dest, new.parent) + sep + anchor + ')'

        if old.suffix == '.md':
            text = re.sub(r'\]\(([^)\n]+)\)', relink, text)
            first, rest = text.split('\n', 1)
            text = first + '\n\n> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。\n' + rest
        replacements = {
            '各 id=1（被引用）与 id=2（未引用）': '各 id=1（目标）、id=2（被引用对照）、id=3（未引用）',
            '再删未引用 id=2': '另从初态删除未引用 id=3',
            '分区父表 1506': '分区子表 1506',
            '| 分区父表 | 1506': '| 分区子表 | 1506',
            '真实动作：插 `(1)` 后 `DELETE parent WHERE id=1` 报 1451、子行保留': 'R2/readback/foreign-key.json 第 23–24 步删除父键 30 报 1451、子键仍为 30',
            '真实动作插 `(1)` 后 `DELETE parent WHERE id=1` 报 1451、子行保留': '历史删除父键 30 报 1451、子键仍为 30，F3 改用键 1 待验',
            '历史真实动作：1451；c_setdef 行保留': '键 1 为对照候选，预期 1451，另查 c_setdef 仍有 1',
            '真实动作：删除被引用父行按 RESTRICT 1451，c_setdef 保留（历史 `foreign-key.json#83–86` 的观察）': 'R2/readback/foreign-key.json 第 23–24 步删除父键 30 报 1451，child9 中仍有子键 30。B/foreign-key.json 第 83–86 步是历史观察。c_setdef 使用键 1，尚未复测',
            '与手册不一致，待主模型复核': '与手册不一致，保留差异',
            '需主模型复核手册': '保留手册差异',
            "WHERE tag='update' AND n=2": "WHERE tag LIKE 'update %' AND n=2",
            'p3 定义仍在且 `TABLE_ROWS=0`': 'p3 定义仍在且 `SELECT COUNT(*) FROM t1 PARTITION (p3)` 为 0，TABLE_ROWS 只作参考',
            'R1 交换 run #22–23 的绑定步骤，属 B5': 'R1 第 22 步为准备，第 23 步绑定 1736',
            '复现历史 `CREATE VIEW v_agg AS SELECT COUNT(*)... WITH CHECK OPTION`': '历史 `CREATE VIEW v_grp AS SELECT a,COUNT(*) AS c FROM vt GROUP BY a WITH CHECK OPTION`',
            '嵌套视图上 LOCAL 只检查外层条件': '本例下层未声明检查选项，LOCAL 只强制外层条件',
            '仅查本层 v>5': '下层未声明检查选项，此处只强制 v>5',
            '（不检查下层）': '（下层未声明检查选项）',
        }
        if source.name == 'd01cr1':
            text = lifecycle(old.name, text, branches)
        elif source.name == 'd02br1':
            text = update_examples(old.name, text, branches)
        elif source.name == 'd02ar1':
            text = insert_examples(old.name, text)
        else:
            for before, after in replacements.items():
                text = text.replace(before, after)
        if old.name == '15.1-FOREIGN-KEY.md':
            # Read both sides before rollback and check restoration after each operation.
            parents = 'SELECT id FROM p1 ORDER BY id; SELECT id FROM p2 ORDER BY id;'
            children = 'SELECT pid FROM c1 ORDER BY pid; SELECT pid FROM c2 ORDER BY pid;'
            text = text.replace('ROLLBACK;\nSELECT id FROM p1', parents+'\n'+children+'\nROLLBACK;\nSELECT id FROM p1', 1)
            text = text.replace('ROLLBACK;\nSELECT pid FROM c1', parents+'\n'+children+'\nROLLBACK;\n'+parents+'\nSELECT pid FROM c1', 1)
        new.parent.mkdir(parents=True, exist_ok=True)
        if not new.exists() or new.read_bytes() != text.encode('utf8'):
            new.write_text(text, encoding='utf8')
    return target.relative_to(root).as_posix()


NOTES.update({
    '15.2-INSERT': 'B4 第 17 步仅成功，18 的数值另列。B7 两次成功及行集不证明优先调度。',
    '15.2-INSERT-IGNORE': 'G1、G3 的行集和错误有判据。警告及影响行数需从诊断与语句响应另取。',
    '15.2-INSERT-ON-DUPLICATE-KEY-UPDATE': 'O1 先改值再重复同值。B12 仅绑定空表开始时第 61 步成功。第 62 步为观察。',
    '15.2-INSERT-SELECT': 'S3 分开全冲突与反转输入。B5、B9 的计数不证明胜出行。',
    '15.2-INSERT-SET': 'T2 分开验证省略无默认值的必填列、显式 NULL、显式默认值与非严格模式。',
    '15.2-REPLACE': 'B2 绑定默认值加一的结果。B5 的触发器日志仅供参考，B6 以单列父表核对 1451。',
})


def insert_examples(name, text):
    # The delivery is hash-pinned. Apply the same terminology to pages and JSONL.
    edits = {
        '日期转换': '数值与 YEAR 转换',
        'VALUES 仅 ODKU 上下文': '区分参数 1 与列引用 v',
        'VALUES() 仅 ODKU 上下文': 'VALUES(v) 在冲突更新之外另查 NULL',
        '（B1 2 步；B2 3 步含两行集）': '（B1 2 步，B2 3 步含一个两行结果）',
        'B3 绑定 5 步（含 0 行/警告/1748/行）': 'B3 绑定两次成功、空集、一行结果和 1748，未绑定警告或影响行数',
        'B1 绑定行/LAST_INSERT_ID': 'B1 绑定行、LAST_INSERT_ID 与列数错误 1136',
        'B1 绑定重复键忽略（1062 警告/0 行）': 'B1 绑定两次成功、对应行集和无 IGNORE 的 1062 错误，警告与影响行数另验',
        'B1 绑定 5 步（重复行/警告/0 写入等）': 'B1 绑定两次成功、两行和三行结果及无 IGNORE 的 1062，未绑定警告或影响行数',
        '后读目标行/影响行数，紧接 SHOW WARNINGS（再读表）': '后先读响应影响行数，紧接 SHOW WARNINGS 再读表',
        'B3/B6 仅成功码': 'B3 仅成功码，B6 绑定成功、单行 (1,10) 及 LAST_INSERT_ID()=1',
        'B7/B12 行集': 'B7 行集及 1748，B12 的行集待验',
        'INSERT...WITH 成功、WITH...INSERT 1064、TABLE 成功': 'INSERT...WITH 成功、读回 (5,50)、WITH...INSERT 1064',
        'TABLE 别名/PARTITION、IF NOT EXISTS/OR REPLACE、': 'TABLE 别名/PARTITION、',
        'B5 历史初态': '参照 B5，刻意改源值',
        'src(id INT PK,v INT)': 'src(id INT PRIMARY KEY,v INT)',
        'SELECT v FROM src WHERE id<3：核对 t': 'SELECT v FROM src WHERE id<3 ORDER BY id（源 id 唯一，自增步长及偏移为 1）：核对 t',
        '建 dst 与 src 插 (1,10),(2,20)': '建空 dst(id PK,v) 与 src(id PK,v)，仅 src 插 (1,10),(2,20)',
        'B8 绑定 2 行': 'B8 绑定一行 NULL 与 1064',
        'B2 绑定 3 步（两行集）': 'B2 在同一张表绑定两次成功和一个两行结果，分库对照另验',
        '同句省略无默认列：仅成功（#27 绑定）': '新例省略无默认列，历史 #27 对 sset 仅绑定成功',
        'R2/r2-replace #3–5 绑定': 'R2/r2-replace #3 建表，#4–5 绑定',
        'R2/r2-replace#3–5 绑定': 'R2/r2-replace#3 建表，#4–5 绑定',
        'BI(10)/BD(old 10)': 'BI(new 20)/BD(old 10)',
        'BI(旧/新值)': 'BI(NEW)',
        '日志 BI/BD/AD/AI（按 seq 与 OLD/NEW）': '日志 BI(NEW 20)/BD(OLD 10)/AD(OLD 10)/AI(NEW 20)，按 seq 核对',
        '日志 BI/BU(old 10,new 11)': '日志 BI(new 20)/BU(old 10,new 11)',
        'BI/BU(10->11)': 'BI(new 20)/BU(10->11)',
        'gc STORED AS(v*2)': 'gc INT AS(v*2) STORED',
        '与分区 pt(p0<3,p1<MAXVALUE)': '与分区 pt(id INT PRIMARY KEY,v INT) RANGE(id) (p0<3,p1<MAXVALUE)',
        '与分区 `pt RANGE(id) p0<3,p1<MAXVALUE`': '与分区 `pt(id INT PRIMARY KEY,v INT) RANGE(id) p0<3,p1<MAXVALUE`',
        'CREATE TEMPORARY TABLE tt(id PK,v)': 'CREATE TEMPORARY TABLE tt(id INT PRIMARY KEY,v INT)',
        '@@auto_increment_increment/offset': '@@auto_increment_increment, @@auto_increment_offset',
        '两个独立会话 A（严格）、B（非严格）': '两个独立会话 A（严格，独立空库 d02a_set2a）、B（非严格，独立空库 d02a_set2b）',
        '两会话各自 `SET SESSION sql_mode` 并记录原值，结束恢复': '两会话各自先保存 @@SESSION.sql_mode，A 设 STRICT_TRANS_TABLES，B 设空字符串，结束恢复',
        'SELECT id,k FROM ai; INSERT INTO ai(k) VALUES (5); SELECT': 'SELECT id,k FROM ai;\nINSERT INTO ai(k) VALUES (5);\nSELECT',
        '同值 (1,50) 不变；读响应/警告': '改值，11 变为 50\nSELECT id,v FROM u ORDER BY id;\nINSERT INTO u VALUES (1,50) ON DUPLICATE KEY UPDATE v=VALUES(v); -- 再执行一次才是同值',
        'B2 新增 `(2,50)`、同值 `(1,50)` 行不变': 'B2 新增 `(2,50)`，id=1 首次从 11 改为 50，再次写 50 时值不变',
        '失败后先查：目标/源表': '失败先记录错误响应，立即读 SHOW WARNINGS，然后查目标/源表',
        '确认无半成品/无部分写入/无错误替换': '按引擎逐项判断残留，非事务表须另查部分写入',
    }
    for old, new in edits.items():
        if '\n' in new and not name.endswith('.md'):
            continue
        text = text.replace(old, new)
    if not name.startswith('15.2-'):
        return text
    header, examples = text.split('## 对照 SQL 与独立预期', 1)
    # Give the two trigger examples fully specified setup, outside the measured writes.
    if name.endswith(('KEY-UPDATE.md', 'REPLACE.md')):
        table, log, event = ('r', 'rlog', 'DELETE') if name.endswith('REPLACE.md') else ('tr', 'tlog', 'UPDATE')
        triggers = []
        for action in ('INSERT', event):
            ident = 'OLD.id' if action == 'DELETE' else 'NEW.id'
            old = 'NULL' if action == 'INSERT' else 'OLD.v'
            new = 'NULL' if action == 'DELETE' else 'NEW.v'
            for timing in ('BEFORE', 'AFTER'):
                tag = timing[0] + action[0]
                triggers.append(f"CREATE TRIGGER {table}_{tag} {timing} {action} ON {table} FOR EACH ROW "
                                f"INSERT INTO {log}(ev,id,old_v,new_v) VALUES ('{tag}',{ident},{old},{new});")
        pos = examples.index('**动作**', examples.index('### '+('R2' if event == 'DELETE' else 'O2')))
        examples = (examples[:pos] + '在上述空表上定义四个触发器，每个只建一次。\n\n```sql\n'
                    + '\n'.join(triggers) + '\n```\n\n' + examples[pos:])
    # Limit diagnostic insertion to reviewed action blocks, never syntax sketches.
    def diagnostics(match):
        return re.sub(r'^(?:(?:INSERT|REPLACE) INTO |INSERT IGNORE INTO |WITH cte AS ).*?;[^\n]*$',
                      lambda m: m[0] + '\nSHOW WARNINGS;', match[0], flags=re.M)
    examples = re.sub(r'```sql\n.*?\n```', diagnostics, examples, flags=re.S)
    setup = ('\n\n各例使用独立空测试库。固定自增编号的对照先保存会话步长和偏移，均设为 1，'
             '记录 innodb_autoinc_lock_mode，排除并发写入，结束恢复。先取目标响应再读诊断，'
             '预期错误后仍需继续观察。多会话使用各自的连接。\n')
    return header + '## 对照 SQL 与独立预期' + setup + examples

NOTES.update({
    '15.2-UPDATE': 'B2 第 27 步仅绑定成功。连续操作和重置后两种赋值顺序分开。B11 保持 observed。',
    '15.2-UPDATE-MULTI-TABLE': 'B2 同值来源无法证明只更新一次。B8 第 45 步只绑定成功，非空连接另设对照。',
    '15.2-DELETE': 'B4 按日志顺序复核。B9 无 v 索引，与 B13 主键点删分开，均为 observed。',
    '15.2-DELETE-MULTI-TABLE': 'B1 只核三表计数，B2 只核 t1 行集。B7 和 B9 的读回未绑定。',
    '15.2-LOAD-DATA': '样本为独立设计。B3 自读 1093 和 B12 相关列 1054 分开，B6 与 B8 区分客户端和服务端。',
})


def update_examples(name, text, branches):
    # The same next_check appears in the machine-readable branch and topic.
    checks = {
        'UPDATE#B11': 'observed。InnoDB 主键 ul(id INT PRIMARY KEY,v INT) 提交 (1,10),(2,20)。c2 RR 显式开启事务，UPDATE ul SET v=11 WHERE id=1。c3 READ COMMITTED 每次普通读用新快照，SELECT * FROM ul WHERE id=1 仍为 (1,10)。有权限时 c2 核 data_locks。c3 独立提交 UPDATE ul SET v=0 WHERE id=2。c2 COMMIT 后 c3 按 id 读 (1,11),(2,0)。从初态重做改为 c2 ROLLBACK，预期 (1,10),(2,0)。同键另测 c3 更新 id=1，锁等待上限 2 秒，超时显式回滚，c2 释放后重试再回滚。记录索引、锁和读时点，恢复会话条件，不外推范围锁。',
        'DELETE#B9': 'observed。E/delete-tx 第 3 步 t(id INT PRIMARY KEY AUTO_INCREMENT,v INT) ENGINE=InnoDB，v 无索引。提交 v=10,20,30,40,50，编号 1..5。两端 RR，普通读首次建立快照。c1 START TRANSACTION 后 DELETE FROM t WHERE id=1，c1 读 4，c2 读 5，c1 ROLLBACK 后均 5。另从初态 c1 删除 v=20 未提交，c2 显式事务 INSERT INTO t(v) VALUES (99)，锁等待 2 秒，历史 #19 为 1205，#20 计数 5。独立复验超时后 c2 显式回滚，c1 回滚释放，c2 另开事务重试并回滚，核五行。另做提交对照及 #25–31 删空回滚，核自增缺口。记录锁与快照，恢复会话条件。B13 主键点删另计。',
        'DELETE#B13': 'observed。InnoDB 主键 dl(id INT PRIMARY KEY,v INT) 提交 (1,1),(2,2),(3,3)。c2 RR 开事务 DELETE FROM dl WHERE id=2。c3 READ COMMITTED 普通读新快照仍见 (2,2)。有权限时 c2 核 data_locks。c3 独立提交 UPDATE dl SET v=0 WHERE id=3。c2 COMMIT 后 c3 按 id 读 (1,1),(3,0)。重置后改为 c2 ROLLBACK 则读 (1,1),(2,2),(3,0)。同键等待另设 c3 删除 id=2，限定 2 秒，超时显式回滚，c2 回滚后重试再回滚。记录锁及读时点，恢复变量，不外推范围锁。',
        'LOAD-DATA#B3': "独立样本 t.csv=(1,10),(2,20),(3,30)。三个空表 f_var、f_disc、f_const 均为 (id INT,v INT,s VARCHAR(5) DEFAULT 'z')。#49–50 用 (id,@v) SET v=@v*10,s='x' 得 (1,100,'x'),(2,200,'x'),(3,300,'x')。#51–52 用 three.csv=(1,999,10) 和 (id,@dummy,v) 丢弃 999，读 (1,10,'z')。#53 向 f_const 加载 t.tsv，SET s=(SELECT MAX(v) FROM f_const) 核 1093。逐句响应、诊断、行集，清理。",
        'LOAD-DATA#B5': '独立样本。u(id INT PRIMARY KEY,v INT) 初始 (1,10),(2,20),(3,30)。dup.csv=(1,99),(4,40) 经 REPLACE 后四行，1 改 99。dup2.csv=(1,777),(5,50) 经 IGNORE 后 1 仍 99，增加 5。dup3.csv=(1,888) 无策略 1062 后仍五行。#69–70 向 p0(id<3) 导入含 3 的 t.csv 核 1748 和空表。#71–73 两次向无唯一键空表加载两行 t.tsv，核成功和计数 4，不能推断调度。逐句响应、诊断、行集，清理。',
    }
    for key, value in checks.items():
        orig = branches['15.2-'+key]['next_check']
        if name == '15.2-'+key.split('#')[0]+'.md':
            text, n = re.subn(r'(^- \*\*'+key.split('#')[1]+r'\*\* .*?独立检查：).*$', lambda m: m[1]+value, text, flags=re.M)
            assert n == 1, key
        else:
            text = text.replace(orig, value)
    text = text.replace('8.0.22 只能使用用户变量绕行','8.0.22 本例已核用户变量写法，其他替代未判定')
    text = text.replace('目标表自读/子查询限制', '子查询中 sub.id 无法解析')
    text = text.replace('## 失败残留检查', '\n\n## 失败残留检查')
    text = text.replace('B5 绑定 2 行+3105', 'B5 绑定第 6 步单行及第 7 步 3105')
    text = text.replace('B3/B4/B6/B7 错误/行绑定', 'B3/B4/B6 有错误或行集判据')
    text = text.replace('B4 绑定 #35–44/#47–49；B7 绑定 #66–70、#72', 'B4 绑定 #36、37、39、41、43、44、48、49；B7 绑定 #67、69、70、72')
    text = text.replace('B1/B2/B3/B6 绑定行/计数（R2 #6–16、#18–28、#53–62）；自增 4/5、派生/CTE 物化与失败残留为独立预期/历史观察', 'R2 绑定 B1 #6、8，B2 #13、14、16，B3 #23、24、26、28，B6 #56–62 含自增 4 和 5。物化计划与失败残留另核')
    text = text.replace('CTE 后剩 1..2（物化前提）', '常量 CTE 后剩 1..2')
    text = text.replace('B9 仅成功码（R1 #52–53）', 'B9 仅成功码（R1 #52，#53 为观察）')
    text = text.replace('B11 绑定 #94；非严格/合法定长为独立候选/设计', 'B11 绑定 fixt 定长导入 #92 成功、#93 行集（id=1，t 为十个空格后接 2），#94 带变量报 1409。其他格式另验')
    text = text.replace('B2 绑定行/错误（#43–48）', 'B2 绑定成功与行集（#43–48），#48 区分 NULL 和空串')
    text = text.replace('日志/级联/CASCADE 为独立预期', 'B8 包含父子行集和 1451，额外触发器日志另核')
    text = text.replace('历史 E/delete-tx#7–31 与 E2/update-delete-extra#107–112：c1 事务内删除/回滚、c2 快照/读类型可见性、无索引删除致 c2 INSERT 1205 超时、锁 RECORD X,REC_NOT_GAP、提交后行消失', '历史 E/delete-tx#7–31 记录 c1 事务内删除及回滚、c2 普通读与插入 1205。E2 点删和锁记录单列到 B13')
    if not name.startswith('15.2-') or not name.endswith('.md'):
        return text
    head, ex = text.split('## 对照 SQL 与独立预期')
    if name in ('15.2-UPDATE.md', '15.2-DELETE.md'):
        # R2/dml/r2-update-extras #8 and r2-delete-extras #64. Multi-table
        # examples use other fixtures and intentionally retain MAXVALUE.
        head = head.replace('`pt` p0<3/p1<MAXVALUE 插', '`pt` p0<3/p1<6 插')
    if name == '15.2-UPDATE.md':
        ex = ex.replace('赋值次序（独立初态）','赋值次序（接上文）')
        reset = 'UPDATE t SET a=10,b=100 WHERE id=1;'
        ex = ex.replace('UPDATE t SET b=a, a=a+1', reset+'\nUPDATE t SET a=a+1, b=a WHERE id=1;\nSELECT a,b FROM t WHERE id=1; -- 11,11\n'+reset+'\nUPDATE t SET b=a, a=a+1')
        ex = ex.replace('-- A（dk=(1),(2)）UPDATE', '-- A（dk=(1),(2)）\nUPDATE')
        ex = ex.replace('UPDATE dk SET id=id+1 ORDER BY id DESC;', 'SELECT id FROM dk ORDER BY id;\n-- B 在同样的两行初态执行\nUPDATE dk SET id=id+1 ORDER BY id DESC;')
        start = ex.index('**时间线（历史')
        ex = ex[:start] + '**历史 E2/update-delete-extra**　#55–56 建表写入，#57 更新，#58 普通读，#59 查锁，#60 异键更新，#61 提交，#62 由 c3 读回。显式事务控制和回滚组为新增设计。\n\n' + checks['UPDATE#B11'] + '\n\n' + ex[ex.index('**独立预期/未决**', start):]
    elif name == '15.2-UPDATE-MULTI-TABLE.md':
        ex = ex.replace('-- B2 对照二', '-- 每组都恢复 om1=(1,10),(2,20)，om2=(1,5),(1,7)，om2.id 不唯一\n-- B2 对照二')
        ex = ex.replace('-- B2 对照三','UPDATE om1 JOIN om2 ON om1.id=om2.id SET om1.v=om2.v WHERE om1.id=1;\n-- B2 对照三')
        ex = ex.replace('只作历史/成功绑定','绑定 #36 成功和 #37 行集').replace('SET a.v=9;', 'SET a.v=8;')
    elif name == '15.2-DELETE-MULTI-TABLE.md':
        ex = ex.replace('DELETE FROM u1 USING', 'DELETE u1 FROM u1 JOIN u2 ON u1.id=u2.id; -- u1 仅 (2,2)，u2 不变\n-- 另从 u1=(1,1),(2,2) 和 u2=(1) 开始\nDELETE FROM u1 USING')
    elif name == '15.2-DELETE.md':
        head = head.replace('再删一次读回', '再按 id ASC LIMIT 1 删除最小 id，读回')
        ex = ex.replace('; SELECT ', ';\nSELECT ').replace('多表/ORDER 外 LIMIT offset 形式','单表 DELETE 不接受此偏移形式')
        ex = ex.replace('独立初态/CTE 物化前提','接上一步三行，常量 CTE 不自读 t')
        a = ex.index('**B13 独立时间线')
        z = ex.index('**独立预期/未决**',a)
        ex = (ex[:a] + '**B13 · E2/update-delete-extra #105–112**　#109 锁记录仅属于点删。独立方案如下。\n\n'
              + checks['DELETE#B13'] + '\n\n**B9 · E/delete-tx**　' + checks['DELETE#B9']
              + '\n\n历史 #21 为 c1 回滚，#22 为 c2 重试，#23 为 c2 回滚。额外超时回滚仅属新设计。'
                '另从初态对照 c1 点删后提交，c2 结束旧事务重读应为 4。历史 #25–31 中 c1 事务内两次 DELETE FROM t，'
                '插入 v=1 后回滚，另插 v=2 得 (9,2)。独立核行集与自增，不固定编号。\n\n' + ex[z:])
    elif name == '15.2-LOAD-DATA.md':
        ex = ex.replace('B1 原 run 使用该内容','按 B1 行集重构，未核原文件字节').replace('反斜杠+N 文本','仅两个字节 5C 4E').replace('esc.csv`：`\\\\N`','esc.csv`：`\\N`')
        ex = re.sub(r'虚构 `t.csv` 两行.*?、`three.csv` 一行 `.*?`', '沿用 L1 三行 `t.csv`、`three.csv` 一行 `1,999,10`', ex)
        ex = ex.replace("(1,100,'x'),(2,200,'x')", "(1,100,'x'),(2,200,'x'),(3,300,'x')")
        ex = ex.replace('FROM f_var)', 'FROM f_const)').replace('相关子查询 1093/1054','相关子查询 1054').replace('目标自读/相关子查询','相关列无法解析')
        ex = re.sub(r'^\*\*前提\*\*.*虚构三个.*\n\*\*初态\*\*.*$', '**前提**　同 L1。'+checks['LOAD-DATA#B5']+' 空表 pt 按 id 划分 RANGE，p0 小于 3，p1 到 MAXVALUE。q_prio(id INT,v VARCHAR(10)) 无唯一键。', ex, flags=re.M)
        ex = ex.replace('INFILE ... INTO TABLE q_prio', "INFILE '<受控路径>/t.tsv' INTO TABLE q_prio").replace('; LOAD DATA CONCURRENT', ';\nLOAD DATA CONCURRENT')
        ex = ex.replace('B5 绑定 #63–68；#69–73 为历史/独立','B5 绑定 #63–73 的指定响应、行集和计数')
        ex = '\n\n内联样本均为独立设计，路径只作占位。t.tsv 用制表符分隔 1 与 10、2 与 20 两行，bad.csv 两行为 1,10 和 x,20。nullnotnull.csv 为 1, 后接字节 5C 4E，目标 n.v 为 INT NOT NULL。固定严格模式，使用默认反斜杠转义，L1 的 ESCAPED BY 空串除外。\n'+ex
    def diagnostic(match):
        return re.sub(r'^(?:INSERT |UPDATE |DELETE |LOAD DATA |WITH ).*?;[^\n]*$',
                      lambda m: m[0]+'\nSHOW WARNINGS;', match[0], flags=re.M)
    ex = re.sub(r'```sql\n.*?\n```', diagnostic, ex, flags=re.S)
    return head+'## 对照 SQL 与独立预期\n\n各组用独立初态。固定自增编号时步长、偏移均为 1，排除其他写入。逐句先保存响应，再在原连接立即取诊断，再核行或日志。预期错误后也要继续观察。文字时间线遵循同一顺序，新增对照不升级证据。\n'+ex

