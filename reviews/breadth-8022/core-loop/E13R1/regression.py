"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e13r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e13r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==11 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E13R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E13R1' and root/meta['topic_path']==base/item['path']
    assert meta['gaps']==item['gaps']
    page=docs/items[key]['path']
    paths.append(page)
    for k,v in meta.items():
        if k.endswith('_path'):
            assert (root/v).is_file() and v in page.read_text()
links=0
for p in paths:
    for ref in re.findall(r'\]\(([^)\n]+)\)',p.read_text()):
        if ref.startswith(('https:', 'http:','#')):continue
        target=(p.parent/ref.split('#')[0]).resolve()
        assert root in target.parents and target.exists(),(p,ref)
        links+=1
text='\n'.join(p.read_text() for p in base.rglob('*') if p.is_file())
for k,r in dest.items():
    assert r['citation']==src[k]['citation']
from functools import lru_cache
@lru_cache(None)
def raw(run):
    path=(root/'sprint8022'/run).resolve()
    assert (root/'sprint8022/work/evidence') in path.parents
    return {s['seq']:s for s in json.loads(path.read_text())['steps']}
catalog=records(root/'breadth-8022/data/catalog.jsonl','id')
steps=bound=obs=0
for sid in topics:
    md=(base/topics[sid]['path']).read_text()
    assert '../../../../../breadth-work/e13r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['scope'] in section
        assert '../../../tx/'+sid+'.md' in md
        for entry in b['history']:
            run,n=entry['run'],entry['seq']
            expected.remove((run,n))
            x=raw(run)[n]
            assert x['conn']==entry['conn']
            assert entry['bound']==((run,n) in criteria)
            frag=b['scope'].split(run+'#'+str(n)+'`',1)[1].split('work/evidence/')[0]
            assert x['conn'] in frag and ('errno='+str(x['errno'])) in frag,(key,run,n)
            if entry['bound']:
                assert key=='15.3-XA-PREPARE#B6' and run.endswith('R2/readback/xa.json')
                actual={v:x[v] for v in ('expect_errno','expect_rows') if x.get(v) is not None}
                assert entry['criterion']==actual
                if n in [6,8,11,13]:
                    assert actual=={'expect_errno':0} and '仅绑定 errno=0' in frag and x['errno']==0
                else:
                    assert n in (9,17,18) and actual=={'expect_rows':[[1]]} and '仅绑定行集 [[1]]' in frag and x['rows']==[[1]]
                bound+=1
            else:assert 'criterion' not in entry
            if x['errno']==-1:
                assert '客户端解码失败' in frag and '重连' in frag
            if b['citation']!='restricted' and not any(z in run for z in ['xa-kill','xa-supp2']):
                assert x['sql'] in frag and (x['rows'] is None or json.dumps(x['rows'],ensure_ascii=False) in frag)
            steps+=1
        assert not expected
        if b['citation'] in ('candidate','restricted'):
            assert b['initial_state'] is b['next_check'] is None and '```sql' not in section
            assert b['gap'] in section and 'XA COMMIT ' not in b['scope']
            continue
        s=b['next_check']
        assert s in section and b['initial_state'] in md and '未执行' in s
        assert '已决不再次决议' in s and '8.0.29' in s
        sql=s.split('```sql')[1].split('```')[0]
        lines=sql.splitlines()
        for j,line in enumerate(lines):
            if re.match('^(XA |INSERT |CREATE |DROP |ROLLBACK |SAVEPOINT )',line):
                assert lines[j+1]=='SHOW WARNINGS;',(key,line)
                assert lines[j-1]==('-- c2' if "'e13_gx'" in line else '-- c1')
            if line.startswith('INSERT '):assert 'CREATE TABLE '+line.split()[2]+'(' in '\n'.join(lines[:j])
            if line.startswith('SELECT ') and ' FROM e13db.' in line:
                actor='c3' if key.endswith('RECOVER#B1') else 'c1' if key.endswith(('PREPARE#B4','PREPARE#B6')) else 'c2'
                assert lines[j-1].startswith('-- '+actor)
        assert 'SET SESSION' not in sql and 'SET GLOBAL' not in sql
        assert sql.rindex('information_schema.TABLES')>sql.rindex('DROP TABLE')
assert (steps,obs,bound,raw.cache_info().currsize)==(175,7,7,11)
P='15.3-XA-PREPARE#B'
R='15.3-XA-RECOVER#B'
def case(k):return dest[k]['next_check']
assert sum(x['next_check'] is not None for x in dest.values())==9
assert 'WHERE a=13;' in case(P+'1') and 'WHERE a=2;' in case(P+'2')
seq=re.findall(r'^XA (?:PREPARE|RECOVER|ROLLBACK)[^;]*;',case(P+'4'),re.M)
assert seq==[item for xid in ['0078FF','00'] for item in [f"XA PREPARE X'{xid}';",'XA RECOVER CONVERT XID;','XA RECOVER;',f"XA ROLLBACK X'{xid}';"]]+['XA RECOVER;']
assert 'SELECT a FROM e13db.e13_b5 ORDER BY a;' in case(P+'5')
assert '1196' in dest[P+'6']['scope'] and '\nXA PREPARE ' not in case(P+'6')
assert 'SELECT a FROM e13db.e13_t ORDER BY a;' in case(P+'6')
assert "[1,6,0,'e13_r1']" in case(R+'1') and "[7,6,6,'e13_gxe13_bx']" in case(R+'1')
assert '0x67316231' in case(R+'2') and '66 字节' in case(R+'3')
assert 'ONE PHASE' in case(R+'4') and 'XA_RECOVER_ADMIN' in dest[R+'5']['gap']
for p in paths[1:]:
    assert not re.search(r'\bKILL\b|CONNECTION_ID\(|root@|绑定 行集 null|\[0,6,0,',p.read_text()),p
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=114 and sum(len(catalog[k]['branches']) for k in reviewed)>=854
print('PASS E13R1 2 topics, 11 branches, 9 static designs, 175 refs, 7 criteria, 11 runs,',links,'links')
