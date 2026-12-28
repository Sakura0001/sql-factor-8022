"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e22r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e22r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==9 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E22R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E22R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e22r1/' not in md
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
            if key.endswith(('FUNCTION-STATUS#B5','PROCEDURE-STATUS#B3','PROCEDURE-STATUS#B4')):
                assert '行摘要=' not in frag and x['sql'] not in frag
                assert ('无行集' if x['rows'] is None else f"{len(x['rows'])}×{len(x['columns'])}") in frag
            elif x['sql'].startswith(('SHOW FUNCTION STATUS','SHOW PROCEDURE STATUS')):
                assert x['sql'].strip() in frag
                if x['rows']:
                    for row in x['rows']:
                        assert row[3] not in frag
                        if row[0]=='sys': assert '"'+row[1]+'"' not in frag
            steps+=1
        assert not expected
        if not b['next_check']:
            assert key.endswith(('FUNCTION-STATUS#B5','PROCEDURE-STATUS#B3','PROCEDURE-STATUS#B4'))
            continue
        sql=b['next_check'].split('\x60\x60\x60sql\n')[1].split('\x60\x60\x60')[0]
        lines=[v for v in sql.splitlines() if v and not v.startswith('--')]
        assert len(lines)%2==0 and all(v=='SHOW WARNINGS;' for v in lines[1::2])
        actual=lines[::2]
        assert all(re.match(r'^(SELECT |SHOW (?:FUNCTION|PROCEDURE) STATUS|USE e22db2?;)',v) and v.endswith(';') and v.count(';')==1 for v in actual)
        assert not re.search(r'\b(?:mysql|sys)\.|DEFINER|ROUTINE_DEFINITION|\bCALL\b',sql,re.I)
        positions=[i for i,v in enumerate(actual) if v.startswith('SHOW ')]
        pre,post=actual[:min(positions)],actual[max(positions)+1:]
        assert any('@@session.time_zone' in v and '@@sql_mode' in v for v in pre)
        assert any('SCHEMATA' in v and 'e22_nosuch' in v for v in pre)
        assert any(all(k in v for k in ('SECURITY_TYPE','ORDER BY ROUTINE_SCHEMA','CHAR_LENGTH(ROUTINE_COMMENT)>0 END AS has_comment','e22db2','LAST_ALTERED')) for v in set(pre)&set(post))
assert (steps,obs,bound,raw.cache_info().currsize)==(141,9,0,4)
assert len({(x['run'],x['seq']) for v in dest.values() for x in v['history']})==129
assert sum(bool(b['next_check']) for b in dest.values())==6
def f(n):return dest['15.7-SHOW-FUNCTION-STATUS#B'+str(n)]['next_check']
def p(n):return dest['15.7-SHOW-PROCEDURE-STATUS#B'+str(n)]['next_check']
for kind,case in [('FUNCTION',f(1)),('PROCEDURE',p(1))]:
    assert all('SHOW '+kind+' STATUS '+x in case for x in ('FROM ','IN ','ORDER BY Name;','LIMIT 1;'))
assert "LIKE 'f\\_x';" in f(2) and "LIKE 'f_x';" in f(2)
assert '唯一 INVOKER' in f(3) and '未验候选' in p(1)
for kind,case in [('f',f(4)),('p',p(2))]:
    assert "Db='e22db' AND Name='"+kind+"_del';" in case and '双向差集' in case
assert '01:02:06' in text and '6×11' in text and '01:09:50' in text
# Validate the original 132 topics by identity even after later batches.
baseline=json.loads(Path(__file__).with_name('reviewed_ids.json').read_text())
prior={s:k for s,k in baseline.items() if k!='E23R1'}
assert len(prior)==132 and all(items[s]['core_review']['batch']==k for s,k in prior.items())
snapshots=json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
for sid in topics:
    context=items[sid]['statement_context']
    assert context['example']==snapshots[sid]
    assert context['reviewed_example'] in (docs/items[sid]['path']).read_text()
    assert 'reviewed_example' in context['example_scope']
visible=text+'\n'.join((docs/items[s]['path']).read_text()+items[s]['statement_context']['reviewed_example'] for s in topics)
assert not re.search(r'@localhost|DEFINER\s*=|-- CREATE (FUNCTION|PROCEDURE)|无对象权限时|6 列投影|当前投影不能检验',visible,re.I)
print('PASS E22R1 2 topics 9 branches 141 refs 0 bound 6 designs',links,'links')
