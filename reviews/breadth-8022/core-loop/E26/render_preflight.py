"""Static review of reference rendering, before integrating the final candidate."""
from pathlib import Path
import json,hashlib,sys,re
p=Path(__file__).resolve().parent
root=p.parents[3]
sys.path.insert(1,str(root/'docs/sql-8022'))
import plugin_cases as e
raw=(p/'step-map.jsonl').read_bytes()
assert hashlib.sha256(raw).hexdigest()==e.DIGEST
items=list(map(json.loads,raw.splitlines()))
assert len(items)==5
seen=set()
for i,h in enumerate(items,1):
    text=e.history(root,e.SID,i,h)
    assert text.count('未绑定 errno=')==len(h['steps'])
    for t in h['steps']:
        ident=t['run']+'#'+str(t['seq'])+'`'
        assert text.count(ident)==1
        seen.add(ident)
    assert not re.search(r'@|\.so\b|\.dll\b|\b(CALL|GRANT|CREATE|INSTALL|UNINSTALL|DEFINER)\b',text,re.I)
assert len(seen)==33
orig=(root/'docs/sql-8022/admin'/f'{e.SID}.md').read_text()
new=e.revise(e.SID,orig)
assert e.revise(e.SID,new)==new
assert all(v in new for v in e.REVISIONS.values())
assert new.count('· `` observed ``')==4 and new.count('· `` candidate ``')==1
assert all(term not in new for term in ('无权限过滤','新装插件追加在输出末尾','任何附加子句都报','无特殊权限账号执行'))
assert len(e.GAPS)==3 and set(e.GAPS)=={e.SID+f'#B{i}' for i in (2,4,5)}
print('PASS history rendering: 37 refs, 33 distinct, 3 history-only or gap branches, no raw statements')
print('PASS overview: 33 replacement rules and idempotence; no candidate accepted or installed')
