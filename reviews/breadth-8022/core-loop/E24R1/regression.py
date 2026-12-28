"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e24r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e24r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==13 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E24R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E24R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e24r1/' not in md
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
            bound+=entry['bound']
            assert entry['bound']==(run.endswith('/show-variables.json') and n==22)
            if entry['bound']:assert entry['criterion']=={'expect_errno':1064} and '目录绑定' in frag
            else:assert '未绑定' in frag
            assert ('原运行错误码匹配' in frag)==(x.get('expect_errno') is not None)
            assert '诊断='+json.dumps(None if x['warnings'] is None else [w[:2] for w in x['warnings']],separators=(',',':')) in frag
            if x['rows'] is None:assert '无行集' in frag
            else:assert f"形状={len(x['rows'])}×{len(x['columns'])}" in frag
            if key.endswith(('STATUS#B5','VARIABLES#B8')):
                assert x['sql'] not in frag
            if x['sql'].startswith('SELECT COUNT('):
                if x['rows'] is not None:assert '一行计数='+json.dumps(x['rows']) in frag
            steps+=1
        assert not expected
        if not b['next_check']:
            assert key.endswith(('STATUS#B5','VARIABLES#B8'))
            continue
        sql=b['next_check'].split('\x60\x60\x60sql\n')[1].split('\x60\x60\x60')[0]
        groups=[sql]
        multi=key.endswith('VARIABLES#B4')
        if multi:
            groups=re.split(r'(?m)^-- c2 独立',sql)
            assert len(groups)==2
        for part in groups:
            lines=[v for v in part.splitlines() if v.startswith(('SHOW ','SELECT '))]
            assert len(lines)%2==0 and all(v=='SHOW WARNINGS;' for v in lines[1::2])
            actual=lines[::2]
            assert all(re.match(r'^(SELECT |SHOW (?:SESSION |GLOBAL |LOCAL )?(?:STATUS|VARIABLES) )',v) and v.endswith(';') and v.count(';')==1 for v in actual)
            assert not re.search(r'status_by_(?:thread|account)|@@session\.(?:max_connections|innodb_buffer_pool_size)|\bSET\s|SELECT \*|\bCALL\b|\bFLUSH\b|CONNECTION_ID|init_connect',str(actual),re.I)
            positions=[i for i,v in enumerate(actual) if v.startswith('SHOW ')]
            pre,post=actual[:min(positions)],actual[max(positions)+1:]
            assert any('VERSION()' in v and '@@sql_mode' in v for v in pre)
            assert any('VARIABLE_NAME' in v and 'ORDER BY' in v for v in set(pre)&set(post))
            if multi:
                for scope in ('SESSION','GLOBAL'):
                    for name in ('autocommit','sort_buffer_size','innodb_buffer_pool_size','max_connections'):
                        assert any(v.startswith('SHOW '+scope+' VARIABLES ') and "'"+name+"'" in v for v in actual)
            if key.endswith('B1'):
                assert all(any(v.startswith('SHOW '+scope+('STATUS' if 'STATUS#' in key else 'VARIABLES')+' WHERE Variable_name IN ') for v in actual) for scope in ('','SESSION ','GLOBAL ','LOCAL '))
                assert sql.count('COUNT(DISTINCT LOWER(VARIABLE_NAME))')==2
                assert sql.count('LOWER(VARIABLE_NAME) NOT IN')==2
            if key.endswith('STATUS#B4'):
                assert all("WHERE Variable_name = '"+v+"';" in sql for v in ('Slave_running','Replica_running'))
            if key.endswith('VARIABLES#B3'):
                assert b['citation']=='pending' and '@@GLOBAL.max_connections > 100' in sql and "@@SESSION.sql_mode LIKE '%STRICT%'" in sql
            if key.endswith('VARIABLES#B7'):
                assert b['citation']=='behavior' and 'SHOW VARIABLES LIMIT 1;' in sql and 'SELECT @@nosuchvar;' in sql
assert (steps,obs,bound,raw.cache_info().currsize)==(134,11,1,5)
assert len({(x['run'],x['seq']) for v in dest.values() for x in v['history']})==134
assert sum(bool(b['next_check']) for b in dest.values())==11
assert text.count('原运行错误码匹配')>=5 and '一行计数=[[0]]' in text
assert '一行计数=[[226]]' in text and '一行计数=[[231]]' in text
snapshots=json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
for sid in topics:
    context=items[sid]['statement_context']
    assert context['example']==snapshots[sid]
    assert context['reviewed_example'] in (docs/items[sid]['path']).read_text()
    assert 'reviewed_example' in context['example_scope']
visible=text+'\n'.join((docs/items[s]['path']).read_text()+items[s]['statement_context']['reviewed_example'] for s in topics)
assert not re.search(r'@localhost|DEFINER\s*=|-- CREATE |kill_other|无需任何权限|不需要任何权限|未逐行比对',visible,re.I)
print('PASS E24R1 2 topics 13 branches 134 refs 1 bound 11 designs',links,'links')
