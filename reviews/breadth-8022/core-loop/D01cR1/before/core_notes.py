"""Build a reviewed copy of the D01bR1 documents without editing the delivery."""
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
    '15.1-ALTER-TABLE-PARTITION': 'P2 按实际分区行集判断。B5 的 1736 和另一次观察的 1731 初态不同。',
    '15.1-FOREIGN-KEY': 'F2 的父键 1 是操作目标，2 是被引用的对照，3 未被引用。B12 只绑定建表成功。外键 B9 仅供定位。',
    '15.1-CREATE-VIEW': 'B3 只绑定 UPDATE 成功。B8 的 1368 对应带 GROUP BY 和检查选项的视图。',
    '15.1-ALTER-VIEW': 'A3c 的三组逐层检查是手册预期。B4 的 1368 依赖当时的 TEMPTABLE 视图。',
    '15.1-DROP-VIEW': 'B1 与 B4 共用一次有依赖的删除操作。无依赖情形另设初态。',
    '15.1-CREATE-TRIGGER': 'T5 的 UPDATE 日志含旧值与新值。按前缀计数后再核完整标签。',
    '15.1-DROP-TRIGGER': 'R2 分开检查首次回滚和删除后的回滚。R3 先确认默认库再测试无限定名删除。',
}


def render(root, folder, files):
    source = root / folder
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
