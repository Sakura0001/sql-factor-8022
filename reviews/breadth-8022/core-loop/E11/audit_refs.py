"""Static review of E11 references, never import or execute candidate files."""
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
assert set(src)==set(mapping) and len(src)==10
assert Counter(v['citation'] for v in mapping.values())==dict(pending=5,behavior=2,restricted=1,candidate=2)
lock,unlock=keys
seen=set()
bound={}
refs=0
for key,b in src.items():
    m=mapping[key]
    assert m['citation']==b['citation']
    wanted={(e['run'],e['seq']) for e in (b.get('claim_review') or {}).get('criteria_steps',[])}
    assert [(t['run'],t['seq']) for t in m['steps']]==[(x['run'],n) for x in b['evidence'] for n in x['seq']]
    for t in m['steps']:
        refs+=1
        addr=t['run'],t['seq']
        seen.add(addr)
        x=raw(t['run'])[t['seq']]
        assert x['conn']==t['conn'] and t['bound']==(addr in wanted)
        if t['bound']:
            wanted.remove(addr)
            expected={k:x[k] for k in ('expect_errno','expect_rows') if x.get(k) is not None}
            assert expected==t['criterion'] and expected['expect_errno']==x['errno']==0 and x['errno_ok'] is True
            assert t['conn']=='c2' and t['run'].startswith('work/evidence/R1/B-admin/')
            if 'expect_rows' in expected:
                assert x['rows']==expected['expect_rows'] and x['rows_ok'] is True
                assert [v[2] for v in x['rows']]==['Error','status'] and x['rows'][1][-1]=='Operation failed'
                assert 'timeout' in x['rows'][0][-1].lower()
            bound[(key,t['seq'])]=len(expected)
        else:assert 'criterion' not in t
    assert not wanted
assert (refs,len(seen),raw.cache_info().currsize)==(80,67,5)
assert bound=={(lock+'#B2',9):2,(lock+'#B2',10):2,(unlock+'#B2',11):1}
f=raw('work/evidence/F1/lock-instance.json')
assert f[28]['rows']==[[0]] and f[35]['sql'].strip().rstrip(';').upper()=='UNLOCK TABLES'
assert f[36]['errno']==1205 and f[38]['errno']==0 and f[36]['sql']!=f[38]['sql']
assert len(mapping[lock+'#B5']['steps'])==2 and not mapping[unlock+'#B5']['steps']
print('PASS source map: 10 branches, 80 refs, 67 distinct steps, 5 runs, 2 row+errno and 1 errno-only bindings')
if len(sys.argv)==1:sys.exit(0)
batch=sys.argv[1]
assert re.fullmatch('e11(?:r[1-9][0-9]*)?',batch)
base=root/'breadth-work'/batch
assert not base.is_symlink()
for idx,path in enumerate(sorted([*base.rglob('*'),root/'breadth-work/handoff'/(batch+'.md')])):
    assert not path.is_symlink()
    if path.is_dir():continue
    assert path.is_file() and path.stat().st_size<2500000
    for line_no,l in enumerate(path.read_text().splitlines(),1):
        if re.search(r'/Users/|/tmp/|@localhost|\bKILL\s+(?:QUERY|CONNECTION|\d+|<)|SET\s+GLOBAL|GRANT\s+.+\s+ON',l,re.I):
            print('inspect restricted text',idx,line_no)
data=rows(base/'branches.jsonl','branch_id')
assert src.keys()==data.keys()
for key,b in data.items():
    assert b['citation']==src[key]['citation'] and b['criteria_steps']==(src[key].get('claim_review') or {}).get('criteria_steps',[])
    page=(base/'topics'/(key.split('#')[0]+'.md')).read_text()
    for t in mapping[key]['steps']:
        ref=t['run']+'#'+str(t['seq'])
        code=raw(t['run'])[t['seq']]['errno']
        for kind,txt in [('scope',b['scope']),('topic',page)]:
            split=re.split(re.escape(ref)+r'(?!\d)',txt)
            if len(split)<2:
                print('inspect missing reference',kind,key,ref)
                continue
            text=split[1].split('work/evidence/')[0][:300]
            if t['conn'] not in text or not re.search(r'errno\s*=\s*'+str(code)+r'(?!\d)',text):
                print('inspect reference conn/errno',kind,key,ref)
        if 'expect_rows' in t.get('criterion',{}):
            for term in ['Operation failed','Lock wait timeout exceeded']:
                if term not in b['scope']:print('inspect row criterion',key,term)
    if b['citation'] in ('pending','behavior') and 'SHOW WARNINGS' not in b['next_check'].upper():
        print('inspect next_check diagnostics',key)
print('PASS branch identities and grades only. Review individual diagnostic timing, scope and ownership separately.')
