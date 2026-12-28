"""Offline evidence and overview check. Candidate branch text is not loaded."""
from pathlib import Path
import hashlib,sys,json,re
p=Path(__file__).resolve().parent
repo=p.parents[3]
sys.path.insert(1,str(repo/'docs/sql-8022'))
import engine_cases as e
source=(p.parent/'E25/step-map.jsonl').read_bytes()
assert hashlib.sha256(source).hexdigest()==e.DIGEST
histories=list(map(json.loads,source.splitlines()))
assert len(histories)==7
combined=[]
for h in histories:
    sid,num=h['branch_id'].split('#B')
    text=e.history(repo,sid,int(num),h)
    assert not re.search(r'@@|\b(?:GRANT|CREATE USER|CALL|SET GLOBAL|IDENTIFIED BY)\b',text,re.I)
    for step in h['steps']:
        assert text.count(step['run']+'#'+str(step['seq'])+'`')==1
    combined.append(text)
body='\n'.join(combined)
assert body.count('未绑定 errno=')==35
assert body.count('形状=0×3 成功零行')==6
for code,count in [(0,23),(1064,7),(1227,3),(1286,2)]:
    assert body.count(f'errno={code} ')==count
print('PASS 7 history summaries / 35 steps / 6 empty sets / 12 errors')
for sid,revision in e.REVISIONS.items():
    md=(repo/f'docs/sql-8022/admin/{sid}.md').read_text()
    updated=e.revise(sid,md)
    assert updated==e.revise(sid,updated)
    assert all(v in updated for v in revision.values())
    assert 'MUTEX 恒为' not in updated and '未编译支持' not in updated and '两者都必须写' not in updated
    assert set(re.findall(re.escape(sid)+r'#B([0-9]+)',updated))==set(map(str,range(1,len(e.SUMMARY[sid])+1)))
    print(sid,len(revision),'rules matched, idempotent')
print('Not integrated. No handoff or new SQL used.')
