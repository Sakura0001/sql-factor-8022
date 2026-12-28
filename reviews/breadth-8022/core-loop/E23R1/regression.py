"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e23r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e23r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==9 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E23R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E23R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e23r1/' not in md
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
        assert '../../../admin/'+sid+'.md' in md
        for entry in b['history']:
            run,n=entry['run'],entry['seq']
            expected.remove((run,n))
            x=raw(run)[n]
            assert x['conn']==entry['conn']
            assert entry['bound']==((run,n) in criteria)
            frag=b['scope'].split(run+'#'+str(n)+'`',1)[1].split('work/evidence/')[0]
            assert x['conn'] in frag and ('errno='+str(x['errno'])) in frag,(key,run,n)
            assert not entry['bound'] and not criteria
            assert '诊断='+json.dumps(None if x['warnings'] is None else [w[:2] for w in x['warnings']],separators=(',',':')) in frag
            if key.endswith(('DATABASES#B2','DATABASES#B3','OPEN-TABLES#B5')):
                assert '测试子集=' not in frag and x['sql'] not in frag
                assert ('无行集' if x['rows'] is None else f"{len(x['rows'])}×{len(x['columns'])}") in frag
            elif x['sql'].startswith(('SHOW DATABASES','SHOW SCHEMAS','SHOW OPEN TABLES')):
                assert x['sql'].strip() in frag
                if x['rows'] is not None:
                    tests=[v for v in x['rows'] if v[0] in ('d','d2','my-db')] if 'DATABASES#' in key else [v for v in x['rows'] if v[:2]==['d','t']]
                    assert '测试子集='+json.dumps(tests,separators=(',',':')) in frag
                    assert '其他行='+str(len(x['rows'])-len(tests))+' ' in frag
            if key.endswith('DATABASES#B1') and n==49:
                assert '形状=1×1' in frag and '聚合值=[[7]]' in frag
            if 'open-tables-extra' in run and n==29:
                summary=json.JSONDecoder().raw_decode(frag.split('行摘要=')[1])[0]
                assert len(summary)==3
                for a,z in zip(summary,x['rows']):
                    assert a==[v if i not in (2,3) or v is None else '省略' for i,v in enumerate(z)]
            steps+=1
        assert not expected
        if not b['next_check']:
            assert key.endswith(('DATABASES#B2','DATABASES#B3','OPEN-TABLES#B5'))
            continue
        sql=b['next_check'].split('\x60\x60\x60sql\n')[1].split('\x60\x60\x60')[0]
        lines=[v for v in sql.splitlines() if v and not v.startswith('--')]
        assert len(lines)%2==0 and all(v=='SHOW WARNINGS;' for v in lines[1::2])
        actual=lines[::2]
        assert all(re.match(r'^(SELECT |SHOW (?:DATABASES|SCHEMAS|OPEN TABLES))',v) and v.endswith(';') and v.count(';')==1 for v in actual)
        assert not re.search(r'\b(?:mysql|sys)\.|OWNER_THREAD_ID|OWNER_EVENT_ID|SELECT \*|\bCALL\b',sql,re.I)
        positions=[i for i,v in enumerate(actual) if v.startswith('SHOW ')]
        pre,post=actual[:min(positions)],actual[max(positions)+1:]
        both=set(pre)&set(post)
        assert any('VERSION()' in v and '@@sql_mode' in v for v in pre)
        assert any('SCHEMATA' in v and 'ORDER BY' in v for v in both)
        assert any("LIKE 'e23%'" in v and 'SCHEMATA' in v for v in both)
        if key.endswith('DATABASES#B1'):
            assert 'e23c' not in sql and "LIKE 'e23\\_x';" in sql and 'SHOW SCHEMAS;' in sql
            continue
        assert any('TABLE_TYPE' in v and 'ORDER BY' in v and 'e23c' in v for v in both)
        for db in ('e23a','e23b'):assert pre.count('SELECT COUNT(*) FROM '+db+'.t;')==1
        if key.endswith(('B1','B2')):assert "SHOW OPEN TABLES LIKE 't%' WHERE 1=1;" in sql
        if key.endswith(('B3','B4')):
            count=7 if key.endswith('B3') else 3
            assert len(positions)==count
            assert re.findall(r'^-- (t0|W\d)',sql,re.M)==['t0']+['W'+str(i) for i in range(1,count)]
        if key.endswith('B6'):
            assert all(sql.count('SHOW OPEN TABLES FROM '+db+';')==2 for db in ('e23a','e23b'))
            assert sql.count("OBJECT_TYPE = 'TABLE'")==2 and 'GROUP BY OBJECT_TYPE' in sql
assert (steps,obs,bound,raw.cache_info().currsize)==(138,9,0,8)
assert len({(x['run'],x['seq']) for v in dest.values() for x in v['history']})==136
assert sum(bool(b['next_check']) for b in dest.values())==6
baseline=json.loads(Path(__file__).with_name('reviewed_ids.json').read_text())
assert len(baseline)==134 and all(items[s]['core_review']['batch']==k for s,k in baseline.items())
snapshots=json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
for sid in topics:
    context=items[sid]['statement_context']
    assert context['example']==snapshots[sid]
    assert context['reviewed_example'] in (docs/items[sid]['path']).read_text()
    assert 'reviewed_example' in context['example_scope']
visible=text+'\n'.join((docs/items[s]['path']).read_text()+items[s]['statement_context']['reviewed_example'] for s in topics)
assert not re.search(r'@localhost|DEFINER\s*=|-- CREATE |未全释放|记录未释放|lock_wait_timeout\s*=\s*\d|SET GLOBAL|1192|2013|1 行×11 列',visible,re.I)
print('PASS E23R1 2 topics 9 branches 138 refs 0 bound 6 designs',links,'links')
