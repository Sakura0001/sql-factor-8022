"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e21r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e21r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==7 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E21R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E21R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e21r1/' not in md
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
            if key.endswith(('FUNCTION#B2','PROCEDURE#B3')) or ('/R4/' in run and n in (33,34,35)):
                assert '行摘要=' not in frag and x['sql'] not in frag
                if x['rows'] is None:assert '无行集' in frag
                else:
                    assert f"{len(x['rows'])}×{len(x['columns'])}" in frag
                    if len(x['columns'])==6:
                        assert x['columns'][0] in frag
                        value=x['rows'][0][2]
                        if value is None:assert '定义列 SQL NULL' in frag
                        else:assert '定义列非 NULL' in frag and value not in frag
            elif x['sql'].startswith('SHOW CREATE '):
                assert x['sql'].strip() in frag
                if x['rows']:assert x['rows'][0][2] not in frag
            steps+=1
        assert not expected
        if not b['next_check']:
            assert key.endswith(('FUNCTION#B2','PROCEDURE#B3')) and '\x60\x60\x60sql' not in section
            continue
        sql=b['next_check'].split('\x60\x60\x60sql\n')[1]
        lines=[v for v in sql.splitlines() if v and not v.startswith(('--','\x60'))]
        assert len(lines)%2==0 and all(v=='SHOW WARNINGS;' for v in lines[1::2])
        actual=lines[::2]
        assert all(re.match(r'^(SELECT |SHOW (?:CREATE (?:FUNCTION|PROCEDURE)|(?:FUNCTION|PROCEDURE) STATUS)|USE e21db;)',v) and v.endswith(';') and v.count(';')==1 for v in actual)
        assert not re.search(r'\b(?:mysql|sys)\.|DEFINER|ROUTINE_DEFINITION|ROUTINE_COMMENT|\bCALL\b',sql,re.I)
        positions=[i for i,v in enumerate(actual) if v.startswith('SHOW ')]
        pre,post=actual[:min(positions)],actual[max(positions)+1:]
        assert any('sql_quote_show_create' in v for v in pre)
        assert pre.index('USE e21db;')<pre.index('SELECT DATABASE(), @@collation_database;')
        assert any('SCHEMATA' in v and 'e21_nosuch' in v for v in pre)
        assert any('SQL_MODE' in v and 'e21db2' in v and 'ORDER BY ROUTINE_SCHEMA' in v for v in set(pre)&set(post))
        if key.endswith(('FUNCTION#B3','PROCEDURE#B4')):
            assert any('SPECIFIC_SCHEMA' in v and 'ORDINAL_POSITION' in v and 'PARAMETER_MODE' in v and 'COLLATION_NAME' in v for v in actual)
assert (steps,obs,bound,raw.cache_info().currsize)==(126,7,0,2)
assert len({(x['run'],x['seq']) for v in dest.values() for x in v['history']})==80
assert sum(bool(b['next_check']) for b in dest.values())==5
def f(n):return dest['15.7-SHOW-CREATE-FUNCTION#B'+str(n)]['next_check']
def p(n):return dest['15.7-SHOW-CREATE-PROCEDURE#B'+str(n)]['next_check']
assert all('SHOW CREATE PROCEDURE '+n+';' in p(4) for n in ('p_min','p_par','p_ch','p_blk','p_cs','p_sm'))
assert '新候选' in f(1) and '过程' in f(1)
assert 'Security_type' in f(3) and 'Security_type' in p(4)
assert '返回槽' in f(3) and 'INOUT' in p(4)
snapshots=json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
for sid in topics:
    context=items[sid]['statement_context']
    assert context['example']==snapshots[sid]
    assert context['reviewed_example'] in (docs/items[sid]['path']).read_text()
    assert 'reviewed_example' in context['example_scope']
visible=text+'\n'.join((docs/items[s]['path']).read_text()+items[s]['statement_context']['reviewed_example'] for s in topics)
assert not re.search(r'@localhost|DEFINER\s*=|p_show_|-- CREATE (FUNCTION|PROCEDURE)|ROUTINES 独有 SQL_DATA_ACCESS/SECURITY_TYPE|Routine,sql_mode|实测 SHOW CREATE FUNCTION 不接受',visible,re.I)
print('PASS E21R1 2 topics 7 branches 126 refs 0 bound 5 designs',links,'links')
