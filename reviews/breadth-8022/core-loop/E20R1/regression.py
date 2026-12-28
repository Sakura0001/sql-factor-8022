"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e20r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e20r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==8 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E20R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E20R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e20r1/' not in md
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
            if key.endswith('EVENT#B3') or ('/show-create-event.json' in run and n in (10,26,27,28)):
                assert '行摘要=' not in frag and x['sql'] not in frag
            elif x['sql'].startswith('SHOW CREATE EVENT'):
                assert x['sql'].strip() in frag
                if x['rows']:assert x['rows'][0][3] not in frag
            steps+=1
        assert not expected
        if not b['next_check']:
            assert key.endswith('EVENT#B3') and '\x60\x60\x60sql' not in section
            continue
        sql=b['next_check'].split('\x60\x60\x60sql\n')[1]
        lines=[v for v in sql.splitlines() if v and not v.startswith(('--','\x60'))]
        assert len(lines)%2==0 and all(v=='SHOW WARNINGS;' for v in lines[1::2])
        actual=lines[::2]
        assert all(re.match(r'^(SELECT |SHOW (?:CREATE EVENT|EVENTS)|USE e20db;)',v) and v.endswith(';') and v.count(';')==1 for v in actual)
        assert not re.search(r'\b(?:mysql|sys)\.|DEFINER|EVENT_DEFINITION',sql,re.I)
        positions=[i for i,v in enumerate(actual) if v.startswith('SHOW ')]
        pre,post=actual[:min(positions)],actual[max(positions)+1:]
        assert any('@@event_scheduler' in v for v in pre)
        assert any('SCHEMATA' in v and 'e20_nosuch' in v for v in pre)
        shared=set(pre)&set(post)
        assert any(v.startswith('SELECT EVENT_SCHEMA,') and v.count(',')>=14 and 'e20db2' in v and 'SQL_MODE' in v and 'EXECUTE_AT' in v and 'ORDER BY EVENT_SCHEMA, EVENT_NAME;' in v for v in shared)
        assert any("WHERE EVENT_SCHEMA='e20db2'" in v for v in shared)
        if key.endswith('EVENTS#B3'):
            assert 'USE e20db;' not in actual and 'SELECT DATABASE();' in pre and 'SELECT DATABASE();' in post
assert (steps,obs,bound,raw.cache_info().currsize)==(60,6,0,4)
assert len({(x['run'],x['seq']) for v in dest.values() for x in v['history']})==57
assert sum(bool(b['next_check']) for b in dest.values())==7
def c(n):return dest['15.7-SHOW-CREATE-EVENT#B'+str(n)]['next_check']
def l(n):return dest['15.7-SHOW-EVENTS#B'+str(n)]['next_check']
assert c(1).index('SHOW CREATE EVENT e_min;')<c(1).index('SHOW CREATE EVENT E_MIN;')<c(1).rindex('SHOW CREATE EVENT e_min;')
assert all('SHOW CREATE EVENT e20db.'+n+';' in c(4) for n in ('e_min','e_cs','e_pres','e_sm','e_blk'))
assert "SHOW EVENTS FROM e20db LIKE 'e_%';" in l(1)
assert "LIKE 'e_%' WHERE" in l(2) and "LIKE 'e_%' WHERE" not in l(1)
assert 'ENDS, LAST_EXECUTED FROM' in l(4) and '不能仅凭 DISABLED' in l(4)
assert '行摘要=[]' in dest['15.7-SHOW-EVENTS#B2']['scope']
snapshots=json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
for sid in topics:
    context=items[sid]['statement_context']
    assert context['example']==snapshots[sid]
    assert context['reviewed_example'] in (docs/items[sid]['path']).read_text()
    assert 'reviewed_example' in context['example_scope']
all_text=text+'\n'+'\n'.join(p.read_text() for p in paths[1:])+'\n'+str([items[s] for s in topics])
assert not re.search(r'@localhost|DEFINER\s*=|事件名区分大小写|权限检查先于事件',all_text,re.I)
assert not re.search(r'DO INSERT INTO|-- CREATE EVENT',text+'\n'.join((docs/items[s]['path']).read_text()+items[s]['statement_context']['reviewed_example'] for s in topics),re.I)
print('PASS E20R1 2 topics 8 branches 60 refs 0 bound 7 designs',links,'links')
