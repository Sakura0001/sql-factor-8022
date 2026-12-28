"""Static review of E12 references, never import or execute candidate files."""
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
assert Counter(v['citation'] for v in mapping.values())==dict(pending=5,observed=5)
seen=set()
total=empty=warn=0
for key,b in src.items():
    m=mapping[key]
    assert m['citation']==b['citation'] and not (b.get('claim_review') or {}).get('criteria_steps')
    assert [(t['run'],t['seq']) for t in m['steps']]==[(e['run'],n) for e in b['evidence'] for n in e['seq']]
    for t in m['steps']:
        x=raw(t['run'])[t['seq']]
        assert not t['bound'] and 'criterion' not in t and x['conn']==t['conn']
        total+=1
        empty+=x.get('rows')==[]
        warn+=bool(x.get('warnings'))
        seen.add((t['run'],t['seq']))
assert (len(seen),total,raw.cache_info().currsize)==(137,192,7)
print('PASS map: 10 branches, 0 criteria, 192 refs, 137 steps, 7 runs, empty rows / diagnostics refs',empty,warn)
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e12(?:r[0-9]+)?',batch)
base=root/'breadth-work'/batch
assert base.resolve()==base
dst=rows(base/'branches.jsonl','branch_id')
assert dst.keys()==src.keys()
flags=Counter()
for k,b in dst.items():
    assert b['citation']==src[k]['citation'] and b['criteria_steps']==[]
    sid,num=k.split('#')
    page=(base/'topics'/(sid+'.md')).read_text()
    scope=b['scope']
    parts=re.split(r'^### '+num+r'(?=\s)',page,flags=re.M)
    section='\n'.join(re.split('^### ',s,flags=re.M)[0] for s in parts[1:])
    if '[xid]' in page and num=='B1':print('inspect optional xid',sid)
    for t in mapping[k]['steps']:
        ref=t['run']+'#'+str(t['seq'])+chr(96)
        x=raw(t['run'])[t['seq']]
        for field,text in [('scope',scope),('page',section)]:
            if ref not in text: flags[field+' ref']+=1;continue
            item=text.split(ref,1)[1].split('work/evidence/')[0].split('\n')[0]
            values='无' if x['rows'] is None else json.dumps(x['rows'],ensure_ascii=False)
            tokens={'conn':x['conn'],'sql':x['sql'],'code':('errno=' if field=='scope' else '| ')+str(x['errno']),'rows':('rows=' if field=='scope' else '| ')+values}
            for name,val in tokens.items():
                if val not in item:
                    flags[field+' '+name]+=1
                    if flags[field+' '+name]<4:print('inspect',field,name,k,ref)
            for diag in x.get('warnings') or []:
                if ('warn=' if field=='scope' else '| ')+str(diag[1]) not in item:flags[field+' diagnostics']+=1
    s=b['next_check']
    if s not in page:print('inspect design sync',k)
    missing=set(re.findall(r'INSERT INTO (\w+\.\w+)',s,re.I))-set(re.findall(r'CREATE TABLE (\w+\.\w+)',s,re.I))
    if missing:print('inspect missing setup',k,sorted(missing))
    lines=[l.strip() for l in s.splitlines() if l.strip() and not l.startswith('--')]
    skips=Counter(l.split()[0] for j,l in enumerate(lines[:-1]) if re.match('^(?:XA |INSERT |CREATE |DROP |ROLLBACK;|START TRANSACTION)',l) and lines[j+1]!='SHOW WARNINGS;')
    if skips:print('inspect immediate diagnostics',k,dict(skips))
print('historical field flags',dict(flags),'Only static screening, review semantics separately.')
