"""Static review of E10 references, never import or execute candidate files."""
from pathlib import Path
from collections import Counter
from functools import lru_cache
import hashlib,json,re,sys

here=Path(__file__).resolve().parent
root=here.parents[3]
def rows(path,key):
    a=list(map(json.loads,path.read_text().splitlines()))
    d={v[key]:v for v in a}
    assert len(d)==len(a)
    return d

@lru_cache(None)
def raw(run):
    p=(root/'sprint8022'/run).resolve()
    assert root/'sprint8022/work/evidence' in p.parents
    return {v['seq']:v for v in json.loads(p.read_text())['steps']}

catalog=rows(root/'breadth-8022/data/catalog.jsonl','id')
keys=json.loads((here/'dispatch.json').read_text())['topic_ids']
src={b['branch_id']:b for sid in keys for b in catalog[sid]['branches']}
mapping=rows(here/'step-map.jsonl','branch_id')
sid='15.1-ALTER-INSTANCE'
assert keys==[sid] and src.keys()==mapping.keys() and len(mapping)==5
run='work/evidence/C2/alter-table-instance-gates.json'
expected=[{41:3185},{},{40:0},{47:0,48:0},{39:1064}]
for i,case in enumerate(expected,1):
    key=f'{sid}#B{i}'
    row=mapping[key]
    b=src[key]
    assert b['citation']==row['citation']==('candidate' if i==2 else 'observed')
    assert not (b.get('claim_review') or {}).get('criteria_steps')
    assert [(e['run'],n) for e in b['evidence'] for n in e['seq']]==[(run,n) for n in case]
    assert row['steps']==[dict(run=run,seq=n,conn='c1',bound=False) for n in case]
    for n,code in case.items():
        t=raw(run)[n]
        assert t['conn']=='c1' and t['errno']==code and not t.get('rows')
        assert [(w[0],w[1]) for w in t['warnings']]==([('Error',code)] if code else [])
print('PASS source map: 1 topic, 5 branches, 5 distinct c1 steps, 4 observed, 1 candidate, 0 bindings, 3 success codes, 2 errors')
if len(sys.argv)==1:sys.exit(0)
batch=sys.argv[1]
assert re.fullmatch('e10(?:r[1-9][0-9]*)?',batch)
base=root/'breadth-work'/batch
assert not base.is_symlink()
for idx,path in enumerate(sorted([*base.rglob('*'),root/'breadth-work/handoff'/(batch+'.md')])):
    assert not path.is_symlink()
    if path.is_dir():continue
    assert path.is_file() and path.stat().st_size<2000000
    for line_no,l in enumerate(path.read_text().splitlines(),1):
        if re.search(r'```sql|/Users/|/tmp/|@\w+|ALTER\s+INSTANCE\s+(?:DISABLE|ENABLE|ROTATE|RELOAD)\b|SET\s+GLOBAL|-----BEGIN',l,re.I):
            print('inspect restricted text',idx,line_no)
data=rows(base/'branches.jsonl','branch_id')
assert src.keys()==data.keys()
page=(base/'topics'/f'{sid}.md').read_text()
for i,case in enumerate(expected,1):
    key=f'{sid}#B{i}'
    b=data[key]
    assert b['citation']==mapping[key]['citation'] and b['criteria_steps']==[]
    if not case and re.search(r'3185|errno\s*=|json#\d+',b['scope']):print('inspect borrowed result',key)
    for n,code in case.items():
        ref=run+'#'+str(n)
        for kind,txt in [('scope',b['scope']),('topic',page)]:
            split=txt.split(ref)
            if len(split)<2:
                print('inspect missing reference',kind,key,n)
                continue
            text=split[1].split(run+'#')[0][:250]
            if 'c1' not in text or not re.search(r'errno\s*=\s*'+str(code)+r'(?!\d)',text):
                print('inspect reference conn/errno',kind,key,n)
print('PASS branch identities and grades only. Inspect version scope and claims separately.')
