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
    if source.name == 'd01cr1':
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
