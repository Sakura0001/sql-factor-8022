"""Reviewer's static guard for the two generated overview pages, never the evidence archive."""
from pathlib import Path
import re,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
pages=root/'docs/sql-8022/admin'
rules={
    '15.7-SHOW-ENGINE': [
        ('exclusive suffix',r'两者都必须写|两个参数都必须写'),
        ('empty set overclaim',r'MUTEX\s*恒为|实例上没有任何 mutex 发生过'),
        ('indirect evidence',r'无 PROCESS 权限时三种变体都报|三种变体都检查同一权限|权限分支用 DEFINER 过程间接验证'),
        ('out-of-scope design',r'开启与关闭 innodb_monitor_enable|用无 PROCESS 权限账号执行比较'),
    ],
    '15.7-SHOW-ENGINES': [
        ('projection',r'(?i)(?:I_S|INFORMATION_SCHEMA)\.ENGINES\s*五列（无 COMMENT）'),
        ('unsupported build inference',r'未编译支持'),
        ('spelling',r'STOWAGE'),
    ]
}
issues=0
for sid,entries in rules.items():
    path=pages/(sid+'.md')
    assert path.resolve()==path
    lines=path.read_text().splitlines()
    assert '8.0.22' in '\n'.join(lines) and sid in '\n'.join(lines)
    for label,expr in entries:
        found=[n for n,line in enumerate(lines,1) if re.search(expr,line)]
        if found:
            issues+=len(found)
            print(sid,label,found)
print('overview review flags:',issues,'(manual review still required)')
if '--strict' in sys.argv and issues:sys.exit(1)
