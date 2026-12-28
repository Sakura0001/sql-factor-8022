"""Static review of E14 references, never import or execute candidate files."""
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
assert Counter(v['citation'] for v in mapping.values())==dict(pending=4,observed=4,restricted=1,candidate=1)
seen=set()
decode=set()
outcomes=Counter()
recorded=Counter()
empty_steps=set()
total=empty=warn=0
for k,b in src.items():
    m=mapping[k]
    assert m['citation']==b['citation']
    expected={(t['run'],t['seq']) for t in (b.get('claim_review') or {}).get('criteria_steps',[])}
    assert [(t['run'],t['seq']) for t in m['steps']]==[(e['run'],n) for e in b['evidence'] for n in e['seq']]
    for t in m['steps']:
        run,n=t['run'],t['seq']
        x=raw(run)[n]
        assert x['conn']==t['conn'] and t['bound']==((run,n) in expected)
        assert not expected and not t['bound'] and 'criterion' not in t
        outcomes[x['errno']]+=1
        assert x.get('expect_errno') is None
        if x.get('expect_rows') is not None:
            assert x['rows']==x['expect_rows'] and x.get('rows_ok') is True
            recorded[(run,n)]+=1
        if x['rows']==[]: empty_steps.add((run,n))
        for diag in x.get('warnings') or []:
            outcomes[(diag[0],diag[1])]+=1
        if x['errno']==-1:
            assert 'client decode error' in x['message'] and 'connection reopened' in x['message']
            assert x['rows'] is None and run.endswith('xa-hex-xid.json')
            decode.add((k,n))
        total+=1
        empty+=x.get('rows')==[]
        warn+=bool(x.get('warnings'))
        seen.add((run,n))
    assert not expected
assert (total,len(seen),raw.cache_info().currsize)==(174,123,9)
assert outcomes=={0:152,1397:11,1399:9,2006:1,-1:1,('Error',1397):11,('Error',1399):9,('Warning',1196):2}
assert decode=={(keys[1]+'#B4',17)}
assert (len(empty_steps),empty)==(6,10)
assert (len(recorded),sum(recorded.values()))==(9,11)
print('PASS E14: 10 branches, 174 refs, 123 steps, 9 runs. No bound criteria. Historical expect_rows present in 9 steps/11 refs. Empty sets 6 steps/10 refs. Outcomes by reference',dict(outcomes))
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e14(?:r[0-9]+)?',batch)
base=root/'breadth-work'/batch
assert base.resolve()==base
dst=rows(base/'branches.jsonl','branch_id')
assert dst.keys()==src.keys()
flags=Counter()
def flag(key,kind,n=''):
    flags[kind]+=1
    if flags[kind]<=3:print('inspect',key,kind,n)
for k,b in dst.items():
    assert b['citation']==src[k]['citation'] and b['criteria_steps']==(src[k].get('claim_review') or {}).get('criteria_steps',[])
    sid,num=k.split('#')
    page=(base/'topics'/(sid+'.md')).read_text()
    scope=b['scope']
    parts=re.split(r'^### '+num+r'(?=\s)',page,flags=re.M)
    section='\n'.join(re.split('^### ',s,flags=re.M)[0] for s in parts[1:])
    if not section:section=page;flag(k,'manual page grouping')
    for t in mapping[k]['steps']:
        run,n=t['run'],t['seq']
        ref=run+'#'+str(n)
        x=raw(run)[n]
        hidden=b['citation'] in ('restricted','candidate') or k==keys[1]+'#B5' or 'xa-kill' in run or 'xa-supp' in run or ('xa-recover2' in run and n>=24)
        for field,text in [('scope',scope),('page',section)]:
            split=re.split(re.escape(ref)+r'(?!\d)',text)
            if len(split)<2:flag(k,field+' ref',ref);continue
            item=split[1].split('work/evidence/')[0].split('\n')[0]
            if x['conn'] not in item or not re.search(r'(?<!\d)'+str(x['errno'])+r'(?!\d)',item):flag(k,field+' conn/code',ref)
            if x['errno']==-1 and '解码' not in item:flag(k,field+' decoding',ref)
            if any(w[1]==1196 for w in x.get('warnings') or []) and '1196' not in item:flag(k,field+' diagnostic',ref)
            if not hidden:
                if x['sql'] not in item:flag(k,field+' sql',ref)
                if x['rows'] is not None and json.dumps(x['rows'],ensure_ascii=False).replace(' ','') not in item.replace(' ',''):flag(k,field+' result',ref)
    s=b['next_check'] or ''
    if re.search(r'\bKILL\s+(?:\d|@|CONNECTION|QUERY)|CONNECTION_ID\(',page+scope+s,re.I):flag(k,'sensitive material')
    if b['citation'] in ('restricted','candidate') or k==keys[1]+'#B5':
        if '```sql' in s or '```sql' in section:flag(k,'non-operational boundary')
        continue
    if s not in page:flag(k,'design sync')
    if '```sql' not in s:flag(k,'SQL formatting')
    if re.search(r'XA (?:COMMIT|ROLLBACK) \[xid\]',page,re.I):flag(k,'optional xid')
    if set(re.findall(r'INSERT INTO (\w+\.\w+)',s,re.I))-set(re.findall(r'CREATE TABLE (\w+\.\w+)',s,re.I)):flag(k,'table setup')
    lines=[l.strip() for l in s.splitlines() if l.strip() and not l.startswith('--')]
    for j,l in enumerate(lines):
        if re.match('^(?:XA |INSERT |CREATE |DROP |ROLLBACK|SAVEPOINT )',l) and lines[j+1:j+2]!=['SHOW WARNINGS;']:flag(k,'immediate diagnostics',j+1)
print('Screening only, manually verify every flag and design',dict(flags))
